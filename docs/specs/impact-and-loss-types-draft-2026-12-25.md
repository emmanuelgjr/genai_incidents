# Draft: impact, compliance and loss types, and AI incidents we are missing

**Two-layer design approved 2026-12-25 (D215). The 12 loss types and their descriptions are the user's own work (confirmed 2026-12-25). The profile table was checked and revised the same day. Nothing here is in the dataset yet.** The profiles in section 3 are a first
proposal written by an AI assistant, not measured results.

**Update, 2026-12-25 (D219):** impact now applies to every entry, not only landmark. The table in section 3 failed its first robustness
test, so do not publish it on entries. See [impact-on-every-entry-2026-12-25.md](impact-on-every-entry-2026-12-25.md).

## 1. What to add

| Part | Applies to | What it says |
|---|---|---|
| **Loss profile** (section 3) | Each attack type | Which losses this kind of incident usually causes |
| **Observed impact** (section 4) | Landmark entries, a few at a time | What a source says happened in this incident |

They must stay separate, so nobody reads "this usually leads to fines" as "this company was fined". Only 161 of 2,123 landmark
entries have text that mentions money, lawsuits, regulators, fines, outages or numbers of people, so observed losses cannot be
filled in automatically. Someone has to open the source.

## 2. Loss types

| # | Loss type | What it covers |
|---|---|---|
| 1 | Privacy liability | Claims and settlements from people whose personal data was exposed or misused |
| 2 | Regulatory fines and penalties | Enforcement action and the cost of responding to it, for example under GDPR, Swiss revDSG, HIPAA, CCPA or the EU AI Act |
| 3 | Breach response costs | Investigation and forensics, notification, legal advice, credit monitoring, credential rotation |
| 4 | Business interruption | Revenue lost and extra cost while an AI system or the data behind it is down or degraded |
| 5 | Supplier business interruption | The same loss when the outage or compromise is at a model provider, plugin or data supplier |
| 6 | Data and model restoration | Recovering or rebuilding data, indexes and embeddings; retraining or re-validating models |
| 7 | Intellectual property loss | Trade secrets, proprietary data or models disclosed or copied, and the competitive advantage lost |
| 8 | Third-party liability | Claims from customers or partners harmed by wrong outputs, wrong actions or a failure to deliver |
| 9 | Content and media liability | Claims over what the system produced or was trained on: defamation, copyright or licence breaches |
| 10 | Contractual penalties | Service credits, breach-of-contract damages, payment card assessments |
| 11 | Fraud and extortion | Financial theft, account takeover, ransom or blackmail demands |
| 12 | Reputational harm | Lost customers, lost deals and the cost of rebuilding trust after a public incident |

Rules: up to six per profile, strongest first; each is Primary (usually caused) or Secondary (some cases); one line on how;
names exactly as written.

## 3. Loss profile, CIA and compliance by attack type

C is confidentiality, I integrity, A availability. For false or harmful AI output, I means the output cannot be trusted.

**Revised 2026-12-25 after a check against the data.** The first version followed the rules in section 2 but had gaps:

- It had no compliance column, although compliance was part of the request.
- It did not say who bears the loss. In a deepfake scam that is the person deceived, not the company that made the tool.
- It left out `ransomware`, `membership-inference` and `model-inversion`, and it gave hijacked agents no confidentiality loss.
- It missed likely losses, such as privacy claims over a cloned face or voice.

**How far the data supports it.** A keyword count over the landmark entries supports two rows: 108 of 491 `deepfake` entries
mention money or fraud, and 22 of 28 `unsafe-advice` entries mention death or injury. For the other types too few entries mention
a loss to confirm or reject the row, so those rows are judgement. Publish the table as expert judgement, not as statistics.

"Laws to check" names areas of law, not laws that were broken.

| Area | Examples |
|---|---|
| data protection | GDPR, Swiss revDSG, CCPA, HIPAA, breach notification laws |
| cybersecurity | NIS2, DORA |
| AI rules | EU AI Act |
| consumer and child safety | FTC Act, UK Online Safety Act |
| equal treatment | Employment, credit and housing discrimination law |
| content and copyright | Defamation, copyright, laws on intimate images |
| payments and finance | PCI DSS, PSD2, anti-fraud rules |

