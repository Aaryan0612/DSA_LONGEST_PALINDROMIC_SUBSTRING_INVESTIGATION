#!/usr/bin/env python3
"""Generate publication-grade 300-DPI algorithm & dry-run diagrams (Fig 1-2, 4-12)."""

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT_DIR = "results/figures"

# Academic maroon/rose palette + consistent dry-run status colors
MAROON = "#800000"
ROSE_LIGHT = "#FBF1F3"
ROSE_HEADER = "#F0D5DA"
SLATE = "#3B3355"
BORDER_DARK = "#4A1A1A"

STATUS = {
    "current":  ("#FFF3CD", "#D97706", "Selected / Current"),
    "updated":  ("#D1FAE5", "#059669", "Updated"),
    "best":     ("#DBEAFE", "#1D4ED8", "Accepted / Best"),
    "rejected": ("#F3F4F6", "#6B7280", "Rejected / Unchanged"),
}


def setup_fig(w, h, title, subtitle=None):
    fig, ax = plt.subplots(figsize=(w, h), dpi=300)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    ax.axis("off")
    if subtitle:
        fig.suptitle(title, fontsize=13.5, fontweight="bold", color=MAROON, y=0.97)
        ax.set_title(subtitle, fontsize=9.8, color=SLATE, pad=8)
    else:
        ax.set_title(title, fontsize=13.5, fontweight="bold", color=MAROON, pad=12)
    return fig, ax


def draw_box(ax, x, y, w, h, text, fc="white", ec=MAROON, lw=1.4,
             tc=SLATE, fs=11, fw="bold", radius=0.06, subtext=None, sub_tc="#555555"):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0.02,rounding_size={radius}",
        facecolor=fc, edgecolor=ec, linewidth=lw
    )
    ax.add_patch(box)
    if subtext is not None:
        ax.text(x + w / 2, y + h * 0.62, text, ha="center", va="center",
                fontsize=fs, fontweight=fw, color=tc, family="monospace")
        ax.text(x + w / 2, y + h * 0.24, subtext, ha="center", va="center",
                fontsize=max(fs - 2.8, 7.2), color=sub_tc, family="monospace")
    else:
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontsize=fs, fontweight=fw, color=tc, family="monospace")
    return box


def draw_legend(ax, x, y, keys=("current", "updated", "best", "rejected"), dx=2.4):
    for idx, k in enumerate(keys):
        fc, ec, label = STATUS[k]
        px = x + idx * dx
        box = FancyBboxPatch(
            (px, y), 0.34, 0.26,
            boxstyle="round,pad=0.01,rounding_size=0.04",
            facecolor=fc, edgecolor=ec, linewidth=1.3
        )
        ax.add_patch(box)
        ax.text(px + 0.44, y + 0.13, label, ha="left", va="center",
                fontsize=8.6, color=SLATE, fontweight="semibold")


def save_fig(fig, filename):
    path = os.path.join(OUT_DIR, filename)
    fig.savefig(path, dpi=300, bbox_inches="tight", pad_inches=0.18, facecolor="white")
    plt.close(fig)
    print(f"Saved {path}")


# ---------------------------------------------------------------------------
# Fig 01: Input indexing, inclusive bounds, Answer struct
# ---------------------------------------------------------------------------
def make_fig01():
    fig, ax = setup_fig(
        10.8, 4.9,
        'Figure 1: Input Indexing, Inclusive Bounds, and Answer Struct ("babad")',
        "0-based ASCII byte indexing, length = end - start + 1, earliest-start tie policy"
    )
    ax.set_xlim(0, 10.8)
    ax.set_ylim(0, 5.2)

    chars = list("babad")
    bx0, by, bw, bh, gap = 0.8, 2.75, 1.05, 0.95, 0.18

    # Index labels and boxes
    for idx, ch in enumerate(chars):
        x = bx0 + idx * (bw + gap)
        ax.text(x + bw / 2, by + bh + 0.26, f"s[{idx}]", ha="center", va="center",
                fontsize=9.5, fontweight="bold", color=MAROON, family="monospace")
        if idx <= 2:
            fc, ec = STATUS["best"][0], STATUS["best"][1]
        else:
            fc, ec = ROSE_LIGHT, MAROON
        draw_box(ax, x, by, bw, bh, f"'{ch}'", fc=fc, ec=ec, lw=1.8, fs=15,
                 subtext=f"byte {ord(ch)}", sub_tc=SLATE)

    # Inclusive span bracket for "bab" [0..2]
    x_start = bx0
    x_end = bx0 + 2 * (bw + gap) + bw
    ax.plot([x_start, x_start, x_end, x_end], [by - 0.15, by - 0.38, by - 0.38, by - 0.15],
            color=STATUS["best"][1], lw=2.0)
    ax.text((x_start + x_end) / 2, by - 0.62,
            'Winning LPS: "bab"   start = 0, end = 2 (inclusive), length = 2 - 0 + 1 = 3',
            ha="center", va="center", fontsize=9.5, fontweight="bold", color=STATUS["best"][1])

    # Tie-candidate bracket for "aba" [1..3]
    x_t0 = bx0 + 1 * (bw + gap)
    x_t1 = bx0 + 3 * (bw + gap) + bw
    ax.plot([x_t0, x_t0, x_t1, x_t1], [by - 0.92, by - 1.12, by - 1.12, by - 0.92],
            color=STATUS["rejected"][1], lw=1.6, linestyle="--")
    ax.text((x_t0 + x_t1) / 2, by - 1.36,
            'Equal-length tie: "aba" [1..3] (len 3) rejected because start 1 > 0',
            ha="center", va="center", fontsize=8.9, color=STATUS["rejected"][1], style="italic")

    # Right side: Answer struct & empty contract card
    card = FancyBboxPatch((7.05, 1.35), 3.55, 2.75,
                          boxstyle="round,pad=0.06,rounding_size=0.1",
                          facecolor=ROSE_LIGHT, edgecolor=MAROON, linewidth=1.6)
    ax.add_patch(card)
    ax.text(8.82, 3.85, "struct Answer", ha="center", va="center",
            fontsize=11, fontweight="bold", color=MAROON, family="monospace")
    ax.text(7.22, 3.32, "int start  = 0;\nint end    = 2; // inclusive\nint length = 3; // end-start+1",
            ha="left", va="center", fontsize=8.4, color=SLATE, family="monospace")
    ax.plot([7.2, 10.45], [2.65, 2.65], color=ROSE_HEADER, lw=1.4)
    ax.text(8.82, 2.38, 'Empty Input Contract ("")', ha="center", va="center",
            fontsize=9.5, fontweight="bold", color=MAROON)
    ax.text(7.22, 1.82, 'Answer{-1, -1, 0}\nextract_substring("", ans) == ""',
            ha="left", va="center", fontsize=8.3, color=SLATE, family="monospace")

    draw_legend(ax, 0.8, 0.28, keys=("best", "rejected"), dx=2.7)
    save_fig(fig, "fig01_input_indexing.png")


