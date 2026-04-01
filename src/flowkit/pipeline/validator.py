"""管线配置校验的兼容入口。

校验逻辑集中在 :mod:`flowkit.validation`，本模块保留原有导入路径。
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..models import SUPPORTED_STAGE_TYPES
from ..validation import (
    parse_config,
    parse_depends_on,
    parse_params,
    parse_stage,
    reject_unknown_keys,
    validate_dependencies,
    validate_pipeline_config,
    validate_stage,
)

if TYPE_CHECKING:  # pragma: no cover - 仅用于类型提示。
    from .registry import StepRegistry

__all__ = [
    "SUPPORTED_STAGE_TYPES",
    "parse_config",
    "parse_depends_on",
    "parse_params",
    "parse_stage",
    "reject_unknown_keys",
    "validate_dependencies",
    "validate_pipeline_config",
    "validate_stage",
]
