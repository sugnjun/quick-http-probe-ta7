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
            pipeline.run({"value": 1})


if __name__ == "__main__":
    unittest.main()
