"""配置加载与校验。"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from .errors import ConfigError

CONFIG_VERSION = 1
DEFAULT_CONFIG_FILENAME = "default.json"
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

