# 构建书脉·读书智能体 Android APK
# 用法：pwsh -File build_apk.ps1
# 依赖：复用同盘「小阮」目录里的 JDK17 + Android SDK build-tools 34（路径可通过 SHUMAI_TOOLS 覆盖）
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$manifestRel = 'android\AndroidManifest.xml'
$ver = '1.4.0'
if ((Get-Content -Raw -LiteralPath (Join-Path $root $manifestRel)) -match 'android:versionName="([^"]+)"') { $ver = $Matches[1] }

$toolsRoot = $env:SHUMAI_TOOLS
if (-not $toolsRoot) { $toolsRoot = Join-Path (Split-Path -Parent $root) '小阮\tools' }
$jdk = $env:JAVA_HOME
if (-not $jdk -or -not (Test-Path (Join-Path $jdk 'bin\javac.exe'))) {
  $cand = Get-ChildItem -LiteralPath (Join-Path $toolsRoot 'jdk') -Directory -ErrorAction SilentlyContinue | Where-Object { Test-Path (Join-Path $_.FullName 'bin\javac.exe') } | Select-Object -First 1
  if (-not $cand) { throw "找不到 JDK，请设置 JAVA_HOME 或 SHUMAI_TOOLS" }
  $jdk = $cand.FullName
}
$sdk = $env:ANDROID_SDK_ROOT
if (-not $sdk) { $sdk = $env:ANDROID_HOME }
if (-not $sdk -or -not (Test-Path (Join-Path $sdk 'build-tools\34.0.0\aapt2.exe'))) { $sdk = Join-Path $toolsRoot 'android-sdk' }
$bt = Join-Path $sdk 'build-tools\34.0.0'
$plat = Join-Path $sdk 'platforms\android-34\android.jar'
if (-not (Test-Path -LiteralPath $plat)) { throw "找不到 android-34 platform：$plat" }
$env:JAVA_HOME = $jdk

$py = $env:SHUMAI_PYTHON
if (-not $py -or -not (Test-Path $py)) {
  $pyCand = 'C:\Users\28488\AppData\Local\DoubaoWork\User Data\sandbox_runtime\bases\443d029cf52a32ab98529bf54f395ce1\python\python.exe'
  if (Test-Path -LiteralPath $pyCand) { $py = $pyCand } else { $py = 'python' }
}

Push-Location -LiteralPath $root
try {
  # 1) 同步 H5 源码到 android assets 并确保脚本可复制
  New-Item -ItemType Directory -Force -Path 'android\assets', 'dist' | Out-Null
  Copy-Item -LiteralPath 'src\index.html' -Destination 'android\assets\index.html' -Force

  $outRel = 'build\out'
  if (Test-Path -LiteralPath $outRel) { Remove-Item -LiteralPath $outRel -Recurse -Force }
  New-Item -ItemType Directory -Force -Path "$outRel\gen", "$outRel\classes", "$outRel\dex" | Out-Null

  # 2) aapt2 编译资源 + 链接基础 APK
  & "$bt\aapt2.exe" compile --dir 'android\res' -o "$outRel\res.zip"
  if ($LASTEXITCODE -ne 0) { throw 'aapt2 compile failed' }
  & "$bt\aapt2.exe" link -o "$outRel\base.apk" -I $plat --manifest $manifestRel -A 'android\assets' -R "$outRel\res.zip" --java "$outRel\gen" --min-sdk-version 24 --target-sdk-version 34 --auto-add-overlay
  if ($LASTEXITCODE -ne 0) { throw 'aapt2 link failed' }

  # 3) 编译 Java -> d8 转 dex
  $srcs = @('android\src\com\shumai\agent\MainActivity.java', "$outRel\gen\com\shumai\agent\R.java")
  & "$jdk\bin\javac.exe" -source 8 -target 8 -encoding UTF-8 -classpath $plat -d "$outRel\classes" $srcs
  if ($LASTEXITCODE -ne 0) { throw 'javac failed' }
  $classes = Get-ChildItem -LiteralPath "$outRel\classes" -Recurse -Filter '*.class' | ForEach-Object { $_.FullName }
  & "$bt\d8.bat" --lib $plat --min-api 24 --output "$outRel\dex" $classes
  if ($LASTEXITCODE -ne 0) { throw 'd8 failed' }

  & $py -c "import zipfile; z=zipfile.ZipFile(r'$outRel\base.apk','a'); z.write(r'$outRel\dex\classes.dex','classes.dex'); z.close(); print('dex added')"
  if ($LASTEXITCODE -ne 0) { throw 'dex append failed' }

  # 4) 对齐 + 签名
  & "$bt\zipalign.exe" -f -p 4 "$outRel\base.apk" "$outRel\aligned.apk"
  if ($LASTEXITCODE -ne 0) { throw 'zipalign failed' }

  $ksDir = 'keystore'
  $ks = "$ksDir\shumai-release.keystore"
  $ksPass = $env:SHUMAI_KS_PASS
  if (-not $ksPass) { $ksPass = 'shumaipass123' }
  if (-not (Test-Path -LiteralPath $ks)) {
    New-Item -ItemType Directory -Force -Path $ksDir | Out-Null
    & "$jdk\bin\keytool.exe" -genkeypair -v -keystore $ks -storepass $ksPass -keypass $ksPass -alias shumai -keyalg RSA -keysize 2048 -validity 10000 -dname 'CN=Shumai, OU=Dev, O=Shumai Agent, L=Kunming, ST=Yunnan, C=CN' 2>&1 | Out-String | Write-Output
    if ($LASTEXITCODE -ne 0) { throw 'keytool failed' }
  }
  $finalRel = "dist\shumai-agent-v$ver.apk"
  & "$jdk\bin\java.exe" -jar "$bt\lib\apksigner.jar" sign --ks $ks --ks-pass "pass:$ksPass" --key-pass "pass:$ksPass" --out $finalRel "$outRel\aligned.apk"
  if ($LASTEXITCODE -ne 0) { throw 'apksigner failed' }
  & "$jdk\bin\java.exe" -jar "$bt\lib\apksigner.jar" verify --verbose $finalRel
  & "$bt\aapt2.exe" dump badging $finalRel | Select-String -Pattern 'package:|sdkVersion|targetSdkVersion|application-label:|uses-permission'
  Copy-Item -LiteralPath $finalRel -Destination "dist\书脉-读书智能体-v$ver.apk" -Force
  Get-FileHash -Algorithm SHA256 -LiteralPath $finalRel | Format-List
  Get-Item -LiteralPath $finalRel | Select-Object FullName, Length
} finally {
  Pop-Location
}