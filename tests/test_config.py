"""配置加载与校验测试。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from flowkit.config import load_config, load_default_config
from flowkit.errors import ConfigError


class ConfigTests(unittest.TestCase):
    def test_load_default_config(self) -> None:
        config = load_default_config()
