"""端到端测试：配置解析、依赖执行顺序与内置操作管线。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from flowkit.config import load_config
from flowkit.errors import ConfigError, PipelineError
from flowkit.models import PipelineConfig, StageConfig
from flowkit.pipeline import execute_pipeline, load_pipeline


def make_config(*stages: StageConfig) -> PipelineConfig:
    return PipelineConfig(
        version=1,
        stages=tuple(stages),
        output=__import__("flowkit").OutputConfig(),
        source=Path("test.json"),
    )


class DependencyExecutionTests(unittest.TestCase):
    def test_operations_pipeline_transforms_payload(self) -> None:
        config = make_config(
            StageConfig(
                name="enabled_only",
                type="filter",
                params={"field": "enabled", "equals": True},
            ),
            StageConfig(
                name="rename_id",
                type="rename",
                params={"mapping": {"id": "user_id"}},
                depends_on=("enabled_only",),
            ),
        )
        payload = [
            {"id": 1, "enabled": True},
            {"id": 2, "enabled": False},
        ]

        result = execute_pipeline(payload, config)

        self.assertTrue(result.success)
        self.assertEqual(
            result.raise_for_error(), [{"user_id": 1, "enabled": True}]
        )
        self.assertEqual(
            [step.name for step in result.steps], ["enabled_only", "rename_id"]
        )

    def test_dependency_order_overrides_declaration_order(self) -> None:
        executed: list[str] = []

        def recorder(value: object, context: object) -> object:
            executed.append(context.name)  # type: ignore[attr-defined]
            return value

        from flowkit.pipeline import StepRegistry

        registry = StepRegistry()
        registry.register("noop", lambda value, ctx: value)
        registry.register("record", recorder)
        config = make_config(
            StageConfig(name="second", type="record", depends_on=("first",)),
            StageConfig(name="first", type="record"),
        )

        result = execute_pipeline({}, config, registry=registry)

        self.assertTrue(result.success)
        self.assertEqual(executed, ["first", "second"])

    def test_cycle_is_reported_as_load_failure(self) -> None:
        config = make_config(
            StageConfig(name="a", type="noop", depends_on=("b",)),
            StageConfig(name="b", type="noop", depends_on=("a",)),
        )
        result = execute_pipeline({}, config)
        self.assertFalse(result.success)
        self.assertIsInstance(result.error, PipelineError)
        self.assertIn("循环依赖", str(result.error))

    def test_context_exposes_previous_outputs(self) -> None:
        seen: list[dict] = []

        def inspect(value: object, context: object) -> object:
            seen.append(dict(context.outputs))  # type: ignore[attr-defined]
            return value

        from flowkit.pipeline import StepRegistry

        registry = StepRegistry()
        registry.register("noop", lambda value, ctx: value)
        registry.register("inspect", inspect)
        config = make_config(
            StageConfig(name="first", type="noop"),
            StageConfig(name="second", type="inspect", depends_on=("first",)),
        )

        result = execute_pipeline("payload", config, registry=registry)

        self.assertTrue(result.success)
        self.assertEqual(seen, [{}, {"first": "payload"}])

    def test_loaded_steps_carry_params(self) -> None:
        config = make_config(
            StageConfig(name="filter", type="filter", params={"field": "a", "equals": 1})
        )
        steps = load_pipeline(config)
        self.assertEqual(dict(steps[0].params), {"field": "a", "equals": 1})


class ConfigDependencyTests(unittest.TestCase):
    def write_config(self, raw: dict) -> Path:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / "config.json"
        path.write_text(json.dumps(raw), encoding="utf-8")
        return path

    def test_loads_operations_and_dependencies(self) -> None:
        path = self.write_config(
            {
                "version": 1,
                "pipeline": [
                    {
                        "name": "filter",
                        "type": "filter",
                        "params": {"field": "enabled", "equals": True},
                    },
                    {
                        "name": "map",
                        "type": "map",
                        "params": {"field": "id", "to": "user_id"},
                        "depends_on": ["filter"],
                    },
                ],
                "output": {"indent": 2},
            }
        )
        config = load_config(path)
        self.assertEqual([stage.name for stage in config.stages], ["filter", "map"])
        self.assertEqual(config.stages[1].depends_on, ("filter",))
        self.assertEqual(dict(config.stages[0].params)["field"], "enabled")

    def test_rejects_unknown_dependency(self) -> None:
        path = self.write_config(
            {
                "version": 1,
                "pipeline": [
                    {"name": "a", "type": "noop", "depends_on": ["missing"]}
                ],
                "output": {},
            }
        )
        with self.assertRaisesRegex(ConfigError, "不存在"):
            load_config(path)

    def test_rejects_self_dependency(self) -> None:
        path = self.write_config(
            {
                "version": 1,
                "pipeline": [{"name": "a", "type": "noop", "depends_on": ["a"]}],
                "output": {},
            }
        )
        with self.assertRaisesRegex(ConfigError, "不能依赖"):
            load_config(path)

    def test_rejects_invalid_params(self) -> None:
        path = self.write_config(
            {
                "version": 1,
                "pipeline": [
                    {"name": "filter", "type": "filter", "params": [1, 2]}
                ],
                "output": {},
            }
        )
        with self.assertRaisesRegex(ConfigError, "必须是对象"):
            load_config(path)

    def test_rejects_invalid_depends_on(self) -> None:
        path = self.write_config(
            {
                "version": 1,
                "pipeline": [{"name": "a", "type": "noop", "depends_on": "bad"}],
                "output": {},
            }
        )
        with self.assertRaisesRegex(ConfigError, "必须是阶段名称数组"):
            load_config(path)

    def test_example_config_is_valid(self) -> None:
        example = Path(__file__).resolve().parents[1] / "examples" / "basic_pipeline.json"
        config = load_config(example)
        self.assertEqual(len(config.stages), 3)
        result = execute_pipeline(
            [
                {"id": 1, "enabled": True, "user": {"name": "Ada"}},
                {"id": 2, "enabled": False, "user": {"name": "Bob"}},
            ],
            config,
        )
        self.assertTrue(result.success)
        self.assertEqual(
            result.raise_for_error(),
            [{"user_id": 1, "username": "Ada", "enabled": True}],
        )


if __name__ == "__main__":
    unittest.main()
