$ErrorActionPreference = "Continue"
$WorkDir = Split-Path -Parent $PSScriptRoot
$Mirror = "https://mirrors.aliyun.com/pypi/simple/"
$WheelDir = Join-Path $WorkDir "wheelhouse"

Set-Location $WorkDir

# 不清空已有文件，只确保目录存在（pip download 会自动跳过已下载的）
if (-not (Test-Path $WheelDir)) {
    New-Item -ItemType Directory -Name $WheelDir | Out-Null
    Write-Host "创建 wheelhouse 目录" -ForegroundColor Yellow
} else {
    $existingCount = (Get-ChildItem $WheelDir -Filter *.whl | Measure-Object).Count
    Write-Host "wheelhouse 目录已存在，已有 $existingCount 个包，将追加下载缺失的" -ForegroundColor Yellow
}

$Args = @("--platform", "manylinux2014_x86_64", "--python-version", "3.10", "--only-binary=:all:", "-i", $Mirror, "-d", $WheelDir)

# 第 1 批：小依赖
Write-Host "`n=== [1/5] 下载小依赖 ===" -ForegroundColor Green
@'
fastapi>=0.110.0
uvicorn[standard]>=0.27.0
python-multipart>=0.0.9
pydantic>=2.0
PyJWT==2.8.0
requests==2.31.0
python-dotenv==1.0.0
loguru==0.7.2
redis
rocketmq-python-client==5.1.1
aiohttp
'@ | Out-File requirements-small.txt -Encoding utf8

pip download -r requirements-small.txt @Args
Remove-Item requirements-small.txt

# 第 2 批：langchain 系列
Write-Host "`n=== [2/5] 下载 langchain 系列 ===" -ForegroundColor Green
@'
langgraph
langchain
langchain-core
langchain-openai
langchain-mcp-adapters>=0.2.2
'@ | Out-File requirements-langchain.txt -Encoding utf8

pip download -r requirements-langchain.txt @Args
Remove-Item requirements-langchain.txt

# 第 3 批：openai + mem0ai + fastmcp
Write-Host "`n=== [3/5] 下载 LLM 相关依赖 ===" -ForegroundColor Green
@'
openai
mem0ai
fastmcp
'@ | Out-File requirements-llm.txt -Encoding utf8

pip download -r requirements-llm.txt @Args
Remove-Item requirements-llm.txt

# 第 4 批：sentence-transformers（最大）
Write-Host "`n=== [4/5] 下载 sentence-transformers（含 torch）===" -ForegroundColor Green
pip download sentence-transformers==5.5.1 @Args

# 第 5 批：测试依赖（可选）
Write-Host "`n=== [5/5] 下载测试依赖 ===" -ForegroundColor Green
@'
pytest>=7.4.0
pytest-asyncio>=0.21.0
langfuse
'@ | Out-File requirements-test.txt -Encoding utf8

pip download -r requirements-test.txt @Args
Remove-Item requirements-test.txt

# 报告
$count = (Get-ChildItem $WheelDir -Filter *.whl | Measure-Object).Count
$bytes = (Get-ChildItem $WheelDir -Recurse | Measure-Object Length -Sum).Sum
$sizeGB = "{0:N2} GB" -f ($bytes / 1GB)

Write-Host "`n========================================" -ForegroundColor Yellow
Write-Host "下载完成！包数: $count，总大小: $sizeGB" -ForegroundColor Yellow
Write-Host "========================================" -ForegroundColor Yellow

# 验证是 Linux 版本
$linuxCount = (Get-ChildItem $WheelDir -Filter *.whl | Where-Object { $_.Name -match 'manylinux' }).Count
Write-Host "Linux 兼容包数: $linuxCount / $count" -ForegroundColor Cyan
