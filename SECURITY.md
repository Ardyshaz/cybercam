# Security & Privacy Policy

## Privacy-First Design

CyberCam is designed to operate **100% locally** on Windows 11:

- No webcam frames, face landmarks, microphone audio, or voice transcripts are transmitted over the network or written to disk/logs.
- Fail-closed `privacy_mode` defaults to `true`, outputting an opaque privacy shield whenever face tracking is unavailable or unstable.
- Automatic camera fallback explicitly skips virtual camera devices to prevent recursive capture loops.

## Reporting a Vulnerability or Privacy Bypass

If you discover a security issue or any edge case where an unmasked frame can leak through while `privacy_mode` is enabled, please **do not** open a public issue with sensitive details.

Instead, report it privately via **GitHub Private Vulnerability Reporting** (under **Security → Advisories**) or contact the maintainer (`@Ardyshaz`) directly on GitHub with:

- Steps to reproduce the issue
- Your Windows / Python / OBS version and relevant `config.json` settings
- Expected vs. actual behavior

We aim to acknowledge reports promptly and release fixes as quickly as possible.
