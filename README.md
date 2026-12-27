# AI Video Studio

Programmatic Instagram Reels pipeline built with **HyperFrames**, **Remotion captions schema**, and **video-use** helpers.

## Latest Export — Freepi Referral Reel
- **Video:** `freepi_reel.mp4` (`1080×1920`, `30 fps`, `h264/aac`, `40.97 s`, `-14.0 LUFS`)
- **Voiceover:** Edge Neural (`en-US-AndrewMultilingualNeural`, `+8%`)
- **Referral URL:** `https://freepi.ai/?ref=egxys6vn`
- **Subtitles:** `edit/master.srt` and `edit/captions_remotion.json`

## Structure
- `index.html` — HyperFrames root composition (`main`)
- `compositions/` — 6 vertical scenes (`hook`, `terminal`, `showcase`, `proof`, `tip`, `cta`) + `captions.html`
- `assets/` — official `freepi-icon.svg` and cropped `freepi-hero-clean.png`
- `build_audio.py`, `build_captions.py`, `sync_timings.py` — audio, ducked BGM/SFX, `-14 LUFS` mastering, and timeline sync scripts
- `edit/` — timeline manifest, SRT, Remotion captions JSON, and `project.md`
