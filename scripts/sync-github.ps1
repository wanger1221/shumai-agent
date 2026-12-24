# 把本仓库的修改提交并同步到 GitHub（每次修改后运行）
# 用法：powershell -ExecutionPolicy Bypass -File scripts\sync-github.ps1 -Message "feat: 改了什么"
# 首次使用：在仓库根目录放一个 .github_token 文件（一行 GitHub PAT，具有 repo 权限；已被 .gitignore 忽略）
#   也可以提前设置环境变量 $env:GITHUB_TOKEN
param([Parameter(Mandatory = $true)][string]$Message)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$owner = 'wanger1221'
$repoName = 'shumai-agent'
$branch = 'main'

$token = $env:GITHUB_TOKEN
if (-not $token) {
  $tf = Join-Path $root '.github_token'
  if (Test-Path -LiteralPath $tf) { $token = (Get-Content -LiteralPath $tf -Raw).Trim() }
}
if (-not $token) { throw '缺少 GitHub Token：请在仓库根目录创建 .github_token 文件写入 PAT，或先设置 $env:GITHUB_TOKEN' }

Push-Location $root
try {
  if (-not (Test-Path -LiteralPath (Join-Path $root '.git'))) {
    git init -b $branch | Out-Null
  }
  git add -A
  $st = git status --porcelain
  if ($st) { git commit -m $Message | Out-Null } else { Write-Output '没有新的改动需要提交' }

  $api = 'https://api.github.com'
  $headers = @{ Authorization = "Bearer $token"; 'User-Agent' = 'shumai-sync'; Accept = 'application/vnd.github+json' }

  # 仓库不存在则自动创建（private=false）
  try { Invoke-RestMethod -Headers $headers -Uri "$api/repos/$owner/$repoName" -TimeoutSec 20 | Out-Null }
  catch {
    Write-Output "GitHub 上还没有 $owner/$repoName，正在创建…"
    $body = @{ name = $repoName; description = '书脉·读书智能体 — 会调用工具的读书学习智能体（EQ 同款内核）'; private = $false; has_issues = $true } | ConvertTo-Json
    Invoke-RestMethod -Method Post -Headers $headers -Uri "$api/user/repos" -Body $body -ContentType 'application/json' -TimeoutSec 30 | Out-Null
  }

  $remote = "https://github.com/$owner/$repoName.git"
  git remote remove origin 2>$null | Out-Null
  git remote add origin $remote
  # 用临时令牌推送，不落盘保存令牌
  $pushUrl = "https://x-access-token:$token@github.com/$owner/$repoName.git"
  git push $pushUrl "${branch}:${branch}" 2>&1 | Out-String | Write-Output
  if ($LASTEXITCODE -ne 0) { throw "git push 失败（检查 token 是否有 repo 权限：Contents read/write + Administration read/write 以创建仓库）" }
  Write-Output "已同步到 GitHub ✓  $remote"
} finally { Pop-Location }