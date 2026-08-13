# CyberCam

CyberCam is a fully local, privacy-first Windows virtual webcam. It captures a physical camera, tracks faces with MediaPipe, covers them with an opaque cyberpunk helmet, and sends only the sanitized result to OBS Virtual Camera. No frames, landmarks, or biometric data leave the PC or enter logs.

## Screenshots

### Privacy-safe face tracking

![CyberCam tracking a face with the cyberpunk privacy mask and HUD](Screenshot_10.png)

### Cyberpunk mask preview

![CyberCam cyberpunk helmet mask covering a detected face](Screenshot_7.png)

### Privacy fallback

![CyberCam full-frame privacy shield shown when no face is detected](Screenshot_6.png)

### OBS streaming layout

![CyberCam live feed and synthetic operations console in an OBS overlay](Screenshot_8.png)

## Setup

Requirements: Windows 11 x64, OBS Studio, and a physical webcam. From PowerShell in this directory:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\setup_windows.ps1
.\start_cybercam.ps1 -ListCameras
.\start_cybercam.ps1 -Camera 0
```

The setup script installs Python 3.11 per-user if needed, creates `.venv`, installs the fully pinned `requirements-lock.txt`, downloads Google's official Face Landmarker model, and runs the automated checks. `requirements.txt` records the supported direct dependency ranges. FFmpeg is not required.

If OBS Virtual Camera is not registered, close OBS, then right-click this file and choose **Run as administrator**:

```text
C:\Program Files\obs-studio\data\obs-plugins\win-dshow\virtualcam-install.bat
```

## Controls

- `F1`: decorative mask on/off (the opaque privacy shield remains)
- `F2`: mirror on/off
- `F3`: reset tracking calibration
- `F4`: debug HUD on/off
- `F5`: all optional AI effects/inference
- `F6`: hand and gesture effects
- `F7`: object recognition/effects
- `F8`: particles
- `F9`: cycle Cyberpunk / Matrix / Red Alert / Stealth / Minimal preset
- `F10`: smart operations HUD
- `F11`: visual event console
- `F12`: context analysis
- `G`: debounced gesture-command mode (off by default)
- `V`: toggle local Jarvis voice-command mode (enabled by default when the model is installed)
- `A`: toggle local sound effects and JARVIS voice responses
- `B`: toggle the energy blade on the latest visible hand
- `T`: toggle spoken JARVIS responses while retaining sound effects
- `[` / `]`: lower / raise CyberCam master volume
- `1` / `2` / `3` / `4`: face / hand / object / gesture effect groups
- `+` / `-`: mask size
- Arrow keys: mask offset
- `Esc`: save adjustments and exit

Use `--preview-only` only for diagnostics when the OBS camera is unavailable. Strict privacy remains enabled by default. Until tracking is stable—and whenever it is lost—the output becomes a full-frame privacy placeholder.

## OBS setup

1. Close OBS before starting CyberCam so it can own the single OBS virtual-camera endpoint.
2. Start CyberCam. Do **not** click OBS's **Start Virtual Camera** button.
3. In the scene, add **Video Capture Device**, choose **OBS Virtual Camera**, and crop/scale it into the top webcam area.
4. Add **Display Capture** separately beneath it for VS Code, browser, terminal, or desktop content.
5. Add your portrait cyberpunk overlay above both sources.

OBS exposes one built-in virtual camera. It cannot simultaneously transport CyberCam into OBS and serve as OBS's final virtual-camera output. That later workflow requires a second driver such as Unity Capture.

## Configuration and diagnostics

Edit `config.json` to select a camera, resolution, tracking smoothing, mask offsets, and local asset/model paths. Command-line `--camera INDEX` overrides the configured index for the current run. The camera list labels device names and virtual inputs; automatic fallback refuses virtual cameras to prevent recursion.

Logs are written to `logs/cybercam.log` with rotation. They contain lifecycle information and errors only—never images, frames, landmarks, or transforms.

## Local AR effects

CyberCam optionally runs the bundled MediaPipe Gesture Recognizer and EfficientDet-Lite0 models entirely on the PC. Hand inference defaults to 15 FPS and object inference to 8 FPS while their latest states are rendered at camera speed. Object frames use a 416×416 aspect-preserving letterbox, a low candidate threshold, and two-frame confirmation before display. Supported classes are cell phone, laptop, keyboard, mouse, cup, bottle, book, TV/monitor, and remote. Hand gestures drive palm rings, pointing tracers, pinch energy, fist/victory effects and motion particles. Supported objects receive tracked scan brackets and labels. Effects automatically reduce particles under load; optional inference failure never disables the authoritative face privacy pipeline.

The intelligence HUD anchors callouts to tracked entities, avoids occupied regions, animates object scan states, derives conservative motion/context labels, and scales decorative quality using measured live FPS. Privacy and face masking never participate in quality degradation.

Optional English-only voice commands use Vosk fully offline. Install the dependency and official small model explicitly:

```powershell
.\scripts\setup_windows.ps1 -WithVoice
```

Commands require the wake word `Jarvis` and are restricted to CyberCam presentation controls; microphone audio and transcripts are never saved. If Vosk or its model is absent, core CyberCam starts normally with voice disabled.

Energy blade voice commands are: `activate energy blade`, `arm blade`, `deactivate energy blade`, `blade off`, and `blade status`. Blade gestures use Fist to arm, Open Palm to deactivate, and Pinch to toggle. The last activating hand owns the single decorative blade; its gestures take priority only on that hand.

## Local sound and JARVIS responses

CyberCam preloads a small PCM WAV bank from `assets/audio` and has a synthesized fallback for missing assets. Named face, privacy, gesture, object, scanner, command, protocol, alert, and preset events run through a priority queue, never in the camera/render loop. High-priority privacy/alert events can interrupt lower-priority effects, speech never overlaps, and CyberCam's own SFX duck during Windows SAPI speech. Configure master/SFX/voice volume, device, feature groups, and ducking under `audio` in `config.json`. No microphone recording, synthesized audio, or transcript is saved.

For OBS, capture the CyberCam process using **Application Audio Capture**, or enable **Desktop Audio**. Headphones are recommended when voice recognition and spoken responses run together to avoid microphone feedback.

Run the headless full-intelligence benchmark with:

```powershell
.\.venv\Scripts\python.exe scripts\benchmark_intelligence.py
```

## Animated OBS terminal

Launch the harmless cyberpunk visual simulation in a separate PowerShell window:

```powershell
.\start_cyber_terminal.ps1
```

The default is a slow cinematic pace with readable logs, large phase headings, simulated failures, retry countdowns, and second-wave sequences. Use `-Speed 0.5` for slower drama or `-Speed 1.0` for a faster feed.

Capture the window titled `CYBERCAM // LIVE OPS TERMINAL` using OBS Window Capture. The animation uses only generated text, documentation-range IP addresses, and local visual effects; it performs no network operations.

Run checks manually with:

```powershell
.\.venv\Scripts\python.exe -m compileall -q app.py camera.py config.py mask.py tracker.py virtual_camera.py
.\.venv\Scripts\python.exe -m pytest -q
```

## Full documentation

- [User guide](docs/CYBERCAM_GUIDE.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Hardware acceptance status](HARDWARE_ACCEPTANCE.md)
