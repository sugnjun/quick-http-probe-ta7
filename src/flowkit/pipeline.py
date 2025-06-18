"""管线执行逻辑。"""

from __future__ import annotations

from typing import Any

from .config import PipelineConfig
from .errors import PipelineError


class NoOpPipeline:
    """按配置校验阶段后原样返回输入。"""

    def __init__(self, config: PipelineConfig) -> None:
        self._config = config

    def run(self, payload: Any) -> Any:
        """执行 no-op 管线，不改变输入值。"""
        for stage in self._config.stages:
            if stage.type != "noop":
                raise PipelineError(
                    f"阶段 {stage.name!r} 的类型 {stage.type!r} 不受支持"
                )
        return payload


def run_noop_pipeline(payload: Any, config: PipelineConfig) -> Any:
    """使用给定配置执行 no-op 管线。"""
    return NoOpPipeline(config).run(payload)
