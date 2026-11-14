"""FlowKit 命令行入口。"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from .config import load_config, load_default_config
from .errors import ConfigError, FlowkitError, InternalError, format_error
from .jsonio import parse_json_text, read_json_text, render_json, write_json_text
from .logging import LOG_LEVEL_NAMES, LOG_LEVELS, configure_logging, get_logger, log_event
from .models import validate_indent
from .pipeline import execute_pipeline


def build_parser() -> argparse.ArgumentParser:
    """构建 CLI 参数解析器。"""
    parser = argparse.ArgumentParser(
        prog="flowkit",
        description="读取 JSON 输入，按配置执行管线，再输出 JSON。",
    )
    parser.add_argument(
        "input",
        nargs="?",
        default=None,
        metavar="INPUT",
        help="输入 JSON 文件路径；省略或 '-' 表示标准输入",
    )
    parser.add_argument(
        "--input",
        dest="input_option",
        default=None,
        metavar="PATH",
        help="输入 JSON 文件路径（等价于位置参数 INPUT）",
    )
    parser.add_argument(
        "-c",
        "--config",
        type=Path,
        metavar="PATH",
        help="配置文件路径；默认读取项目 config/default.json",
    )
    parser.add_argument(
        "-o",
        "--output",
        default="-",
        metavar="PATH",
        help="输出文件路径；默认写入标准输出",
    )
    parser.add_argument(
        "--indent",
        type=int,
        default=None,
        metavar="N",
        help="覆盖配置中的输出缩进，范围 0 到 8",
    )
    parser.add_argument(
        "--sort-keys",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="覆盖配置中的键排序设置",
    )
    parser.add_argument(
        "--log-level",
        choices=("silent", "warning", "info", "debug"),
        default="silent",
        help="结构化日志级别，默认 silent（不输出日志）",
    )
    return parser


LOG_LEVELS = {
    "silent": None,
    "warning": logging.WARNING,
    "info": logging.INFO,
    "debug": logging.DEBUG,
}


def main(argv: list[str] | None = None) -> int:
    """运行 CLI，成功返回 0，用户错误返回 2。"""
    args = build_parser().parse_args(argv)
    level = LOG_LEVELS[args.log_level]
    if level is not None:
        configure_logging(level)
        logger = get_logger()
    else:
        logger = None

    try:
        if args.input is not None and args.input_option is not None:
            raise ConfigError("INPUT 与 --input 不能同时使用")
        input_path = args.input_option if args.input_option is not None else args.input
        if input_path is None:
            input_path = "-"

        config = (
            load_config(args.config) if args.config is not None else load_default_config()
        )
        if args.indent is not None:
            validate_indent(args.indent, "命令行参数 --indent")
        output = config.output.overridden(
            indent=args.indent,
            sort_keys=args.sort_keys,
        )

        text = read_json_text(input_path)
        source_name = "<stdin>" if str(input_path) == "-" else str(input_path)
        payload = parse_json_text(text, source_name)
        if logger is not None:
            log_event(
                logger,
                logging.INFO,
                "cli.input_loaded",
                source=source_name,
            )
        result = execute_pipeline(payload, config, logger=logger)
        final_value = result.raise_for_error()
        write_json_text(args.output, render_json(final_value, output))
    except FlowkitError as exc:
        print(format_error(exc), file=sys.stderr)
        return exc.exit_code
    except Exception as exc:
        error = InternalError(f"未预期的内部错误: {exc}")
        error.__cause__ = exc
        print(format_error(error), file=sys.stderr)
        return error.exit_code
    return 0
