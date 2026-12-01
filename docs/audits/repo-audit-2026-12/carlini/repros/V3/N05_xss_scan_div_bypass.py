"""N05: validate.yml's stored-XSS backstop ("Scan rendered shards for raw HTML") allowlists
raw tags by TAG NAME only: it extracts `<tag` prefixes with `grep -oE '<[/]?[a-zA-Z][a-zA-Z0-9]*'`
and drops `<div` / `</div`. Any `<div ...>` therefore passes whatever its attributes, so an
un-escaped field that leaks `<div onmouseover="alert(1)">` (or `<div style=...>`) into a shard
is reported "shards clean". Jekyll/kramdown passes raw block HTML through to the page.

Independent route: extract the step's run-block FROM validate.yml (PyYAML), run it under bash
in a scratch clone (--clone=DIR) after appending a planted line to the first shard in
docs/incidents/, restore with git checkout.
Fire-proof: the same harness with `<img src=x onerror=alert(1)>` must exit 1.
"""
import os, shutil, subprocess, sys
import yaml

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 6))
CASES = {
    "div_event_handler": '<div onmouseover="alert(document.cookie)">hover</div>',
    "div_style_overlay": '<div style="position:fixed;top:0;left:0;width:100%;height:100%">x</div>',
    "FIRE_img_onerror": "<img src=x onerror=alert(1)>",
}


def main():
    c = next(a.split("=", 1)[1] for a in sys.argv if a.startswith("--clone="))
    v = yaml.safe_load(open(os.path.join(ROOT, ".github/workflows/validate.yml"), encoding="utf-8"))
    block = [s["run"] for s in v["jobs"]["validate"]["steps"] if s.get("name", "").startswith("Scan rendered shards")][0]
    bash = shutil.which("bash")
    inc = os.path.join(c, "docs", "incidents")
    shard = os.path.join(inc, sorted(f for f in os.listdir(inc) if f.endswith(".md"))[0])
    res = {}
    for k, payload in CASES.items():
        with open(shard, "a", encoding="utf-8", newline="\n") as f:
            f.write("\n" + payload + "\n")
        try:
            r = subprocess.run([bash, "-c", block], cwd=c, capture_output=True, text=True)
            res[k] = (r.returncode, (r.stdout.strip().splitlines() or [""])[-1][:100])
        finally:
            subprocess.run(["git", "checkout", "--", "docs/incidents"], cwd=c)
    for k, val in res.items():
        print(f"{k:20} rc={val[0]} {val[1]} -> {'CAUGHT' if val[0] else 'SURVIVED'}")
    print("CLAIM N05 " + " ".join(f"{k}={'CAUGHT' if v[0] else 'SURVIVED'}" for k, v in res.items()))


if __name__ == "__main__":
    main()
