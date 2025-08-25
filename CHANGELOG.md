# 变更日志

本文件记录 FlowKit 的用户可见变更。格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.0.0/)。

## [Unreleased] - 2025-09-01

### 新增

- 新增 `src/flowkit/models.py`，将配置模型统一定义为不可变 dataclass（`PipelineConfig`、`StageConfig`、`OutputConfig`），并集中提供缩进校验。
- CLI 新增 `--input PATH` 参数，作为位置输入参数的别名；两者不可同时使用。

### 改进

- `flowkit.config` 保留兼容导出，配置加载统一走 `models.py` 的强类型模型。
- 顶层配置校验更严格：`version` 拒绝布尔值，`output` 构造时校验字段类型及范围，未知/非字符串字段名给出明确诊断。
- 补充配置模型、缩进边界、无效 JSON、CLI `--input` 等 smoke 单元测试。
- 更新 `README.md` 的配置示例、参数说明与项目结构。

## [0.1.0] - 2025-07-03

### 新增

- 建立仅依赖 Python 标准库的项目骨架，添加 `pyproject.toml` 与 `src/flowkit/` 包。
- 添加 `config/default.json`，定义版本为 `1` 的 no-op 管线及 JSON 输出格式。
- 实现可运行的 CLI：支持文件或标准输入、文件或标准输出、显式配置路径及输出格式覆盖。
- 为配置结构、阶段类型、缩进范围、JSON 语法及非标准常量添加边界校验与错误处理。
- 添加覆盖配置、JSON 读写、no-op 管线和 CLI 流程的标准库单元测试。
- 添加 `README.md`，说明安装、运行、配置、退出码与测试方式。

[0.1.0]: https://github.com/sugnjun/quick-http-probe-ta7/releases/tag/v0.1.0
