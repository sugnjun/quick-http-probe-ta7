"""管线执行管线测试：加载、校验、注册、执行与结果传播。"""

from __future__ import annotations

import io
import json
import logging
import unittest
from dataclasses import replace
from pathlib import Path

from flowkit.config import OutputConfig, PipelineConfig, StageConfig
from flowkit.errors import ConfigError, PipelineError
from flowkit.logging import StructuredFormatter, configure_logging
from flowkit.pipeline import (
    NoOpPipeline,
    PipelineExecutor,
    PipelineLoader,
    StepContext,
    StepRegistry,
    create_default_registry,
    execute_pipeline,
    load_pipeline,
    run_noop_pipeline,
)
from flowkit.result import Result, StepResult


def make_config(*stages: StageConfig) -> PipelineConfig:
    return PipelineConfig(
        version=1,
        stages=tuple(stages),
        output=OutputConfig(),
        source=Path("test-config.json"),
    )


def make_logger() -> tuple[logging.Logger, io.StringIO]:
    stream = io.StringIO()
    logger = configure_logging(logging.INFO, stream=stream)
    return logger, stream


class PipelineTests(unittest.TestCase):
    def test_preserves_object_identity(self) -> None:
        payload = {"b": [1, 2], "a": None}
        config = make_config(StageConfig(name="noop", type="noop"))

        result = run_noop_pipeline(payload, config)

        self.assertIsInstance(result, Result)
        self.assertTrue(result.success)
        self.assertIs(result.raise_for_error(), payload)
        self.assertIsNone(result.error)
        self.assertEqual(result.value, {"b": [1, 2], "a": None})
        self.assertEqual(len(result.steps), 1)
        self.assertEqual(result.steps[0].name, "noop")
        self.assertEqual(result.failed_step, None)
        self.assertGreaterEqual(result.steps[0].duration_ms, 0)

    def test_empty_pipeline_is_noop(self) -> None:
        result = run_noop_pipeline("text", make_config())

        self.assertTrue(result.success)
        self.assertEqual(result.raise_for_error(), "text")
        self.assertEqual(result.steps, ())

    def test_unsupported_stage_is_rejected_at_runtime(self) -> None:
        stage = replace(StageConfig(name="bad", type="noop"), type="transform")
        pipeline = NoOpPipeline(make_config(stage))

        with self.assertRaisesRegex(PipelineError, "不受支持"):
            pipeline.run({"value": 1}).raise_for_error()

    def test_result_raise_for_error_propagates_failure(self) -> None:
        error = PipelineError("boom")
        result = Result.failed(error)

        with self.assertRaises(PipelineError) as caught:
            result.raise_for_error()
        self.assertIs(caught.exception, error)

    def test_result_invariants(self) -> None:
        error = PipelineError("boom")
        with self.assertRaises(ValueError):
            Result(success=True, value=1, error=error)
        with self.assertRaises(ValueError):
            Result(success=False, error=None)
        with self.assertRaises(ValueError):
            Result.ok(1, duration_ms=-1)
        with self.assertRaises(ValueError):
            Result.ok(1, steps=("not-a-step",))  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            StepResult(0, "a", "noop", True, error=error)
        with self.assertRaises(ValueError):
            StepResult(0, "a", "noop", False)

    def test_result_to_dict_is_log_serializable(self) -> None:
        step = StepResult(0, "noop", "noop", True, value=1, duration_ms=1.2345)
        result = Result.ok(1, (step,), duration_ms=2.3456)

        payload = result.to_dict()
        self.assertEqual(json.loads(json.dumps(payload)), payload)
        self.assertEqual(payload["step_count"], 1)
        self.assertEqual(payload["steps"][0]["duration_ms"], 1.235)
        self.assertEqual(payload["duration_ms"], 2.346)


class RegistryTests(unittest.TestCase):
    def test_default_registry_supports_builtin_operations(self) -> None:
        registry = create_default_registry()
        self.assertEqual(registry.types(), ("noop", "filter", "map", "rename"))
        self.assertTrue(registry.supports("noop"))
        self.assertIn("noop", registry)
        self.assertEqual(len(registry), 4)
        self.assertIs(registry.get("noop").handler("value", None), "value")

    def test_register_lookup_and_unregister(self) -> None:
        registry = StepRegistry()

        @registry.step("double")
        def double(payload: object, context: StepContext) -> object:
            return payload * 2 if isinstance(payload, (int, float)) else payload

        self.assertTrue(registry.supports("double"))
        self.assertEqual(registry.get("double").handler(3, None), 6)
        with self.assertRaisesRegex(PipelineError, "已注册"):
            registry.register("double", double)
        registry.register("double", lambda payload, ctx: payload, overwrite=True)
        self.assertEqual(registry.get("double").handler(3, None), 3)

        registry.unregister("double")
        self.assertFalse(registry.supports("double"))
        with self.assertRaisesRegex(PipelineError, "未注册"):
            registry.unregister("double")

    def test_register_rejects_invalid_definitions(self) -> None:
        registry = StepRegistry()
        with self.assertRaisesRegex(PipelineError, "非空字符串"):
            registry.register("  ", lambda payload, ctx: payload)
        with self.assertRaisesRegex(PipelineError, "不可调用"):
            registry.register("bad", None)  # type: ignore[arg-type]

    def test_get_unknown_type_raises(self) -> None:
        with self.assertRaisesRegex(PipelineError, "未注册"):
            create_default_registry().get("missing")


