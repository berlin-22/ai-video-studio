# Freepi Referral Instagram Reel — Project Memory

## Session 1 — 2026-12-28

**Strategy:** Vertical 1080×1920 @ 30fps Instagram Reel (`41.55s`) promoting **Freepi** (`https://freepi.ai/?ref=egxys6vn`), the free ad-supported AI coding agent CLI (`npx -y free-pi-cli@latest`). Uses all installed video editing skills together:
- **HyperFrames (`hyperframes`, `hyperframes-cli`, `media-use`):** 6 modular HTML/CSS/GSAP sub-compositions (`hook`, `terminal`, `showcase`, `proof`, `tip`, `cta`) + real captured `freepi.ai` screenshot & official `freepi-icon.svg` + dedicated `captions` layer.
- **Remotion (`remotion-best-practices`, `remotion-captions`):** Exports word-timed captions in Remotion JSON schema (`edit/captions_remotion.json`) with bold kinetic Reel caption styling (2–3 word uppercase chunks, amber keyword highlight on `FREEPI` and `LINK`).
- **Whisper (`openai-whisper`):** CLI not installed (per prior Option 2 choice); caption timestamps generated directly from measured VO segment durations (`edit/master.srt`).
- **Video Use (`video-use`):** Audio-first timing, 30ms fade-in/fade-out at every VO segment boundary, ducked copyright-free synth bed + restrained UI SFX (8 total), two-pass `loudnorm` to `-14.0 LUFS` (peak `-2.7 dBFS`), captions layered last (`z-index: 40`), verified with `timeline_view.py` + `ebur128` + decoded frame checks.

**Decisions:**
- Cropped cookie consent banner from `assets/freepi-hero.png` → `assets/freepi-hero-clean.png` (`1280×680`).
- Palette matched directly to `freepi.ai`: Obsidian `#07080C`, Blue `#3B82F6`, Amber `#F5A03C`, Mint `#3EC5A8`, Purple `#8B5CF6`, Off-white `#FAFAF9`.
- CTA explicitly prompts viewers to **FOLLOW** and **COMMENT `LINK`**, showing referral URL `freepi.ai/?ref=egxys6vn`.

**Outstanding:**
- Optional: upgrade `gTTS` voiceover to human/neural voice (ElevenLabs Scribe / HeyGen Voice Turbo / Kokoro) if desired.
- Optional: publish via connected Zapier **Instagram for Business** (`@gmremy2023`) after user review & explicit confirmation.

## Session 2 — 2026-12-28

**Voice upgrade:** Swapped `gTTS` for **`en-US-AndrewMultilingualNeural`** (`+8%` rate via `edge-tts`) per user selection (#1). Re-synced all 6 scenes + 43 caption chunks to `40.957s` total, re-mastered at `-14.0 LUFS` (`-1.5 dBFS` true peak).
