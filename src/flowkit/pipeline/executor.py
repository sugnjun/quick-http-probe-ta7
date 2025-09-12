"""按顺序执行已加载的管线步骤，并统一结果与错误传播。"""

from __future__ import annotations

import logging
import time
from typing import Any

from ..errors import FlowkitError, PipelineError
from ..logging import get_logger, log_event
from ..models import PipelineConfig
from ..result import Result, StepResult
from .loader import PipelineLoader, load_pipeline
from .registry import StepRegistry, StepContext

STAGE_START = logging.INFO
STAGE_SUCCESS = logging.INFO
STAGE_FAILURE = logging.ERROR
PIPELINE_START = logging.INFO
PIPELINE_SUCCESS = logging.INFO
PIPELINE_FAILURE = logging.ERROR


class PipelineExecutor:
    """顺序执行管线步骤，记录结构化日志并返回 Result。"""

    def __init__(
        self,
        registry: StepRegistry | None = None,
        *,
        logger: logging.Logger | None = None,
    ) -> None:
        self._loader = PipelineLoader(registry)
        self._logger = logger if logger is not None else get_logger()

    def run(self, payload: Any, config: PipelineConfig) -> Result:
        """按配置顺序执行步骤；任一步骤失败立即停止并携带已完成步骤结果。"""
        started = time.perf_counter()
        steps: list[StepResult] = []
        try:
            loaded = self._loader.load(config)
        except PipelineError as exc:
            duration_ms = (time.perf_counter() - started) * 1000
            log_event(
                self._logger,
                PIPELINE_FAILURE,
                "pipeline.failed",
                stage="load",
                success=False,
                error=str(exc),
                duration_ms=duration_ms,
            )
            return Result.failed(exc, tuple(steps), duration_ms)

        source = str(config.source)
        log_event(
            self._logger,
            PIPELINE_START,
            "pipeline.started",
            step_count=len(loaded),
            source=source,
        )
