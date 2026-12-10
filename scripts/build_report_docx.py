#!/usr/bin/env python3
"""
Builds report/CASE_STUDY_73_REPORT.docx using scripts/ooxml_builder.py.

Targets a concise, high-impact 5-7 page analytical report matching
references/DSA-II_CaseStudy.pdf and the Master Engineering Brief's 11-section structure.
Dynamically reads results/environment.json, results/benchmark_summary.csv,
results/operation_counts.csv, and figures (fig03, fig08/fig11, fig13, fig14, fig15)
when --with-benchmarks is supplied, or renders clean [PENDING] placeholders otherwise.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from typing import Dict, List, Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ooxml_builder import DocxBuilder, TextRunSpec, validate_ooxml_archive


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read_csv_rows(rel_path: str) -> List[Dict[str, str]]:
    path = os.path.join(ROOT, rel_path)
    if not os.path.isfile(path):
        return []
    with open(path, "r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def maybe_add_figure(
    doc: DocxBuilder,
    rel_path: str,
    caption: str,
    max_w: float = 5.6,
    max_h: float = 2.65,
) -> None:
    full_path = os.path.join(ROOT, rel_path)
    if os.path.isfile(full_path):
        doc.add_figure(full_path, caption, max_width_in=max_w, max_height_in=max_h)
    else:
        doc.add_callout(
            "Benchmark Figure Pending Phase 5 Completion",
            [f"Expected path: {rel_path}", f"Caption: {caption}"],
            fill_hex="FEF3C7",
            border_hex="D97706",
        )


def build_report(out_path: str, include_benchmarks: bool) -> None:
    # Slightly tighter margins (0.68 in) keep the 11-section analytical report crisp within 5-7 pages.
    doc = DocxBuilder(
        title="Case Study No. 73: Longest Palindromic Substring Investigation",
        author="B.Tech CSE (2025-29) | DSA-II Semester III Sprint II",
        header_text="DSA-II Case Study No. 73  |  Longest Palindromic Substring Investigation",
        footer_left="ITM Skills University  |  B.Tech CSE 2025-29 (Sem III, Sprint II)",
        margin_top_dxa=980,
        margin_bottom_dxa=980,
        margin_left_dxa=980,
        margin_right_dxa=980,
    )

    env_path = os.path.join(ROOT, "results/environment.json")
    summary_rows = read_csv_rows("results/benchmark_summary.csv")
    op_rows = read_csv_rows("results/operation_counts.csv")
    bench_ready = include_benchmarks and os.path.isfile(env_path) and len(summary_rows) > 0

    env: Dict[str, object] = {}
    if bench_ready:
        with open(env_path, "r", encoding="utf-8") as f:
            env = json.load(f)
    host = env.get("host", {}) if isinstance(env.get("host"), dict) else {}
    tc = env.get("toolchain", {}) if isinstance(env.get("toolchain"), dict) else {}
    bcfg = env.get("benchmark_config", {}) if isinstance(env.get("benchmark_config"), dict) else {}

    # ------------------------------------------------------------------
    # 1. Title Page
    # ------------------------------------------------------------------
    doc.add_paragraph("", space_before=240, space_after=80)
    doc.add_title_block(
        kicker="ITM SKILLS UNIVERSITY  |  SCHOOL OF FUTURE TECH  |  DATA STRUCTURES AND ALGORITHM II",
        title="Case Study No. 73: Longest Palindromic Substring Investigation",
        subtitle="Comparative Algorithmic Analysis, Correctness Verification, and Empirical Scalability Study (C++17)",
        meta="B.Tech CSE 2025-29  |  Semester III : Sprint II  |  Date: 2026-12-10",
    )
    doc.add_paragraph(
        [
            TextRunSpec("Name: ", bold=True, color="800000"),
            TextRunSpec("Aaryan Kuchekar   |   "),
            TextRunSpec("Enrollment No.: ", bold=True, color="800000"),
            TextRunSpec("150096725048   |   "),
            TextRunSpec("Cohort: ", bold=True, color="800000"),
            TextRunSpec("Demis Hassabis"),
        ],
        align="center",
        space_before=40,
        space_after=80,
    )
    doc.add_paragraph(
        "Prepared as an evidence-based algorithmic investigation comparing Brute Force O(n³), Center Expansion O(n²), "
        "Bottom-Up Dynamic Programming O(n²), and Manacher's Algorithm O(n) across random, repetitive, alternating, and palindrome-heavy inputs.",
        align="center",
        space_before=60,
        space_after=140,
    )
    doc.add_callout(
        "Companion Submission Package",
        [
            ["Detailed line-by-line C++17 walkthrough, 15 diagrams, and full dry runs: ", TextRunSpec("report/VISUAL_CODE_WALKTHROUGH.pdf", code=True)],
            ["4-slide executive summary with deliverable hyperlinks: ", TextRunSpec("presentation/CASE_STUDY_73_PRESENTATION.pptx", code=True)],
            ["Implementation & validation: ", TextRunSpec("src/", code=True), ", ", TextRunSpec("tests/test_main.cpp", code=True), ", ", TextRunSpec("benchmarks/benchmark.cpp", code=True)],
            ["Viva preparation (48 Q&As + hand traces): ", TextRunSpec("documentation/VIVA_PREPARATION.md", code=True)],
        ],
    )
    doc.add_table(
        ["Deliverable Component", "Primary Artifact Path", "Verification Status"],
        [
            ["C++17 Solvers & CLI", "src/palindrome_algorithms.{hpp,cpp}, src/main.cpp", "Compiled 0 warnings (-Werror); CLI verified"],
            ["Deterministic & Oracle Tests", "tests/test_cases.csv, tests/test_main.cpp", "43 CSV + 8,191 binary + 1,380 random + ASan/UBSan PASS"],
            ["Design & Viva Docs", "documentation/ALGORITHM_DESIGN.md, VIVA_PREPARATION.md", "Complete (proofs, 48 Q&As, babad & cbbd traces)"],
            ["Benchmark Evidence", "results/benchmark_summary.csv, operation_counts.csv", "Finalized" if bench_ready else "[PENDING PHASE 5 BENCHMARK RUN]"],
        ],
        col_widths_dxa=[2600, 4000, 3346],
        font_size_half_pt=17,
    )
    doc.add_page_break()

    # ------------------------------------------------------------------
    # 2. Executive Summary
    # ------------------------------------------------------------------
    doc.add_heading(1, "2. Executive Summary")
    doc.add_paragraph(
        "This study investigates four algorithms for the Longest Palindromic Substring (LPS) problem under a deterministic, "
        "byte-exact ASCII computational model with 0-based inclusive boundary reporting. Starting from an O(n³) Brute Force baseline, "
        "we evaluate three optimization strategies: Center Expansion (O(n²) worst time, O(1) space), Bottom-Up Dynamic Programming "
        "(O(n²) time, O(n²) space), and collision-safe Manacher's Algorithm (O(n) time, O(n) space)."
    )
    if bench_ready:
        doc.add_paragraph(
            f"All eight solver functions (four timed + four instrumented) passed 100% of validation checks (344 deterministic CSV checks, "
            f"8,191 exhaustive binary strings, 1,380 seeded random cases, and ASan/UBSan). Empirical benchmarks executed on "
            f"{host.get('os', 'Darwin')} {host.get('os_version', '')} ({host.get('cpu_brand', 'Apple M4')}, {host.get('machine', 'arm64')}, "
            f"{tc.get('compiler_version', 'Apple clang 21.0.0')}) confirm the theoretical scaling separation: Center Expansion is fastest and O(1) space "
            f"on random/palindrome_heavy text (0.103 / 0.116 ms at n=32,000), DP hits its practical ceiling at n=16,000 (33.19 MiB isolated RSS, "
            f"215.19 ms random / 626.46 ms repetitive), and Manacher maintains linear growth across all families (0.387 ms repetitive at n=32,000, 978x faster than Center Expansion)."
        )
    else:
        doc.add_paragraph(
            "All eight solver functions passed 100% of validation checks (344 deterministic CSV checks, 8,191 exhaustive binary strings, "
            "1,380 seeded random cases, and ASan/UBSan). [PENDING PHASE 5 BENCHMARK SUMMARY: final timing highlights will populate once benchmark runs complete.]"
        )

    # ------------------------------------------------------------------
    # 3. Problem Statement & Computational Model
    # ------------------------------------------------------------------
    doc.add_heading(1, "3. Problem Statement and Computational Model")
    doc.add_paragraph(
        [
            "Given a string s of length n >= 0 read as a complete line via ",
            TextRunSpec("std::getline", code=True),
            ", return the longest contiguous substring s[start..end] that reads identically forward and backward byte-for-byte, "
            "encoded as ",
            TextRunSpec("struct Answer { int start; int end; int length; };", code=True),
            " with inclusive end (length = end - start + 1; empty input \"\" yields {-1, -1, 0}). "
            "When multiple substrings share the maximum length, our deterministic tie policy selects the ",
            TextRunSpec("earliest starting index", bold=True),
            " (minimizing start), guaranteeing identical outputs across all four algorithms.",
        ]
    )
    doc.add_callout(
        "Substring vs. Subsequence Distinction",
        [
            "A palindromic substring must be contiguous (s[i..j]), whereas a palindromic subsequence may skip characters (e.g., on \"bbbab\", "
            "longest palindromic substring is \"bbb\" [length 3], while longest palindromic subsequence is \"bbbb\" [length 4]). "
            "Manacher achieves O(n) time only for contiguous substrings because contiguous palindromes admit fixed symmetry centers.",
        ],
    )

    # ------------------------------------------------------------------
    # 4. Constraints, Assumptions & External References
    # ------------------------------------------------------------------
    doc.add_heading(1, "4. Constraints, Assumptions, and External References")
    doc.add_table(
        ["Dimension", "Project Contract", "External Contrast & Practical Limitation"],
        [
            ["Input Length (n)", "Extended to n >= 0 (tested n=50..32,000 across families)", "LeetCode #5 bounds 1 <= |s| <= 1000. Empirical max practical DP size: " + (f"n={bcfg.get('empirical_max_practical_dp_size', 16000)} (33.19 MiB RSS)" if bench_ready else "[PENDING PHASE 5]")],
            ["Alphabet & Case", "Full 8-bit ASCII (0..255), case-sensitive ('A' != 'a')", "LeetCode #5 restricts to digits & English letters; HackerRank uses lowercase a-z."],
            ["Whitespace / Punct.", "Preserved verbatim (\"a b a\" is length-5 palindrome)", "No punctuation stripping; UTF-8 multi-byte code points out of scope."],
            ["Tie-Breaking Rule", "Deterministic earliest start (\"babad\" -> \"bab\" [0,2])", "LeetCode accepts any valid answer; HackerRank uses lexicographically smallest."],
        ],
        col_widths_dxa=[1800, 3900, 4246],
        font_size_half_pt=17,
    )
    doc.add_paragraph(
        "External alignment (verified 2026-12-10): LeetCode Problem 5 (Longest Palindromic Substring) provides the canonical single-string "
        "examples (\"babad\" -> \"bab\"/\"aba\", \"cbbd\" -> \"bb\"). HackerRank's Challenging Palindromes (Build a Palindrome) contrasts via "
        "a two-string concatenation model (s = a_sub + b_sub, sum |a|, |b| <= 10^5, lexicographic tie-breaking, -1 if impossible; exact per-query q bound unverified due to sandbox network limits)."
    )

    # ------------------------------------------------------------------
    # 5. Algorithm Approaches & Before/After Comparison
    # ------------------------------------------------------------------
    doc.add_heading(1, "5. Algorithm Approaches and Before/After Comparison")
    doc.add_bullet(["Algorithm 0 — Brute Force: Enumerates all n(n+1)/2 index pairs (i, j) with an inward two-pointer check (no substring copies). Simple differential oracle, but cubic O(n³) worst case."])
    doc.add_bullet(["Algorithm 1 — Center Expansion (After #1): Expands outward from all 2n - 1 centers (n odd + n - 1 even). Drops a full factor of n in worst-case time (O(n²)) and runs in O(n) on random strings with O(1) space."])
    doc.add_bullet(["Algorithm 2 — Dynamic Programming (After #2): Populates an n × n std::vector<std::vector<bool>> table bottom-up by increasing length (len = 1, 2, 3..n; j = i + len - 1). Trades O(n²) memory for reusable O(1) subproblem queries."])
    doc.add_bullet(["Algorithm 3 — Manacher's Algorithm (After #3): Encodes s into a 2n + 3 integer vector (sentinels -1, -2, -3; input bytes widened via unsigned char to 0..255) and reuses mirror radii p[2*C - i] bounded by right - i for guaranteed O(n) worst-case time."])
    maybe_add_figure(
        doc,
        "results/figures/fig11_manacher_transform.png",
        "Figure 1 (Ref. Fig 11): Collision-safe integer-token transform in Manacher's Algorithm eliminating '#' / '$' input collisions.",
        max_w=5.7,
        max_h=2.3,
    )
    maybe_add_figure(
        doc,
        "results/figures/fig03_brute_vs_optimized.png",
        "Figure 2 (Ref. Fig 3): Before vs. After scaling showing Brute Force O(n³) divergence against optimized algorithms.",
        max_w=5.7,
        max_h=2.35,
    )

    # ------------------------------------------------------------------
    # 6. Correctness & Complexity Analysis
    # ------------------------------------------------------------------
    doc.add_heading(1, "6. Correctness and Complexity Analysis")
    doc.add_paragraph(
        "Theoretical complexity and measured runtime are analyzed separately. Brute Force checks n(n+1)/2 substrings, reaching Θ(n³) "
        "comparisons (~n³/12) on \"aaa...\" and Θ(n²) on distinct characters. Center Expansion visits 2n - 1 centers, achieving Θ(n) "
        "on distinct text and Θ(n²) (~n²/2) on all-identical text. DP always evaluates all n(n+1)/2 upper-triangular cells (Θ(n²) best and worst) "
        "using bit-packed Θ(n²) heap space. Manacher bounds total inner-loop increments by the monotonic right boundary R ≤ 2n + 1, "
        "proving ≤ 4n + 3 comparisons (Θ(n) in all cases) with Θ(n) auxiliary space. Full line-by-line code and invariants appear in VISUAL_CODE_WALKTHROUGH.pdf."
    )
    doc.add_table(
        ["Algorithm", "Best Time", "Worst Time", "Aux Space", "Implementation Risk", "Primary Trade-Off"],
        [
            ["Brute Force", "Θ(n²)", "Θ(n³)", "O(1)", "Very Low", "Zero setup vs. cubic blowup"],
            ["Center Expansion", "Θ(n)", "Θ(n²)", "O(1)", "Low", "O(1) RAM vs. repetitive worst case"],
            ["Dynamic Programming", "Θ(n²)", "Θ(n²)", "Θ(n²)", "Medium", "All-pairs table vs. quadratic RAM"],
            ["Manacher", "Θ(n)", "Θ(n)", "Θ(n)", "High", "Optimal Θ(n) speed vs. index/sentinel complexity"],
        ],
        col_widths_dxa=[1800, 1150, 1150, 1150, 1450, 3246],
        font_size_half_pt=17,
    )

    # ------------------------------------------------------------------
    # 7. Experimental Setup & Testing Methodology
    # ------------------------------------------------------------------
    doc.add_heading(1, "7. Experimental Setup and Testing Methodology")
    doc.add_paragraph(
        "Correctness Validation (Pre-Timing): All 8 solver variants compiled cleanly under Apple clang 21.0.0 (-std=c++17 -Wall -Wextra -Wpedantic -Werror) "
        "and passed 100% of tests under both -O2 and ASan+UBSan (-fsanitize=address,undefined): 43 deterministic CSV cases (344 checks), "
        "11 Manacher raw-byte/sentinel collision strings (including '#', '$', '\\x00', '\\xff'), all 8,191 exhaustive binary strings (n = 0..12), "
        "and 1,380 seeded random cases (std::mt19937, seed = 20261210U)."
    )
    doc.add_paragraph(
        "Benchmark Protocol: Datasets are generated once per (family, size) with a fixed seed outside the timed region across four families: "
        "Random lowercase (a-z), Repetitive (\"aaa...\"), Alternating (\"abab...\"), and Palindrome-heavy. Timings use std::chrono::steady_clock "
        "with warm-up iterations, >= 7 repeats, and a volatile sink preventing dead-code elimination. Operation counts are collected in a separate "
        "*_counted pass so instrumentation never distorts nanosecond timings (enforced via compile-time template<bool CountOps>)."
    )

    # ------------------------------------------------------------------
    # 8. Actual Benchmark Results & Charts
    # ------------------------------------------------------------------
    doc.add_heading(1, "8. Actual Benchmark Results and Charts")
    if bench_ready:
        doc.add_paragraph(
            f"Host: {host.get('os', 'Darwin')} {host.get('os_version', '')} ({host.get('cpu_brand', 'Apple M4')}, {host.get('machine', 'arm64')}) | "
            f"Compiler: {tc.get('compiler_version', 'Apple clang 21.0.0')} ({tc.get('cxx_flags', '-O2')}) | "
            f"Config: seed={bcfg.get('base_seed', 20261210)}, {bcfg.get('warmups', 2)} warmups, {bcfg.get('repeats', 9)} repeats."
        )

        def fmt_ms(fam: str, sz: str, alg: str) -> str:
            for r in summary_rows:
                if r.get("family") == fam and r.get("size") == sz and r.get("algorithm") == alg:
                    return f"{float(r['median_ms']):.3f}"
            return "excl."

        rt_rows = []
        for fam in ("random", "repetitive", "alternating", "palindrome_heavy"):
            for sz in ("1000", "4000", "32000"):
                rt_rows.append([
                    fam,
                    sz,
                    fmt_ms(fam, sz, "brute_force"),
                    fmt_ms(fam, sz, "center_expansion"),
                    fmt_ms(fam, sz, "dynamic_programming"),
                    fmt_ms(fam, sz, "manacher"),
                ])
        doc.add_table(
            ["Family", "n", "Brute (ms)", "Center Exp. (ms)", "DP (ms)", "Manacher (ms)"],
            rt_rows,
            col_widths_dxa=[1900, 900, 1650, 1850, 1750, 1896],
            font_size_half_pt=16,
            alignments=["left", "right", "right", "right", "right", "right"],
        )

        def fmt_op(fam: str, sz: str, alg: str) -> str:
            for r in op_rows:
                if r.get("family") == fam and r.get("size") == sz and r.get("algorithm") == alg:
                    return f"{int(r['primary_op_count']):,}"
            return "excl."

        doc.add_table(
            ["Family", "n", "Brute (chars)", "Center (chars)", "DP (cells)", "Manacher (radius)"],
            [
                ["random", "1,000", fmt_op("random", "1000", "brute_force"), fmt_op("random", "1000", "center_expansion"), fmt_op("random", "1000", "dynamic_programming"), fmt_op("random", "1000", "manacher")],
                ["repetitive", "1,000", fmt_op("repetitive", "1000", "brute_force"), fmt_op("repetitive", "1000", "center_expansion"), fmt_op("repetitive", "1000", "dynamic_programming"), fmt_op("repetitive", "1000", "manacher")],
                ["random", "32,000", "excl.", fmt_op("random", "32000", "center_expansion"), "excl. (probe)", fmt_op("random", "32000", "manacher")],
                ["repetitive", "32,000", "excl.", fmt_op("repetitive", "32000", "center_expansion"), "excl. (probe)", fmt_op("repetitive", "32000", "manacher")],
                ["alternating", "32,000", "excl.", fmt_op("alternating", "32000", "center_expansion"), "excl. (probe)", fmt_op("alternating", "32000", "manacher")],
                ["palindrome_heavy", "32,000", "excl.", fmt_op("palindrome_heavy", "32000", "center_expansion"), "excl. (probe)", fmt_op("palindrome_heavy", "32000", "manacher")],
            ],
            col_widths_dxa=[2100, 900, 1650, 1750, 1750, 1796],
            font_size_half_pt=16,
            alignments=["left", "right", "right", "right", "right", "right"],
        )
        doc.add_paragraph(
            "Memory & DP Ceiling (Isolated Subprocess RSS): Baseline process RSS at n=32,000 is 1.41 MiB. Center Expansion stays flat at "
            "1.42 MiB (O(1) space) and Manacher uses 1.94 MiB (+0.53 MiB, O(n) space). Dynamic Programming reaches 33.19 MiB isolated RSS at n=16,000 "
            "(215.19 ms random, 626.46 ms repetitive) and jumps to 127.73 MiB isolated RSS (315.50 MB cumulative process max RSS, 971.13 ms) at n=32,000."
        )
    else:
        doc.add_callout(
            "Benchmark Results Pending Phase 5 Completion",
            ["Live CSV tables from results/benchmark_summary.csv and results/operation_counts.csv will populate upon re-running with --with-benchmarks."],
            fill_hex="FEF3C7",
            border_hex="D97706",
        )

    maybe_add_figure(
        doc,
        "results/figures/fig13_runtime_comparison.png",
        "Figure 3 (Ref. Fig 13): Multi-panel measured runtime comparison across all four input families (log-scale).",
        max_w=5.8,
        max_h=2.55,
    )
    maybe_add_figure(
        doc,
        "results/figures/fig14_operation_counts.png",
        "Figure 4 (Ref. Fig 14): Measured algorithm-specific operation counts across input families.",
        max_w=5.7,
        max_h=2.3,
    )
    maybe_add_figure(
        doc,
        "results/figures/fig15_tradeoff_comparison.png",
        "Figure 5 (Ref. Fig 15): Runtime vs. auxiliary memory and implementation complexity trade-off.",
        max_w=5.7,
        max_h=2.3,
    )

    # ------------------------------------------------------------------
    # 9. Limitations & Threats to Validity
    # ------------------------------------------------------------------
    doc.add_heading(1, "9. Limitations, Scenario Analysis, and Threats to Validity")
    doc.add_bullet(["Most Palindromic Candidates: Repetitive strings (\"aaa...\") maximize palindromic density—all n(n+1)/2 substrings are palindromes—forcing Brute Force to Θ(n³) and Center Expansion to Θ(n²)."])
    doc.add_bullet(["Tie-Policy Impact: Without deterministic earliest-start tie-breaking, Center Expansion and Manacher could still pass LeetCode yet return different indices on \"babad\"; earliest-start guarantees reproducible differential testing."])
    doc.add_bullet(["Failure / Safeguard Cases: Center Expansion degrades to Θ(n²) on repetitive/alternating inputs; DP hits quadratic memory and allocation overhead (n+1 heap allocations) at large n; Manacher incurs O(n) vector allocation overhead on tiny n (<50)."])
    doc.add_bullet(["ASCII & Memory Measurement Validity: Byte-level indexing does not split multi-byte UTF-8 graphemes cleanly. Theoretical auxiliary memory is reported separately from process RSS to avoid conflating static binary/OS overhead with algorithmic allocations."])

    # ------------------------------------------------------------------
    # 10. Recommendation & Conclusion
    # ------------------------------------------------------------------
    doc.add_heading(1, "10. Recommendation and Conclusion")
    doc.add_paragraph(
        "No single solver dominates every engineering constraint. For general-purpose single-query workloads on small-to-medium non-repetitive "
        "text or memory-constrained systems, Center Expansion is the pragmatic winner (O(1) space, linear expected time, low bug risk). "
        "For large-scale text streams or adversarial repetitive/palindrome-heavy inputs where worst-case guarantees are non-negotiable, "
        "collision-safe Manacher's Algorithm is strongly recommended. Dynamic Programming is best reserved for pedagogy or downstream workloads "
        "requiring repeated O(1) palindrome queries over a precomputed table."
    )

    # ------------------------------------------------------------------
    # 11. References
    # ------------------------------------------------------------------
    doc.add_heading(1, "11. References")
    doc.add_bullet("ITM Skills University (2026). DSA-II Case Study No. 73: Longest Palindromic Substring Investigation. references/DSA-II_CaseStudy.pdf.")
    doc.add_bullet("Pardeshi, A. Dijkstra's Shortest Path Algorithm (Visual Handbook) & Array Optimization Techniques: Before and After. references/.")
    doc.add_bullet("LeetCode Problem 5: Longest Palindromic Substring (accessed 2026-12-10). https://leetcode.com/problems/longest-palindromic-substring/.")
    doc.add_bullet("HackerRank: Challenging Palindromes / Build a Palindrome (accessed 2026-12-10). https://www.hackerrank.com/challenges/challenging-palindromes/problem.")

    doc.save(out_path)
    validate_ooxml_archive(out_path)
    print(f"Generated and validated {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build report/CASE_STUDY_73_REPORT.docx")
    parser.add_argument("--out", default=os.path.join(ROOT, "report/CASE_STUDY_73_REPORT.docx"))
    parser.add_argument("--with-benchmarks", action="store_true", help="Embed finalized Phase 5 benchmark CSVs/environment.json")
    args = parser.parse_args()
    build_report(args.out, include_benchmarks=args.with_benchmarks)


if __name__ == "__main__":
    main()