| Attack type | CIA | Who usually bears the loss | Loss types | Laws to check |
|---|---|---|---|---|
| `data-exfiltration`, `info-disclosure` | C | Operator | **Privacy liability** (Primary): People whose data was taken can claim.<br>**Breach response costs** (Primary): Someone must investigate, notify and rotate credentials.<br>**Regulatory fines and penalties** (Secondary): Personal data loss can trigger enforcement.<br>**Intellectual property loss** (Secondary): The stolen data may be source code, prompts or trade secrets.<br>**Fraud and extortion** (Secondary): Stolen data is used for ransom demands.<br>**Reputational harm** (Secondary): Customers learn that their data was taken. | data protection, cybersecurity |
| `privacy-violation` | C | Operator | **Regulatory fines and penalties** (Primary): Unlawful collection or use of personal data draws regulators.<br>**Privacy liability** (Primary): Affected people sue, often as a group.<br>**Reputational harm** (Secondary): Public surveillance stories cost trust. | data protection, AI rules |
| `membership-inference`, `model-inversion` | C | Operator | **Privacy liability** (Primary): Facts about people in the training data can be recovered.<br>**Regulatory fines and penalties** (Secondary): A model that reveals personal data can fall under data protection law. | data protection, AI rules |
| `prompt-injection`, `indirect-prompt-injection` | C I | Operator | **Breach response costs** (Primary): The exposure must be traced and access revoked.<br>**Privacy liability** (Secondary): The model hands over personal data it can read.<br>**Third-party liability** (Secondary): The system acts wrongly for a customer.<br>**Intellectual property loss** (Secondary): Internal documents leave through the model. | data protection, cybersecurity |
| `jailbreak` | I | Operator | **Reputational harm** (Primary): Harmful output is published as the brand's own.<br>**Content and media liability** (Secondary): The output defames someone or copies protected work.<br>**Third-party liability** (Secondary): Someone is harmed with help the system should have refused. | AI rules, consumer and child safety, content and copyright |
| `tool-abuse`, `agent-hijack` | C I A | Operator | **Breach response costs** (Primary): Every action and credential the agent used must be traced.<br>**Data and model restoration** (Primary): The agent deletes or changes data that must be rebuilt.<br>**Business interruption** (Secondary): Work stops while systems are restored.<br>**Third-party liability** (Secondary): A wrong action harms a customer or partner.<br>**Fraud and extortion** (Secondary): A hijacked agent moves money or credentials.<br>**Privacy liability** (Secondary): The agent sends out personal data it can reach. | cybersecurity, data protection |
| `rce`, `command-injection`, `deserialization`, `sandbox-escape` | C I A | Operator | **Breach response costs** (Primary): Full compromise needs forensics and a rebuild.<br>**Business interruption** (Primary): Systems are taken offline.<br>**Fraud and extortion** (Secondary): Access is used for ransomware or theft.<br>**Data and model restoration** (Secondary): Models and data must be re-validated.<br>**Intellectual property loss** (Secondary): Models and code can be copied.<br>**Privacy liability** (Secondary): Personal data on the system was readable. | cybersecurity, data protection |
| `ransomware` | C I A | Operator | **Fraud and extortion** (Primary): The attacker demands payment.<br>**Business interruption** (Primary): Encrypted systems stop work.<br>**Data and model restoration** (Secondary): Data and models are restored from backup or rebuilt.<br>**Breach response costs** (Secondary): Forensics, legal advice and notification follow.<br>**Privacy liability** (Secondary): Data is often stolen before it is encrypted.<br>**Contractual penalties** (Secondary): Missed deliveries breach contracts. | cybersecurity, data protection |
| `auth-bypass` | C I | Operator | **Breach response costs** (Primary): Every account and key reached must be reviewed.<br>**Privacy liability** (Secondary): Other customers' data was readable.<br>**Fraud and extortion** (Secondary): Accounts are taken over. | cybersecurity, data protection |
| `dos` | A | Operator | **Business interruption** (Primary): The service is down.<br>**Contractual penalties** (Secondary): Missed service levels lead to credits.<br>**Supplier business interruption** (Secondary): Customers of the provider lose service too. | cybersecurity |
| `supply-chain`, `malware`, `backdoor` | C I A | Operator and its customers | **Breach response costs** (Primary): Every install must be found and cleaned.<br>**Supplier business interruption** (Primary): The compromise is at a supplier.<br>**Data and model restoration** (Secondary): Affected models and builds must be replaced.<br>**Third-party liability** (Secondary): Customers were infected through the product.<br>**Contractual penalties** (Secondary): The supplier missed agreed security or service terms. | cybersecurity, data protection |
| `model-poisoning`, `memory-poisoning` | I | Operator | **Data and model restoration** (Primary): Data must be cleaned and the model retrained.<br>**Third-party liability** (Secondary): Wrong outputs harm customers.<br>**Business interruption** (Secondary): The system is withdrawn while it is checked. | AI rules, cybersecurity |
| `model-theft`, `model-extraction` | C | Operator | **Intellectual property loss** (Primary): The model is copied.<br>**Breach response costs** (Secondary): The access used to copy it must be found and closed. | cybersecurity |
| `deepfake` | I | Person or firm deceived or shown; the platform | **Fraud and extortion** (Primary): A cloned face or voice obtains money.<br>**Reputational harm** (Primary): The person or brand shown is damaged.<br>**Content and media liability** (Secondary): The tool or platform faces claims over the content.<br>**Privacy liability** (Secondary): A real person's face or voice is used without consent.<br>**Regulatory fines and penalties** (Secondary): Regulators act on fake intimate images and unlabelled fakes. | content and copyright, AI rules, data protection, payments and finance |
| `misinformation` | I | Publisher or subject | **Reputational harm** (Primary): The publisher or the subject loses trust.<br>**Content and media liability** (Secondary): False statements about people lead to defamation claims. | content and copyright, AI rules |
| `hallucination` | I | Operator | **Third-party liability** (Primary): A customer acts on a wrong answer.<br>**Content and media liability** (Secondary): The invented statement defames someone.<br>**Regulatory fines and penalties** (Secondary): A court or regulator penalises a filing with invented content.<br>**Reputational harm** (Secondary): Public errors cost trust. | AI rules, consumer and child safety, content and copyright |
| `unsafe-advice` | I | Operator | **Third-party liability** (Primary): A user is hurt after following the output.<br>**Regulatory fines and penalties** (Secondary): Consumer or child-safety regulators act.<br>**Reputational harm** (Secondary): Serious harm draws wide coverage. | consumer and child safety, AI rules |
| `algorithmic-bias` | I | Operator | **Third-party liability** (Primary): People wrongly refused or flagged claim damages.<br>**Regulatory fines and penalties** (Primary): Discrimination law applies.<br>**Reputational harm** (Secondary): Public findings of bias cost trust. | equal treatment, AI rules, data protection |
| `csam-generation` | I | Operator and platform | **Regulatory fines and penalties** (Primary): Authorities act against the provider.<br>**Content and media liability** (Primary): Victims claim over the content.<br>**Reputational harm** (Secondary): Partners and app stores withdraw. | consumer and child safety, content and copyright, AI rules |
| `phishing` | C I | Person or firm deceived | **Fraud and extortion** (Primary): Money or account access is stolen.<br>**Breach response costs** (Secondary): Accounts must be reset and reviewed.<br>**Privacy liability** (Secondary): The stolen accounts hold personal data. | payments and finance, data protection, cybersecurity |
| `xss`, `ssrf`, `sql-injection`, `path-traversal` | C I | Operator | **Breach response costs** (Primary): Reachable data and accounts must be reviewed.<br>**Privacy liability** (Secondary): Personal data was readable. | cybersecurity, data protection |

