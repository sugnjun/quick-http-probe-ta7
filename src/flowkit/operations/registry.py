"""操作注册表：按名称管理内置 JSON 操作的处理函数。"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from ..errors import PipelineError

# 操作处理函数接收当前值、已校验的参数与执行上下文。
OperationHandler = Callable[[Any, Mapping[str, Any], Any], Any]


@dataclass(frozen=True, slots=True)
class OperationDefinition:
    """单个操作的定义，可直接调用。"""

    name: str
    handler: OperationHandler

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise PipelineError("操作名称必须是非空字符串")
        if not callable(self.handler):
            raise PipelineError(f"操作 {self.name!r} 的处理函数不可调用")

    def __call__(
        self,
        payload: Any,
        params: Mapping[str, Any] | None = None,
        context: Any = None,
    ) -> Any:
        """执行操作；缺少参数时按空对象处理。"""
        return self.handler(payload, params if params is not None else {}, context)


class OperationRegistry:
    """按名称注册、查询操作处理函数。"""

    def __init__(self) -> None:
        self._definitions: dict[str, OperationDefinition] = {}

    def register(
        self,
        name: str,
        handler: OperationHandler,
        *,
        overwrite: bool = False,
    ) -> OperationDefinition:
        """注册操作；默认拒绝重复名称。"""
        definition = OperationDefinition(name, handler)
        if definition.name in self._definitions and not overwrite:
            raise PipelineError(f"操作 {definition.name!r} 已注册")
        self._definitions[definition.name] = definition
        return definition

    def get(self, name: str) -> OperationDefinition:
        """查询操作定义，未注册时抛出 PipelineError。"""
        try:
            return self._definitions[name]
        except (KeyError, TypeError) as exc:
            raise PipelineError(f"操作 {name!r} 未注册") from exc

    def supports(self, name: object) -> bool:
        """判断操作是否可用。"""
        return isinstance(name, str) and name in self._definitions

    def names(self) -> tuple[str, ...]:
        """按注册顺序返回操作名称。"""
        return tuple(self._definitions)

    def items(self) -> tuple[tuple[str, OperationDefinition], ...]:
        """按注册顺序返回名称与定义的键值对。"""
        return tuple(self._definitions.items())

    def __contains__(self, name: object) -> bool:
        return self.supports(name)

    def __len__(self) -> int:
        return len(self._definitions)
