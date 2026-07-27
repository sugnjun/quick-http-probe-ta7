# 操作参考

FlowKit 的操作是接收“当前值、参数、执行上下文”并输出新值的函数。内置操作注册在 `filter`、`map`、`rename` 下，另有始终可用的 `noop`。所有操作返回新结构，不修改输入对象。

## 路径语法

`field`、`to` 与 `mapping` 中的字段名使用点分路径：

- `name` 读取顶层字段。
- `user.profile.age` 逐层读取嵌套对象。
- 中间节点不存在或不是对象时，视为字段不存在。
- `map` 写入路径时会按需创建中间对象；`drop` 删除不存在的路径时静默跳过。

## `noop`

原样返回当前值，不读取参数。

```json
{
  "name": "passthrough",
  "type": "noop"
}
```

典型用途：占位阶段、构造依赖链、验证配置格式。

## `filter`

筛选对象数组，返回保留元素的新数组。输入必须是数组，且每个元素必须是对象。

| 参数 | 必填 | 类型 | 说明 |
| --- | --- | --- | --- |
| `field` | 是 | 非空字符串 | 要检查的字段路径 |
| `equals` | 条件之一 | 任意 JSON 值 | 字段值严格相等 |
| `not_equals` | 条件之一 | 任意 JSON 值 | 字段值不相等 |
| `in` | 条件之一 | 数组 | 字段值在候选集合中 |
| `exists` | 条件之一 | 布尔值 | 字段是否存在 |
| `gt` / `ge` / `lt` / `le` | 条件之一 | 数字 | 数值比较，不接受布尔值 |

必须且只能指定一个条件。字段不存在时，除 `exists: false` 外均不匹配。比较操作遇到不兼容类型时产生 `E_PIPELINE`。

示例：保留活跃且年龄不小于 18 的用户。

```json
{
  "name": "adults",
  "type": "filter",
  "params": {
    "field": "user.age",
    "ge": 18
  }
}
```

## `map`

把每个对象的源字段复制到目标字段，返回新的对象数组。输入必须是对象数组。

| 参数 | 必填 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `field` | 是 | 非空字符串 | 无 | 源字段路径 |
| `to` | 是 | 非空字符串 | 无 | 目标字段路径 |
| `default` | 否 | 任意 JSON 值 | 无 | 源字段不存在时使用；未提供则报错 |
| `drop` | 否 | 布尔值 | `false` | 复制后是否删除源字段 |

源字段不存在且未提供 `default` 时产生 `E_PIPELINE`。`drop` 在写入目标后执行，因此源与目标相同也不会丢失值。

示例：提取 `user.name` 到 `username`，并删除原字段。

```json
{
  "name": "flatten_user",
  "type": "map",
  "params": {
    "field": "user.name",
    "to": "username",
    "drop": true
  }
}
```

## `rename`

重命名对象或对象数组中的字段。输入必须是对象或对象数组；未命中的字段保持不变。

| 参数 | 必填 | 类型 | 说明 |
| --- | --- | --- | --- |
| `mapping` | 是 | 非空对象 | 键为原字段名，值为新字段名；均须为非空白字符串 |

规则：

- 多个原字段不能映射到同一个目标名称。
- 若目标字段已存在且源字段会被移动，产生 `E_PIPELINE`。
- 不存在的源字段被忽略。
- 当前实现只处理顶层字段名，不使用点分路径。

示例：

```json
{
  "name": "rename_id",
  "type": "rename",
  "params": {
    "mapping": {
      "id": "user_id"
    }
  }
}
```

## 组合与依赖

阶段通过 `depends_on` 声明先后关系。执行时每个阶段接收上一阶段的输出，因此阶段配置数组中的顺序应体现数据传递链；`depends_on` 用于保证特定阶段先完成。

```json
{
  "pipeline": [
    {"name": "enabled_only", "type": "filter", "params": {"field": "enabled", "equals": true}},
    {
      "name": "flatten_user",
      "type": "map",
      "params": {"field": "user.name", "to": "username", "drop": true},
      "depends_on": ["enabled_only"]
    },
    {
      "name": "rename_id",
      "type": "rename",
      "params": {"mapping": {"id": "user_id"}},
      "depends_on": ["flatten_user"]
    }
  ]
}
```

详见 [examples/basic_pipeline.json](../examples/basic_pipeline.json) 与 [examples/README.md](../examples/README.md)。

## 扩展操作

作为库使用时，可通过 `StepRegistry` 注册自定义处理器：

```python
from flowkit.pipeline import StepRegistry, execute_pipeline

registry = StepRegistry()

@registry.step("double")
def double(payload, context):
    return payload * 2 if isinstance(payload, (int, float)) else payload
```

注册名称必须非空且唯一。处理器抛出的 `FlowkitError` 会被包装为带阶段信息的 `E_PIPELINE`；其他异常也会被包装，并保留原始异常为 `__cause__`。
