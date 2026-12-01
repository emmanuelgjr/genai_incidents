# V4 judgements, R34 sample (seed 20261130:R34), from title + committed description.
# Tuple = (LLM04, ASI04, AML.T0010, note). W wrong, OK applies, B borderline (counted OK), na label absent.
# Readings: LLM04 OK only for a vulnerable third-party component/model in an LLM application context
# (OWASP LLM04); a first-party bug, or a non-AI product, is W. ASI04 OK only for an agentic component supply
# chain (tools/MCP/plugins/skills). T0010 OK only where the defect is itself a supply-chain compromise path.
J = {
    "INC-10128": ("OK", "B", "W", "FastMCP framework auth confused-deputy; framework is a dependency, but no compromise"),
    "INC-02474": ("na", "na", "na", "Cursor prompt injection; default overridden by the prompt-injection branch"),
    "INC-16340": ("W", "W", "W", "anything-llm path traversal; first-party app bug"),
    "INC-17202": ("W", "W", "W", "OpenClaw iOS logs bearer keys; first-party app bug"),
    "INC-16400": ("W", "W", "W", "Open WebUI cross-user code-interpreter; first-party authz bug"),
    "INC-10587": ("W", "W", "W", "crypto library DoS via gmpy2; no LLM context, no compromise"),
    "INC-15581": ("OK", "W", "B", "picklescan miss -> malicious model files; model supply chain, not agentic"),
    "INC-09097": ("W", "W", "W", "AVideo path traversal/SQL; non-AI web app"),
    "INC-02876": ("W", "W", "W", "MCP Watch command injection in cloneRepo; first-party bug"),
    "INC-02419": ("B", "B", "B", "Cherry Studio executes MCP-install deep-link config; tool-install path"),
    "INC-16921": ("OK", "W", "B", "model downloader with TLS verification off; model supply chain, not agentic"),
    "INC-11824": ("W", "W", "W", "nbconvert XSS; not an LLM application"),
    "INC-01645": ("W", "W", "W", "PinchTab SSRF; first-party bug in an agent tool"),
    "INC-12527": ("W", "W", "W", "Jenkins bundled XStream DoS; non-AI product"),
    "INC-13544": ("W", "W", "W", "n8n decompression bomb; first-party bug"),
    "INC-17138": ("W", "W", "W", "Flowise SSRF/API-key exfil; first-party bug"),
    "INC-09380": ("W", "W", "W", "ImageMagick policy bypass; non-AI product"),
    "INC-00843": ("W", "W", "W", "ComfyUI path traversal; first-party bug"),
    "INC-15720": ("W", "B", "W", "hermes-agent skill_view injection; skills serving, first-party bug"),
    "INC-16819": ("W", "W", "W", "n8n NoSQL injection; first-party bug"),
}
