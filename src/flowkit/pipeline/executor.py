"""按依赖顺序执行已加载的管线步骤，并统一结果与错误传播。"""

from __future__ import annotations

import logging
import time
from types import MappingProxyType
from typing import Any

from ..errors import FlowkitError, PipelineError
from ..logging import get_logger, log_event
from ..models import PipelineConfig
from ..result import Result, StepResult
from .loader import LoadedStep, PipelineLoader
from .registry import StepContext, StepRegistry

STAGE_START = logging.INFO
STAGE_SUCCESS = logging.INFO
STAGE_FAILURE = logging.ERROR
PIPELINE_START = logging.INFO
PIPELINE_SUCCESS = logging.INFO
PIPELINE_FAILURE = logging.ERROR


class PipelineExecutor:
    """按拓扑顺序执行管线步骤，记录结构化日志并返回 Result。"""

    def __init__(
        self,
        registry: StepRegistry | None = None,
        *,
        logger: logging.Logger | None = None,
    ) -> None:
        self._loader = PipelineLoader(registry)
        self._logger = logger if logger is not None else get_logger()

    def _log_pipeline_failure(
        self,
        error: PipelineError,
        *,
        duration_ms: float,
        step_count: int,
        source: str,
    ) -> None:
        log_event(
            self._logger,
            PIPELINE_FAILURE,
            "pipeline.failed",
            step_count=step_count,
            success=False,
            error=str(error),
            duration_ms=duration_ms,
            source=source,
        )

    def _fail_step(
        self,
        step: LoadedStep,
        error: PipelineError,
        *,
        step_duration_ms: float,
        total_duration_ms: float,
        steps: list[StepResult],
        source: str,
    ) -> Result:
        """记录失败步骤与管线日志，并返回统一的失败 Result。"""
        step_result = StepResult(
            index=step.index,
            name=step.name,
            step_type=step.step_type,
            success=False,
            error=error,
            duration_ms=step_duration_ms,
        )
        steps.append(step_result)
        log_event(
            self._logger,
            STAGE_FAILURE,
            "step.failed",
            stage=step.name,
            stage_index=step.index,
            stage_type=step.step_type,
            success=False,
            error=str(error),
            duration_ms=step_result.duration_ms,
        )
        self._log_pipeline_failure(
            error,
            duration_ms=total_duration_ms,
            step_count=len(steps),
            source=source,
        )
        return Result.failed(error, tuple(steps), total_duration_ms)

    def run(self, payload: Any, config: PipelineConfig) -> Result:
        """按依赖顺序执行步骤；任一步骤失败立即停止并携带已完成步骤结果。"""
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

        current = payload
        outputs: dict[str, Any] = {}
        for step in loaded:
            context = StepContext(
                index=step.index,
                name=step.name,
                step_type=step.step_type,
                logger=self._logger,
                params=step.params,
                outputs=MappingProxyType(dict(outputs)),
            )
            log_event(
                self._logger,
                STAGE_START,
                "step.started",
                stage=step.name,
                stage_index=step.index,
                stage_type=step.step_type,
                source=source,
            )
            step_started = time.perf_counter()
            try:
                current = step.definition.handler(current, context)
            except FlowkitError as exc:
                error = PipelineError(
                    f"阶段 {step.name!r}（索引 {step.index}，类型 {step.step_type!r}）执行失败: {exc}"
                )
                error.__cause__ = exc
                step_result = StepResult(
                    index=step.index,
                    name=step.name,
                    step_type=step.step_type,
                    success=False,
                    error=error,
                    duration_ms=(time.perf_counter() - step_started) * 1000,
                )
                steps.append(step_result)
                duration_ms = (time.perf_counter() - started) * 1000
                log_event(
                    self._logger,
                    STAGE_FAILURE,
                    "step.failed",
                    stage=step.name,
                    stage_index=step.index,
                    stage_type=step.step_type,
                    success=False,
                    error=str(error),
                    duration_ms=step_result.duration_ms,
                )
                log_event(
                    self._logger,
                    PIPELINE_FAILURE,
                    "pipeline.failed",
                    step_count=len(steps),
                    success=False,
                    error=str(error),
                    duration_ms=duration_ms,
                    source=source,
                )
                return Result.failed(error, tuple(steps), duration_ms)
            except Exception as exc:
                error = PipelineError(
                    f"阶段 {step.name!r}（索引 {step.index}，类型 {step.step_type!r}）抛出未预期异常: {exc}"
                )
                error.__cause__ = exc
                step_result = StepResult(
                    index=step.index,
                    name=step.name,
                    step_type=step.step_type,
                    success=False,
                    error=error,
                    duration_ms=(time.perf_counter() - step_started) * 1000,
                )
                steps.append(step_result)
                duration_ms = (time.perf_counter() - started) * 1000
                log_event(
                    self._logger,
                    STAGE_FAILURE,
                    "step.failed",
                    stage=step.name,
                    stage_index=step.index,
                    stage_type=step.step_type,
                    success=False,
                    error=str(error),
                    duration_ms=step_result.duration_ms,
                )
                log_event(
                    self._logger,
                    PIPELINE_FAILURE,
                    "pipeline.failed",
                    step_count=len(steps),
                    success=False,
                    error=str(error),
                    duration_ms=duration_ms,
                    source=source,
                )
                return Result.failed(error, tuple(steps), duration_ms)

            outputs[step.name] = current
            step_result = StepResult(
                index=step.index,
                name=step.name,
                step_type=step.step_type,
                success=True,
                value=current,
                duration_ms=(time.perf_counter() - step_started) * 1000,
            )
            steps.append(step_result)
            log_event(
                self._logger,
                STAGE_SUCCESS,
                "step.succeeded",
                stage=step.name,
                stage_index=step.index,
                stage_type=step.step_type,
                success=True,
                duration_ms=step_result.duration_ms,
            )

        duration_ms = (time.perf_counter() - started) * 1000
        log_event(
            self._logger,
            PIPELINE_SUCCESS,
            "pipeline.succeeded",
            step_count=len(steps),
            success=True,
            duration_ms=duration_ms,
            source=source,
        )
        return Result.ok(current, tuple(steps), duration_ms)


def execute_pipeline(
    payload: Any,
    config: PipelineConfig,
    *,
    registry: StepRegistry | None = None,
    logger: logging.Logger | None = None,
) -> Result:
    """使用默认或指定注册中心执行管线并返回 Result。"""
    return PipelineExecutor(registry, logger=logger).run(payload, config)


__all__ = ["PipelineExecutor", "execute_pipeline", "load_pipeline"]
