[CmdletBinding()]
param(
    [double]$Speed = 0.65
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot
$Host.UI.RawUI.WindowTitle = 'CYBERCAM // LIVE OPS TERMINAL'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new()
[Console]::CursorVisible = $false
try {
    $Python = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path $Python)) { throw 'CyberCam environment missing. Run .\scripts\setup_windows.ps1 first.' }
    & $Python cyber_terminal.py --speed $Speed
} finally {
    [Console]::CursorVisible = $true
}
