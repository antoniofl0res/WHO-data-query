#!/usr/bin/env python3
"""Generate Figure 1 (300 DPI) for the who-data-query 3-arm manuscript (v5).

Panel A: Plain-language who-data-query workflow across 4 WHO public data ecosystems.
Panel B: 3-arm paired query-level validity (>= 2/3 runs, 95% Wilson CIs) across
         3 AI models (n = 30 tasks x 3 replicates x 3 arms x 3 models = 810 runs):
           - Arm 1: Standard AI Chatbot (no API/Python)
           - Arm 2: Unguided API-Capable AI (Python + live WHO access)
           - Arm 3: Guided AI (who-data-query)
"""

from __future__ import annotations

import json
import math
import pathlib
import matplotlib.pyplot as plt
import matplotlib.patches as patches

ROOT = pathlib.Path(__file__).resolve().parent.parent
STATS_PATH = ROOT / "analysis" / "output" / "benchmark_stats_3arm.json"
OUT_PNG = ROOT / "manuscript" / "Figure1_Workflow_and_Benchmark.png"

SIGNAL_RED = "#C8102E"
DARK_GREY = "#2B2B2B"
MID_GREY = "#5A5A5A"
LIGHT_GREY = "#F2F2F2"
RULE_GREY = "#D0D0D0"
ARM2_GREY = "#9A9A9A"
WHISPER = "#FDF0F1"


def wilson(k: int, n: int) -> tuple[float, float, float]:
    z = 1.959963984540054
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = (z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n)) / denom
    return 100 * p, 100 * max(0.0, center - half), 100 * min(1.0, center + half)


def draw_panel_a(ax: plt.Axes) -> None:
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10.3)
    ax.axis("off")
    ax.set_title(
        "A. Structured who-data-query retrieval workflow",
        fontsize=10.3, fontweight="bold", color=DARK_GREY, loc="left", pad=22,
    )

    def box(x, y, w, h, title, body, fill=LIGHT_GREY, edge=RULE_GREY, lw=1.0, title_color=DARK_GREY, title_pad=0.22, body_shift=-0.26):
        rect = patches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.12,rounding_size=0.18",
            facecolor=fill, edgecolor=edge, linewidth=lw,
        )
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h - title_pad, title, ha="center", va="top",
                fontsize=8.1, fontweight="bold", color=title_color)
        ax.text(x + w / 2, y + h / 2 + body_shift, body, ha="center", va="center",
                fontsize=7.2, color=MID_GREY, linespacing=1.34)

    def arrow(x1, y1, x2, y2):
        ax.annotate(
            "", xy=(x2, y2), xytext=(x1, y1),
            arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.35",
                            color=SIGNAL_RED, lw=1.3),
        )

    box(0.5, 8.65, 9.0, 1.15,
        "1. Epidemiological question",
        "Country or WHO region, indicator, timeframe, stratification, or multi-source profile")
    arrow(5.0, 8.52, 5.0, 7.82)

    box(0.5, 6.25, 9.0, 1.42,
        "2. Epidemiological guide & routing rules",
        "Selects authoritative source, checks sex/age/severity strata, harmonizes country codes,\n"
        "enforces scope boundaries (excludes ICD microdata & IHME GBD)",
        fill=WHISPER, edge=SIGNAL_RED, lw=1.2, title_color=SIGNAL_RED, title_pad=0.20, body_shift=-0.24)
    arrow(5.0, 6.12, 5.0, 5.45)

    bp_y, bp_h, bp_w = 3.15, 2.05, 2.08
    xs = [0.42, 2.74, 5.06, 7.38]
    bps = [
        ("Global Health\nObservatory", "3,092 indicators\nStrata check\n95% UI bounds"),
        ("WHO Programme\nDatabases (×8)", "471 tables\nCountry crosswalk\nLatest revision"),
        ("Global TB\nProgramme", "693 variables\nIndia fallback\nCohorts & budgets"),
        ("WHDH COVID-19\nArchives", "Weekly/daily/vax\nName matching\nCutoff disclosure"),
    ]
    for x, (t, b) in zip(xs, bps):
        box(x, bp_y, bp_w, bp_h, t, b, fill="#FFFFFF", edge=MID_GREY, lw=0.9, title_pad=0.20, body_shift=-0.34)
    ax.plot([1.46, 8.42], [5.45, 5.45], color=SIGNAL_RED, lw=1.2)
    for x in xs:
        arrow(x + bp_w / 2, 5.45, x + bp_w / 2, bp_y + bp_h + 0.14)

    ax.plot([1.46, 8.42], [2.45, 2.45], color=SIGNAL_RED, lw=1.2)
    for x in xs:
        ax.plot([x + bp_w / 2, x + bp_w / 2], [bp_y - 0.12, 2.45], color=SIGNAL_RED, lw=1.0)
    arrow(5.0, 2.45, 5.0, 1.82)

    box(0.5, 0.30, 9.0, 1.38,
        "3. Retrieval utility (stdlib Python) → verified output",
        "Exact figures + 95% uncertainty bounds + verbatim policy text + cutoff & cadence notes\n"
        "or explicit abstention when out of scope",
        title_pad=0.20, body_shift=-0.24)


