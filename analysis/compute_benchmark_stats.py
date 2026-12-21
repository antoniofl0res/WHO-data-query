#!/usr/bin/env python3
"""Compute exact paired benchmark statistics (McNemar exact test, Wilson 95% CIs,
tool calls, duration) across models and arms from score.py graded summaries.

Zero external dependencies (Python 3.9+ stdlib only).
"""

from __future__ import annotations

import json
import math
import pathlib
import statistics
import sys
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
RUNS_DIR = ROOT / "benchmark" / "runs"
OUT_DIR = ROOT / "analysis" / "output"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = (z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def exact_mcnemar_p(b: int, c: int) -> float:
    """Two-sided exact McNemar p-value via binomial(n=b+c, p=0.5)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(0, k + 1)) / (2 ** n)
    return min(1.0, 2.0 * tail)


def load_grades() -> list[dict[str, Any]]:
    all_rows: list[dict[str, Any]] = []
    for sub in ("neon", "hydrogen", "deepseek", "glm", "glm54"):
        p = RUNS_DIR / sub / "graded_summary.json"
        if p.exists():
            rows = json.loads(p.read_text(encoding="utf-8"))
            for r in rows:
                if r.get("model", "").startswith("glm-5.2"):
                    r["model"] = "glm-5.2"
            all_rows.extend(rows)
    return all_rows


def summarize_model(rows: list[dict[str, Any]], model: str) -> dict[str, Any]:
    mrows = [r for r in rows if r["model"] == model]
    arms = {}
    for arm in ("baseline", "who_data_query"):
        arows = [r for r in mrows if r["arm"] == arm]
        n = len(arows)
        k = sum(1 for r in arows if r["passed"])
        lo, hi = wilson_ci(k, n)
        durs = [float(r["duration_s"]) for r in arows if r.get("duration_s") is not None]
        tools = [int(r["tool_calls"]) for r in arows if r.get("tool_calls") is not None]
        by_q: dict[str, list[bool]] = {}
        for r in arows:
            by_q.setdefault(r["query_id"], []).append(bool(r["passed"]))
        maj = sum(1 for v in by_q.values() if sum(v) > len(v) / 2)
        all3 = sum(1 for v in by_q.values() if len(v) >= 3 and all(v[:3]))
        arms[arm] = {
            "n_runs": n,
            "passed": k,
            "pass_rate_pct": round(100 * k / max(n, 1), 1),
            "wilson_95_ci_pct": [round(100 * lo, 1), round(100 * hi, 1)],
            "n_queries": len(by_q),
            "majority_pass": maj,
            "all3_consistent": all3 if any(len(v) >= 3 for v in by_q.values()) else None,
            "mean_duration_s": round(statistics.mean(durs), 1) if durs else None,
            "median_duration_s": round(statistics.median(durs), 1) if durs else None,
            "mean_tool_calls": round(statistics.mean(tools), 1) if tools else None,
            "median_tool_calls": round(statistics.median(tools), 1) if tools else None,
            "by_query": {qid: v for qid, v in sorted(by_q.items())},
        }

    # Paired McNemar across matched (query_id, repeat) pairs
    b_map = {(r["query_id"], r["repeat"]): bool(r["passed"]) for r in mrows if r["arm"] == "baseline"}
    s_map = {(r["query_id"], r["repeat"]): bool(r["passed"]) for r in mrows if r["arm"] == "who_data_query"}
    common = sorted(set(b_map) & set(s_map))
    both_pass = sum(1 for k in common if b_map[k] and s_map[k])
    both_fail = sum(1 for k in common if (not b_map[k]) and (not s_map[k]))
    skill_only = sum(1 for k in common if (not b_map[k]) and s_map[k])
    base_only = sum(1 for k in common if b_map[k] and (not s_map[k]))
    p_val = exact_mcnemar_p(skill_only, base_only)

    return {
        "model": model,
        "arms": arms,
        "paired_mcnemar": {
            "n_pairs": len(common),
            "both_pass": both_pass,
            "skill_only_pass": skill_only,
            "baseline_only_pass": base_only,
            "both_fail": both_fail,
            "exact_p_two_sided": p_val,
        },
    }


def main() -> int:
    rows = load_grades()
    if not rows:
        print("No graded_summary.json files found.")
        return 1
    models = sorted({r["model"] for r in rows})
    summary = {"models": [summarize_model(rows, m) for m in models]}

    # Pooled paired McNemar across all models
    b_all = {(r["model"], r["query_id"], r["repeat"]): bool(r["passed"]) for r in rows if r["arm"] == "baseline"}
    s_all = {(r["model"], r["query_id"], r["repeat"]): bool(r["passed"]) for r in rows if r["arm"] == "who_data_query"}
    common = sorted(set(b_all) & set(s_all))
    sk = sum(1 for k in common if (not b_all[k]) and s_all[k])
    ba = sum(1 for k in common if b_all[k] and (not s_all[k]))
    summary["pooled_mcnemar"] = {
        "n_pairs": len(common),
        "skill_only_pass": sk,
        "baseline_only_pass": ba,
        "exact_p_two_sided": exact_mcnemar_p(sk, ba),
    }

    out_json = OUT_DIR / "benchmark_stats.json"
    out_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("=== BENCHMARK STATS SUMMARY ===")
    for m in summary["models"]:
        print(f"\nModel: {m['model']}")
        for arm in ("baseline", "who_data_query"):
            a = m["arms"][arm]
            print(
                f"  {arm:15s}: {a['passed']}/{a['n_runs']} ({a['pass_rate_pct']}%, "
                f"95% CI {a['wilson_95_ci_pct'][0]}–{a['wilson_95_ci_pct'][1]}%) | "
                f"mean_dur={a['mean_duration_s']}s (med {a['median_duration_s']}s) | "
                f"mean_tools={a['mean_tool_calls']}"
            )
        mc = m["paired_mcnemar"]
        print(
            f"  Paired McNemar (n={mc['n_pairs']}): skill-only={mc['skill_only_pass']}, "
            f"baseline-only={mc['baseline_only_pass']}, exact p={mc['exact_p_two_sided']}"
        )
    pm = summary["pooled_mcnemar"]
    print(
        f"\nPooled McNemar (n={pm['n_pairs']} pairs): skill-only={pm['skill_only_pass']}, "
        f"baseline-only={pm['baseline_only_pass']}, exact p={pm['exact_p_two_sided']}"
    )
    print(f"\nSaved: {out_json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
