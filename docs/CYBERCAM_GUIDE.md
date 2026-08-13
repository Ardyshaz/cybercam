# CyberCam User Guide

CyberCam is a fully local, privacy-first AR webcam for Windows. Face, hand, gesture, object, voice, audio, HUD, and energy-blade processing remain on the PC. Only the privacy-sanitized frame is sent to OBS Virtual Camera.

## Start CyberCam

Open PowerShell in the CyberCam directory:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\start_cybercam.ps1 -ListCameras
.\start_cybercam.ps1 -Camera 9
```

Replace `9` with the physical camera index that works on your PC. For a preview without OBS output:

```powershell
.\start_cybercam.ps1 -Camera 9 -PreviewOnly
```

Keep the PowerShell window open. Press `Esc` in the CyberCam preview to exit safely.

## View CyberCam in OBS

1. Close OBS before starting CyberCam.
2. Start CyberCam and wait for `Virtual camera initialized: OBS Virtual Camera`.
3. Open OBS. Do not press OBS's **Start Virtual Camera** button.
4. Add **Sources → Video Capture Device**.
5. Select **OBS Virtual Camera** as the device.
6. Resize or crop the source in the OBS canvas.
7. To capture CyberCam sound, add **Application Audio Capture** for CyberCam/Python, or enable **Desktop Audio**.

OBS Virtual Camera carries video only; CyberCam audio must be captured separately.

## Controls

| Key | Action |
|---|---|
| `F1` | Toggle decorative helmet; opaque privacy remains active |
| `F2` | Toggle mirror |
| `F3` | Recenter/reset tracking calibration |
| `F4` | Toggle debug HUD |
| `F5` | Toggle optional AI effects |
| `F6` | Toggle hand effects |
| `F7` | Toggle object recognition |
| `F8` | Toggle particles |
| `F9` | Cycle visual preset |
| `F10` | Toggle smart HUD |
| `F11` | Toggle event console |
| `F12` | Toggle context analysis |
| `G` | Toggle gesture-command mode |
| `V` | Toggle local voice recognition |
| `A` | Toggle CyberCam audio |
| `T` | Toggle spoken responses |
| `B` | Toggle the energy blade on the latest visible hand |
| `[` / `]` | Lower / raise CyberCam volume |
| `1`–`4` | Toggle face, hand, object, or gesture effects |
| `+` / `-` | Adjust mask size |
| Arrow keys | Adjust mask offset |
| `Esc` | Save adjustments and exit |

## Energy blade

The blade needs a currently tracked hand. Raise one hand clearly, then press `B`. The preview/log should report either successful activation or the reason it could not activate.

Gesture controls use debounced gesture-enter events:

- Fist: arm/activate.
- Open palm: deactivate a gesture-owned blade.
- Pinch: toggle.

Keyboard activation is not immediately cancelled by an already-visible open palm. Blade colours follow the current visual preset. Its state progresses through charging, active/swinging, cooldown, and off without blocking the camera loop.

## Local JARVIS commands

Voice recognition requires the offline Vosk model installed by:

```powershell
.\scripts\setup_windows.ps1 -WithVoice
```

Confirm the HUD says `MIC: ACTIVE`, then say `Jarvis` followed by an allowlisted command:

- `initiate coding protocol`
- `system status` or `status report`
- `show HUD` / `hide HUD`
- `enable particles` / `disable particles`
- `activate cyber mode`
- `red alert`
- `activate energy blade` or `arm blade`
- `deactivate energy blade` or `blade off`
- `blade status`

Speech recognition and SAPI responses are offline. Microphone audio and transcripts are not stored.

## Object scanning

The local EfficientDet-Lite0 detector runs below camera FPS and reuses its latest result. Supported presentation objects include cell phone, laptop, keyboard, mouse, cup, bottle, book, TV/monitor, and remote control.

For best detection, hold the entire object inside the frame, use bright even lighting, keep it separated from your body/background, and move it slowly during initial classification. A stable detection triggers the scan lifecycle, tracked HUD, context analysis, and optional one-shot audio.

## Privacy boundary

The authoritative output order is:

```text
camera frame
→ secondary-face shields
→ opaque primary privacy mask
→ decorative helmet
→ energy blade and AR effects
→ smart/debug HUD
→ OBS Virtual Camera and preview
```

Before stable face acquisition or after tracking timeout, CyberCam outputs the full privacy placeholder. Decorative, gesture, object, audio, and voice toggles cannot disable this protection.

## Validation

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe scripts\benchmark_intelligence.py
```

Current automated result: 63 tests pass. The latest full-intelligence active-blade benchmark measured 19.4 paced FPS and therefore does not pass the 24 FPS acceptance floor. Physical camera, microphone, audio, and OBS checks remain manual; see [Hardware acceptance](../HARDWARE_ACCEPTANCE.md).

