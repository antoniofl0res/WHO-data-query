#!/usr/bin/env python3
"""Compute 3-arm (chatbot vs. baseline API vs. who-data-query) statistics across
DeepSeek-V4.1-Flash, GLM-5.2, and Gemini Hydrogen (n = 30 tasks x 3 repeats x 3 arms = 810 runs).
Zero external dependencies (Python 3.9+ stdlib only).
"""

from __future__ import annotations

import json
import math
import pathlib
import random
import statistics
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
    return (round(100 * max(0.0, center - half), 1), round(100 * min(1.0, center + half), 1))


def exact_mcnemar_p(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(0, k + 1)) / (2 ** n)
    return min(1.0, 2.0 * tail)


def iqr(vals: list[float]) -> tuple[float, float]:
    s = sorted(vals)
    if not s:
        return (0.0, 0.0)
    q1 = s[int(0.25 * (len(s) - 1))]
    q3 = s[int(0.75 * (len(s) - 1))]
    return (round(q1, 1), round(q3, 1))


def holm_bonferroni(pvals: list[tuple[str, float]]) -> dict[str, float]:
    ordered = sorted(pvals, key=lambda x: x[1])
    m = len(ordered)
    out = {}
    prev = 0.0
    for i, (k, p) in enumerate(ordered):
        adj = min(1.0, max(prev, p * (m - i)))
        prev = adj
        out[k] = adj
    return out


def mc_sign_flip_p(diffs: list[float], n_mc: int = 200000, seed: int = 42) -> tuple[float, float]:
    obs = sum(diffs) / len(diffs)
    rng = random.Random(seed)
    ge = 0
    for _ in range(n_mc):
        s = sum(d if rng.random() < 0.5 else -d for d in diffs) / len(diffs)
        if abs(s) >= abs(obs) - 1e-12:
            ge += 1
    return round(obs * 100, 1), (ge + 1) / (n_mc + 1)


def load_model(sub: str, canonical_name: str) -> list[dict[str, Any]]:
    rows = json.loads((RUNS_DIR / sub / "graded_summary.json").read_text(encoding="utf-8"))
    for r in rows:
        r["model"] = canonical_name
    return rows


