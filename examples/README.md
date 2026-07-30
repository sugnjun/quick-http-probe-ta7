# 示例

本目录包含可直接运行的 FlowKit 配置、输入数据和预期输出。命令均从仓库根目录执行；未安装 CLI 时可用 `PYTHONPATH=src python -m flowkit` 替换 `flowkit`。

## 文件说明

| 文件 | 用途 |
| --- | --- |
| `basic_pipeline.json` | 过滤、字段提取与字段重命名组合管线 |
| `basic_input.json` | `basic_pipeline.json` 的示例输入 |
| `basic_expected.json` | `basic_pipeline.json` 的预期输出 |
| `compact_output.json` | `filter_then_rename.json` 的预期输出（紧凑格式） |
| `filter_then_rename.json` | 筛选后重命名的两步管线 |
| `map_with_default.json` | 缺少源字段时使用默认值的管线 |
| `map_with_default_expected.json` | `map_with_default.json` 的预期输出 |
| `sort_and_rename.json` | 无依赖、按声明顺序执行的重命名管线 |
| `sort_and_rename_expected.json` | `sort_and_rename.json` 的预期输出（排序键） |

## 1. 基础组合管线

`basic_pipeline.json` 依次：

1. 保留 `enabled` 为 `true` 的对象；
2. 将 `user.name` 复制为 `username` 并删除源字段；
3. 将 `id` 重命名为 `user_id`。

```bash
flowkit examples/basic_input.json --config examples/basic_pipeline.json
```

预期输出与 `examples/basic_expected.json` 一致：

```json
[
  {
    "username": "Ada",
    "enabled": true,
    "user_id": 1
  },
  {
    "username": "Grace",
    "enabled": true,
    "user_id": 3
  }
]
```

## 2. 过滤后重命名

```bash
flowkit examples/filter_input.json \
  --config examples/filter_then_rename.json \
  --indent null --sort-keys
```

CLI 的 `--indent` 需要整数，不能传 `null`。要获得紧凑输出，请在配置文件中设置 `indent: null`；或用 `--indent 0`。本示例使用 `--indent 0`：

```bash
flowkit examples/filter_input.json \
  --config examples/filter_then_rename.json \
  --indent 0 --sort-keys
```

预期输出与 `examples/compact_output.json` 一致：

```text
[
{
"enabled": true,
"status": "done",
"task_id": 10
}
]
```

## 3. 使用 map 默认值

```bash
flowkit examples/map_default_input.json \
  --config examples/map_with_default.json
```

预期输出与 `examples/map_with_default_expected.json` 一致：

```json
[
  {
    "user": {},
    "username": "anonymous"
  }
]
```

## 4. 多阶段声明顺序

```bash
flowkit examples/sort_input.json \
  --config examples/sort_and_rename.json
```

`sort_and_rename.json` 设置 `sort_keys: true`，两个无依赖阶段按声明顺序执行。预期输出见 `examples/sort_and_rename_expected.json`。
