"""配置与管线的集中校验。

模块同时提供两类校验：

* 原始 JSON 配置解析（``parse_config`` 等），供配置加载器使用；
* 已构造的不可变配置校验（``validate_pipeline_config``），供管线加载器使用。

所有校验失败都会抛出携带稳定 ``code`` 的 ``FlowkitError`` 子类。
"""

from __future__ import annotations

import heapq
from collections.abc import Mapping, Sequence
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

from .errors import ErrorCode, PipelineError
from .models import (
    CONFIG_VERSION,
    SUPPORTED_STAGE_TYPES,
    OutputConfig,
    PipelineConfig,
    StageConfig,
    validate_indent,
)

if TYPE_CHECKING:  # pragma: no cover - 仅用于类型提示，避免包初始化循环。
    from .pipeline.registry import StepRegistry


def parse_config(raw: Any, source: Path) -> PipelineConfig:
    """把已解析的 JSON 值归一化为经过完整校验的 ``PipelineConfig``。"""
    if not isinstance(raw, dict):
        raise PipelineError(
            f"{source}: 配置根节点必须是 JSON 对象",
            code=ErrorCode.TYPE_MISMATCH,
        )
    if not raw:
        raise PipelineError(
            f"{source}: 配置对象为空",
            code=ErrorCode.CONFIG_EMPTY,
            hint="配置至少需要 version 与 pipeline 字段。",
        )
    reject_unknown_keys(raw, {"version", "pipeline", "output"}, "配置根节点", source)

    version = raw.get("version")
    if version != CONFIG_VERSION or isinstance(version, bool):
        raise PipelineError(
            f"{source}: version 必须是 {CONFIG_VERSION}，实际为 {version!r}",
            code=ErrorCode.TYPE_MISMATCH,
        )

    raw_pipeline = raw.get("pipeline")
    if not isinstance(raw_pipeline, list):
        raise PipelineError(
            f"{source}: pipeline 必须是数组",
            code=ErrorCode.TYPE_MISMATCH,
        )

    stages = tuple(
        parse_stage(raw_stage, f"pipeline[{index}]", source)
        for index, raw_stage in enumerate(raw_pipeline)
    )
    try:
        validate_dependencies(stages)
    except PipelineError as exc:
        raise PipelineError(
            f"{source}: {exc.message}",
            code=exc.code,
            hint=exc.hint,
        ) from exc

    raw_output = raw.get("output", {})
    if not isinstance(raw_output, dict):
        raise PipelineError(
            f"{source}: output 必须是对象",
            code=ErrorCode.TYPE_MISMATCH,
        )
    reject_unknown_keys(raw_output, {"indent", "sort_keys"}, "output", source)

    indent = validate_indent(
        raw_output.get("indent"),
        f"{source}: output.indent",
        code=ErrorCode.TYPE_MISMATCH,
    )
    sort_keys = raw_output.get("sort_keys", False)
    if not isinstance(sort_keys, bool):
        raise PipelineError(
            f"{source}: output.sort_keys 必须是布尔值",
            code=ErrorCode.TYPE_MISMATCH,
        )

    return PipelineConfig(
        version=CONFIG_VERSION,
        stages=stages,
        output=OutputConfig(indent=indent, sort_keys=sort_keys),
        source=source,
    )


def parse_stage(raw_stage: Any, label: str, source: Path) -> StageConfig:
    """校验并归一化单个阶段配置。"""
    if not isinstance(raw_stage, dict):
        raise PipelineError(
            f"{source}: {label} 必须是对象",
            code=ErrorCode.TYPE_MISMATCH,
        )
    reject_unknown_keys(
        raw_stage, {"name", "type", "params", "depends_on"}, label, source
    )

    name = raw_stage.get("name")
    if not isinstance(name, str) or not name.strip():
        raise PipelineError(
            f"{source}: {label}.name 必须是非空且无首尾空白的字符串",
            code=ErrorCode.TYPE_MISMATCH,
        )
    if name != name.strip() or any(character.isspace() for character in name):
        raise PipelineError(
            f"{source}: {label}.name 不能包含空白字符或首尾空白",
            code=ErrorCode.TYPE_MISMATCH,
        )

    stage_type = raw_stage.get("type")
    if not isinstance(stage_type, str) or not stage_type.strip():
        raise PipelineError(
            f"{source}: {label}.type 必须是非空字符串",
            code=ErrorCode.TYPE_MISMATCH,
        )
    if stage_type not in SUPPORTED_STAGE_TYPES:
        supported = ", ".join(repr(item) for item in sorted(SUPPORTED_STAGE_TYPES))
        raise PipelineError(
            f"{source}: {label}.type 仅支持 {supported}，实际为 {stage_type!r}",
            code=ErrorCode.UNKNOWN_OPERATION,
            hint="请检查拼写，或改用已注册的内置操作。",
        )

    return StageConfig(
        name=name,
        type=stage_type,
        params=parse_params(raw_stage.get("params", {}), f"{label}.params", source),
        depends_on=parse_depends_on(
            raw_stage.get("depends_on", []), name, f"{label}.depends_on", source
        ),
    )


