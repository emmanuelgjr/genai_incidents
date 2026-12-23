"""
make_og_image.py
================

Generate the 1200x630 Open Graph / Twitter social card at docs/og-image.png
from the live dataset (incident count + year range). Run at Pages-build time
(pages.yml), so the shared-link preview always reflects the current dataset.
Not committed / not drift-checked — it's a build artifact.

Pure Pillow; no network. Uses the site's header colours (docs/style.css).
"""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "incidents.min.json"
OUT = ROOT / "docs" / "og-image.png"

CANVAS = (11, 42, 51)      # header band #0b2a33
PANEL = (18, 60, 70)       # header band, light end #123c46
ACCENT = (95, 224, 199)    # header --accent #5fe0c7
INK = (238, 248, 247)      # header --ink #eef8f7
MUTED = (180, 207, 210)    # header --muted #b4cfd2
W, H = 1200, 630


_FONT_DIRS = [
    "/usr/share/fonts/truetype/dejavu",          # Debian/Ubuntu CI runners
    "/usr/share/fonts/dejavu",                    # Fedora
    "/Library/Fonts", "/System/Library/Fonts/Supplemental",  # macOS
    "C:/Windows/Fonts",                           # Windows
]


def _font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    candidates = (
        ["DejaVuSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf"]
        if bold else
        ["DejaVuSans.ttf", "Arial.ttf", "arial.ttf"]
    )
    for d in _FONT_DIRS:
        for name in candidates:
            p = Path(d) / name
            if p.exists():
                return ImageFont.truetype(str(p), size)
    for name in candidates:  # bare name (relies on system font search)
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    # Pillow 10+ scalable bitmap fallback so text still sizes correctly.
    return ImageFont.load_default(size)


def main() -> None:
    count = 0
    years: list[int] = []
    if DATA.exists():
        d = json.loads(DATA.read_text(encoding="utf-8"))
        incidents = d.get("incidents", [])
        count = d.get("incident_count", len(incidents))
        years = sorted({e.get("year") for e in incidents if e.get("year")})
    yr_range = f"{years[0]}–{years[-1]}" if years else ""

    img = Image.new("RGB", (W, H), CANVAS)
    draw = ImageDraw.Draw(img)

    # Accent top rule + an inset panel for the count.
    draw.rectangle([0, 0, W, 8], fill=ACCENT)
    draw.rectangle([64, 360, 1136, 566], fill=PANEL)

    draw.text((64, 70), "GenAI & Agentic AI", font=_font(72, bold=True), fill=INK)
    draw.text((64, 150), "Security Incidents", font=_font(72, bold=True), fill=ACCENT)

    # Big number.
    draw.text((64, 384), f"{count:,}", font=_font(132, bold=True), fill=INK)
    draw.text((70, 532), "incidents" + (f"  ·  {yr_range}" if yr_range else ""),
              font=_font(30), fill=MUTED)

    # The four core taxonomies, full names (v2.13.0 item 9, D79/D86). At 28 px
    # the line no longer fits the 1072 px text column (Arial: 1,342 px), so it
    # is set at 26 px and wrapped at the " · " separators, measured with the
    # font actually loaded. More than two lines would run into the count
    # panel at y=360, so that fails the build instead of overlapping.
    tax_font = _font(26)
    parts = ["Mapped to OWASP LLM Top 10", "OWASP Top 10 for Agentic Applications",
             "NIST AI RMF", "MITRE ATLAS"]
    lines: list[str] = []
    for part in parts:
        trial = f"{lines[-1]} · {part}" if lines else part
        if lines and draw.textlength(trial + " ·", font=tax_font) <= 1072:
            lines[-1] = trial
        else:
            if lines:
                lines[-1] += " ·"
            lines.append(part)
    if len(lines) > 2:
        raise SystemExit(f"og-image: taxonomy line wraps to {len(lines)} lines: {lines}")
    for i, line in enumerate(lines):
        draw.text((64, 268 + 36 * i), line, font=tax_font, fill=MUTED)
    draw.text((690, 470), "open data · CC-BY-SA-4.0", font=_font(26), fill=ACCENT)
    draw.text((690, 510), "emmanuelgjr.github.io/genai_incidents",
              font=_font(24), fill=MUTED)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT, "PNG")
    print(f"[og] wrote {OUT} ({count:,} incidents)")


if __name__ == "__main__":
    main()
