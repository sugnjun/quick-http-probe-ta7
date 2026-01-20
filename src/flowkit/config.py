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
    raise ConfigError(
        f"找不到默认配置文件，已查找:\n  - {searched}",
        code=ErrorCode.CONFIG,
        hint="可通过 -c/--config 显式指定配置文件。",
    )


def _parse_config(raw: Any, source: Path) -> PipelineConfig:
    """兼容旧调用：把已解析的 JSON 值归一化为 PipelineConfig。"""
    return _parse_config_impl(raw, source)


_parse_stage = _parse_stage
_parse_params = _parse_params
_parse_depends_on = _parse_depends_on
_reject_unknown_keys = _reject_unknown_keys