def main() -> None:
    specs = [
        ("deepseek", "deepseek-v4-flash"),
        ("glm", "glm-5.2"),
        ("hydrogen", "gemini-hydrogen-medium"),
    ]
    all_rows: list[dict[str, Any]] = []
    for sub, cname in specs:
        all_rows.extend(load_model(sub, cname))

    summary: dict[str, Any] = {"models": [], "contrasts": {}}
    raw_p_arm1_vs_3: list[tuple[str, float]] = []
    raw_p_arm2_vs_3: list[tuple[str, float]] = []

    for _, cname in specs:
        mrows = [r for r in all_rows if r["model"] == cname]
        arms_out: dict[str, Any] = {}
        for arm in ("chatbot", "baseline", "who_data_query"):
            arows = [r for r in mrows if r["arm"] == arm]
            by_q: dict[str, list[bool]] = {}
            for r in arows:
                by_q.setdefault(r["query_id"], []).append(bool(r["passed"]))
            n_q = len(by_q)
            maj = sum(1 for v in by_q.values() if sum(v) >= 2)
            all3 = sum(1 for v in by_q.values() if len(v) >= 3 and all(v[:3]))
            n_r = len(arows)
            passed_r = sum(1 for r in arows if r["passed"])
            durs = [float(r["duration_s"]) for r in arows if r.get("duration_s") is not None]
            tools = [int(r["tool_calls"]) for r in arows if r.get("tool_calls") is not None]
            arms_out[arm] = {
                "n_tasks": n_q,
                "majority_pass": maj,
                "majority_pct": round(100 * maj / n_q, 1),
                "majority_wilson_95": list(wilson_ci(maj, n_q)),
                "all3_consistent": all3,
                "all3_pct": round(100 * all3 / n_q, 1),
                "all3_wilson_95": list(wilson_ci(all3, n_q)),
                "n_runs": n_r,
                "passed_runs": passed_r,
                "run_pct": round(100 * passed_r / n_r, 1),
                "median_duration_s": round(statistics.median(durs), 1) if durs else None,
                "iqr_duration_s": list(iqr(durs)) if durs else None,
                "mean_duration_s": round(statistics.mean(durs), 1) if durs else None,
                "mean_tool_calls": round(statistics.mean(tools), 1) if tools else None,
                "by_query": {q: v for q, v in sorted(by_q.items())},
            }

        # Paired query-level McNemar contrasts: Arm1->Arm3 and Arm2->Arm3
        qids = sorted(arms_out["who_data_query"]["by_query"].keys())
        pair_stats = {}
        for ctrl in ("chatbot", "baseline"):
            maj_b = maj_c = all3_b = all3_c = 0
            for q in qids:
                cm = sum(arms_out[ctrl]["by_query"][q]) >= 2
                sm = sum(arms_out["who_data_query"]["by_query"][q]) >= 2
                ca = all(arms_out[ctrl]["by_query"][q])
                sa = all(arms_out["who_data_query"]["by_query"][q])
                if sm and not cm: maj_b += 1
                if cm and not sm: maj_c += 1
                if sa and not ca: all3_b += 1
                if ca and not sa: all3_c += 1
            pm = exact_mcnemar_p(maj_b, maj_c)
            pa = exact_mcnemar_p(all3_b, all3_c)
            pair_stats[f"{ctrl}_vs_guided"] = {
                "maj_discordant": [maj_b, maj_c],
                "maj_raw_p": pm,
                "all3_discordant": [all3_b, all3_c],
                "all3_raw_p": pa,
            }
            if ctrl == "chatbot":
                raw_p_arm1_vs_3.extend([(f"{cname}:maj", pm), (f"{cname}:all3", pa)])
            else:
                raw_p_arm2_vs_3.extend([(f"{cname}:maj", pm), (f"{cname}:all3", pa)])

        summary["models"].append({"model": cname, "arms": arms_out, "paired_tests": pair_stats})

    holm1 = holm_bonferroni(raw_p_arm1_vs_3)
    holm2 = holm_bonferroni(raw_p_arm2_vs_3)
    summary["holm_arm1_vs_arm3"] = holm1
    summary["holm_arm2_vs_arm3"] = holm2

    # Pooled 30-task sign-flip permutation across model-averaged differences
    qids = sorted(summary["models"][0]["arms"]["who_data_query"]["by_query"].keys())
    for ctrl in ("chatbot", "baseline"):
        diffs = []
        for q in qids:
            d_m = [
                sum(m["arms"]["who_data_query"]["by_query"][q]) / 3.0 - sum(m["arms"][ctrl]["by_query"][q]) / 3.0
                for m in summary["models"]
            ]
            diffs.append(sum(d_m) / len(d_m))
        delta_pp, p_perm = mc_sign_flip_p(diffs)
        summary["contrasts"][f"{ctrl}_vs_guided_perm30"] = {
            "delta_pp": delta_pp,
            "mc_p_200k": p_perm,
        }

    # Sensitivity: exclude H26 and/or H29 (n=29, n=28)
    for label, excl in [("excl_H26", {"H26"}), ("excl_H29", {"H29"}), ("excl_H26_H29", {"H26", "H29"})]:
        sub_qs = [q for q in qids if q not in excl]
        diffs = []
        for q in sub_qs:
            d_m = [
                sum(m["arms"]["who_data_query"]["by_query"][q]) / 3.0 - sum(m["arms"]["baseline"]["by_query"][q]) / 3.0
                for m in summary["models"]
            ]
            diffs.append(sum(d_m) / len(d_m))
        delta_pp, p_perm = mc_sign_flip_p(diffs)
        summary["contrasts"][f"baseline_vs_guided_{label}"] = {"n_tasks": len(sub_qs), "delta_pp": delta_pp, "mc_p_200k": p_perm}

    out_path = OUT_DIR / "benchmark_stats_3arm.json"
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("=== 3-ARM BENCHMARK SUMMARY (n=30 tasks x 3 repeats x 3 models = 810 runs) ===")
    for m in summary["models"]:
        print(f"\nModel: {m['model']}")
        for arm in ("chatbot", "baseline", "who_data_query"):
            a = m["arms"][arm]
            print(f"  {arm:15s}: maj={a['majority_pass']}/30 ({a['majority_pct']}%, 95%CI {a['majority_wilson_95']}) | 3/3={a['all3_consistent']}/30 ({a['all3_pct']}%) | run={a['passed_runs']}/90 ({a['run_pct']}%) | med_dur={a['median_duration_s']}s {a['iqr_duration_s']} (mean {a['mean_duration_s']}s)")
        for k, v in m["paired_tests"].items():
            print(f"  {k}: maj {v['maj_discordant']} p={v['maj_raw_p']:.4g} | 3/3 {v['all3_discordant']} p={v['all3_raw_p']:.4g}")
    print("\nHolm Arm1->Arm3:", {k: round(v, 6) for k, v in holm1.items()})
    print("Holm Arm2->Arm3:", {k: round(v, 6) for k, v in holm2.items()})
    print("Permutations:", summary["contrasts"])


if __name__ == "__main__":
    main()
