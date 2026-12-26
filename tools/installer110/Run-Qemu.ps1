param([switch]$CheckOnly)
$ErrorActionPreference = 'Stop'
Push-Location (Resolve-Path (Join-Path $PSScriptRoot '..\..'))
try {
    python tools/installer110/build_guard.py
    if ($LASTEXITCODE -ne 0) { throw 'Guard build failed' }
    wsl.exe --exec python3 tools/installer110/test_store.py
    if ($LASTEXITCODE -ne 0) { throw 'Store tests failed' }
    wsl.exe --exec python3 tools/installer110/preflight.py
    if ($LASTEXITCODE -ne 0) { throw 'QEMU inputs failed verification' }
    if (!$CheckOnly) {
        $tag = 'guard110' + [guid]::NewGuid().ToString('N').Substring(0,10)
        Write-Host "QEMU only. Run $tag"
        wsl.exe --exec env "LAB_TAG=$tag" python3 -u tools/installer110/cycle110.py
        if ($LASTEXITCODE -ne 0) { throw "Run failed. Keep evidence in ~/emu/life26/$tag" }
    }
} finally { Pop-Location }
