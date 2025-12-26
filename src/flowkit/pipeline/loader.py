"""管线加载：将配置解析为按依赖顺序执行的具体步骤。"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from ..errors import PipelineError
from ..models import PipelineConfig
from .registry import StepDefinition, StepRegistry, create_default_registry
from .topological import topological_order
from .validator import validate_pipeline_config


@dataclass(frozen=True, slots=True)
class LoadedStep:
    """已绑定到处理函数的单个执行步骤。"""

    index: int
    name: str
    step_type: str
    definition: StepDefinition
    params: Mapping[str, Any] = None  # type: ignore[assignment]


class PipelineLoader:
    """把 PipelineConfig 加载为有序的 LoadedStep 列表。"""

    def __init__(self, registry: StepRegistry | None = None) -> None:
        self._registry = registry if registry is not None else create_default_registry()

    @property
    def registry(self) -> StepRegistry:
        return self._registry

    def load(self, config: PipelineConfig) -> tuple[LoadedStep, ...]:
        """校验配置，按依赖拓扑顺序解析每个阶段的处理函数。"""
        validate_pipeline_config(config, self._registry)
        ordered = topological_order(config.stages)
        stages_by_name = {stage.name: stage for stage in config.stages}
        steps: list[LoadedStep] = []
        for index, stage in enumerate(ordered):
            declaration_index = stages_by_name[stage.name] and config.stages.index(stage)
            try:
                definition = self._registry.get(stage.type)
            except PipelineError as exc:
                raise PipelineError(
                    f"阶段 {stage.name!r}（索引 {declaration_index}）加载失败: {exc}"
                ) from exc
            steps.append(
                LoadedStep(
                    index=declaration_index,
                    name=stage.name,
                    step_type=stage.type,
                    definition=definition,
                    params=stage.params,
                )
            )
        return tuple(steps)


def load_pipeline(
    config: PipelineConfig,
    registry: StepRegistry | None = None,
) -> tuple[LoadedStep, ...]:
    """使用默认或指定注册中心加载管线步骤。"""
    return PipelineLoader(registry).load(config)
