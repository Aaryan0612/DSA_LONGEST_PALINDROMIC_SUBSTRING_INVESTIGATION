#!/usr/bin/env python3
"""Build presentation/CASE_STUDY_73_PRESENTATION.pptx (strictly 4 slides)."""

import csv
import json
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, SCRIPT_DIR)

from ooxml_builder import (  # noqa: E402
    PptxBuilder,
    SlideParagraphSpec,
    SlideRunSpec,
    validate_ooxml_archive,
)

MAROON = "800000"
ROSE_LIGHT = "FBF1F3"
ROSE_HEADER = "F0D5DA"
SLATE = "3B3355"
INK = "1F2937"
MUTED = "4B5563"
WHITE = "FFFFFF"
BORDER_ROSE = "D1B3B9"


def load_benchmark_highlights():
    """Dynamically load benchmark metrics if available; never fabricate missing data."""
    summary_path = os.path.join(ROOT_DIR, "results", "benchmark_summary.csv")
    env_path = os.path.join(ROOT_DIR, "results", "environment.json")

    info = {
        "available": False,
        "compiler": "Apple clang 21.0.0 (-O2)",
        "dp_max_n": "[PENDING]",
        "lines": [
            "Benchmark results: [PENDING Phase 5 completion]",
            "Run benchmarks/run_benchmarks.sh and re-run this script to populate.",
        ],
    }

    dp_rss_mib = None
    if os.path.exists(env_path):
        try:
            with open(env_path, "r", encoding="utf-8") as f:
                env = json.load(f)
            tc = env.get("toolchain", {})
            host = env.get("host", {})
            comp = tc.get("compiler_version") or env.get("compiler")
            cpu = host.get("cpu_brand")
            if comp and cpu:
                info["compiler"] = f"{comp}, {cpu}"
            elif comp:
                info["compiler"] = str(comp)
            bcfg = env.get("benchmark_config", {})
            if bcfg.get("empirical_max_practical_dp_size"):
                info["dp_max_n"] = f"n = {int(bcfg['empirical_max_practical_dp_size']):,}"
            for probe in env.get("isolated_memory_probes", []):
                if (probe.get("algorithm") == "dynamic_programming"
                        and probe.get("size") == bcfg.get("empirical_max_practical_dp_size")):
                    dp_rss_mib = probe.get("isolated_max_rss_mib")
        except Exception:
            pass

    if not os.path.exists(summary_path):
        return info

    rows = []
    try:
        with open(summary_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                if r.get("median_us") and r.get("algorithm") and r.get("size"):
                    rows.append(r)
    except Exception:
        return info

    if not rows:
        return info

    by_key = {}
    dp_sizes = set()
    max_sizes = set()
    for r in rows:
        try:
            fam = r["family"].strip()
            sz = int(r["size"])
            alg = r["algorithm"].strip()
            med_us = float(r["median_us"])
            by_key[(fam, sz, alg)] = med_us
            max_sizes.add(sz)
            if alg == "dynamic_programming":
                dp_sizes.add(sz)
        except Exception:
            continue

    if not by_key:
        return info

    info["available"] = True
    if dp_sizes:
        info["dp_max_n"] = f"n = {max(dp_sizes):,}"

    def fmt_us(val):
        if val is None:
            return "N/A"
        if val >= 1000.0:
            return f"{val / 1000.0:.2f} ms"
        return f"{val:.1f} us"

    bullets = []
    # Check n=4000 common size across random & repetitive
    if ("random", 4000, "manacher") in by_key:
        c_r = by_key.get(("random", 4000, "center_expansion"))
        d_r = by_key.get(("random", 4000, "dynamic_programming"))
        m_r = by_key.get(("random", 4000, "manacher"))
        bullets.append(
            f"Random n=4,000 median: Center {fmt_us(c_r)}, Manacher {fmt_us(m_r)}, DP {fmt_us(d_r)}."
        )

    if ("repetitive", 4000, "manacher") in by_key:
        c_p = by_key.get(("repetitive", 4000, "center_expansion"))
        d_p = by_key.get(("repetitive", 4000, "dynamic_programming"))
        m_p = by_key.get(("repetitive", 4000, "manacher"))
        speedup = (c_p / m_p) if (c_p and m_p and m_p > 0) else None
        sp_txt = f" ({speedup:.0f}x faster than Center)" if speedup else ""
        bullets.append(
            f"Repetitive n=4,000 median: Manacher {fmt_us(m_p)}{sp_txt}, Center {fmt_us(c_p)}, DP {fmt_us(d_p)}."
        )

    # Extended repetitive (e.g., 32000 or max size)
    ext_sizes = sorted(s for s in max_sizes if ("repetitive", s, "manacher") in by_key and ("repetitive", s, "center_expansion") in by_key)
    if ext_sizes:
        s_top = ext_sizes[-1]
        c_top = by_key[("repetitive", s_top, "center_expansion")]
        m_top = by_key[("repetitive", s_top, "manacher")]
        bullets.append(
            f"Repetitive n={s_top:,}: Manacher {fmt_us(m_top)} vs Center {fmt_us(c_top)} ({c_top / m_top:.0f}x gap)."
        )

    if dp_sizes:
        s_dp = max(dp_sizes)
        d_top = by_key.get(("random", s_dp, "dynamic_programming")) or by_key.get(("repetitive", s_dp, "dynamic_programming"))
        rss_txt = f", {dp_rss_mib:.2f} MiB isolated RSS" if dp_rss_mib is not None else ""
        bullets.append(
            f"Max practical DP size: n={s_dp:,} (median {fmt_us(d_top)} random{rss_txt})."
        )

    if not bullets:
        bullets.append(f"Loaded {len(rows)} benchmark summary rows from results/benchmark_summary.csv.")

    info["lines"] = bullets
    return info


def add_chrome(slide, slide_num: int, title: str, subtitle: str) -> None:
    # Top maroon banner
    slide.add_rect(0.0, 0.0, 13.333, 0.92, fill_hex=MAROON)
    slide.add_textbox(
        0.45, 0.08, 12.4, 0.46,
        [SlideParagraphSpec([SlideRunSpec(title, bold=True, size_pt=21.5, color=WHITE)], space_after_pt=0)],
        pad_in=(0.0, 0.0, 0.0, 0.0),
    )
    slide.add_textbox(
        0.45, 0.54, 12.4, 0.30,
        [SlideParagraphSpec([SlideRunSpec(subtitle, italic=True, size_pt=11.0, color=ROSE_HEADER)], space_after_pt=0)],
        pad_in=(0.0, 0.0, 0.0, 0.0),
    )
    # Bottom footer bar
    slide.add_rect(0.0, 7.12, 13.333, 0.38, fill_hex=ROSE_LIGHT, line_hex=ROSE_HEADER, line_pt=0.75)
    slide.add_textbox(
        0.45, 7.16, 9.5, 0.28,
        [SlideParagraphSpec([
            SlideRunSpec("Case Study 73: Longest Palindromic Substring Investigation  |  DSA-II (B.Tech CSE)",
                         size_pt=9.5, color=MAROON)
        ], space_after_pt=0)],
        pad_in=(0.0, 0.0, 0.0, 0.0),
    )
    slide.add_textbox(
        11.2, 7.16, 1.7, 0.28,
        [SlideParagraphSpec([
            SlideRunSpec(f"Slide {slide_num} of 4", bold=True, size_pt=9.5, color=MAROON)
        ], align="r", space_after_pt=0)],
        pad_in=(0.0, 0.0, 0.0, 0.0),
    )


def p_bullet(lead: str, body: str, size_pt: float = 11.5, space_after: float = 4.0) -> SlideParagraphSpec:
    return SlideParagraphSpec(
        [
            SlideRunSpec(lead, bold=True, size_pt=size_pt, color=INK),
            SlideRunSpec(body, size_pt=size_pt, color=INK),
        ],
        bullet=True,
        space_after_pt=space_after,
    )


def build_deck(out_path: str) -> None:
    bench = load_benchmark_highlights()
    deck = PptxBuilder(title="Case Study 73 — Longest Palindromic Substring Investigation")

    # =========================================================================
    # SLIDE 1: Problem and Constraints
    # =========================================================================
    s1 = deck.add_slide()
    add_chrome(
        s1, 1,
        "1. Problem Statement, Computational Contract & Constraints",
        "Case Study 73 — Formal specification, deterministic tie-breaking, and external problem comparison"
    )

    # Left top: Problem & Output Contract
    s1.add_textbox(
        0.45, 1.10, 6.25, 2.75,
        [
            SlideParagraphSpec([SlideRunSpec("Formal Problem & Output Contract", bold=True, size_pt=14.0, color=MAROON)], space_after_pt=6),
            p_bullet("Input: ", "Single complete ASCII line s (0 <= n, via std::getline); case-sensitive, spaces & punctuation preserved.", 11.2),
            p_bullet("Output Struct: ", "Answer { int start; int end; int length; } with 0-based inclusive end (length = end - start + 1).", 11.2),
            p_bullet("Empty String: ", 's = "" returns {-1, -1, 0} and extracted substring "".', 11.2),
            p_bullet("Earliest-Start Tie Rule: ", 'Maximize length; on ties, keep smallest start. Example: "babad" -> "bab" {0, 2, 3} (beats "aba" {1, 3, 3}).', 11.2),
        ],
        fill_hex=ROSE_LIGHT, line_hex=MAROON, line_pt=1.25, rounded=True, pad_in=(0.14, 0.14, 0.10, 0.10)
    )

    # Left bottom: External References & Substring vs Subsequence
    s1.add_textbox(
        0.45, 4.02, 6.25, 2.92,
        [
            SlideParagraphSpec([SlideRunSpec("External References & Substring vs. Subsequence", bold=True, size_pt=14.0, color=MAROON)], space_after_pt=6),
            p_bullet("LeetCode #5: ", "1 <= |s| <= 1000, digits/English letters only, any longest tie accepted. Our contract adds n=0, full ASCII, & deterministic earliest-start ties.", 11.0),
            p_bullet("HackerRank (Build a Palindrome): ", "Two-string concatenation (s = a_sub + b_sub) with lexicographically smallest tie rule.", 11.0),
            p_bullet("Substring vs. Subsequence: ", 'Substrings must be contiguous ("abca" -> "a", len 1). Subsequences allow deletions ("abca" -> "aba", len 3).', 11.0),
            p_bullet("Scope Boundary: ", "Byte-for-byte ASCII reversal; multi-byte UTF-8 grapheme clusters are explicitly out of scope.", 11.0),
        ],
        fill_hex=WHITE, line_hex=SLATE, line_pt=1.25, rounded=True, pad_in=(0.14, 0.14, 0.10, 0.10)
    )

    # Right side: Fig 01 + Summary box
    fig01 = os.path.join(ROOT_DIR, "results", "figures", "fig01_input_indexing.png")
    if os.path.exists(fig01):
        s1.add_rect(6.88, 1.10, 6.00, 3.35, fill_hex=WHITE, line_hex=BORDER_ROSE, line_pt=1.0, rounded=True)
        s1.add_image(fig01, 6.95, 1.16, 5.86, 3.23)

    s1.add_textbox(
        6.88, 4.62, 6.00, 2.32,
        [
            SlideParagraphSpec([SlideRunSpec("Key Contract Guarantees", bold=True, size_pt=13.5, color=MAROON)], space_after_pt=6),
            p_bullet("Exact Indexing: ", "Validates 0 <= start <= end < n and s[start..end] == reverse(s[start..end]).", 11.0),
            p_bullet("Whitespace & Symbols: ", '"a b a" -> "a b a" (len 5); "Aa" -> "A" {0, 0, 1} (case-sensitive).', 11.0),
            p_bullet("Zero Copy Search: ", "Search routines inspect indices only; substr() runs once at output.", 11.0),
        ],
        fill_hex=ROSE_LIGHT, line_hex=MAROON, line_pt=1.25, rounded=True, pad_in=(0.14, 0.14, 0.10, 0.10)
    )

    # =========================================================================
    # SLIDE 2: Algorithm Design
    # =========================================================================
    s2 = deck.add_slide()
    add_chrome(
        s2, 2,
        "2. Algorithm Design & Complexity Progression",
        "From O(n^3) Brute Force baseline to O(n) Manacher's Algorithm (no full code listings)"
    )

    s2.add_table(
        0.45, 1.10, 12.43, 2.85,
        ["Algorithm", "Core Mechanism", "Time (Best / Worst)", "Aux Space", "Key Design Invariant"],
        [
            ["Alg 0: Brute Force", "Enumerate all n(n+1)/2 pairs (i,j); two-pointer inward check", "O(n^2) / O(n^3)", "O(1)", "Index-only check; zero substring copies (baseline)"],
            ["Alg 1: Center Expansion", "Expand outward from 2n - 1 centers (n odd + n-1 even)", "O(n) / O(n^2)", "O(1)", "Zero heap allocation; early mismatch on random text"],
            ["Alg 2: Bottom-Up DP", "Fill dp[i][j] by length: j = i + len - 1, i + len <= n", "O(n^2) / O(n^2)", "O(n^2)", "Reuses dp[i+1][j-1]; quadratic table memory wall"],
            ["Alg 3: Manacher", "2n + 3 int-token array; mirror reuse min(R - i, P[mir])", "O(n) / O(n)", "O(n)", "Sentinels (-1,-2,-3) + unsigned char (0..255) safety"],
        ],
        col_widths_in=[2.15, 4.10, 1.85, 1.15, 3.18],
        header_fill=MAROON,
        stripe_fill=ROSE_LIGHT,
        font_pt=10.5,
    )

    s2.add_textbox(
        0.45, 4.15, 6.08, 2.78,
        [
            SlideParagraphSpec([SlideRunSpec("Before -> After Optimization Story", bold=True, size_pt=13.5, color=MAROON)], space_after_pt=6),
            p_bullet("Brute Force -> Center Expansion: ", "Eliminates inner substring re-verification by expanding symmetrically around 2n - 1 centers (cuts O(n^3) to O(n^2) while keeping O(1) space).", 11.0),
            p_bullet("Center Expansion -> DP: ", "Trades O(n^2) table space to guarantee O(1) subproblem lookup dp[i+1][j-1], avoiding worst-case re-scans.", 11.0),
            p_bullet("DP -> Manacher: ", "Exploits palindrome mirror symmetry inside [2C - R, R] so R advances at most 2n+1 steps, achieving strict O(n) time and O(n) space.", 11.0),
        ],
        fill_hex=ROSE_LIGHT, line_hex=MAROON, line_pt=1.25, rounded=True, pad_in=(0.14, 0.14, 0.10, 0.10)
    )

    s2.add_textbox(
        6.78, 4.15, 6.10, 2.78,
        [
            SlideParagraphSpec([SlideRunSpec("Manacher Correctness & Collision Safety", bold=True, size_pt=13.5, color=MAROON)], space_after_pt=6),
            p_bullet("Integer Token Mapping: ", "Guards -1 (left), -2 (right), and separator -3 are strictly negative; input bytes cast via unsigned char to 0..255 (safe for '#', '$', '\\0', 0xFF).", 11.0),
            p_bullet("Amortized O(n) Bound: ", "Each successful expansion strictly increments right boundary R <= 2n + 1; at most 1 failed check per center -> <= 4n total comparisons.", 11.0),
            p_bullet("Original Coordinate Map: ", "For center i and radius P[i], cand_len = P[i] and cand_start = (i - P[i] - 1) / 2; earliest-start tie rule preserved.", 11.0),
        ],
        fill_hex=WHITE, line_hex=SLATE, line_pt=1.25, rounded=True, pad_in=(0.14, 0.14, 0.10, 0.10)
    )

    # =========================================================================
    # SLIDE 3: Implementation and Experimental Evidence
    # =========================================================================
    s3 = deck.add_slide()
    add_chrome(
        s3, 3,
        "3. C++17 Implementation, Validation & Benchmark Evidence",
        f"Zero-overhead template<bool CountOps> instrumentation, ASan/UBSan checks, and {bench['compiler']}"
    )

    # Left top: C++17 Architecture & Validation
    s3.add_textbox(
        0.45, 1.10, 5.65, 2.65,
        [
            SlideParagraphSpec([SlideRunSpec("C++17 Architecture & Validation (100% Pass)", bold=True, size_pt=13.2, color=MAROON)], space_after_pt=5),
            p_bullet("Zero-Overhead Timing: ", "Internal template<bool CountOps> + if constexpr compiles out all counter branches in timed paths; *_counted feeds operation_counts.csv.", 10.6),
            p_bullet("Deterministic & Sentinel Tests: ", "43 CSV cases x 8 variants (344 checks) + 11 byte-collision cases ('#', '\\0', 0xFF) -> 0 failures.", 10.6),
            p_bullet("Exhaustive & Randomized: ", "All 8,191 binary strings (n=0..12) + 1,380 seeded random/adversarial cases (n <= 1000) -> 0 failures.", 10.6),
            p_bullet("Clean Sanitizers: ", "clang++ -std=c++17 -Wall -Wextra -Wpedantic -Werror + ASan/UBSan -> 0 warnings, 0 findings.", 10.6),
        ],
        fill_hex=ROSE_LIGHT, line_hex=MAROON, line_pt=1.25, rounded=True, pad_in=(0.12, 0.12, 0.08, 0.08)
    )

    # Left bottom: Experimental Findings (dynamically populated from benchmark_summary.csv)
    bench_pars = [
        SlideParagraphSpec([SlideRunSpec("Measured Benchmark Highlights", bold=True, size_pt=13.2, color=MAROON)], space_after_pt=5)
    ]
    for line in bench["lines"][:4]:
        bench_pars.append(SlideParagraphSpec([SlideRunSpec(line, size_pt=10.4, color=INK)], bullet=True, space_after_pt=4.0))

    s3.add_textbox(
        0.45, 3.92, 5.65, 3.02,
        bench_pars,
        fill_hex=WHITE, line_hex=SLATE, line_pt=1.25, rounded=True, pad_in=(0.12, 0.12, 0.08, 0.08)
    )

    # Right side: Runtime chart (fig13) + Algorithm visual (fig12 or fig08)
    fig13 = os.path.join(ROOT_DIR, "results", "figures", "fig13_runtime_comparison.png")
    fig12 = os.path.join(ROOT_DIR, "results", "figures", "fig12_manacher_mirror_radius.png")

    s3.add_rect(6.28, 1.10, 6.60, 3.30, fill_hex=WHITE, line_hex=BORDER_ROSE, line_pt=1.0, rounded=True)
    if os.path.exists(fig13):
        s3.add_image(fig13, 6.34, 1.14, 6.48, 3.20)
    else:
        s3.add_textbox(
            6.45, 2.20, 6.26, 0.9,
            [SlideParagraphSpec([SlideRunSpec("[PENDING: results/figures/fig13_runtime_comparison.png]", italic=True, size_pt=12, color=MUTED)], align="c")],
        )

    s3.add_rect(6.28, 4.52, 6.60, 2.42, fill_hex=WHITE, line_hex=BORDER_ROSE, line_pt=1.0, rounded=True)
    if os.path.exists(fig12):
        s3.add_image(fig12, 6.34, 4.56, 6.48, 2.34)

    # =========================================================================
    # SLIDE 4: Findings and Recommendation
    # =========================================================================
    s4 = deck.add_slide()
    add_chrome(
        s4, 4,
        "4. Key Findings, Limitations & Deliverable Links",
        "Practical algorithm-selection guide, empirical constraints, and clickable project artifacts"
    )

    # Left top: Selection Recommendation
    s4.add_textbox(
        0.45, 1.10, 6.25, 2.75,
        [
            SlideParagraphSpec([SlideRunSpec("Practical Algorithm Recommendation", bold=True, size_pt=13.8, color=MAROON)], space_after_pt=6),
            p_bullet("Default Production Choice (Manacher): ", "Optimal O(n) worst-case time across all 4 families; immune to repetitive \"aaaa...\" quadratic degradation.", 11.0),
            p_bullet("Minimal-Memory Alternative (Center Expansion): ", "Preferred when n is small/random and zero heap allocation (O(1) aux space) outweighs worst-case risk.", 11.0),
            p_bullet("Why Avoid DP & Brute Force: ", f"DP hits an O(n^2) memory & allocation ceiling (tested up to {bench['dp_max_n']}); Brute Force is strictly an O(n^3) verification baseline.", 11.0),
        ],
        fill_hex=ROSE_LIGHT, line_hex=MAROON, line_pt=1.25, rounded=True, pad_in=(0.14, 0.14, 0.10, 0.10)
    )

    # Left bottom: Limitations & Safeguards
    s4.add_textbox(
        0.45, 4.02, 6.25, 2.92,
        [
            SlideParagraphSpec([SlideRunSpec("Limitations & Engineering Safeguards", bold=True, size_pt=13.8, color=MAROON)], space_after_pt=6),
            p_bullet("ASCII Byte Indexing: ", "Treats input as raw bytes (0..255); multi-byte UTF-8 characters can split mid-codepoint if not normalized beforehand.", 11.0),
            p_bullet("Center Expansion Safeguard: ", "Guard against repetitive/alternating O(n^2) worst case by dispatching to Manacher whenever n > 1,000.", 11.0),
            p_bullet("DP Memory Wall: ", "n x n std::vector<std::vector<bool>> requires ~n^2/8 bytes plus n vector headers; impractical beyond tens of thousands of characters.", 11.0),
            p_bullet("Deterministic Reproducibility: ", "Earliest-start tie rule + fixed seed benchmarks ensure exact cross-algorithm parity.", 11.0),
        ],
        fill_hex=WHITE, line_hex=SLATE, line_pt=1.25, rounded=True, pad_in=(0.14, 0.14, 0.10, 0.10)
    )

    # Right top: Clickable Relative Hyperlinks to Deliverables
    links = [
        ("C++17 Core Algorithms (src/palindrome_algorithms.cpp)", "../src/palindrome_algorithms.cpp"),
        ("Core Analytical Report (report/CASE_STUDY_73_REPORT.pdf)", "../report/CASE_STUDY_73_REPORT.pdf"),
        ("Visual Code Walkthrough (report/VISUAL_CODE_WALKTHROUGH.pdf)", "../report/VISUAL_CODE_WALKTHROUGH.pdf"),
        ("Algorithm Design Document (documentation/ALGORITHM_DESIGN.md)", "../documentation/ALGORITHM_DESIGN.md"),
        ("Benchmark Summary Table (results/benchmark_summary.csv)", "../results/benchmark_summary.csv"),
        ("Testing & Validation Report (documentation/TESTING_AND_VALIDATION.md)", "../documentation/TESTING_AND_VALIDATION.md"),
        ("Viva Preparation Guide (documentation/VIVA_PREPARATION.md)", "../documentation/VIVA_PREPARATION.md"),
    ]
    link_pars = [
        SlideParagraphSpec([SlideRunSpec("Deliverables & Hyperlinks (Relative Paths)", bold=True, size_pt=13.5, color=MAROON)], space_after_pt=5)
    ]
    for label, target in links:
        link_pars.append(
            SlideParagraphSpec(
                [SlideRunSpec(label, bold=True, size_pt=10.3, color=MAROON, link_target=target)],
                bullet=True,
                space_after_pt=3.2,
            )
        )

    s4.add_textbox(
        6.88, 1.10, 6.00, 3.05,
        link_pars,
        fill_hex=ROSE_LIGHT, line_hex=MAROON, line_pt=1.25, rounded=True, pad_in=(0.14, 0.14, 0.08, 0.08)
    )

    # Right bottom: Trade-off chart (fig15)
    fig15 = os.path.join(ROOT_DIR, "results", "figures", "fig15_tradeoff_comparison.png")
    s4.add_rect(6.88, 4.28, 6.00, 2.66, fill_hex=WHITE, line_hex=BORDER_ROSE, line_pt=1.0, rounded=True)
    if os.path.exists(fig15):
        s4.add_image(fig15, 6.94, 4.32, 5.88, 2.58)
    else:
        s4.add_textbox(
            7.00, 5.15, 5.76, 0.8,
            [SlideParagraphSpec([SlideRunSpec("[PENDING: results/figures/fig15_tradeoff_comparison.png]", italic=True, size_pt=11.5, color=MUTED)], align="c")],
        )

    deck.save(out_path)
    validate_ooxml_archive(out_path)
    print(f"Generated and validated {out_path} ({len(deck.slides)} slides).")


if __name__ == "__main__":
    out = os.path.join(ROOT_DIR, "presentation", "CASE_STUDY_73_PRESENTATION.pptx")
    build_deck(out)
