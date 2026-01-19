"""配置加载与兼容导出。"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from .errors import ConfigError, ErrorCode, FlowkitError
from .models import (
    CONFIG_VERSION,
    MAX_OUTPUT_INDENT,
    SUPPORTED_STAGE_TYPES,
    OutputConfig,
    PipelineConfig,
    StageConfig,
    validate_indent,
)
from .validation import (
    parse_config as _parse_config_impl,
    parse_depends_on as _parse_depends_on,
    parse_params as _parse_params,
    parse_stage as _parse_stage,
    reject_unknown_keys as _reject_unknown_keys,
)

DEFAULT_CONFIG_FILENAME = "default.json"

# 为兼容已有导入路径，统一从 models 与 validation 重新导出。
__all__ = [
    "CONFIG_VERSION",
    "DEFAULT_CONFIG_FILENAME",
    "MAX_OUTPUT_INDENT",
    "SUPPORTED_STAGE_TYPES",
    "OutputConfig",
    "PipelineConfig",
    "StageConfig",
    "load_config",
    "load_default_config",
    "validate_indent",
]


def load_config(path: str | Path) -> PipelineConfig:
    """读取并校验指定配置文件。"""
    candidate = Path(path).expanduser()
    if not candidate.exists():
        raise ConfigError(f"配置文件不存在: {candidate}", code=ErrorCode.CONFIG)
    if not candidate.is_file():
        raise ConfigError(
            f"配置路径不是文件: {candidate}",
            code=ErrorCode.TYPE_MISMATCH,
        )

    try:
        text = candidate.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise ConfigError(
            f"配置文件不是有效的 UTF-8 文本: {candidate}",
            code=ErrorCode.CONFIG_MALFORMED,
        ) from exc
    except OSError as exc:
        raise ConfigError(f"无法读取配置文件 {candidate}: {exc}") from exc

    if not text.strip():
        raise ConfigError(
            f"{candidate}: 配置文件为空",
            code=ErrorCode.CONFIG_EMPTY,
            hint="请提供包含 version、pipeline 和 output 的 JSON 对象。",
        )

    try:
        raw: Any = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ConfigError(
            f"{candidate}: JSON 解析失败（第 {exc.lineno} 行第 {exc.colno} 列: {exc.msg}）",
            code=ErrorCode.CONFIG_MALFORMED,
        ) from exc

    try:
        return _parse_config_impl(raw, candidate)
    except FlowkitError as exc:
        raise ConfigError(exc.message, code=exc.code, hint=exc.hint) from exc


def load_default_config() -> PipelineConfig:
    """按源码目录、安装目录、当前目录的顺序查找默认配置。"""
    source_root = Path(__file__).resolve().parents[2]
    candidates = (
        source_root / "config" / DEFAULT_CONFIG_FILENAME,
        Path(sys.prefix) / "share" / "flowkit" / DEFAULT_CONFIG_FILENAME,
        Path(sys.base_prefix) / "share" / "flowkit" / DEFAULT_CONFIG_FILENAME,
        Path.cwd() / "config" / DEFAULT_CONFIG_FILENAME,
    )

    seen: set[Path] = set()
    for candidate in candidates:
        if candidate in seen:
            continue
        seen.add(candidate)
        if candidate.is_file():
            return load_config(candidate)

    searched = "\n  - ".join(str(candidate) for candidate in seen)
    raise ConfigError(f"找不到默认配置文件，已查找:\n  - {searched}")


def _parse_config(raw: Any, source: Path) -> PipelineConfig:
    """把已解析的 JSON 值归一化为 PipelineConfig。"""
    if not isinstance(raw, dict):
        raise ConfigError(f"{source}: 配置根节点必须是 JSON 对象")
    _reject_unknown_keys(raw, {"version", "pipeline", "output"}, "配置根节点", source)

    version = raw.get("version")
    if version != CONFIG_VERSION or isinstance(version, bool):
        raise ConfigError(
            f"{source}: version 必须是 {CONFIG_VERSION}，实际为 {version!r}"
        )

    raw_pipeline = raw.get("pipeline")
    if not isinstance(raw_pipeline, list):
        raise ConfigError(f"{source}: pipeline 必须是数组")

    stages = tuple(
        _parse_stage(raw_stage, f"pipeline[{index}]", source)
        for index, raw_stage in enumerate(raw_pipeline)
    )

    names = [stage.name for stage in stages]
    if len(names) != len(set(names)):
        raise ConfigError(f"{source}: pipeline 阶段名称不能重复")

    known_names = {stage.name for stage in stages}
    for stage in stages:
        for dependency in stage.depends_on:
            if dependency not in known_names:
                raise ConfigError(
                    f"{source}: 阶段 {stage.name!r} 依赖的阶段 {dependency!r} 不存在"
                )

    raw_output = raw.get("output", {})
    if not isinstance(raw_output, dict):
        raise ConfigError(f"{source}: output 必须是对象")
    _reject_unknown_keys(raw_output, {"indent", "sort_keys"}, "output", source)

    indent = validate_indent(raw_output.get("indent"), f"{source}: output.indent")
    sort_keys = raw_output.get("sort_keys", False)
    if not isinstance(sort_keys, bool):
        raise ConfigError(f"{source}: output.sort_keys 必须是布尔值")

    return PipelineConfig(
        version=CONFIG_VERSION,
        stages=stages,
        output=OutputConfig(indent=indent, sort_keys=sort_keys),
        source=source,
    )


def _parse_stage(raw_stage: Any, label: str, source: Path) -> StageConfig:
    """校验并归一化单个阶段配置。"""
    if not isinstance(raw_stage, dict):
        raise ConfigError(f"{source}: {label} 必须是对象")
    _reject_unknown_keys(
        raw_stage, {"name", "type", "params", "depends_on"}, label, source
    )

    name = raw_stage.get("name")
    if not isinstance(name, str) or not name.strip() or name != name.strip():
        raise ConfigError(f"{source}: {label}.name 必须是非空且无首尾空白的字符串")
    if any(character.isspace() for character in name):
        raise ConfigError(f"{source}: {label}.name 不能包含空白字符")

    stage_type = raw_stage.get("type")
    if not isinstance(stage_type, str) or stage_type not in SUPPORTED_STAGE_TYPES:
        supported = ", ".join(repr(item) for item in sorted(SUPPORTED_STAGE_TYPES))
        raise ConfigError(
            f"{source}: {label}.type 仅支持 {supported}，实际为 {stage_type!r}"
        )

    return StageConfig(
        name=name,
        type=stage_type,
        params=_parse_params(raw_stage.get("params", {}), f"{label}.params", source),
        depends_on=_parse_depends_on(
            raw_stage.get("depends_on", []), name, f"{label}.depends_on", source
        ),
    )


def _parse_params(value: Any, label: str, source: Path) -> Mapping[str, Any]:
    """校验操作参数对象，并冻结为只读映射。"""
    if value is None:
        value = {}
    if not isinstance(value, dict):
        raise ConfigError(f"{source}: {label} 必须是对象")
    non_string = sorted(key for key in value if not isinstance(key, str))
    if non_string:
        raise ConfigError(
            f"{source}: {label} 包含非字符串参数名: "
            + ", ".join(repr(key) for key in non_string)
        )
    return MappingProxyType(dict(value))


def _parse_depends_on(
    value: Any,
    stage_name: str,
    label: str,
    source: Path,
) -> tuple[str, ...]:
    """校验依赖名称列表，拒绝自依赖与重复依赖。"""
    if value is None:
        value = []
    if isinstance(value, (str, bytes)) or not isinstance(value, list):
        raise ConfigError(f"{source}: {label} 必须是阶段名称数组")

    dependencies: list[str] = []
    for dependency in value:
        if (
            not isinstance(dependency, str)
            or not dependency.strip()
            or dependency != dependency.strip()
        ):
            raise ConfigError(f"{source}: {label} 必须是非空且无首尾空白的字符串")
        if any(character.isspace() for character in dependency):
            raise ConfigError(f"{source}: {label} 不能包含空白字符")
        if dependency == stage_name:
            raise ConfigError(f"{source}: {label} 不能依赖阶段自身 {stage_name!r}")
        if dependency in dependencies:
            raise ConfigError(f"{source}: {label} 存在重复依赖 {dependency!r}")
        dependencies.append(dependency)
    return tuple(dependencies)


def _reject_unknown_keys(
    mapping: dict[str, Any],
    allowed: set[str],
    label: str,
    source: Path,
) -> None:
    """拒绝未知字段；对非字符串 JSON 键也给出明确诊断。"""
    non_string = sorted(key for key in mapping if not isinstance(key, str))
    if non_string:
        raise ConfigError(
            f"{source}: {label} 包含非字符串字段名: "
            + ", ".join(repr(key) for key in non_string)
        )
    unknown = sorted(set(mapping) - allowed)
    if unknown:
        raise ConfigError(f"{source}: {label} 包含未知字段: {', '.join(unknown)}")
