"""FlowKit: 零运行时依赖的 JSON 管线工具。"""

from .config import (
    OutputConfig,
    PipelineConfig,
    StageConfig,
    load_config,
    load_default_config,
)
from .errors import (
    ConfigError,
    ErrorCode,
    FlowkitError,
    InputError,
    InternalError,
    OutputError,
    PipelineError,
    UsageError,
)
from .logging import StructuredFormatter, configure_logging, get_logger
from .operations import (
    OperationDefinition,
    OperationHandler,
    OperationRegistry,
    create_operation_registry,
)
from .pipeline import (
    NoOpPipeline,
    PipelineExecutor,
    PipelineLoader,
    StepContext,
    StepRegistry,
    create_default_registry,
    execute_pipeline,
    load_pipeline,
    register_builtin_operations,
    run_noop_pipeline,
    topological_order,
)
from .result import Result, StepResult
from .validation import parse_config, validate_pipeline_config

__version__ = "0.1.0"

__all__ = [
    "ConfigError",
    "ErrorCode",
    "FlowkitError",
    "InputError",
    "InternalError",
    "NoOpPipeline",
    "OutputConfig",
    "OperationDefinition",
    "OperationHandler",
    "OperationRegistry",
    "OutputError",
    "PipelineConfig",
    "PipelineError",
    "PipelineExecutor",
    "UsageError",
    "PipelineLoader",
    "Result",
    "StageConfig",
    "StepContext",
    "StepRegistry",
    "StepResult",
    "StructuredFormatter",
    "configure_logging",
    "create_default_registry",
    "create_operation_registry",
    "execute_pipeline",
    "get_logger",
    "load_config",
    "load_default_config",
    "load_pipeline",
    "parse_config",
    "register_builtin_operations",
    "run_noop_pipeline",
    "topological_order",
    "validate_pipeline_config",
]
