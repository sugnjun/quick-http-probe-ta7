"""内置操作单元测试：filter、map、rename 与操作注册表。"""

from __future__ import annotations

import unittest

from flowkit.errors import PipelineError
from flowkit.operations import (
    OperationRegistry,
    create_operation_registry,
    filter_handler,
    map_handler,
    rename_handler,
)


class OperationRegistryTests(unittest.TestCase):
    def test_create_operation_registry(self) -> None:
        registry = create_operation_registry()
        self.assertEqual(registry.names(), ("filter", "map", "rename"))
        self.assertEqual(len(registry), 3)
        self.assertIn("filter", registry)
        self.assertFalse(registry.supports("unknown"))

    def test_register_and_lookup(self) -> None:
        registry = OperationRegistry()
        definition = registry.register("noop", lambda value, params, ctx: value)
        self.assertEqual(definition.name, "noop")
        self.assertIs(definition("value"), "value")
        with self.assertRaisesRegex(PipelineError, "已注册"):
            registry.register("noop", lambda value, params, ctx: value)
        registry.register("noop", lambda value, params, ctx: None, overwrite=True)
        self.assertIsNone(registry.get("noop")("value"))

    def test_get_unknown_raises(self) -> None:
        with self.assertRaisesRegex(PipelineError, "未注册"):
            OperationRegistry().get("missing")

    def test_invalid_definition(self) -> None:
        with self.assertRaises(PipelineError):
            OperationRegistry().register("", lambda value, params, ctx: value)


class FilterOperationTests(unittest.TestCase):
    def test_filter_by_equals(self) -> None:
        items = [
            {"name": "a", "enabled": True},
            {"name": "b", "enabled": False},
        ]
        result = filter_handler(items, {"field": "enabled", "equals": True})
        self.assertEqual(result, [{"name": "a", "enabled": True}])
        self.assertEqual(len(items), 2)  # 输入未被修改

    def test_filter_by_nested_field_and_comparison(self) -> None:
        items = [
            {"user": {"age": 20}},
            {"user": {"age": 35}},
            {"user": {}},
        ]
        result = filter_handler(items, {"field": "user.age", "ge": 30})
        self.assertEqual(result, [{"user": {"age": 35}}])

    def test_filter_exists(self) -> None:
        items = [{"a": 1}, {"b": 2}]
        self.assertEqual(
            filter_handler(items, {"field": "a", "exists": True}), [{"a": 1}]
        )
        self.assertEqual(
            filter_handler(items, {"field": "a", "exists": False}), [{"b": 2}]
        )

    def test_filter_in_and_not_equals(self) -> None:
        items = [{"status": "new"}, {"status": "done"}, {"status": "open"}]
        self.assertEqual(
            filter_handler(items, {"field": "status", "in": ["new", "open"]}),
            [{"status": "new"}, {"status": "open"}],
        )
        self.assertEqual(
            filter_handler(items, {"field": "status", "not_equals": "done"}),
            [{"status": "new"}, {"status": "open"}],
        )

    def test_filter_rejects_invalid_params(self) -> None:
        items = [{"a": 1}]
        with self.assertRaisesRegex(PipelineError, "参数必须是对象"):
            filter_handler(items, "bad")
        with self.assertRaisesRegex(PipelineError, "field"):
            filter_handler(items, {"equals": 1})
        with self.assertRaisesRegex(PipelineError, "必须且只能"):
            filter_handler(items, {"field": "a"})
        with self.assertRaisesRegex(PipelineError, "必须且只能"):
            filter_handler(items, {"field": "a", "equals": 1, "lt": 2})
        with self.assertRaisesRegex(PipelineError, "exists"):
            filter_handler(items, {"field": "a", "exists": "yes"})
        with self.assertRaisesRegex(PipelineError, "in 参数"):
            filter_handler(items, {"field": "a", "in": "abc"})
        with self.assertRaisesRegex(PipelineError, "ge 参数"):
            filter_handler(items, {"field": "a", "ge": True})

    def test_filter_rejects_invalid_payload(self) -> None:
        with self.assertRaisesRegex(PipelineError, "数组"):
            filter_handler({"a": 1}, {"field": "a", "equals": 1})
        with self.assertRaisesRegex(PipelineError, "对象"):
            filter_handler([1, 2], {"field": "a", "equals": 1})


