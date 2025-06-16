"""FlowKit 的异常类型。"""


class FlowkitError(Exception):
    """所有可由 CLI 转换为用户友好错误的基类。"""


class ConfigError(FlowkitError):
    """配置文件缺失、格式错误或内容非法。"""


class InputError(FlowkitError):
    """输入无法读取或不是合法 JSON。"""


class OutputError(FlowkitError):
    """结果无法序列化或写入。"""


class PipelineError(FlowkitError):
    """管线执行失败。"""
