"""测试辅助工具。"""

from __future__ import annotations

import io
import sys
from contextlib import contextmanager
from typing import Iterator


@contextmanager
def redirect_stdin(stream: io.StringIO) -> Iterator[io.StringIO]:
    """在测试期间临时替换标准输入。"""
    original = sys.stdin
    sys.stdin = stream
    try:
        yield stream
    finally:
        sys.stdin = original
