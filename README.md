# CyberCam

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](requirements.txt)
[![Platform](https://img.shields.io/badge/Platform-Windows%2011%20x64-0078D6?logo=windows&logoColor=white)](HARDWARE_ACCEPTANCE.md)
[![OBS Virtual Camera](https://img.shields.io/badge/OBS-Virtual%20Camera-302E31?logo=obsstudio&logoColor=white)](#obs-setup)
[![Privacy](https://img.shields.io/badge/Privacy-100%25%20Local%20%7C%20Zero%20Cloud-ff00aa)](SECURITY.md)

> **Privacy-first, 100% local AI virtual webcam for Windows 11 & OBS Studio** — real-time MediaPipe face tracking with a head-tilting cyberpunk helmet mask, hand & gesture AR overlays, object scanning HUD, offline Vosk voice commands, local SFX/JARVIS TTS, and an automatic full-frame privacy shield.

[Screenshots](#screenshots) · [Features](#key-features) · [Quick Start](#quick-start) · [Controls](#controls) · [OBS Setup](#obs-setup) · [AR, Voice & Audio](#local-ar-effects-voice--audio) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

---

![CyberCam live face masking and hand tracking HUD](2.png)
*Real-time local MediaPipe face masking (`IDENTITY: ENCRYPTED`) paired with hand/finger AR tracking and operations HUD — zero frames ever leave your PC.*

---

## Screenshots

| Head-Tilt Face Masking & Smart HUD (`30 FPS`) | Portrait OBS Layout + Live Ops Terminal |
| :---: | :---: |
| ![CyberCam tracking a tilted head with cyberpunk mask and HUD](Screenshot_10.png) | <img src="Screenshot_8.png" alt="CyberCam live feed and synthetic operations console in an OBS overlay" width="280"> |

| Full-Frame Privacy Shield Fallback | Base Cyberpunk Helmet Mask Preview |
| :---: | :---: |
| ![CyberCam full-frame privacy shield when no face is detected](Screenshot_6.png) | ![CyberCam cyberpunk helmet mask covering a detected face](Screenshot_7.png) |

---

## Key Features

- **Strict Fail-Closed Face Privacy:** Covers detected faces with an opaque, smoothed, rotation-aware cyberpunk helmet before output reaches OBS Virtual Camera. Until tracking stabilizes—and whenever tracking is lost—the output automatically switches to a full-frame `PRIVACY SHIELD ACTIVE` placeholder.
- **100% Local Processing (Zero Cloud):** Runs entirely on CPU/local hardware using MediaPipe, OpenCV, and optional offline Vosk speech recognition. No webcam frames, face landmarks, audio recordings, or transcripts ever leave your machine or enter log files.
- **Real-Time AR Effects & Smart HUD:** Optional local hand/gesture recognition (15 FPS), EfficientDet-Lite0 object scanning (8 FPS for phones, laptops, keyboards, mice, cups, bottles, books, monitors, remotes), energy blade hand effects, particle systems, and 5 visual presets (`Cyberpunk`, `Matrix`, `Red Alert`, `Stealth`, `Minimal`).
- **Offline `Jarvis` Voice Commands & Local SFX:** Optional English offline voice control via Vosk plus a low-latency PCM WAV bank and Windows SAPI spoken responses with automatic audio ducking.
- **OBS-Ready Streaming Companion:** Includes an animated `CYBERCAM // LIVE OPS TERMINAL` PowerShell visual simulator (`start_cyber_terminal.ps1`) for dual-pane portrait/landscape OBS overlays.

### Pipeline Architecture

```text
Physical Webcam ─▶ OpenCV ─▶ MediaPipe (Face + Optional Hands/Objects)
                                         │
                                         ▼
                     Fail-Closed Privacy Mask + Cyberpunk AR HUD
                                         │
                                         ▼
                      OBS Virtual Camera ─▶ OBS Studio Scene
```

---

## Quick Start

### Prerequisites
- **Windows 11 x64**
- **OBS Studio** (with OBS Virtual Camera registered)
- A physical webcam

### Installation & Launch
From PowerShell in the repository directory:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\setup_windows.ps1
.\start_cybercam.ps1 -ListCameras
.\start_cybercam.ps1 -Camera 0
```

`setup_windows.ps1` installs Python 3.11 per-user if needed, creates `.venv`, installs the pinned `requirements-lock.txt`, downloads Google's official Face Landmarker model, and runs the automated test suite. FFmpeg is not required.

If OBS Virtual Camera is not yet registered, close OBS, then right-click and **Run as administrator**:

```text
C:\Program Files\obs-studio\data\obs-plugins\win-dshow\virtualcam-install.bat
```

Use `--preview-only` only for local diagnostics when OBS Virtual Camera is unavailable.

---

## Controls

### Core, Privacy & Calibration
| Key | Action |
| :--- | :--- |
| `F1` | Toggle decorative helmet mask on/off *(opaque privacy shield remains active)* |
| `F2` | Toggle camera horizontal mirror |
| `F3` | Reset tracking calibration |
| `F4` | Toggle debug HUD |
| `+` / `-` | Adjust helmet mask scale |
| `Arrow Keys` | Adjust helmet mask X/Y offset |
| `Esc` | Save adjustments to `config.json` and exit |

### AR Effects, Presets & Smart HUD
| Key | Action |
| :--- | :--- |
| `F5` | Toggle all optional AI effects / inference |
| `F6` | Toggle hand & gesture effects |
| `F7` | Toggle object recognition & scan brackets |
| `F8` | Toggle particle effects |
| `F9` | Cycle preset (`Cyberpunk` / `Matrix` / `Red Alert` / `Stealth` / `Minimal`) |
| `F10` | Toggle smart operations HUD |
| `F11` | Toggle visual event console |
| `F12` | Toggle context analysis |
| `1` / `2` / `3` / `4` | Toggle face / hand / object / gesture effect groups |

### Voice, Audio & Energy Blade
| Key | Action |
| :--- | :--- |
| `V` | Toggle offline `Jarvis` voice-command mode *(on by default when Vosk model is installed)* |
| `G` | Toggle debounced gesture-command mode *(off by default)* |
| `B` | Toggle Energy Blade on the latest visible hand |
| `A` | Toggle local sound effects and JARVIS voice responses |
| `T` | Toggle spoken JARVIS responses while keeping SFX |
| `[` / `]` | Lower / raise CyberCam master volume |

---

## OBS Setup

1. **Close OBS** before starting CyberCam so CyberCam can own the OBS Virtual Camera endpoint.
2. **Start CyberCam.** Do **not** click OBS's *Start Virtual Camera* button.
3. In your OBS scene, add **Video Capture Device** → select **OBS Virtual Camera**, and crop/scale it into your webcam frame.
4. Add **Display Capture** (or **Window Capture** for the Live Ops Terminal) beneath it.
5. Place your cyberpunk overlay frame on top of both sources.

> **Note:** OBS provides one built-in virtual camera endpoint. To transport CyberCam into OBS *and* also send OBS's final output as a second virtual camera to Zoom/Teams/Discord, install a second virtual camera driver such as Unity Capture.

---

## Local AR Effects, Voice & Audio

### Optional Hand, Object & Energy Blade AR
CyberCam runs bundled MediaPipe Gesture Recognizer (15 FPS) and EfficientDet-Lite0 (8 FPS) models locally while rendering at full camera speed. Supported object classes include `cell phone`, `laptop`, `keyboard`, `mouse`, `cup`, `bottle`, `book`, `TV/monitor`, and `remote`. Effects automatically scale decorative particles under CPU load—optional inference errors never degrade or disable the face privacy pipeline.

### Offline Voice Commands (`Jarvis`)
Install the optional Vosk English model explicitly:

```powershell
.\scripts\setup_windows.ps1 -WithVoice
```

Commands require the wake word `Jarvis` and only control CyberCam visuals (microphone audio and transcripts are never stored). Energy Blade commands include `activate energy blade`, `arm blade`, `deactivate energy blade`, `blade off`, and `blade status` (or hand gestures: **Fist** to arm, **Open Palm** to deactivate, **Pinch** to toggle).

### Local Sound Effects & JARVIS TTS
CyberCam preloads PCM WAV files from `assets/audio` (with synthesized fallback) and routes events through a background priority queue so audio never blocks the camera render loop. Capture CyberCam audio in OBS via **Application Audio Capture** (headphones recommended when using voice commands + TTS together).

### Animated OBS Operations Terminal
Launch the harmless synthetic operations console in a separate PowerShell window:

```powershell
.\start_cyber_terminal.ps1
```

Use `-Speed 0.5` for slower cinematic pacing or `-Speed 1.0` for a faster feed. Capture the window titled `CYBERCAM // LIVE OPS TERMINAL` in OBS. It uses documentation-range IP addresses and performs zero network calls.

---

## Configuration, Diagnostics & Testing

- Edit [`config.json`](config.json) for camera index, resolution, smoothing, mask offsets, audio levels, and AR presets. Pass `--camera INDEX` to override the configured camera for a single run (automatic fallback refuses virtual cameras to prevent recursion).
- Rotating lifecycle/error logs are saved to `logs/cybercam.log`—never images, landmarks, or biometric data.

Run syntax checks, unit tests, and the headless benchmark:

```powershell
.\.venv\Scripts\python.exe -m compileall -q app.py camera.py config.py mask.py tracker.py virtual_camera.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe scripts\benchmark_intelligence.py
```

---

## Documentation

- [User Guide](docs/CYBERCAM_GUIDE.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Hardware Acceptance Status](HARDWARE_ACCEPTANCE.md)
- [Contributing Guidelines](CONTRIBUTING.md)
- [Security & Privacy Policy](SECURITY.md)

## License

Released under the [MIT License](LICENSE). Third-party ML models (MediaPipe, EfficientDet-Lite0, Vosk) remain subject to their respective upstream open-source licenses.
