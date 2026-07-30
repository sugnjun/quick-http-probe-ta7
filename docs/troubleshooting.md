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

## 版本或字段错误

```text
flowkit: [E_TYPE_MISMATCH] config/custom.json: version 必须是 1，实际为 2
flowkit: [E_TYPE_MISMATCH] config/custom.json: 配置根节点 包含未知字段: pipelines
```

处理：

- `version` 必须是整数 `1`，不接受布尔值或字符串。
- 配置根节点仅支持 `version`、`pipeline`、`output`。
- 阶段仅支持 `name`、`type`、`params`、`depends_on`。

## 阶段名称与依赖错误

```text
flowkit: [E_DUPLICATE_STEP] config/custom.json: 阶段名称 'clean' 名称不能重复（索引 2）
flowkit: [E_MISSING_DEPENDENCY] config/custom.json: 阶段 'second' 依赖的阶段 'missing' 不存在
flowkit: [E_CIRCULAR_DEPENDENCY] config/custom.json: 管线阶段存在循环依赖: a, b
```

处理：

- 为每个阶段使用唯一、无空白字符的名称。
- 检查 `depends_on` 拼写，并确保引用阶段已定义。
- 移除依赖环中的一条边，使执行顺序可以单向展开。

## 操作不支持

```text
flowkit: [E_UNKNOWN_OPERATION] config/custom.json: pipeline[0].type 仅支持 'filter', 'map', 'noop', 'rename'，实际为 'uppercase'
提示: 请检查拼写，或改用已注册的内置操作。
```

处理：

- 检查 `type` 拼写与大小写。
- 内置操作见 [operations.md](operations.md)。
- 自定义操作需通过 Python API 注册到 `StepRegistry`，CLI 不加载自定义处理器。

## 输入 JSON 错误

```text
flowkit: [E_INPUT_MALFORMED] <stdin>: JSON 解析失败（第 1 行第 6 列: Expecting value）
提示: 请检查逗号、引号与括号是否成对，且没有尾随逗号。
```

处理：

- 确认输入不是空字符串。
- 使用双引号包裹字符串与字段名。
- 不要使用 `NaN`、`Infinity`、注释或尾随逗号。
- 文件输入可用 `python -m json.tool input.json` 单独检查语法。

## 操作执行失败

```text
flowkit: [E_PIPELINE] 阶段 'adults'（索引 0，类型 'filter'）执行失败: filter 操作必须且只能指定一个筛选条件（equals, not_equals, in, exists, gt, ge, lt, le）
```

处理：

- 按 [operations.md](operations.md) 检查参数名、类型及条件数量。
- `filter` 与 `map` 要求对象数组；`rename` 要求对象或对象数组。
- `map` 缺少源字段时提供 `default`，或修正 `field`。
- `rename` 的目标字段不能与已是对象的现有字段冲突。

## 输出或缩进错误

```text
flowkit: [E_CONFIG_SCHEMA] output.indent 必须在 0 到 8 之间
```

处理：

- `--indent` 与 `output.indent` 使用 `0` 到 `8` 的整数。
- 使用 `null` 获得紧凑单行输出。
- 确认输出目录存在且有写权限。

## 使用日志定位

```bash
echo '[{"id": 1}]' |
  flowkit --config examples/basic_pipeline.json --log-level debug 2> flowkit.log
```

每条日志是单行 JSON，包含事件名与阶段信息。关注：

- `pipeline.started` / `pipeline.succeeded`：执行范围与耗时
- `step.started` / `step.succeeded`：阶段顺序
- `step.failed` / `pipeline.failed`：失败阶段、索引、类型与错误消息

日志写入标准错误，不会污染标准输出中的结果 JSON。
