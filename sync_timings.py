import json
import re
from pathlib import Path

base = Path(r"d:\whose_fault\freepi_reel")
m = json.loads((base / "edit" / "timeline_manifest.json").read_text(encoding="utf-8"))
total = m["total_duration_s"]
scenes = {s["id"]: s for s in m["scenes"]}

# Update index.html root, host timings, captions host, audio duration, and root GSAP tweens
idx_path = base / "index.html"
html = idx_path.read_text(encoding="utf-8")
html = re.sub(r'(id="root"[^>]*data-duration=")[^"]+(")', rf'\g<1>{total}\g<2>', html, count=1)
for sid, s in scenes.items():
    html = re.sub(
        rf'(id="{sid}"[\s\S]*?data-start=")[^"]+("[\s\S]*?data-duration=")[^"]+(")',
        rf'\g<1>{s["start"]}\g<2>{s["duration"]}\g<3>',
        html,
        count=1,
    )
for cid in ("captions", "final-mix"):
    html = re.sub(
        rf'(id="{cid}"[\s\S]*?data-duration=")[^"]+(")',
        rf'\g<1>{total}\g<2>',
        html,
        count=1,
    )
html = re.sub(r'duration:\s*41\.4', f'duration: {round(total - 0.15, 2)}', html)
idx_path.write_text(html, encoding="utf-8")

# Update exit tween times in scene files (except cta, which holds to end)
exits = {
    "hook": ("#hook-stage", "#hook-float"),
    "terminal": ("#term-stage",),
    "showcase": ("#show-stage",),
    "proof": ("#proof-stage",),
    "tip": ("#tip-stage",),
}
for sid, sels in exits.items():
    p = base / "compositions" / f"{sid}.html"
    txt = p.read_text(encoding="utf-8")
    exit_t = round(scenes[sid]["duration"] - 0.34, 2)
    for sel in sels:
        txt = re.sub(
            rf'(tl\.fromTo\("{re.escape(sel)}",\s*\{{ opacity: 1[^}}]*\}},\s*\{{ opacity: 0[^}}]*\}},\s*)[0-9.]+(\);)',
            rf'\g<1>{exit_t}\g<2>',
            txt,
        )
    p.write_text(txt, encoding="utf-8")

# Update project.md note
proj_p = base / "edit" / "project.md"
if proj_p.exists():
    ptxt = proj_p.read_text(encoding="utf-8")
    if "Session 2" not in ptxt:
        ptxt += (
            f"\n## Session 2 — 2026-12-28\n\n"
            f"**Voice upgrade:** Swapped `gTTS` for **`en-US-AndrewMultilingualNeural`** (`+8%` rate via `edge-tts`) "
            f"per user selection (#1). Re-synced all 6 scenes + 43 caption chunks to `{total}s` total, re-mastered "
            f"at `-14.0 LUFS` (`-1.5 dBFS` true peak).\n"
        )
        proj_p.write_text(ptxt, encoding="utf-8")

print(f"SYNCED index.html and 5 scene exit tweens to total={total}s")
