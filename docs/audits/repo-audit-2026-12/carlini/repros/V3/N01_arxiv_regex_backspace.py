"""N01: scripts/ingest_arxiv_oaipmh.py's _CONCRETE_ABSTRACT pattern contains four raw 0x08
(backspace) bytes where `\\b` word boundaries were intended (lines 141 and 147:
`\\x08cves?\\x08` and `\\x08rce\\x08`). The pattern therefore requires a literal backspace
character around "cve(s)" / "rce", which never occurs in arXiv text, so those two
alternatives can never match. select() rejects a paper whose only concrete-evidence signal
is a CVE or an RCE mention (reason {"concrete": False}).

Independent route: read the file's BYTES (not the text a tool renders), locate the 0x08
bytes, then import the module read-only and call its own select() on a synthetic record
whose headline and target terms pass and whose abstract's only concrete signal is
"assigned CVE-2025-12345". Fire-proof: the same record with the abstract phrase changed to
"in the wild" (an alternative without backspaces) IS selected, and a corrected pattern
(0x08 -> \\b, built numerically) matches "CVE".
Read-only; nothing is fetched (select() is pure).
"""
import importlib.util, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 6))
P = os.path.join(ROOT, "scripts", "ingest_arxiv_oaipmh.py")


def main():
    b = open(P, "rb").read()
    offs = [i for i, c in enumerate(b) if c == 8]
    lines = sorted({b[:o].count(b"\n") + 1 for o in offs})
    print("0x08 bytes at offsets", offs, "lines", lines)
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    sys.path.insert(0, ROOT)
    spec = importlib.util.spec_from_file_location("arx", P)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)  # import only; module top level defines regexes and functions
    title = "Jailbreaking ChatGPT: a prompt injection attack on large language models"
    base = "We study large language models deployed by vendors. The flaw was {} and reported."
    cve_rec = {"title": title, "abstract": base.format("assigned CVE-2025-12345")}
    rce_rec = {"title": title, "abstract": base.format("an RCE")}
    ctl_rec = {"title": title, "abstract": base.format("exploited in the wild")}
    r_cve, r_rce, r_ctl = m.select(cve_rec), m.select(rce_rec), m.select(ctl_rec)
    print("select(CVE abstract) ->", r_cve)
    print("select(RCE abstract) ->", r_rce)
    print("FIRE select(control 'in the wild') ->", r_ctl)
    fixed = re.compile(m._CONCRETE_ABSTRACT.replace(chr(8), "\\b"), re.I)
    print("FIRE corrected pattern on 'CVE-2025-12345' ->", bool(fixed.search("assigned CVE-2025-12345")),
          "| shipped CONCRETE_RE ->", bool(m.CONCRETE_RE.search("assigned CVE-2025-12345")))
    print(f"CLAIM N01 backspace_bytes={len(offs)} lines={lines} cve_only_paper_selected={r_cve[0]} "
          f"rce_only_paper_selected={r_rce[0]} control_selected={r_ctl[0]}")


if __name__ == "__main__":
    main()
