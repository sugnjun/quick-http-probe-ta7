"""JSON 读写与渲染测试。"""

from __future__ import annotations

import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from flowkit.config import OutputConfig
from flowkit.errors import InputError, OutputError
from flowkit.jsonio import parse_json_text, read_json_text, render_json, write_json_text
from tests.helpers import redirect_stdin