class MapOperationTests(unittest.TestCase):
    def test_map_with_default_and_drop(self) -> None:
        items = [{"user": {"name": "Ada"}}, {"user": {}}, {}]
        result = map_handler(
            items,
            {"field": "user.name", "to": "username", "default": "anon", "drop": False},
        )
        self.assertEqual(
            result,
            [
                {"user": {"name": "Ada"}, "username": "Ada"},
                {"user": {}, "username": "anon"},
                {"username": "anon"},
            ],
        )
        self.assertEqual(items[0], {"user": {"name": "Ada"}})

    def test_map_drop_source(self) -> None:
        items = [{"user": {"name": "Ada"}}]
        result = map_handler(items, {"field": "user.name", "to": "username", "drop": True})
        self.assertEqual(result, [{"user": {}, "username": "Ada"}])

    def test_map_missing_field_without_default(self) -> None:
        with self.assertRaisesRegex(PipelineError, "找不到字段"):
            map_handler([{"a": 1}], {"field": "b", "to": "c"})

    def test_map_rejects_invalid_params(self) -> None:
        with self.assertRaisesRegex(PipelineError, "to"):
            map_handler([{"a": 1}], {"field": "a"})
        with self.assertRaisesRegex(PipelineError, "drop"):
            map_handler([{"a": 1}], {"field": "a", "to": "b", "drop": "yes"})

    def test_map_rejects_invalid_payload(self) -> None:
        with self.assertRaisesRegex(PipelineError, "数组"):
            map_handler(1, {"field": "a", "to": "b"})
        with self.assertRaisesRegex(PipelineError, "对象"):
            map_handler([1], {"field": "a", "to": "b"})


class RenameOperationTests(unittest.TestCase):
    def test_rename_object(self) -> None:
        item = {"id": 1, "name": "Ada"}
        result = rename_handler(item, {"mapping": {"id": "user_id"}})
        self.assertEqual(result, {"user_id": 1, "name": "Ada"})
        self.assertEqual(item, {"id": 1, "name": "Ada"})

    def test_rename_array(self) -> None:
        items = [{"id": 1}, {"id": 2}]
        result = rename_handler(items, {"mapping": {"id": "user_id"}})
        self.assertEqual(result, [{"user_id": 1}, {"user_id": 2}])

    def test_rename_missing_field_is_ignored(self) -> None:
        self.assertEqual(
            rename_handler({"name": "Ada"}, {"mapping": {"id": "user_id"}}),
            {"name": "Ada"},
        )

    def test_rejects_invalid_mapping(self) -> None:
        with self.assertRaisesRegex(PipelineError, "mapping"):
            rename_handler({}, {})
        with self.assertRaisesRegex(PipelineError, "mapping"):
            rename_handler({}, {"mapping": {"a": ""}})
        with self.assertRaisesRegex(PipelineError, "目标名称不能重复"):
            rename_handler({"a": 1, "b": 2}, {"mapping": {"a": "x", "b": "x"}})

    def test_rejects_existing_target(self) -> None:
        with self.assertRaisesRegex(PipelineError, "已存在"):
            rename_handler({"a": 1, "b": 2}, {"mapping": {"a": "b"}})

    def test_rejects_invalid_payload(self) -> None:
        with self.assertRaisesRegex(PipelineError, "对象或对象数组"):
            rename_handler(1, {"mapping": {"a": "b"}})
        with self.assertRaisesRegex(PipelineError, "对象"):
            rename_handler([1], {"mapping": {"a": "b"}})


if __name__ == "__main__":
    unittest.main()
