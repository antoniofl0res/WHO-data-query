#!/usr/bin/env python3
"""Export consolidated 810-run audit dataset (JSONL + CSV) joining raw responses
with deterministic score.py grades across DeepSeek-V4.1-Flash, GLM-5.2, and Gemini Hydrogen.
"""

from __future__ import annotations

import csv
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
RUNS = ROOT / "benchmark" / "runs"
QUERIES = ROOT / "benchmark" / "queries_heldout.json"
OUT_JSONL = ROOT / "benchmark" / "audit_dataset_810.jsonl"
OUT_CSV = ROOT / "benchmark" / "audit_summary_810.csv"


def main() -> None:
    qmap = {q["id"]: q for q in json.loads(QUERIES.read_text(encoding="utf-8"))["queries"]}
    records = []

    for sub, canonical_model in [
        ("deepseek", "deepseek-v4-flash"),
        ("glm", "glm-5.2"),
        ("hydrogen", "gemini-hydrogen-medium"),
    ]:
        mdir = RUNS / sub
        grades = json.loads((mdir / "graded_summary.json").read_text(encoding="utf-8"))
        gmap = {(g["query_id"], g["arm"], int(g["repeat"])): g for g in grades}

        for f in sorted(mdir.glob("*.json")):
            if "summary" in f.name:
                continue
            raw = json.loads(f.read_text(encoding="utf-8"))
            qid = raw["query_id"]
            arm = raw["arm"]
            rep = int(raw["repeat"])
            g = gmap[(qid, arm, rep)]
            qinfo = qmap.get(qid, {})
            records.append({
                "model": canonical_model,
                "arm": arm,
                "query_id": qid,
                "domain": qinfo.get("domain", ""),
                "repeat": rep,
                "passed": bool(g["passed"]),
                "failures": g.get("failures", []),
                "status": raw.get("status", ""),
                "duration_s": raw.get("duration_s"),
                "tool_calls": raw.get("tool_calls"),
                "active_tokens": raw.get("active_tokens"),
                "context_tokens": raw.get("context_tokens"),
                "timestamp_utc": raw.get("timestamp_utc", ""),
                "question": qinfo.get("question", ""),
                "answer_text": raw.get("answer_text", ""),
                "stderr_tail": raw.get("stderr_tail", ""),
                "source_file": str(f.relative_to(ROOT)),
            })

    records.sort(key=lambda r: (r["model"], r["arm"], r["query_id"], r["repeat"]))
    assert len(records) == 810, f"Expected 810 records, got {len(records)}"

    with OUT_JSONL.open("w", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    csv_cols = [
        "model", "arm", "query_id", "domain", "repeat", "passed", "status",
        "duration_s", "tool_calls", "active_tokens", "context_tokens", "failures", "source_file",
    ]
    with OUT_CSV.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=csv_cols)
        w.writeheader()
        for r in records:
            row = {k: r.get(k) for k in csv_cols}
            row["failures"] = "; ".join(r.get("failures") or [])
            w.writerow(row)

    print(f"Wrote {len(records)} records to {OUT_JSONL} and {OUT_CSV}")


if __name__ == "__main__":
    main()
