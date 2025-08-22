"""CLI 端到端测试。"""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from flowkit.cli import main
from tests.helpers import redirect_stdin


class CliTests(unittest.TestCase):
    def test_stdin_to_stdout(self) -> None:
        stdin = io.StringIO('{"b": 2, "a": 1}')
        stdout = io.StringIO()
        with redirect_stdin(stdin), redirect_stdout(stdout):
            status = main([])

        self.assertEqual(status, 0)
        self.assertEqual(
            json.loads(stdout.getvalue()),
            {"b": 2, "a": 1},
        )

    def test_custom_config_and_output_file(self) -> None:
        config = {
            "version": 1,
            "pipeline": [{"name": "noop", "type": "noop"}],
            "output": {"indent": None, "sort_keys": True},
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config_path = root / "config.json"
            input_path = root / "input.json"
            output_path = root / "output.json"
            config_path.write_text(json.dumps(config), encoding="utf-8")
            input_path.write_text('{"b": 2, "a": 1}', encoding="utf-8")

            status = main([str(input_path), "-c", str(config_path), "-o", str(output_path)])

            self.assertEqual(status, 0)
            self.assertEqual(
                output_path.read_text(encoding="utf-8"),
                '{"a": 1, "b": 2}\n',
            )

    def test_indent_override(self) -> None:
        stdin = io.StringIO('{"b": 2, "a": 1}')
        stdout = io.StringIO()
        with redirect_stdin(stdin), redirect_stdout(stdout):
            status = main(["--indent", "0", "--sort-keys"])

        self.assertEqual(status, 0)
        self.assertEqual(stdout.getvalue(), '{\n"a": 1,\n"b": 2\n}\n')

    def test_invalid_indent_override(self) -> None:
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            status = main(["--indent", "9"])

        self.assertEqual(status, 2)
        self.assertIn("--indent", stderr.getvalue())

    def test_invalid_json(self) -> None:
        stdin = io.StringIO('{"a": }')
        stderr = io.StringIO()
        with redirect_stdin(stdin), redirect_stderr(stderr):
            status = main([])

        self.assertEqual(status, 2)
        self.assertIn("JSON 解析失败", stderr.getvalue())

    def test_input_option(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "input.json"
            input_path.write_text('{"value": 42}', encoding="utf-8")
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                status = main(["--input", str(input_path)])

            self.assertEqual(status, 0)
            self.assertEqual(json.loads(stdout.getvalue()), {"value": 42})

    def test_input_positional_and_option_conflict(self) -> None:
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            status = main(["a.json", "--input", "b.json"])

        self.assertEqual(status, 2)
        self.assertIn("不能同时使用", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
