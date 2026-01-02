"""管线步骤注册中心。"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Callable

from ..errors import PipelineError
from ..operations import create_operation_registry

StepHandler = Callable[[Any, "StepContext"], Any]


@dataclass(frozen=True, slots=True)
class StepContext:
    """传递给步骤处理函数的执行上下文。"""

    index: int
    name: str
    step_type: str
    logger: Any
    params: Mapping[str, Any] = field(default_factory=dict)
    outputs: Mapping[str, Any] = field(default_factory=dict)


class StepDefinition:
    """已注册步骤类型的定义。"""

    __slots__ = ("step_type", "handler")

    def __init__(self, step_type: str, handler: StepHandler) -> None:
        if not isinstance(step_type, str) or not step_type.strip():
            raise PipelineError("步骤类型必须是非空字符串")
        if not callable(handler):
            raise PipelineError(f"步骤类型 {step_type!r} 的处理函数不可调用")
        self.step_type = step_type
        self.handler = handler

    def __repr__(self) -> str:
        return f"StepDefinition(step_type={self.step_type!r})"


class StepRegistry:
    """按类型名称管理步骤处理函数，支持运行时注册与查询。"""

    def __init__(self) -> None:
        self._definitions: dict[str, StepDefinition] = {}

    def register(
        self,
        step_type: str,
        handler: StepHandler,
        *,
        overwrite: bool = False,
    ) -> StepDefinition:
        """注册一个步骤类型；默认拒绝重复注册。"""
        definition = StepDefinition(step_type, handler)
        if definition.step_type in self._definitions and not overwrite:
            raise PipelineError(f"步骤类型 {definition.step_type!r} 已注册")
        self._definitions[definition.step_type] = definition
        return definition

    def step(self, step_type: str, *, overwrite: bool = False) -> Callable[[StepHandler], StepHandler]:
        """以装饰器形式注册步骤处理函数。"""

        def decorator(handler: StepHandler) -> StepHandler:
            self.register(step_type, handler, overwrite=overwrite)
            return handler

        return decorator

    def unregister(self, step_type: str) -> None:
        """移除已注册的步骤类型。"""
        if step_type not in self._definitions:
            raise PipelineError(f"步骤类型 {step_type!r} 未注册")
        del self._definitions[step_type]

    def get(self, step_type: str) -> StepDefinition:
        """查询步骤定义，未注册时抛出 PipelineError。"""
        try:
            return self._definitions[step_type]
        except KeyError as exc:
            raise PipelineError(f"步骤类型 {step_type!r} 未注册") from exc

    def supports(self, step_type: str) -> bool:
        """判断步骤类型是否可用。"""
        return step_type in self._definitions

    def types(self) -> tuple[str, ...]:
        """返回已注册的步骤类型名称。"""
        return tuple(self._definitions)

    def __contains__(self, step_type: object) -> bool:
        return isinstance(step_type, str) and step_type in self._definitions

    def __len__(self) -> int:
        return len(self._definitions)


def noop_handler(payload: Any, context: StepContext) -> Any:
    """原样返回输入值的 no-op 步骤处理函数。"""
    return payload


def register_builtin_operations(registry: StepRegistry) -> StepRegistry:
    """把内置 JSON 操作适配为管线步骤并注册。"""
    for name, definition in create_operation_registry().items():

        def adapted(
            payload: Any,
            context: StepContext | None,
            *,
            _definition: Any = definition,
        ) -> Any:
            params = getattr(context, "params", {}) or {}
            return _definition(payload, params, context)

        registry.register(name, adapted, overwrite=True)
    return registry


def create_default_registry() -> StepRegistry:
    """创建包含 noop 与内置 JSON 操作的注册中心。"""
    registry = StepRegistry()
    registry.register("noop", noop_handler)
    return register_builtin_operations(registry)
