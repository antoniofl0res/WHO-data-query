#!/usr/bin/env python3
"""Generate separate Figure 1 (Methods workflow) and Figure 2 (3-arm Results, N=810) at 300 DPI."""

from __future__ import annotations

import json
import math
import pathlib
import matplotlib.pyplot as plt
import matplotlib.patches as patches

ROOT = pathlib.Path(__file__).resolve().parent.parent
STATS_PATH = ROOT / "analysis" / "output" / "benchmark_stats_3arm.json"
OUT_FIG1 = ROOT / "manuscript" / "Figure1_Workflow.png"
OUT_FIG2 = ROOT / "manuscript" / "Figure2_Three_Arm_Results.png"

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


def make_figure1() -> None:
    fig, ax = plt.subplots(figsize=(9.2, 5.6), facecolor="#FFFFFF")
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10.3)
    ax.axis("off")
    ax.set_title(
        "Figure 1. Structured who-data-query epidemiological retrieval workflow",
        fontsize=11.0, fontweight="bold", color=DARK_GREY, loc="left", pad=12,
    )

    def box(x, y, w, h, title, body, fill=LIGHT_GREY, edge=RULE_GREY, lw=1.0, title_color=DARK_GREY, title_pad=0.22, body_shift=-0.26):
        rect = patches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.12,rounding_size=0.18",
            facecolor=fill, edgecolor=edge, linewidth=lw,
        )
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h - title_pad, title, ha="center", va="top",
                fontsize=9.0, fontweight="bold", color=title_color)
        ax.text(x + w / 2, y + h / 2 + body_shift, body, ha="center", va="center",
                fontsize=8.0, color=MID_GREY, linespacing=1.35)

    def arrow(x1, y1, x2, y2):
        ax.annotate(
            "", xy=(x2, y2), xytext=(x1, y1),
            arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.35",
                            color=SIGNAL_RED, lw=1.4),
        )

    box(0.5, 8.65, 9.0, 1.15,
        "1. Epidemiological question",
        "Country or WHO region, indicator, timeframe, stratification, or multi-source profile")
    arrow(5.0, 8.52, 5.0, 7.82)

    box(0.5, 6.25, 9.0, 1.42,
        "2. Epidemiological guide & routing rules",
        "Selects authoritative WHO source, verifies sex/age/severity strata, harmonizes country codes,\n"
        "enforces scope boundaries (excludes ICD vital-registration microdata & IHME GBD)",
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

    plt.tight_layout()
    fig.savefig(OUT_FIG1, dpi=300, facecolor="#FFFFFF")
    plt.close(fig)
    print(f"Saved {OUT_FIG1}")


def make_figure2() -> None:
    stats = json.loads(STATS_PATH.read_text(encoding="utf-8"))
    fig, (ax_a, ax_b) = plt.subplots(
        1, 2, figsize=(12.6, 5.5), gridspec_kw={"width_ratios": [1.35, 0.85]}, facecolor="#FFFFFF"
    )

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
    w = 0.24

    ax_a.bar([i - w for i in x], v1, width=w, color=LIGHT_GREY, edgecolor=MID_GREY, linewidth=0.8,
             label="Arm 1: Standard AI Chatbot (no API)", zorder=3)
    ax_a.bar(x, v2, width=w, color=ARM2_GREY, edgecolor=DARK_GREY, linewidth=0.8,
             label="Arm 2: Unguided API-Capable AI", zorder=3)
    ax_a.bar([i + w for i in x], v3, width=w, color=SIGNAL_RED, edgecolor=SIGNAL_RED, linewidth=0.8,
             label="Arm 3: Guided AI (who-data-query)", zorder=3)

    for offs, vals, los, his in [(-w, v1, lo1, hi1), (0, v2, lo2, hi2), (w, v3, lo3, hi3)]:
        ax_a.errorbar(
            [i + offs for i in x], vals,
            yerr=[[v - lo for v, lo in zip(vals, los)], [hi - v for v, hi in zip(vals, his)]],
            fmt="none", ecolor=DARK_GREY, elinewidth=1.0, capsize=2.8, zorder=4,
        )

    for i in x:
        ax_a.text(i - w, max(hi1[i], v1[i]) + 2.6, f"{v1[i]:.1f}%", ha="center", va="bottom",
                  fontsize=7.3, fontweight="bold", color=MID_GREY)
        ax_a.text(i, max(hi2[i], v2[i]) + 2.6, f"{v2[i]:.1f}%", ha="center", va="bottom",
                  fontsize=7.3, fontweight="bold", color=DARK_GREY)
        ax_a.text(i + w, max(hi3[i], v3[i]) + 2.6, f"{v3[i]:.1f}%", ha="center", va="bottom",
                  fontsize=7.3, fontweight="bold", color=SIGNAL_RED)

    for idx, (_, _, ptxt) in enumerate(order):
        ax_a.text(idx, 108.5, ptxt, ha="center", va="bottom", fontsize=7.2, color=DARK_GREY, style="italic", linespacing=1.28)

    ax_a.set_title("A. Per-model query-level validity (≥ 2/3 runs; n = 30 tasks, 95% Wilson CIs)",
                   fontsize=9.5, fontweight="bold", color=DARK_GREY, loc="left", pad=24)
    ax_a.set_ylabel("Valid tasks (%)", fontsize=9.0, color=MID_GREY)
    ax_a.set_xticks(x)
    ax_a.set_xticklabels(labels, fontsize=8.0, color=DARK_GREY)
    ax_a.set_ylim(0, 125)
    ax_a.set_yticks([0, 20, 40, 60, 80, 100])
    ax_a.tick_params(axis="y", labelsize=8.2, colors=MID_GREY)
    ax_a.yaxis.grid(True, color=RULE_GREY, linewidth=0.5, zorder=0)
    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)
    ax_a.spines["left"].set_color(RULE_GREY)
    ax_a.spines["bottom"].set_color(RULE_GREY)
    ax_a.legend(frameon=False, fontsize=7.6, ncol=3, loc="lower left", bbox_to_anchor=(-0.03, 1.005))

    # Panel B: Pooled across all 3 models (270 runs per arm; 810 total)
    pooled_counts = [
        sum(by_m[m]["chatbot"]["passed_runs"] for m, _, _ in order),
        sum(by_m[m]["baseline"]["passed_runs"] for m, _, _ in order),
        sum(by_m[m]["who_data_query"]["passed_runs"] for m, _, _ in order),
    ]
    pooled_pcts = [100.0 * k / 270.0 for k in pooled_counts]
    bx = [0, 1, 2]
    b_colors = [LIGHT_GREY, ARM2_GREY, SIGNAL_RED]
    b_edges = [MID_GREY, DARK_GREY, SIGNAL_RED]
    b_labels = ["Arm 1:\nStandard\nChatbot", "Arm 2:\nUnguided\nAPI AI", "Arm 3:\nGuided\n(who-data-query)"]

    ax_b.bar(bx, pooled_pcts, width=0.54, color=b_colors, edgecolor=b_edges, linewidth=0.9, zorder=3)
    for i, (pct, cnt, col) in enumerate(zip(pooled_pcts, pooled_counts, [MID_GREY, DARK_GREY, SIGNAL_RED])):
        ax_b.text(i, pct + 2.5, f"{pct:.1f}%\n({cnt}/270)", ha="center", va="bottom",
                  fontsize=7.6, fontweight="bold", color=col, linespacing=1.18)

    # Significance brackets (30-task permutation test)
    # Arm 2 -> Arm 3
    y23 = 99.0
    ax_b.plot([1, 1, 2, 2], [y23 - 2.0, y23, y23, y23 - 2.0], color=DARK_GREY, lw=1.0)
    ax_b.text(1.5, y23 + 1.5, "+31.1 pp (p < 10⁻⁵)", ha="center", va="bottom", fontsize=7.5, color=DARK_GREY, style="italic")

    # Arm 1 -> Arm 3
    y13 = 111.5
    ax_b.plot([0, 0, 2, 2], [y13 - 2.0, y13, y13, y13 - 2.0], color=SIGNAL_RED, lw=1.1)
    ax_b.text(1.0, y13 + 1.5, "+82.2 pp (p < 10⁻⁵)", ha="center", va="bottom", fontsize=7.7, fontweight="bold", color=SIGNAL_RED)

    ax_b.set_title("B. Pooled pass rate across arms (N = 810 runs)",
                   fontsize=9.5, fontweight="bold", color=DARK_GREY, loc="left", pad=24)
    ax_b.set_ylabel("Runs passed (%)", fontsize=9.0, color=MID_GREY)
    ax_b.set_xticks(bx)
    ax_b.set_xticklabels(b_labels, fontsize=8.0, color=DARK_GREY)
    ax_b.set_ylim(0, 125)
    ax_b.set_yticks([0, 20, 40, 60, 80, 100])
    ax_b.tick_params(axis="y", labelsize=8.2, colors=MID_GREY)
    ax_b.yaxis.grid(True, color=RULE_GREY, linewidth=0.5, zorder=0)
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_color(RULE_GREY)
    ax_b.spines["bottom"].set_color(RULE_GREY)

    fig.text(
        0.01, 0.012,
        "Source: Anchored WHO snapshots (2026-12-19 UTC); deterministic grading across 30 unseen tasks × 3 replicates × 3 arms × 3 AI models (N = 810 runs).\n"
        "*Panel A: Holm-Bonferroni adjusted exact McNemar p-values across 6 tests per contrast. Panel B: Exact 30-task sign-flip permutation p-values (200,000 flips).",
        fontsize=6.9, color=MID_GREY, linespacing=1.25,
    )
    plt.tight_layout(rect=[0, 0.06, 1, 1])
    fig.savefig(OUT_FIG2, dpi=300, facecolor="#FFFFFF")
    plt.close(fig)
    print(f"Saved {OUT_FIG2}")


def main() -> None:
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["Segoe UI", "DejaVu Sans", "Helvetica"]
    make_figure1()
    make_figure2()


if __name__ == "__main__":
    main()
