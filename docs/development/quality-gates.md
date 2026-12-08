# 质量门禁

## 本地检查

在仓库根目录运行：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/verify.ps1
```

脚本默认执行：

1. 检查已跟踪文件中的环境文件、运行数据库和依赖目录。
2. 执行 `git diff --check` 和已暂存差异检查。
3. 在 `Travel/AI_travel` 执行 Maven 测试与构建。
4. 对 Python 应用执行语法编译和单元测试。
5. 在 `travel-mp/travel` 执行 H5 和微信小程序构建。

## 分项执行

```powershell
# 仅检查 YAML、脚本和 Git 差异
powershell -File scripts/verify.ps1 -SkipJava -SkipPython -SkipFrontend

# 只构建 Java
powershell -File scripts/verify.ps1 -SkipPython -SkipFrontend

# 只检查 Python
powershell -File scripts/verify.ps1 -SkipJava -SkipFrontend

# 只构建前端
powershell -File scripts/verify.ps1 -SkipJava -SkipPython
```

## CI

`.github/workflows/ci.yml` 在 push 和 pull request 时执行 Java、Python 和 H5 三个
独立任务。CI 只读取仓库内容，不接收生产密钥。

## 合并前要求

- CI 全部通过。
- 没有新增敏感配置或运行产物。
- 配置、接口、数据库或部署方式变化已经同步更新文档。
- 用户可见变更附有截图或可复现说明。
- 未解决风险在 PR 中明确标注。
