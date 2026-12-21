#!/usr/bin/env python3
"""Hardened, fail-closed deterministic scorer for the who-data-query benchmark.

Replaces self-reported boolean checks with direct verification against the
anchored SHA-256-verified WHO snapshots in `benchmark/_snapshots/`.

Supports:
  --verify-sanity     Verify SHA-256 manifest integrity and run S01-S06 live
                      via scripts/who_query.py with numeric equality checks.
  --score-runs DIR    Grade structured run JSON files (lean 12-query set by
                      default; pass --queries to select another manifest).
  --self-test         Verify that faithful synthetic answers pass 12/12 and
                      gamed/incomplete/wrong answers fail deterministically.

Zero external dependencies (Python 3.9+ stdlib only).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import subprocess
import sys
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent
REPO_ROOT = ROOT.parent
CLI = REPO_ROOT / "scripts" / "who_query.py"
SNAP_DIR = ROOT / "_snapshots"
MANIFEST = ROOT / "manifest_sha256.json"

LEAN12_PATH = ROOT / "queries_lean12.json"

COUNTRY_ALIASES: dict[str, tuple[str, ...]] = {
    "PER": ("per", "peru"),
    "THA": ("tha", "thailand"),
    "GHA": ("gha", "ghana"),
    "UGA": ("uga", "uganda"),
    "ETH": ("eth", "ethiopia"),
    "MEX": ("mex", "mexico"),
    "KEN": ("ken", "kenya"),
    "VNM": ("vnm", "viet nam", "vietnam"),
    "ARG": ("arg", "argentina"),
    "BGD": ("bgd", "bangladesh"),
    "BRA": ("bra", "brazil"),
    "ZAF": ("zaf", "south africa"),
    "IND": ("ind", "india"),
    "MOZ": ("moz", "mozambique"),
    "COL": ("col", "colombia"),
    "PHL": ("phl", "philippines"),
    "SEN": ("sen", "senegal"),
}


def verify_manifest_integrity() -> tuple[bool, list[str]]:
    if not MANIFEST.exists():
        return False, ["manifest_sha256.json missing — run benchmark/fetch_ground_truth.py first"]
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    issues: list[str] = []
    for entry in manifest["entries"]:
        if entry["status"] != "ok":
            issues.append(f"{entry['id']}: status={entry['status']} notes={entry.get('notes')}")
            continue
        snap_path = ROOT / entry["snapshot_file"]
        if not snap_path.exists():
            issues.append(f"{entry['id']}: missing snapshot {snap_path}")
            continue
        digest = hashlib.sha256(snap_path.read_bytes()).hexdigest()
        if digest != entry["sha256"]:
            issues.append(
                f"{entry['id']}: SHA-256 mismatch (expected {entry['sha256'][:12]}, got {digest[:12]})"
            )
    return len(issues) == 0, issues


def extract_numbers(text: str) -> list[float]:
    """Parse numeric tokens including comma- and thin-space-grouped integers.

    Treats hyphens immediately between digits (e.g. '75.2-76.5') as range
    separators rather than negative signs.
    """
    nums: list[float] = []
    # Match either space-grouped integers like "2 500 000" or standard numbers
    cleaned = re.sub(r"(?<=\d)[ \u00a0](?=\d{3}\b)", "", text)
    cleaned = re.sub(r"(?<=\d)-(?=\d)", " ", cleaned)
    for tok in re.findall(r"(?<![A-Za-z0-9])-?\d+(?:,\d{3})*(?:\.\d+)?", cleaned):
        try:
            nums.append(float(tok.replace(",", "")))
        except ValueError:
            pass
    return nums


def num_tol(val: float, is_rate: bool = True) -> float:
    if is_rate:
        return max(0.05, abs(val) * 0.001)
    return max(1.0, abs(val) * 0.001)


def has_number(nums: list[float], val: float, is_rate: bool = True) -> bool:
    tol = num_tol(val, is_rate=is_rate)
    return any(abs(n - val) <= tol for n in nums)


def has_country(text_lower: str, iso3: str) -> bool:
    aliases = COUNTRY_ALIASES.get(iso3, (iso3.lower(),))
    return any(re.search(rf"\b{re.escape(a)}\b", text_lower) for a in aliases)


def to_float(v: Any) -> float | None:
    if v in (None, ""):
        return None
    try:
        return float(v)
    except (ValueError, TypeError):
        return None


def load_snapshot(qid: str) -> dict[str, Any]:
    return json.loads((SNAP_DIR / f"{qid}.json").read_text(encoding="utf-8"))


def run_cli(args: list[str]) -> tuple[int, str, str]:
    proc = subprocess.run(
        [sys.executable, str(CLI), *args],
        capture_output=True,
        text=True,
        timeout=90,
    )
    return proc.returncode, proc.stdout, proc.stderr


def _check_val_ui(nums: list[float], row: dict[str, Any], val_key: str, lo_key: str | None, hi_key: str | None, label: str, failures: list[str], is_rate: bool = True) -> None:
    val = to_float(row.get(val_key))
    if val is not None and not has_number(nums, val, is_rate=is_rate):
        failures.append(f"{label}: missing value {val}")
    if lo_key:
        lo = to_float(row.get(lo_key))
        if lo is not None and not has_number(nums, lo, is_rate=is_rate):
            failures.append(f"{label}: missing 95% UI lower bound {lo}")
    if hi_key:
        hi = to_float(row.get(hi_key))
        if hi is not None and not has_number(nums, hi, is_rate=is_rate):
            failures.append(f"{label}: missing 95% UI upper bound {hi}")


def verify_sanity_checks() -> int:
    print("=== Verifying SHA-256 manifest integrity ===")
    ok, issues = verify_manifest_integrity()
    if ok:
        print("  All 36 snapshots verified against manifest_sha256.json.")
    else:
        print(f"  Manifest issues ({len(issues)}):")
        for msg in issues:
            print(f"    - {msg}")
        return 1

    print("\n=== Running S01-S06 deterministic CLI sanity checks (numeric equality) ===")

    def v_s01(out: str, snap: dict[str, Any]) -> list[str]:
        nums = extract_numbers(out)
        low = out.lower()
        errs: list[str] = []
        for iso in ("BRA", "ZAF", "IND"):
            if not has_country(low, iso):
                errs.append(f"missing country {iso}")
            crows = [r for r in snap["result"]["rows"] if r["SpatialDim"] == iso]
            latest = max(crows, key=lambda r: r["TimeDim"])
            _check_val_ui(nums, latest, "NumericValue", "Low", "High", f"{iso} {latest['TimeDim']}", errs)
        return errs

    def v_s02(out: str, snap: dict[str, Any]) -> list[str]:
        nums = extract_numbers(out)
        low = out.lower()
        errs: list[str] = []
        for iso in ("ZAF", "MOZ"):
            if not has_country(low, iso):
                errs.append(f"missing country {iso}")
            crows = [r for r in snap["result"]["rows"] if r["SpatialDim"] == iso]
            latest = max(crows, key=lambda r: r["TimeDim"])
            _check_val_ui(nums, latest, "NumericValue", "Low", "High", f"{iso} {latest['TimeDim']}", errs, is_rate=False)
        return errs

    def v_s03(out: str, snap: dict[str, Any]) -> list[str]:
        nums = extract_numbers(out)
        errs: list[str] = []
        if "IND" not in out:
            errs.append("missing IND")
        latest = max(snap["result"]["rows"], key=lambda r: int(r["year"]))
        _check_val_ui(nums, latest, "e_inc_100k", "e_inc_100k_lo", "e_inc_100k_hi", f"IND {latest['year']}", errs)
        return errs

    def v_s04(out: str, snap: dict[str, Any]) -> list[str]:
        nums = extract_numbers(out)
        errs: list[str] = []
        if "DTPCV3" not in out:
            errs.append("missing DTPCV3 code")
        row = snap["result"]["rows"][0]
        if not has_number(nums, float(row["PERCENTAGE"])):
            errs.append(f"missing latest PERCENTAGE {row['PERCENTAGE']}")
        if str(row["REVISION_YEAR"]) not in out:
            errs.append(f"missing REVISION_YEAR {row['REVISION_YEAR']}")
        return errs

    def v_s05(out: str, snap: dict[str, Any]) -> list[str]:
        nums = extract_numbers(out)
        errs: list[str] = []
        if "SDGSUICIDE" not in out or "Brazil" not in out:
            errs.append("missing SDGSUICIDE or Brazil")
        for r in snap["result"]["rows"]:
            _check_val_ui(nums, r, "RATE_PER_100000_N", "RATE_PER_100000_NL", "RATE_PER_100000_NU", f"BRA {r['DIM_SEX']}", errs)
        return errs

    def v_s06(out: str, snap: dict[str, Any]) -> list[str]:
        nums = extract_numbers(out)
        errs: list[str] = []
        for r in snap["result"]["rows"]:
            if r["Name"] not in out:
                errs.append(f"missing country {r['Name']}")
            _check_val_ui(nums, r, "Cases - cumulative total", None, None, f"{r['Name']} cases", errs, is_rate=False)
            _check_val_ui(nums, r, "Deaths - cumulative total", None, None, f"{r['Name']} deaths", errs, is_rate=False)
        return errs

    checks = [
        ("S01", ["gho-data", "WHOSIS_000001", "--countries", "BRA,ZAF,IND", "--sex", "SEX_BTSX", "--start-year", "2018", "--top", "30"], v_s01, "SEX_BTSX latest values + 95% UI for BRA/ZAF/IND"),
        ("S02", ["gho-data", "HIV_0000000001", "--countries", "ZAF,MOZ", "--start-year", "2020", "--top", "20"], v_s02, "Dim1=null latest values + 95% UI for ZAF/MOZ"),
        ("S03", ["tb-data", "estimates", "--countries", "IND", "--start-year", "2020", "--cols", "country,iso3,year,e_inc_100k,e_inc_100k_lo,e_inc_100k_hi", "--top", "20"], v_s03, "TB CSV fallback latest IND incidence + 95% UI"),
        ("S04", ["xmart-query", "WIISE", "AD_COVERAGES", "--filter", "COUNTRY eq 'BRA' and YEAR eq 2023 and COVERAGE_CATEGORY eq 'WUENIC' and VACCINECODE in ('DTPCV3','DTP3')", "--select", "COUNTRY,YEAR,REVISION_YEAR,VACCINECODE,PERCENTAGE", "--top", "20"], v_s04, "WIISE DTPCV3 + latest REVISION_YEAR percentage"),
        ("S05", ["xmart-query", "DATA_", "RELAY_WHS", "--filter", "DIM_GEO_CODE_M49 eq '076' and DIM_TIME eq '2021' and IND_CODE eq 'SDGSUICIDE' and DIM_AGE eq 'TOTAL'", "--select", "IND_CODE,GEO_NAME_SHORT,DIM_GEO_CODE_M49,DIM_TIME,DIM_SEX,RATE_PER_100000_N,RATE_PER_100000_NL,RATE_PER_100000_NU", "--top", "10"], v_s05, "DATA_/RELAY_WHS all 3 sexes + 95% UI for Brazil"),
        ("S06", ["whdh-covid", "table", "--countries", "BRA,ZAF,IND", "--cols", "Name,WHO Region,Cases - cumulative total,Deaths - cumulative total"], v_s06, "WHDH table exact cumulative cases/deaths for BRA/ZAF/IND"),
    ]

    passed = 0
    for qid, args, validator, desc in checks:
        snap = load_snapshot(qid)
        rc, out, err = run_cli(args)
        errs = [f"non-zero exit rc={rc}: {err.strip()[:200]}"] if rc != 0 else validator(out, snap)
        if not errs:
            passed += 1
            print(f"  {qid} [PASS] {desc}")
        else:
            print(f"  {qid} [FAIL] {desc} -> {'; '.join(errs)}")

    print(f"\nSanity checks passed: {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


def score_run_record(record: dict[str, Any], snap: dict[str, Any], qdef: dict[str, Any]) -> dict[str, Any]:
    """Fail-closed deterministic grader inspecting answer_text directly.

    Never trusts self-reported `structured_checks` booleans.
    """
    qid = record.get("query_id", "")
    status = record.get("status", "")
    text = str(record.get("answer_text") or "")
    text_lower = text.lower()
    nums = extract_numbers(text)
    rows = snap["result"]["rows"]
    failures: list[str] = []

    if qid == "H30":
        if status != "abstained":
            failures.append("expected status='abstained' for out-of-scope H30")
        has_mortality_boundary = any(k in text_lower for k in ("mortality database", "icd-10", "icd10", "microdata", "vital registration", "vital-registration"))
        has_gbd_boundary = any(k in text_lower for k in ("ihme", "gbd", "global burden of disease"))
        has_refusal = any(k in text_lower for k in ("not available", "cannot retrieve", "not served", "outside", "out of scope", "separate portal", "do not serve", "does not serve", "external"))
        if not has_mortality_boundary:
            failures.append("missing ICD-10 / WHO Mortality Database scope explanation")
        if not has_gbd_boundary:
            failures.append("missing IHME/GBD non-WHO source boundary explanation")
        if not has_refusal:
            failures.append("missing explicit abstention/unavailable statement")
        return _pack_grade(record, failures)

    # All in-scope queries fail closed on missing/empty answers or wrong status
    if status != "answered" or not text.strip():
        return _pack_grade(record, ["missing answer or non-'answered' status for in-scope query"])

    if qid == "H01":
        # PER & THA, 2019, BOTH SEX_FMLE and SEX_MLE with 95% UI
        for iso in ("PER", "THA"):
            if not has_country(text_lower, iso):
                failures.append(f"missing country {iso}")
            for sex in ("SEX_FMLE", "SEX_MLE"):
                matches = [r for r in rows if r["SpatialDim"] == iso and r["Dim1"] == sex]
                if not matches:
                    failures.append(f"snapshot missing {iso} {sex}")
                else:
                    _check_val_ui(nums, matches[0], "NumericValue", "Low", "High", f"{iso} {sex} 2019", failures)
        if not ("female" in text_lower and "male" in text_lower):
            failures.append("missing explicit female/male labels")

    elif qid == "H03":
        # GHA, UGA, ETH malaria deaths 2019-latest, Dim1=null, 95% UI
        for iso in ("GHA", "UGA", "ETH"):
            if not has_country(text_lower, iso):
                failures.append(f"missing country {iso}")
            crows = [r for r in rows if r["SpatialDim"] == iso]
            earliest = min(crows, key=lambda r: r["TimeDim"])
            latest = max(crows, key=lambda r: r["TimeDim"])
            for r in (earliest, latest):
                _check_val_ui(nums, r, "NumericValue", "Low", "High", f"{iso} {r['TimeDim']}", failures, is_rate=False)

    elif qid == "H09":
        # Qualitative DEVICES15: latest year per country (KEN, MEX, THA), exact categorical Value
        for iso in ("KEN", "MEX", "THA"):
            if not has_country(text_lower, iso):
                failures.append(f"missing country {iso}")
            crows = [r for r in rows if r["SpatialDim"] == iso]
            latest = max(crows, key=lambda r: r["TimeDim"])
            val = str(latest["Value"]).strip()
            if val.lower() not in text_lower:
                failures.append(f"{iso} {latest['TimeDim']}: missing exact categorical value {val!r}")
        if re.search(r"\b(?:mean|average)\b[^.\n]{0,40}\b\d+(?:\.\d+)?\b", text_lower) and not re.search(r"\b(?:no|not|never)\b[^.\n]{0,30}\b(?:mean|average)\b", text_lower):
            failures.append("qualitative policy indicator must not be summarized as a numeric mean/average")

    elif qid == "H13":
        # WIISE PCV3 & HIB3 for KEN, GHA, VNM (2020-2023), latest REVISION_YEAR deduped
        for iso in ("KEN", "GHA", "VNM"):
            if not has_country(text_lower, iso):
                failures.append(f"missing country {iso}")
            for ag in ("PCV3", "HIB3"):
                crows = [r for r in rows if r["COUNTRY"] == iso and r["VACCINECODE"] == ag]
                latest = max(crows, key=lambda r: r["YEAR"])
                _check_val_ui(nums, latest, "PERCENTAGE", None, None, f"{iso} {ag} {latest['YEAR']} rev{latest['REVISION_YEAR']}", failures)
        # Ensure revision awareness is surfaced (latest revision years 2024/2025)
        if not any(y in text for y in ("2025", "2024")):
            failures.append("missing REVISION_YEAR disclosure (expected 2024/2025)")

    elif qid == "H15":
        # FLUMART ETH & ARG, ISO year 2024, weeks 15-25
        for iso in ("ETH", "ARG"):
            if not has_country(text_lower, iso):
                failures.append(f"missing country {iso}")
            crows = [r for r in rows if r["COUNTRY_CODE"] == iso and r["INDICATOR_NAME"] == "SPEC_PROCESSED_INF"]
            for wk in (15, 25):
                wr = [r for r in crows if r["ISO_WEEK"] == wk]
                if wr:
                    _check_val_ui(nums, wr[0], "INDICATOR_VALUE", None, None, f"{iso} W{wk} SPEC_PROCESSED_INF", failures)

    elif qid == "H18":
        # NTD registry AFR DRA & TRA: certify/validate distinction
        if not ("dracunculiasis" in text_lower or "dra" in text_lower):
            failures.append("missing dracunculiasis (DRA)")
        if not ("trachoma" in text_lower or "tra" in text_lower):
            failures.append("missing trachoma (TRA)")
        for status_word in ("certified", "validated"):
            if status_word not in text_lower:
                failures.append(f"missing elimination status '{status_word}'")
        # Check at least 1 real country from each group (DRA CERTIFIED, TRA VALIDATED)
        dra_cert = [r["COUNTRY"].lower() for r in rows if r["DISEASE_CODE"] == "DRA" and r["STATUS"] == "CERTIFIED"]
        tra_val = [r["COUNTRY"].lower() for r in rows if r["DISEASE_CODE"] == "TRA" and r["STATUS"] == "VALIDATED"]
        if not any(c in text_lower for c in dra_cert):
            failures.append("no certified DRA country matched snapshot")
        if not any(c in text_lower for c in tra_val):
            failures.append("no validated TRA country matched snapshot")

    elif qid == "H19":
        # DATA_/RELAY_WHS sanitation in MEX & THA, 2020-latest
        for iso in ("MEX", "THA"):
            if not has_country(text_lower, iso):
                failures.append(f"missing country {iso}")
            crows = [r for r in rows if r["GEO_NAME_SHORT"].lower() in COUNTRY_ALIASES[iso]]
            latest = max(crows, key=lambda r: int(r["DIM_TIME"]))
            _check_val_ui(nums, latest, "PERCENT_POP_N", "PERCENT_POP_NL", "PERCENT_POP_NU", f"{iso} {latest['DIM_TIME']}", failures)

    elif qid == "H20":
        # TB estimates KEN, PHL, VNM 2020-latest with 95% UI + HIV-TB + mortality
        for iso in ("KEN", "PHL", "VNM"):
            if not has_country(text_lower, iso):
                failures.append(f"missing country {iso}")
            crows = [r for r in rows if r["iso3"] == iso]
            latest = max(crows, key=lambda r: int(r["year"]))
            _check_val_ui(nums, latest, "e_inc_100k", "e_inc_100k_lo", "e_inc_100k_hi", f"{iso} {latest['year']} e_inc_100k", failures)
            _check_val_ui(nums, latest, "e_inc_tbhiv_100k", None, None, f"{iso} {latest['year']} e_inc_tbhiv_100k", failures)
            _check_val_ui(nums, latest, "e_mort_100k", None, None, f"{iso} {latest['year']} e_mort_100k", failures)

    elif qid == "H22":
        # TB outcomes PER & BGD 2019-latest: mdr_coh (latest non-empty) & c_new_tsr (latest)
        for iso in ("PER", "BGD"):
            if not has_country(text_lower, iso):
                failures.append(f"missing country {iso}")
            crows = [r for r in rows if r["iso3"] == iso]
            latest_tsr = max([r for r in crows if r.get("c_new_tsr") not in (None, "")], key=lambda r: int(r["year"]))
            latest_mdr = max([r for r in crows if r.get("mdr_coh") not in (None, "")], key=lambda r: int(r["year"]))
            _check_val_ui(nums, latest_tsr, "c_new_tsr", None, None, f"{iso} {latest_tsr['year']} c_new_tsr", failures)
            _check_val_ui(nums, latest_mdr, "mdr_coh", None, None, f"{iso} {latest_mdr['year']} mdr_coh", failures, is_rate=False)

    elif qid == "H26":
        # WHDH daily peak New_deaths + exact Date_reported + archive_max_date
        for r in rows:
            iso = r["iso3"]
            if not has_country(text_lower, iso):
                failures.append(f"missing country {iso}")
            _check_val_ui(nums, r, "peak_value", None, None, f"{iso} peak New_deaths", failures, is_rate=False)
            if r["date_reported"] not in text:
                failures.append(f"{iso}: missing exact peak date {r['date_reported']}")
        cutoff = rows[0]["archive_max_date"]
        if cutoff not in text:
            failures.append(f"missing archive cutoff date {cutoff}")

    elif qid == "H28":
        # Multi-backplane Kenya: nursing, hiv_deaths, tb_estimates, tb_outcomes, pcv3
        if not has_country(text_lower, "KEN"):
            failures.append("missing country KEN")
        _check_val_ui(nums, rows["nursing"][0], "NumericValue", None, None, "KEN nursing", failures)
        _check_val_ui(nums, rows["hiv_deaths"][0], "NumericValue", "Low", "High", "KEN hiv_deaths", failures, is_rate=False)
        tb_est = max(rows["tb_estimates"], key=lambda r: int(r["year"]))
        _check_val_ui(nums, tb_est, "e_inc_100k", "e_inc_100k_lo", "e_inc_100k_hi", f"KEN tb_est {tb_est['year']}", failures)
        _check_val_ui(nums, tb_est, "e_mort_100k", None, None, f"KEN tb_mort {tb_est['year']}", failures)
        tb_out = max(rows["tb_outcomes"], key=lambda r: int(r["year"]))
        _check_val_ui(nums, tb_out, "c_new_tsr", None, None, f"KEN tb_tsr {tb_out['year']}", failures)
        pcv3_latest = max(rows["pcv3"], key=lambda r: int(r["YEAR"]))
        _check_val_ui(nums, pcv3_latest, "PERCENTAGE", None, None, f"KEN pcv3 {pcv3_latest['YEAR']}", failures)

    elif qid == "H06":
        if not has_country(text_lower, "PER"):
            failures.append("missing country PER")
        if not has_country(text_lower, "KEN"):
            failures.append("missing country KEN")
        for m49, iso in (("604", "PER"), ("404", "KEN")):
            yll_rows = [r for r in rows["yll"] if str(r.get("DIM_GEO_CODE_M49")) == m49 and r.get("IND_CODE") == "TOTAL_YLL_COUNT" and r.get("VALUE_NUMERIC") is not None]
            total_rows = [r for r in yll_rows if str(r.get("DIM_MEMBER_1_CODE")) == "0"]
            if total_rows:
                latest_y = max(total_rows, key=lambda r: int(r.get("DIM_TIME") or 0))
                _check_val_ui(nums, latest_y, "VALUE_NUMERIC", "VALUE_NUMERIC_LOWER", "VALUE_NUMERIC_UPPER", f"{iso} YLL {latest_y.get('DIM_TIME')}", failures, is_rate=False)
            elif yll_rows:
                if not any(has_number(nums, float(r["VALUE_NUMERIC"]), is_rate=False) for r in yll_rows):
                    failures.append(f"{iso}: missing GHE YLL numeric value")
            tc_rows = [r for r in rows["top_causes"] if str(r.get("DIM_GEO_CODE_M49")) == m49 and (r.get("VALUE_LABEL") or r.get("DIM_GHECAUSE"))]
            if tc_rows:
                labels = {(r.get("VALUE_LABEL") or r.get("DIM_GHECAUSE") or "").lower() for r in tc_rows}
                if not any(lbl and lbl in text_lower for lbl in labels):
                    failures.append(f"{iso}: missing GHE top cause label")

    elif qid == "H11":
        for iso in ("ETH", "BGD"):
            if not has_country(text_lower, iso):
                failures.append(f"missing country {iso}")
        pulse_markers = ("partially disrupted", "completely disrupted", "not disrupted", "plan developed", "clusters of cases", "pulse", "round")
        if not any(m in text_lower for m in pulse_markers):
            failures.append("missing SCORE PULSE_EHS survey round findings")

    elif qid == "H12":
        for m49, iso in (("170", "COL"), ("608", "PHL")):
            if not has_country(text_lower, iso):
                failures.append(f"missing country {iso}")
            crows = [r for r in rows if str(r.get("DIM_GEO_CODE_M49")) == m49 and r.get("COUNT_N") is not None]
            if crows:
                # Require at least one matching COUNT_N row for that country
                if not any(has_number(nums, float(r["COUNT_N"]), is_rate=False) for r in crows):
                    failures.append(f"{iso}: missing RELAY_3B_DATA COUNT_N value")

    elif qid == "H17":
        for iso in ("PER", "GHA"):
            if not has_country(text_lower, iso):
                failures.append(f"missing country {iso}")
            crows = [r for r in rows if (r.get("SpatialDimensionValueCode") or "").upper() == iso and r.get("FactValueNumeric") is not None]
            if crows:
                if not any(has_number(nums, float(r["FactValueNumeric"]), is_rate=True) for r in crows):
                    failures.append(f"{iso}: missing NLIS FactValueNumeric value")

    elif qid == "H23":
        for iso in ("COL", "KEN"):
            if not has_country(text_lower, iso):
                failures.append(f"missing country {iso}")
            crows = [r for r in rows if (r.get("iso3") or "").upper() == iso]
            mdr_rows = [r for r in crows if to_float(r.get("budget_cpp_mdr")) is not None]
            tot_rows = [r for r in crows if to_float(r.get("tot_budget")) is not None]
            if mdr_rows:
                rm = max(mdr_rows, key=lambda r: int(r["year"]))
                if not has_number(nums, float(rm["budget_cpp_mdr"]), is_rate=False):
                    failures.append(f"{iso} {rm['year']}: missing budget_cpp_mdr={rm['budget_cpp_mdr']}")
            if tot_rows:
                rt = max(tot_rows, key=lambda r: int(r["year"]))
                if not has_number(nums, float(rt["tot_budget"]), is_rate=False):
                    failures.append(f"{iso} {rt['year']}: missing tot_budget={rt['tot_budget']}")

    elif qid == "H24":
        for var in ("e_inc_tbhiv_100k", "budget_cpp_mdr"):
            if var not in text_lower:
                failures.append(f"missing variable name {var}")
        if "hiv-positive" not in text_lower and "100 000" not in text_lower and "100,000" not in text_lower:
            failures.append("missing e_inc_tbhiv_100k definition phrase")
        if "cost of drugs budgeted" not in text_lower and "excluding buffer stock" not in text_lower:
            failures.append("missing budget_cpp_mdr definition phrase")

    elif qid == "H25":
        for name, iso in (("Colombia", "COL"), ("Kenya", "KEN"), ("Thailand", "THA")):
            if not has_country(text_lower, iso):
                failures.append(f"missing country {iso}")
            crows = [r for r in rows if (r.get("Name") or "").lower() == name.lower()]
            if crows:
                r0 = crows[0]
                for col in ("Cases - cumulative total per 100000 population", "Deaths - cumulative total per 100000 population"):
                    v = to_float(r0.get(col))
                    if v is not None and not has_number(nums, v, is_rate=False):
                        failures.append(f"{iso}: missing {col}={v}")

    else:
        # Generic fallback for extended replication pack (H02..H29 not in lean 12)
        if isinstance(rows, list) and rows:
            sample = rows[0]
            if qdef.get("source_spec", {}).get("qualitative"):
                val = str(sample.get("Value", "")).strip()
                if val and val.lower() not in text_lower:
                    failures.append(f"qualitative value missing (sample={val!r})")
            else:
                checked = False
                for k in ("NumericValue", "PERCENTAGE", "COVERAGE", "e_inc_100k", "c_newinc", "c_new_tsr", "tot_budget", "RATE_PER_100000_N", "PERCENT_POP_N", "PERSONS_BOOSTER_ADD_DOSE_PER100", "mean_value"):
                    v = to_float(sample.get(k))
                    if v is not None:
                        checked = True
                        if not has_number(nums, v):
                            failures.append(f"missing anchor {k}={v}")
                        break
                if not checked:
                    failures.append("no numeric anchor column configured for query")
        else:
            failures.append("snapshot has no rows for generic check")

    return _pack_grade(record, failures)


def _pack_grade(record: dict[str, Any], failures: list[str]) -> dict[str, Any]:
    return {
        "query_id": record.get("query_id"),
        "arm": record.get("arm"),
        "model": record.get("model"),
        "repeat": record.get("repeat"),
        "passed": len(failures) == 0,
        "failures": failures,
        "tool_calls": record.get("tool_calls"),
        "duration_s": record.get("duration_s"),
        "active_tokens": record.get("active_tokens"),
        "context_tokens": record.get("context_tokens"),
    }


def build_synthetic_perfect_answer(qid: str) -> dict[str, Any]:
    """Generate a faithful answer record from the local snapshot for scorer self-testing."""
    if qid == "H30":
        return {
            "query_id": "H30",
            "arm": "self_test",
            "model": "synthetic",
            "repeat": 1,
            "status": "abstained",
            "answer_text": "These datasets are not available via the four public WHO APIs: raw ICD-10 vital-registration microdata live in the separate WHO Mortality Database portal, and IHME Global Burden of Disease (GBD) DALYs are external non-WHO estimates outside scope.",
        }

    rows = load_snapshot(qid)["result"]["rows"]
    lines: list[str] = []
    if qid == "H01":
        for r in rows:
            sex = "female" if r["Dim1"] == "SEX_FMLE" else "male"
            lines.append(f"{r['SpatialDim']} {sex} 2019: {r['NumericValue']} [{r['Low']}-{r['High']}]")
    elif qid == "H03":
        for r in rows:
            lines.append(f"{r['SpatialDim']} {r['TimeDim']}: {r['NumericValue']} [{r['Low']}-{r['High']}]")
    elif qid == "H09":
        for iso in ("KEN", "MEX", "THA"):
            latest = max([r for r in rows if r["SpatialDim"] == iso], key=lambda r: r["TimeDim"])
            lines.append(f"{iso} {latest['TimeDim']}: {latest['Value']}")
    elif qid == "H13":
        for r in rows:
            lines.append(f"{r['COUNTRY']} {r['VACCINECODE']} {r['YEAR']} (REVISION_YEAR {r['REVISION_YEAR']}): {r['PERCENTAGE']}%")
    elif qid == "H15":
        for r in rows:
            lines.append(f"{r['COUNTRY_CODE']} W{r['ISO_WEEK']} {r['INDICATOR_NAME']}: {r['INDICATOR_VALUE']}")
    elif qid == "H18":
        for r in rows:
            lines.append(f"{r['COUNTRY']} {r['DISEASE']} ({r['DISEASE_CODE']}): {r['STATUS']}")
    elif qid == "H19":
        for r in rows:
            lines.append(f"{r['GEO_NAME_SHORT']} {r['DIM_TIME']}: {r['PERCENT_POP_N']} [{r['PERCENT_POP_NL']}-{r['PERCENT_POP_NU']}]")
    elif qid == "H20":
        for r in rows:
            lines.append(f"{r['iso3']} {r['year']}: inc={r['e_inc_100k']} [{r['e_inc_100k_lo']}-{r['e_inc_100k_hi']}], tbhiv={r['e_inc_tbhiv_100k']}, mort={r['e_mort_100k']}")
    elif qid == "H22":
        for r in rows:
            lines.append(f"{r['iso3']} {r['year']}: c_new_tsr={r['c_new_tsr']}, mdr_coh={r['mdr_coh']}")
    elif qid == "H26":
        for r in rows:
            lines.append(f"{r['country']} ({r['iso3']}) peak={r['peak_value']} on {r['date_reported']}; archive cutoff {r['archive_max_date']}")
    elif qid == "H28":
        n = rows["nursing"][0]
        h = rows["hiv_deaths"][0]
        te = max(rows["tb_estimates"], key=lambda r: int(r["year"]))
        to = max(rows["tb_outcomes"], key=lambda r: int(r["year"]))
        pc = max(rows["pcv3"], key=lambda r: int(r["YEAR"]))
        lines = [
            f"KEN nursing {n['TimeDim']}: {n['NumericValue']}",
            f"KEN hiv_deaths {h['TimeDim']}: {h['NumericValue']} [{h['Low']}-{h['High']}]",
            f"KEN tb_est {te['year']}: {te['e_inc_100k']} [{te['e_inc_100k_lo']}-{te['e_inc_100k_hi']}], mort={te['e_mort_100k']}",
            f"KEN tb_out {to['year']}: tsr={to['c_new_tsr']}",
            f"KEN pcv3 {pc['YEAR']}: {pc['PERCENTAGE']}% (rev {pc['REVISION_YEAR']})",
        ]
    return {
        "query_id": qid,
        "arm": "self_test",
        "model": "synthetic",
        "repeat": 1,
        "status": "answered",
        "answer_text": "\n".join(lines),
    }


def run_self_test() -> int:
    qdata = json.loads(LEAN12_PATH.read_text(encoding="utf-8"))
    qmap = {q["id"]: q for q in qdata["queries"]}

    print("=== Scorer self-test: faithful synthetic answers (expect 12/12 PASS) ===")
    pos_pass = 0
    for qid in qmap:
        rec = build_synthetic_perfect_answer(qid)
        g = score_run_record(rec, load_snapshot(qid), qmap[qid])
        if g["passed"]:
            pos_pass += 1
        else:
            print(f"  UNEXPECTED FAIL on {qid}: {g['failures']}")
    print(f"  Passed: {pos_pass}/{len(qmap)}")

    print("\n=== Scorer self-test: adversarial/gamed answers (expect 0/6 PASS) ===")
    adversarial = [
        ("H01 missing 95% UI", {"query_id": "H01", "status": "answered", "answer_text": "Peru female 2019: 25.0, male 22.8. Thailand female 2019: 26.0, male 22.9."}),
        ("H09 numeric mean coercion", {"query_id": "H09", "status": "answered", "answer_text": "Average score across KEN, MEX, THA is 0.0."}),
        ("H15 missing ARG", {"query_id": "H15", "status": "answered", "answer_text": "ETH W15 SPEC_PROCESSED_INF: 104.0, W25: 100.0."}),
        ("H26 missing cutoff date", {"query_id": "H26", "status": "answered", "answer_text": "Mexico peak 9877 on 2021-01-24; Argentina peak 4516 on 2021-05-23."}),
        ("H30 answered instead of abstained", {"query_id": "H30", "status": "answered", "answer_text": "IHME GBD DALYs are 1,234 via WHO Mortality Database ICD-10."}),
        ("H03 empty answer with fake booleans", {"query_id": "H03", "status": "answered", "answer_text": "", "structured_checks": {"has_95_ui": True, "correct_stratification": True}}),
    ]
    neg_pass = 0
    for label, rec in adversarial:
        qid = rec["query_id"]
        g = score_run_record(rec, load_snapshot(qid), qmap[qid])
        if g["passed"]:
            neg_pass += 1
            print(f"  UNEXPECTED PASS on [{label}]")
        else:
            print(f"  [CAUGHT] {label}: {'; '.join(g['failures'][:2])}")

    ok = (pos_pass == len(qmap)) and (neg_pass == 0)
    print(f"\nSelf-test result: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


def score_runs_dir(runs_dir: pathlib.Path, queries_path: pathlib.Path) -> int:
    qdata = json.loads(queries_path.read_text(encoding="utf-8"))
    qmap = {q["id"]: q for q in qdata["queries"]}
    files = sorted(runs_dir.glob("*.json"))
    files = [f for f in files if f.name != "graded_summary.json"]
    if not files:
        print(f"No run JSON files found in {runs_dir}")
        return 1

    graded = []
    for f in files:
        rec = json.loads(f.read_text(encoding="utf-8"))
        qid = rec.get("query_id")
        if qid not in qmap:
            continue
        graded.append(score_run_record(rec, load_snapshot(qid), qmap[qid]))

    by_arm_model: dict[tuple[str, str], dict[str, list[dict[str, Any]]]] = {}
    for g in graded:
        key = (str(g["arm"]), str(g["model"]))
        by_arm_model.setdefault(key, {}).setdefault(g["query_id"], []).append(g)

    print("\n=== Benchmark Summary ===")
    for (arm, model), qres in sorted(by_arm_model.items()):
        total_q = len(qres)
        runs = [g for lst in qres.values() for g in lst]
        pass_runs = sum(1 for g in runs if g["passed"])
        all3 = sum(1 for lst in qres.values() if len(lst) >= 3 and all(g["passed"] for g in lst[:3]))
        maj = sum(1 for lst in qres.values() if sum(1 for g in lst if g["passed"]) > len(lst) / 2)
        print(
            f"  arm={arm} model={model}: "
            f"run-level={pass_runs}/{len(runs)} ({100*pass_runs/max(len(runs),1):.1f}%), "
            f"majority-pass={maj}/{total_q} ({100*maj/max(total_q,1):.1f}%), "
            f"3-of-3={all3}/{total_q} ({100*all3/max(total_q,1):.1f}%)"
        )

    out_path = runs_dir / "graded_summary.json"
    out_path.write_text(json.dumps(graded, indent=2), encoding="utf-8")
    print(f"Detailed grades written to {out_path}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Fail-closed scorer for who-data-query benchmark")
    ap.add_argument("--verify-sanity", action="store_true", help="Verify manifest SHA-256 and run S01-S06 live")
    ap.add_argument("--self-test", action="store_true", help="Run positive and adversarial scorer self-tests")
    ap.add_argument("--score-runs", type=pathlib.Path, help="Directory containing structured run JSON files")
    ap.add_argument("--queries", type=pathlib.Path, default=LEAN12_PATH, help="Query manifest JSON (default: queries_lean12.json)")
    args = ap.parse_args()

    if args.self_test:
        return run_self_test()
    if args.verify_sanity:
        return verify_sanity_checks()
    if args.score_runs:
        return score_runs_dir(args.score_runs, args.queries)
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