# ---------------------------------------------------------------------------
# Fig 02: Brute-force enumeration triangle
# ---------------------------------------------------------------------------
def make_fig02():
    s = "babad"
    n = len(s)
    fig, ax = setup_fig(
        10.8, 5.8,
        'Figure 2: Brute-Force Substring Enumeration Triangle ("babad", n = 5)',
        "Examines all n(n + 1)/2 = 15 substrings without reusing inner palindrome results -> O(n^3) time"
    )
    ax.set_xlim(-0.8, 10.6)
    ax.set_ylim(-0.9, 5.8)

    cell_w, cell_h = 1.18, 0.78
    ox, oy = 0.65, 1.1

    # Headers
    for j in range(n):
        ax.text(ox + j * cell_w + cell_w / 2, oy + n * cell_h + 0.28,
                f"j={j} ('{s[j]}')", ha="center", va="center",
                fontsize=9.2, fontweight="bold", color=MAROON)
    for i in range(n):
        row_y = oy + (n - 1 - i) * cell_h
        ax.text(ox - 0.14, row_y + cell_h / 2, f"i={i} ('{s[i]}')",
                ha="right", va="center", fontsize=9.2, fontweight="bold", color=MAROON)

    for i in range(n):
        for j in range(n):
            cx = ox + j * cell_w
            cy = oy + (n - 1 - i) * cell_h
            if j < i:
                rect = patches.Rectangle((cx, cy), cell_w, cell_h,
                                         facecolor="#FAFAFA", edgecolor="#E5E7EB", lw=0.8)
                ax.add_patch(rect)
                ax.text(cx + cell_w / 2, cy + cell_h / 2, "-", ha="center", va="center",
                        fontsize=10, color="#9CA3AF")
                continue

            sub = s[i:j + 1]
            is_pal = (sub == sub[::-1])
            if (i, j) == (0, 2):
                fc, ec = STATUS["best"][0], STATUS["best"][1]
                tag = "PAL (BEST)"
            elif (i, j) == (1, 3):
                fc, ec = STATUS["current"][0], STATUS["current"][1]
                tag = "PAL (TIE)"
            elif is_pal:
                fc, ec = STATUS["updated"][0], STATUS["updated"][1]
                tag = "PAL"
            else:
                fc, ec = STATUS["rejected"][0], STATUS["rejected"][1]
                tag = "NO"

            rect = patches.Rectangle((cx, cy), cell_w, cell_h, facecolor=fc, edgecolor=ec, lw=1.4)
            ax.add_patch(rect)
            ax.text(cx + cell_w / 2, cy + cell_h * 0.64, f'"{sub}"', ha="center", va="center",
                    fontsize=9.2, fontweight="bold", color=SLATE, family="monospace")
            ax.text(cx + cell_w / 2, cy + cell_h * 0.25, tag, ha="center", va="center",
                    fontsize=7.4, fontweight="bold", color=ec)

    # Right callout panel explaining repeated work
    note = FancyBboxPatch((6.85, 1.35), 3.55, 3.35,
                          boxstyle="round,pad=0.08,rounding_size=0.1",
                          facecolor=ROSE_LIGHT, edgecolor=MAROON, linewidth=1.6)
    ax.add_patch(note)
    ax.text(8.62, 4.42, "Why O(n^3) Time?", ha="center", va="center",
            fontsize=11, fontweight="bold", color=MAROON)
    body = (
        "1. Outer loops pick all 15 (i, j)\n"
        "   pairs: n(n+1)/2 substrings.\n\n"
        "2. Inner while-loop compares\n"
        "   s[left] == s[right] from\n"
        "   scratch for every pair.\n\n"
        '3. Example: checking "babad"\n'
        '   compares (0,4) -> mismatch,\n'
        '   while "aba" (1,3) was checked\n'
        "   separately (no DP reuse).\n\n"
        'Counts ("babad"):\n'
        "  substrings_examined = 15\n"
        "  char_comparisons    = 10"
    )
    ax.text(7.02, 2.82, body, ha="left", va="center", fontsize=8.4, color=SLATE, family="monospace")

    draw_legend(ax, 0.65, -0.35, keys=("best", "current", "updated", "rejected"), dx=2.55)
    save_fig(fig, "fig02_brute_force_enum.png")


