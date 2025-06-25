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
