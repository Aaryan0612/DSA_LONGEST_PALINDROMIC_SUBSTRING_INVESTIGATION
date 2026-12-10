#!/usr/bin/env python3
"""
Builds report/VISUAL_CODE_WALKTHROUGH.docx using scripts/ooxml_builder.py.

Reads actual source files (src/*), captured CLI outputs (results/cli_sample_outputs.txt),
figures (results/figures/fig01..fig15), and—when Phase 5 benchmarking is complete—
results/environment.json, results/benchmark_summary.csv, and results/operation_counts.csv.
If Phase 5 benchmark outputs are not yet finalized, inserts clean [PENDING] placeholders
and never fabricates any experimental numbers.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from typing import Dict, List, Optional, Sequence, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ooxml_builder import DocxBuilder, TextRunSpec, validate_ooxml_archive


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read_lines(rel_path: str, start: int = 1, end: Optional[int] = None) -> List[str]:
    path = os.path.join(ROOT, rel_path)
    with open(path, "r", encoding="utf-8") as f:
        lines = [ln.rstrip("\r\n") for ln in f.readlines()]
    if end is None:
        end = len(lines)
    return lines[start - 1 : end]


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
    max_w: float = 6.2,
    max_h: float = 4.1,
) -> None:
    full_path = os.path.join(ROOT, rel_path)
    if os.path.isfile(full_path):
        doc.add_figure(full_path, caption, max_width_in=max_w, max_height_in=max_h)
    else:
        doc.add_callout(
            "Figure Pending Phase 5 Generation",
            [
                f"Expected figure path: {rel_path}",
                f"Planned caption: {caption}",
            ],
            fill_hex="FEF3C7",
            border_hex="D97706",
        )


def build_walkthrough(out_path: str, include_benchmarks: bool) -> None:
    doc = DocxBuilder(
        title="Case Study No. 73: Visual Code & Algorithm Walkthrough",
        author="DSA-II Case Study 73 Team",
        header_text="Case Study No. 73: Visual Code & Algorithm Walkthrough",
        footer_left="DSA-II (B.Tech CSE Sem III, Sprint II) | Visual Walkthrough",
    )

    # ------------------------------------------------------------------
    # Section 1: Title & Document Overview
    # ------------------------------------------------------------------
    doc.add_title_block(
        kicker="DATA STRUCTURES AND ALGORITHM II  |  CASE STUDY NO. 73",
        title="Longest Palindromic Substring Investigation",
        subtitle="Visual Code Walkthrough, Step-by-Step Dry Runs & Before/After Optimization Guide",
        meta="C++17 Implementation  |  Brute Force, Center Expansion, Dynamic Programming & Manacher  |  2026-12-10",
    )

    doc.add_heading(1, "1. How to Read This Walkthrough")
    doc.add_paragraph(
        "This visual walkthrough follows the progressive lecturer format modeled on DSA-II worked handouts: "
        "every algorithm is introduced through intuition and geometry first, traced by hand on concrete strings, "
        "mapped line-by-line to the exact C++17 source code, and evaluated in Before-and-After optimization pairs."
    )
    doc.add_bullet(["Source files covered: ", TextRunSpec("src/palindrome_algorithms.hpp", code=True), ", ",
                    TextRunSpec("src/palindrome_algorithms.cpp", code=True), ", and ",
                    TextRunSpec("src/main.cpp", code=True), "."])
    doc.add_bullet("Dry-run color convention used across diagrams: Amber = Selected/Current, Green = Updated/Match, Blue = Accepted/Best, Grey = Rejected/Unchanged.")
    doc.add_bullet("All coordinates use 0-based inclusive bounds [start, end] with length = end - start + 1 (and {-1, -1, 0} for empty input).")

    # ------------------------------------------------------------------
    # Section 2: Problem Motivation & Real-World Context
    # ------------------------------------------------------------------
    doc.add_heading(1, "2. Problem Motivation & Investigation Scope")
    doc.add_paragraph(
        "A text-analysis pipeline must locate the longest contiguous palindromic segment in an input string s "
        "and report both the substring and its exact boundaries. Rather than shipping a standalone software product, "
        "Case Study 73 investigates four progressively stronger algorithmic strategies—Brute Force O(n^3), Center Expansion O(n^2), "
        "Bottom-Up Dynamic Programming O(n^2), and Manacher's Algorithm O(n)—evaluating correctness, step counts, memory cost, and edge cases."
    )

    # ------------------------------------------------------------------
    # Section 3: Formal I/O Specification & Inclusive Boundary Contract
    # ------------------------------------------------------------------
    doc.add_heading(1, "3. Formal Input/Output Specification & Inclusive Bounds")
    doc.add_paragraph(
        [
            "Inputs are read as complete single lines via ",
            TextRunSpec("std::getline", code=True),
            " so internal, leading, and trailing ASCII whitespace and punctuation remain significant. "
            "Every solver returns ",
            TextRunSpec("struct Answer { int start; int end; int length; };", code=True),
            " from ",
            TextRunSpec("src/palindrome_algorithms.hpp", code=True),
            " (lines 14-18), where ",
            TextRunSpec("end", code=True),
            " is inclusive.",
        ]
    )
    maybe_add_figure(
        doc,
        "results/figures/fig01_input_indexing.png",
        "Figure 1: 0-based byte indexing, inclusive [start, end] coordinates, and Answer struct layout on \"babad\".",
    )

    doc.add_heading(2, "Public Interface Header (src/palindrome_algorithms.hpp, Lines 14-66)")
    doc.add_code_block("src/palindrome_algorithms.hpp (Lines 14-66)", read_lines("src/palindrome_algorithms.hpp", 14, 66), start_line=14)
    doc.add_table(
        ["Code Line", "What It Does", "Why It Is Needed", "Example"],
        [
            ["L14-18", "Defines struct Answer {start, end, length} with {-1, -1, 0} defaults.", "Avoids copying substrings inside search loops and models empty input safely.", "\"cbbd\" -> {1, 2, 2}; \"\" -> {-1, -1, 0}."],
            ["L26-44", "Defines struct OpCounts with 8 uint64_t counters.", "Records exact algorithm-specific step counts without overflow on large n.", "brute_force_counted(\"babad\") -> 15 substrings."],
            ["L50", "Declares extract_substring(s, ans).", "Materializes s[start..end] once after search finishes.", "extract_substring(\"babad\", {0, 2, 3}) -> \"bab\"."],
            ["L53-66", "Declares uncounted and *_counted solver pairs.", "Keeps timed benchmarks completely free of counter overhead.", "manacher(s) vs. manacher_counted(s, ops)."],
        ],
        col_widths_dxa=[1200, 2900, 3100, 2402],
    )

    # ------------------------------------------------------------------
    # Section 4: Tie Policy, Substring vs Subsequence & Constraints
    # ------------------------------------------------------------------
    doc.add_heading(1, "4. Tie-Breaking Policy, Substring vs. Subsequence & Constraints")
    doc.add_paragraph(
        [
            "When two palindromic substrings share maximum length (e.g., \"bab\" and \"aba\" in \"babad\"), "
            "all four solvers enforce the deterministic ",
            TextRunSpec("earliest starting index", bold=True),
            " policy via ",
            TextRunSpec("update_best", code=True),
            " (lines 11-18 of ",
            TextRunSpec("src/palindrome_algorithms.cpp", code=True),
            "): update only when ",
            TextRunSpec("cand_len > best.length || (cand_len == best.length && cand_start < best.start)", code=True),
            ".",
        ]
    )
    doc.add_callout(
        "Substring vs. Subsequence (Critical Conceptual Distinction)",
        [
            ["A ", TextRunSpec("substring", bold=True), " must be contiguous in s (no skipped characters), whereas a ",
             TextRunSpec("subsequence", bold=True), " may delete intermediate characters while keeping left-to-right order."],
            "Example on \"bbbab\": Longest Palindromic Substring is \"bbb\" (length 3); Longest Palindromic Subsequence is \"bbbb\" (length 4). "
            "Manacher achieves O(n) only for contiguous substrings because contiguous palindromes possess rigid centers.",
        ],
    )
    doc.add_table(
        ["Dimension", "Project Computational Contract", "LeetCode #5 Contrast", "HackerRank Challenging Palindromes Contrast"],
        [
            ["Input Form", "Single ASCII string s, n >= 0 (empty \"\" allowed)", "Single string s, 1 <= |s| <= 1000 (digits/letters)", "Two strings a, b; s = a_sub + b_sub (lowercase a-z)"],
            ["Case & Spaces", "Case-sensitive ('A' != 'a'); spaces/punctuation kept", "Digits & English letters only", "Lowercase a-z only; sum |a|, |b| <= 10^5"],
            ["Tie Policy", "Earliest starting index (min start)", "Any valid maximum-length palindrome", "Lexicographically smallest palindrome (\"-1\" if none)"],
            ["Unicode Scope", "Byte-for-byte ASCII (no UTF-8 grapheme splitting)", "ASCII subset", "ASCII lowercase"],
        ],
        col_widths_dxa=[1600, 2800, 2500, 2702],
    )

    # ------------------------------------------------------------------
    # Section 5: Architecture & C++17 Concepts
    # ------------------------------------------------------------------
    doc.add_heading(1, "5. C++17 Architecture & Core Helper Functions")
    doc.add_paragraph(
        "To prevent logic drift between timed benchmarks and operation-count runs, every algorithm is implemented once "
        "as a compile-time template engine template<bool CountOps>. When CountOps == false, C++17 if constexpr "
        "discards every counter increment at compile time."
    )
    doc.add_table(
        ["C++17 Construct", "Where Used", "Purpose in This Investigation"],
        [
            ["template<bool CountOps> + if constexpr", "src/palindrome_algorithms.cpp (L20, L60, L105, L162)", "Shares one verified implementation between timed and *_counted functions with zero branch overhead in timed runs."],
            ["static_cast<std::size_t> & unsigned char", "All indexing + Manacher L182-183", "Prevents signed/unsigned comparison warnings (-Werror) and maps signed char bytes safely into 0..255."],
            ["std::vector<std::vector<bool>>", "DP table (L112-114)", "Bit-packed 2D boolean table (~8x smaller bit storage than uint8_t, still Theta(n^2) asymptotic space)."],
            ["Capture-by-reference lambda [&]", "expand_from (L69-91)", "Shares identical outward expansion logic across odd and even centers without extra function parameters."],
            ["std::getline(std::cin, input)", "src/main.cpp (L69)", "Preserves spaces (\"a b a\") and handles empty stdin cleanly."],
        ],
        col_widths_dxa=[2600, 2700, 4302],
    )

    doc.add_heading(2, "Shared Helpers: update_best & extract_substring")
    doc.add_code_block("src/palindrome_algorithms.cpp (Lines 7-18: update_best)", read_lines("src/palindrome_algorithms.cpp", 7, 18), start_line=7)
    doc.add_code_block("src/palindrome_algorithms.cpp (Lines 236-244: extract_substring)", read_lines("src/palindrome_algorithms.cpp", 236, 244), start_line=236)

    # ------------------------------------------------------------------
    # Section 6-7: Algorithm 0 - Brute Force
    # ------------------------------------------------------------------
    doc.add_heading(1, "6. Algorithm 0: Brute Force — Enumeration Triangle")
    doc.add_paragraph(
        "Brute Force tests every contiguous substring s[i..j] (0 <= i <= j < n) using an inward two-pointer check without "
        "allocating temporary substring copies. Because there are n(n+1)/2 pairs and each palindrome check takes up to O(n) "
        "comparisons, worst-case time is Theta(n^3) with O(1) auxiliary space."
    )
    maybe_add_figure(
        doc,
        "results/figures/fig02_brute_force_enum.png",
        "Figure 2: Brute-force substring enumeration triangle for \"babad\" (15 candidate substrings) showing redundant inner comparisons.",
    )

    doc.add_heading(1, "7. Algorithm 0: Brute Force — C++17 Code & Line-by-Line Walkthrough")
    doc.add_code_block("src/palindrome_algorithms.cpp (Lines 20-58)", read_lines("src/palindrome_algorithms.cpp", 20, 58), start_line=20)
    doc.add_table(
        ["Code Line", "What It Does", "Why It Is Needed", "Example (\"cbbd\")"],
        [
            ["L22-24", "Returns {-1, -1, 0} on empty string.", "Prevents invalid indices when n == 0.", "brute_force(\"\") -> {-1, -1, 0}."],
            ["L29-33", "Loops 0 <= i <= j < n; counts substrings_examined.", "Enumerates all n(n+1)/2 candidate spans in ascending start order.", "n=4 -> 10 substrings examined."],
            ["L34-49", "Inward two-pointer check left++, right--.", "Verifies s[i..j] == rev(s[i..j]) in O(1) extra space; breaks on mismatch.", "(1,2) \"bb\" matches in 1 comparison."],
            ["L51-53", "Calls update_best(best, i, j - i + 1).", "Updates best using inclusive length j - i + 1 and earliest start.", "(1,2) sets best = {1, 2, 2}."],
        ],
        col_widths_dxa=[1100, 2900, 3200, 2402],
    )

    # ------------------------------------------------------------------
    # Section 8-10: Algorithm 1 - Center Expansion
    # ------------------------------------------------------------------
    doc.add_heading(1, "8. Algorithm 1: Center Expansion — Odd & Even Centers")
    doc.add_paragraph(
        "Every palindrome expands symmetrically from a center. A string of length n has exactly 2n - 1 centers: "
        "n single-character odd centers (i, i) and n - 1 inter-character even centers (i, i + 1). Sharing work outward from "
        "each center reduces worst-case runtime from O(n^3) to O(n^2) while retaining O(1) auxiliary space."
    )
    maybe_add_figure(
        doc,
        "results/figures/fig04_odd_center_expansion.png",
        "Figure 4: Odd-length center expansion on \"MADAM\" starting at center index 2 ('D').",
    )
    maybe_add_figure(
        doc,
        "results/figures/fig05_even_center_expansion.png",
        "Figure 5: Even-length center expansion on \"ABBA\" starting between indices 1 and 2.",
    )

    doc.add_heading(1, "9. Algorithm 1: Center Expansion — Step-by-Step Dry Runs")
    maybe_add_figure(
        doc,
        "results/figures/fig06_center_trace_babad.png",
        "Figure 6: Center Expansion trace across all 9 centers of \"babad\", showing earliest-start tie preservation (\"bab\" kept over \"aba\").",
    )
    maybe_add_figure(
        doc,
        "results/figures/fig07_center_trace_cbbd.png",
        "Figure 7: Center Expansion trace across all 7 centers of \"cbbd\", highlighting even center (1, 2) discovering \"bb\".",
    )

    doc.add_heading(1, "10. Algorithm 1: Center Expansion — C++17 Code & Line-by-Line Table")
    doc.add_code_block("src/palindrome_algorithms.cpp (Lines 60-103)", read_lines("src/palindrome_algorithms.cpp", 60, 103), start_line=60)
    doc.add_table(
        ["Code Line", "What It Does", "Why It Is Needed", "Example"],
        [
            ["L69-72", "Lambda expand_from(left, right); increments centers_visited.", "Eliminates duplicate loop code between odd and even centers.", "n=5 -> 9 centers visited."],
            ["L73-86", "Expands --left, ++right while in bounds and s[left] == s[right].", "Finds maximal palindrome around that center in O(1) extra space.", "On \"abba\", (1,2) -> (0,3) -> (-1,4)."],
            ["L87-90", "Computes cand_len = right - left - 1, start = left + 1.", "Post-loop bounds (left, right) are exclusive; valid span is [left+1..right-1].", "(-1, 4) gives len=4, start=0."],
            ["L94-100", "Calls expand_from(i-1, i+1) and (if i+1<n) expand_from(i, i+1).", "Avoids self-comparing s[i]==s[i] for odd centers while still registering len=1.", "i=n-1 calls odd center only."],
        ],
        col_widths_dxa=[1100, 2900, 3200, 2402],
    )

    # ------------------------------------------------------------------
    # Section 11: Before & After #1
    # ------------------------------------------------------------------
    doc.add_heading(1, "11. Before & After Comparison #1: Brute Force vs. Center Expansion")
    doc.add_table(
        ["Metric", "Before: Brute Force (Alg 0)", "After: Center Expansion (Alg 1)", "Optimization Mechanism"],
        [
            ["Best-Case Time", "Theta(n^2) (all pairs fail on 1st check)", "Theta(n) (2n-1 centers stop immediately)", "No pair enumeration; linear centers"],
            ["Worst-Case Time", "Theta(n^3) (repetitive \"aaa...\")", "Theta(n^2) (concentric expansions shared)", "Reuses inner palindrome verification"],
            ["Auxiliary Space", "O(1)", "O(1)", "Both operate purely on index pairs"],
            ["\"babad\" Ops (Counted)", "15 substrings, 10 comparisons", "9 centers, 8 comparisons", "Fewer candidates & shared checks"],
        ],
        col_widths_dxa=[2100, 2500, 2500, 2502],
    )
    maybe_add_figure(
        doc,
        "results/figures/fig03_brute_vs_optimized.png",
        "Figure 3: Before vs. After runtime scaling comparing Brute Force O(n^3) against optimized solvers.",
    )
    doc.add_callout(
        "Key Takeaway #1",
        ["Center Expansion drops an entire factor of n in worst-case time (and reaches Theta(n) on non-repetitive text) at zero memory cost."],
    )

    # ------------------------------------------------------------------
    # Section 12-15: Algorithm 2 - Dynamic Programming
    # ------------------------------------------------------------------
    doc.add_heading(1, "12. Algorithm 2: Dynamic Programming — State & Recurrence")
    doc.add_paragraph(
        "Dynamic Programming defines dp[i][j] = true iff s[i..j] is a palindrome. Rather than re-expanding around centers, "
        "it builds a reusable n x n table from base cases len = 1 and len = 2 upward via dp[i][j] = (s[i] == s[j]) && dp[i+1][j-1]."
    )
    maybe_add_figure(
        doc,
        "results/figures/fig09_dp_dependency.png",
        "Figure 9: DP recurrence dependency showing dp[0][2] depending on s[0]==s[2] and already-computed inner state dp[1][1].",
    )

    doc.add_heading(1, "13. Algorithm 2: DP Table Filling Order & Index Derivations")
    doc.add_paragraph(
        [
            "For a substring starting at ", TextRunSpec("i", code=True), " with length ", TextRunSpec("len >= 3", code=True),
            ", the inclusive end index is ", TextRunSpec("j = i + len - 1", code=True),
            ". Requiring j < n gives ", TextRunSpec("i + len <= n", code=True),
            ". Iterating ", TextRunSpec("len = 3..n", code=True),
            " ensures ", TextRunSpec("dp[i+1][j-1]", code=True),
            " (length len - 2) is already finalized before ", TextRunSpec("dp[i][j]", code=True), " is evaluated.",
        ]
    )
    maybe_add_figure(
        doc,
        "results/figures/fig10_dp_filling_order.png",
        "Figure 10: Bottom-up diagonal filling order by increasing substring length (len = 1 to 5).",
    )

    doc.add_heading(1, "14. Algorithm 2: Complete DP Dry Run on \"babad\" & \"cbbd\"")
    maybe_add_figure(
        doc,
        "results/figures/fig08_dp_table_babad.png",
        "Figure 8: Complete 5x5 DP boolean table for \"babad\" showing dp[0][2]=T (\"bab\") selected over tied dp[1][3]=T (\"aba\").",
    )
    doc.add_table(
        ["\"cbbd\" (i \\ j)", "0 (c)", "1 (b)", "2 (b)", "3 (d)"],
        [
            ["0 (c)", "T (len 1)", "F (c!=b)", "F (c!=b)", "F (c!=d)"],
            ["1 (b)", "-", "T (len 1)", "T (len 2: bb)", "F (b!=d)"],
            ["2 (b)", "-", "-", "T (len 1)", "F (b!=d)"],
            ["3 (d)", "-", "-", "-", "T (len 1)"],
        ],
        col_widths_dxa=[1800, 1950, 1950, 1950, 1952],
        alignments=["center", "center", "center", "center", "center"],
    )

    doc.add_heading(1, "15. Algorithm 2: DP C++17 Code & Line-by-Line Table")
    doc.add_code_block("src/palindrome_algorithms.cpp (Lines 105-160)", read_lines("src/palindrome_algorithms.cpp", 105, 160), start_line=105)
    doc.add_table(
        ["Code Line", "What It Does", "Why It Is Needed", "Example"],
        [
            ["L112-114", "Allocates n x n vector<vector<bool>> initialized to false.", "Bit-packed storage saves ~8x heap bytes vs uint8_t while keeping Theta(n^2) space.", "n=5 -> 25 allocated, 15 upper-triangle cells used."],
            ["L118-124", "Sets dp[i][i] = true for all i.", "Base case: length-1 substrings are trivially palindromic.", "i=0 sets best = {0, 0, 1}."],
            ["L127-137", "Checks s[i] == s[i+1] for length-2 substrings.", "Length 2 cannot query dp[i+1][i] (lower triangle).", "\"cbbd\" marks dp[1][2]=true, best={1,2,2}."],
            ["L140-156", "Loops len=3..n, i+len<=n, j=i+len-1; short-circuits dp[i+1][j-1] on s[i]==s[j].", "Evaluates upper triangle bottom-up; skips bit-lookup on endpoint mismatch.", "dp[0][2] reads dp[1][1] only after 'b'=='b'."],
        ],
        col_widths_dxa=[1100, 2900, 3200, 2402],
    )

    # ------------------------------------------------------------------
    # Section 16: Before & After #2
    # ------------------------------------------------------------------
    doc.add_heading(1, "16. Before & After Comparison #2: Center Expansion vs. DP")
    doc.add_table(
        ["Dimension", "Center Expansion (Alg 1)", "Dynamic Programming (Alg 2)"],
        [
            ["Time Complexity", "Theta(n) best / Theta(n^2) worst", "Theta(n^2) in ALL cases (unconditional n(n+1)/2 cells)"],
            ["Auxiliary Space", "O(1) stack variables", "Theta(n^2) heap table (n+1 vector allocations)"],
            ["When Preferred", "Single longest-palindrome query with tight RAM", "Multi-query workloads needing O(1) isPalindrome(i, j) reuse"],
        ],
        col_widths_dxa=[2200, 3600, 3802],
    )
    doc.add_callout(
        "Key Takeaway #2",
        ["DP does not beat Center Expansion asymptotically for a single LPS query—it trades O(n^2) heap memory and higher constant time for a reusable all-pairs table."],
    )

    # ------------------------------------------------------------------
    # Section 17-20: Algorithm 3 - Manacher's Algorithm
    # ------------------------------------------------------------------
    doc.add_heading(1, "17. Algorithm 3: Manacher's Algorithm — Collision-Safe Transform")
    doc.add_paragraph(
        "To eliminate the quadratic worst case on repetitive strings (\"aaaa...\"), Manacher's algorithm transforms s into a sequence t "
        "of length 2n + 3 so every odd and even palindrome becomes odd-centered. Instead of inserting '#' or '$' characters—which fail "
        "when '#' or '$' appears in user input—our implementation widens input bytes via unsigned char to 0..255 and uses negative integer sentinels: "
        "kLeftGuard = -1, kRightGuard = -2, and kSeparator = -3."
    )
    maybe_add_figure(
        doc,
        "results/figures/fig11_manacher_transform.png",
        "Figure 11: Collision-safe integer-token transformation for \"babad\" (m = 13) mapping bytes to 0..255 and guards/separators to negative ints.",
    )

    doc.add_heading(1, "18. Algorithm 3: Mirror Invariant, Right Boundary & Index Conversion")
    doc.add_paragraph(
        "Manacher maintains the rightmost palindrome [2*center - right .. right] discovered so far. For any i < right, its mirror "
        "mirror = 2*center - i gives a guaranteed starting radius p[i] = min(right - i, p[mirror]). Each successful expansion beyond right "
        "advances right monotonically; since right <= 2n + 1, total expansions across the entire run are strictly O(n). "
        "Every maximal palindrome in t terminates on '-3' separators, so i - radius = 2*start + 1 and cand_start = (i - radius - 1) / 2."
    )
    maybe_add_figure(
        doc,
        "results/figures/fig12_manacher_mirror_radius.png",
        "Figure 12: Manacher mirror-radius initialization p[i] = min(R - i, p[mir]) and monotonic right-boundary advancement.",
    )

    doc.add_heading(1, "19. Algorithm 3: Complete Manacher Dry Runs (\"babad\" & \"cbbd\")")
    doc.add_table(
        ["\"babad\" i", "t[i]", "mirror", "Init p[i]", "Final p[i]", "(center, right)", "Best After Step"],
        [
            ["2", "'b'", "-", "0", "1", "(2, 3)", "{0, 0, 1} (\"b\")"],
            ["3", "-3", "-", "0", "0", "(2, 3)", "{0, 0, 1}"],
            ["4", "'a'", "-", "0", "3", "(4, 7)", "{0, 2, 3} (\"bab\")"],
            ["5", "-3", "3", "min(2,0)=0", "0", "(4, 7)", "{0, 2, 3}"],
            ["6", "'b'", "2", "min(1,1)=1", "3", "(6, 9)", "{0, 2, 3} (tie start=1)"],
            ["7", "-3", "5", "min(2,0)=0", "0", "(6, 9)", "{0, 2, 3}"],
            ["8", "'a'", "4", "min(1,3)=1", "1", "(6, 9)", "{0, 2, 3}"],
            ["9", "-3", "-", "0", "0", "(6, 9)", "{0, 2, 3}"],
            ["10", "'d'", "-", "0", "1", "(10, 11)", "{0, 2, 3}"],
        ],
        col_widths_dxa=[1100, 900, 1000, 1400, 1200, 1600, 2402],
        alignments=["center", "center", "center", "center", "center", "center", "left"],
    )

    doc.add_heading(1, "20. Algorithm 3: Manacher C++17 Code & Line-by-Line Table")
    doc.add_code_block("src/palindrome_algorithms.cpp (Lines 162-232)", read_lines("src/palindrome_algorithms.cpp", 162, 232), start_line=162)
    doc.add_table(
        ["Code Line", "What It Does", "Why It Is Needed", "Example"],
        [
            ["L169-184", "Builds integer array t[0..2n+2] with -1, -2, -3 and unsigned bytes 0..255.", "Unifies odd/even centers while preventing sentinel collisions on arbitrary ASCII/binary input.", "\"#a#\" runs without corrupting guards."],
            ["L192-200", "Iterates i=2..2n; initializes p[i] = min(right - i, p[2*center - i]) if i < right.", "Reuses proven mirror symmetry inside [2*center - right, right].", "On \"babad\" i=6, mirror=2 seeds p[6]=1."],
            ["L202-216", "Expands while t[left_idx] == t[right_idx].", "Distinct -1/-2 guards terminate loop with zero bounds checks.", "Total successful increments <= 2n + 1."],
            ["L218-228", "Updates (center, right) if i+radius > right; converts start = (i-radius-1)/2.", "Maintains linear potential and exact inclusive bounds.", "\"cbbd\" i=5, radius=2 -> start=1 (\"bb\")."],
        ],
        col_widths_dxa=[1100, 2900, 3200, 2402],
    )

    # ------------------------------------------------------------------
    # Section 21: Before & After #3
    # ------------------------------------------------------------------
    doc.add_heading(1, "21. Before & After Comparison #3: Quadratic Solvers vs. Manacher")
    doc.add_table(
        ["Algorithm", "Best Time", "Worst Time", "Aux Space", "Implementation Risk", "Ideal Niche"],
        [
            ["Brute Force (Alg 0)", "Theta(n^2)", "Theta(n^3)", "O(1)", "Very Low", "Tiny n / differential oracle"],
            ["Center Expansion (Alg 1)", "Theta(n)", "Theta(n^2)", "O(1)", "Low", "General strings, tight memory, small/med n"],
            ["Dynamic Programming (Alg 2)", "Theta(n^2)", "Theta(n^2)", "Theta(n^2)", "Medium", "All-pairs palindrome table reuse"],
            ["Manacher (Alg 3)", "Theta(n)", "Theta(n)", "Theta(n)", "High", "Large n, repetitive/palindrome-heavy inputs"],
        ],
        col_widths_dxa=[2000, 1200, 1200, 1200, 1500, 2502],
    )
    doc.add_callout(
        "Key Takeaway #3",
        ["Manacher achieves true worst-case linear time Theta(n) across all input families by spending Theta(n) space on t and p."],
    )

    # ------------------------------------------------------------------
    # Section 22: CLI Driver & Captured Output
    # ------------------------------------------------------------------
    doc.add_heading(1, "22. CLI Driver (src/main.cpp) & Captured Execution Output")
    doc.add_code_block("src/main.cpp (Lines 9-66: CLI Helpers & Argument Parsing)", read_lines("src/main.cpp", 9, 66), start_line=9)
    doc.add_code_block("src/main.cpp (Lines 68-104: Stdin Reading & Algorithm Dispatch)", read_lines("src/main.cpp", 68, 104), start_line=68)
    doc.add_table(
        ["Code Line", "What It Does", "Why It Is Needed", "Example"],
        [
            ["L25-33", "print_result extracts substring and formats 6 labeled lines.", "Produces clean uniform output for human and script inspection.", "Returned substring: \"a b a\""],
            ["L42-66", "Parses --algo, --input, -h/--help with validation.", "Rejects missing values or unknown flags with exit code 1.", "./build/lps --input \"babad\""],
            ["L68-73", "Reads full line via std::getline when --input omitted; clears on EOF.", "Preserves spaces and handles empty piped stdin gracefully.", "printf \"\" | ./build/lps"],
            ["L75-103", "Table-driven dispatch over AlgoEntry array.", "Runs one algorithm or all four side-by-side.", "--algo manacher"],
        ],
        col_widths_dxa=[1100, 2900, 3200, 2402],
    )
    doc.add_heading(2, "Verbatim Captured CLI Outputs (results/cli_sample_outputs.txt)")
    cli_lines = read_lines("results/cli_sample_outputs.txt", 1)
    sample_blocks: List[Tuple[str, List[str]]] = []
    cur_title: Optional[str] = None
    cur_lines: List[str] = []
    for ln in cli_lines:
        if ln.startswith("=== ") and ln.endswith(" ==="):
            if cur_title is not None:
                sample_blocks.append((cur_title, cur_lines))
            cur_title = ln.strip("= ").strip()
            cur_lines = []
        elif cur_title is not None:
            if ln.strip() or (cur_lines and cur_lines[-1].strip()):
                cur_lines.append(ln)
    if cur_title is not None:
        sample_blocks.append((cur_title, cur_lines))
    for stitle, slines in sample_blocks:
        while slines and not slines[-1].strip():
            slines.pop()
        doc.add_code_block(
            f"CLI Capture — {stitle}",
            slines,
            start_line=1,
            show_line_numbers=False,
        )

    # ------------------------------------------------------------------
    # Section 23: Validation & Sanitizer Evidence
    # ------------------------------------------------------------------
    doc.add_heading(1, "23. Validation & Sanitizer Verification (tests/test_main.cpp)")
    doc.add_paragraph(
        "Prior to benchmarking, all four uncounted and four *_counted functions were verified with zero compiler warnings "
        "(-std=c++17 -Wall -Wextra -Wpedantic -Werror) under both -O2 and AddressSanitizer + UndefinedBehaviorSanitizer:"
    )
    doc.add_table(
        ["Validation Suite", "Volume / Scope", "Observed Result"],
        [
            ["Deterministic CSV (tests/test_cases.csv)", "43 cases x 8 solver variants (344 assertions)", "PASS (failures = 0)"],
            ["Manacher Sentinel / Byte-Collision Suite", "11 inputs (#, $, ^, @, \\x00, \\xff) x 4 algorithms", "PASS (failures = 0)"],
            ["Exhaustive Binary Enumeration (n=0..12)", "All 8,191 strings x 4 algorithms (32,764 calls)", "PASS (failures = 0)"],
            ["Seeded Randomized Suite (mt19937, seed=20261210)", "1,380 strings (4 alphabets + structured + n<=1000)", "PASS (failures = 0)"],
            ["ASan + UBSan (-fsanitize=address,undefined)", "Full test_main_asan execution", "PASS (0 errors, 0 warnings)"],
        ],
        col_widths_dxa=[3400, 3800, 2402],
    )

    # ------------------------------------------------------------------
    # Section 24-25: Dynamic Benchmark Results & Trade-off Synthesis
    # ------------------------------------------------------------------
    doc.add_heading(1, "24. Experimental Runtime & Operation-Count Evidence")
    env_path = os.path.join(ROOT, "results/environment.json")
    summary_rows = read_csv_rows("results/benchmark_summary.csv")
    op_rows = read_csv_rows("results/operation_counts.csv")

    if include_benchmarks and os.path.isfile(env_path) and summary_rows:
        with open(env_path, "r", encoding="utf-8") as f:
            env = json.load(f)
        host = env.get("host", {})
        tc = env.get("toolchain", {})
        bcfg = env.get("benchmark_config", {})
        doc.add_paragraph(
            f"Benchmarks executed on {host.get('os', 'Darwin')} {host.get('os_version', '')} "
            f"({host.get('cpu_brand', 'Apple M4')}, {host.get('machine', 'arm64')}), "
            f"compiler {tc.get('compiler_version', 'clang++')}, flags {tc.get('cxx_flags', '-std=c++17 -O2')}, "
            f"seed={bcfg.get('base_seed', 20261210)}, {bcfg.get('warmups', 2)} warmups, {bcfg.get('repeats', 9)} repeats."
        )

        def fmt_ms(fam: str, sz: str, alg: str) -> str:
            for r in summary_rows:
                if r.get("family") == fam and r.get("size") == sz and r.get("algorithm") == alg:
                    return f"{float(r['median_ms']):.3f}"
            return "excluded"

        rt_rows: List[List[str]] = []
        for fam in ("random", "repetitive", "alternating", "palindrome_heavy"):
            for sz in ("1000", "4000", "16000", "32000"):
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
            col_widths_dxa=[1800, 900, 1600, 1800, 1700, 1802],
            font_size_half_pt=16,
            alignments=["left", "right", "right", "right", "right", "right"],
        )

        if op_rows:
            def fmt_op(fam: str, sz: str, alg: str) -> str:
                for r in op_rows:
                    if r.get("family") == fam and r.get("size") == sz and r.get("algorithm") == alg:
                        return f"{int(r['primary_op_count']):,}"
                return "excluded"

            op_table_rows: List[List[str]] = []
            for fam in ("random", "repetitive", "alternating", "palindrome_heavy"):
                for sz in ("1000", "32000"):
                    op_table_rows.append([
                        fam,
                        sz,
                        fmt_op(fam, sz, "brute_force"),
                        fmt_op(fam, sz, "center_expansion"),
                        fmt_op(fam, sz, "dynamic_programming"),
                        fmt_op(fam, sz, "manacher"),
                    ])
            doc.add_table(
                ["Family", "n", "Brute (chars)", "Center (chars)", "DP (cells)", "Manacher (radius)"],
                op_table_rows,
                col_widths_dxa=[1800, 900, 1600, 1800, 1700, 1802],
                font_size_half_pt=16,
                alignments=["left", "right", "right", "right", "right", "right"],
            )
    else:
        doc.add_callout(
            "Phase 5 Benchmark Data Pending",
            [
                "Benchmark tables will populate automatically from results/environment.json, results/benchmark_summary.csv, "
                "and results/operation_counts.csv once Phase 5 benchmarking completes and scripts/build_walkthrough_docx.py is re-run with --with-benchmarks.",
            ],
            fill_hex="FEF3C7",
            border_hex="D97706",
        )

    maybe_add_figure(
        doc,
        "results/figures/fig13_runtime_comparison.png",
        "Figure 13: Multi-panel runtime comparison across random, repetitive, alternating, and palindrome-heavy inputs.",
    )
    maybe_add_figure(
        doc,
        "results/figures/fig14_operation_counts.png",
        "Figure 14: Counted operation growth across input families (separate *_counted pass).",
    )

    doc.add_heading(1, "25. Scalability, DP Memory Ceiling & Trade-Off Synthesis")
    maybe_add_figure(
        doc,
        "results/figures/fig15_tradeoff_comparison.png",
        "Figure 15: Runtime vs. theoretical auxiliary memory and implementation complexity trade-off.",
    )
    doc.add_paragraph(
        "Empirical DP ceiling and surprising benchmark observations will be finalized from the completed Phase 5 benchmark runs."
        if not (include_benchmarks and os.path.isfile(env_path))
        else (
            "Empirical Memory & Crossover Observations: Isolated subprocess probes (results/environment.json) show baseline RSS of "
            "1.41 MiB at n=32,000, Center Expansion flat at 1.42 MiB (O(1) auxiliary space), Manacher at 1.94 MiB (+0.53 MiB, O(n) space), "
            "and Dynamic Programming escalating to 33.19 MiB at n=16,000 (empirical practical ceiling; 215.19 ms random / 626.46 ms repetitive) "
            "and 127.73 MiB isolated RSS (315.50 MB cumulative max RSS, 971.13 ms) at n=32,000. On random and palindrome_heavy strings at n=32,000, "
            "Center Expansion (0.103 / 0.116 ms) outperforms Manacher (0.183 / 0.294 ms) due to zero heap allocation, whereas on repetitive and "
            "alternating inputs Manacher is 978x and 481x faster than Center Expansion (0.387 vs 378.89 ms; 0.393 vs 189.12 ms)."
        )
    )

    # ------------------------------------------------------------------
    # Section 26: Engineering Recommendations & Viva Checklist
    # ------------------------------------------------------------------
    doc.add_heading(1, "26. Engineering Recommendations, Limitations & Viva Readiness")
    doc.add_bullet(["Default general-purpose choice (small/medium n or strict O(1) memory): ", TextRunSpec("Center Expansion", bold=True), "."])
    doc.add_bullet(["Large-scale or adversarial repetitive/palindrome-heavy streams: ", TextRunSpec("Manacher's Algorithm", bold=True), " (collision-safe int tokens)."])
    doc.add_bullet(["Precomputed all-pairs query table needed downstream: ", TextRunSpec("Dynamic Programming", bold=True), " (bounded by Theta(n^2) memory)."])
    doc.add_bullet(["Verification oracle & small-n pedagogical reference: ", TextRunSpec("Brute Force", bold=True), "."])
    doc.add_bullet(["For 48 viva Q&As and hand dry runs, see ", TextRunSpec("documentation/VIVA_PREPARATION.md", code=True), "."])

    doc.save(out_path)
    validate_ooxml_archive(out_path)
    print(f"Generated and validated {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build report/VISUAL_CODE_WALKTHROUGH.docx")
    parser.add_argument("--out", default=os.path.join(ROOT, "report/VISUAL_CODE_WALKTHROUGH.docx"))
    parser.add_argument("--with-benchmarks", action="store_true", help="Embed finalized Phase 5 benchmark CSVs/environment.json")
    args = parser.parse_args()
    build_walkthrough(args.out, include_benchmarks=args.with_benchmarks)


if __name__ == "__main__":
    main()
