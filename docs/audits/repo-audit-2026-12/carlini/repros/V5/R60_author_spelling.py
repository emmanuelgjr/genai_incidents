r"""R60 (V5): how many distinct spellings of the project's rights holder / author?
Independent route: extract the person string from each file with a file-specific parser
(LICENSE / NOTICE-DATA / dep5 copyright lines; pyproject [project].authors via tomllib;
CITATION.cff given/family via line regex; .zenodo.json creators via json), normalise
(strip 'and contributors', years, '(c)'), and count distinct forms. Family names compared
between CITATION and .zenodo. Fire-proof: two strings that differ only in the stripped
decorations must normalise to the same form (asserted).
"""
import re, json, tomllib, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[6]
def rd(p): return (ROOT/p).read_text(encoding="utf-8")
def norm(s): return re.sub(r"\s+", " ", re.sub(r"(?i)copyright|\(c\)|\b20\d\d\b|and contributors\.?|:", "", s)).strip(" .")
assert norm("Copyright (c) 2026 A B. and contributors.") == norm("Copyright: 2026 A B")
forms = {}
forms["LICENSE"] = norm(re.search(r"^Copyright \(c\).*$", rd("LICENSE"), re.M).group(0))
forms["NOTICE-DATA"] = norm(re.search(r"^Copyright \(c\).*$", rd("NOTICE-DATA"), re.M).group(0))
forms["dep5"] = norm(re.search(r"^Copyright: 20\d\d .*$", rd(".reuse/dep5"), re.M).group(0))
forms["pyproject"] = tomllib.loads(rd("pyproject.toml"))["project"]["authors"][0]["name"]
c = rd("CITATION.cff")
fam = re.search(r'family-names:\s*"([^"]+)"', c).group(1); giv = re.search(r'given-names:\s*"([^"]+)"', c).group(1)
forms["CITATION.cff"] = f"{giv} {fam}"
z = json.loads(rd(".zenodo.json"))["creators"][0]["name"]
forms[".zenodo.json"] = " ".join(reversed([p.strip() for p in z.split(",", 1)])) if "," in z else z
for k, v in forms.items(): print(f"  {k:13s} {v!r}")
print(f"  family: CITATION={fam!r} zenodo={z.split(',')[0]!r} equal={fam == z.split(',')[0]}")
raw = {forms["LICENSE"], forms["pyproject"], forms["CITATION.cff"], z}
print(f"CLAIM R60 places={len(forms)} distinct_raw_strings={len(raw)} distinct_names_after_reordering={len(set(forms.values()))}")
