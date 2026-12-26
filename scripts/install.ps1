<#
.SYNOPSIS
    Sony A7R III (ILCE-7RM3, FW 3.10) 自定义菜单一键安装 / 校验脚本。
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\install.ps1
    powershell -ExecutionPolicy Bypass -File scripts\install.ps1 -CheckOnly
    powershell -ExecutionPolicy Bypass -File scripts\install.ps1 -SoPath path\to\liba7r_menu_product_v21.so -ExpectedSha256 <sha256>
#>
param(
    [string]$SoPath = "build\vmR3\check\liba7r_menu_product_v21.so",
    [string]$ExpectedSha256 = "",
    [switch]$CheckOnly,
    [switch]$Yes
)

$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $RepoRoot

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

if ($CheckOnly) {
    & $Python "tools\deploy_so.py" $FullSo --direct --check
    exit $LASTEXITCODE
}

Write-Host ""
Write-Host "[安全提示] 仅限本人合法拥有的 Sony ILCE-7RM3 (A7R III) FW 3.10！" -ForegroundColor Yellow
Write-Host "  - 请确保相机电量充足、已通过 USB 连接并处于开机状态；" -ForegroundColor Yellow
Write-Host "  - 首次使用若弹出 Windows UAC 授权窗口，请点击「是」；" -ForegroundColor Yellow
Write-Host "  - 部署走 .new -> SHA1 校验 -> sync -> 原子 mv -> 重启。" -ForegroundColor Yellow
Write-Host ""

if (-not $Yes) {
    $ans = Read-Host "确认继续刷入上述模块到相机吗？(输入 yes 继续)"
    if ($ans -ne "yes") {
        Write-Host "已取消操作。"
        exit 0
    }
}

& $Python "tools\deploy_so.py" $FullSo --direct
exit $LASTEXITCODE
