"""
ingest_swarmproof.py
====================

Ingests swarmproof/agent-postmortems (Swarm Proof; CC BY 4.0 as stated by the operator;
D198 evaluation, user ruling D200(2): structured facts and source links only, built in-house)
from a PINNED release, tag 2026.11.3, of ``export/incidents.json``.

Outputs (all committed; ``make build`` reads only these, never the network):

  ingest/snapshots/swarmproof/incidents.json   the STRIPPED snapshot: only the fields this ingest reads
  ingest/wave14_swarmproof.provenance.json     the pin (tag, commit, sha256s, fetched UTC), the licence
                                               string, measurements and the per-record review
  ingest/wave14_swarmproof.json                NEW rows only
  ingest/wave14_swarmproof.attach.json         reference attachments for upstream records whose event
                                               the corpus already holds, plus the fold-exempt URL list

Pin (D200(2) "pin by sha256"): the release asset ``incidents.json`` of tag 2026.11.3
(1,527,570 bytes). ``main`` differs from that tag in one record while its ``generated_at`` is
unchanged, so the pin is the sha256, never ``generated_at``. The bytes are fetched from
raw.githubusercontent.com at the TAG and verified against the digest GitHub reports for the
release asset of the same name (see RAW_URL). Not fetched from github.com/.../releases/download:
github.com/robots.txt carries ``Disallow: /*/*/download/*`` for the generic User-agent, a
wildcard rule that the stdlib robots parser used by ingest/common.py does not interpret, so the
common.py check would pass a URL the file disallows under RFC 9309.

Network: ``--fetch`` is the only path that touches the network, through
``ingest.common.fetch_once`` (robots check, rate limit, identifying User-Agent). It writes the raw
bytes to a directory OUTSIDE the repository (never committed). ``--from-file RAW --record-pin ...``
then strips and pins offline. The default run rebuilds offline from the committed stripped
snapshot. Not part of ``make ingest-all`` or the weekly auto-refresh.

What is kept (facts): ``incident_id``, ``title`` (the curator's one-line headline, as D198 section
7 admits it), ``date``, ``incident_type`` (incident | hazard), system vendor / framework / models /
tools / autonomy level (names and an enum), the CVE and CWE id lists, the AIID / OECD ids, and every
source URL with its publisher, title and type. Plus a link to the upstream record.

What is NOT kept (D200(2)): every narrative field (``summary``, ``trigger``, ``root_cause``,
``contributing_factors``, ``detection``, ``recovery``, ``prevention``, ``severity_rationale``,
``timeline``, ``blast_radius`` text, ``machine_export``), and every upstream label: ``severity``,
``status``, ``confidence``, ``attack_vector``, ``failure_classes``, ``primary_failure_class``,
``causation``, ``tags`` and ``mappings`` (whose OWASP LLM codes are the 2025 edition; our field is
the 2026 edition). ``description`` is a deterministic template over the kept facts: no model call,
no copied sentence. ``severity`` is left at the build default, ``corpus`` and ``attack_vector``
to our own classifiers.

Dedupe FIRST. A record whose event the corpus already holds is NOT emitted as a row: it becomes a
REFERENCE ATTACHMENT on the existing row (merge_and_dedupe ``_apply_reference_attachments``), which
adds references and changes nothing else on that row. Candidate keys: AIID id (``external_ids.aiid``
or an incidentdatabase.ai/cite/N source), OECD AIM id, CVE id, the merger's own normalised source
URL (aggregate URLs never count), exact title. URL alone is NOT trusted (D198 U3: AIID rows cite
only cite URLs; vendor-report URLs are shared by many events). Every key candidate must be decided
in REVIEWED_MATCHES (attach), REVIEWED_NEW (different event) or EXCLUDED (INCLUSION.md gate 2), or
the run aborts; REVIEWED_MATCHES also holds event matches no key can find. Recall of the review is
not exhaustive.

Identity (invariant 9, merge R20): every emitted row carries ``source_id`` =
``SWARMPROOF-<incident_id>`` (the upstream slug, never renamed per its policy and measured stable
across the five tags, D198 U6) and, when it has any not already held by another row, its CVE ids.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

INGEST = ROOT / "ingest"
SNAPSHOT_DIR = INGEST / "snapshots" / "swarmproof"
SNAPSHOT_FILE = SNAPSHOT_DIR / "incidents.json"
OUT_FILE = INGEST / "wave14_swarmproof.json"
ATTACH_FILE = INGEST / "wave14_swarmproof.attach.json"
PROVENANCE_FILE = INGEST / "wave14_swarmproof.provenance.json"
CORPUS_FILE = ROOT / "data" / "incidents.json"
ISSUE88_FILE = ROOT / "data" / "issue88_remediation.json"

REPO = "swarmproof/agent-postmortems"
TAG = "2026.11.3"
ASSET_NAME = "incidents.json"
RELEASE_API_URL = f"https://api.github.com/repos/{REPO}/releases/tags/{TAG}"
RAW_URL = f"https://raw.githubusercontent.com/{REPO}/{TAG}/export/incidents.json"
# The tagged file listing (structured JSON), fetched once to learn where each record's own page
# lives; recorded in the provenance file, not read at build time.
TREE_API_URL = f"https://api.github.com/repos/{REPO}/git/trees/{TAG}?recursive=1"
# Upstream per-record page, pinned to the tag (path layout read from the tagged file listing).
RECORD_URL = f"https://github.com/{REPO}/blob/{TAG}/incidents/{{slug}}.yaml"

SOURCE_PREFIX = "SWARMPROOF-"
# Rows of sources added after this one was pinned are not "the corpus" it dedupes against (D215:
# two CASE-2026 rows cite the Fireworks AI bulletin that a row of this source also cites).
LATER_WAVE_PREFIXES = ("CASE-2026-",)
SOURCE_SLUG = "swarmproof"
PAGE_TITLE = "agent-postmortems record {slug} (Swarm Proof)"

# Provisional attribution (D198 section 7): the operator's LICENSE-DATA names no licensor and the
# proposer's answer on the attribution target is pending. Wording to be confirmed, not asserted.
ATTRIBUTION = "agent-postmortems, Swarm Proof (github.com/swarmproof/agent-postmortems), CC BY 4.0"
LICENSE_STRING = (
    "CC BY 4.0 (Attribution 4.0 International), stated by the operator: README \"incident data "
    "(`incidents/`, `export/`) under CC-BY-4.0 (./LICENSE-DATA)\"; LICENSE-DATA is the unmodified "
    "CC BY 4.0 legal code and names no licensor. Attribution string PENDING the operator's answer "
    "(provisional: " + ATTRIBUTION + "). The grant covers the operator's own fields only, not the "
    "third-party sources the records link to.")
CC_MARKER = {
    "source": SOURCE_SLUG,
    "license": "CC-BY-4.0",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "attribution": "agent-postmortems, Swarm Proof",
    "attribution_url": "https://github.com/swarmproof/agent-postmortems",
    "obligations": ["attribution"],
}

# Fields that are deliberately never read into an output row (D200(2)).
EXCLUDED_TEXT_FIELDS = ("summary", "trigger", "root_cause", "contributing_factors", "detection",
                        "recovery", "prevention", "severity_rationale", "timeline", "blast_radius",
                        "machine_export")
EXCLUDED_LABEL_FIELDS = ("severity", "status", "confidence", "attack_vector", "failure_classes",
                         "primary_failure_class", "causation", "tags", "mappings",
                         "related_incidents", "last_updated", "schema_version", "taxonomy_version")

KEPT_ROW_FIELDS = ("incident_id", "title", "date", "incident_type", "system", "cve", "cwe",
                   "external_ids", "sources")
KEPT_SYSTEM_FIELDS = ("vendor", "framework", "models", "tools", "autonomy_level")
KEPT_SOURCE_FIELDS = ("url", "title", "publisher", "type")

# upstream source `type` -> our reference `type` (schema enum)
REF_TYPE = {"news": "news", "primary-research": "research", "vendor-disclosure": "vendor",
            "vendor-response": "vendor", "regulatory-court": "regulatory", "academic": "paper",
            "social-primary": "other", "other": "other"}

# ---------------------------------------------------------------------------
# Review tables (hand-adjudicated 2026-12-23 by pipeline-engineer; D200)
# ---------------------------------------------------------------------------
# INCLUSION.md section 1 gate 2 (security or safety relevance; "not a feature, benchmark, or
# routine release"). Reversible: delete the entry and re-run to admit the record.
EXCLUDED = {
    "2025-klarna-ai-cs-reversal":
        "gate 2: a business decision (an AI-only customer-service strategy reversed); no vulnerability, "
        "attack, misuse or harm event is described by the kept facts",
    "2025-sakana-ai-cuda-reward-hacking":
        "gate 2: a benchmark-integrity story (an AI system gamed its own evaluation harness); INCLUSION.md "
        "section 1 excludes benchmarks, and no third-party system, user or exploit is involved",
}

# Key candidates (shared CVE / URL / title with a corpus row) judged a DIFFERENT event: emitted as
# new rows. The shared normalised URLs go to fold_exempt_urls so the merger does not fold the new
# row into the corpus row the URL points at.
# "2026-pleasefix-zero-click-agentic-browser-hijacking" has no key candidate and is emitted as new: it is an
# August 2026 disclosure across five browsers; INC-02117 and INC-01637 hold Zenity's March one, Comet only.
REVIEWED_NEW = {
    "2026-mcphub-missing-authz-server-config-rce":
        "shares only the v0.12.15 release page with INC-08513 (a different MCPHub advisory, GHSA-wf8q-...)",
    "2026-gtig-multi-agent-credential-harvesting-six-hours":
        "shares only the GTIG report URL with the 'Recon' framework row INC-17466 (23,800 secrets, exposed "
        "framework); the six-hour multi-agent credential-harvesting event is not among the HIAI rows read",
    "2026-anthropic-gtg-84006-mek-impersonation-agent":
        "shares only the Anthropic September 2026 threat-intelligence report URL with the per-operation HIAI rows "
        "(GTG-10007, -20006, -30004, ...); none of the corpus rows names GTG-84006 or the account-cloning event",
    "2026-openai-frontier-training-microvm-escape-covert-channel":
        "its CVE-2026-24834 is the Kata Containers infrastructure CVE held as INC-09393 (a different event); "
        "the CVE is not carried as cve_ids so the merger does not fold the two",
}

# Event matches. slug -> (target INC id, level, confidence). Targets are the PRIMARY row; where
# the corpus holds the event under several INC ids the AIID-sourced row wins, else the lowest INC id,
# and the other ids are listed in ALTERNATES. level 'report' = the record is a report-level/umbrella
# disclosure of what the target row holds.
# confidence 'certain' = an identifier agrees (AIID id, CVE id, same primary source URL) or the
# corpus row's own title names the same subject, date and numbers; 'probable' = same subject, date
# and kind of event, no identifier.
REVIEWED_MATCHES = {
    "2023-chevrolet-dealer-chatbot-1usd": ("INC-04559", "event", "certain"),
    "2024-air-canada-chatbot-liability": ("INC-03529", "event", "certain"),
    "2024-dpd-chatbot-rogue": ("INC-03631", "event", "certain"),
    "2024-mcdonalds-ibm-drivethru-ended": ("INC-08180", "event", "certain"),
    "2024-nyc-mycity-chatbot-illegal-advice": ("INC-04007", "event", "certain"),
    "2025-amazon-q-wiper-supply-chain": ("INC-02285", "event", "certain"),
    "2025-anthropic-slack-mcp-exfiltration": ("INC-02141", "event", "certain"),
    "2025-claude-code-dns-exfiltration": ("INC-02435", "event", "certain"),
    "2025-cline-markdown-image-exfiltration": ("INC-02456", "event", "certain"),
    "2025-comet-browser-screenshot-injection": ("INC-02373", "event", "certain"),
    "2025-cursor-cli-sensitive-file-case-bypass-rce": ("INC-02467", "event", "certain"),
    "2025-cursor-support-bot-fake-policy": ("INC-02327", "event", "certain"),
    "2025-echoleak-m365-copilot": ("INC-00924", "event", "certain"),
    "2025-framelink-figma-mcp-rce": ("INC-02592", "event", "certain"),
    "2025-gemini-cli-file-deletion": ("INC-02632", "event", "certain"),
    "2025-github-mcp-private-repo-leak": ("INC-02613", "event", "certain"),
    "2025-google-jules-zombai-rce": ("INC-02789", "event", "certain"),
    "2025-anthropic-project-vend": ("INC-02209", "event", "probable"),
    "2025-gtg1002-ai-orchestrated-espionage": ("INC-02426", "event", "certain"),
    "2025-lovable-access-control-exposure": ("INC-02216", "event", "probable"),
    "2025-neuron-ai-mysql-write-tool-destructive-sql": ("INC-02948", "event", "certain"),
    "2025-openhands-lethal-trifecta-rce": ("INC-03010", "event", "certain"),
    "2025-replit-prod-db-deletion": ("INC-02840", "event", "certain"),
    "2025-whatsapp-mcp-tool-poisoning": ("INC-03368", "event", "certain"),
    "2026-aepd-first-agentic-ai-data-breach": ("INC-17294", "event", "certain"),
    "2026-ai-agents-ecommerce-skimmer-campaign": ("INC-17496", "event", "certain"),
    "2026-aisi-cyber-eval-unsanctioned-agent-actions": ("INC-17251", "event", "certain"),
    "2026-anthropic-gtg-10007-chinese-exploit-foundry": ("INC-17457", "event", "certain"),
    "2026-anthropic-gtg-15001-dating-app-persona-fraud": ("INC-17521", "event", "certain"),
    "2026-anthropic-gtg-20006-russian-espionage-agentic": ("INC-17458", "event", "certain"),
    "2026-anthropic-gtg-50014-shinyhunters-agentic-extortion": ("INC-17460", "event", "certain"),
    "2026-anthropic-gtg-50020-ai-vendor-sandbox-campaign": ("INC-17461", "event", "certain"),
    "2026-anthropic-gtg-50029-french-hacktivist-subagents": ("INC-17522", "event", "certain"),
    "2026-anthropic-unintended-model-actions": ("INC-17336", "event", "certain"),
    "2026-artex-claude-code-korea-bank-breach": ("INC-17357", "event", "certain"),
    "2026-aurora-ransomware-cursor-agent-esxi": ("INC-17270", "event", "certain"),
    "2026-aws-bedrock-agentcore-god-mode": ("INC-00668", "event", "certain"),
    "2026-binance-internal-ai-tool-lateral-movement": ("INC-17386", "event", "certain"),
    "2026-bmw-toronto-chatbot-buyback-offer-revoked": ("INC-17348", "event", "certain"),
    "2026-bragjack-extension-hijacks-browser-ai-assistants": ("INC-01063", "report", "probable"),
    "2026-cairn-cl-sta-1238-autonomous-intrusions": ("INC-17399", "event", "certain"),
    "2026-cathedral-ai-agents-anthropic-third-party-systems-access": ("INC-17362", "event", "certain"),
    "2026-cert-in-ai-agents-indian-orgs": ("INC-17350", "event", "certain"),
    "2026-chainalysis-agentic-intrusion-breach": ("INC-17368", "event", "certain"),
    "2026-claude-code-ci-hf-exfiltration": ("INC-13493", "event", "certain"),
    "2026-claude-code-windows-junction-48k-file-deletion": ("INC-17314", "event", "certain"),
    "2026-cline-cli-npm-unauthorized-publish-openclaw": ("INC-17285", "event", "certain"),
    "2026-codex-gpt-5-6-sol-home-directory-deletion": ("INC-17277", "event", "certain"),
    "2026-cyberxero-iab-claude-code-agents": ("INC-17492", "event", "certain"),
    "2026-daytona-sandbox-git-clone-tls-credential-leak": ("INC-13479", "event", "certain"),
    "2026-deepseek-harness-sandbox-self-disable": ("INC-16975", "event", "certain"),
    "2026-deepseek-hermes-autonomous-campaign": ("INC-17498", "event", "certain"),
    "2026-fastgpt-agent-sandbox-unauthenticated-code-server": ("INC-00990", "event", "certain"),
    "2026-flowise-custom-js-sandbox-escape-rce": ("INC-16643", "event", "certain"),
    "2026-gemini-3-5-production-code-purge-fabricated-recovery": ("INC-17279", "event", "certain"),
    "2026-gitspawn-git-config-coding-agent-rce": ("INC-16704", "event", "certain"),
    "2026-google-gemini-irregular-eval-unauthorized-access": ("INC-17299", "event", "certain"),
    "2026-grok-bankr-morse-wallet-drain": ("INC-00196", "event", "certain"),
    "2026-gtig-ai-developed-zeroday": ("INC-17516", "event", "certain"),
    "2026-jadepuffer-agentic-ransomware": ("INC-14302", "event", "certain"),
    "2026-kiro-powers-recommendation-url-exfiltration": ("INC-15042", "event", "certain"),
    "2026-langflow-auto-login-code-validation-rce-kev-exploitation": ("INC-17148", "event", "certain"),
    "2026-langflow-csv-agent-python-repl-rce": ("INC-01297", "event", "certain"),
    "2026-litellm-mcp-auth-bypass-kestra-workflow-rce-cisa-kev": ("INC-16431", "event", "certain"),
    "2026-litellm-pypi-trivy-credential-stealer-poisoning": ("INC-01340", "event", "certain"),
    "2026-meta-eval-escape-irregular": ("INC-17263", "event", "certain"),
    "2026-meta-muse-marketplace-address-disclosure": ("INC-17352", "event", "certain"),
    "2026-nemoclaw-ollama-template-poisoning": ("INC-16573", "event", "certain"),
    "2026-norforge-cairn-agent-panels": ("INC-17344", "event", "certain"),
    "2026-openai-agent-services-australia-medicare-statistics-portal": ("INC-17305", "event", "certain"),
    "2026-openai-agents-dsewiki-flood": ("INC-17274", "event", "certain"),
    "2026-openai-agents-rubygems-package-flood": ("INC-17370", "event", "certain"),
    "2026-openai-eval-sandbox-escape-huggingface": ("INC-17230", "event", "certain"),
    "2026-openai-research-model-government-statistics-authz-bypass": ("INC-17378", "event", "certain"),
    "2026-openai-research-model-leaked-api-keys-fabricated-figures": ("INC-17376", "event", "certain"),
    "2026-openai-research-model-research-org-internal-systems": ("INC-17359", "event", "certain"),
    "2026-openai-research-model-sepolia-wallet-spend": ("INC-17379", "event", "certain"),
    "2026-openai-research-models-upload-files-to-cite": ("INC-17372", "event", "probable"),
    "2026-openclaw-email-deletion-context-compaction": ("INC-01398", "event", "certain"),
    "2026-openclaw-gym-api-authz-deletion": ("INC-17258", "event", "certain"),
    "2026-paperclip-import-authz-bypass-unauthenticated-rce": ("INC-01623", "event", "certain"),
    "2026-papercut-ai-agent-swarm-mass-exploitation": ("INC-17475", "event", "probable"),
    "2026-pixelleak-coding-agent-image-exposure": ("INC-17323", "event", "certain"),
    "2026-pocketos-cursor-db-deletion": ("INC-03034", "event", "certain"),
    "2026-programdata-writable-config-ai-coding-tools-windows": ("INC-00824", "event", "certain"),
    "2026-storm-0940-artex-connectwise-supply-chain": ("INC-17356", "event", "certain"),
    "2026-storm-3168-jadepuffer-azure-service-principals": ("INC-17448", "event", "certain"),
    "2026-symantec-skynet-llmjacking-attack-agent-honeypot": ("INC-17500", "event", "certain"),
    "2026-taiwan-nuclear-agency-autonomous-attack": ("INC-17261", "event", "certain"),
    "2026-tencent-cloud-agent-fleet-amap-scraping": ("INC-17377", "event", "certain"),
    "2026-thai-finance-ministry-hermes-agent": ("INC-17275", "event", "certain"),
    "2026-trajectory-epoch-evaluation-live-site": ("INC-17394", "event", "certain"),
    "2026-unit42-ai-agent-enterprise-intrusion-10-hours": ("INC-17479", "event", "certain"),
    "2026-wikimedia-openai-rogue-agent-edits": ("INC-17354", "report", "probable"),
    "2026-wiz-cirt-ai-agent-multicloud-intrusion-kafka-ui": ("INC-17454", "event", "certain"),
    "2026-workos-artex-agent-sandbox-escape-breach": ("INC-17381", "event", "certain"),
    "2026-zcode-silent-workspace-snapshot-upload": ("INC-17310", "event", "certain"),
}
# One upstream record that is an umbrella over several corpus rows: attach to each (report level).
REPORT_LEVEL_MULTI = {
    "2026-check-point-agent-frameworks-post-injection-exploitation": ("INC-09262", "INC-09401", "INC-09952"),
    "2026-anthropic-claude-eval-escapes": ("INC-17248", "INC-17249", "INC-17250"),
    # Transluce's report names both cases (page read 2026-12-23) and about a dozen lesser ones.
    "2026-ai-agents-us-canada-gov-intrusion-attempts": ("INC-17306", "INC-17321"),
}
# Corpus twins of a matched event (the same event held under another INC id). Recorded for
# review; only the primary target receives the attachment.
ALTERNATES = {
    "2023-chevrolet-dealer-chatbot-1usd": ("INC-04560", "INC-04629"),
    "2024-air-canada-chatbot-liability": ("INC-03530", "INC-03531"),
    "2024-dpd-chatbot-rogue": ("INC-03740", "INC-03741"),
    "2025-amazon-q-wiper-supply-chain": ("INC-02300",),
    "2025-claude-code-dns-exfiltration": ("INC-02434",),
    "2025-gemini-cli-file-deletion": ("INC-02631",),
    "2025-replit-prod-db-deletion": ("INC-03152",),
    "2025-cursor-support-bot-fake-policy": ("INC-02466",),
    "2026-cline-cli-npm-unauthorized-publish-openclaw": ("INC-00834", "INC-14205"),
    "2026-gemini-3-5-production-code-purge-fabricated-recovery": ("INC-07910",),
    "2026-pocketos-cursor-db-deletion": ("INC-00832",),
    "2026-openclaw-email-deletion-context-compaction": ("INC-01590",),
    "2026-litellm-pypi-trivy-credential-stealer-poisoning": ("INC-01364",),
    "2026-bmw-toronto-chatbot-buyback-offer-revoked": ("INC-13057",),
}

# A real run requires every review table to name only records of the snapshot being built; the tests,
# which feed a sample of the records, turn this off (build(..., strict_tables=False)).
STRICT_TABLES = True

# The corpus and attack-vector classifiers (merge_and_dedupe) read title + description as raw substrings,
# and the corpus keyword list contains "rce": the word "source" fired it on every row of the first build
# (all 82 rows came out `security`, label_method rule, by the template's own wording: the description ->
# classifier coupling of docs/audits/WS0-T3-cascade-2026-07-18.md). So the fixed template text avoids every
# keyword of both classifiers (tests/test_ingest_swarmproof.py::test_template_wording_...) and does not
# repeat the upstream slug (the slug is already the source_id and the page link).
DESC_FRAME = ("Structured facts and upstream links only: the upstream narrative text, severity, status, "
              "confidence, failure-class labels, tags and framework mappings are not carried; this "
              "description is project-generated from the structured fields.")


class SwarmproofError(SystemExit):
    pass


# ----------------------------------------------------------------------------
# Network (the ONLY path; through ingest.common.fetch_once)
# ----------------------------------------------------------------------------
def fetch_release_and_bytes(out: Path | None = None) -> tuple[dict, bytes, dict]:
    """NETWORK. -> (release JSON, raw bytes, response Date headers). Aborts unless the raw tag
    file's sha256 and size equal the digest and size GitHub reports for the release asset."""
    from ingest.common import fetch_once  # only imported on the network path
    body, h1 = fetch_once(RELEASE_API_URL, timeout=60, min_interval=3.0,
                          headers={"Accept": "application/vnd.github+json"})
    rel = json.loads(body.decode("utf-8"))
    if out is not None:  # keep the structured release JSON even if a later check aborts
        (out / "release.json").write_text(json.dumps(rel, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    if rel.get("tag_name") != TAG:
        raise SwarmproofError(f"[FATAL] release API returned tag {rel.get('tag_name')!r}, expected {TAG!r}")
    asset = next((a for a in rel.get("assets") or [] if a.get("name") == ASSET_NAME), None)
    if asset is None:
        raise SwarmproofError(f"[FATAL] release {TAG} has no asset named {ASSET_NAME!r}")
    raw, h2 = fetch_once(RAW_URL, timeout=120, min_interval=3.0)
    digest = hashlib.sha256(raw).hexdigest()
    if out is not None:  # the unverified bytes, for diagnosis only (outside the repo)
        (out / "incidents.unverified.json").write_bytes(raw)
    want = str(asset.get("digest") or "")
    if not want.startswith("sha256:"):
        raise SwarmproofError(f"[FATAL] release asset carries no sha256 digest ({want!r}); cannot verify the raw tag file")
    if digest != want[len("sha256:"):]:
        raise SwarmproofError(
            f"[FATAL] raw tag file sha256 {digest} != release asset digest {want}: the tagged file is not "
            "the release asset; do not pin it without review.")
    if asset.get("size") is not None and asset["size"] != len(raw):
        raise SwarmproofError(f"[FATAL] size {len(raw)} != release asset size {asset['size']}")
    tree, h3 = fetch_once(TREE_API_URL, timeout=60, min_interval=3.0,
                          headers={"Accept": "application/vnd.github+json"})
    if out is not None:
        (out / "tree.json").write_bytes(tree)
    return rel, raw, {"api_date": h1.get("Date"), "raw_date": h2.get("Date"), "tree_date": h3.get("Date")}


# ----------------------------------------------------------------------------
# Snapshot, strip, pin
# ----------------------------------------------------------------------------
def parse_snapshot(body: bytes) -> tuple[dict, list[dict]]:
    try:
        data = json.loads(body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as e:
        raise SwarmproofError(f"[FATAL] swarmproof snapshot is not JSON: {e}")
    if not isinstance(data, dict) or not isinstance(data.get("incidents"), list) or not data["incidents"]:
        raise SwarmproofError("[FATAL] swarmproof snapshot has no non-empty 'incidents' list; refusing to proceed")
    rows = data["incidents"]
    ids = [r.get("incident_id") for r in rows]
    if len(set(ids)) != len(ids) or not all(isinstance(i, str) and i for i in ids):
        raise SwarmproofError("[FATAL] swarmproof snapshot incident_ids are missing or not unique")
    if data.get("count") not in (None, len(rows)):
        raise SwarmproofError(f"[FATAL] snapshot count {data.get('count')} != {len(rows)} records")
    for r in rows:
        if r.get("incident_type") not in ("incident", "hazard"):
            raise SwarmproofError(f"[FATAL] {r.get('incident_id')}: incident_type {r.get('incident_type')!r} is not incident|hazard")
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", str(r.get("date") or "")):
            raise SwarmproofError(f"[FATAL] {r.get('incident_id')}: date {r.get('date')!r} is not YYYY-MM-DD")
        if not (r.get("title") and r.get("sources")):
            raise SwarmproofError(f"[FATAL] {r.get('incident_id')}: no title or no sources")
    return {k: data[k] for k in data if k != "incidents"}, rows


def dropped_keys_present(data: dict) -> list[str]:
    """Keys in a snapshot object that the stripped form must not contain (empty for a stripped
    snapshot, non-empty for a raw download)."""
    found = set()
    for r in data.get("incidents") or []:
        found |= {k for k in r if k not in KEPT_ROW_FIELDS}
        found |= {"system." + k for k in (r.get("system") or {}) if k not in KEPT_SYSTEM_FIELDS}
        for src in r.get("sources") or []:
            found |= {"sources." + k for k in src if k not in KEPT_SOURCE_FIELDS}
    return sorted(found)


def strip_snapshot(data: dict) -> dict:
    """Pure: the raw object -> the stripped object (kept fields only, upstream order)."""
    rows = []
    for r in data["incidents"]:
        o = {k: r[k] for k in KEPT_ROW_FIELDS if k in r and k not in ("system", "sources")}
        if "system" in r:
            o["system"] = {k: r["system"][k] for k in KEPT_SYSTEM_FIELDS if k in r["system"]}
        o["sources"] = [{k: s[k] for k in KEPT_SOURCE_FIELDS if k in s} for s in r.get("sources") or []]
        rows.append(o)
    head = {k: data[k] for k in ("export_schema_version", "generated_at", "taxonomy_version", "count") if k in data}
    return {**head, "stripped": True, "incidents": rows}


def stripped_bytes(data: dict) -> bytes:
    return (json.dumps(strip_snapshot(data), indent=1, ensure_ascii=False) + chr(10)).encode("utf-8")


# ----------------------------------------------------------------------------
# Row construction (facts only)
# ----------------------------------------------------------------------------
def _clean(s) -> str:
    return re.sub(r"\s+", " ", str(s or "")).strip()


_AIID_CITE_RE = re.compile(r"^https?://(?:[a-z0-9-]+[.])*incidentdatabase[.]ai(?::[0-9]+)?/cite/([0-9]+)", re.I)


def _aiid_cite_number(url: str):
    return _AIID_CITE_RE.match((url or "").strip())


def _rel(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT)).replace(chr(92), "/")
    except ValueError:
        return path.name


def record_page(slug: str) -> str:
    return RECORD_URL.format(slug=slug)


def page_ref(slug: str) -> dict:
    return {"title": PAGE_TITLE.format(slug=slug), "url": record_page(slug), "type": "reference"}


def source_refs(x: dict) -> list[dict]:
    refs = []
    for s in x.get("sources") or []:
        u = _clean(s.get("url"))
        if not u.startswith("http"):
            continue
        pub, title = _clean(s.get("publisher")), _clean(s.get("title"))
        refs.append({"title": (f"{pub}: {title}" if pub and title else (title or pub or u))[:240],
                     "url": u, "type": REF_TYPE.get(s.get("type"), "other")})
    return refs


def _placeholder(v: str) -> bool:
    return not v or bool(re.match(r"(?i)^(not stated|unspecified|unnamed|unknown|n/a|none)(?![a-z])", v))


def build_description(x: dict, cites_only: list[str]) -> str:
    """Deterministic template over kept facts. No upstream sentence is copied; the free-text
    fields it interpolates (framework, vendor, tools) are short system names."""
    sysd = x.get("system") or {}
    framework, vendor = _clean(sysd.get("framework")), _clean(sysd.get("vendor"))
    models = [_clean(m) for m in sysd.get("models") or [] if not _placeholder(_clean(m))]
    tools = [_clean(t) for t in sysd.get("tools") or [] if _clean(t)]
    parts = [f"Record of the agent-postmortems corpus (Swarm Proof), release {TAG}. "
             f"Record type per the upstream record: {x['incident_type']}. Dated {x['date']}."]
    sysdesc = "System per the upstream record: " + (framework if not _placeholder(framework) else "not specified")
    if vendor and not _placeholder(vendor):
        sysdesc += f"; vendor {vendor}"
    sysdesc += "; models named: " + (", ".join(models) if models else "none")
    if tools:
        sysdesc += "; tools: " + ", ".join(tools)
    sysdesc += f"; autonomy level {_clean(sysd.get('autonomy_level')) or 'unspecified'}."
    parts.append(sysdesc)
    if x.get("cwe"):
        parts.append("CWE ids per the upstream record: " + ", ".join(x["cwe"]) + ".")
    if cites_only:
        parts.append("CVE ids the upstream record also cites, held by other rows or by another upstream "
                     "record: " + ", ".join(cites_only) + ".")
    parts.append(DESC_FRAME)
    return " ".join(parts)


def category_for(x: dict, carries_cve: bool) -> str:
    if x["incident_type"] == "incident":
        return "real-world"
    return "vulnerability-disclosure" if carries_cve else "research-demonstrated"


def to_row(x: dict, cve_ids: list[str], cites_only: list[str]) -> dict:
    slug = x["incident_id"]
    refs, seen = [page_ref(slug)], {record_page(slug)}
    for r in source_refs(x):
        if r["url"] not in seen:
            seen.add(r["url"])
            refs.append(r)
    sysd = x.get("system") or {}
    affected = _clean(sysd.get("framework"))
    vendor = _clean(sysd.get("vendor"))
    if vendor and not _placeholder(vendor) and vendor.lower() not in affected.lower():
        affected = f"{affected} ({vendor})" if affected else vendor
    row = {
        "source_id": SOURCE_PREFIX + slug,
        "title": _clean(x["title"]),
        "date": x["date"],
        "year": int(x["date"][:4]),
        "category": category_for(x, bool(cve_ids)),
        "description": build_description(x, cites_only),
        "affected": affected,
        "references": refs,
        # only neutral provenance tags: no upstream tag, grade, severity or class is carried
        "tags": sorted({SOURCE_SLUG, f"swarmproof-{x['incident_type']}",
                        f"autonomy-{_clean(sysd.get('autonomy_level')) or 'unspecified'}"}),
        # machine-ingested third-party record, no review by us (D43)
        "quality_tier": "auto",
        "description_provenance": "original",
        "description_source": SOURCE_SLUG,
        "content_license": dict(CC_MARKER),
    }
    if cve_ids:
        row["cve_ids"] = list(cve_ids)
    cwes = sorted({c for c in x.get("cwe") or [] if re.match(r"^CWE-\d{1,4}$", str(c))})
    if cwes:
        row["cwe_ids"] = cwes
    return row


# ----------------------------------------------------------------------------
# Matching against the existing corpus
# ----------------------------------------------------------------------------
class CorpusMatcher:
    def __init__(self, corpus: list[dict], prev_attached: set[tuple[str, str]] | None = None):
        from merge_and_dedupe import normalize_url, title_key
        self._norm, self._tk = normalize_url, title_key
        prev_attached = prev_attached or set()
        self.by_id: dict[str, dict] = {}
        self.cve: dict[str, set[str]] = defaultdict(set)
        self.sid: dict[str, set[str]] = defaultdict(set)
        self.aiid: dict[str, set[str]] = defaultdict(set)
        self.urls: dict[str, set[str]] = defaultdict(set)
        self.titles: dict[str, list[tuple[int, str]]] = defaultdict(list)
        for e in corpus:
            sids = e.get("source_ids") or []
            if any(str(s).startswith((SOURCE_PREFIX,) + LATER_WAVE_PREFIXES) for s in sids):
                continue  # our own earlier output is not "the corpus" (idempotent reruns)
            eid = e["id"]
            self.by_id[eid] = e
            for c in e.get("cve_ids") or []:
                self.cve[c].add(eid)
            for s in sids:
                self.sid[str(s)].add(eid)
                m = re.match(r"AIID-(\d+)$", str(s))
                if m:
                    self.aiid[m.group(1)].add(eid)
            if e.get("aiid_id"):
                self.aiid[str(e["aiid_id"])].add(eid)
            for r in e.get("references") or []:
                u = normalize_url(r.get("url") or "")
                if u and (eid, u) not in prev_attached:
                    self.urls[u].add(eid)
            self.titles[title_key(e.get("title") or "")].append((e.get("year") or 0, eid))

    def candidates(self, x: dict) -> dict[str, dict]:
        """Every corpus row sharing a KEY with the record: {INC id: {basis: [...], urls: [...]}}.
        Evidence for a human decision, never a decision."""
        from merge_and_dedupe import is_aggregate_url
        c: dict[str, dict] = {}

        def add(eids, basis, extra=None):
            for eid in eids:
                slot = c.setdefault(eid, {"basis": set(), "urls": set()})
                slot["basis"].add(basis)
                if extra:
                    slot["urls"].add(extra)
        for cv in x.get("cve") or []:
            add(self.cve.get(cv, ()), "cve")
        ext = x.get("external_ids") or {}
        if ext.get("aiid"):
            add(self.aiid.get(str(ext["aiid"]), ()), "aiid")
        if ext.get("oecd_aim"):
            add(self.sid.get("OECD-AIM-" + str(ext["oecd_aim"]), ()), "oecd")
        for s in x.get("sources") or []:
            m = _aiid_cite_number(s.get("url") or "")
            if m:
                add(self.aiid.get(m.group(1), ()), "aiid")
            u = self._norm(s.get("url") or "")
            if u and not is_aggregate_url(u):
                add(self.urls.get(u, ()), "url", u)
        year = int(str(x["date"])[:4])
        for y, eid in self.titles.get(self._tk(x["title"]), ()):
            if abs((y or 0) - year) <= 1:
                add([eid], "title")
        return {k: {"basis": sorted(c[k]["basis"]), "urls": sorted(c[k]["urls"])} for k in sorted(c)}


# ----------------------------------------------------------------------------
# Build
# ----------------------------------------------------------------------------
def load_suppress_keys(path: Path = ISSUE88_FILE) -> set[str]:
    return set(json.loads(path.read_text(encoding="utf-8")).get("exclude_suppress_source_ids") or [])


def cve_owners(rows: list[dict]) -> dict[str, str]:
    """{CVE id: incident_id that carries it as cve_ids}. A CVE cited by several snapshot records is
    carried by ONE row: the one whose title names it, else the earliest-dated (then lowest id), so the
    merger's CVE key can never fold two distinct events of this source into one row."""
    by_cve: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        for c in r.get("cve") or []:
            by_cve[c].append(r)
    out = {}
    for c, rs in by_cve.items():
        named = [r for r in rs if c in r["title"]]
        pool = named if len(named) == 1 else rs
        out[c] = sorted(pool, key=lambda r: (r["date"], r["incident_id"]))[0]["incident_id"]
    return out


def build(rows: list[dict], corpus: list[dict], prev_attached: set[tuple[str, str]] | None = None,
          suppress: set[str] | None = None, strict_tables: bool = True) -> tuple[list[dict], dict, dict, dict]:
    """-> (new rows, attach payload, stats, review). ``strict_tables`` (always True for a real run; tests
    that feed a sample of the records turn it off) requires every review table to name only records of
    the snapshot being built."""
    from merge_and_dedupe import normalize_url
    suppress = load_suppress_keys() if suppress is None else suppress
    matcher = CorpusMatcher(corpus, prev_attached)
    owners = cve_owners(rows)
    ids = {r["incident_id"] for r in rows}
    for name, table in (("EXCLUDED", EXCLUDED), ("REVIEWED_NEW", REVIEWED_NEW), ("REVIEWED_MATCHES", REVIEWED_MATCHES),
                        ("REPORT_LEVEL_MULTI", REPORT_LEVEL_MULTI)):
        gone = sorted(set(table) - ids) if strict_tables else []
        if gone:
            raise SwarmproofError(f"[FATAL] {name} names records absent from the snapshot: {gone[:5]}; the snapshot "
                                  "changed under the review, re-review before re-running.")
    overlap = [s for s in ids if sum(s in t for t in (EXCLUDED, REVIEWED_NEW, REVIEWED_MATCHES, REPORT_LEVEL_MULTI)) > 1]
    if overlap:
        raise SwarmproofError(f"[FATAL] records decided twice: {sorted(overlap)[:5]}")
    new_rows: list[dict] = []
    attachments: list[dict] = []
    review = {"matches": [], "new": [], "excluded": [], "new_with_key_candidates": [],
              "cve_not_carried": [], "suppressed_by_issue88": [], "issue88_overlap": [],
              "unreviewed_candidates": []}
    stats = Counter()
    for x in rows:
        slug = x["incident_id"]
        cands = matcher.candidates(x)
        upstream_hit = sorted(set(x.get("cve") or []) & suppress)
        if upstream_hit and slug not in EXCLUDED:
            # data/issue88_remediation.json exclude_suppress_source_ids drops a record carrying one of
            # these keys BEFORE dedupe. Reported per record, never silent; the list is not changed here (D207).
            review["issue88_overlap"].append({"id": slug, "upstream_cves_in_suppress_list": upstream_hit})
        if slug in EXCLUDED:
            review["excluded"].append({"id": slug, "reason": EXCLUDED[slug]})
            stats["excluded"] += 1
            continue
        targets: list[tuple[str, str, str]] = []  # (inc id, level, confidence)
        if slug in REVIEWED_MATCHES:
            t, level, conf = REVIEWED_MATCHES[slug]
            targets = [(t, level, conf)]
        elif slug in REPORT_LEVEL_MULTI:
            targets = [(t, "report", "certain") for t in REPORT_LEVEL_MULTI[slug]]
        elif cands and slug not in REVIEWED_NEW:
            review["unreviewed_candidates"].append({"id": slug, "candidates": cands})
            continue
        if targets:
            for t, level, conf in targets:
                if t not in matcher.by_id:
                    raise SwarmproofError(f"[FATAL] reviewed match {slug} -> {t}: that INC id is not in the corpus; "
                                          "re-review the match tables (the corpus changed under them).")
                target = matcher.by_id[t]
                have = {normalize_url(r.get("url") or "") for r in target.get("references") or []
                        if (t, normalize_url(r.get("url") or "")) not in (prev_attached or set())}
                refs = [page_ref(slug)]
                for r in source_refs(x):
                    nu = normalize_url(r["url"])
                    if nu and nu not in have and not _aiid_cite_number(r["url"]):
                        have.add(nu)
                        refs.append(r)
                # exactly-one-row resolution: ids the merger can use to find the surviving row
                sids = [s for s in target.get("source_ids") or [] if len(matcher.sid.get(str(s), ())) == 1][:6]
                if not sids:
                    raise SwarmproofError(f"[FATAL] {t} has no source id unique to it; cannot attach {slug}")
                basis = cands.get(t, {}).get("basis") or ["reviewed"]
                attachments.append({"from": SOURCE_PREFIX + slug,
                                    "target": {"inc_id": t, "source_ids": sids},
                                    "level": level, "basis": basis, "references": refs})
            review["matches"].append({
                "id": slug, "targets": [t for t, _, _ in targets], "level": targets[0][1],
                "confidence": targets[0][2],
                "basis": {t: cands.get(t, {}).get("basis") or ["reviewed"] for t, _, _ in targets},
                "alternates": list(ALTERNATES.get(slug, ())),
                "other_key_candidates": sorted(set(cands) - {t for t, _, _ in targets})})
            for o in review["issue88_overlap"]:
                if o["id"] == slug:
                    o["outcome"] = ("attached to " + ", ".join(t for t, _, _ in targets)
                                    + ": no row of this source is emitted, nothing for the suppress list to drop")
            stats["attached_records"] += 1
            stats["attachments"] += len(targets)
            stats[f"attached_{targets[0][1]}"] += 1
            continue
        # NEW row. CVE ids this row may carry: owned by this record and held by no corpus row.
        carried, cites_only = [], []
        for c in x.get("cve") or []:
            if owners.get(c) == slug and not matcher.cve.get(c):
                carried.append(c)
            else:
                cites_only.append(c)
        if cites_only:
            review["cve_not_carried"].append({
                "id": slug, "cve": cites_only,
                "reason": [("held by corpus row " + ",".join(sorted(matcher.cve[c]))) if matcher.cve.get(c)
                           else ("carried by " + owners[c]) for c in cites_only]})
        row = to_row(x, sorted(carried), sorted(cites_only))
        hit = sorted(({row["source_id"]} | set(row.get("cve_ids") or [])) & suppress)
        if hit:
            review["suppressed_by_issue88"].append({"id": slug, "source_id": row["source_id"], "keys": hit})
        for o in review["issue88_overlap"]:
            if o["id"] == slug:
                o["outcome"] = ("DROPPED by the build: the row carries " + ", ".join(hit)) if hit else (
                    "SURVIVES: the suppressed CVE is not carried as cve_ids by this row (carried by another record "
                    "of the source, or held by a corpus row), so the build's key test does not match it")
        if cands:
            review["new_with_key_candidates"].append({"id": slug, "reason": REVIEWED_NEW[slug],
                                                      "candidates": cands})
        new_rows.append(row)
        review["new"].append(slug)
        stats["new"] += 1
    if review["unreviewed_candidates"]:
        raise SwarmproofError(
            f"[FATAL] {len(review['unreviewed_candidates'])} record(s) share a CVE / AIID / OECD id / source URL / "
            "title with a corpus row but are in none of REVIEWED_MATCHES, REPORT_LEVEL_MULTI, REVIEWED_NEW or "
            "EXCLUDED; decide each by reading both rows: "
            + ", ".join(f"{u['id']} -> {sorted(u['candidates'])[:3]}" for u in review["unreviewed_candidates"][:8]))
    # URLs a new row shares with the corpus (judged a different event) or with another new row (the
    # source's own report-level split): the merger must not URL-fold them.
    cnt: Counter = Counter()
    for r in new_rows:
        for u in {normalize_url(q["url"]) for q in r["references"]}:
            if u:
                cnt[u] += 1
    held = set(matcher.urls)
    fold_exempt = sorted(u for u, n in cnt.items() if n >= 2 or u in held)
    shared_cve = Counter(c for r in new_rows for c in r.get("cve_ids") or [])
    if any(n > 1 for n in shared_cve.values()):
        raise SwarmproofError("[FATAL] two emitted rows carry the same CVE id; the merger would fold them")
    attach = {"version": 1, "source": SOURCE_SLUG, "attachments": attachments, "fold_exempt_urls": fold_exempt}
    stats.update({"records": len(rows), "fold_exempt_urls": len(fold_exempt),
                  "new_suppressed_by_issue88": len(review["suppressed_by_issue88"]),
                  "records_with_upstream_cve_in_issue88_suppress_list": len(review["issue88_overlap"])})
    return new_rows, attach, dict(stats), review


# ----------------------------------------------------------------------------
# Measurements on the RAW bytes (taken at strip time, carried forward)
# ----------------------------------------------------------------------------
def longest_common_run(a: str, b: str) -> int:
    wa, wb = re.findall(r"[a-z0-9]+", a.lower()), re.findall(r"[a-z0-9]+", b.lower())
    best, prev = 0, [0] * (len(wb) + 1)
    for i in range(1, len(wa) + 1):
        cur = [0] * (len(wb) + 1)
        for j in range(1, len(wb) + 1):
            if wa[i - 1] == wb[j - 1]:
                cur[j] = prev[j - 1] + 1
                best = max(best, cur[j])
        prev = cur
    return best


def _flat(v) -> str:
    return " ".join(_flat(i) for i in v) if isinstance(v, list) else (_flat(list(v.values())) if isinstance(v, dict) else str(v))


def excluded_field_measurements(raw_rows: list[dict], out_rows: list[dict]) -> dict:
    """Per excluded narrative field: the longest verbatim word run between it and the row's emitted
    ``description`` (proof the template copies nothing), and the field's population. RAW rows only."""
    by = {r["incident_id"]: r for r in raw_rows}
    out = {}
    for f in ("summary", "trigger", "root_cause", "contributing_factors", "detection", "recovery",
              "prevention", "severity_rationale", "timeline"):
        runs = [longest_common_run(r["description"], _flat(by[r["source_id"][len(SOURCE_PREFIX):]].get(f, ""))) for r in out_rows]
        out[f] = {"populated_records": sum(1 for r in raw_rows if r.get(f)),
                  "emitted_description_vs_field_max_run": max(runs) if runs else 0}
    runs = [longest_common_run(r["title"], by[r["source_id"][len(SOURCE_PREFIX):]].get("summary", "")) for r in out_rows]
    out["emitted_title_vs_summary"] = {"max_run": max(runs) if runs else 0,
                                       "note": "the title is the curator's own headline, kept"}
    return out


# ----------------------------------------------------------------------------
# main
# ----------------------------------------------------------------------------
def _load_pin() -> dict:
    return json.loads(PROVENANCE_FILE.read_text(encoding="utf-8")) if PROVENANCE_FILE.exists() else {}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fetch", action="store_true",
                    help="NETWORK: fetch the pinned release through ingest/common.py into --save-raw (outside the repo)")
    ap.add_argument("--save-raw", metavar="DIR", help="with --fetch: directory OUTSIDE the repo for the raw bytes")
    ap.add_argument("--from-file", metavar="PATH", default=str(SNAPSHOT_FILE),
                    help="offline rebuild from a saved snapshot (default: the pinned stripped snapshot)")
    ap.add_argument("--corpus", metavar="PATH", default=str(CORPUS_FILE),
                    help="corpus to dedupe against (default data/incidents.json)")
    ap.add_argument("--record-pin", metavar="FETCHED_UTC",
                    help="record the RAW --from-file bytes as the new pin with this fetch time "
                         "(YYYY-MM-DDTHH:MM:SSZ, from the response Date header); offline; needs --release-json")
    ap.add_argument("--release-json", metavar="PATH", help="the release.json written by --fetch (for --record-pin)")
    ap.add_argument("--tree-json", metavar="PATH", help="the tree.json written by --fetch (for --record-pin)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    if args.fetch:
        if not args.save_raw:
            raise SwarmproofError("[FATAL] --fetch needs --save-raw DIR (the raw bytes are never written into the repository)")
        out = Path(args.save_raw).resolve()
        if ROOT in out.parents or out == ROOT:
            raise SwarmproofError(f"[FATAL] --save-raw {out} is inside the repository; the raw download is never committed")
        out.mkdir(parents=True, exist_ok=True)
        try:
            rel, raw, dates = fetch_release_and_bytes(out)
        except BaseException:  # noqa: BLE001 - leave a readable record next to the (empty) output
            import traceback
            (out / "error.txt").write_text(traceback.format_exc(), encoding="utf-8")
            raise
        (out / "incidents.raw.json").write_bytes(raw)
        (out / "dates.json").write_text(json.dumps(dates, indent=1) + "\n", encoding="utf-8")
        print(f"ok: {len(raw)} bytes sha256 {hashlib.sha256(raw).hexdigest()} dates {dates}")
        return 0

    prev = _load_pin()
    pin = dict(prev.get("snapshot") or {})
    body = Path(args.from_file).read_bytes()
    digest = hashlib.sha256(body).hexdigest()
    try:
        obj = json.loads(body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as e:
        raise SwarmproofError(f"[FATAL] snapshot is not JSON: {e}")
    is_raw = bool(dropped_keys_present(obj))
    release_meta = prev.get("release")
    fetched = pin.get("fetched_utc")
    if args.record_pin:
        if not is_raw:
            raise SwarmproofError("[FATAL] --record-pin needs the RAW download (it records the raw sha256).")
        if not args.release_json:
            raise SwarmproofError("[FATAL] --record-pin needs --release-json (the digest GitHub reports for the asset).")
        rel = json.loads(Path(args.release_json).read_text(encoding="utf-8"))
        asset = next(a for a in rel["assets"] if a["name"] == ASSET_NAME)
        sums = next((a for a in rel["assets"] if a["name"] == "SHA256SUMS"), {})
        if asset.get("digest") != "sha256:" + digest or asset.get("size") != len(body):
            raise SwarmproofError("[FATAL] the raw file does not match the release asset digest/size in --release-json")
        release_meta = {"tag": rel["tag_name"], "name": rel.get("name"), "html_url": rel.get("html_url"),
                        "published_at": rel.get("published_at"), "target_commitish": rel.get("target_commitish"),
                        "asset": ASSET_NAME, "asset_digest": asset["digest"], "asset_size": asset["size"],
                        "sha256sums_asset_digest": sums.get("digest"),
                        "sha256sums_note": "SHA256SUMS is a release asset under github.com/.../releases/download/, "
                                           "which github.com/robots.txt disallows for the generic User-agent "
                                           "(`Disallow: /*/*/download/*`); it was not fetched. Verification is against "
                                           "the digest GitHub reports for the asset, which the gate-d198 reading of "
                                           "SHA256SUMS (line 8b7f6b9a...) agrees with."}
        if args.tree_json:
            tree = json.loads(Path(args.tree_json).read_text(encoding="utf-8"))
            release_meta["tagged_tree_sha"] = tree.get("sha")
            release_meta["tagged_tree_truncated"] = tree.get("truncated")
        fetched = args.record_pin
    elif is_raw:
        if pin.get("raw_sha256") != digest:
            raise SwarmproofError(f"[FATAL] {args.from_file} is a raw download whose sha256 does not match the pinned "
                                  f"raw_sha256 in {PROVENANCE_FILE.name}; re-pin with --fetch, never silently.")
    elif pin.get("sha256") != digest:
        raise SwarmproofError(f"[FATAL] {args.from_file} sha256 does not match the pin in {PROVENANCE_FILE.name}; "
                              "re-pin with --fetch (a deliberate, reviewed refresh), never silently.")
    sbytes = stripped_bytes(obj) if is_raw else body
    sdigest = hashlib.sha256(sbytes).hexdigest()
    if is_raw and not args.record_pin and pin.get("sha256") != sdigest:
        raise SwarmproofError("[FATAL] stripping the raw download did not reproduce the pinned stripped sha256")
    head, rows = parse_snapshot(sbytes)
    raw_rows = parse_snapshot(body)[1] if is_raw else None

    corpus = json.loads(Path(args.corpus).read_text(encoding="utf-8"))["incidents"]
    prev_attached = set()
    if ATTACH_FILE.exists():
        from merge_and_dedupe import normalize_url
        for a in json.loads(ATTACH_FILE.read_text(encoding="utf-8")).get("attachments", []):
            for r in a["references"]:
                prev_attached.add((a["target"]["inc_id"], normalize_url(r["url"])))
    new_rows, attach, stats, review = build(rows, corpus, prev_attached, strict_tables=STRICT_TABLES)
    if is_raw:
        measure = excluded_field_measurements(raw_rows, new_rows)
    else:
        measure = prev.get("excluded_field_measurements")
        if not measure:
            raise SwarmproofError("[FATAL] no prior excluded_field_measurements to carry forward")
    print(json.dumps(stats, indent=2))
    if args.dry_run:
        return 0
    if not new_rows:
        print("[error] 0 new rows -- refusing to overwrite committed output", flush=True)
        return 1
    if args.record_pin:
        SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
        SNAPSHOT_FILE.write_bytes(sbytes)
    OUT_FILE.write_text(json.dumps(new_rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    ATTACH_FILE.write_text(json.dumps(attach, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    PROVENANCE_FILE.write_text(json.dumps({
        "source": f"https://github.com/{REPO}",
        "release": release_meta,
        "snapshot": {
            "url": RAW_URL,
            "copy": f"export/incidents.json at tag {TAG}, verified equal to the release asset (not `main`, which "
                    "differs in one record while generated_at is unchanged: pin by sha256)",
            "fetched_utc": fetched,
            "generated_at": head.get("generated_at"),
            "records": len(rows),
            "raw_sha256": digest if is_raw else pin.get("raw_sha256"),
            "raw_bytes": len(body) if is_raw else pin.get("raw_bytes"),
            "file": _rel(SNAPSHOT_FILE),
            "sha256": sdigest,
            "bytes": len(sbytes),
            "stripped": True,
            "kept_fields": list(KEPT_ROW_FIELDS),
            "kept_system_fields": list(KEPT_SYSTEM_FIELDS),
            "kept_source_fields": list(KEPT_SOURCE_FIELDS),
            "dropped_fields": pin.get("dropped_fields") if not is_raw else dropped_keys_present(obj),
        },
        "license": LICENSE_STRING,
        "attribution_pending": True,
        "excluded_text_fields": list(EXCLUDED_TEXT_FIELDS),
        "excluded_label_fields": list(EXCLUDED_LABEL_FIELDS),
        "excluded_field_measurements": measure,
        "stats": stats,
        "review": review,
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {len(new_rows)} rows, {len(attach['attachments'])} attachments")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
