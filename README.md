# FlowKit

FlowKit 是一个仅依赖 Python 标准库的 JSON 管线脚手架。它读取任意合法 JSON 值，按配置中的阶段与依赖关系执行转换，并把最终结果写入标准输出或文件。默认配置只包含一个 `noop` 阶段，因此输入会被原样输出。

## 特性

- 零运行时依赖，仅需 Python 3.10 或更高版本
- 声明式 JSON 配置：阶段名称、操作类型、参数与 `depends_on` 依赖
- 内置 `noop`、`filter`、`map`、`rename` 操作，支持点分路径访问嵌套字段
- 按依赖拓扑顺序确定性执行；配置阶段与依赖错误在执行前拦截
- 支持文件与标准输入/输出，提供缩进、键排序及严格 JSON 校验
- 稳定错误码、四类退出码及可选 JSON Lines 结构化日志
- 配置归一化后为不可变 dataclass，便于作为库安全复用
- 使用标准库 `unittest` 运行测试，无需安装第三方框架

## 安装

从源码安装（可编辑模式）：

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -e .
flowkit --help
```

也可以不安装，直接从仓库根目录运行：

```bash
# Windows Git Bash / macOS / Linux
PYTHONPATH=src python -m flowkit --help

# Windows PowerShell
$env:PYTHONPATH="src"; python -m flowkit --help
```

## Quickstart

### 1. 原样传递 JSON

从标准输入读取并输出到标准输出：

```bash
echo '{"name": "flowkit", "enabled": true}' | flowkit
```

输出：

```json
{
  "name": "flowkit",
  "enabled": true
}
```

### 2. 运行一个转换管线

以 `examples/basic_pipeline.json` 为例，它先过滤已启用记录，再提取 `user.name`，最后重命名 `id`：

```bash
echo '[
  {"id": 1, "enabled": true, "user": {"name": "Ada"}},
  {"id": 2, "enabled": false, "user": {"name": "Bob"}}
]' | flowkit --config examples/basic_pipeline.json
```

输出：

```json
[
  {
    "user_id": 1,
    "username": "Ada",
    "enabled": true
  }
]
```

完整输入、更多管线与预期输出见 [examples](examples/) 与 [examples/README.md](examples/README.md)。

### 3. 文件到文件

```bash
flowkit input.json -o output.json
flowkit --input input.json --config examples/basic_pipeline.json -o output.json
```

### 4. 覆盖输出格式

```bash
flowkit input.json --indent 4 --sort-keys
```

`--indent` 接受 `0` 到 `8`；`--sort-keys` / `--no-sort-keys` 覆盖配置中的 `output.sort_keys`。

## CLI 参考

```text
flowkit [INPUT] [--input PATH] [-c PATH] [-o PATH]
        [--indent N] [--sort-keys | --no-sort-keys]
        [--log-level {silent,warning,info,debug}]