def parse_params(value: Any, label: str, source: Path) -> Mapping[str, Any]:
    """校验操作参数对象，并冻结为只读映射。"""
    if value is None:
        value = {}
    if not isinstance(value, dict):
        raise PipelineError(
            f"{source}: {label} 必须是对象",
            code=ErrorCode.TYPE_MISMATCH,
        )
    non_string = sorted((key for key in value if not isinstance(key, str)), key=repr)
    if non_string:
        raise PipelineError(
            f"{source}: {label} 包含非字符串参数名: "
            + ", ".join(repr(key) for key in non_string),
            code=ErrorCode.TYPE_MISMATCH,
        )
    return MappingProxyType(dict(value))


def parse_depends_on(
    value: Any,
    stage_name: str,
    label: str,
    source: Path,
) -> tuple[str, ...]:
    """校验依赖名称列表，拒绝自依赖与重复依赖。"""
    if value is None:
        value = []
    if isinstance(value, (str, bytes)) or not isinstance(value, list):
        raise PipelineError(
            f"{source}: {label} 必须是阶段名称数组",
            code=ErrorCode.TYPE_MISMATCH,
        )

    dependencies: list[str] = []
    for dependency in value:
        if (
            not isinstance(dependency, str)
            or not dependency.strip()
            or dependency != dependency.strip()
        ):
            raise PipelineError(
                f"{source}: {label} 必须是非空且无首尾空白的字符串",
                code=ErrorCode.TYPE_MISMATCH,
            )
        if any(character.isspace() for character in dependency):
            raise PipelineError(
                f"{source}: {label} 不能包含空白字符",
                code=ErrorCode.TYPE_MISMATCH,
            )
        if dependency == stage_name:
            raise PipelineError(
                f"{source}: {label} 不能依赖阶段自身 {stage_name!r}",
                code=ErrorCode.CIRCULAR_DEPENDENCY,
            )
        if dependency in dependencies:
            raise PipelineError(
                f"{source}: {label} 存在重复依赖 {dependency!r}",
                code=ErrorCode.DUPLICATE_STEP,
            )
        dependencies.append(dependency)
    return tuple(dependencies)


def reject_unknown_keys(
    mapping: dict[str, Any],
    allowed: set[str],
    label: str,
    source: Path,
) -> None:
    """拒绝未知字段；对非字符串 JSON 键也给出明确诊断。"""
    non_string = sorted((key for key in mapping if not isinstance(key, str)), key=repr)
    if non_string:
        raise PipelineError(
            f"{source}: {label} 包含非字符串字段名: "
            + ", ".join(repr(key) for key in non_string),
            code=ErrorCode.TYPE_MISMATCH,
        )
    unknown = sorted(set(mapping) - allowed)
    if unknown:
        raise PipelineError(
            f"{source}: {label} 包含未知字段: {', '.join(unknown)}",
            code=ErrorCode.TYPE_MISMATCH,
        )


def validate_stage(stage: StageConfig, registry: StepRegistry | None = None) -> None:
    """校验单个阶段配置；registry 存在时同时检查操作是否已注册。"""
    if not isinstance(stage, StageConfig):
        raise PipelineError(
            "管线阶段必须是 StageConfig 实例",
            code=ErrorCode.TYPE_MISMATCH,
        )
    if not isinstance(stage.name, str) or not stage.name.strip():
        raise PipelineError(
            "阶段名称必须是非空字符串",
            code=ErrorCode.TYPE_MISMATCH,
        )
    if any(character.isspace() for character in stage.name):
        raise PipelineError(
            f"阶段名称 {stage.name!r} 不能包含空白字符",
            code=ErrorCode.TYPE_MISMATCH,
        )
    if not isinstance(stage.type, str) or not stage.type.strip():
        raise PipelineError(
            f"阶段 {stage.name!r} 的类型必须是非空字符串",
            code=ErrorCode.TYPE_MISMATCH,
        )
    if not isinstance(stage.params, Mapping):
        raise PipelineError(
            f"阶段 {stage.name!r} 的参数必须是对象",
            code=ErrorCode.TYPE_MISMATCH,
        )

    if registry is not None:
        supported = registry.supports(stage.type)
    else:
        supported = stage.type in SUPPORTED_STAGE_TYPES
    if not supported:
        raise PipelineError(
            f"阶段 {stage.name!r} 的操作 {stage.type!r} 未注册或不受支持",
            code=ErrorCode.UNKNOWN_OPERATION,
            hint="请使用 --help 或文档列出的内置操作，或先注册自定义操作。",
        )


