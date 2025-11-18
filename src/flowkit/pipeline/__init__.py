"""管线执行管线：加载、校验、注册、拓扑排序与确定性执行。"""

from __future__ import annotations

from typing import Any

from ..models import PipelineConfig
from ..result import Result
from .executor import PipelineExecutor, execute_pipeline
from .loader import LoadedStep, PipelineLoader, load_pipeline
from .registry import (
    StepContext,
    StepDefinition,
    StepHandler,
    StepRegistry,
    create_default_registry,
    noop_handler,
    register_builtin_operations,
)
from .topological import topological_order
from .validator import SUPPORTED_STAGE_TYPES, validate_pipeline_config, validate_stage

__all__ = [
    "LoadedStep",
    "PipelineExecutor",
    "PipelineLoader",
    "SUPPORTED_STAGE_TYPES",
    "StepContext",
    "StepDefinition",
    "StepHandler",
    "StepRegistry",
    "create_default_registry",
    "execute_pipeline",
    "load_pipeline",
    "noop_handler",
    "register_builtin_operations",
    "topological_order",
    "validate_pipeline_config",
    "validate_stage",
]


class NoOpPipeline:
    """按配置校验阶段后顺序执行 no-op 步骤并返回 Result。"""

    def __init__(self, config: PipelineConfig) -> None:
        self._config = config

    def run(self, payload: Any) -> Result:
        """执行 no-op 管线，不改变输入值。"""
        return execute_pipeline(payload, self._config)


def run_noop_pipeline(payload: Any, config: PipelineConfig) -> Result:
    """使用给定配置执行 no-op 管线并返回 Result。"""
    return NoOpPipeline(config).run(payload)
