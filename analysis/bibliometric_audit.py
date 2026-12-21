#!/usr/bin/env python3
"""Reproducible Europe PMC and OpenAlex bibliometric visibility audit.

Compares literature citations of headline WHO portals against specialized
vertical programme marts, programmatic APIs, and existing open WHO clients.

Zero external dependencies (Python 3.9+ stdlib only).
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import pathlib
import sys
import time
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent
OUT_DIR = ROOT / "output"
OUT_DIR.mkdir(parents=True, exist_ok=True)

USER_AGENT = "who-data-query-bibliometric-audit/0.1 (mailto:antonioflores.br@gmail.com)"

# Structured query bank covering headline portals, specialized marts,
# programmatic APIs, and existing open tools mentioned in the preprint blueprint.
QUERIES = [
    {
        "group": "Headline portals & reports",
        "label": "Global Health Observatory",
        "epmc": '"Global Health Observatory"',
        "openalex": '"Global Health Observatory"',
    },
    {
        "group": "Headline portals & reports",
        "label": "Global Tuberculosis Report / Programme",
        "epmc": '"Global Tuberculosis Report" OR "Global Tuberculosis Programme"',
        "openalex": '"Global Tuberculosis Report" OR "Global Tuberculosis Programme"',
    },
    {
        "group": "Headline portals & reports",
        "label": "World Health Statistics (WHO)",
        "epmc": '"World Health Statistics" AND ("World Health Organization" OR WHO)',
        "openalex": '"World Health Statistics"',
    },
    {
        "group": "Headline portals & reports",
        "label": "Global Health Estimates (WHO)",
        "epmc": '"Global Health Estimates" AND ("World Health Organization" OR WHO)',
        "openalex": '"Global Health Estimates"',
    },
    {
        "group": "Headline portals & reports",
        "label": "WUENIC immunization estimates",
        "epmc": '"WUENIC"',
        "openalex": '"WUENIC"',
    },
    {
        "group": "Specialized vertical marts",
        "label": "FluNet / FLUMART",
        "epmc": '"FluNet" OR "FLUMART"',
        "openalex": '"FluNet" OR "FLUMART"',
    },
    {
        "group": "Specialized vertical marts",
        "label": "WIISE immunization portal",
        "epmc": '"WIISE" AND (WHO OR immunization OR vaccine)',
        "openalex": '"WIISE" immunization',
    },
    {
        "group": "Specialized vertical marts",
        "label": "Nutrition Landscape Information System (NLIS)",
        "epmc": '"Nutrition Landscape Information System"',
        "openalex": '"Nutrition Landscape Information System"',
    },
    {
        "group": "Specialized vertical marts",
        "label": "WHO World Health Data Hub",
        "epmc": '"World Health Data Hub"',
        "openalex": '"World Health Data Hub"',
    },
    {
        "group": "Specialized vertical marts",
        "label": "WHO xMart / xMart4",
        "epmc": '"xMart" OR "xMart4"',
        "openalex": '"xMart" OR "xMart4"',
    },
    {
        "group": "Programmatic APIs",
        "label": "GHO OData API",
        "epmc": '"ghoapi" OR ("Global Health Observatory" AND "OData") OR ("GHO" AND "OData API")',
        "openalex": '"ghoapi" OR "GHO OData"',
    },
    {
        "group": "Programmatic APIs",
        "label": "WHO Global TB CSV API (extranet.who.int/tme)",
        "epmc": '"extranet.who.int/tme" OR ("generateCSV.asp" AND "WHO")',
        "openalex": '"extranet.who.int/tme"',
    },
    {
        "group": "Open-source WHO clients",
        "label": "rgho (R package)",
        "epmc": '"rgho"',
        "openalex": '"rgho"',
    },
    {
        "group": "Open-source WHO clients",
        "label": "getTBinR (R package)",
        "epmc": '"getTBinR"',
        "openalex": '"getTBinR"',
    },
    {
        "group": "Open-source WHO clients",
        "label": "WHO xmart4 / ghost / whoville (R packages)",
        "epmc": '"xmart4" OR "whoville"',
        "openalex": '"whoville" WHO',
    },
]


def fetch_json(url: str, timeout: int = 30) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def query_europe_pmc(query: str) -> dict:
    params = urllib.parse.urlencode(
        {"query": query, "format": "json", "pageSize": 1, "resultType": "lite"}
    )
    url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?{params}"
    data = fetch_json(url)
    return {"hit_count": int(data.get("hitCount", 0)), "url": url}


def query_europe_pmc_oa_recent(query: str, start_year: int = 2020) -> int:
    q = f"({query}) AND FIRST_PDATE:[{start_year}-01-01 TO 2026-12-31]"
    params = urllib.parse.urlencode(
        {"query": q, "format": "json", "pageSize": 1, "resultType": "lite"}
    )
    url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?{params}"
    data = fetch_json(url)
    return int(data.get("hitCount", 0))


def query_openalex(query: str) -> dict:
    params = urllib.parse.urlencode({"search": query, "per-page": 1})
    url = f"https://api.openalex.org/works?{params}"
    data = fetch_json(url)
    meta = data.get("meta", {})
    return {"hit_count": int(meta.get("count", 0)), "url": url}


def main() -> int:
    timestamp = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    rows = []

    print(f"Running WHO visibility bibliometric audit at {timestamp}...")
    for item in QUERIES:
        rec = {
            "group": item["group"],
            "label": item["label"],
            "epmc_query": item["epmc"],
            "openalex_query": item["openalex"],
            "epmc_total": None,
            "epmc_2020_2026": None,
            "openalex_total": None,
            "error": None,
        }
        try:
            ep = query_europe_pmc(item["epmc"])
            rec["epmc_total"] = ep["hit_count"]
            time.sleep(0.2)
            rec["epmc_2020_2026"] = query_europe_pmc_oa_recent(item["epmc"], 2020)
            time.sleep(0.2)
        except Exception as exc:
            rec["error"] = f"epmc: {exc}"

        try:
            oa = query_openalex(item["openalex"])
            rec["openalex_total"] = oa["hit_count"]
            time.sleep(0.2)
        except Exception as exc:
            err = f"openalex: {exc}"
            rec["error"] = f"{rec['error']}; {err}" if rec["error"] else err

        rows.append(rec)
        print(
            f"  [{item['group']}] {item['label']}: "
            f"EPMC={rec['epmc_total']} (2020-26={rec['epmc_2020_2026']}), "
            f"OpenAlex={rec['openalex_total']}"
            + (f"  ERR={rec['error']}" if rec["error"] else "")
        )

    out_json = OUT_DIR / "bibliometric_audit.json"
    out_csv = OUT_DIR / "bibliometric_audit.csv"
    out_md = OUT_DIR / "bibliometric_audit_table.md"

    payload = {
        "retrieved_utc": timestamp,
        "sources": [
            "https://www.ebi.ac.uk/europepmc/webservices/rest/search",
            "https://api.openalex.org/works",
        ],
        "note": "Exact boolean query strings preserved for full reproducibility.",
        "rows": rows,
    }
    out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    with out_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    md_lines = [
        f"# WHO Data Backplane Bibliometric Visibility Audit",
        f"",
        f"*Retrieved UTC:* `{timestamp}`  ",
        f"*Sources:* Europe PMC REST API and OpenAlex Works API  ",
        f"",
        f"| Group | Resource / Query Label | Europe PMC (all) | Europe PMC (2020–2026) | OpenAlex (all) |",
        f"| :--- | :--- | ---: | ---: | ---: |",
    ]
    for r in rows:
        md_lines.append(
            f"| {r['group']} | {r['label']} | "
            f"{r['epmc_total'] if r['epmc_total'] is not None else 'ERR'} | "
            f"{r['epmc_2020_2026'] if r['epmc_2020_2026'] is not None else 'ERR'} | "
            f"{r['openalex_total'] if r['openalex_total'] is not None else 'ERR'} |"
        )
    out_md.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(f"\nSaved:\n  {out_json}\n  {out_csv}\n  {out_md}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
