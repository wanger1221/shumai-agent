# 把 src\index.html 发布到豆包托管应用 app_17mhe8fvus6
# 用法：powershell -ExecutionPolicy Bypass -File scripts\publish.ps1
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$src = Join-Path $root 'src\index.html'
$appId = 'app_17mhe8fvus6'
if (-not (Test-Path -LiteralPath $src)) { throw "找不到源码: $src" }

# lark-cli 需在含中文无关的临时工作目录下调用
$work = Join-Path $env:TEMP 'shumai_publish'
New-Item -ItemType Directory -Force -Path $work | Out-Null
$copy = Join-Path $work 'index.html'
Copy-Item -LiteralPath $src -Destination $copy -Force

$cli = (Get-Command lark-cli -ErrorAction SilentlyContinue).Source
if (-not $cli) {
  $cand = 'C:\Users\28488\AppData\Local\DoubaoWork\User Data\Default\sandbox_envs_dir\envs\b83a3e4e-6d7b-4f8b-b395-d99b1e1e539c\override_dlcs\lark-cli.exe'
  if (Test-Path -LiteralPath $cand) { $cli = $cand } else { throw '找不到 lark-cli，请先安装/登录豆包 CLI 环境' }
}
Push-Location $work
try {
  $out = & $cli apps +deploy --file-path './index.html' --app-id $appId | Out-String
  Write-Output $out
  if ($out -match '"release_id"\s*:\s*"(\d+)"') {
    $rid = $Matches[1]
    Write-Output "已受理发布 release_id=$rid，正在轮询状态…"
    for ($i = 0; $i -lt 40; $i++) {
      Start-Sleep -Seconds 4
      $st = & $cli apps +release-get --app-id $appId --release-id $rid | Out-String
      if ($st -match '"status"\s*:\s*"finished"') { Write-Output '发布完成 ✓'; Write-Output $st; break }
      if ($st -match '"status"\s*:\s*"failed"') { Write-Output '发布失败 ✗'; Write-Output $st; break }
      if ($i -eq 39) { Write-Output '轮询超时，请稍后用 +release-get 手动确认'; Write-Output $st }
    }
  }
} finally { Pop-Location }