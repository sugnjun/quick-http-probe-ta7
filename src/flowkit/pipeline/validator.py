"""管线配置与阶段校验。"""

from __future__ import annotations

from ..config import CONFIG_VERSION
from ..errors import PipelineError
from ..models import SUPPORTED_STAGE_TYPES, PipelineConfig, StageConfig
from .registry import StepRegistry

# 保留兼容导出，实际类型清单以 models 模块为准。
SUPPORTED_STAGE_TYPES: frozenset[str] = SUPPORTED_STAGE_TYPES


def validate_stage(stage: StageConfig, registry: StepRegistry | None = None) -> None:
    """校验单个阶段配置；registry 存在时同时检查步骤类型是否已注册。"""
    if not isinstance(stage, StageConfig):
        raise PipelineError("管线阶段必须是 StageConfig 实例")
    if not isinstance(stage.name, str) or not stage.name.strip():
        raise PipelineError("阶段名称必须是非空字符串")
    if any(character.isspace() for character in stage.name):
        raise PipelineError(f"阶段名称 {stage.name!r} 不能包含空白字符")
    if not isinstance(stage.type, str) or not stage.type:
        raise PipelineError(f"阶段 {stage.name!r} 的类型必须是非空字符串")
    if not isinstance(stage.params, dict) and not hasattr(stage.params, "get"):
        raise PipelineError(f"阶段 {stage.name!r} 的参数必须是对象")
    if registry is not None:
        if not registry.supports(stage.type):
            raise PipelineError(
                f"阶段 {stage.name!r} 的类型 {stage.type!r} 不受支持"
            )
    elif stage.type not in SUPPORTED_STAGE_TYPES:
        raise PipelineError(f"阶段 {stage.name!r} 的类型 {stage.type!r} 不受支持")


def validate_pipeline_config(
    config: PipelineConfig,
    registry: StepRegistry | None = None,
) -> None:
    """校验完整管线配置：版本、阶段类型、名称唯一性与顺序。"""
    if not isinstance(config, PipelineConfig):
        raise PipelineError("管线配置必须是 PipelineConfig 实例")
    if config.version != CONFIG_VERSION or isinstance(config.version, bool):
        raise PipelineError(f"不支持的管线配置版本: {config.version!r}")
    if not isinstance(config.stages, tuple):
        raise PipelineError("管线阶段序列必须是元组")

    seen: set[str] = set()
    for index, stage in enumerate(config.stages):
        validate_stage(stage, registry)
        if stage.name in seen:
            raise PipelineError(f"阶段名称 {stage.name!r} 重复（索引 {index}）")
        seen.add(stage.name)