def draw_panel_b(ax: plt.Axes, stats: dict) -> None:
    order = [
        ("deepseek-v4-flash", "DeepSeek-V4.1-Flash\n(Low-cost API)", "Arm 1→3: p < 10⁻⁵*\nArm 2→3: p = 0.0006*"),
        ("glm-5.2", "GLM-5.2\n(Open-weight MIT)", "Arm 1→3: p < 10⁻⁶*\nArm 2→3: p = 0.0004*"),
        ("gemini-hydrogen-medium", "Gemini Hydrogen\n(Frontier commercial)", "Arm 1→3: p < 10⁻⁶*\nArm 2→3: p = 1.000*"),
    ]
    by_m = {m["model"]: m["arms"] for m in stats["models"]}
    labels = [lbl for _, lbl, _ in order]

    a1_c = [(by_m[m]["chatbot"]["majority_pass"], by_m[m]["chatbot"]["n_tasks"]) for m, _, _ in order]
    a2_c = [(by_m[m]["baseline"]["majority_pass"], by_m[m]["baseline"]["n_tasks"]) for m, _, _ in order]
    a3_c = [(by_m[m]["who_data_query"]["majority_pass"], by_m[m]["who_data_query"]["n_tasks"]) for m, _, _ in order]

    v1, lo1, hi1 = zip(*(wilson(k, n) for k, n in a1_c))
    v2, lo2, hi2 = zip(*(wilson(k, n) for k, n in a2_c))
    v3, lo3, hi3 = zip(*(wilson(k, n) for k, n in a3_c))

    x = list(range(len(labels)))
    w = 0.25

    ax.bar([i - w for i in x], v1, width=w, color=LIGHT_GREY, edgecolor=MID_GREY, linewidth=0.8,
           label="Arm 1: Standard AI Chatbot", zorder=3)
    ax.bar(x, v2, width=w, color=ARM2_GREY, edgecolor=DARK_GREY, linewidth=0.8,
           label="Arm 2: Unguided API AI", zorder=3)
    ax.bar([i + w for i in x], v3, width=w, color=SIGNAL_RED, edgecolor=SIGNAL_RED, linewidth=0.8,
           label="Arm 3: Guided (who-data-query)", zorder=3)

    for offs, vals, los, his in [(-w, v1, lo1, hi1), (0, v2, lo2, hi2), (w, v3, lo3, hi3)]:
        ax.errorbar(
            [i + offs for i in x], vals,
            yerr=[[v - lo for v, lo in zip(vals, los)], [hi - v for v, hi in zip(vals, his)]],
            fmt="none", ecolor=DARK_GREY, elinewidth=1.0, capsize=2.5, zorder=4,
        )

    for i in x:
        ax.text(i - w, max(hi1[i], v1[i]) + 2.5, f"{v1[i]:.1f}%", ha="center", va="bottom",
                fontsize=7.0, fontweight="bold", color=MID_GREY)
        ax.text(i, max(hi2[i], v2[i]) + 2.5, f"{v2[i]:.1f}%", ha="center", va="bottom",
                fontsize=7.0, fontweight="bold", color=DARK_GREY)
        ax.text(i + w, max(hi3[i], v3[i]) + 2.5, f"{v3[i]:.1f}%", ha="center", va="bottom",
                fontsize=7.0, fontweight="bold", color=SIGNAL_RED)

    for idx, (_, _, ptxt) in enumerate(order):
        ax.text(idx, 108.5, ptxt, ha="center", va="bottom", fontsize=6.9, color=DARK_GREY, style="italic", linespacing=1.25)

    ax.set_title("B. 3-arm query-level validity (≥ 2/3 runs; n = 30 tasks, 95% Wilson CIs)",
                 fontsize=9.1, fontweight="bold", color=DARK_GREY, loc="left", pad=22)
    ax.set_ylabel("Valid tasks (%)", fontsize=8.8, color=MID_GREY)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=7.8, color=DARK_GREY)
    ax.set_ylim(0, 125)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.tick_params(axis="y", labelsize=8, colors=MID_GREY)
    ax.yaxis.grid(True, color=RULE_GREY, linewidth=0.5, zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(RULE_GREY)
    ax.spines["bottom"].set_color(RULE_GREY)
    ax.legend(frameon=False, fontsize=7.6, ncol=3, loc="lower left", bbox_to_anchor=(-0.03, 1.005))


def main() -> None:
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["Segoe UI", "DejaVu Sans", "Helvetica"]

    stats = json.loads(STATS_PATH.read_text(encoding="utf-8"))
    fig, (ax_a, ax_b) = plt.subplots(
        1, 2, figsize=(12.6, 5.5), gridspec_kw={"width_ratios": [1.02, 1.18]}, facecolor="#FFFFFF"
    )
    draw_panel_a(ax_a)
    draw_panel_b(ax_b, stats)

    fig.text(
        0.01, 0.012,
        "Source: Anchored WHO snapshots (2026-12-19 UTC); deterministic grading across 30 unseen tasks × 3 replicates × 3 arms × 3 AI models (N = 810 runs).\n"
        "*Holm-Bonferroni adjusted exact McNemar p-values across 6 tests per contrast (Table 2). Pooled 30-task permutation: Arm 1→3 +82.2 pp (p < 10⁻⁵); Arm 2→3 +31.1 pp (p < 10⁻⁵).",
        fontsize=6.7, color=MID_GREY, linespacing=1.25,
    )
    plt.tight_layout(rect=[0, 0.055, 1, 1])
    fig.savefig(OUT_PNG, dpi=300, facecolor="#FFFFFF")
    print(f"Saved {OUT_PNG}")


if __name__ == "__main__":
    main()
