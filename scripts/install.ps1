# v1.0.1. Default is offline. No bypass switch.
param(
    [string]$SoPath = "liba7r_menu_product_v21.so",
    [string]$ExpectedSha256 = "",
    [string]$Bundle = "",
    [switch]$FirstInstall,
    [switch]$CheckOnly,
    [switch]$Health,
    [switch]$Upgrade
)
$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $RepoRoot

if ($FirstInstall) {
    if (-not $Bundle) { throw "使用 -FirstInstall 时必须指定 -Bundle <组件目录>" }
    $Python = if (Test-Path ".venv\Scripts\python.exe") { ".venv\Scripts\python.exe" } else { "python" }
    & $Python 'tools/first_install.py' --bundle $Bundle
    exit $LASTEXITCODE
}

if (-not (Test-Path $SoPath)) {
    throw "找不到模块文件: $SoPath 。请先从 GitHub Releases 下载 liba7r_menu_product_v21.so 或自行编译。"
}

$FullSo = (Resolve-Path $SoPath).Path
$Hash = (Get-FileHash -Algorithm SHA256 -Path $FullSo).Hash.ToLowerInvariant()
Write-Host "目标文件 : $FullSo" -ForegroundColor Cyan
Write-Host "SHA-256  : $Hash" -ForegroundColor Cyan

if ($ExpectedSha256 -and ($Hash -ne $ExpectedSha256.ToLowerInvariant())) {
    throw "SHA-256 校验失败！期望 $ExpectedSha256，实际 $Hash 。已中止，未触碰相机。"
}

if ($Hash -ne 'd7e8a377213d85e1488156ec4a396372e654ac55a9b7c6dfd9c379ed3ae606dc') { throw 'Wrong release binary' }
if (([int][bool]$CheckOnly + [int][bool]$Upgrade + [int][bool]$Health) -gt 1) { throw 'Choose one mode' }
if (-not ($CheckOnly -or $Health -or $Upgrade)) { Write-Host 'Offline integrity OK. No device access.'; exit 0 }
$Python = if (Test-Path ".venv\Scripts\python.exe") { ".venv\Scripts\python.exe" } else { "python" }
Write-Host "Python   : $Python"

# 前置依赖检查（防止全新克隆用户直接运行报 ModuleNotFoundError）
$Missing = @()
if (-not (Test-Path "tools\Sony-PMCA-RE\pmca\usb\sony.py")) {
    $Missing += "缺少 tools\Sony-PMCA-RE -> 请运行: git clone https://github.com/ma1co/Sony-PMCA-RE.git tools/Sony-PMCA-RE"
}
if (-not (Test-Path "tools\pmca-reloaded\pmca-console.exe")) {
    $Missing += "缺少 tools\pmca-reloaded\pmca-console.exe -> 请从 https://github.com/masterflai/pmca-re-reloaded/releases/latest 下载 pmca-console-x86_64-windows.zip 解压放到 tools\pmca-reloaded\"
}
& $Python -c "import importlib.util, sys; ok = importlib.util.find_spec('Cryptodome') or importlib.util.find_spec('Crypto'); sys.exit(0 if ok else 1)" 2>$null
if ($LASTEXITCODE -ne 0) {
    $Missing += "缺少 Python 依赖 pycryptodome -> 请运行: $Python -m pip install pycryptodome"
}
if ($Missing.Count -gt 0) {
    Write-Host "`n[前置依赖缺失] 请先完成以下步骤后重试：" -ForegroundColor Red
    $Missing | ForEach-Object { Write-Host "  - $_" -ForegroundColor Yellow }
    exit 1
}


$Mode = '--check'
if ($Health) { $Mode = '--health' }
if ($Upgrade) {
    Write-Warning 'Preview upgrade only. Existing loader required. No automatic reboot.'
    if ((Read-Host 'Verify camera, firmware and charge >=50%. Type ILCE-7RM3 3.10 to continue') -cne 'ILCE-7RM3 3.10') { exit 2 }
    $Mode = '--upgrade'
}
& $Python 'tools/deploy_so.py' $FullSo --direct $Mode
exit $LASTEXITCODE
