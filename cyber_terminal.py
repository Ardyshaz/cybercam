"""Animated, harmless cyberpunk terminal visual for OBS window capture."""
from __future__ import annotations

import argparse
import ctypes
import os
import random
import shutil
import sys
import time

ESC = "\x1b["
RESET = f"{ESC}0m"
COLORS = [f"{ESC}38;5;51m", f"{ESC}38;5;201m", f"{ESC}38;5;141m",
          f"{ESC}38;5;46m", f"{ESC}38;5;226m", f"{ESC}38;5;87m"]
DIM = f"{ESC}38;5;240m"
BOLD = f"{ESC}1m"

EVENTS = [
    "NEURAL LINK handshake accepted",
    "sandbox payload staged",
    "visual cipher lattice synchronized",
    "quantum relay channel stabilized",
    "identity shield integrity verified",
    "packet ghost route recalculated",
    "entropy pool replenished",
    "spectral firewall signature rotated",
    "synthetic node authenticated",
    "memory veil injection complete",
    "encrypted tunnel heartbeat received",
    "HUD telemetry stream acquired",
    "zero-trust token refreshed",
    "signal camouflage layer deployed",
    "biometric output redaction active",
]

CINEMATIC_SCENES = [
    ("INITIALIZING", "GHOST PROTOCOL", "Constructing isolated simulation channel"),
    ("SCANNING", "CIPHER MATRIX", "Mapping synthetic defensive nodes"),
    ("INJECTING", "NEURAL PAYLOAD", "Deploying visual-only sandbox sequence"),
    ("TRACING", "PHANTOM SIGNAL", "Following documentation-range relay path"),
    ("DECRYPTING", "SPECTRAL VAULT", "Resolving simulated entropy layers"),
    ("SYNCHRONIZING", "CYBERCAM SHIELD", "Linking privacy and telemetry systems"),
]

MODULES = ["CYBERCAM", "SPECTRE", "NEON-DNS", "VOID-NET", "ICEWALL", "NEXUS", "GHOST-IO"]
VERBS = ["INJECT", "TRACE", "DECRYPT", "SYNCHRONIZE", "SCAN", "VERIFY", "ROUTE"]


def enable_ansi() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    if os.name == "nt":
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_ulong()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | 0x0004)


def write(text: str = "", end: str = "\n") -> None:
    sys.stdout.write(text + end)
    sys.stdout.flush()


def fake_hex(length: int) -> str:
    return "".join(random.choice("0123456789ABCDEF") for _ in range(length))


def fake_ip() -> str:
    # RFC 5737 documentation ranges: deliberately non-routable examples.
    prefix = random.choice(("192.0.2", "198.51.100", "203.0.113"))
    return f"{prefix}.{random.randint(1, 254)}"


def banner() -> None:
    width = min(shutil.get_terminal_size((120, 30)).columns, 120)
    title = " CYBERCAM // SYNTHETIC OPERATIONS CONSOLE "
    write(f"{ESC}2J{ESC}H{COLORS[0]}{BOLD}{'═' * width}")
    write(title.center(width, "═"))
    write(f"{'═' * width}{RESET}")
    write(f"{COLORS[1]} MODE:{RESET} VISUAL SIMULATION    {COLORS[3]}PRIVACY:{RESET} ACTIVE"
          f"    {COLORS[4]}UPLINK:{RESET} LOCALHOST    {COLORS[2]}STATUS:{RESET} NOMINAL")
    write(f"{DIM}{'─' * width}{RESET}")


def progress(label: str, duration: float) -> None:
    width = max(20, min(50, shutil.get_terminal_size((100, 30)).columns - 42))
    color = random.choice(COLORS)
    step = random.choice((4, 5))
    for value in range(0, 101, step):
        filled = int(width * value / 100)
        bar = "█" * filled + "░" * (width - filled)
        sys.stdout.write(f"\r{color}{label:<18}{RESET} [{bar}] {value:3d}%")
        sys.stdout.flush()
        time.sleep(duration / max(1, 100 // step))
    write(f" {COLORS[3]}OK{RESET}")


def log_line(counter: int) -> None:
    now = time.strftime("%H:%M:%S")
    color = random.choice(COLORS)
    module = random.choice(MODULES)
    token = fake_hex(random.choice((8, 12, 16)))
    event = random.choice(EVENTS)
    write(f"{DIM}[{now}.{random.randint(0,999):03d}]{RESET} "
          f"{color}{module:<10}{RESET} {fake_ip():<15} "
          f"{COLORS[2]}{token}{RESET}  {event}  {DIM}#{counter:06d}{RESET}")


def headline(text: str, color: str | None = None) -> None:
    color = color or random.choice(COLORS)
    width = min(shutil.get_terminal_size((120, 30)).columns, 120)
    write()
    write(f"{color}{BOLD}{'═' * width}{RESET}")
    write(f"{color}{BOLD}{text.center(width)}{RESET}")
    write(f"{color}{BOLD}{'═' * width}{RESET}")


def countdown(label: str, seconds: int, speed: float) -> None:
    for remaining in range(seconds, 0, -1):
        write(f"\r{COLORS[4]}{BOLD}{label}{RESET}  T-{remaining:02d}s   ", end="")
        time.sleep(1.0 / speed)
    write(f"\r{COLORS[3]}{BOLD}{label}  EXECUTING{RESET}          ")


def cinematic_scene(speed: float) -> None:
    action, target, detail = random.choice(CINEMATIC_SCENES)
    headline(f"{action} // {target}")
    write(f"{COLORS[0]}OBJECTIVE :{RESET} {detail}")
    write(f"{COLORS[1]}SESSION   :{RESET} {fake_hex(20)}")
    write(f"{COLORS[2]}RELAY     :{RESET} {fake_ip()} -> LOCAL SANDBOX")
    time.sleep(1.4 / speed)
    progress(f"{action}...", 3.8 / speed)

    # Occasional theatrical failure and recovery arc.
    if random.random() < .48:
        headline("INJECTION FAILED", COLORS[1])
        write(f"{COLORS[1]}ERROR 0x{fake_hex(8)}:{RESET} defensive simulation rejected first sequence")
        write(f"{COLORS[4]}COUNTERMEASURE:{RESET} rotating cipher and rebuilding payload envelope")
        time.sleep(2.2 / speed)
        countdown("INITIATING SECOND WAVE", 3, speed)
        progress("RE-INJECTING...", 4.6 / speed)
        headline("SECOND WAVE ACCEPTED", COLORS[3])
    else:
        headline(f"{action} COMPLETE", COLORS[3])
    time.sleep(1.8 / speed)


def main() -> int:
    parser = argparse.ArgumentParser(description="Animated cyberpunk terminal visual for OBS")
    parser.add_argument("--speed", type=float, default=0.65, help="Animation speed multiplier")
    parser.add_argument("--no-progress", action="store_true")
    args = parser.parse_args()
    speed = max(0.2, min(args.speed, 5.0))
    enable_ansi()
    try:
        banner()
        counter = 1
        while True:
            if not args.no_progress and counter % 12 == 0:
                cinematic_scene(speed)
            elif counter % 48 == 0:
                banner()
            else:
                log_line(counter)
                time.sleep(random.uniform(0.38, 0.78) / speed)
            counter += 1
    except KeyboardInterrupt:
        write(f"\n{COLORS[1]}SESSION TERMINATED // VISUAL SIMULATION OFFLINE{RESET}")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
