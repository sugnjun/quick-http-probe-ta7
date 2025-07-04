"""配置加载与校验。"""

from __future__ import annotations

import json
import sys
from pathlib import Path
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
MAX_OUTPUT_INDENT = 8


@dataclass(frozen=True, slots=True)
class StageConfig:
    """单个管线段的配置。"""

    name: str
    type: str


@dataclass(frozen=True, slots=True)
class OutputConfig:
    """JSON 输出格式配置。"""

    indent: int | None = 2
    sort_keys: bool = False

    def overridden(
        self,
        *,
        indent: int | None = None,
        sort_keys: bool | None = None,
    ) -> OutputConfig:
        """返回应用了命令行覆盖项的新配置。"""
        return replace(
            self,
            indent=self.indent if indent is None else indent,
            sort_keys=self.sort_keys if sort_keys is None else sort_keys,
        )


@dataclass(frozen=True, slots=True)
class PipelineConfig:
    """完整且已校验的管线配置。"""

    version: int
    stages: tuple[StageConfig, ...]
    output: OutputConfig
    source: Path


def validate_indent(value: Any, label: str = "indent") -> int | None:
    """校验 JSON 缩进值，防止异常大的缩进造成无效输出。"""
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigError(f"{label} 必须是整数或 null")
    if not 0 <= value <= MAX_OUTPUT_INDENT:
        raise ConfigError(f"{label} 必须在 0 到 {MAX_OUTPUT_INDENT} 之间")
    return value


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
    if not isinstance(raw, dict):
        raise ConfigError(f"{source}: 配置根节点必须是 JSON 对象")
    _reject_unknown_keys(raw, {"version", "pipeline", "output"}, "配置根节点", source)

    version = raw.get("version")
    if version != CONFIG_VERSION:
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
        version=version,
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
    unknown = sorted(set(mapping) - allowed)
    if unknown:
        raise ConfigError(f"{source}: {label} 包含未知字段: {', '.join(unknown)}")
