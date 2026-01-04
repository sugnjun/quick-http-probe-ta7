"""管线执行结果模型，统一成功与失败的数据及错误传播。"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from .errors import FlowkitError


def _round_duration(value: float) -> float:
    """按四舍五入（HALF_UP）保留三位小数，避免 Python 的银行家舍入偏差。"""
    return float(Decimal(str(value)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP))


@dataclass(frozen=True, slots=True)
class StepResult:
    """单个管线步骤的执行结果。"""

    index: int
    name: str
    step_type: str
    success: bool
    value: Any = None
    error: FlowkitError | None = None
    duration_ms: float = 0.0

    def __post_init__(self) -> None:
        if self.index < 0:
            raise ValueError("步骤序号不能为负数")
        if not self.name or not self.step_type:
            raise ValueError("步骤名称和类型不能为空")
        if self.success and self.error is not None:
            raise ValueError("成功的步骤不能携带错误")
        if not self.success and not isinstance(self.error, FlowkitError):
            raise ValueError("失败的步骤必须携带 FlowkitError")
        if self.duration_ms < 0:
            raise ValueError("步骤耗时不能为负数")

    def raise_for_error(self) -> Any:
        """若步骤失败则抛出原始错误，否则返回步骤输出值。"""
        if self.error is not None:
            raise self.error
        return self.value

    def to_dict(self) -> dict[str, Any]:
        """返回适合结构化日志的字典表示。"""
        return {
            "index": self.index,
            "name": self.name,
            "type": self.step_type,
            "success": self.success,
            "duration_ms": _round_duration(self.duration_ms),
            "error": str(self.error) if self.error is not None else None,
        }


@dataclass(frozen=True, slots=True)
class Result:
    """整条管线的执行结果，包含全部已执行步骤的结果。"""

    success: bool
    value: Any = None
    error: FlowkitError | None = None
    steps: tuple[StepResult, ...] = ()
    duration_ms: float = 0.0

    def __post_init__(self) -> None:
        if self.success and self.error is not None:
            raise ValueError("成功的管线结果不能携带错误")
        if not self.success and not isinstance(self.error, FlowkitError):
            raise ValueError("失败的管线结果必须携带 FlowkitError")
        if self.duration_ms < 0:
            raise ValueError("管线耗时不能为负数")
        for step in self.steps:
            if not isinstance(step, StepResult):
                raise ValueError("steps 只能包含 StepResult 实例")

    @classmethod
    def ok(
        cls,
        value: Any,
        steps: tuple[StepResult, ...] = (),
        duration_ms: float = 0.0,
    ) -> Result:
        """构造成功结果。"""
        return cls(
            success=True,
            value=value,
            steps=steps,
            duration_ms=duration_ms,
        )

    @classmethod
    def failed(
        cls,
        error: FlowkitError,
        steps: tuple[StepResult, ...] = (),
        duration_ms: float = 0.0,
    ) -> Result:
        """构造失败结果。"""
        return cls(
            success=False,
            error=error,
            steps=steps,
            duration_ms=duration_ms,
        )

    @property
    def failed_step(self) -> StepResult | None:
        """返回首个失败步骤；全部成功时返回 None。"""
        for step in self.steps:
            if not step.success:
                return step
        return None

    def raise_for_error(self) -> Any:
        """统一错误传播入口：失败时抛出持有的异常，成功时返回最终值。"""
        if self.error is not None:
            raise self.error
        return self.value

    def to_dict(self) -> dict[str, Any]:
        """返回适合结构化日志的字典表示。"""
        return {
            "success": self.success,
            "step_count": len(self.steps),
            "duration_ms": _round_duration(self.duration_ms),
            "error": str(self.error) if self.error is not None else None,
            "steps": [step.to_dict() for step in self.steps],
        }
