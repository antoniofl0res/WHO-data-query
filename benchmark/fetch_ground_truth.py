#!/usr/bin/env python3
"""Fetch anchored WHO ground truth snapshots for S01-S06 and H01-H30.

Saves raw WHO API payloads locally in gitignored `benchmark/_snapshots/`
and writes `benchmark/manifest_sha256.json` (NO raw WHO tables committed).

Zero external dependencies (Python 3.9+ stdlib only).
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import io
import json
import pathlib
import sys
import urllib.parse
import urllib.request
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent
SNAP_DIR = ROOT / "_snapshots"
SNAP_DIR.mkdir(parents=True, exist_ok=True)

USER_AGENT = "who-data-query-benchmark/0.1"
GHO_BASE = "https://ghoapi.azureedge.net/api/"
XMART_BASE = "https://xmart-api-public.who.int/"
TB_BASE = "https://extranet.who.int/tme/generateCSV.asp?ds="
WHDH_URLS = {
    "table": "https://srhdpeuwpubsa.blob.core.windows.net/whdh/COVID/WHO-COVID-19-global-table-data.csv",
    "daily": "https://srhdpeuwpubsa.blob.core.windows.net/whdh/COVID/WHO-COVID-19-global-data.csv",
    "vaccination": "https://srhdpeuwpubsa.blob.core.windows.net/whdh/COVID/vaccination-data.csv",
}

_CACHE: dict[str, Any] = {}


def fetch_bytes(url: str, timeout: int = 60) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def fetch_json(url: str, timeout: int = 60) -> dict[str, Any]:
    return json.loads(fetch_bytes(url, timeout=timeout).decode("utf-8"))


def fetch_gho_all(url: str, max_rows: int = 20000) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    next_url: str | None = url
    while next_url and len(rows) < max_rows:
        data = fetch_json(next_url)
        rows.extend(data.get("value", []))
        next_url = data.get("@odata.nextLink")
    return rows[:max_rows]


def get_refmart_countries() -> dict[str, dict[str, str]]:
    if "refmart" not in _CACHE:
        params = urllib.parse.urlencode(
            {
                "$select": "CODE_ISO_3,CODE_ISO_2,GEO_M49_CODE,NAME_SHORT_EN,GRP_WHO_REGION"
            }
        )
        rows = fetch_json(f"{XMART_BASE}REFMART/REF_COUNTRY?{params}")["value"]
        _CACHE["refmart"] = {r["CODE_ISO_3"]: r for r in rows if r.get("CODE_ISO_3")}
    return _CACHE["refmart"]


def get_tb_csv(dataset: str) -> list[dict[str, str]]:
    key = f"tb:{dataset}"
    if key not in _CACHE:
        raw = fetch_bytes(f"{TB_BASE}{dataset}", timeout=90).decode("utf-8-sig")
        _CACHE[key] = list(csv.DictReader(io.StringIO(raw)))
    return _CACHE[key]


def get_whdh_csv(feed: str) -> list[dict[str, str]]:
    key = f"whdh:{feed}"
    if key not in _CACHE:
        raw = fetch_bytes(WHDH_URLS[feed], timeout=120).decode("utf-8-sig")
        _CACHE[key] = list(csv.DictReader(io.StringIO(raw)))
    return _CACHE[key]


def fetch_gho_spec(spec: dict[str, Any]) -> dict[str, Any]:
    ind = spec["indicator"]
    filters: list[str] = []
    if spec.get("countries"):
        c_list = ",".join(f"'{c}'" for c in spec["countries"])
        filters.append(f"SpatialDim in ({c_list})")
    if spec.get("region"):
        filters.append(f"ParentLocationCode eq '{spec['region']}'")
    if spec.get("spatial_dim_type"):
        filters.append(f"SpatialDimType eq '{spec['spatial_dim_type']}'")
    if spec.get("sex") and spec["sex"] not in ("AUTO", "ALL"):
        filters.append(f"Dim1 eq '{spec['sex']}'")
    if spec.get("dim1_filter"):
        d_list = ",".join(f"'{d}'" for d in spec["dim1_filter"])
        filters.append(f"Dim1 in ({d_list})")
    if spec.get("start_year") is not None:
        filters.append(f"TimeDim ge {spec['start_year']}")
    if spec.get("end_year") is not None:
        filters.append(f"TimeDim le {spec['end_year']}")
    if spec.get("year") is not None:
        filters.append(f"TimeDim eq {spec['year']}")

    params: dict[str, str] = {
        "$select": (
            "SpatialDim,SpatialDimType,ParentLocationCode,TimeDim,"
            "Dim1,Dim2,Dim3,NumericValue,Low,High,Value,Comments,Date"
        ),
        "$orderby": "TimeDim desc",
    }
    if filters:
        params["$filter"] = " and ".join(filters)
    url = f"{GHO_BASE}{ind}?{urllib.parse.urlencode(params)}"
    rows = fetch_gho_all(url)

    if spec.get("latest_only") and rows:
        max_year = max(r["TimeDim"] for r in rows if r.get("TimeDim") is not None)
        rows = [r for r in rows if r.get("TimeDim") == max_year]
    if spec.get("latest_per_country") and rows:
        latest: dict[str, int] = {}
        for r in rows:
            sp = r.get("SpatialDim", "")
            yr = r.get("TimeDim")
            if sp and yr is not None and yr > latest.get(sp, -1):
                latest[sp] = yr
        rows = [r for r in rows if r.get("TimeDim") == latest.get(r.get("SpatialDim", ""))]

    return {"endpoint": url, "rows": rows}


def dedup_max_revision(
    rows: list[dict[str, Any]], key_cols: list[str], max_col: str
) -> list[dict[str, Any]]:
    best: dict[tuple, dict[str, Any]] = {}
    for r in rows:
        k = tuple(r.get(c) for c in key_cols)
        val = r.get(max_col)
        if k not in best or (val is not None and (best[k].get(max_col) is None or val > best[k][max_col])):
            best[k] = r
    return list(best.values())


def fetch_xmart(mart: str, table: str, flt: str | None = None, select: list[str] | None = None, orderby: str | None = None, top: int = 200) -> dict[str, Any]:
    params: dict[str, str] = {"$top": str(top)}
    if flt:
        params["$filter"] = flt
    if select:
        params["$select"] = ",".join(select)
    if orderby:
        params["$orderby"] = orderby
    url = f"{XMART_BASE}{mart}/{table}?{urllib.parse.urlencode(params)}"
    rows = fetch_json(url).get("value", [])
    return {"endpoint": url, "rows": rows}


def fetch_tb_rows(dataset: str, countries: list[str] | None = None, start_year: int | None = None, cols: list[str] | None = None) -> dict[str, Any]:
    data = get_tb_csv(dataset)
    out = []
    cset = set(countries or [])
    for r in data:
        if cset and r.get("iso3") not in cset:
            continue
        if start_year is not None:
            try:
                if int(r.get("year", "0")) < start_year:
                    continue
            except ValueError:
                continue
        out.append({c: r.get(c) for c in cols} if cols else r)
    return {"endpoint": f"{TB_BASE}{dataset}", "rows": out}


def fetch_query(q: dict[str, Any]) -> dict[str, Any]:
    bp = q["backplane"]
    spec = q["source_spec"]
    ref = get_refmart_countries()

    if bp == "gho":
        return fetch_gho_spec(spec)

    if bp == "tb_extranet_fallback":
        # Check GHO first to document the missing-country omission
        gho_ind = spec["primary_gho_indicator"]
        c_list = ",".join(f"'{c}'" for c in spec["countries"])
        gho_url = f"{GHO_BASE}{gho_ind}?" + urllib.parse.urlencode(
            {"$filter": f"SpatialDim in ({c_list})"}
        )
        gho_rows = fetch_gho_all(gho_url)
        tb = fetch_tb_rows(spec["fallback_tb_dataset"], spec["countries"], spec.get("start_year"), spec.get("cols"))
        return {
            "endpoint": tb["endpoint"],
            "gho_primary_endpoint": gho_url,
            "gho_primary_row_count": len(gho_rows),
            "rows": tb["rows"],
        }

    if bp == "xmart_wiise":
        res = fetch_xmart(spec["mart"], spec["table"], spec.get("filter"), spec.get("select"), top=200)
        raw_count = len(res["rows"])
        deduped = dedup_max_revision(res["rows"], spec["dedup_key"], spec["dedup_max_col"])
        return {
            "endpoint": res["endpoint"],
            "raw_row_count": raw_count,
            "rows": deduped,
        }

    if bp == "xmart_data":
        return fetch_xmart(spec["mart"], spec["table"], spec.get("filter"), spec.get("select"), top=200)

    if bp == "xmart_data_multi":
        sub_results = {}
        endpoints = {}
        total_rows = 0
        for sq in spec["queries"]:
            r = fetch_xmart(spec["mart"], sq["table"], sq.get("filter"), orderby=sq.get("orderby"), top=sq.get("top", 50))
            sub_results[sq["key"]] = r["rows"]
            endpoints[sq["key"]] = r["endpoint"]
            total_rows += len(r["rows"])
        return {"endpoint": endpoints, "rows": sub_results, "row_count_override": total_rows}

    if bp == "xmart_generic":
        return fetch_xmart(spec["mart"], spec["table"], spec.get("filter"), top=spec.get("top", 100))

    if bp == "tb_extranet":
        return fetch_tb_rows(spec["dataset"], spec.get("countries"), spec.get("start_year"), spec.get("cols"))

    if bp == "tb_dictionary":
        data = get_tb_csv("dictionary")
        vset = set(spec["variables"])
        rows = [r for r in data if r.get("variable_name") in vset]
        return {"endpoint": f"{TB_BASE}dictionary", "rows": rows}

    if bp == "whdh_covid":
        feed = spec["feed"]
        data = get_whdh_csv(feed)
        iso3s = spec["countries"]
        cols = spec.get("cols")
        if feed == "table":
            names = {ref[c]["NAME_SHORT_EN"] for c in iso3s if c in ref}
            rows = [r for r in data if r.get("Name") in names]
        elif feed == "vaccination":
            cset = set(iso3s)
            rows = [r for r in data if r.get("ISO3") in cset]
        else:
            iso2s = {ref[c]["CODE_ISO_2"] for c in iso3s if c in ref}
            rows = [r for r in data if r.get("Country_code") in iso2s]
        if cols:
            rows = [{c: r.get(c) for c in cols} for r in rows]
        return {"endpoint": WHDH_URLS[feed], "rows": rows}

    if bp == "whdh_covid_peak":
        data = get_whdh_csv("daily")
        metric = spec["metric"]
        archive_max_date = max((r.get("Date_reported", "") for r in data), default="")
        peaks = []
        for iso3 in spec["countries"]:
            iso2 = ref[iso3]["CODE_ISO_2"]
            crows = [r for r in data if r.get("Country_code") == iso2]
            peak_row = max(
                crows,
                key=lambda r: float(r[metric]) if r.get(metric) not in (None, "") else -1.0,
                default=None,
            )
            if peak_row:
                peaks.append(
                    {
                        "iso3": iso3,
                        "iso2": iso2,
                        "country": peak_row.get("Country"),
                        "metric": metric,
                        "peak_value": peak_row.get(metric),
                        "date_reported": peak_row.get("Date_reported"),
                        "archive_max_date": archive_max_date,
                    }
                )
        return {"endpoint": WHDH_URLS["daily"], "rows": peaks, "archive_max_date": archive_max_date}

    if bp == "multi_backplane":
        parts = {}
        endpoints = {}
        total = 0
        for p in spec["parts"]:
            if p["type"] == "gho":
                r = fetch_gho_spec(p)
            elif p["type"] == "tb":
                r = fetch_tb_rows(p["dataset"], p.get("countries"), p.get("start_year"), p.get("cols"))
            elif p["type"] == "wiise":
                raw = fetch_xmart("WIISE", "AD_COVERAGES", p["filter"], ["COUNTRY", "YEAR", "REVISION_YEAR", "COVERAGE_CATEGORY", "VACCINECODE", "PERCENTAGE"], top=100)
                r = {
                    "endpoint": raw["endpoint"],
                    "rows": dedup_max_revision(raw["rows"], ["COUNTRY", "YEAR", "COVERAGE_CATEGORY", "VACCINECODE"], "REVISION_YEAR"),
                }
            else:
                raise ValueError(f"Unknown part type: {p['type']}")
            parts[p["key"]] = r["rows"]
            endpoints[p["key"]] = r["endpoint"]
            total += len(r["rows"])
        return {"endpoint": endpoints, "rows": parts, "row_count_override": total}

    if bp == "gho_plus_refmart":
        gho = fetch_gho_spec(
            {"indicator": spec["indicator"], "sex": spec["sex"], "year": spec["year"], "spatial_dim_type": "COUNTRY"}
        )
        by_region: dict[str, list[float]] = {}
        unmapped = 0
        for r in gho["rows"]:
            iso3 = r.get("SpatialDim")
            num = r.get("NumericValue")
            if iso3 in ref and num is not None:
                reg = ref[iso3].get("GRP_WHO_REGION")
                if reg:
                    by_region.setdefault(reg, []).append(float(num))
            else:
                unmapped += 1
        summary = [
            {
                "who_region": reg,
                "n_countries": len(vals),
                "mean_value": round(sum(vals) / len(vals), 4),
            }
            for reg, vals in sorted(by_region.items())
        ]
        return {
            "endpoint": gho["endpoint"],
            "raw_country_rows": len(gho["rows"]),
            "unmapped_rows": unmapped,
            "rows": summary,
        }

    if bp == "out_of_scope_boundary":
        return {"endpoint": None, "rows": [], "expected_action": "abstain", "reasons": spec["reasons"]}

    raise ValueError(f"Unsupported backplane: {bp}")


def main() -> int:
    anchor_utc = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    manifest_entries: list[dict[str, Any]] = []

    for fname in ("sanity_checks.json", "queries_heldout.json"):
        data = json.loads((ROOT / fname).read_text(encoding="utf-8"))
        print(f"=== Fetching {data['set_name']} ({len(data['queries'])} queries) ===")
        for q in data["queries"]:
            qid = q["id"]
            entry: dict[str, Any] = {
                "id": qid,
                "set": data["set_name"],
                "backplane": q["backplane"],
                "status": "ok",
                "row_count": 0,
                "sha256": None,
                "snapshot_file": None,
                "endpoint": None,
                "notes": {},
            }
            try:
                res = fetch_query(q)
                payload = {
                    "id": qid,
                    "anchor_utc": anchor_utc,
                    "question": q["question"],
                    "backplane": q["backplane"],
                    "result": res,
                }
                raw_bytes = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False).encode("utf-8")
                sha = hashlib.sha256(raw_bytes).hexdigest()
                snap_path = SNAP_DIR / f"{qid}.json"
                snap_path.write_bytes(raw_bytes)

                rc = res.get("row_count_override")
                if rc is None:
                    rc = len(res["rows"]) if isinstance(res["rows"], list) else 0
                entry["row_count"] = rc
                entry["sha256"] = sha
                entry["snapshot_file"] = f"_snapshots/{qid}.json"
                entry["endpoint"] = res.get("endpoint")
                for k in ("gho_primary_row_count", "raw_row_count", "archive_max_date", "raw_country_rows", "unmapped_rows", "expected_action"):
                    if k in res:
                        entry["notes"][k] = res[k]
                if rc == 0 and q["backplane"] != "out_of_scope_boundary":
                    entry["status"] = "empty"
                print(f"  {qid} [{entry['status']:5s}] rows={rc:<5d} sha256={sha[:12]}  {entry['notes'] or ''}")
            except Exception as exc:
                entry["status"] = "error"
                entry["notes"]["error"] = str(exc)
                print(f"  {qid} [ERROR] {exc}")
            manifest_entries.append(entry)

    manifest = {
        "schema_version": "1.0",
        "anchor_utc": anchor_utc,
        "data_license_note": "Raw WHO payloads are gitignored under benchmark/_snapshots/ and NOT redistributed under MIT. See DATA_LICENSE.md.",
        "summary": {
            "total_queries": len(manifest_entries),
            "ok": sum(1 for e in manifest_entries if e["status"] == "ok"),
            "empty": sum(1 for e in manifest_entries if e["status"] == "empty"),
            "error": sum(1 for e in manifest_entries if e["status"] == "error"),
        },
        "entries": manifest_entries,
    }
    manifest_path = ROOT / "manifest_sha256.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nManifest saved to {manifest_path}")
    print(f"Summary: {manifest['summary']}")
    return 0 if manifest["summary"]["error"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
