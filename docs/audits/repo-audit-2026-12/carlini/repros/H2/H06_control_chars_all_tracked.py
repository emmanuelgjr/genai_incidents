"""(c) Escape sequences collapsed into control characters, hunted in EVERY tracked file (git ls-files at HEAD of the
worktree), excluding the two forbidden paths, which are filtered out BEFORE any open().
Three layers, because a collapse can hide at each:
  L1 raw bytes:   C0 bytes other than TAB/LF/CR (and DEL) in the file bytes (what R12/V3 counted);
  L2 Python:      string constants (ast.parse; never executed) whose VALUE holds a C0/DEL char. If the source
                  token holds no raw control byte, an escape such as "\\b" in a non-raw literal made it. Each
                  hit is classified by whether it reaches a regex call (re.compile/search/match/sub/findall/split/fullmatch);
  L3 data files:  JSON/YAML string values holding a C0 char after parsing (a JSON "\\b" is backspace).
Fire-proof: in-memory controls -- r"\\bcve\\b" (clean), "\\bcve\\b" (L2 hit, regex), a JSON '"\\\\bx"' (clean) vs
'"\\bx"' (L3 hit) -- are run through the same classifier functions."""
import ast, collections, io, json, subprocess, tokenize
import yaml
from _h2lib import REPO, FORBIDDEN

BAD = {c for c in range(32) if c not in (9, 10, 13)} | {127}
REGEX_FUNCS = {"compile", "search", "match", "fullmatch", "sub", "subn", "findall", "finditer", "split"}
files = [f for f in subprocess.run(["git", "-C", str(REPO), "ls-files", "-z"], capture_output=True).stdout.decode("utf-8").split("\0") if f]
files = [f for f in files if f not in FORBIDDEN]


def l2_hits(src, name="<mem>"):
    tree = ast.parse(src, filename=name)
    in_regex = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in REGEX_FUNCS \
                and isinstance(node.func.value, ast.Name) and node.func.value.id == "re":
            for sub in ast.walk(node):
                in_regex.add(id(sub))
    out = []
    lines = src.splitlines()
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, (str, bytes)):
            vals = node.value if isinstance(node.value, bytes) else node.value.encode("utf-8", "surrogatepass")
            ctl = sorted({b for b in vals if b in BAD})
            if ctl:
                seg = "\n".join(lines[node.lineno - 1: node.end_lineno])
                raw_in_src = any(ord(ch) in BAD for ch in seg)
                out.append((node.lineno, [hex(c) for c in ctl], "raw-byte" if raw_in_src else "escape", id(node) in in_regex))
    return out


def l3_hits(obj):
    n = 0
    stack = [obj]
    while stack:
        v = stack.pop()
        if isinstance(v, str):
            n += any(ord(ch) in BAD for ch in v)
        elif isinstance(v, dict):
            stack.extend(v.values()); stack.extend(k for k in v if isinstance(k, str))
        elif isinstance(v, list):
            stack.extend(v)
    return n


l1 = collections.Counter(); l2 = []; l3 = collections.Counter(); skipped = 0
for f in files:
    p = REPO / f
    if not p.is_file():
        continue
    b = p.read_bytes()
    if b"\0" in b[:8192] or p.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".ico", ".zip", ".gz", ".pdf", ".woff", ".woff2", ".ttf", ".parquet"}:
        skipped += 1
        continue
    n = sum(1 for x in b if x in BAD)
    if n:
        l1[f] = n
    if p.suffix == ".py":
        try:
            for h in l2_hits(b.decode("utf-8"), f):
                l2.append((f,) + h)
        except SyntaxError as e:
            l2.append((f, "SyntaxError", str(e)[:60], "", False))
    elif p.suffix == ".json":
        try:
            k = l3_hits(json.loads(b.decode("utf-8")))
            if k:
                l3[f] = k
        except ValueError:
            pass
    elif p.suffix in (".yml", ".yaml"):
        try:
            k = l3_hits(yaml.safe_load(b.decode("utf-8")))
            if k:
                l3[f] = k
        except Exception:
            pass
print(f"CLAIM H06 tracked_files_scanned={len(files)-skipped} binary_skipped={skipped} forbidden_excluded={len(FORBIDDEN)}")
print(f"CLAIM H06 L1 raw_control_bytes total={sum(l1.values())} files={dict(l1)}")
print(f"CLAIM H06 L2 python_constants_with_control_chars={len(l2)} escape_made={sum(1 for h in l2 if h[3]=='escape')} "
      f"in_regex_call={sum(1 for h in l2 if h[4])}")
for h in l2:
    print("   ", h)
print(f"CLAIM H06 L3 json_yaml_strings_with_control_chars total={sum(l3.values())} files={dict(l3)}")

# Fire-proof
ctrl_src = 'import re\nA = re.compile(r"\\bcve\\b")\nB = re.compile("\\bcve\\b")\nC = "tab\\tok"\n'
print(f"CLAIM H06 FIRE l2_control={l2_hits(ctrl_src)} l3_escaped={l3_hits(json.loads(chr(34)+chr(92)*2+'bx'+chr(34)))} "
      f"l3_backspace={l3_hits(json.loads(chr(34)+chr(92)+'bx'+chr(34)))}")
