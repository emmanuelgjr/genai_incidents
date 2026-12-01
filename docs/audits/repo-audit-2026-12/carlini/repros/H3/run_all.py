"""Run every H3 repro in order with python -B, write <name>.out next to each, and print the CLAIM lines."""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
rc_all = 0
for p in sorted(HERE.glob("[ABCDN]*_*.py")):
    r = subprocess.run([sys.executable, "-B", p.name], cwd=HERE, capture_output=True, text=True, encoding="utf-8")
    (HERE / (p.stem + ".out")).write_text(r.stdout + (("\nSTDERR:\n" + r.stderr) if r.stderr else ""), encoding="utf-8")
    rc_all |= r.returncode
    print(f"== {p.name} rc={r.returncode}")
    for ln in r.stdout.splitlines():
        if ln.startswith("CLAIM"):
            print(ln[:400])
sys.exit(rc_all)
