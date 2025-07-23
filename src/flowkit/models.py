"""FlowKit 的强类型配置模型。

所有模型均为不可变 dataclass，构造后不会被配置加载或管线执行修改。
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

from .errors import ConfigError

MAX_OUTPUT_INDENT = 8

