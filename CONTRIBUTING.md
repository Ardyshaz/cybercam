# Contributing to CyberCam

Thank you for your interest in contributing to **CyberCam**! Contributions—bug fixes, new visual presets, mask assets, performance improvements, and documentation updates—are welcome.

## Core Privacy Guarantee

All contributions **must** preserve CyberCam's strict local privacy model:

1. **Zero Cloud / Zero Network:** Never transmit webcam frames, landmarks, audio, or telemetry to external APIs.
2. **Fail-Closed Masking:** When `privacy_mode` is enabled, unmasked raw frames must never reach the virtual camera output—even if optional AR/hand/object/voice subsystems fail.
3. **No Biometric Logging:** Logs (`logs/cybercam.log`) may only record lifecycle events and error messages—never frame data, landmarks, or voice transcripts.

## Development Setup (Windows 11)

```powershell
git clone https://github.com/Ardyshaz/cybercam.git
cd cybercam
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\setup_windows.ps1
```

## Running Tests Before Opening a PR

```powershell
.\.venv\Scripts\python.exe -m compileall -q app.py camera.py config.py mask.py tracker.py virtual_camera.py
.\.venv\Scripts\python.exe -m pytest -q
```

If your change affects inference, HUD layout, or rendering performance, also run:

```powershell
.\.venv\Scripts\python.exe scripts\benchmark_intelligence.py
```

## Pull Request Process

1. Fork the repository and create a descriptive feature or fix branch.
2. Keep changes focused and add/update tests in `tests/` where applicable.
3. Do not commit local `.venv/`, `logs/`, or personal recordings/screenshots containing unmasked faces.
4. Open a Pull Request describing what changed, how you verified it, and any hardware/OBS testing performed.

## Code of Conduct

Participation in this project is governed by our [Code of Conduct](CODE_OF_CONDUCT.md).
