"""Build the tiny deterministic PCM WAV bank shipped with CyberCam."""
from __future__ import annotations
import sys,wave
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from audio.effects import PATHS,ALIASES,GENERATED,RATE

root=Path(__file__).resolve().parents[1]/"assets"/"audio"
for name,folder in PATHS.items():
    target=root/folder/f"{name}.wav";target.parent.mkdir(parents=True,exist_ok=True)
    data=GENERATED.get(ALIASES.get(name,name),GENERATED["ack"])()
    pcm=(np.clip(data,-1,1)*32767).astype("<i2")
    with wave.open(str(target),"wb") as wav:wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(RATE);wav.writeframes(pcm.tobytes())
print(f"Built {len(PATHS)} local audio assets")
