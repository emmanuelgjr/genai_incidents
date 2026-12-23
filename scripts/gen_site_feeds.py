"""Write docs/feed.xml (Atom) and docs/sitemap.xml for the site.

feed.xml lists the newest landmark entries by `added`, so a reader can follow
the dataset without polling a 19 MB file. sitemap.xml lists the home page and
the per-year pages. Both are Pages build artifacts, never committed.

Titles and links only: no description text, so no per-source text licence
question arises. Retracted and unverified entries are left out (entry_status).
Output depends only on the committed data (no clock), so it is reproducible.

Run: python scripts/gen_site_feeds.py
"""

from __future__ import annotations

import json
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

from entry_status import stands

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "incidents.json"
STATS = ROOT / "data" / "stats.json"
DOCS = ROOT / "docs"
SITE = "https://emmanuelgjr.github.io/genai_incidents/"
FEED_SIZE = 50


def load_rows(path: Path = SRC) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, list) else data["incidents"]


def feed_rows(rows: list[dict], size: int = FEED_SIZE) -> list[dict]:
    """The `size` most recently added landmark rows that still stand."""
    picked = [r for r in rows if stands(r) and r.get("tier") == "landmark"]
    picked.sort(key=lambda r: (r["added"], str(r["date"]), r["id"]), reverse=True)
    return picked[:size]


def build_feed(rows: list[dict]) -> str:
    picked = feed_rows(rows)
    updated = picked[0]["added"][:10] if picked else "1970-01-01"
    out = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<feed xmlns="http://www.w3.org/2005/Atom">',
        "  <title>GenAI &amp; Agentic AI Security Incidents: new landmark entries</title>",
        f"  <id>{SITE}feed.xml</id>",
        f"  <updated>{updated}T00:00:00Z</updated>",
        f'  <link rel="self" href="{SITE}feed.xml"/>',
        f'  <link href="{SITE}"/>',
        "  <author><name>GenAI Incidents dataset</name></author>",
    ]
    for r in picked:
        url = f"{SITE}#id={r['id']}"
        out += [
            "  <entry>",
            f"    <title>{escape(r['title'])}</title>",
            f"    <id>{url}</id>",
            f"    <link href={quoteattr(url)}/>",
            f"    <updated>{r['added'][:10]}T00:00:00Z</updated>",
            f"    <summary>{escape(r['id'])}, dated {escape(str(r['date']))}.</summary>",
            "  </entry>",
        ]
    out.append("</feed>")
    return "\n".join(out) + "\n"


def build_sitemap(rows: list[dict], lastmod: str) -> str:
    years = sorted({r["year"] for r in rows if stands(r)}, reverse=True)
    urls = [SITE] + [f"{SITE}incidents/{y}.html" for y in years]
    body = "\n".join(f"  <url><loc>{u}</loc><lastmod>{lastmod}</lastmod></url>" for u in urls)
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{body}\n</urlset>\n"
    )


def main() -> int:
    rows = load_rows()
    generated = json.loads(STATS.read_text(encoding="utf-8"))["generated"]
    (DOCS / "feed.xml").write_text(build_feed(rows), encoding="utf-8", newline="\n")
    (DOCS / "sitemap.xml").write_text(build_sitemap(rows, generated), encoding="utf-8", newline="\n")
    print(f"[gen-site-feeds] feed.xml ({len(feed_rows(rows))} entries), sitemap.xml")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
