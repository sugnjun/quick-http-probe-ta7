"""FlowKit 的错误类型、稳定错误码与退出码。"""

from __future__ import annotations


class ErrorCode:
    """CLI 输出与文档中使用的稳定错误码。"""

    FLOWKIT = "E_FLOWKIT"
    USAGE = "E_USAGE"
    CONFIG = "E_CONFIG"
    CONFIG_EMPTY = "E_CONFIG_EMPTY"
    CONFIG_MALFORMED = "E_CONFIG_MALFORMED"
    CONFIG_SCHEMA = "E_CONFIG_SCHEMA"
    INPUT = "E_INPUT"
    INPUT_MALFORMED = "E_INPUT_MALFORMED"
    OUTPUT = "E_OUTPUT"
    TYPE_MISMATCH = "E_TYPE_MISMATCH"
    DUPLICATE_STEP = "E_DUPLICATE_STEP"
    MISSING_DEPENDENCY = "E_MISSING_DEPENDENCY"
    CIRCULAR_DEPENDENCY = "E_CIRCULAR_DEPENDENCY"
    UNKNOWN_OPERATION = "E_UNKNOWN_OPERATION"
    PIPELINE = "E_PIPELINE"
    EXECUTION = "E_PIPELINE_EXECUTION"
    INTERNAL = "E_INTERNAL"


EXIT_OK = 0
EXIT_INTERNAL_ERROR = 1
EXIT_USER_ERROR = 2
EXIT_PIPELINE_ERROR = 3


class FlowkitError(Exception):
    """所有可由 CLI 转换为用户友好错误异常的基类。

    异常本身保留原始可读消息，错误码与提示通过属性提供，便于日志和测试
    进行稳定断言。
    """

    code: str = ErrorCode.FLOWKIT
    exit_code: int = EXIT_USER_ERROR

    def __init__(
        self,
        message: object,
        *,
        code: str | None = None,
        hint: str | None = None,
    ) -> None:
        self.message = str(message)
        self.code = code or type(self).code
        self.hint = hint
        super().__init__(self.message)

    def format_cli(self) -> str:
        """返回写入标准错误的单行（或带提示的多行）文本。"""
        text = f"flowkit: [{self.code}] {self.message}"
        if self.hint:
            text += f"\n提示: {self.hint}"
        return text


class UsageError(FlowkitError):
    """命令行参数冲突或用法错误。"""

    code = ErrorCode.USAGE
    exit_code = EXIT_USER_ERROR


class ConfigError(FlowkitError):
    """配置文件缺失、格式错误或内容非法。"""

    code = ErrorCode.CONFIG
    exit_code = EXIT_USER_ERROR


class InputError(FlowkitError):
    """输入无法读取或不是合法 JSON。"""

    code = ErrorCode.INPUT
    exit_code = EXIT_USER_ERROR


class OutputError(FlowkitError):
    """结果无法序列化或写入。"""

    code = ErrorCode.OUTPUT
    exit_code = EXIT_USER_ERROR


class PipelineError(FlowkitError):
    """管线校验或执行失败。"""

    code = ErrorCode.PIPELINE
    exit_code = EXIT_PIPELINE_ERROR


class InternalError(FlowkitError):
    """CLI 捕获到的未预期内部错误。"""

    code = ErrorCode.INTERNAL
    exit_code = EXIT_INTERNAL_ERROR


def format_error(error: FlowkitError) -> str:
    """统一格式化 CLI 错误输出。"""
    return error.format_cli()


__all__ = [
    "EXIT_INTERNAL_ERROR",
    "EXIT_OK",
    "EXIT_PIPELINE_ERROR",
    "EXIT_USER_ERROR",
    "ConfigError",
    "ErrorCode",
    "FlowkitError",
    "InputError",
    "InternalError",
    "OutputError",
    "PipelineError",
    "UsageError",
    "format_error",
]
