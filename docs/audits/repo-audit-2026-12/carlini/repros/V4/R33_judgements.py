# V4 judgements, R33 sample (seed 20261130:R33): is ASI05 'Unexpected Code Execution (RCE)' applicable?
# W wrong, OK applies, B borderline (counted as OK, conservative). Judged from title + vector.
J = {
    "INC-01572": ("W", "SSRF; no code execution"),
    "INC-16792": ("W", "SSRF via agent invoke component; request forgery, not code execution"),
    "INC-12160": ("W", "Plone XSS; script runs in victim browser, not agent code execution"),
    "INC-16471": ("W", "SQL injection in vector-store search; query injection, not code execution"),
    "INC-11716": ("W", "XSS"),
    "INC-16142": ("W", "unauthenticated API -> message sending / file exfiltration; no code exec"),
    "INC-02476": ("B", "Cursor prompt-injection CVE; cannot rule out an exec consequence from title alone"),
    "INC-14184": ("W", "SSRF guard bypass"),
    "INC-13471": ("W", "markdown image tags from AI responses -> exfil channel; output handling, not code exec"),
    "INC-07877": ("W", "deepfake investment scam"),
    "INC-09313": ("W", "path traversal in $include resolution; file read, no exec stated"),
    "INC-16443": ("W", "XSS"),
    "INC-12338": ("W", "jQuery XSS (not even an AI component)"),
    "INC-15137": ("W", "arbitrary file overwrite; no exec stated"),
    "INC-15987": ("W", "path traversal in uninstall"),
    "INC-08332": ("W", "SSRF"),
    "INC-15384": ("B", "arbitrary file upload + traversal; commonly chains to RCE, title does not say"),
    "INC-12027": ("W", "Jenkins plugin arbitrary file write; no exec stated, no agent"),
    "INC-11314": ("W", "tokens stored in plain text; credential exposure"),
    "INC-15889": ("W", "SSRF + credential exfiltration"),
}