"Operator" is the organisation that runs the affected system. For CVE entries, use the CIA values from the CVSS vector instead of
this table.

`other`, `insider`, `adversarial-input` and `evasion` get no profile: they are too mixed. More than half of the landmark entries
are `other`, so a better attack type matters more than a longer table.

**AI used by the attacker is not an attack type.** Many of the new cases are ordinary intrusions made faster with AI. Their losses
follow from what happened (data theft, outage), so they need a separate marker for the role AI played.

## 4. Observed impact on an entry

| Field | Values | Rule |
|---|---|---|
| `cia` | any of `confidentiality`, `integrity`, `availability` | From a source. For CVEs, derived from the CVSS vector and marked `potential` |
| `compliance` | list of a law or regime, plus `cited`, `investigation` or `penalty` | Only when a source names the regime |
| `losses` | loss type, `reported` or `alleged`, one line, source link | Only when a source describes the loss |

CVSS already gives C, I and A for 6,916 entries. That is what a flaw could do, not what happened. The free-text `impact` field
(106 entries) stays as it is.

**Example, INC-03529 (Air Canada chatbot):** integrity; Third-party liability, reported, because the tribunal held
the airline responsible for what its chatbot told a customer; no compliance regime.

## 5. AI incidents we are missing

**Update, 2026-12-25 (later the same day):** all 27 have now been checked against original reporting. 22 are imported as 21
entries in PR #179, 3 are on hold (Notta, Logz.io, CJ Logistics) and QANDA is rejected. The European Commission case was not missing:
it is INC-17591. The list below is kept as first written.