# ---------------------------------------------------------------------------
# Fig 04: Odd center expansion on "MADAM"
# ---------------------------------------------------------------------------
def make_fig04():
    fig, ax = setup_fig(
        11.6, 5.7,
        'Figure 4: Odd-Length Center Expansion on "MADAM" (Center i = 2)',
        "Odd center seeds at s[i] (length 1) and expands outward from (L = i - 1, R = i + 1)"
    )
    ax.set_xlim(0, 11.6)
    ax.set_ylim(-0.35, 5.8)

    word = list("MADAM")
    steps = [
        ("Step 0: Seed Odd Center i = 2 ('D')", 4.25, 1, 3, {2: "current"},
         'Initial palindrome "D" [2..2], len = 1;\nprobe L = 1, R = 3'),
        ("Step 1: Compare s[1] == s[3] ('A' == 'A')", 2.50, 0, 4, {1: "updated", 2: "best", 3: "updated"},
         'Match! Expansion #1 -> "ADA" [1..3],\nlen = 3; move L = 0, R = 4'),
        ("Step 2: Compare s[0] == s[4] ('M' == 'M')", 0.75, -1, 5, {0: "best", 1: "best", 2: "best", 3: "best", 4: "best"},
         'Match! Expansion #2 -> L = -1, R = 5 stops;\nlen = R - L - 1 = 5 ("MADAM" [0..4])'),
    ]

    bx0, bw, bh, gap = 1.45, 0.85, 0.62, 0.16
    for title_s, y, L, R, cmap, desc in steps:
        ax.text(0.35, y + bh + 0.25, title_s, ha="left", va="center",
                fontsize=9.8, fontweight="bold", color=MAROON)
        for idx, ch in enumerate(word):
            x = bx0 + idx * (bw + gap)
            st = cmap.get(idx)
            fc, ec = (STATUS[st][0], STATUS[st][1]) if st else (ROSE_LIGHT, "#9CA3AF")
            draw_box(ax, x, y, bw, bh, f"'{ch}'", fc=fc, ec=ec, lw=1.6, fs=12.5,
                     subtext=f"idx {idx}", sub_tc=SLATE)
        # Pointer tags cleanly BELOW boxes so titles never overlap
        if 0 <= L < 5:
            lx = bx0 + L * (bw + gap) + bw / 2
            ax.annotate("L", xy=(lx, y - 0.03), xytext=(lx, y - 0.34),
                        ha="center", va="top", fontsize=9.2, fontweight="bold", color=MAROON,
                        arrowprops=dict(arrowstyle="->", color=MAROON, lw=1.4))
        else:
            ax.text(bx0 - 0.55, y + bh / 2, "L = -1\n(stop)", ha="center", va="center",
                    fontsize=8.2, fontweight="bold", color=MAROON, family="monospace")

        if 0 <= R < 5:
            rx = bx0 + R * (bw + gap) + bw / 2
            ax.annotate("R", xy=(rx, y - 0.03), xytext=(rx, y - 0.34),
                        ha="center", va="top", fontsize=9.2, fontweight="bold", color=MAROON,
                        arrowprops=dict(arrowstyle="->", color=MAROON, lw=1.4))
        else:
            rx_out = bx0 + 5 * (bw + gap) + 0.38
            ax.text(rx_out, y + bh / 2, "R = 5\n(stop)", ha="center", va="center",
                    fontsize=8.2, fontweight="bold", color=MAROON, family="monospace")

        ax.text(7.38, y + bh / 2, desc, ha="left", va="center",
                fontsize=8.4, color=SLATE,
                bbox=dict(boxstyle="round,pad=0.38", fc=ROSE_LIGHT, ec=ROSE_HEADER, lw=1.0))

    draw_legend(ax, 0.35, -0.05, keys=("current", "updated", "best"), dx=2.7)
    save_fig(fig, "fig04_odd_center_expansion.png")


# ---------------------------------------------------------------------------
# Fig 05: Even center expansion on "ABBA"
# ---------------------------------------------------------------------------
def make_fig05():
    fig, ax = setup_fig(
        11.6, 5.7,
        'Figure 5: Even-Length Center Expansion on "ABBA" (Gap Center Between i=1 and i+1=2)',
        "Even center seeds between adjacent indices (L = i, R = i + 1) with initial length 0"
    )
    ax.set_xlim(0, 11.6)
    ax.set_ylim(-0.35, 5.8)

    word = list("ABBA")
    steps = [
        ("Step 0: Seed Even Gap (L = 1, R = 2)", 4.25, 1, 2, {1: "current", 2: "current"},
         "Gap center c = 1.5; no characters\nmatched yet (len = 0)"),
        ("Step 1: Compare s[1] == s[2] ('B' == 'B')", 2.50, 0, 3, {1: "updated", 2: "updated"},
         'Match! Expansion #1 -> "BB" [1..2],\nlen = 2; move L = 0, R = 3'),
        ("Step 2: Compare s[0] == s[3] ('A' == 'A')", 0.75, -1, 4, {0: "best", 1: "best", 2: "best", 3: "best"},
         'Match! Expansion #2 -> L = -1, R = 4 stops;\nlen = R - L - 1 = 4 ("ABBA" [0..3])'),
    ]

    bx0, bw, bh, gap = 1.75, 0.92, 0.62, 0.22
    for title_s, y, L, R, cmap, desc in steps:
        ax.text(0.35, y + bh + 0.25, title_s, ha="left", va="center",
                fontsize=9.8, fontweight="bold", color=MAROON)
        gap_x = bx0 + 1 * (bw + gap) + bw + gap / 2
        ax.plot([gap_x, gap_x], [y - 0.1, y + bh + 0.1], color=MAROON, ls=":", lw=1.6)
        for idx, ch in enumerate(word):
            x = bx0 + idx * (bw + gap)
            st = cmap.get(idx)
            fc, ec = (STATUS[st][0], STATUS[st][1]) if st else (ROSE_LIGHT, "#9CA3AF")
            draw_box(ax, x, y, bw, bh, f"'{ch}'", fc=fc, ec=ec, lw=1.6, fs=12.5,
                     subtext=f"idx {idx}", sub_tc=SLATE)
        if 0 <= L < 4:
            lx = bx0 + L * (bw + gap) + bw / 2
            ax.annotate("L", xy=(lx, y - 0.03), xytext=(lx, y - 0.34),
                        ha="center", va="top", fontsize=9.2, fontweight="bold", color=MAROON,
                        arrowprops=dict(arrowstyle="->", color=MAROON, lw=1.4))
        else:
            ax.text(bx0 - 0.58, y + bh / 2, "L = -1\n(stop)", ha="center", va="center",
                    fontsize=8.2, fontweight="bold", color=MAROON, family="monospace")

        if 0 <= R < 4:
            rx = bx0 + R * (bw + gap) + bw / 2
            ax.annotate("R", xy=(rx, y - 0.03), xytext=(rx, y - 0.34),
                        ha="center", va="top", fontsize=9.2, fontweight="bold", color=MAROON,
                        arrowprops=dict(arrowstyle="->", color=MAROON, lw=1.4))
        else:
            rx_out = bx0 + 4 * (bw + gap) + 0.42
            ax.text(rx_out, y + bh / 2, "R = 4\n(stop)", ha="center", va="center",
                    fontsize=8.2, fontweight="bold", color=MAROON, family="monospace")

        ax.text(7.25, y + bh / 2, desc, ha="left", va="center",
                fontsize=8.4, color=SLATE,
                bbox=dict(boxstyle="round,pad=0.38", fc=ROSE_LIGHT, ec=ROSE_HEADER, lw=1.0))

    draw_legend(ax, 0.35, -0.05, keys=("current", "updated", "best"), dx=2.7)
    save_fig(fig, "fig05_even_center_expansion.png")


