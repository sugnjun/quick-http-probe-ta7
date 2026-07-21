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

