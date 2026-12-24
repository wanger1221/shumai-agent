# 把本仓库的修改提交并同步到 GitHub（每次修改后运行）
# 用法：powershell -ExecutionPolicy Bypass -File scripts\sync-github.ps1 -Message "feat: 改了什么"
# 凭据来源（按顺序）：$env:GITHUB_TOKEN -> 仓库根目录 .github_token -> 本机 Git 凭据管理器（已 github 登录过即可）
param([Parameter(Mandatory = $true)][string]$Message)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$owner = 'wanger1221'
$repoName = 'shumai-agent'
$branch = 'main'
$env:GIT_TERMINAL_PROMPT = '0'

function Get-GitHubToken {
  if ($env:GITHUB_TOKEN) { return $env:GITHUB_TOKEN.Trim() }
  $tf = Join-Path $root '.github_token'
  if (Test-Path -LiteralPath $tf) { $t = (Get-Content -LiteralPath $tf -Raw).Trim(); if ($t) { return $t } }
  try {
    $cred = ("protocol=https`nhost=github.com`n`n" | git credential fill) -join "`n"
    $m = [regex]::Match($cred, 'password=(.+)')
    if ($m.Success) { return $m.Groups[1].Value.Trim() }
  } catch {}
  return $null
}

$token = Get-GitHubToken
if (-not $token) { throw '没有 GitHub 凭据：请先运行 `git credential-manager github login` 完成浏览器授权，或放一个 .github_token 文件 / 设置 $env:GITHUB_TOKEN' }

Push-Location $root
try {
  if (-not (Test-Path -LiteralPath (Join-Path $root '.git'))) { git init -b $branch | Out-Null }
  git add -A
  $st = git status --porcelain
  if ($st) { git commit -m $Message | Out-Null } else { Write-Output '没有新的改动需要提交' }

  $api = 'https://api.github.com'
  $headers = @{ Authorization = "Bearer $token"; 'User-Agent' = 'shumai-sync'; Accept = 'application/vnd.github+json' }

  # 仓库不存在则自动创建（public）
  try { Invoke-RestMethod -Headers $headers -Uri "$api/repos/$owner/$repoName" -TimeoutSec 20 | Out-Null }
  catch {
    Write-Output "GitHub 上还没有 $owner/$repoName，正在创建…"
    $body = @{ name = $repoName; description = '书脉·读书智能体 — 会调用工具的读书学习智能体（EQ 同款内核）'; private = $false; has_issues = $true } | ConvertTo-Json
    Invoke-RestMethod -Method Post -Headers $headers -Uri "$api/user/repos" -Body $body -ContentType 'application/json' -TimeoutSec 30 | Out-Null
  }

  # 本机 GitHub 直连经常被重置，统一走 gh-proxy 镜像推送（与「小阮」仓库一致）
  $mirror = "https://gh-proxy.com/https://github.com/$owner/$repoName.git"
  $real = "https://github.com/$owner/$repoName.git"
  git remote remove origin 2>$null | Out-Null
  git remote add origin $mirror

  $b64 = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes("x-access-token:$token"))
  $out = git -c "http.extraHeader=Authorization: Basic $b64" push $mirror "${branch}:${branch}" 2>&1 | Out-String
  if ($LASTEXITCODE -ne 0) {
    Write-Output $out
    Write-Output '镜像推送失败，尝试直连 github.com …'
    $out = git -c "http.extraHeader=Authorization: Basic $b64" push $real "${branch}:${branch}" 2>&1 | Out-String
    if ($LASTEXITCODE -ne 0) { Write-Output $out; throw 'git push 失败，请检查网络或 GitHub 授权是否过期（重新执行 git credential-manager github login）' }
  }
  Write-Output "已同步到 GitHub ✓  https://github.com/$owner/$repoName"
} finally { Pop-Location }