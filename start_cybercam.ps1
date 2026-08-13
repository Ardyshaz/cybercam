[CmdletBinding()]
param(
    [int]$Camera = -1,
    [switch]$PreviewOnly,
    [switch]$ListCameras
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot
$Python = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $Python)) { throw 'Environment missing. Run .\scripts\setup_windows.ps1 first.' }
if (-not (Test-Path 'models\face_landmarker.task')) { throw 'Face model missing. Run .\scripts\setup_windows.ps1 first.' }
$Arguments = @('app.py')
if ($Camera -ge 0) { $Arguments += @('--camera', $Camera) }
if ($PreviewOnly) { $Arguments += '--preview-only' }
if ($ListCameras) { $Arguments += '--list-cameras' }
& $Python @Arguments
exit $LASTEXITCODE

