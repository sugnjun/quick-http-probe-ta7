# 配置参考

FlowKit 配置文件必须是 UTF-8 编码的单个 JSON 对象。配置在加载时完成解析、类型校验、依赖校验与归一化；加载成功后不会被管线执行修改。

## 顶层结构

```json
{
  "version": 1,
  "pipeline": [
    {
      "name": "stage_name",
      "type": "noop",
      "params": {},
      "depends_on": []
    }
  ],
  "output": {
    "indent": 2,
    "sort_keys": false
  }
}
```

| 字段 | 必填 | 类型 | 默认值 | 校验 |
| --- | --- | --- | --- | --- |
| `version` | 是 | 整数 `1` | 无 | 只接受 `1`；`true`、`"1"`、`2` 均拒绝 |
| `pipeline` | 是 | 数组 | 无 | 每个元素必须是阶段对象 |
| `output` | 否 | 对象 | `{"indent": 2, "sort_keys": false}` | 字段类型与范围见下文 |

顶层只允许 `version`、`pipeline`、`output`。未知字段会触发 `E_TYPE_MISMATCH`，避免拼写错误被静默忽略。JSON 对象中的非字符串键同样会被拒绝。

## 阶段字段

| 字段 | 必填 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `name` | 是 | 字符串 | 无 | 非空、无空白字符，且在同一配置中唯一 |
| `type` | 是 | 字符串 | 无 | 必须为 `noop`、`filter`、`map`、`rename` 之一 |
| `params` | 否 | 对象 | `{}` | 参数名必须是字符串；内容由具体操作解释 |
| `depends_on` | 否 | 字符串数组 | `[]` | 前置阶段的 `name`；不能自依赖、重复或引用不存在的阶段 |

阶段只允许上述四个字段。字段名、类型与依赖在加载时校验，校验失败发生在任何阶段执行之前。

### 名称与依赖约束

- `name` 与 `depends_on` 元素均不能包含空白字符，也不能有首尾空白。
- 重复的阶段名触发 `E_DUPLICATE_STEP`。
- `depends_on` 中重复的名称触发 `E_DUPLICATE_STEP`。
- 自依赖触发 `E_CIRCULAR_DEPENDENCY`。
- 引用不存在的阶段触发 `E_MISSING_DEPENDENCY`。
- 依赖环触发 `E_CIRCULAR_DEPENDENCY`。

### 执行顺序

阶段按依赖图拓扑排序执行。若多个阶段同时就绪，按它们在 `pipeline` 数组中的声明顺序执行。每个阶段接收上一阶段的输出；`depends_on` 决定先后关系，不会改变传递链。

## 输出字段

| 字段 | 必填 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `indent` | 否 | `null` 或整数 | `2` | `null` 输出单行紧凑 JSON；整数须在 `0` 到 `8` 之间 |
| `sort_keys` | 否 | 布尔值 | `false` | 是否按字典序输出对象键 |

`output` 只允许 `indent` 与 `sort_keys`。布尔值不是整数：`indent: true` 会被拒绝。CLI 的 `--indent` 与 `--sort-keys` / `--no-sort-keys` 在输出渲染前覆盖这些字段，不会写回配置文件。

## 输入 JSON

输入必须是标准 JSON，允许对象、数组、字符串、数字、布尔值和 `null`。解析器拒绝 `NaN`、`Infinity` 等非标准常量，也拒绝空输入。结果序列化同样禁止非标准常量。

## 默认配置查找顺序

未提供 `--config` 时，`load_default_config()` 按以下顺序查找 `default.json`：

1. 源码目录的 `config/default.json`
2. `sys.prefix/share/flowkit/default.json`
3. `sys.base_prefix/share/flowkit/default.json`
4. 当前工作目录的 `config/default.json`

全部不存在时抛出 `E_CONFIG`，并列出已查找路径。可用绝对路径或相对路径通过 `-c/--config` 显式指定。

## 程序化使用

```python
from flowkit.config import load_config
from flowkit.pipeline import execute_pipeline

config = load_config("examples/basic_pipeline.json")
result = execute_pipeline(
    [{"id": 1, "enabled": True, "user": {"name": "Ada"}}],
    config,
)
value = result.raise_for_error()  # 失败时抛出原始 FlowkitError
```

`load_config()` 返回不可变的 `PipelineConfig`；`parse_config(raw, source)` 可直接校验已解析的 JSON 值。配置模型定义于 `flowkit.models`，兼容导出位于 `flowkit.config`。
