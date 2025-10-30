"""内置 JSON 操作与操作注册表。"""

from __future__ import annotations

from .builtins import filter_handler, map_handler, rename_handler
from .registry import OperationDefinition, OperationHandler, OperationRegistry


def create_operation_registry() -> OperationRegistry:
    """创建包含 filter、map、rename 的操作注册表。"""
    registry = OperationRegistry()
    registry.register("filter", filter_handler)
    registry.register("map", map_handler)
    registry.register("rename", rename_handler)
    return registry


def register_operations(registry: OperationRegistry) -> OperationRegistry:
    """把内置操作注册到给定注册表，已存在时以内置实现覆盖。"""
    for name, definition in create_operation_registry().items():
        registry.register(name, definition.handler, overwrite=True)
    return registry


__all__ = [
    "OperationDefinition",
    "OperationHandler",
    "OperationRegistry",
    "create_operation_registry",
    "filter_handler",
    "map_handler",
    "register_operations",
    "rename_handler",
]
