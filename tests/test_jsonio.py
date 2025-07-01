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

    def test_render_respects_indent_and_sort(self) -> None:
        rendered = render_json(
            {"b": 2, "a": "中文"},
            OutputConfig(indent=2, sort_keys=True),
        )

        self.assertEqual(rendered, '{\n  "a": "中文",\n  "b": 2\n}\n')

    def test_render_rejects_non_finite_number(self) -> None:
        with self.assertRaisesRegex(OutputError, "无法序列化"):
            render_json(float("nan"), OutputConfig())

    def test_round_trip_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "payload.json"
            path.write_text('{"ok": true}', encoding="utf-8")

            payload = parse_json_text(read_json_text(path), str(path))
            write_json_text(path, render_json(payload, OutputConfig(indent=None)))

            self.assertEqual(path.read_text(encoding="utf-8"), '{"ok": true}\n')

    def test_stdin_and_stdout(self) -> None:
        stdin = io.StringIO('{"a": 1}')
        stdout = io.StringIO()
        with redirect_stdin(stdin), redirect_stdout(stdout):
            text = read_json_text("-")
            write_json_text(
                "-",
                render_json(
                    parse_json_text(text, "<stdin>"),
                    OutputConfig(indent=None),
                ),
            )

        self.assertEqual(stdout.getvalue(), '{"a": 1}\n')

    def test_missing_input_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "missing.json"
            with self.assertRaisesRegex(InputError, "无法读取输入文件"):
                read_json_text(path)


if __name__ == "__main__":
    unittest.main()
