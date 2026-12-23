"""Turn the frames from tests/a11y/record_tour.js into docs/assets/tour/*.gif and
a still PNG of each. A manual helper: no build or CI step runs it.

Run: python scripts/make_tour_gifs.py <frames-folder>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image

OUT = Path(__file__).resolve().parents[1] / "docs" / "assets" / "tour"
SIZE = (800, 525)
COLORS = 200


def build(folder: Path) -> None:
    durations = json.loads((folder / "durations.json").read_text(encoding="utf-8"))
    frames = [Image.open(folder / f"{i:03d}.png").convert("RGB").resize(SIZE, Image.LANCZOS)
              for i in range(len(durations))]
    # One palette for the whole recording, so colours do not flicker. MAXCOVERAGE keeps
    # small areas of strong colour (severity marks) that a frequency-based cut averages away.
    sample = frames[:: max(1, len(frames) // 6)][:8]
    sheet = Image.new("RGB", (SIZE[0], SIZE[1] * len(sample)))
    for i, f in enumerate(sample):
        sheet.paste(f, (0, SIZE[1] * i))
    palette = sheet.quantize(COLORS, method=Image.Quantize.MAXCOVERAGE, kmeans=4)
    small = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
    gif = OUT / f"{folder.name}.gif"
    small[0].save(gif, save_all=True, append_images=small[1:], duration=durations, loop=0, optimize=True)
    # The still is the frame the recording rests on longest.
    still = OUT / f"{folder.name}.png"
    small[durations.index(max(durations))].save(still, optimize=True)
    print(f"[tour] {gif.name} {gif.stat().st_size // 1024} KB, {still.name} {still.stat().st_size // 1024} KB")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    for folder in sorted(p.parent for p in Path(sys.argv[1]).glob("*/durations.json")):
        build(folder)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
