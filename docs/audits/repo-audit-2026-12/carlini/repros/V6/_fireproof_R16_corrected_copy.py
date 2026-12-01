"""Fire-proof helper for R16: applies the register's proposed fixes to a SCRATCH
CLONE (path in argv[1]; refuses to touch a path containing the worktree), so
R16_ingest_success_cannot_fail.py can be rerun against it with CARLINI_ROOT=<clone>
and must report defects=0/3. Fixes: OECD returns 1 when ok == 0 (and __main__
exits with it); the CVE sweep returns 1 on a feeder failure; a 404 is raised
(a failure) instead of being recorded as NOT_IN_CVELIST.

  git clone -q --no-hardlinks <repo> <scratch>/v6-fix
  python -I _fireproof_R16_corrected_copy.py <scratch>/v6-fix
  CARLINI_ROOT=<scratch>/v6-fix python -I R16_ingest_success_cannot_fail.py defect
"""
import sys, pathlib
r=pathlib.Path(sys.argv[1]).resolve()
assert "gi-wt-carlini" not in str(r) and "genai_incidents" not in r.name, "scratch clones only"
p=r/"scripts/ingest_oecd_aim.py"; s=p.read_text(encoding="utf-8")
s=s.replace('    out_path = INGEST / "oecd_aim_full_incidents.json"\n','    if ok == 0:\n        return 1\n    out_path = INGEST / "oecd_aim_full_incidents.json"\n',1)
s=s.replace("    main()\n","    sys.exit(main())\n")
p.write_text(s,encoding="utf-8")
p=r/"scripts/ingest_cve_rejections.py"; s=p.read_text(encoding="utf-8")
s=s.replace("    if attempted and len(failures) / attempted > MAX_FAIL_RATE:","    if FEEDER_KEY in failures:\n        return 1\n    if attempted and len(failures) / attempted > MAX_FAIL_RATE:",1)
s=s.replace('''            return {"state": "NOT_IN_CVELIST", "v": RECORD_VERSION}''','''            raise''',1)
p.write_text(s,encoding="utf-8")
