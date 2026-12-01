# V4 judgements, R39 sample (seed 20261130:R39) of ASI rows the broad proxy says have no agentic signal.
# Tuple = (agent?, ASI verdict, note). agent? in {no-agent, agent}: does the row involve an agentic system at all
# (proxy precision). ASI verdict W/OK/B (B counted OK) under the 'no agent, no ASI' reading plus code fit.
J = {
    "INC-07498": ("no-agent", "W", "search ranking surfaces denial site; ASI08 cascading failure unfounded"),
    "INC-11767": ("no-agent", "W", ".NET DoS; not AI, ASI04 from CVE default"),
    "INC-07659": ("no-agent", "W", "ActiveX XML parser; not AI"),
    "INC-01662": ("no-agent", "W", "satellite-warfare risk commentary"),
    "INC-04327": ("no-agent", "W", "typographic attack on vision-language models; no agent goal"),
    "INC-12430": ("no-agent", "W", "XWiki RCE; not AI"),
    "INC-07872": ("agent", "W", "AI used for vuln discovery (possibly agentic) but ASI05/ASI09 do not describe it"),
    "INC-02660": ("no-agent", "W", "chatbot hateful output; ASI08/09 unfounded"),
    "INC-02966": ("no-agent", "W", "AI tool fabricated quotes in a report"),
    "INC-02325": ("agent", "B", "Claude reportedly used agentically to steal data; ASI02/ASI10 arguable"),
    "INC-09366": ("no-agent", "W", "Kubernetes operator SSRF"),
    "INC-00633": ("agent", "B", "AnythingLLM (has agent features) auth bypass; ASI03 arguable"),
    "INC-09254": ("no-agent", "W", "finance app IDOR; not AI"),
    "INC-15647": ("agent", "W", "OpenClaw is an agent framework (proxy missed it), but credential exposure is not ASI04 supply chain"),
    "INC-10819": ("no-agent", "W", ".NET DoS"),
    "INC-05671": ("no-agent", "W", "maps routing"),
    "INC-09503": ("no-agent", "W", "test-library XXE"),
    "INC-09421": ("no-agent", "W", "Kubernetes webhook auth"),
    "INC-06499": ("no-agent", "W", "deepfakes in fraud; ASI05/10 from substring"),
    "INC-16162": ("no-agent", "W", "Triton path traversal; inference server, no agent"),
}
