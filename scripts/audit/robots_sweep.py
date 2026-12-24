"""Compare the standard library's robots.txt verdict with ours (D208).

    python scripts/audit/robots_sweep.py OUT.json

Reads robots.txt, and nothing else, for each address the ingest scripts fetch.
It goes through the shared fetch helper, so requests are paced and identified.
Exits 1 if a source that was allowed is now refused.
"""
from __future__ import annotations

import json
import sys
import urllib.robotparser
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ingest import common  # noqa: E402
from ingest.robots import RobotsRules  # noqa: E402

URLS = [
    "https://capec.mitre.org/data/csv/2000.csv.zip",
    "https://raw.githubusercontent.com/mitre-atlas/atlas-data/main/dist/ATLAS.yaml",
    "https://incidentdatabase.ai/research/snapshots/",
    "https://pub-72b2b2fc36ec423189843747af98f80e.r2.dev/backup.tar.bz2",
    "https://oaipmh.arxiv.org/oai?verb=ListRecords",
    "https://api.github.com/repos/avidml/avid-db/tarball/main",
    "https://codeload.github.com/avidml/avid-db/legacy.tar.gz/refs/heads/main",
    "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json",
    "https://api.osv.dev/v1/query",
    "https://services.nvd.nist.gov/rest/json/cves/2.0?cveId=CVE-2024-0001",
    "https://raw.githubusercontent.com/CVEProject/cvelistV5/main/cves/2024/0xxx/CVE-2024-0001.json",
    "https://api.github.com/repos/CVEProject/cvelistV5/releases?per_page=30",
    "https://api.github.com/repos/CVEProject/cvelistV5/releases/assets/1",
    "https://release-assets.githubusercontent.com/github-production-release-asset/1/x",
    "https://hackingincidents.ai/incidents.json",
    "https://oecd.ai/sitemaps/incident-monitor-sitemap.xml",
    "https://oecd.ai/en/incidents/2024-01-01-0001",
    "https://docs.google.com/spreadsheets/d/x/export?format=csv",
    "https://airi-echarts-visualizations.vercel.app/api/data/incidents?src=incidents-arcola",
]


class Recorder(RobotsRules):
    """Keeps the downloaded lines, so both parsers judge the same file."""

    def parse(self, lines):
        self.lines = list(lines)
        super().parse(self.lines)


def main(out: str) -> int:
    common.RobotsRules = Recorder
    rows, newly_refused = [], []
    for url in URLS:
        rules = common._get_robots_parser(url)
        if rules is None:
            row = {"url": url, "robots": "could not be read", "allowed": common.robots_allowed(url)}
        else:
            old = urllib.robotparser.RobotFileParser()
            old.parse(rules.lines)
            row = {
                "url": url,
                "robots": f"{len(rules.lines)} lines" if rules.lines else "none published (404) or empty",
                "stdlib": old.can_fetch(common.USER_AGENT, url),
                "allowed": rules.can_fetch(common.USER_AGENT, url),
            }
            if row["stdlib"] and not row["allowed"]:
                newly_refused.append(url)
        rows.append(row)
        print(f"{urlsplit(url).netloc:48} {row['robots']:30} stdlib={row.get('stdlib', '-')} ours={row['allowed']}")
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    Path(out).write_text(json.dumps({"checked": stamp, "rows": rows}, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("newly refused:", newly_refused or "none")
    return 1 if newly_refused else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
