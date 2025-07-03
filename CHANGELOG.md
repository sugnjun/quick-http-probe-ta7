# 变更日志

本文件记录 FlowKit 的用户可见变更。格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.0.0/)。

## [0.1.0] - 2025-07-03

### 新增

- 建立仅依赖 Python 标准库的项目骨架，添加 `pyproject.toml` 与 `src/flowkit/` 包。
- 添加 `config/default.json`，定义版本为 `1` 的 no-op 管线及 JSON 输出格式。
- 实现可运行的 CLI：支持文件或标准输入、文件或标准输出、显式配置路径及输出格式覆盖。
- 为配置结构、阶段类型、缩进范围、JSON 语法及非标准常量添加边界校验与错误处理。
- 添加覆盖配置、JSON 读写、no-op 管线和 CLI 流程的标准库单元测试。
- 添加 `README.md`，说明安装、运行、配置、退出码与测试方式。

[0.1.0]: https://github.com/sugnjun/quick-http-probe-ta7/releases/tag/v0.1.0
