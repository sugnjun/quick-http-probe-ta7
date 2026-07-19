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

