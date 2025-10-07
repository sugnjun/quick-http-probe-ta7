"""配置加载与校验。"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import MappingProxyType
from typing import Any

from .errors import ConfigError
from .models import (
    MAX_OUTPUT_INDENT,
    OutputConfig,
    PipelineConfig,
    StageConfig,
    validate_indent,
)

CONFIG_VERSION = 1
DEFAULT_CONFIG_FILENAME = "default.json"

# 为兼容已有导入路径，统一从 models 重新导出。
__all__ = [
    "CONFIG_VERSION",
    "DEFAULT_CONFIG_FILENAME",
    "MAX_OUTPUT_INDENT",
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
        raise ConfigError(f"配置文件不存在: {candidate}")
    if not candidate.is_file():
        raise ConfigError(f"配置路径不是文件: {candidate}")

    try:
        text = candidate.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise ConfigError(f"配置文件不是有效的 UTF-8 文本: {candidate}") from exc
    except OSError as exc:
        raise ConfigError(f"无法读取配置文件 {candidate}: {exc}") from exc

    try:
        raw: Any = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ConfigError(
            f"{candidate}: JSON 解析失败（第 {exc.lineno} 行第 {exc.colno} 列: {exc.msg}）"
        ) from exc

    return _parse_config(raw, candidate)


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

    stages: list[StageConfig] = []
    for index, raw_stage in enumerate(raw_pipeline):
        label = f"pipeline[{index}]"
        if not isinstance(raw_stage, dict):
            raise ConfigError(f"{source}: {label} 必须是对象")
        _reject_unknown_keys(raw_stage, {"name", "type"}, label, source)

        name = raw_stage.get("name")
        if not isinstance(name, str) or not name.strip() or name != name.strip():
            raise ConfigError(f"{source}: {label}.name 必须是非空且无首尾空白的字符串")
        if any(character.isspace() for character in name):
            raise ConfigError(f"{source}: {label}.name 不能包含空白字符")

        stage_type = raw_stage.get("type")
        if stage_type != "noop":
            raise ConfigError(
                f"{source}: {label}.type 仅支持 'noop'，实际为 {stage_type!r}"
            )
        stages.append(StageConfig(name=name, type=stage_type))

    names = [stage.name for stage in stages]
    if len(names) != len(set(names)):
        raise ConfigError(f"{source}: pipeline 阶段名称不能重复")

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
        stages=tuple(stages),
        output=OutputConfig(indent=indent, sort_keys=sort_keys),
        source=source,
    )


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
