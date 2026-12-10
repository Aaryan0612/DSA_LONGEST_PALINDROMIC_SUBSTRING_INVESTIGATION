#!/usr/bin/env python3
"""Generate publication-quality benchmark figures (fig03, fig13, fig14, fig15)."""

import csv
import json
import os
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np


RESULTS_DIR = "results"
FIG_DIR = os.path.join(RESULTS_DIR, "figures")

PALETTE = {
    "maroon": "#800000",
    "maroon_tint": "#FBF1F3",
    "header_tint": "#F0D5DA",
    "slate": "#3B3355",
    "amber": "#D97706",
    "blue": "#1D4ED8",
    "gray": "#6B7280",
    "grid": "#E5E7EB",
    "text": "#1F2937",
}

ALGO_ORDER = ["brute_force", "center_expansion", "dynamic_programming", "manacher"]
ALGO_STYLE = {
    "brute_force": {
        "label": "Brute Force — O(n³) time, O(1) space",
        "short": "Brute Force",
        "color": PALETTE["gray"],
        "marker": "s",
        "ls": "--",
        "lw": 2.0,
        "zorder": 2,
    },
    "center_expansion": {
        "label": "Center Expansion — O(n²) worst, O(1) space",
        "short": "Center Expansion",
        "color": PALETTE["amber"],
        "marker": "^",
        "ls": "-.",
        "lw": 2.2,
        "zorder": 3,
    },
    "dynamic_programming": {
        "label": "Dynamic Programming — O(n²) time & space",
        "short": "Dynamic Programming",
        "color": PALETTE["blue"],
        "marker": "D",
        "ls": "-",
        "lw": 2.1,
        "zorder": 4,
    },
    "manacher": {
        "label": "Manacher's Algorithm — O(n) time & space",
        "short": "Manacher",
        "color": PALETTE["maroon"],
        "marker": "o",
        "ls": "-",
        "lw": 2.6,
        "zorder": 5,
    },
}

FAMILIES = [
    ("random", "Family A: Random Lowercase (a–z)"),
    ("repetitive", 'Family B: Repetitive ("aaaa...")'),
    ("alternating", 'Family C: Alternating ("abab...")'),
    ("palindrome_heavy", "Family D: Palindrome-Heavy Blocks"),
]


def setup_rcparams():
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titlesize": 11.5,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "axes.edgecolor": "#CBD5E1",
        "axes.linewidth": 0.9,
        "xtick.color": PALETTE["text"],
        "ytick.color": PALETTE["text"],
        "text.color": PALETTE["text"],
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
        "savefig.dpi": 300,
    })