```

| 参数 | 说明 |
| --- | --- |
| `INPUT` | 输入 JSON 文件；省略或 `-` 表示标准输入 |
| `--input PATH` | 输入 JSON 文件路径（等价于位置参数 `INPUT`，不可同时使用） |
| `-c, --config PATH` | 配置文件路径；默认按源码目录、安装目录、当前目录顺序查找 `config/default.json` |
| `-o, --output PATH` | 输出文件路径；`-` 或省略表示标准输出 |
| `--indent N` | 覆盖输出缩进，范围 `0` 到 `8` |
| `--sort-keys` / `--no-sort-keys` | 覆盖配置中的键排序设置 |
| `--log-level LEVEL` | `silent`（默认）、`warning`、`info`、`debug`；日志写入标准错误 |
| `-h, --help` | 显示帮助并退出 |

命令行覆盖只影响输出格式，不会修改配置文件。

## 配置字段

最小配置：

```json
{
  "version": 1,
  "pipeline": [
    {
      "name": "noop",
      "type": "noop"
    }
  ],
  "output": {
    "indent": 2,
    "sort_keys": false
  }
}
```

### 根节点

| 字段 | 必填 | 类型 | 说明 |
| --- | --- | --- | --- |
| `version` | 是 | 整数 `1` | 只接受整数 `1`，不接受布尔值或其他版本 |
| `pipeline` | 是 | 数组 | 阶段列表；空数组表示原样传递输入 |
| `output` | 否 | 对象 | 输出格式，默认 `indent: 2`、`sort_keys: false` |

根节点只允许以上三个字段；未知字段会被拒绝。

### `pipeline[]` 阶段

| 字段 | 必填 | 类型 | 说明 |
| --- | --- | --- | --- |
| `name` | 是 | 字符串 | 非空、无空白字符，且全配置唯一 |
| `type` | 是 | 字符串 | `noop`、`filter`、`map`、`rename` 之一 |
| `params` | 否 | 对象 | 操作参数；键必须为字符串 |
| `depends_on` | 否 | 字符串数组 | 前置阶段名称；不能自依赖、重复或引用不存在的阶段 |

阶段按 `depends_on` 形成的依赖图执行；同时就绪时按配置中的声明顺序执行。详细参数见 [docs/operations.md](docs/operations.md)。

### `output`

| 字段 | 必填 | 类型 | 说明 |
| --- | --- | --- | --- |
| `indent` | 否 | `null` 或整数 | `null` 表示单行紧凑输出；整数范围 `0` 到 `8` |
| `sort_keys` | 否 | 布尔值 | 是否按字典序输出对象键 |

配置加载后归一化为 `PipelineConfig`、`StageConfig`、`OutputConfig`（定义于 `src/flowkit/models.py`），`flowkit.config` 保留兼容导出。

## 操作列表

| 类型 | 作用 | 主要参数 |
| --- | --- | --- |
| `noop` | 原样传递当前值，不修改数据 | 无 |
| `filter` | 筛选对象数组，支持点分路径与嵌套字段 | `field`，以及 `equals`、`not_equals`、`in`、`exists`、`gt`、`ge`、`lt`、`le` 中恰好一个条件 |
| `map` | 把每个对象的源字段写入目标字段，可删除源字段 | `field`、`to`、可选 `default`、`drop` |
| `rename` | 重命名对象或对象数组中的字段；未命中的字段保持不变 | `mapping`（旧名到新名的非空对象） |

字段路径使用点号分隔，例如 `user.profile.age`；中间节点不是对象时视为字段不存在。操作均返回新值，不修改输入数据。

## 错误处理

CLI 成功返回 `0`。错误写入标准错误，格式为 `flowkit: [E_CODE] message`，部分错误附带 `提示:` 行。

| 退出码 | 含义 |
| --- | --- |
| `0` | 执行成功 |
| `1` | 未预期的内部错误（`E_FLOWKIT`） |
| `2` | 配置、输入、输出或用法错误 |
| `3` | 管线加载或执行错误（`E_PIPELINE`） |

常见错误码：

- `E_CONFIG`、`E_CONFIG_EMPTY`、`E_CONFIG_MALFORMED`、`E_CONFIG_SCHEMA`：配置文件缺失、为空、JSON 损坏或结构非法
- `E_TYPE_MISMATCH`、`E_DUPLICATE_STEP`、`E_MISSING_DEPENDENCY`、`E_CIRCULAR_DEPENDENCY`、`E_UNKNOWN_OPERATION`：配置字段类型、阶段名称、依赖或操作类型错误
- `E_INPUT`、`E_INPUT_MALFORMED`：输入无法读取或不是合法 JSON
- `E_OUTPUT`：结果无法序列化或写入
- `E_USAGE`：命令行参数冲突或用法错误

示例：输入 JSON 语法错误。

```bash
$ echo '{"a": }' | flowkit
flowkit: [E_INPUT_MALFORMED] <stdin>: JSON 解析失败（第 1 行第 6 列: Expecting value）
提示: 请检查逗号、引号与括号是否成对，且没有尾随逗号。
# 退出码: 2
```

示例：配置引用不存在的阶段。

```bash
$ flowkit input.json --config broken.json
flowkit: [E_MISSING_DEPENDENCY] broken.json: 阶段 'second' 依赖的阶段 'missing' 不存在
提示: 请检查 depends_on 中的名称拼写，或补上缺失的阶段。
# 退出码: 2
```

示例：操作处理非法参数（运行期管线错误）。

```bash
$ echo '[{"n": 1}]' | flowkit --config bad-filter.json
flowkit: [E_PIPELINE] 阶段 'positive'（索引 0，类型 'filter'）执行失败: filter 操作必须且只能指定一个筛选条件（...）
# 退出码: 3
```

更多诊断与修复方式见 [docs/troubleshooting.md](docs/troubleshooting.md)。

## 结构化日志

默认 `--log-level silent` 不输出日志。其他级别会在标准错误输出 JSON Lines，每行包含 `timestamp`、`level`、`logger`、`message` 与 `event`，并按事件附带 `stage`、`stage_index`、`stage_type`、`duration_ms`、`success`、`error`、`source` 等字段。

```bash
echo '[{"id": 1}]' | flowkit --log-level info 2> flowkit.log
```

典型事件顺序：`pipeline.started`、`step.started`、`step.succeeded`（或 `step.failed`）、`pipeline.succeeded`（或 `pipeline.failed`）。

## 项目结构

```text
.
├── config/default.json          # 默认管线配置
├── docs/
│   ├── configuration.md         # 配置字段与校验规则
│   ├── operations.md            # 操作参数与执行语义
│   ├── troubleshooting.md       # 错误码与排错示例
│   └── migration.md             # 版本迁移与设计说明
├── examples/                    # 示例配置、输入及预期输出
├── src/flowkit/
│   ├── __init__.py              # 包入口与公共 API
│   ├── __main__.py              # python -m flowkit 入口
│   ├── cli.py                   # 参数解析与错误/退出码映射
│   ├── config.py                # 配置加载及兼容导出
│   ├── models.py                # 不可变配置模型
│   ├── errors.py                # 错误码与退出码
│   ├── jsonio.py                # JSON 读写与渲染
│   ├── logging.py               # 结构化日志
│   ├── result.py                # 执行结果模型
│   ├── validation.py            # 配置与依赖校验
│   ├── operations/              # 操作注册表与内置操作
│   └── pipeline/                # 加载、校验、拓扑排序与执行
└── tests/                       # 标准库单元测试
```

## 测试

```bash
python -m unittest discover -t . -v
```

测试通过 `tests/__init__.py` 自动将 `src` 加入模块搜索路径，无需先安装包。

## 版本

当前版本为 `0.1.0`，变更记录见 [CHANGELOG.md](CHANGELOG.md)。
