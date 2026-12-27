import html
import json
from pathlib import Path

base = Path(r"d:\whose_fault\freepi_reel")
chunks = json.loads((base / "edit" / "caption_chunks.json").read_text(encoding="utf-8"))

items_html = []
for i, c in enumerate(chunks, 1):
    start = round(c["start"], 3)
    dur = round(max(0.18, c["end"] - c["start"] - 0.01), 3)
    txt = html.escape(c["text"].upper())
    txt = txt.replace("LINK", '<span class="kw">LINK</span>').replace("FREEPI", '<span class="kw">FREEPI</span>')
    items_html.append(
        f'      <div id="cap-{i}" class="cap-item clip" data-start="{start}" data-duration="{dur}" data-track-index="1" data-layout-allow-caption-zone="true">\n'
        f'        <span class="cap-pill">{txt}</span>\n'
        f'      </div>'
    )

doc = f"""<template>
  <style>
    #root {{
      position: absolute;
      inset: 0;
      width: 1080px;
      height: 1920px;
      pointer-events: none;
    }}
    .cap-item {{
      position: absolute;
      top: 1165px;
      left: 140px;
      width: 800px;
      display: flex;
      justify-content: center;
      align-items: center;
    }}
    .cap-pill {{
      display: inline-block;
      padding: 14px 26px;
      border-radius: 20px;
      background: rgba(7, 10, 18, 0.94);
      border: 2px solid rgba(255, 255, 255, 0.22);
      color: #fafaf9;
      font-family: "Archivo Black", "Inter", sans-serif;
      font-size: 38px;
      line-height: 1.12;
      letter-spacing: 0.01em;
      box-shadow: 0 12px 30px rgba(0, 0, 0, 0.55);
    }}
    .kw {{
      color: #f5a03c;
    }}
  </style>

  <div id="root" data-composition-id="captions" data-width="1080" data-height="1920">
{chr(10).join(items_html)}
  </div>

  <script>
    const tl = gsap.timeline({{ paused: true }});
    document.querySelectorAll(".cap-item").forEach((el) => {{
      const s = parseFloat(el.getAttribute("data-start") || "0");
      const pill = el.querySelector(".cap-pill");
      if (pill) {{
        tl.fromTo(
          pill,
          {{ opacity: 0.0, y: 10, scale: 0.94 }},
          {{ opacity: 1.0, y: 0, scale: 1.0, duration: 0.14, ease: "power3.out" }},
          s,
        );
      }}
    }});
    window.__timelines = window.__timelines || {{}};
    window.__timelines["captions"] = tl;
  </script>
</template>
"""

out = base / "compositions" / "captions.html"
out.write_text(doc, encoding="utf-8")
print(f"WROTE {out} with {len(chunks)} caption clips.")
