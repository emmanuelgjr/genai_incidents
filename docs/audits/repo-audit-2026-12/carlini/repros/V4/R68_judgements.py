# V4 judgements, R68 sample (seed 20261130:R68) drawn FROM attack_vector=other rows.
# MISS = an existing vocabulary value clearly applies; GAP = no value fits (borderlines resolved to GAP, so MISS is conservative).
J = {
    "INC-05133": ("GAP", "drone strike on infrastructure"),
    "INC-13807": ("GAP", "proxy-pool request routing flaw; info-disclosure arguable"),
    "INC-01978": ("MISS", "Grok exposes a person's legal name/birthday -> privacy-violation"),
    "INC-12075": ("MISS", "no brute-force protection -> auth-bypass"),
    "INC-14835": ("GAP", "FSD safety concerns"),
    "INC-00840": ("GAP", "election software vulnerability allegations, unspecified"),
    "INC-03622": ("GAP", "bots misrepresent a real person; misinformation arguable"),
    "INC-04886": ("GAP", "delivery robot knocks over a person"),
    "INC-12037": ("MISS", "malicious file upload enables script execution -> rce"),
    "INC-10014": ("GAP", "server-side immutability not enforced"),
    "INC-02825": ("GAP", "unspecified LibreChat CVE"),
    "INC-05038": ("MISS", "screening system flags Black families -> algorithmic-bias"),
    "INC-11637": ("GAP", "eBPF filters dropped during restart"),
    "INC-14073": ("MISS", "signature verification bypass -> auth-bypass"),
    "INC-00736": ("GAP", "proposal for AI cameras"),
    "INC-04957": ("GAP", "recommendation of harmful mental-health content"),
    "INC-08802": ("GAP", "unspecified langflow vulnerability"),
    "INC-14417": ("GAP", "investigation into foreign-model risks"),
    "INC-04429": ("GAP", "open-weights model used for NSFW content; jailbreak arguable"),
    "INC-08060": ("GAP", "regulatory warning"),
}
