# CyberCam Troubleshooting

## Energy blade does not turn on

1. Raise one hand until the HUD shows a detected hand.
2. Press `B` once while the preview window has keyboard focus.
3. Check `logs/cybercam.log` for the blade toggle result.
4. Confirm `energy_blade.enabled` and `energy_blade.keyboard_activation` are `true` in `config.json`.
5. If using gestures, enable gesture commands and hold the gesture until it is stable.

An open palm no longer cancels a blade activated with `B`. If no hand is tracked, the blade cannot choose a wrist anchor and stays off.

## “Jarvis” produces no response

- Confirm startup says `Local voice commands initialized` and the HUD says `MIC: ACTIVE`.
- Press `V` if the microphone channel is muted.
- Install the local model with `.\scripts\setup_windows.ps1 -WithVoice` if it is missing.
- In Windows **Privacy & security → Microphone**, allow desktop apps to use the microphone.
- Set the headset microphone as the Windows default input, restart CyberCam, and speak clearly: `Jarvis, system status`.
- Press `A` for audio and `T` for spoken responses. Recognition may work even when output audio is muted.

## Object remains `NONE`

- Confirm object recognition is enabled with `F7`.
- Use a supported object and keep its whole outline visible.
- Improve front lighting and use a contrasting background.
- Hold the object steady for several inference cycles, then move it slowly.
- Avoid covering most of the object with your fingers.
- Check the log for `Local object detector initialized`; optional detector failure must not stop privacy or camera output.

## Audio event queue warnings

Repeated low-priority events are coalesced or dropped when already pending. Privacy, alert, JARVIS, protocol, and error events retain priority. If warnings continue, disable noisy feature groups temporarily and attach the surrounding log lines when reporting the issue. Do not solve this by triggering events every frame or by relying only on a larger queue.

## OBS shows no CyberCam video

1. Close OBS.
2. Start CyberCam first and wait for virtual-camera initialization.
3. Open OBS and select **OBS Virtual Camera** in a **Video Capture Device** source.
4. Do not start OBS Virtual Camera itself while CyberCam owns that endpoint.
5. Use `-PreviewOnly` to confirm the local rendering pipeline independently.

## MediaPipe startup warnings

Messages about `Feedback manager`, `Custom gesture classifier`, or `NORM_RECT` are MediaPipe informational warnings when initialization continues successfully. The important lines are the subsequent initialization messages for face, hand, object, audio, voice, and virtual camera modules.

## Low FPS

Dynamic quality reduces only decorative particles, trails, and HUD animation. Privacy and face masking remain authoritative. Disable object recognition (`F7`) or particles (`F8`) to isolate load, close other camera/AI applications, and run:

```powershell
.\.venv\Scripts\python.exe scripts\benchmark_intelligence.py
```

The latest measured full workload is below the acceptance target, so do not interpret a `QUALITY: LOW` state as a privacy or tracking failure.