# ---------------------------------------------------------------------------
# Helper for clean trace tables (Fig 06 & Fig 07)
# ---------------------------------------------------------------------------
def render_trace_table(filename, title, subtitle, headers, rows, row_statuses, footer_note):
    n_rows = len(rows) + 1
    fig_h = 1.85 + n_rows * 0.46
    fig, ax = setup_fig(11.6, fig_h, title, subtitle)
    ax.set_xlim(0, 11.6)
    ax.set_ylim(-0.65, n_rows * 0.48 + 0.35)

    col_widths = [0.85, 1.35, 0.9, 2.7, 2.0, 1.65, 1.85]
    xs = [0.15]
    for w in col_widths[:-1]:
        xs.append(xs[-1] + w)
    rh = 0.44

    # Header row
    hy = (n_rows - 1) * rh + 0.15
    for c, htext in enumerate(headers):
        rect = patches.Rectangle((xs[c], hy), col_widths[c], rh,
                                 facecolor=MAROON, edgecolor="white", lw=1.2)
        ax.add_patch(rect)
        ax.text(xs[c] + col_widths[c] / 2, hy + rh / 2, htext,
                ha="center", va="center", fontsize=8.8, fontweight="bold", color="white")

    # Data rows
    for r_idx, row in enumerate(rows):
        ry = hy - (r_idx + 1) * rh
        st = row_statuses[r_idx]
        fc, ec, _ = STATUS[st]
        for c, val in enumerate(row):
            cell_fc = fc if c == len(row) - 1 or st in ("best", "current", "updated") else (
                "white" if r_idx % 2 == 0 else ROSE_LIGHT
            )
            rect = patches.Rectangle((xs[c], ry), col_widths[c], rh,
                                     facecolor=cell_fc, edgecolor="#D1D5DB", lw=0.9)
            ax.add_patch(rect)
            txt_color = ec if c == len(row) - 1 else SLATE
            fw = "bold" if c in (0, len(row) - 1) else "normal"
            ax.text(xs[c] + col_widths[c] / 2, ry + rh / 2, val,
                    ha="center", va="center", fontsize=8.2, color=txt_color,
                    fontweight=fw, family="monospace" if c in (1, 3, 4, 5) else "sans-serif")

    ax.text(0.15, -0.08, footer_note, ha="left", va="center",
            fontsize=8.6, color=MAROON, fontweight="bold")
    draw_legend(ax, 0.15, -0.52, keys=("best", "current", "updated", "rejected"), dx=2.65)
    save_fig(fig, filename)


# ---------------------------------------------------------------------------
# Fig 06: Center Expansion trace on "babad" (9 centers)
# ---------------------------------------------------------------------------
def make_fig06():
    headers = ["Ctr #", "Call (L, R)", "Type", "Comparisons", "Candidate [s..e]", "Best After", "Status"]
    rows = [
        ["1", "expand(-1, 1)", "Odd i=0",  "bounds stop (0 cmp)",        '"b" [0..0] (1)',   "{0, 0, 1}", "Updated"],
        ["2", "expand(0, 1)",  "Even 0-1", "'b' != 'a' (1 cmp)",         "len 0 (none)",     "{0, 0, 1}", "Unchanged"],
        ["3", "expand(0, 2)",  "Odd i=1",  "'b'=='b', bounds (1 cmp)",   '"bab" [0..2] (3)', "{0, 2, 3}", "Accepted (Best)"],
        ["4", "expand(1, 2)",  "Even 1-2", "'a' != 'b' (1 cmp)",         "len 0 (none)",     "{0, 2, 3}", "Unchanged"],
        ["5", "expand(1, 3)",  "Odd i=2",  "'a'=='a', 'b'!='d' (2 cmp)", '"aba" [1..3] (3)', "{0, 2, 3}", "Rejected Tie (1>0)"],
        ["6", "expand(2, 3)",  "Even 2-3", "'b' != 'a' (1 cmp)",         "len 0 (none)",     "{0, 2, 3}", "Unchanged"],
        ["7", "expand(2, 4)",  "Odd i=3",  "'b' != 'd' (1 cmp)",         '"a" [3..3] (1)',   "{0, 2, 3}", "Unchanged"],
        ["8", "expand(3, 4)",  "Even 3-4", "'a' != 'd' (1 cmp)",         "len 0 (none)",     "{0, 2, 3}", "Unchanged"],
        ["9", "expand(3, 5)",  "Odd i=4",  "bounds stop (0 cmp)",        '"d" [4..4] (1)',   "{0, 2, 3}", "Unchanged"],
    ]
    statuses = ["updated", "rejected", "best", "rejected", "current", "rejected", "rejected", "rejected", "rejected"]
    render_trace_table(
        "fig06_center_trace_babad.png",
        'Figure 6: Center Expansion Trace on "babad" (2n - 1 = 9 Centers)',
        'centers_visited = 9, char_comparisons = 8, successful_expansions = 2 -> Answer {0, 2, 3} ("bab")',
        headers, rows, statuses,
        'Earliest-start rule: Center #3 sets best = "bab" [0..2]; Center #5 finds equal-length "aba" [1..3] and preserves start = 0.'
    )


# ---------------------------------------------------------------------------
# Fig 07: Center Expansion trace on "cbbd" (7 centers)
# ---------------------------------------------------------------------------
def make_fig07():
    headers = ["Ctr #", "Call (L, R)", "Type", "Comparisons", "Candidate [s..e]", "Best After", "Status"]
    rows = [
        ["1", "expand(-1, 1)", "Odd i=0",  "bounds stop (0 cmp)",        '"c" [0..0] (1)',  "{0, 0, 1}", "Updated"],
        ["2", "expand(0, 1)",  "Even 0-1", "'c' != 'b' (1 cmp)",         "len 0 (none)",    "{0, 0, 1}", "Unchanged"],
        ["3", "expand(0, 2)",  "Odd i=1",  "'c' != 'b' (1 cmp)",         '"b" [1..1] (1)',  "{0, 0, 1}", "Unchanged"],
        ["4", "expand(1, 2)",  "Even 1-2", "'b'=='b', 'c'!='d' (2 cmp)", '"bb" [1..2] (2)', "{1, 2, 2}", "Accepted (Best)"],
        ["5", "expand(1, 3)",  "Odd i=2",  "'b' != 'd' (1 cmp)",         '"b" [2..2] (1)',  "{1, 2, 2}", "Unchanged"],
        ["6", "expand(2, 3)",  "Even 2-3", "'b' != 'd' (1 cmp)",         "len 0 (none)",    "{1, 2, 2}", "Unchanged"],
        ["7", "expand(2, 4)",  "Odd i=3",  "bounds stop (0 cmp)",        '"d" [3..3] (1)',  "{1, 2, 2}", "Unchanged"],
    ]
    statuses = ["updated", "rejected", "rejected", "best", "rejected", "rejected", "rejected"]
    render_trace_table(
        "fig07_center_trace_cbbd.png",
        'Figure 7: Center Expansion Trace on "cbbd" (2n - 1 = 7 Centers)',
        'centers_visited = 7, char_comparisons = 6, successful_expansions = 1 -> Answer {1, 2, 2} ("bb")',
        headers, rows, statuses,
        'Demonstrates why even-gap centers (i, i+1) are essential: all odd centers yield len 1, while Center #4 finds "bb" [1..2].'
    )


