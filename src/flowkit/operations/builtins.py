"""内置 JSON 操作：filter、map、rename。

所有操作都会先校验参数，再处理数据；遇到非法输入统一抛出 PipelineError，
由管线执行器包装为带阶段信息的诊断结果。操作不会修改传入的数据结构。
"""

from __future__ import annotations

import copy
import operator
from collections.abc import Callable, Mapping
from typing import Any

from ..errors import PipelineError

_MISSING = object()

_COMPARISONS: dict[str, Callable[[Any, Any], bool]] = {
    "gt": operator.gt,
    "ge": operator.ge,
    "lt": operator.lt,
    "le": operator.le,
}
_CRITERIA = ("equals", "not_equals", "in", "exists", "gt", "ge", "lt", "le")


def _require_params(params: Any, operation: str) -> Mapping[str, Any]:
    if not isinstance(params, Mapping):
        raise PipelineError(f"{operation} 操作的参数必须是对象")
    return params


def _required_string(params: Mapping[str, Any], key: str, operation: str) -> str:
    value = params.get(key)
    if not isinstance(value, str) or not value.strip():
        raise PipelineError(f"{operation} 操作的 {key} 参数必须是非空字符串")
    return value


def _require_items(payload: Any, operation: str) -> list[Any]:
    if not isinstance(payload, list):
        raise PipelineError(
            f"{operation} 操作要求输入为数组，实际为 {type(payload).__name__}"
        )
    return payload


def _require_objects(items: list[Any], operation: str) -> list[Mapping[str, Any]]:
    result: list[Mapping[str, Any]] = []
    for index, item in enumerate(items):
        if not isinstance(item, Mapping):
            raise PipelineError(f"{operation} 操作要求第 {index} 个元素为对象")
        result.append(item)
    return result


def _get_path(item: Mapping[str, Any], path: str) -> Any:
    """按点分路径读取字段；字段不存在时返回内部哨兵值。"""
    current: Any = item
    for part in path.split("."):
        if not isinstance(current, Mapping) or part not in current:
            return _MISSING
        current = current[part]
    return current


def _set_path(item: dict[str, Any], path: str, value: Any) -> None:
    """按点分路径写入字段，必要时创建中间对象。"""
    parts = path.split(".")
    current = item
    for part in parts[:-1]:
        nested = current.get(part)
        if not isinstance(nested, dict):
            nested = {}
            current[part] = nested
        current = nested
    current[parts[-1]] = value


def _delete_path(item: dict[str, Any], path: str) -> None:
    """按点分路径删除字段；路径不存在时静默跳过。"""
    parts = path.split(".")
    current: Any = item
    for part in parts[:-1]:
        if not isinstance(current, dict) or part not in current:
            return
        current = current[part]
    if isinstance(current, dict):
        current.pop(parts[-1], None)


def _matches(value: Any, criterion: str, expected: Any) -> bool:
    if criterion == "exists":
        return (value is not _MISSING) is expected
    if value is _MISSING:
        return False
    if criterion == "equals":
        return value == expected
    if criterion == "not_equals":
        return value != expected
    if criterion == "in":
        try:
            return value in expected
        except TypeError:
            return False
    try:
        return bool(_COMPARISONS[criterion](value, expected))
    except TypeError as exc:
        raise PipelineError(f"filter 操作无法比较字段值: {exc}") from exc


def filter_handler(payload: Any, params: Any, context: Any = None) -> list[Any]:
    """按字段条件筛选对象数组，返回保留元素的新列表。"""
    params = _require_params(params, "filter")
    field = _required_string(params, "field", "filter")
    present = [name for name in _CRITERIA if name in params]
    if len(present) != 1:
        expected = ", ".join(_CRITERIA)
        raise PipelineError(
            f"filter 操作必须且只能指定一个筛选条件（{expected}），实际为 {present or []}"
        )

    criterion = present[0]
    expected = params[criterion]
    if criterion == "exists" and not isinstance(expected, bool):
        raise PipelineError("filter 操作的 exists 参数必须是布尔值")
    if criterion == "in" and not isinstance(expected, (list, tuple)):
        raise PipelineError("filter 操作的 in 参数必须是数组")
    if criterion in _COMPARISONS and (
        isinstance(expected, bool) or not isinstance(expected, (int, float))
    ):
        raise PipelineError(f"filter 操作的 {criterion} 参数必须是数字")

    items = _require_items(payload, "filter")
    _require_objects(items, "filter")
    return [
        item
        for item in items
        if _matches(_get_path(item, field), criterion, expected)
    ]


def map_handler(payload: Any, params: Any, context: Any = None) -> list[Any]:
    """把每个对象的源字段映射到目标字段，返回新的对象数组。"""
    params = _require_params(params, "map")
    field = _required_string(params, "field", "map")
    target = _required_string(params, "to", "map")
    drop = params.get("drop", False)
    if not isinstance(drop, bool):
        raise PipelineError("map 操作的 drop 参数必须是布尔值")
    has_default = "default" in params
    default = params.get("default")

    items = _require_items(payload, "map")
    _require_objects(items, "map")
    result: list[Any] = []
    for index, item in enumerate(items):
        copied = copy.deepcopy(dict(item))
        value = _get_path(copied, field)
        if value is _MISSING:
            if not has_default:
                raise PipelineError(
                    f"map 操作在第 {index} 个元素中找不到字段 {field!r}"
                )
            value = default
        _set_path(copied, target, copy.deepcopy(value))
        if drop:
            _delete_path(copied, field)
        result.append(copied)
    return result


def _rename_one(item: Mapping[str, Any], mapping: Mapping[str, str]) -> dict[str, Any]:
    copied = copy.deepcopy(dict(item))
    moving = {
        old: copied[old]
        for old in mapping
        if old in copied and old != mapping[old]
    }
    for old in moving:
        del copied[old]
    for old, new in mapping.items():
        if old in moving:
            if new in copied:
                raise PipelineError(f"rename 操作的目标字段 {new!r} 已存在")
            copied[new] = moving[old]
    return copied


def rename_handler(payload: Any, params: Any, context: Any = None) -> Any:
    """重命名对象或对象数组中的字段，未命中的字段保持不变。"""
    params = _require_params(params, "rename")
    mapping = params.get("mapping")
    if not isinstance(mapping, Mapping) or not mapping:
        raise PipelineError("rename 操作的 mapping 参数必须是非空对象")

    normalized: dict[str, str] = {}
    for old, new in mapping.items():
        if (
            not isinstance(old, str)
            or not old.strip()
            or not isinstance(new, str)
            or not new.strip()
        ):
            raise PipelineError("rename 操作的 mapping 键和值必须是非空字符串")
        normalized[old] = new
    if len(set(normalized.values())) != len(normalized):
        raise PipelineError("rename 操作的 mapping 目标名称不能重复")

    if isinstance(payload, Mapping):
        return _rename_one(payload, normalized)
    if isinstance(payload, list):
        items = _require_objects(payload, "rename")
        return [_rename_one(item, normalized) for item in items]
    raise PipelineError(
        f"rename 操作要求输入为对象或对象数组，实际为 {type(payload).__name__}"
    )
