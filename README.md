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

CLI 成功时返回 `0`；配置、输入或输出错误返回 `2`，错误信息写入标准错误。

## 默认配置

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

- `version` 当前固定为 `1`，且只接受整数 `1`（不接受布尔值）。
- `pipeline` 中每个阶段必须具备唯一语义的 `name`（非空、无空白字符），当前仅支持 `type: "noop"`。
- `output.indent` 可为 `null` 或 `0` 到 `8` 的整数；`output.sort_keys` 必须为布尔值。
- 配置中的未知字段会被拒绝并给出明确错误，避免拼写错误被静默忽略。
- `noop` 阶段会校验配置有效性，但不修改 JSON 值。
- 配置在加载后归一化为不可变 dataclass（`PipelineConfig`、`StageConfig`、`OutputConfig`），定义于 `src/flowkit/models.py`；`flowkit.config` 保持兼容导出。

## 项目结构

```text
.
├── config/default.json      # 默认管线配置
├── src/flowkit/
│   ├── __init__.py          # 包入口与公共 API
│   ├── __main__.py          # python -m flowkit 入口
│   ├── cli.py               # 命令行参数与错误处理
│   ├── config.py            # 配置加载和校验
│   ├── models.py            # 强类型配置 dataclass
│   ├── errors.py            # 异常类型
│   ├── jsonio.py            # JSON 读写与渲染
│   └── pipeline.py          # no-op 管线
└── tests/                   # 标准库单元测试
```

## 测试

```bash
python -m unittest discover -t . -v
```

测试通过 `tests/__init__.py` 自动将 `src` 加入模块搜索路径，无需先安装包。

## 版本

当前版本为 `0.1.0`，变更记录见 [CHANGELOG.md](CHANGELOG.md)。
