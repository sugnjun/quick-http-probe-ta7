"""FlowKit 的结构化日志支持（仅依赖标准库）。"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any, TextIO

LOGGER_NAME = "flowkit"

# CLI 与库共用的日志级别映射。None 表示静默（不挂载结构化输出）。
LOG_LEVELS: dict[str, int | None] = {
    "silent": None,
    "warning": logging.WARNING,
    "info": logging.INFO,
    "debug": logging.DEBUG,
}
LOG_LEVEL_NAMES: tuple[str, ...] = tuple(LOG_LEVELS)


def resolve_log_level(level: int | str) -> int:
    """把日志级别名称或数值解析为 logging 级别整数。"""
    if isinstance(level, str):
        try:
            resolved = LOG_LEVELS[level]
        except KeyError as exc:
            raise ValueError(f"不支持的日志级别: {level!r}") from exc
        if resolved is None:
            raise ValueError("silent 不是可配置的日志输出级别")
        return resolved
    if not isinstance(level, int) or isinstance(level, bool):
        raise ValueError("日志级别必须是字符串或整数")
    return level

# 允许写入结构化日志的额外字段；避免覆盖 LogRecord 内置属性。
LOG_FIELDS: frozenset[str] = frozenset(
    {
        "event",
        "stage",
        "stage_index",
        "stage_type",
        "step_count",
        "duration_ms",
        "success",
        "error",
        "source",
        "correlation_id",
    }
)


class StructuredFormatter(logging.Formatter):
    """将日志记录渲染为单行 JSON（JSON Lines 格式）。"""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for field in LOG_FIELDS:
            if hasattr(record, field):
                payload[field] = getattr(record, field)
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False, sort_keys=True)


def configure_logging(
    level: int | str = logging.WARNING,
    *,
    stream: TextIO | None = None,
    formatter: logging.Formatter | None = None,
) -> logging.Logger:
    """配置 flowkit 日志器并挂载结构化处理器（幂等）。"""
    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(level)
    logger.propagate = False
    for handler in logger.handlers:
        logger.removeHandler(handler)
    handler = logging.StreamHandler(stream if stream is not None else sys.stderr)
    handler.setFormatter(formatter if formatter is not None else StructuredFormatter())
    logger.addHandler(handler)
    return logger


def get_logger() -> logging.Logger:
    """返回 flowkit 日志器，未配置时使用静默 NullHandler。"""
    logger = logging.getLogger(LOGGER_NAME)
    if not logger.handlers:
        logger.addHandler(logging.NullHandler())
    return logger


def log_event(logger: logging.Logger, level: int, event: str, **fields: Any) -> None:
    """输出带事件名与结构化字段的日志记录。"""
    unknown = set(fields) - LOG_FIELDS
    if unknown:
        raise ValueError(f"不支持的日志字段: {', '.join(sorted(unknown))}")
    logger.log(level, event, extra={"event": event, **fields})