def validate_dependencies(stages: Sequence[StageConfig]) -> None:
    """校验阶段名称、依赖类型、缺失依赖与循环依赖。"""
    if isinstance(stages, (str, bytes)) or not isinstance(stages, Sequence):
        raise PipelineError(
            "管线阶段序列必须是元组",
            code=ErrorCode.TYPE_MISMATCH,
        )

    by_name: dict[str, tuple[int, StageConfig]] = {}
    for index, stage in enumerate(stages):
        if not isinstance(stage, StageConfig):
            raise PipelineError(
                f"索引 {index} 处的阶段必须是 StageConfig 实例",
                code=ErrorCode.TYPE_MISMATCH,
            )
        name = stage.name
        if not isinstance(name, str) or not name.strip():
            raise PipelineError(
                f"索引 {index} 处的阶段名称必须是非空字符串",
                code=ErrorCode.TYPE_MISMATCH,
            )
        if name in by_name:
            raise PipelineError(
                f"阶段名称 {name!r} 名称不能重复（索引 {index}）",
                code=ErrorCode.DUPLICATE_STEP,
                hint="每个阶段 id 必须唯一，依赖只能引用唯一的阶段名称。",
            )

        dependencies = stage.depends_on
        if isinstance(dependencies, (str, bytes)) or not isinstance(dependencies, tuple):
            raise PipelineError(
                f"阶段 {name!r} 的 depends_on 必须是名称元组",
                code=ErrorCode.TYPE_MISMATCH,
            )
        seen: set[str] = set()
        for dependency in dependencies:
            if not isinstance(dependency, str) or not dependency.strip():
                raise PipelineError(
                    f"阶段 {name!r} 的依赖名称必须是非空字符串",
                    code=ErrorCode.TYPE_MISMATCH,
                )
            if dependency == name:
                raise PipelineError(
                    f"阶段 {name!r} 不能依赖自身",
                    code=ErrorCode.CIRCULAR_DEPENDENCY,
                )
            if dependency in seen:
                raise PipelineError(
                    f"阶段 {name!r} 的依赖名称不能重复",
                    code=ErrorCode.DUPLICATE_STEP,
                )
            seen.add(dependency)
        by_name[name] = (index, stage)

    dependents: dict[str, list[str]] = {name: [] for name in by_name}
    indegree: dict[str, int] = {}
    for stage in stages:
        for dependency in stage.depends_on:
            if dependency not in by_name:
                raise PipelineError(
                    f"阶段 {stage.name!r} 依赖的阶段 {dependency!r} 不存在",
                    code=ErrorCode.MISSING_DEPENDENCY,
                    hint="请检查 depends_on 中的名称拼写，或补上缺失的阶段。",
                )
            dependents[dependency].append(stage.name)
        indegree[stage.name] = len(stage.depends_on)

    ready = [
        (index, name)
        for name, (index, _) in by_name.items()
        if indegree[name] == 0
    ]
    heapq.heapify(ready)
    visited = 0
    while ready:
        _, name = heapq.heappop(ready)
        visited += 1
        for dependent in dependents[name]:
            indegree[dependent] -= 1
            if indegree[dependent] == 0:
                heapq.heappush(ready, (by_name[dependent][0], dependent))

    if visited != len(stages):
        blocked = sorted(name for name, degree in indegree.items() if degree > 0)
        raise PipelineError(
            f"管线阶段存在循环依赖: {', '.join(blocked)}",
            code=ErrorCode.CIRCULAR_DEPENDENCY,
            hint="请移除环上的某条依赖，使阶段形成单向链。",
        )


def validate_pipeline_config(
    config: PipelineConfig,
    registry: StepRegistry | None = None,
) -> None:
    """校验完整管线配置：版本、阶段类型、名称唯一性与依赖关系。"""
    if not isinstance(config, PipelineConfig):
        raise PipelineError(
            "管线配置必须是 PipelineConfig 实例",
            code=ErrorCode.TYPE_MISMATCH,
        )
    if config.version != CONFIG_VERSION or isinstance(config.version, bool):
        raise PipelineError(
            f"不支持的管线配置版本: {config.version!r}",
            code=ErrorCode.TYPE_MISMATCH,
        )
    if not isinstance(config.stages, tuple):
        raise PipelineError(
            "管线阶段序列必须是元组",
            code=ErrorCode.TYPE_MISMATCH,
        )

    for stage in config.stages:
        validate_stage(stage, registry)
    validate_dependencies(config.stages)


__all__ = [
    "parse_config",
    "parse_depends_on",
    "parse_params",
    "parse_stage",
    "reject_unknown_keys",
    "validate_dependencies",
    "validate_pipeline_config",
    "validate_stage",
]
