# 安装、升级、检查和卸载菜单。用法见 README。不带参数只校验菜单文件，不碰相机。
param(
    [Alias('Upgrade', 'FirstInstall')][switch]$Install,
    [Alias('Health')][switch]$CheckOnly,
    [switch]$Uninstall,
    [switch]$Yes,
    [string]$SoPath = 'liba7r_menu_product_v21.so',
    [string]$ExpectedSha256 = '',
    [string]$Bundle = 'bundle'
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'  # 进度条会让下载慢很多
trap { Write-Host "没有完成：$_" -ForegroundColor Red; exit 1 }
[Net.ServicePointManager]::SecurityProtocol = 'Tls12'
$env:PYTHONUTF8 = 1
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch { }
Set-Location (Join-Path $PSScriptRoot '..')

function Find-Python {
    $ErrorActionPreference = 'SilentlyContinue'  # 没装 Python 时，Windows 自带的假 python 会报错
    foreach ($Name in '.venv\Scripts\python.exe', 'py', 'python') {
        if (Get-Command $Name) {
            $Path = & $Name -c 'import sys; print(sys.executable if sys.version_info >= (3, 9) else str())' 2>$null
            if ($Path) { return $Path }
        }
    }
}

function Save-Zip($Url, $Folder, $Sha256) {
    $Zip = Join-Path $env:TEMP ([IO.Path]::GetRandomFileName() + '.zip')
    Write-Host "下载 $Url"
    try {
        Invoke-WebRequest -UseBasicParsing -Uri $Url -OutFile $Zip
        if ($Sha256 -and (Get-FileHash -Algorithm SHA256 $Zip).Hash -ne $Sha256) { throw "下载的文件不完整，请再运行一次：$Url" }
        Expand-Archive -Path $Zip -DestinationPath $Folder -Force
    } finally {
        Remove-Item $Zip -ErrorAction SilentlyContinue
    }
}

$Python = Find-Python
if (-not $Python) { throw '没有找到 Python 3.9 或更新的版本。请到 https://www.python.org/downloads/ 安装，勾选 Add python.exe to PATH，然后再运行一次。' }

$Action = @(if ($Install) { 'install' }; if ($CheckOnly) { 'check' }; if ($Uninstall) { 'uninstall' })
if ($Action.Count -gt 1) { throw '-Install、-CheckOnly、-Uninstall 一次只能用一个' }

if ($Action) {  # 连接相机要用两个别人写的工具，缺了就下载
    if (-not (Test-Path 'tools\Sony-PMCA-RE\pmca\usb\sony.py')) {
        if (Test-Path 'tools\Sony-PMCA-RE') { throw 'tools\Sony-PMCA-RE 不完整，请删掉这个文件夹再运行一次' }
        $Commit = 'a82f5baaa8e9c3d9f28f94699e860fb2e48cc8e0'
        Save-Zip "https://github.com/ma1co/Sony-PMCA-RE/archive/$Commit.zip" 'tools'
        Move-Item "tools\Sony-PMCA-RE-$Commit" 'tools\Sony-PMCA-RE'
    }
    $Console = 'tools\pmca-reloaded\pmca-console.exe'  # 只用在真机上试过的 v1.18.2
    if (-not (Test-Path $Console) -or (Get-FileHash -Algorithm SHA256 $Console).Hash -ne '9f73fbd7fed9d03396e4cc25b37c612e0fc26b4d80615d63402ac57d70298d7a') {
        Save-Zip 'https://github.com/masterflai/pmca-re-reloaded/releases/download/v1.18.2/pmca-console-x86_64-windows.zip' 'tools\pmca-reloaded' '587e5bc33109f206a809c727df5a061e6e2753037889163d6f6e9cc219bea94c'
    }
}

$Extra = @(if ($ExpectedSha256) { '--sha256', $ExpectedSha256 }; if ($Yes) { '--yes' })
& $Python 'tools/deploy_so.py' @Action --so $SoPath --bundle $Bundle @Extra
exit $LASTEXITCODE
