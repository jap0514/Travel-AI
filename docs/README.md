# 工程文档

本目录保存与代码交付直接相关的工程文档。需求、研究记录和论文材料仍保留在
`旅游出行/`，不要在这里复制同一份正文。

## 文档索引

- [系统架构](architecture/system-overview.md)
- [配置管理](development/configuration.md)
- [质量门禁](development/quality-gates.md)
- [本地运行手册](operations/local-runbook.md)
- [问题台账](quality/issue-register.md)
- [贡献规范](../CONTRIBUTING.md)
- [安全策略](../SECURITY.md)

## 维护规则

- 文档中的命令必须能直接执行，避免只写抽象步骤。
- 配置项变化时同步更新 `.env.example` 和配置手册。
- 架构边界、关键数据流或部署方式变化时更新架构文档。
- 不记录真实密码、API Key、Token、私有 AppID 或完整 `.env` 内容。
- Word、PDF 等交付物的临时渲染目录和 Office 锁文件不进入版本库。
