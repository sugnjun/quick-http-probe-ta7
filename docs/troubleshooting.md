# 故障排查

CLI 成功返回 `0`，错误写入标准错误。用户错误返回 `2`，管线错误返回 `3`，未预期内部错误返回 `1`。

## 错误输出格式

```text
flowkit: [E_CODE] 具体消息
提示: 可选修复建议
```

错误码稳定，可用于脚本判断或日志过滤；消息文本内容可能随版本调整。

## 错误码速查

| 错误码 | 退出码 | 常见原因 |
| --- | --- | --- |
| `E_USAGE` | 2 | 同时提供 `INPUT` 与 `--input` |
| `E_CONFIG` | 2 | 配置文件不存在，或找不到默认配置 |
| `E_CONFIG_EMPTY` | 2 | 配置文件为空或配置对象为空 |
| `E_CONFIG_MALFORMED` | 2 | 配置文件不是 UTF-8，或 JSON 语法错误 |
| `E_CONFIG_SCHEMA` / `E_TYPE_MISMATCH` | 2 | 字段类型、范围、未知字段、重复名称或非法依赖 |
| `E_INPUT` | 2 | 输入文件无法读取 |
| `E_INPUT_MALFORMED` | 2 | 输入为空、JSON 语法错误或含非标准常量 |
| `E_OUTPUT` | 2 | 输出文件无法写入 |
| `E_UNKNOWN_OPERATION` | 2 | `type` 不是受支持的操作 |
| `E_DUPLICATE_STEP` | 2 | 阶段名或依赖名重复 |
| `E_MISSING_DEPENDENCY` | 2 | `depends_on` 引用了不存在的阶段 |
| `E_CIRCULAR_DEPENDENCY` | 2 | 自依赖或依赖成环 |
| `E_PIPELINE` | 3 | 阶段加载失败或操作执行失败 |
| `E_PIPELINE_EXECUTION` | 3 | 管线执行阶段错误（保留码） |
| `E_FLOWKIT` | 1 | 未预期的内部错误 |

