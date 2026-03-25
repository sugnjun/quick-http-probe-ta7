"""基于 depends_on 的管线阶段拓扑排序。

排序结果始终是确定性的：当多个阶段同时就绪时，按配置中的声明顺序取先者。
校验复用 ``flowkit.validation`` 中的统一依赖检查，以确保错误码一致。
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, Any

from ..errors import ErrorCode, PipelineError
from ..models import StageConfig
from ..validation import validate_dependencies

if TYPE_CHECKING:  # pragma: no cover - 仅用于类型提示。
    from .registry import StepRegistry


def topological_order(stages: Sequence[StageConfig]) -> tuple[StageConfig, ...]:
    """校验依赖并返回可安全执行的阶段顺序。"""
    validate_dependencies(stages)

    by_name: dict[str, tuple[int, StageConfig]] = {
        stage.name: (index, stage) for index, stage in enumerate(stages)
    }
    dependents: dict[str, list[str]] = {name: [] for name in by_name}
    indegree: dict[str, int] = {}
    for stage in stages:
        for dependency in stage.depends_on:
            if dependency not in by_name:
                raise PipelineError(
                    f"阶段 {stage.name!r} 依赖的阶段 {dependency!r} 不存在"
                )
            dependents[dependency].append(stage.name)
        indegree[stage.name] = len(stage.depends_on)

    ready = [
        (index, name)
        for name, (index, stage) in by_name.items()
        if indegree[name] == 0
    ]
    heapq.heapify(ready)

    ordered: list[StageConfig] = []
    while ready:
        _, name = heapq.heappop(ready)
        ordered.append(by_name[name][1])
        for dependent in dependents[name]:
            indegree[dependent] -= 1
            if indegree[dependent] == 0:
                heapq.heappush(ready, (by_name[dependent][0], dependent))

    if len(ordered) != len(stages):
        blocked = sorted(name for name, degree in indegree.items() if degree > 0)
        raise PipelineError(f"管线阶段存在循环依赖: {', '.join(blocked)}")

    return tuple(ordered)


__all__ = ["topological_order"]
