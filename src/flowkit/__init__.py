"""FlowKit: 零运行时依赖的 JSON 管线工具。"""

from .config import PipelineConfig, StageConfig, load_config, load_default_config
from .errors import ConfigError, FlowkitError, InputError, OutputError, PipelineError
from .pipeline import NoOpPipeline, run_noop_pipeline

__version__ = "0.1.0"

__all__ = [
    "ConfigError",
    "FlowkitError",
    "InputError",
    "NoOpPipeline",
    "OutputError",
    "PipelineConfig",
    "PipelineError",
    "StageConfig",
    "load_config",
    "load_default_config",
    "run_noop_pipeline",
]
