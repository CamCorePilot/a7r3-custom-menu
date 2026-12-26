# send.ps1 "<command line>" [-Wait seconds]  : append one command to the daemon's cmds.txt and print what the daemon logs for it.
param([Parameter(Mandatory)][string]$Cmd, [int]$Wait = 20, [string]$Work = (Join-Path $PSScriptRoot '..\..\dumps\s1'))
$log = Join-Path $Work 'out.log'; $cmds = Join-Path $Work 'cmds.txt'
function Read-Shared($p) { $fs = [IO.File]::Open($p, 'Open', 'Read', 'ReadWrite'); $sr = New-Object IO.StreamReader($fs, [Text.Encoding]::UTF8); $t = $sr.ReadToEnd(); $sr.Close(); $t }
$verb = ($Cmd.Trim() -split '\s+')[0]
$before = (Read-Shared $log).Length
Add-Content -LiteralPath $cmds -Value $Cmd -Encoding ascii
$deadline = (Get-Date).AddSeconds($Wait)
do {
    Start-Sleep -Milliseconds 300
    $new = (Read-Shared $log).Substring($before)
    if ($new -match "(?m)^\[\d\d:\d\d:\d\d\] (OK|ERR) $([regex]::Escape($verb))\b" -or $new -match 'FATAL|STOPPED') { break }
} while ((Get-Date) -lt $deadline)
if ($new.Length -gt 6000) { $new.Substring(0, 6000) + "`n...[cut]" } elseif ($new) { $new.TrimEnd() } else { '(no reply within ' + $Wait + ' s)' }
