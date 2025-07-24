"""FlowKit 的强类型配置模型。

所有模型均为不可变 dataclass，构造后不会被配置加载或管线执行修改。
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

from .errors import ConfigError

MAX_OUTPUT_INDENT = 8


@dataclass(frozen=True, slots=True)
class StageConfig:
    """单个管线段的配置。"""

    name: str
    type: str


@dataclass(frozen=True, slots=True)
class OutputConfig:
    """JSON 输出格式配置。"""

    indent: int | None = 2
    sort_keys: bool = False

    def __post_init__(self) -> None:
        """实例化时也校验字段，便于程序化构造安全使用。"""
        validate_indent(self.indent)
        if not isinstance(self.sort_keys, bool):
            raise ConfigError("output.sort_keys 必须是布尔值")