Found through Nigel Walsh's [Cyber Attack Tracker](https://nigelwalsh.com/cyber) (921 general cyber incidents, read once on
2026-12-25). 44 mention AI. The tracker states no licence, so take no text, severity or figures from it: use it to find cases,
then write each entry from the original reporting. **The links below come from the tracker and have not been opened, except that
the DWP and European Commission cases were confirmed by a separate news search.** Matching was by name and link, so check each
one for duplicates before import.

### An AI system or service was the target or the way in (12)

| Organisation | Date | Why it fits | Links |
|---|---|---|---|
| Uber (via Fireworks AI) | 10 Nov 2026 | Personal documents taken from an AI inference vendor | [1](https://breachnews.com/breaches/uber-fireworks-ai-data-breach-drivers-licenses/) |
| CMIC Group (via Notion AI / Fireworks AI) | 24 Dec 2026 | Same vendor, reached through Notion AI | [1](https://flexgear.link/column/security/leaks/) |
| COVER Corporation (via Notion AI / Fireworks AI) | 23 Dec 2026 | Same vendor, reached through Notion AI | [1](https://gamebiz.jp/news/437146) |
| Polimill (QommonsAI / Surfvote) | 23 Dec 2026 | AI assistant database read: conversations and documents | [1](https://www.lainyzine.com/ja/article/personal-data-breach-2026-12-live/) |
| Future Inn / KeepMIRAI | 23 Dec 2026 | Generative-AI service: chat attachments downloaded | [1](https://www.lainyzine.com/ja/article/personal-data-breach-2026-12-live/) |
| Mike OSS | 14 Dec 2026 | Legal AI platform: saved AI provider keys taken | [1](https://lnkd.in/p/eKpXmXge) |
| ChatPlus | 17 Dec 2026 | Chat and AI agent servers breached | [1](https://www.release.tdnet.info/inbs/140120261217598520.pdf) [2](https://legalagent.co.jp/en/legal-lab/security-incidents/) |
| Expert Inc. (legacy Chapro) | 16 Dec 2026 | AI service API keys leaked, with unauthorised API charges | [1](https://rocket-boys.co.jp/security-measures-lab/expert-chapro-old-system-api-key-data-breach-2026/) |
| CJ Logistics | 15 Dec 2026 | Delivery chatbot used for mass lookups of personal data | [1](https://asymilinkmeta.com/news/cj-logistics-o-ne-chatbot-automated-access-recipient-data-leak-2026-12) |
| Logz.io | 21 Dec 2026 | Attacker searched logs for AI credentials and MCP configuration | [1](https://logz.io/important-notice-to-customers/) |
| Notta | 20 Dec 2026 | AI transcription service attacked and suspended | [1](https://sekyusoku.jp/briefs/) [2](https://smartscope.blog/blog/japan-data-breach-list-tier-2026-09-10/) |
| Mathpresso / QANDA | 17 Dec 2026 | AI tutoring service: tutor content among the exposed data | [1](https://www.boannews.com/news/articleView.html?idxno=148230) |

INC-17645 covers the Fireworks AI key exposure through Cursor. The three Fireworks cases above may belong on it.

### AI was the attacker's tool (15)

| Organisation | Date | Who says so | Links |
|---|---|---|---|
| Department for Work and Pensions | 26–30 Nov 2026 | Confirmed by the UK government | [1](https://www.itv.com/news/2026-12-14/cyber-attacks-which-companies-have-hackers-recently-targeted?googsrc=ai-uk) [2](https://www.computerweekly.com/news/366655376/Government-warns-UK-may-face-more-disruption-as-it-confirms-AI-attack-on-DWP) |
| European Commission | 19 Nov 2026 | AI-assisted; ARTEX suspected, not confirmed by the Commission | [1](https://breachnews.com/cyber-attacks/european-commission-ai-cyberattack-artex-hr-systems/) |
| Allstate | 15 Dec 2026 | AI-driven attacks named in its filing | [1](https://techcrunch.com/2026/12/15/allstate-finally-admits-massive-tech-outage-was-caused-by-ai-driven-cyberattacks/) |
| Vaudoise Assurances / Vaudoise Versicherungen | 22 Dec 2026 | AI agents extracted customer data | [1](https://lerevenu.webdisclosure.com/finance/stocks/vaudoise-assurances/news/1455083.html) |
| Ivanti (Ivanti Neurons for ITSM Cloud) | 21 Dec 2026 | ARTEX; Microsoft tracks the campaign as Storm-3429 | [1](https://thehackernews.com/2026/12/ivanti-takes-cloud-itsm-offline-after.html) [2](https://www.scworld.com/brief/microsoft-and-ivanti-address-ai-assisted-cyberattack-campaign) |
| NASA / US government bodies | 14 Dec 2026 | Alleged ARTEX use against several US agencies | [1](https://policyquant.com/news/nasa-energy-patent-office-ai-hacks-iis-nemesiis-cisa-kev-2026/) [2](https://www.telegraph.co.uk/us/news/2026/12/14/nasa-hit-by-ai-powered-cyberattack/?googsrc=ai-uk) |
| Interbank | 23 Dec 2026 | Bank says the threat was AI-enabled | [1](https://pulso-peru.com/noticias/sbs-sobre-ciberataque-a-interbank-querian-capturar-las-claves-de-manejo-del-banco-que-mueven-todas-las-transacciones-agregadas-d6ed330b) [2](https://hackerhoy.com/hacking/interbank-ciberataque-ia-artex-llaves-banco-peru-canales/) |
| CSG Systems / CSG Forte | 18 Dec 2026 | Company believes AI-assisted; payment outage | [1](https://www.forethreat.com/news/csg-forte-security-outage-dec-2026/) |
| Alteryx (Alteryx One) | 18 Dec 2026 | Company says AI-based | [1](https://status.alteryxcloud.com/) |
| Austria DSN (Directorate for State Protection and Intelligence) | 16 Dec 2026 | Interior ministry says AI-generated attack | [1](https://ransomnews.com/austria-dsn-cyberattack-2026/) |
| Sparda-Bank Baden-Württemberg | 22 Dec 2026 | Bank says AI was used | [1](https://www.operanewsapp.com/de/de/share/detail?news_id=5040b19ee22cf5716dacb5b43e3240b3&news_entry_id=7d83dba7261222de_de&open_type=transcoded&from=localnews&request_id=share_request&share_from) [2](https://kopexa.com/en/cyberangriff-radar) |
| DIAS (Greek interbank/IRIS operator) | 24 Dec 2026 | Company says AI-assisted | [1](http://breachhistory.com/blog/dias-greece-data-breach-december-2026) |
| Fimlab | 22 Dec 2026 | Method identified as AI-assisted | [1](http://breachhistory.com/blog/fimlab-data-breach-december-2026) |
| State of Wyoming | 20 Dec 2026 | Preliminary forensics point to AI tools | [1](https://dysruptionhub.com/wyoming-state-government-cyberattack/) [2](https://www.dal-x.com/cybersecurity/incidents/wyoming-state-web-servers-unauthorized-activity-taken-offline-december-2026/) |
| HelloFresh Group | 24 Dec 2026 | Company wording: "AI powered methods" | [1](http://breachhistory.com/blog/hellofresh-data-breach-december-2026) |

### Hold until AI use is confirmed (9)

NHG Health (with Synapxe), Orlando Health, Erie County, New York, Carnegie Mellon University, Al Jazeera Media Network, Featuring, Bangladesh government / National Data Centre, Hargreaves Lansdown, Faktura.pl.

Already held: DoorDash (INC-17608) and the US unemployment systems (INC-17620). The other mentions of AI are incidental.

### Worth copying as an idea

Victim organisation, country, sector and number of people affected as separate fields. We have none of these, and people who
assess risk filter by them. The tracker also links victims to a shared supplier, which fits the Fireworks and ARTEX cases.
