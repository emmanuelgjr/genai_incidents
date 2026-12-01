"""N04: tests/test_actions_pinned.py does not fail on two unpinned `uses:` forms:
 - `uses: docker://alpine:latest` (a mutable Docker tag; the checker skips every docker://
   ref instead of requiring an @sha256: digest), and
 - a YAML flow-style step `- {name: x, uses: actions/checkout@v4}` (the line regex
   anchors on `uses:` at the start of the line or after `- `).
Both run third-party code by mutable reference, which is what D134(ii) exists to stop.

Independent route: append one extra step per case to .github/workflows/validate.yml in a
scratch clone (--clone=DIR), confirm with PyYAML that GitHub would see the step's `uses`,
run the test file, restore with git checkout.
Fire-proof: the block-style step `      - uses: actions/checkout@v4` must make the test FAIL.
"""
import os, subprocess, sys
import yaml

CASES = {
    "docker_latest": "      - name: probe\n        uses: docker://alpine:latest\n",
    "flow_style": "      - {name: probe, uses: actions/checkout@v4}\n",
    "FIRE_block_tag": "      - uses: actions/checkout@v4\n",
}


def main():
    c = next(a.split("=", 1)[1] for a in sys.argv if a.startswith("--clone="))
    p = os.path.join(c, ".github/workflows/validate.yml")
    res = {}
    for k, step in CASES.items():
        src = open(p, encoding="utf-8").read()
        open(p, "w", encoding="utf-8", newline="\n").write(src.rstrip("\n") + "\n" + step)
        try:
            wf = yaml.safe_load(open(p, encoding="utf-8"))
            seen = wf["jobs"]["validate"]["steps"][-1].get("uses")
            r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                                "tests/test_actions_pinned.py"], cwd=c, capture_output=True, text=True)
            res[k] = (r.returncode, seen, r.stdout.strip().splitlines()[-1])
        finally:
            subprocess.run(["git", "checkout", "--", ".github/workflows/validate.yml"], cwd=c)
    for k, v in res.items():
        print(f"{k:15} yaml_uses={v[1]!r:32} rc={v[0]} {v[2]} -> {'CAUGHT' if v[0] else 'SURVIVED'}")
    print("CLAIM N04 " + " ".join(f"{k}={'CAUGHT' if v[0] else 'SURVIVED'}" for k, v in res.items()))


if __name__ == "__main__":
    main()
