"""Run every V4 repro in order and print only CLAIM lines. Usage: python -B run_all.py
(-I is not used because the repros import their sibling _v4lib and judgement modules from this directory)."""
import subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
ORDER = ["R32_llm07_atlas.py", "R33_codeexec_labels.py", "R34_cve_default.py", "R35_R36_quality_tier.py",
         "R37_oecd_rce_substring.py", "R38_ethical_maps.py", "R39_asi_no_agent.py", "R40_corpus.py", "R41_severity.py",
         "R42_atlas_benchmark.py", "HEADLINE_srs_atlas_asi.py", "R46_R48_R65_docs.py", "R66_substring_rules.py",
         "R67_weak_cells.py", "R68_other_gap.py", "R69_hackingincidents.py", "N1_N2_cve_substring_rules.py",
         "N3_million_critical.py", "V4_selfcheck.py"]
rc = 0
for f in ORDER:
    p = subprocess.run([sys.executable, "-B", f], cwd=HERE, capture_output=True, text=True, encoding="utf-8", errors="replace")
    rc |= p.returncode
    for line in p.stdout.splitlines():
        if line.startswith("CLAIM"):
            print(line)
    if p.returncode:
        print(f"!! {f} rc={p.returncode}\n{p.stderr[-800:]}")
sys.exit(rc)
