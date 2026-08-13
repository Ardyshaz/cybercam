# Project: Local AI Cyberpunk Face Tracking Webcam for OBS

I want you to build a **fully local Windows 11 application** that takes my webcam feed, detects/tracks my face in real time, places a cyberpunk mask/avatar over my real face, and exposes the processed video as a virtual webcam that I can select inside OBS Studio.

## Important — Proceed Autonomously

You have permission to:

- Inspect my local Windows 11 environment.
- Check installed Python, Git, FFmpeg and other relevant tools.
- Install required software/dependencies if missing.
- Create the project directory and all required files.
- Create and use a Python virtual environment.
- Install Python packages with pip.
- Download required open-source model files/assets from their official sources when necessary.
- Run tests and small demos.
- Fix errors you encounter.
- Continue until the application is actually working.

Do NOT stop just because a dependency is missing. Install it if reasonably safe and appropriate.

Do NOT use cloud APIs or send webcam frames anywhere.

Everything must run **100% locally on this Windows 11 PC**.

---

# Main Goal

Create this pipeline:

```text
Webcam
   ↓
OpenCV
   ↓
MediaPipe Face Landmarker
   ↓
Face tracking
   ↓
Cyberpunk mask renderer
   ↓
Virtual Camera
   ↓
OBS Studio
```

OBS should see the application as a normal webcam/video capture device.

---

# Technology

Prefer:

- Python 3.11
- OpenCV
- MediaPipe Face Landmarker
- NumPy
- Pillow
- pyvirtualcam
- Windows 11
- OBS Studio

Use a virtual environment.

Do not over-engineer this with unnecessary frameworks.

---

# Required Features

## 1. Webcam Input

Automatically detect available webcams.

Allow selecting the camera from a simple configuration or command-line argument.

Default:

```text
1280x720
30 FPS
```

If 1280x720 is unavailable, gracefully fall back to another supported resolution.

Mirror the webcam by default, like a normal selfie camera.

---

# 2. Face Detection / Tracking

Use MediaPipe Face Landmarker.

Detect:

- Face position
- Face bounding box
- Face width/height
- Nose position
- Eye positions
- Mouth position
- Head rotation
- Face orientation

The tracker should be reasonably smooth.

Do not make the mask jump around.

Implement smoothing/interpolation for:

- X
- Y
- Scale
- Rotation

If tracking is temporarily lost:

- Keep the last known position briefly.
- Then hide/fade the mask instead of leaving it floating indefinitely.

---

# 3. Cyberpunk Mask

Create a simple default cyberpunk mask asset if no custom asset exists.

The mask must cover my **actual face completely enough that my identity is not visible**.

The mask should follow:

- Left/right movement
- Up/down movement
- Distance from camera
- Head tilt

At minimum:

```text
face moves left  → mask moves left
face moves right → mask moves right
face gets closer → mask gets bigger
face moves away  → mask gets smaller
head tilts       → mask rotates
```

Use transparent PNG assets.

Create:

```text
assets/
    cyber_mask.png
```

If needed, generate a simple mask programmatically using Pillow/OpenCV instead of relying on copyrighted assets.

The visual style should be:

- Cyberpunk
- ICT
- Futuristic
- Neon cyan
- Magenta
- Purple
- Dark background
- HUD / sci-fi aesthetic
- Clean enough for professional technology tutorials

---

# 4. Face Privacy

Privacy is important.

The application must NOT output the original unmasked webcam frame.

The processing pipeline should always render the mask over the face before sending frames to the virtual camera.

If face tracking fails, prefer:

```text
hide webcam image / show privacy placeholder
```

rather than displaying my uncovered face.

Add a configuration:

```text
PRIVACY_MODE=true
```

When enabled, no unmasked frame should ever be sent to the virtual camera.

---

# 5. Virtual Camera

Use pyvirtualcam or another appropriate local Windows virtual-camera solution.

The output should appear as a camera device that OBS can select.

Example:

```text
OBS
 → Video Capture Device
 → CyberCam
```

If pyvirtualcam requires an additional Windows virtual camera backend/driver, detect that and explain/install the appropriate open-source dependency where possible.

Do NOT create a solution where OBS captures its own virtual camera recursively.

Correct architecture:

```text
Physical Webcam
      ↓
CyberCam Python App
      ↓
Virtual Camera
      ↓
OBS Video Capture Device
```

---

# 6. Preview Window

The application should have a local preview window.

Display:

```text
CYBERCAM
STATUS: TRACKING
FPS: 30
FACE: DETECTED
```

Show tracking information only as UI/debug information.

Do not display sensitive raw face imagery separately.

Add keyboard controls:

```text
F1 = Toggle mask
F2 = Mirror on/off
F3 = Recenter/calibrate
F4 = Toggle debug information
ESC = Exit
```

If possible:

```text
+ / - = mask size
← / → = horizontal adjustment
↑ / ↓ = vertical adjustment
```

---

# 7. Configuration

Create:

```text
config.json
```

Example:

```json
{
    "camera_index": 0,
    "width": 1280,
    "height": 720,
    "fps": 30,
    "mirror": true,
    "privacy_mode": true,
    "mask_enabled": true,
    "mask_scale": 1.0,
    "mask_x_offset": 0,
    "mask_y_offset": 0,
    "smoothing": 0.75
}
```

The application should load this configuration at startup.

---

# 8. Project Structure

Use something similar to:

```text
cybercam/
│
├── app.py
├── camera.py
├── tracker.py
├── mask.py
├── virtual_camera.py
├── config.py
├── requirements.txt
├── README.md
├── config.json
│
├── assets/
│   └── cyber_mask.png
│
├── tests/
│   ├── test_config.py
│   └── test_mask.py
│
└── scripts/
    └── setup_windows.ps1
```

Keep modules reasonably separated.

---

# 9. Installation

First inspect the PC:

```powershell
python --version
py --version
git --version
ffmpeg -version
```

If Python 3.11 is not installed, install an appropriate supported Python version.

Prefer Python 3.11 for this project unless a dependency requires something else.

Create:

```text
.venv
```

Install dependencies there.

Do not install project Python packages globally unless absolutely necessary.

---

# 10. MediaPipe Model

Use the current MediaPipe Face Landmarker approach.

Do not train a face model from scratch.

Download the required model from an official/reputable source and store it locally, for example:

```text
models/
    face_landmarker.task
```

The webcam processing must remain local after installation.

---

# 11. Performance

Target:

```text
30 FPS
```

Try to keep CPU usage reasonable.

If GPU acceleration is easily available, it may be used, but **do not make GPU support a hard requirement**.

The application must still work on CPU.

Avoid unnecessary processing at 60/120 FPS.

---

# 12. OBS Integration

After the application works, provide exact OBS setup instructions:

```text
Scene
 ├── CyberCam virtual camera
 ├── Cyberpunk overlay/frame
 └── Display Capture
```

The final OBS composition should allow:

```text
┌─────────────────────────────┐
│                             │
│       CYBERCAM FACE         │
│       MASKED / TRACKED      │
│                             │
├─────────────────────────────┤
│                             │
│                             │
│       DISPLAY CAPTURE       │
│                             │
│       VS Code / Browser     │
│       Terminal / Desktop    │
│                             │
└─────────────────────────────┘
```

The webcam area will be placed at the top.

The screen capture will occupy the lower/main area.

---

# 13. Cyberpunk Overlay

I have a portrait cyberpunk OBS overlay with two areas:

```text
TOP    = webcam / face
BOTTOM = screen capture
```

Design the application so that the processed webcam can easily fit into the top webcam area.

Do not hard-code the overlay into the Python application.

OBS should handle the final overlay composition.

---

# 14. Error Handling

Handle:

- No webcam
- Webcam unavailable
- MediaPipe model missing
- Virtual camera unavailable
- Invalid camera index
- Unsupported resolution
- Face not detected
- Multiple faces
- Lost tracking
- Camera disconnected

For multiple faces:

```text
Track the largest/closest face only.
```

Do not expose unmasked faces if privacy mode is enabled.

---

# 15. Logging

Create simple logs:

```text
logs/cybercam.log
```

Log:

- Application startup
- Camera selected
- Resolution/FPS
- MediaPipe initialization
- Virtual camera initialization
- Tracking state
- Errors

Do not log images, webcam frames, face landmarks or biometric data.

---

# 16. Testing

After implementation:

1. Start the application.
2. Verify webcam opens.
3. Verify face detection.
4. Move head left/right.
5. Move closer/further.
6. Tilt head.
7. Temporarily move face out of frame.
8. Verify privacy mode does not expose the raw face.
9. Verify virtual camera starts.
10. Open OBS.
11. Add Video Capture Device.
12. Verify CyberCam appears.
13. Verify OBS receives the processed video.
14. Verify Display Capture can be added separately.

Fix any problems found.

---

# 17. Developer Quality

Before finishing:

- Run Python syntax checks.
- Run tests.
- Check imports.
- Check dependency installation.
- Test the actual webcam pipeline.
- Test virtual camera output if possible.
- Make README.md with setup and usage instructions.
- Make a PowerShell startup script if useful.

Create:

```text
start_cybercam.ps1
```

that activates the environment and launches the application.

---

# 18. Important Constraint

Do NOT build this as an online service.

No:

- cloud webcam processing
- OpenAI API
- external AI API
- face images uploaded anywhere
- remote face recognition
- biometric database

This is purely a **local webcam masking/tracking tool**.

---

# Final Deliverable

I expect a working local application, not just an explanation.

At the end, report:

```text
[✓] Environment checked
[✓] Dependencies installed
[✓] MediaPipe configured
[✓] Face tracking working
[✓] Cyberpunk mask working
[✓] Privacy mode working
[✓] Virtual camera working
[✓] Tests passed
[✓] OBS integration tested
```

If something cannot be completed because Windows requires a manual driver installation or permission, identify the exact blocker and give the exact next command/action needed.

Otherwise, **proceed and build it now.**