# ---------------------------------------------------------------------------
# Fig 08: Complete 5x5 DP table for "babad"
# ---------------------------------------------------------------------------
def make_fig08():
    s = "babad"
    n = len(s)
    dp = [[False] * n for _ in range(n)]
    for i in range(n):
        dp[i][i] = True
    for i in range(n - 1):
        dp[i][i + 1] = (s[i] == s[i + 1])
    for length in range(3, n + 1):
        for i in range(n - length + 1):
            j = i + length - 1
            dp[i][j] = (s[i] == s[j]) and dp[i + 1][j - 1]

    fig, ax = setup_fig(
        10.8, 5.6,
        'Figure 8: Bottom-Up 2D DP Table dp[i][j] for "babad" (5 x 5)',
        "Upper triangle stores 15 valid states (len 1..5); lower triangle unused (-)"
    )
    ax.set_xlim(-0.8, 10.75)
    ax.set_ylim(-0.85, 5.5)

    cw, ch = 1.05, 0.78
    ox, oy = 0.9, 0.95

    for j in range(n):
        ax.text(ox + j * cw + cw / 2, oy + n * ch + 0.25, f"j={j} ('{s[j]}')",
                ha="center", va="center", fontsize=9.5, fontweight="bold", color=MAROON)
    for i in range(n):
        ry = oy + (n - 1 - i) * ch
        ax.text(ox - 0.14, ry + ch / 2, f"i={i} ('{s[i]}')",
                ha="right", va="center", fontsize=9.5, fontweight="bold", color=MAROON)

    for i in range(n):
        for j in range(n):
            cx = ox + j * cw
            cy = oy + (n - 1 - i) * ch
            if j < i:
                rect = patches.Rectangle((cx, cy), cw, ch, facecolor="#F9FAFB", edgecolor="#E5E7EB", lw=0.9)
                ax.add_patch(rect)
                ax.text(cx + cw / 2, cy + ch / 2, "-", ha="center", va="center", fontsize=10, color="#9CA3AF")
                continue

            val = dp[i][j]
            if (i, j) == (0, 2):
                fc, ec = STATUS["best"][0], STATUS["best"][1]
                sub = "BEST [0..2]"
            elif (i, j) == (1, 3):
                fc, ec = STATUS["current"][0], STATUS["current"][1]
                sub = "TIE [1..3]"
            elif val:
                fc, ec = STATUS["updated"][0], STATUS["updated"][1]
                sub = f"len={j-i+1}"
            else:
                fc, ec = STATUS["rejected"][0], STATUS["rejected"][1]
                sub = f"len={j-i+1}"

            rect = patches.Rectangle((cx, cy), cw, ch, facecolor=fc, edgecolor=ec, lw=1.4)
            ax.add_patch(rect)
            ax.text(cx + cw / 2, cy + ch * 0.62, "T" if val else "F", ha="center", va="center",
                    fontsize=12.5, fontweight="bold", color=ec if val else "#6B7280")
            ax.text(cx + cw / 2, cy + ch * 0.23, sub, ha="center", va="center",
                    fontsize=7.3, color=SLATE, family="monospace")

    # Right summary card
    card = FancyBboxPatch((6.48, 1.05), 4.05, 3.65,
                          boxstyle="round,pad=0.08,rounding_size=0.1",
                          facecolor=ROSE_LIGHT, edgecolor=MAROON, lw=1.6)
    ax.add_patch(card)
    ax.text(8.50, 4.42, "DP Execution Summary", ha="center", va="center",
            fontsize=11, fontweight="bold", color=MAROON)
    summary_txt = (
        "Table allocated : 5 x 5 = 25 bools\n"
        "Valid states    : 15 (n(n+1)/2)\n"
        "char_comparisons: 10 (len >= 2)\n"
        "inner_lookups   : 2  ((0,2),(1,3))\n\n"
        "True entries:\n"
        "  len=1: (0,0),(1,1),(2,2),(3,3),(4,4)\n"
        "  len=2: none\n"
        '  len=3: dp[0][2]=T ("bab", start=0)\n'
        '         dp[1][3]=T ("aba", start=1)\n'
        "  len=4,5: all false\n\n"
        "Final Answer: {start=0, end=2, len=3}"
    )
    ax.text(6.62, 2.65, summary_txt, ha="left", va="center",
            fontsize=7.9, color=SLATE, family="monospace")

    draw_legend(ax, 0.9, -0.35, keys=("best", "current", "updated", "rejected"), dx=2.4)
    save_fig(fig, "fig08_dp_table_babad.png")