def load_summary():
    data = defaultdict(list)
    path = os.path.join(RESULTS_DIR, "benchmark_summary.csv")
    with open(path, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            key = (row["family"], row["algorithm"])
            data[key].append({
                "size": int(row["size"]),
                "repeats": int(row["repeats"]),
                "median_us": float(row["median_us"]),
                "min_us": float(row["min_us"]),
                "max_us": float(row["max_us"]),
                "median_ms": float(row["median_ms"]),
                "min_ms": float(row["min_ms"]),
                "max_ms": float(row["max_ms"]),
            })
    for key in data:
        data[key].sort(key=lambda r: r["size"])
    return data


def load_ops():
    data = defaultdict(list)
    path = os.path.join(RESULTS_DIR, "operation_counts.csv")
    with open(path, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            key = (row["family"], row["algorithm"])
            data[key].append({
                "size": int(row["size"]),
                "primary_metric": row["primary_op_metric_name"],
                "primary_count": int(row["primary_op_count"]),
                "char_comparisons": int(row["char_comparisons"]),
                "valid_cells_computed": int(row["valid_cells_computed"]),
                "radius_comparisons": int(row["radius_comparisons"]),
            })
    for key in data:
        data[key].sort(key=lambda r: r["size"])
    return data


def load_env():
    path = os.path.join(RESULTS_DIR, "environment.json")
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def style_axes(ax):
    ax.grid(True, which="major", linestyle="-", linewidth=0.6, color=PALETTE["grid"], alpha=0.9)
    ax.grid(True, which="minor", linestyle=":", linewidth=0.4, color=PALETTE["grid"], alpha=0.6)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def plot_fig03_brute_vs_optimized(summary):
    """Figure 3: Brute force vs optimized runtime growth on small/medium sizes."""
    fig, axes = plt.subplots(1, 2, figsize=(13.0, 5.4), dpi=300)

    # Panel A: Linear-scale runtime on Family B (Repetitive), n = 50..1000
    ax = axes[0]
    style_axes(ax)
    for algo in ALGO_ORDER:
        rows = [r for r in summary[("repetitive", algo)] if r["size"] <= 1000]
        xs = [r["size"] for r in rows]
        ys = [r["median_ms"] for r in rows]
        st = ALGO_STYLE[algo]
        ax.plot(xs, ys, label=st["short"], color=st["color"], marker=st["marker"],
                linestyle=st["ls"], linewidth=st["lw"], markersize=6, zorder=st["zorder"])

    bf_1000 = [r for r in summary[("repetitive", "brute_force")] if r["size"] == 1000][0]
    man_1000 = [r for r in summary[("repetitive", "manacher")] if r["size"] == 1000][0]
    speedup = bf_1000["median_ms"] / man_1000["median_ms"]
    ax.annotate(
        f"Brute Force @ n=1,000:\n{bf_1000['median_ms']:.2f} ms\n(~{speedup:,.0f}x slower than Manacher)",
        xy=(1000, bf_1000["median_ms"]),
        xytext=(430, bf_1000["median_ms"] * 0.72),
        fontsize=8.5,
        bbox=dict(boxstyle="round,pad=0.35", facecolor=PALETTE["maroon_tint"],
                  edgecolor=PALETTE["maroon"], linewidth=0.9),
        arrowprops=dict(arrowstyle="->", color=PALETTE["maroon"], lw=1.1),
    )
    ax.set_title('Linear Scale: Repetitive ("aaaa...", Worst Case)')
    ax.set_xlabel("Input Length n (characters)")
    ax.set_ylabel("Median Runtime (ms)")
    ax.set_xlim(20, 1060)
    ax.set_ylim(-1.5, bf_1000["median_ms"] * 1.12)
    ax.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#E5E7EB", fontsize=8.5)

    # Panel B: Log-Y scale on Family B (Repetitive) vs Random at n = 50..1000
    ax = axes[1]
    style_axes(ax)
    for algo in ALGO_ORDER:
        rows = [r for r in summary[("repetitive", algo)] if r["size"] <= 1000]
        xs = [r["size"] for r in rows]
        ys = [r["median_ms"] for r in rows]
        st = ALGO_STYLE[algo]
        ax.plot(xs, ys, label=f"{st['short']} (Repetitive)", color=st["color"],
                marker=st["marker"], linestyle=st["ls"], linewidth=st["lw"],
                markersize=6, zorder=st["zorder"])

    # Also plot Brute Force on Random to contrast O(n^2) early-mismatch vs O(n^3)
    bf_rand = [r for r in summary[("random", "brute_force")] if r["size"] <= 1000]
    ax.plot([r["size"] for r in bf_rand], [r["median_ms"] for r in bf_rand],
            label="Brute Force (Random)", color="#9CA3AF", marker="o",
            linestyle=":", linewidth=1.8, markersize=5, zorder=2)

    ax.set_yscale("log")
    ax.set_title("Log-Y Scale: Separation Across Orders of Magnitude")
    ax.set_xlabel("Input Length n (characters)")
    ax.set_ylabel("Median Runtime (ms, log scale)")
    ax.set_xlim(20, 1080)
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(
        lambda y, _: f"{y:g}" if y >= 0.001 else f"{y:.4f}"
    ))
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#E5E7EB", fontsize=8.0)

    fig.suptitle(
        "Figure 3: Brute Force O(n³) Baseline vs. Optimized Algorithms (n = 50 to 1,000)",
        fontsize=13, fontweight="bold", color=PALETTE["maroon"], y=0.98
    )
    fig.text(
        0.5, 0.012,
        "Source: results/benchmark_summary.csv (median of 9 timed repeats, Apple M4, clang++ -O2). "
        "Brute Force excluded above n = 1,000 due to O(n³) runtime budget.",
        ha="center", fontsize=8.5, color="#4B5563", style="italic"
    )
    plt.tight_layout(rect=[0.0, 0.04, 1.0, 0.93])
    fig.savefig(os.path.join(FIG_DIR, "fig03_brute_vs_optimized.png"), dpi=300)
    plt.close(fig)


def plot_fig13_runtime_comparison(summary):
    """Figure 13: Multi-panel runtime comparison across all 4 input families (log-log)."""
    fig, axes = plt.subplots(2, 2, figsize=(13.6, 9.4), dpi=300, sharex=True, sharey=True)
    axes_flat = axes.ravel()

    handles_for_legend = []
    labels_for_legend = []

    for idx, (fam_key, fam_title) in enumerate(FAMILIES):
        ax = axes_flat[idx]
        style_axes(ax)

        for algo in ALGO_ORDER:
            rows = summary[(fam_key, algo)]
            xs = np.array([r["size"] for r in rows])
            med = np.array([r["median_ms"] for r in rows])
            lo = np.array([r["min_ms"] for r in rows])
            hi = np.array([r["max_ms"] for r in rows])
            st = ALGO_STYLE[algo]
            line, = ax.plot(xs, med, label=st["label"], color=st["color"],
                            marker=st["marker"], linestyle=st["ls"],
                            linewidth=st["lw"], markersize=5.2, zorder=st["zorder"])
            ax.fill_between(xs, lo, hi, color=st["color"], alpha=0.12, zorder=1)
            if idx == 0:
                handles_for_legend.append(line)
                labels_for_legend.append(st["label"])

        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_title(fam_title, color=PALETTE["slate"], pad=8)

        # Cutoff vertical markers
        ax.axvline(1000, color=PALETTE["gray"], linestyle=":", linewidth=0.9, alpha=0.7)
        ax.axvline(16000, color=PALETTE["blue"], linestyle=":", linewidth=0.9, alpha=0.6)
        if idx == 0:
            ax.text(1000 * 1.08, 220, "BF cutoff\n(n=1,000)", fontsize=7.5, color=PALETTE["gray"])
            ax.text(16000 * 0.92, 220, "DP ceiling\n(n=16,000)", fontsize=7.5,
                    color=PALETTE["blue"], ha="right")

        # Key annotations per family
        ce_32 = [r for r in summary[(fam_key, "center_expansion")] if r["size"] == 32000][0]["median_ms"]
        man_32 = [r for r in summary[(fam_key, "manacher")] if r["size"] == 32000][0]["median_ms"]
        if fam_key in ("repetitive", "alternating"):
            ratio = ce_32 / man_32
            ax.annotate(
                f"n=32k: CE {ce_32:.1f} ms\nvs Manacher {man_32:.2f} ms ({ratio:.0f}x)",
                xy=(32000, ce_32), xytext=(3600, 2.0),
                fontsize=7.8,
                bbox=dict(boxstyle="round,pad=0.3", facecolor=PALETTE["maroon_tint"],
                          edgecolor=PALETTE["maroon"], lw=0.8),
                arrowprops=dict(arrowstyle="->", color=PALETTE["maroon"], lw=0.9),
            )
        else:
            ax.annotate(
                f"n=32k: CE {ce_32:.3f} ms\nManacher {man_32:.3f} ms",
                xy=(32000, man_32), xytext=(3200, man_32 * 4.2),
                fontsize=7.8,
                bbox=dict(boxstyle="round,pad=0.3", facecolor="#FFFBEB",
                          edgecolor=PALETTE["amber"], lw=0.8),
                arrowprops=dict(arrowstyle="->", color=PALETTE["amber"], lw=0.9),
            )

        ax.set_xticks([50, 100, 250, 500, 1000, 2000, 4000, 8000, 16000, 32000])
        ax.get_xaxis().set_major_formatter(ticker.FuncFormatter(
            lambda x, _: f"{int(x):,}" if x >= 1000 else f"{int(x)}"
        ))
        ax.tick_params(axis="x", labelrotation=30, labelsize=8.5)
        ax.yaxis.set_major_formatter(ticker.FuncFormatter(
            lambda y, _: f"{y:g}" if y >= 0.001 else f"{y:.4f}"
        ))

    axes[1, 0].set_xlabel("Input Length n (log scale)")
    axes[1, 1].set_xlabel("Input Length n (log scale)")
    axes[0, 0].set_ylabel("Median Runtime (ms, log₁₀ scale)")
    axes[1, 0].set_ylabel("Median Runtime (ms, log₁₀ scale)")

    fig.suptitle(
        "Figure 13: Runtime Scaling Across All Four Input Families (Log–Log Scale)",
        fontsize=13.5, fontweight="bold", color=PALETTE["maroon"], y=0.985
    )
    fig.legend(
        handles_for_legend, labels_for_legend,
        loc="upper center", bbox_to_anchor=(0.5, 0.945),
        ncol=2, frameon=True, facecolor=PALETTE["maroon_tint"],
        edgecolor=PALETTE["header_tint"], fontsize=9.0
    )
    fig.text(
        0.5, 0.01,
        "Lines show median of 9 timed trials; shaded bands span [min, max]. "
        "Brute Force capped at n = 1,000; DP capped at empirical ceiling n = 16,000; "
        "Center Expansion & Manacher evaluated to n = 32,000.",
        ha="center", fontsize=8.3, color="#4B5563", style="italic"
    )
    plt.tight_layout(rect=[0.0, 0.03, 1.0, 0.87])
    fig.savefig(os.path.join(FIG_DIR, "fig13_runtime_comparison.png"), dpi=300)
    plt.close(fig)


def plot_fig14_operation_counts(ops_data):
    """Figure 14: Operation-count growth comparison across families."""
    fig, axes = plt.subplots(2, 2, figsize=(13.6, 9.4), dpi=300, sharex=True, sharey=True)
    axes_flat = axes.ravel()

    metric_labels = {
        "brute_force": "Brute Force (char_comparisons)",
        "center_expansion": "Center Expansion (char_comparisons)",
        "dynamic_programming": "Dynamic Programming (valid_cells_computed)",
        "manacher": "Manacher (radius_comparisons)",
    }

    handles_for_legend = []
    labels_for_legend = []

    for idx, (fam_key, fam_title) in enumerate(FAMILIES):
        ax = axes_flat[idx]
        style_axes(ax)

        for algo in ALGO_ORDER:
            rows = ops_data[(fam_key, algo)]
            xs = np.array([r["size"] for r in rows])
            ys = np.array([r["primary_count"] for r in rows])
            st = ALGO_STYLE[algo]
            line, = ax.plot(xs, ys, label=metric_labels[algo], color=st["color"],
                            marker=st["marker"], linestyle=st["ls"],
                            linewidth=st["lw"], markersize=5.2, zorder=st["zorder"])
            if idx == 0:
                handles_for_legend.append(line)
                labels_for_legend.append(metric_labels[algo])

        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_title(fam_title, color=PALETTE["slate"], pad=8)
        ax.set_xticks([50, 100, 250, 500, 1000, 2000, 4000, 8000, 16000, 32000])
        ax.get_xaxis().set_major_formatter(ticker.FuncFormatter(
            lambda x, _: f"{int(x):,}" if x >= 1000 else f"{int(x)}"
        ))
        ax.tick_params(axis="x", labelrotation=30, labelsize=8.5)

        # Annotate exact counts at n=16,000 for CE, DP, Manacher
        ce_16 = [r for r in ops_data[(fam_key, "center_expansion")] if r["size"] == 16000][0]["primary_count"]
        dp_16 = [r for r in ops_data[(fam_key, "dynamic_programming")] if r["size"] == 16000][0]["primary_count"]
        man_16 = [r for r in ops_data[(fam_key, "manacher")] if r["size"] == 16000][0]["primary_count"]
        note = (
            f"@ n=16,000:\n"
            f"DP cells: {dp_16/1e6:.1f}M\n"
            f"CE cmp: {ce_16/1e6:.2f}M\n" if ce_16 >= 1e6 else
            f"@ n=16,000:\n"
            f"DP cells: {dp_16/1e6:.1f}M\n"
            f"CE cmp: {ce_16:,}\n"
        )
        note += f"Manacher cmp: {man_16:,}"
        ax.text(
            0.04, 0.94, note, transform=ax.transAxes, va="top", ha="left",
            fontsize=7.6,
            bbox=dict(boxstyle="round,pad=0.32", facecolor="white",
                      edgecolor="#CBD5E1", alpha=0.92),
        )

    axes[1, 0].set_xlabel("Input Length n (log scale)")
    axes[1, 1].set_xlabel("Input Length n (log scale)")
    axes[0, 0].set_ylabel("Primary Operation Count (log₁₀ scale)")
    axes[1, 0].set_ylabel("Primary Operation Count (log₁₀ scale)")

    fig.suptitle(
        "Figure 14: Instrumented Operation-Count Growth Across Input Families",
        fontsize=13.5, fontweight="bold", color=PALETTE["maroon"], y=0.985
    )
    fig.legend(
        handles_for_legend, labels_for_legend,
        loc="upper center", bbox_to_anchor=(0.5, 0.945),
        ncol=2, frameon=True, facecolor=PALETTE["maroon_tint"],
        edgecolor=PALETTE["header_tint"], fontsize=9.0
    )
    fig.text(
        0.5, 0.01,
        "Collected in a separate un-timed *_counted pass (zero overhead on timed runs). "
        "Units are algorithm-specific (character comparisons vs. DP table cells vs. Manacher sentinel-array radius comparisons).",
        ha="center", fontsize=8.3, color="#4B5563", style="italic"
    )
    plt.tight_layout(rect=[0.0, 0.03, 1.0, 0.87])
    fig.savefig(os.path.join(FIG_DIR, "fig14_operation_counts.png"), dpi=300)
    plt.close(fig)


def plot_fig15_tradeoff_comparison(summary, env):
    """Figure 15: Trade-off comparison at n=4,000 (runtime vs theoretical memory & workload spread)."""
    fig, axes = plt.subplots(1, 2, figsize=(13.6, 5.8), dpi=300)

    # Left panel: Runtime at n=4,000 vs Theoretical Auxiliary Memory Footprint at n=4,000
    ax = axes[0]
    style_axes(ax)

    # Theoretical auxiliary memory in bytes at n = 4,000:
    # Center Expansion: O(1) scalar locals (~48 B)
    # Manacher: O(n) -> two std::vector<int> of size 2n+3 = 8,003 -> 2 * 8003 * 4 = 64,024 B (~62.5 KiB)
    # DP: O(n^2) -> std::vector<std::vector<bool>> bit-packed: n * ceil(n/64)*8 + n*24 = 4000*504 + 96000 = 2,112,000 B (~2.01 MiB)
    mem_bytes_4k = {
        "center_expansion": 48.0,
        "manacher": 2.0 * (2 * 4000 + 3) * 4.0,
        "dynamic_programming": 4000.0 * ((4000 + 63) // 64) * 8.0 + 4000.0 * 24.0,
    }
    risk_notes = {
        "center_expansion": "Center Expansion\nO(1) space (~48 B)\nLow Impl. Risk",
        "manacher": "Manacher\nO(n) space (~62.5 KiB)\nHigh Impl. Risk",
        "dynamic_programming": "DP (bit-packed)\nO(n²) space (~2.01 MiB)\nMedium Impl. Risk",
    }

    for algo in ["center_expansion", "manacher", "dynamic_programming"]:
        x = mem_bytes_4k[algo]
        y_rand = [r for r in summary[("random", algo)] if r["size"] == 4000][0]["median_ms"]
        y_rep = [r for r in summary[("repetitive", algo)] if r["size"] == 4000][0]["median_ms"]
        st = ALGO_STYLE[algo]

        ax.plot([x, x], [y_rand, y_rep], color=st["color"], linewidth=3.0, alpha=0.45, zorder=2)
        ax.scatter([x], [y_rand], color=st["color"], marker="o", s=85, edgecolors="white",
                   linewidth=1.0, zorder=4)
        ax.scatter([x], [y_rep], color=st["color"], marker=st["marker"], s=105, edgecolors=PALETTE["text"],
                   linewidth=0.9, zorder=5)

    # Custom legend for marker meanings (Random vs Repetitive)
    ax.scatter([], [], color=PALETTE["slate"], marker="o", s=70, label="Circle: Family A (Random)")
    ax.scatter([], [], color=PALETTE["slate"], marker="D", s=70, edgecolors=PALETTE["text"],
               label="Shape: Family B (Repetitive)")

    # Direct clean labels
    ce_rep = [r for r in summary[("repetitive", "center_expansion")] if r["size"] == 4000][0]["median_ms"]
    ce_rnd = [r for r in summary[("random", "center_expansion")] if r["size"] == 4000][0]["median_ms"]
    man_rep = [r for r in summary[("repetitive", "manacher")] if r["size"] == 4000][0]["median_ms"]
    dp_rep = [r for r in summary[("repetitive", "dynamic_programming")] if r["size"] == 4000][0]["median_ms"]

    ax.annotate(risk_notes["center_expansion"], xy=(mem_bytes_4k["center_expansion"], ce_rep),
                xytext=(160, ce_rep * 2.2), fontsize=8.2,
                bbox=dict(boxstyle="round,pad=0.3", facecolor="#FFFBEB", edgecolor=PALETTE["amber"]),
                arrowprops=dict(arrowstyle="->", color=PALETTE["amber"], lw=1.0))
    ax.annotate(f"Random: {ce_rnd:.3f} ms",
                xy=(mem_bytes_4k["center_expansion"], ce_rnd), xytext=(150, ce_rnd * 1.4),
                fontsize=7.8, color="#92400E",
                arrowprops=dict(arrowstyle="->", color=PALETTE["amber"], lw=0.8))

    ax.annotate(risk_notes["manacher"] + f"\nAll families: {man_rep:.3f} ms max",
                xy=(mem_bytes_4k["manacher"], man_rep), xytext=(3200, 0.35),
                fontsize=8.2,
                bbox=dict(boxstyle="round,pad=0.3", facecolor=PALETTE["maroon_tint"], edgecolor=PALETTE["maroon"]),
                arrowprops=dict(arrowstyle="->", color=PALETTE["maroon"], lw=1.0))

    ax.annotate(risk_notes["dynamic_programming"] + f"\nRepetitive: {dp_rep:.1f} ms",
                xy=(mem_bytes_4k["dynamic_programming"], dp_rep), xytext=(1.6e5, dp_rep * 1.05),
                ha="center", fontsize=8.2,
                bbox=dict(boxstyle="round,pad=0.3", facecolor="#EFF6FF", edgecolor=PALETTE["blue"]),
                arrowprops=dict(arrowstyle="->", color=PALETTE["blue"], lw=1.0))

    ax.text(
        0.34, 0.04,
        "Brute Force O(n³): excluded at n=4,000\n(~3.0 s projected on Repetitive; O(1) space, Very Low Risk)",
        transform=ax.transAxes, fontsize=7.5, color="#4B5563",
        bbox=dict(boxstyle="round,pad=0.3", facecolor="#F3F4F6", edgecolor="#D1D5DB"),
    )

    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(25, 6e6)
    ax.set_ylim(0.004, 180)
    ax.set_title("Time–Space Trade-Off at n = 4,000 (Random vs. Repetitive)")
    ax.set_xlabel("Theoretical Auxiliary Space Footprint at n = 4,000 (bytes, log scale)")
    ax.set_ylabel("Median Runtime at n = 4,000 (ms, log scale)")
    ax.set_xticks([48, 1024, 65536, 2097152])
    ax.set_xticklabels(["48 B\n(O(1))", "1 KiB", "64 KiB\n(O(n))", "2 MiB\n(O(n²))"])
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda y, _: f"{y:g}"))
    ax.legend(loc="upper left", fontsize=7.8, frameon=True, facecolor="white", edgecolor="#E5E7EB")

    # Right panel: Multi-family runtime spread at n=4,000 (grouped horizontal bars, log scale)
    ax = axes[1]
    style_axes(ax)
    algos_4k = ["manacher", "center_expansion", "dynamic_programming"]
    y_base = np.arange(len(algos_4k))
    bar_h = 0.18
    fam_colors = ["#64748B", PALETTE["maroon"], PALETTE["amber"], PALETTE["blue"]]

    for f_idx, (fam_key, fam_title) in enumerate(FAMILIES):
        vals = [
            [r for r in summary[(fam_key, algo)] if r["size"] == 4000][0]["median_ms"]
            for algo in algos_4k
        ]
        offsets = y_base + (1.5 - f_idx) * bar_h
        bars = ax.barh(offsets, vals, height=bar_h * 0.9, color=fam_colors[f_idx],
                       label=fam_title.split(":")[0] + ": " + fam_title.split(":")[1].strip())
        for bar, v in zip(bars, vals):
            ax.text(v * 1.12, bar.get_y() + bar.get_height() / 2.0,
                    f"{v:.3f} ms" if v < 1.0 else f"{v:.2f} ms",
                    va="center", ha="left", fontsize=7.6, color=PALETTE["text"])

    ax.set_xscale("log")
    ax.set_xlim(0.005, 220)
    ax.set_yticks(y_base)
    ax.set_yticklabels([
        "Manacher\nO(n) time, O(n) space\n[High impl. complexity]",
        "Center Expansion\nO(n²) worst, O(1) space\n[Low impl. complexity]",
        "Dynamic Programming\nO(n²) time, O(n²) space\n[Medium impl. complexity]",
    ], fontsize=8.8)
    ax.xaxis.set_major_formatter(ticker.FuncFormatter(lambda x, _: f"{x:g}"))
    ax.set_xlabel("Median Runtime at n = 4,000 (ms, log scale)")
    ax.set_title("Workload Sensitivity Across Families at n = 4,000")
    ax.legend(loc="lower right", fontsize=7.8, frameon=True, facecolor="white", edgecolor="#E5E7EB")

    fig.suptitle(
        "Figure 15: Algorithm Engineering Trade-Offs — Runtime, Auxiliary Space, Workload Sensitivity & Risk",
        fontsize=13, fontweight="bold", color=PALETTE["maroon"], y=0.98
    )
    fig.text(
        0.5, 0.012,
        "Left: theoretical auxiliary byte footprint at n=4,000 vs. empirical runtime spread (Random to Repetitive). "
        "Right: exact n=4,000 median runtimes across all 4 families.",
        ha="center", fontsize=8.4, color="#4B5563", style="italic"
    )
    plt.tight_layout(rect=[0.0, 0.04, 1.0, 0.93])
    fig.savefig(os.path.join(FIG_DIR, "fig15_tradeoff_comparison.png"), dpi=300)
    plt.close(fig)


def main():
    os.makedirs(FIG_DIR, exist_ok=True)
    setup_rcparams()
    summary = load_summary()
    ops_data = load_ops()
    env = load_env()

    plot_fig03_brute_vs_optimized(summary)
    plot_fig13_runtime_comparison(summary)
    plot_fig14_operation_counts(ops_data)
    plot_fig15_tradeoff_comparison(summary, env)
    print("[plot_benchmarks] Generated fig03, fig13, fig14, fig15 in", FIG_DIR)


if __name__ == "__main__":
    main()
