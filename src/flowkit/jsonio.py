"""JSON 输入读取、解析与输出渲染。"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from .config import OutputConfig
from .errors import ErrorCode, InputError, OutputError


def read_json_text(source: str | Path) -> str:
    """从标准输入或文件读取 JSON 文本。"""
    target = str(source)
    if target == "-":
        try:
            return sys.stdin.read()
        except OSError as exc:
            raise InputError(f"无法读取标准输入: {exc}") from exc

    path = Path(source).expanduser()
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise InputError(
            f"输入文件不是有效的 UTF-8 文本: {path}",
            code=ErrorCode.INPUT_MALFORMED,
        ) from exc
    except OSError as exc:
        raise InputError(f"无法读取输入文件 {path}: {exc}") from exc


def parse_json_text(text: str, source: str) -> Any:
    """严格解析 JSON，拒绝 NaN 与 Infinity 等非标准常量。"""
    if not text.strip():
        raise InputError(
            f"{source}: 输入为空",
            code=ErrorCode.INPUT_MALFORMED,
            hint="请输入合法 JSON（对象、数组、字符串、数字、布尔值或 null）。",
        )
    try:
        return json.loads(text, parse_constant=_reject_constant)
    except json.JSONDecodeError as exc:
        detail = f"第 {exc.lineno} 行第 {exc.colno} 列: {exc.msg}"
        raise InputError(
            f"{source}: JSON 解析失败（{detail}）",
            code=ErrorCode.INPUT_MALFORMED,
            hint="请检查逗号、引号与括号是否成对，且没有尾随逗号。",
        ) from exc
    except ValueError as exc:
        raise InputError(
            f"{source}: JSON 包含非标准常量 {exc}",
            code=ErrorCode.INPUT_MALFORMED,
        ) from exc


def render_json(payload: Any, output: OutputConfig) -> str:
    """将 JSON 值渲染为 UTF-8 文本。"""
    try:
        rendered = json.dumps(
            payload,
            ensure_ascii=False,
            indent=output.indent,
            sort_keys=output.sort_keys,
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise OutputError(
            f"结果无法序列化为 JSON: {exc}",
            code=ErrorCode.TYPE_MISMATCH,
        ) from exc
    return rendered + "\n"


def write_json_text(destination: str | Path, text: str) -> None:
    """将结果写入标准输出或文件。"""
    target = str(destination)
    if target == "-":
        try:
            sys.stdout.write(text)
        except OSError as exc:
            raise OutputError(f"无法写入标准输出: {exc}") from exc
        return

    path = Path(destination).expanduser()
    try:
        path.write_text(text, encoding="utf-8")
    except OSError as exc:
        raise OutputError(f"无法写入输出文件 {path}: {exc}") from exc


def _reject_constant(value: str) -> Any:
    raise ValueError(value)