# ---------------------------------------------------------------------------
# Fig 09: DP dependency diagram
# ---------------------------------------------------------------------------
def make_fig09():
    fig, ax = setup_fig(
        10.6, 5.2,
        'Figure 9: DP Subproblem Dependency & Short-Circuit Behavior ("babad")',
        "dp[i][j] = (s[i] == s[j]) && dp[i + 1][j - 1]   for len >= 3"
    )
    ax.set_xlim(0, 10.6)
    ax.set_ylim(0, 5.2)

    # Panel 1: dp[0][2] -> depends on s[0]==s[2] and dp[1][1]
    p1 = FancyBboxPatch((0.25, 0.95), 4.85, 3.85,
                        boxstyle="round,pad=0.06,rounding_size=0.1",
                        facecolor=ROSE_LIGHT, edgecolor=MAROON, lw=1.5)
    ax.add_patch(p1)
    ax.text(2.67, 4.52, 'Case A: dp[0][2] ("bab", Accepted Best)',
            ha="center", va="center", fontsize=10.2, fontweight="bold", color=MAROON)

    draw_box(ax, 0.55, 3.25, 1.85, 0.78, "s[0] == s[2]", fc=STATUS["updated"][0],
             ec=STATUS["updated"][1], fs=10, subtext="'b' == 'b' (true)")
    draw_box(ax, 2.95, 3.25, 1.85, 0.78, "dp[1][1]", fc=STATUS["updated"][0],
             ec=STATUS["updated"][1], fs=10, subtext='"a" (len 1 = true)')
    draw_box(ax, 1.45, 1.45, 2.45, 0.88, "dp[0][2] = true", fc=STATUS["best"][0],
             ec=STATUS["best"][1], fs=11, subtext='Best = {0, 2, 3} ("bab")')

    ax.annotate("", xy=(2.3, 2.38), xytext=(1.47, 3.22),
                arrowprops=dict(arrowstyle="->", color=STATUS["updated"][1], lw=2.0))
    ax.annotate("", xy=(3.05, 2.38), xytext=(3.87, 3.22),
                arrowprops=dict(arrowstyle="->", color=STATUS["updated"][1], lw=2.0))
    ax.text(2.67, 2.75, "AND", ha="center", va="center", fontsize=9.5, fontweight="bold", color=MAROON)

    # Panel 2: dp[1][3] tie + dp[0][4] short-circuit
    p2 = FancyBboxPatch((5.5, 0.95), 4.85, 3.85,
                        boxstyle="round,pad=0.06,rounding_size=0.1",
                        facecolor=ROSE_LIGHT, edgecolor=MAROON, lw=1.5)
    ax.add_patch(p2)
    ax.text(7.92, 4.52, "Case B: Tie & Short-Circuit Evaluation",
            ha="center", va="center", fontsize=10.2, fontweight="bold", color=MAROON)

    draw_box(ax, 5.8, 3.25, 1.9, 0.78, "s[1] == s[3]", fc=STATUS["updated"][0],
             ec=STATUS["updated"][1], fs=9.8, subtext="'a' == 'a' (true)")
    draw_box(ax, 8.15, 3.25, 1.9, 0.78, "dp[2][2]", fc=STATUS["updated"][0],
             ec=STATUS["updated"][1], fs=9.8, subtext='"b" (len 1 = true)')
    draw_box(ax, 6.1, 2.05, 3.65, 0.68, "dp[1][3] = true (Tie Rejected)", fc=STATUS["current"][0],
             ec=STATUS["current"][1], fs=9.5, subtext="len 3 == 3, but start 1 > 0")
    ax.annotate("", xy=(7.1, 2.76), xytext=(6.75, 3.22),
                arrowprops=dict(arrowstyle="->", color=STATUS["updated"][1], lw=1.8))
    ax.annotate("", xy=(8.6, 2.76), xytext=(9.1, 3.22),
                arrowprops=dict(arrowstyle="->", color=STATUS["updated"][1], lw=1.8))

    draw_box(ax, 5.8, 1.12, 4.25, 0.68, "dp[0][4]: s[0] != s[4] ('b' != 'd')",
             fc=STATUS["rejected"][0], ec=STATUS["rejected"][1], fs=9.2,
             subtext="Short-circuits! inner dp[1][3] is NOT looked up")

    draw_legend(ax, 0.35, 0.25, keys=("best", "current", "updated", "rejected"), dx=2.55)
    save_fig(fig, "fig09_dp_dependency.png")


# ---------------------------------------------------------------------------
# Fig 10: DP filling order by increasing length
# ---------------------------------------------------------------------------
def make_fig10():
    n = 5
    fig, ax = setup_fig(
        10.9, 5.6,
        "Figure 10: DP Diagonal Filling Order (len = 1 .. n, j = i + len - 1, i + len <= n)",
        "Increasing length guarantees dp[i + 1][j - 1] (diagonal len - 2) is already computed"
    )
    ax.set_xlim(-0.8, 10.9)
    ax.set_ylim(-0.6, 5.6)

    cw, ch = 1.02, 0.78
    ox, oy = 0.85, 0.75
    diag_colors = {
        1: ("#DBEAFE", "#1D4ED8"),
        2: ("#D1FAE5", "#059669"),
        3: ("#FFF3CD", "#D97706"),
        4: ("#FCE7F3", "#9D174D"),
        5: ("#F3E8FF", "#6B21A8"),
    }

    for j in range(n):
        ax.text(ox + j * cw + cw / 2, oy + n * ch + 0.24, f"j = {j}",
                ha="center", va="center", fontsize=9.5, fontweight="bold", color=MAROON)
    for i in range(n):
        ry = oy + (n - 1 - i) * ch
        ax.text(ox - 0.14, ry + ch / 2, f"i = {i}",
                ha="right", va="center", fontsize=9.5, fontweight="bold", color=MAROON)

    for i in range(n):
        for j in range(n):
            cx = ox + j * cw
            cy = oy + (n - 1 - i) * ch
            if j < i:
                rect = patches.Rectangle((cx, cy), cw, ch, facecolor="#F9FAFB", edgecolor="#E5E7EB", lw=0.8)
                ax.add_patch(rect)
                continue
            length = j - i + 1
            fc, ec = diag_colors[length]
            rect = patches.Rectangle((cx, cy), cw, ch, facecolor=fc, edgecolor=ec, lw=1.4)
            ax.add_patch(rect)
            ax.text(cx + cw / 2, cy + ch * 0.62, f"len={length}", ha="center", va="center",
                    fontsize=8.8, fontweight="bold", color=ec, family="monospace")
            ax.text(cx + cw / 2, cy + ch * 0.25, f"({i},{j})", ha="center", va="center",
                    fontsize=7.8, color=SLATE, family="monospace")

    # Diagonal traversal arrows (along bottom-left edge of cells to keep text legible)
    for length in (1, 2, 3):
        x0 = ox + (length - 1) * cw + cw * 0.12
        y0 = oy + (n - 1) * ch + ch * 0.12
        steps_d = n - length
        if steps_d > 0:
            x1 = x0 + steps_d * cw
            y1 = y0 - steps_d * ch
            ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                        arrowprops=dict(arrowstyle="->", color=diag_colors[length][1],
                                        lw=1.5, ls="--", alpha=0.65))

    # Arrow from dp[1][1] -> dp[0][2] showing dependency
    ax.annotate("", xy=(ox + 2 * cw + cw * 0.25, oy + 4 * ch + ch * 0.18),
                xytext=(ox + 1 * cw + cw * 0.75, oy + 3 * ch + ch * 0.82),
                arrowprops=dict(arrowstyle="->", color=MAROON, lw=2.2))

    # Right guide card
    card = FancyBboxPatch((6.30, 0.75), 4.4, 3.9,
                          boxstyle="round,pad=0.08,rounding_size=0.1",
                          facecolor=ROSE_LIGHT, edgecolor=MAROON, lw=1.6)
    ax.add_patch(card)
    ax.text(8.50, 4.38, "Loop & Index Derivation", ha="center", va="center",
            fontsize=11, fontweight="bold", color=MAROON)
    guide = (
        "1. Length formula:\n"
        "   len = j - i + 1  ==>  j = i + len - 1\n\n"
        "2. Valid right bound j < n:\n"
        "   i + len - 1 < n  ==>  i + len <= n\n\n"
        "3. Diagonal schedule (n = 5):\n"
        "   len = 1 : 5 base cells (i=0..4)\n"
        "   len = 2 : 4 base cells (i=0..3)\n"
        "   len = 3 : 3 cells (reads len=1)\n"
        "   len = 4 : 2 cells (reads len=2)\n"
        "   len = 5 : 1 cell  (reads len=3)\n\n"
        "Total upper-triangle cells:\n"
        "   5 + 4 + 3 + 2 + 1 = 15 = n(n+1)/2"
    )
    ax.text(6.46, 2.48, guide, ha="left", va="center", fontsize=8.0, color=SLATE, family="monospace")
    save_fig(fig, "fig10_dp_filling_order.png")