class ValidatorTests(unittest.TestCase):
    def test_validate_pipeline_config_rejects_duplicate_names(self) -> None:
        stage = StageConfig(name="same", type="noop")
        with self.assertRaisesRegex(PipelineError, "重复"):
            load_pipeline(make_config(stage, stage))

    def test_validate_pipeline_config_rejects_invalid_version(self) -> None:
        config = replace(make_config(), version=2)
        with self.assertRaisesRegex(PipelineError, "版本"):
            load_pipeline(config)

    def test_validate_stage_rejects_invalid_names(self) -> None:
        with self.assertRaisesRegex(PipelineError, "空白字符"):
            load_pipeline(make_config(StageConfig(name="bad name", type="noop")))
        with self.assertRaisesRegex(PipelineError, "非空字符串"):
            load_pipeline(make_config(StageConfig(name=" ", type="noop")))

    def test_loader_resolves_steps_in_order(self) -> None:
        stages = (
            StageConfig(name="first", type="noop"),
            StageConfig(name="second", type="noop"),
        )
        steps = PipelineLoader().load(make_config(*stages))
        self.assertEqual([step.index for step in steps], [0, 1])
        self.assertEqual([step.name for step in steps], ["first", "second"])


class ExecutorTests(unittest.TestCase):
    def test_custom_steps_execute_in_order(self) -> None:
        registry = StepRegistry()
        registry.register("add", lambda value, ctx: value + ctx.index + 1)
        registry.register("multiply", lambda value, ctx: value * 3)
        config = make_config(
            StageConfig(name="add", type="add"),
            StageConfig(name="multiply", type="multiply"),
        )

        result = execute_pipeline(2, config, registry=registry)

        self.assertTrue(result.success)
        self.assertEqual(result.raise_for_error(), 9)
        self.assertEqual([step.name for step in result.steps], ["add", "multiply"])
        self.assertEqual([step.value for step in result.steps], [3, 9])

    def test_flowkit_error_is_wrapped_and_stops_pipeline(self) -> None:
        called: list[str] = []

        def failing(payload: object, context: StepContext) -> object:
            called.append(context.name)
            raise ConfigError("invalid payload")

        registry = StepRegistry()
        registry.register("noop", lambda value, ctx: value)
        registry.register("fail", failing)
        registry.register("never", lambda value, ctx: called.append(ctx.name) or value)
        config = make_config(
            StageConfig(name="ok", type="noop"),
            StageConfig(name="fail", type="fail"),
            StageConfig(name="never", type="never"),
        )

        result = execute_pipeline(1, config, registry=registry)

        self.assertFalse(result.success)
        self.assertIsInstance(result.error, PipelineError)
        self.assertIsNone(result.value)
        self.assertIsInstance(result.error.__cause__, ConfigError)
        self.assertEqual(called, ["fail"])
        self.assertEqual([step.success for step in result.steps], [True, False])
        self.assertIs(result.failed_step, result.steps[1])
        self.assertIn("fail", str(result.error))
        with self.assertRaises(PipelineError):
            result.raise_for_error()

    def test_unexpected_exception_is_wrapped(self) -> None:
        registry = StepRegistry()
        registry.register("noop", lambda value, ctx: value)
        registry.register("boom", lambda value, ctx: 1 / 0)
        config = make_config(StageConfig(name="boom", type="boom"))

        result = execute_pipeline(1, config, registry=registry)

        self.assertFalse(result.success)
        self.assertIsInstance(result.error, PipelineError)
        self.assertIsInstance(result.error.__cause__, ZeroDivisionError)
        self.assertIn("未预期异常", str(result.error))

    def test_load_failure_returns_failed_result(self) -> None:
        config = make_config(StageConfig(name="unknown", type="unknown"))
        result = PipelineExecutor().run(1, config)

        self.assertFalse(result.success)
        self.assertEqual(result.steps, ())
        self.assertIsInstance(result.error, PipelineError)

    def test_structured_logs_record_lifecycle(self) -> None:
        logger, stream = make_logger()
        config = make_config(
            StageConfig(name="first", type="noop"),
            StageConfig(name="second", type="noop"),
        )

        result = execute_pipeline(1, config, logger=logger)
        lines = [json.loads(line) for line in stream.getvalue().splitlines() if line]

        self.assertTrue(result.success)
        events = [entry["event"] for entry in lines]
        self.assertEqual(
            events,
            [
                "pipeline.started",
                "step.started",
                "step.succeeded",
                "step.started",
                "step.succeeded",
                "pipeline.succeeded",
            ],
        )
        for entry in lines:
            self.assertIn("timestamp", entry)
            self.assertIn("level", entry)
            self.assertEqual(entry["logger"], "flowkit")
        self.assertEqual(lines[2]["stage"], "first")
        self.assertEqual(lines[-1]["step_count"], 2)
        self.assertTrue(lines[-1]["success"])
        self.assertIsInstance(StructuredFormatter().format(logging.LogRecord(
            "flowkit", logging.INFO, __file__, 1, "hello", (), None
        )), str)

    def test_structured_logs_record_failure(self) -> None:
        logger, stream = make_logger()
        registry = StepRegistry()
        registry.register("noop", lambda value, ctx: value)
        registry.register("fail", lambda value, ctx: (_ for _ in ()).throw(PipelineError("bad step")))
        config = make_config(StageConfig(name="fail", type="fail"))

        result = execute_pipeline(1, config, registry=registry, logger=logger)
        lines = [json.loads(line) for line in stream.getvalue().splitlines() if line]

        self.assertFalse(result.success)
        self.assertEqual(lines[-1]["event"], "pipeline.failed")
        self.assertFalse(lines[-1]["success"])
        self.assertIn("bad step", lines[-1]["error"])


if __name__ == "__main__":
    unittest.main()
