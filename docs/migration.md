# 设计说明与迁移提示

本文说明当前代码结构、关键设计决策和从旧版本升级时的注意事项。面向用户的完整字段说明见 [configuration.md](configuration.md)，操作语义见 [operations.md](operations.md)。

## 设计说明

### 配置模型与校验分层

配置职责分为三层：

1. `flowkit.jsonio`：读取文本并严格解析 JSON。
2. `flowkit.config` / `flowkit.validation`：校验原始 JSON 结构，归一化为不可变 dataclass。
3. `flowkit.pipeline`：校验已构造的配置，解析依赖顺序，绑定处理器并执行。

`flowkit.models` 定义 `PipelineConfig`、`StageConfig` 与 `OutputConfig`。配置对象构造后不可变，`params` 使用只读映射包装，因此执行期间不会被意外修改。

### 错误模型

所有用户可诊断错误继承 `FlowkitError`，携带稳定 `code` 与可选 `hint`。CLI 统一通过 `format_error()` 输出，错误文案可读，错误码可用于程序化处理。

退出码分层：

- `0`：成功
- `1`：未预期内部错误
- `2`：配置、输入、输出或用法错误
- `3`：管线加载或执行错误

管线执行器把阶段异常包装成带阶段名、索引与类型的 `E_PIPELINE`，原始异常保留在 `__cause__`。

### 确定性执行

`flowkit.pipeline.topological` 根据 `depends_on` 计算执行顺序。就绪阶段使用“声明索引”作为优先级，因此相同配置始终产生相同执行顺序。重复名称、缺失依赖、自依赖和依赖环在加载阶段即被拒绝。

### 结果模型

`Result` 与 `StepResult` 统一成功和失败路径。成功结果保留最终值及每步输出；失败结果保留已完成步骤、失败步骤与耗时。`raise_for_error()` 是库 API 的统一错误传播入口。

### 可观测性

结构化日志使用 JSON Lines，写入标准错误。日志字段白名单避免覆盖 `logging.LogRecord` 内置属性。默认静默，可用 `--log-level info` 或 `debug` 启用。

## 迁移提示

### 从 0.1.0 的 no-op 配置迁移

旧配置只需 `version`、`pipeline`、`output`，且阶段类型实际只有 `noop`。当前配置保留该格式，默认配置仍可原样使用：

```json
{
  "version": 1,
  "pipeline": [{"name": "noop", "type": "noop"}],
  "output": {"indent": 2, "sort_keys": false}
}
```

新增阶段可使用 `filter`、`map`、`rename`，并可添加 `params` 与 `depends_on`。顶层字段与阶段字段采用严格白名单，请删除旧脚本中可能残留的未知字段。

### 导入路径

公共 API 从 `flowkit` 包根导出。`flowkit.config` 继续导出配置模型与加载函数，兼容已有导入：

```python
from flowkit import PipelineConfig, execute_pipeline, load_config
from flowkit.config import load_config as legacy_load_config
```

管线校验的内部实现已集中到 `flowkit.validation`；`flowkit.pipeline.validator` 保留兼容导入路径。

### CLI 行为变化

- 错误输出包含稳定错误码，例如 `flowkit: [E_INPUT_MALFORMED] ...`。
- 管线加载或执行失败返回 `3`，不再统一返回 `2`。
- 未预期内部错误返回 `1`。
- 新增 `--input PATH` 作为位置输入参数的别名；两者不能同时使用。
- 新增 `--log-level`，默认为 `silent`。
- 输入解析器拒绝 `NaN` 与 `Infinity` 等非标准 JSON 常量。

脚本若依赖旧的错误文本或“所有错误都返回 2”的假设，应改为检查退出码类别与错误码前缀。

### 程序化调用

旧代码若直接调用 `run_noop_pipeline()` 来处理带转换操作的配置，应改用 `execute_pipeline()`。前者保留为兼容入口，但命名不再反映多操作语义：

```python
from flowkit.pipeline import execute_pipeline

result = execute_pipeline(payload, config)
value = result.raise_for_error()
```

自定义阶段通过 `StepRegistry` 注册；CLI 只使用默认注册表，不会读取 Python 插件。
