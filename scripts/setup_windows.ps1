[CmdletBinding()]
param([switch]$WithVoice)

$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

function Find-Python311 {
    try {
        $candidate = & py -3.11 -c "import sys; print(sys.executable)" 2>$null
        if ($LASTEXITCODE -eq 0) { return $candidate.Trim() }
    } catch {}
    return $null
}

$Python311 = Find-Python311
if (-not $Python311) {
    Write-Host 'Python 3.11 is missing; installing the official per-user build...'
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        throw 'winget is unavailable. Install Python 3.11 x64 from https://www.python.org/downloads/windows/ and rerun this script.'
    }
    winget install --id Python.Python.3.11 --exact --scope user --accept-package-agreements --accept-source-agreements
    $Python311 = Find-Python311
    if (-not $Python311) { throw 'Python 3.11 installation completed but the py launcher cannot find it. Reopen PowerShell and rerun.' }
}

if (-not (Test-Path '.venv\Scripts\python.exe')) {
    & $Python311 -m venv .venv
}
& .\.venv\Scripts\python.exe -m pip install --upgrade pip setuptools wheel
& .\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt

$ModelUrl = 'https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task'
$ModelPath = Join-Path $ProjectRoot 'models\face_landmarker.task'
if (-not (Test-Path $ModelPath) -or (Get-Item $ModelPath).Length -lt 500000) {
    Invoke-WebRequest -Uri $ModelUrl -OutFile $ModelPath
}

$Models = @(
    @{ Url = 'https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/1/gesture_recognizer.task'; Path = 'models\gesture_recognizer.task'; Minimum = 1000000 },
    @{ Url = 'https://storage.googleapis.com/mediapipe-models/object_detector/efficientdet_lite0/int8/1/efficientdet_lite0.tflite'; Path = 'models\efficientdet_lite0.tflite'; Minimum = 1000000 }
)
foreach ($Model in $Models) {
    $Target = Join-Path $ProjectRoot $Model.Path
    if (-not (Test-Path $Target) -or (Get-Item $Target).Length -lt $Model.Minimum) {
        Invoke-WebRequest -Uri $Model.Url -OutFile $Target
    }
}

if ($WithVoice) {
    & .\.venv\Scripts\python.exe -m pip install -r requirements-voice.txt
    $VoiceFolder = Join-Path $ProjectRoot 'models\vosk-model-small-en-us-0.15'
    if (-not (Test-Path $VoiceFolder)) {
        $VoiceZip = Join-Path $env:TEMP 'cybercam-vosk-en-us.zip'
        Invoke-WebRequest -Uri 'https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip' -OutFile $VoiceZip
        Expand-Archive -LiteralPath $VoiceZip -DestinationPath (Join-Path $ProjectRoot 'models') -Force
        Remove-Item -LiteralPath $VoiceZip
    }
}

& .\.venv\Scripts\python.exe -m compileall -q app.py camera.py config.py mask.py tracker.py virtual_camera.py vision.py pipeline.py effects
& .\.venv\Scripts\python.exe -m pytest -q
Write-Host ''
Write-Host 'CyberCam setup complete. Run .\start_cybercam.ps1'
