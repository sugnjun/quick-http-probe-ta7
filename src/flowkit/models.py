"""FlowKit 的强类型配置模型。

所有模型均为不可变 dataclass，构造后不会被配置加载或管线执行修改。
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from .errors import ConfigError, ErrorCode

CONFIG_VERSION = 1
MAX_OUTPUT_INDENT = 8

# 管线阶段可用的类型；操作注册表在运行时进一步校验处理器是否存在。
SUPPORTED_STAGE_TYPES: frozenset[str] = frozenset(
    {"noop", "filter", "map", "rename"}
)


@dataclass(frozen=True, slots=True)
class StageConfig:
    """单个管线段的配置。

    ``params`` 为操作参数，``depends_on`` 为前置阶段名称；两者共同决定
    阶段的执行方式，但不会影响配置对象的不可变语义。
    """

    name: str
    type: str
    params: Mapping[str, Any] = field(default_factory=dict)
    depends_on: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class OutputConfig:
    """JSON 输出格式配置。"""

    indent: int | None = 2
    sort_keys: bool = False

    def __post_init__(self) -> None:
        """实例化时也校验字段，便于程序化构造安全使用。"""
        validate_indent(self.indent)
        if not isinstance(self.sort_keys, bool):
            raise ConfigError("output.sort_keys 必须是布尔值", code=ErrorCode.TYPE_MISMATCH)

    def overridden(
        self,
        *,
        indent: int | None = None,
        sort_keys: bool | None = None,
    ) -> OutputConfig:
        """返回应用了命令行覆盖项的新配置。"""
        if indent is not None:
            validate_indent(indent, "命令行参数 --indent")
        if sort_keys is not None and not isinstance(sort_keys, bool):
            raise ConfigError(
                "命令行参数 --sort-keys 必须是布尔值",
                code=ErrorCode.TYPE_MISMATCH,
            )
        return replace(
            self,
            indent=self.indent if indent is None else indent,
            sort_keys=self.sort_keys if sort_keys is None else sort_keys,
        )


@dataclass(frozen=True, slots=True)
class PipelineConfig:
    """完整且已校验的管线配置。"""

    version: int
    stages: tuple[StageConfig, ...]
    output: OutputConfig
    source: Path


def validate_indent(
    value: object,
    label: str = "indent",
    *,
    code: str | None = None,
) -> int | None:
    """校验 JSON 缩进值，防止异常大的缩进造成无效输出。"""
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigError(
            f"{label} 必须是整数或 null",
            code=code or ErrorCode.TYPE_MISMATCH,
        )
    if not 0 <= value <= MAX_OUTPUT_INDENT:
        raise ConfigError(
            f"{label} 必须在 0 到 {MAX_OUTPUT_INDENT} 之间",
            code=code or ErrorCode.CONFIG_SCHEMA,
        )
    return value