# ---------------------------------------------------------------------------
# Fig 11: Manacher collision-safe integer transform ("babad")
# ---------------------------------------------------------------------------
def make_fig11():
    s = "babad"
    n = len(s)
    fig, ax = setup_fig(
        11.6, 5.2,
        'Figure 11: Manacher Collision-Safe Integer-Token Transformation ("babad")',
        "Distinct negative guards (-1, -2) and separator (-3) can never collide with unsigned bytes (0..255)"
    )
    ax.set_xlim(0, 11.6)
    ax.set_ylim(0, 5.3)

    # Top: original string s
    ax.text(0.35, 4.55, "Original string s (n = 5):", ha="left", va="center",
            fontsize=10, fontweight="bold", color=MAROON)
    ox0, obw = 3.2, 0.92
    for k, ch in enumerate(s):
        x = ox0 + k * 1.15
        draw_box(ax, x, 4.15, obw, 0.72, f"'{ch}'", fc=ROSE_LIGHT, ec=MAROON, fs=12,
                 subtext=f"s[{k}]={ord(ch)}", sub_tc=SLATE)

    # Middle: transformed vector<int> t (size 2n+3 = 13)
    ax.text(0.35, 3.42, "Transformed std::vector<int> t (m = 2n + 3 = 13):", ha="left", va="center",
            fontsize=10, fontweight="bold", color=MAROON)

    tokens = [(-1, "L-Guard"), (-3, "sep")]
    for k, ch in enumerate(s):
        tokens.append((ord(ch), f"'{ch}'"))
        tokens.append((-3, "sep"))
    tokens.append((-2, "R-Guard"))

    tx0, tbw, tbh, tgap = 0.3, 0.77, 0.92, 0.08
    ty = 2.0
    for idx, (val, lbl) in enumerate(tokens):
        x = tx0 + idx * (tbw + tgap)
        ax.text(x + tbw / 2, ty + tbh + 0.2, f"t[{idx}]", ha="center", va="center",
                fontsize=8.0, fontweight="bold", color=SLATE, family="monospace")
        if val in (-1, -2):
            fc, ec, tc = MAROON, BORDER_DARK, "white"
            sub_tc = "#FDE68A"
        elif val == -3:
            fc, ec, tc = ROSE_HEADER, MAROON, MAROON
            sub_tc = SLATE
        else:
            fc, ec, tc = STATUS["best"][0], STATUS["best"][1], STATUS["best"][1]
            sub_tc = SLATE
        draw_box(ax, x, ty, tbw, tbh, str(val), fc=fc, ec=ec, tc=tc, fs=10.5,
                 subtext=lbl, sub_tc=sub_tc, radius=0.05)

    # Bottom explanation boxes
    c1 = FancyBboxPatch((0.3, 0.3), 5.3, 1.3, boxstyle="round,pad=0.06,rounding_size=0.08",
                        facecolor=ROSE_LIGHT, edgecolor=MAROON, lw=1.4)
    ax.add_patch(c1)
    ax.text(2.95, 1.35, "Unified Centers (Indices 2 .. 2n = 2 .. 10)", ha="center", va="center",
            fontsize=9.6, fontweight="bold", color=MAROON)
    ax.text(0.48, 0.76,
            "• Even indices (2, 4, 6, 8, 10) -> Odd-length centers at s[k] (t[2k+2])\n"
            "• Odd indices  (3, 5, 7, 9)     -> Even-length gap centers (-3)\n"
            "• Total interior centers = 2n - 1 = 9; t[1], t[11] always have P = 0",
            ha="left", va="center", fontsize=8.3, color=SLATE)

    c2 = FancyBboxPatch((5.85, 0.3), 5.45, 1.3, boxstyle="round,pad=0.06,rounding_size=0.08",
                        facecolor=ROSE_LIGHT, edgecolor=MAROON, lw=1.4)
    ax.add_patch(c2)
    ax.text(8.57, 1.35, "Why Integer Tokens Are Collision-Safe", ha="center", va="center",
            fontsize=9.6, fontweight="bold", color=MAROON)
    ax.text(6.02, 0.76,
            "• Widened via static_cast<unsigned char>(s[k]) -> bytes map to 0..255\n"
            "• Guards (-1, -2) & separator (-3) are strictly negative (< 0)\n"
            "• Any ASCII input ('#', '$', '\\0', 0xFF) is safe; -1 != -2 stops loops",
            ha="left", va="center", fontsize=8.1, color=SLATE)

    save_fig(fig, "fig11_manacher_transform.png")


