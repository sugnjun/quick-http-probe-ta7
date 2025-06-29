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


class JsonIoTests(unittest.TestCase):
    def test_parse_scalar_and_root_array(self) -> None:
        self.assertEqual(parse_json_text("null", "<test>"), None)
        self.assertEqual(parse_json_text("[1, 2, 3]", "<test>"), [1, 2, 3])

    def test_rejects_non_standard_constant(self) -> None:
        with self.assertRaisesRegex(InputError, "非标准常量"):
            parse_json_text('{"value": NaN}', "<test>")

    def test_rejects_malformed_json_with_location(self) -> None:
        with self.assertRaisesRegex(InputError, "第 1 行第 7 列"):
            parse_json_text('{"a": }', "<test>")

