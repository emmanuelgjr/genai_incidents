# Related work: which dataset to use

Read on 25 December 2026. Other projects change, so check their [own pages](#sources). "This dataset" means `genai_incidents`. We maintain it, so weigh our view accordingly.

## Which one should I use?

| Your question | Use |
|---|---|
| What real-world harm has AI caused, with the news reports behind each case? | [AI Incident Database][aiid] (AIID) |
| What AI controversies exist, including ethics, labour, copyright and rights? | [AIAAIC][aiaaic-guide] |
| What is in the news about AI incidents and hazards, updated daily? | [OECD AI Incidents and Hazards Monitor][aim] (AIM) |
| How severe were AIID incidents, and which risk domain do they fall in? | [MIT AI Incident Tracker][mit-tracker] |
| Which AI risks should my framework or risk register cover? | [MIT AI Risk Repository][mit-repo] |
| What has been reported against specific models and AI software, including scanner results? | [AVID][avid] |
| How does an attack on an AI system work, step by step? | [MITRE ATLAS][atlas] case studies |
| How do security incidents in general break down, not only AI? | [VERIS Community Database][vcdb] (VCDB) |
| I want a small set of AI agent incidents with a published codebook. | [ai-agent-incidents][aai] |
| What does an insurer see as AI loss types and lawsuits? | [Coalition AI Loss Index][coalition] |
| I want AI vulnerability advisories and incident reports in one format, with security codes. | This dataset |

You can combine them: many of our entries carry an AIID, OECD or CVE identifier to join on.

## Comparison

| Dataset | One record is | How it gets in, and who labels it | Size | Formats | Licence |
|---|---|---|---|---|---|
| This dataset | An incident, vulnerability, report or research finding | Automated collection plus hand-added rows. Most labels come from rules or from the source | [`stats.json`](../data/stats.json) | JSON, PyPI, Hugging Face, STIX 2.1, TAXII files, MISP | [CC BY-SA 4.0, with per-source terms](SOURCE_LICENSES.md) |
| [AIID][aiid] | An incident, linked to reports | Public submissions, resolved by editors. Several taxonomies, including CSET, GMF and MIT | 1899 incidents, 7798 reports (snapshot of 21 December) | Website; weekly JSON, MongoDB and CSV snapshots | [CC BY-SA 4.0 for named collections; report text excluded][aiid-terms] |
| [AIAAIC][aiaaic-guide] | An incident or controversy | Reports are reviewed by hand. The team classifies with its own taxonomies | 2259 numbered rows | Website, Google Sheet | [CC BY-SA 4.0][aiaaic-home] |
| [OECD AIM][aim-method] | An incident or hazard, grouped from news articles | Language models filter, classify and summarise news | About 20.4 thousand | Website, with a "Download results" option | AIM page says "All rights reserved". Reuse terms not verified in this reading |
| [MIT AI Incident Tracker][mit-tracker] | An AIID incident, rated | A language-model pipeline, with spot checks. MIT says no systematic validation study is complete | 1600 incidents (page gives no date) | Interactive views. Download not verified | [CC BY 4.0][mit-home] |
| [MIT AI Risk Repository][mit-repo] | A risk taken from a published framework (not an incident) | Systematic review. MIT says one expert coded versions 1 to 4; language models with human review coded version 5 | 3400 risks from 127 documents (December 2026) | Google Sheets, Excel | [CC BY 4.0][mit-home] |
| [AVID][avid] | A report or a vulnerability | Intake and review process not verified. Records include scanner evaluations and CVE entries | 1745 report files, 40 vulnerability files | JSON in [git][avid-repo] | [MIT (repository)][avid-repo] |
| [MITRE ATLAS][atlas] | A technique; case studies show techniques in use | Curated by MITRE | 85 case studies (release 2026.12) | YAML, STIX 2.1, Excel, Navigator layers | [Apache-2.0][atlas-licence] |
| [VCDB][vcdb] | A security incident coded in VERIS | Contributors code public reports. AI-assisted coding is allowed and tagged | About 11.7 thousand validated files | VERIS JSON, Excel | [CC BY-SA 4.0][vcdb-licence] |

Sizes are not comparable: the records differ, and so does the [basis of each count](#sources).

Smaller or newer work:

| Project | What it is | Size | Formats and licence |
|---|---|---|---|
| [ai-agent-incidents][aai] | AI agent and LLM security events from primary sources, coded by the author, with blind re-codings reported. Mapped to OWASP (LLM 2025, agentic 2026) and ATLAS | 88 records, February 2023 to September 2026 | JSON, CSV, RSS; data CC BY 4.0 |
| [ai-threat-intel][ati] | Public AI security incidents mapped to ATLAS and OWASP LLM 2025 | 27 incidents, 2016 to 2025 | JSON and a command-line viewer; no licence stated |
| [OWASP GenAI exploit round-ups][owasp] | Quarterly write-ups of selected incidents, with OWASP codes. They say they are not exhaustive or an official OWASP publication | A few entries each quarter | Web pages; CC BY-SA 4.0 unless stated otherwise |
| [Coalition AI Loss Index][coalition] | An insurer's analysis of AI incidents and lawsuits | 1677 incidents, 501 lawsuits | A report to download; page says "All rights reserved". We did not read the report, so its method is not verified |

## What the others do better, and what we take

**AIID.** Each incident links to the reports behind it, and editors resolve submissions. Use it for the story and the evidence. We take its weekly snapshot: ID, title, date, organisations, links and MIT risk domain. We do not copy its report text.

**AIAAIC.** It is much wider than security. Its own guide says it is not comprehensive. We take headlines, short facts and links, not its descriptions.

**OECD AIM.** It covers daily news at a scale we do not attempt. Its titles and summaries are machine-written from news articles. We take structured facts and links, not the summaries.

**MIT AI Incident Tracker.** It rates harm severity in 13 harm categories. We carry those ratings in a separate `harm_severity` field, on AIID-linked entries only. The CC BY 4.0 declaration is on the tracker page; [we have not confirmed it for the address the ratings come from](SOURCE_LICENSES.md). We also hold rows from MIT's retired AIRI Navigator, marked stale.

**MIT AI Risk Repository.** It covers what could go wrong. Its risk-domain labels reach us only through other sources.

**AVID.** It records model evaluations, such as scanner measurements, which we do not set out to cover. The repository we read was last pushed on 26 March 2026. We take reports as facts and links.

**MITRE ATLAS.** Its techniques are assigned by MITRE, per step of an attack. Ours are mostly automatic. If technique accuracy matters, use ATLAS directly, and see our [measured agreement with it](LABEL_QUALITY.md). We take its case studies and technique list. We hold fewer case studies than release 2026.12 lists.

**VCDB.** One detailed schema (actor, action, asset, attribute) for general security incidents. We take no records from it.

We take no records from ai-agent-incidents, ai-threat-intel or Coalition. A few hand-added rows come from earlier OWASP round-ups.

## What this dataset adds

- One record format for vulnerability advisories (CVE, GitHub, OSV), incident-database entries, vendor reports and research.
- Codes from the OWASP Top 10 for LLM Applications, the OWASP Top 10 for Agentic Applications, NIST AI RMF and MITRE ATLAS, where something in an entry supports one.
- STIX 2.1, TAXII and MISP files for threat-intelligence tools. TAXII here means static files, rebuilt when the data changes.
- Retired IDs are never reissued. The data is refreshed weekly.

None of these is new on its own: ATLAS publishes STIX, and others above map to OWASP and ATLAS.

## Where it is weaker

Figures are from 25 December 2026, without retracted and unverified rows.

- **Much of it is not incidents.** About half of the entries (50%) are vulnerability disclosures. A disclosed flaw does not mean anyone was harmed. Filter on `category`.
- **Labels are mostly automatic.** For 89% of entries, the attack type was set by a rule or left at a default. Severity came from the source for 53%.
- **Accuracy on the best entries is low.** One person, the maintainer, helped by an AI tool, labelled 100 random landmark entries. The published attack type matched on 48 of 100, and severity on 35 of 99. [Method and limits](LABEL_QUALITY.md).
- **Scope precision is not yet measured.** See the [datasheet](DATASHEET.md).
- **Narrative is thin.** For many entries from AIID, AIAAIC and OECD we keep facts and a link. Read the source.
- **It is a filtered subset.** We keep security and safety cases, so it does not replace AIID, AIAAIC or AIM.
- **One maintainer, mostly English sources.** Do not read counts as rates, or growth over time as a real trend.

## Sources

All read on 25 December 2026 (2026-12-25). Counts marked "we counted" are ours, from the project's own file.

- AIID: [about][aiid]; [terms of use][aiid-terms]; [snapshots][aiid-snap] (we counted rows in `incidents.csv` and `reports.csv` of the 2026-12-21 snapshot).
- AIAAIC: [user guide][aiaaic-guide]; [how to submit][aiaaic-submit]; [repository page and licence footer][aiaaic-home]; [Google Sheet][aiaaic-sheet] (we counted distinct `AIAAIC` ID numbers on the Incidents tab; this may include entries that are not incidents).
- OECD AIM: [methodology][aim-method]; [monitor page][aim] (results count of about 20.4 thousand incidents and hazards, and the licence footer).
- MIT: [AI Incident Tracker][mit-tracker]; [AI Risk Repository][mit-repo]; [initiative home and licence][mit-home].
- AVID: [database page][avid]; [repository][avid-repo] (we counted JSON files under `reports/` and `vulnerabilities/`, leaving out `reports/review/`; licence and last push from GitHub).
- MITRE ATLAS: [atlas-data][atlas] (we counted distinct case-study IDs in `ATLAS-2026.12.yaml`); [licence][atlas-licence].
- VCDB: [repository and README][vcdb] (we counted files under `data/json/validated`); [licence][vcdb-licence].
- [ai-agent-incidents][aai]; [ai-threat-intel][ati]; [OWASP Q3 2026 round-up][owasp]; [Coalition AI Loss Index page][coalition] (the page gives no publication date).
- This dataset: [`data/incidents.json`](../data/incidents.json) (shares computed from `category` and `label_method`), [`LABEL_QUALITY.md`](LABEL_QUALITY.md), [`SOURCE_LICENSES.md`](SOURCE_LICENSES.md).

[aiid]: https://incidentdatabase.ai/about/
[aiid-terms]: https://incidentdatabase.ai/terms-of-use/
[aiid-snap]: https://incidentdatabase.ai/research/snapshots/
[aiaaic-guide]: https://www.aiaaic.org/aiaaic-repository/user-guide
[aiaaic-submit]: https://www.aiaaic.org/aiaaic-repository/submit-incidentcontroversy
[aiaaic-home]: https://www.aiaaic.org/aiaaic-repository
[aiaaic-sheet]: https://docs.google.com/spreadsheets/d/1Bn55B4xz21-_Rgdr8BBb2lt0n_4rzLGxFADMlVW0PYI/edit?usp=sharing
[aim]: https://oecd.ai/en/incidents
[aim-method]: https://oecd.ai/en/incidents-methodology
[mit-tracker]: https://airisk.mit.edu/ai-incident-tracker
[mit-repo]: https://airisk.mit.edu/risks
[mit-home]: https://airisk.mit.edu/
[avid]: https://avidml.org/database/
[avid-repo]: https://github.com/avidml/avid-db
[atlas]: https://github.com/mitre-atlas/atlas-data
[atlas-licence]: https://github.com/mitre-atlas/atlas-data/blob/main/LICENSE
[vcdb]: https://github.com/vz-risk/VCDB
[vcdb-licence]: https://github.com/vz-risk/VCDB/blob/master/LICENSE.txt
[aai]: https://github.com/basitalisandhu/ai-agent-incidents
[ati]: https://github.com/cybergemchick/ai-threat-intel
[owasp]: https://genai.owasp.org/2026/10/08/genai-and-agentic-ai-exploit-roundup-q3-2026/
[coalition]: https://www.coalitioninc.com/webinar/beyond-ai-headlines