# ---------------------------------------------------------------------------
# Fig 12: Manacher mirror reuse, R advancement, and index conversion
# ---------------------------------------------------------------------------
def make_fig12():
    fig, ax = setup_fig(
        11.6, 6.4,
        'Figure 12: Manacher Mirror Reuse, R Advancement, and Index Conversion ("babad")',
        "Snapshot at i = 6 (C = 4, R = 7): mirror reuse P[6] >= min(R - i, P[mir]) = 1, then expands R -> 9"
    )
    ax.set_xlim(0, 11.6)
    ax.set_ylim(-0.2, 6.55)

    tokens = ["-1", "-3", "'b'", "-3", "'a'", "-3", "'b'", "-3", "'a'", "-3", "'d'", "-3", "-2"]
    p_vals = [0, 0, 1, 0, 3, 0, 3, 0, 1, 0, 1, 0, 0]

    tx0, tbw, tbh, tgap = 0.3, 0.77, 0.62, 0.08
    ty_t = 4.35
    ty_p = 3.52

    ax.text(0.3, 6.18, "Transformed array t[0..12] and final radius array P[0..12]:",
            ha="left", va="center", fontsize=9.8, fontweight="bold", color=MAROON)

    for idx, tok in enumerate(tokens):
        x = tx0 + idx * (tbw + tgap)
        ax.text(x + tbw / 2, ty_t + tbh + 0.16, str(idx), ha="center", va="center",
                fontsize=8.2, fontweight="bold", color=SLATE, family="monospace")

        if idx == 4:
            fc, ec = STATUS["best"][0], STATUS["best"][1]       # C = 4
        elif idx == 2:
            fc, ec = STATUS["updated"][0], STATUS["updated"][1] # mir = 2
        elif idx == 6:
            fc, ec = STATUS["current"][0], STATUS["current"][1] # i = 6
        elif 1 <= idx <= 9:
            fc, ec = ROSE_LIGHT, MAROON
        else:
            fc, ec = "#F3F4F6", "#9CA3AF"

        draw_box(ax, x, ty_t, tbw, tbh, tok, fc=fc, ec=ec, fs=9.5, radius=0.04)
        draw_box(ax, x, ty_p, tbw, 0.56, f"P={p_vals[idx]}", fc=fc, ec=ec, fs=8.8, radius=0.04)

    # Brackets showing active palindrome around C=4 [1..7]
    x_l4 = tx0 + 1 * (tbw + tgap)
    x_r4 = tx0 + 7 * (tbw + tgap) + tbw
    ax.plot([x_l4, x_l4, x_r4, x_r4], [ty_p - 0.12, ty_p - 0.28, ty_p - 0.28, ty_p - 0.12],
            color=STATUS["best"][1], lw=1.8)
    ax.text((x_l4 + x_r4) / 2, ty_p - 0.45,
            'Previous window: C = 4, R = 7, P[4] = 3 -> "bab" [0..2]',
            ha="center", va="center", fontsize=8.8, fontweight="bold", color=STATUS["best"][1])

    # Mirror arrow between mir=2 and i=6 across C=4 cleanly positioned below section title
    x_mir = tx0 + 2 * (tbw + tgap) + tbw / 2
    x_i6 = tx0 + 6 * (tbw + tgap) + tbw / 2
    ax.annotate("", xy=(x_i6, ty_t + tbh + 0.34), xytext=(x_mir, ty_t + tbh + 0.34),
                arrowprops=dict(arrowstyle="<->", color=MAROON, lw=1.6, connectionstyle="arc3,rad=-0.16"))
    ax.text((x_mir + x_i6) / 2, ty_t + tbh + 0.74,
            "mir = 2*C - i = 2*4 - 6 = 2  (P[2] = 1)",
            ha="center", va="center", fontsize=8.8, fontweight="bold", color=MAROON)

    # Bottom step-by-step trace cards
    card1 = FancyBboxPatch((0.3, 0.58), 5.45, 2.28,
                           boxstyle="round,pad=0.07,rounding_size=0.09",
                           facecolor=ROSE_LIGHT, edgecolor=MAROON, lw=1.5)
    ax.add_patch(card1)
    ax.text(3.02, 2.63, "Step-by-Step at i = 6 ('b')", ha="center", va="center",
            fontsize=10.2, fontweight="bold", color=MAROON)
    t1 = (
        "1. Since i < R (6 < 7), compute mirror:\n"
        "   mir = 2*C - i = 2 -> P[2] = 1, R - i = 1\n"
        "   P[6] = min(1, 1) = 1  (free reuse!)\n\n"
        "2. Expand past R = 7:\n"
        "   t[4]=='a' == t[8]=='a' -> P[6] = 2 (R -> 8)\n"
        "   t[3]==-3  == t[9]==-3  -> P[6] = 3 (R -> 9)\n"
        "   t[2]=='b' != t[10]=='d' -> stop!\n\n"
        "3. i + P[6] = 9 > 7 -> update C = 6, R = 9"
    )
    ax.text(0.48, 1.54, t1, ha="left", va="center", fontsize=8.1, color=SLATE, family="monospace")

    card2 = FancyBboxPatch((6.0, 0.58), 5.3, 2.28,
                           boxstyle="round,pad=0.07,rounding_size=0.09",
                           facecolor=ROSE_LIGHT, edgecolor=MAROON, lw=1.5)
    ax.add_patch(card2)
    ax.text(8.65, 2.63, "Index Conversion & Amortized O(n)", ha="center", va="center",
            fontsize=10.2, fontweight="bold", color=MAROON)
    t2 = (
        "Original bounds from (i, P[i]):\n"
        "  length = P[i]\n"
        "  start  = (i - P[i] - 1) / 2\n"
        "  end    = start + length - 1\n\n"
        '  At i=4, P[4]=3: start=(4-3-1)/2=0 -> "bab" [0..2]\n'
        '  At i=6, P[6]=3: start=(6-3-1)/2=1 -> "aba" [1..3]\n'
        "  Tie policy keeps start=0 -> {0, 2, 3}.\n\n"
        "Why O(n)? Every successful expansion advances R\n"
        "monotonically up to 2n + 1 (<= 4n comparisons)."
    )
    ax.text(6.16, 1.54, t2, ha="left", va="center", fontsize=8.0, color=SLATE, family="monospace")

    draw_legend(ax, 0.3, 0.08, keys=("best", "updated", "current", "rejected"), dx=2.7)
    save_fig(fig, "fig12_manacher_mirror_radius.png")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    make_fig01()
    make_fig02()
    make_fig04()
    make_fig05()
    make_fig06()
    make_fig07()
    make_fig08()
    make_fig09()
    make_fig10()
    make_fig11()
    make_fig12()


if __name__ == "__main__":
    main()
