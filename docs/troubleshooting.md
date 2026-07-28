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

## 配置找不到

```text
flowkit: [E_CONFIG] 找不到默认配置文件，已查找:
  - ...
提示: 可通过 -c/--config 显式指定配置文件。
```

处理：

- 使用仓库根目录下的 `config/default.json` 运行。
- 用 `-c/--config` 传入有效配置路径。
- 检查当前工作目录；默认配置查找包含当前目录下的 `config/default.json`。

## 配置 JSON 损坏

```text
flowkit: [E_CONFIG_MALFORMED] config/custom.json: JSON 解析失败（第 3 行第 5 列: Expecting property name enclosed in double quotes）
```

处理：

- 检查报错行列附近的逗号、引号与括号。
- 删除尾随逗号。
- 确保文件以 UTF-8 保存。

