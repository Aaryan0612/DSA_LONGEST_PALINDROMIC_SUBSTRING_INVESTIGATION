# Case Study No. 73: Longest Palindromic Substring Investigation

**Course:** Data Structures and Algorithm II (B.Tech CSE 2025–29, Semester III, Sprint II)  
**Authoritative Spec:** [DSA-II_CaseStudy.pdf](file:///Users/aaryan_kuchekar/Documents/ITM/Sem3/sprint2/DSA/Longest-Palindromic-Substring/references/DSA-II_CaseStudy.pdf)

---

## 1. Project Overview & Problem Statement

This repository presents a reproducible, evidence-based algorithmic investigation of the **Longest Palindromic Substring (LPS)** problem in **C++17**. Given a complete-line ASCII string `s` of length $n \ge 0$, every solver locates the longest contiguous palindromic substring and returns its **0-based inclusive bounds**:

```cpp
struct Answer {
    int start = -1;  // 0-based inclusive start (-1 if empty)
    int end = -1;    // 0-based inclusive end   (-1 if empty)
    int length = 0;  // end - start + 1       (0 if empty)
};
```

Ties between maximum-length palindromes (such as `"bab"` and `"aba"` in `"babad"`) are resolved deterministically by choosing the **earliest starting index** (`"bab"`, `{0, 2, 3}`).

### Key Features
- **Four C++17 Solvers + Zero-Overhead Instrumentation:** All algorithms are implemented once via `template<bool CountOps>` with C++17 `if constexpr` so timed runs incur zero operation-counting overhead while `*_counted` counterparts emit exact step counts.
- **Collision-Safe Manacher Implementation:** Transforms `s` into `std::vector<int>` (`2n + 3`) using negative sentinels (`-1`, `-2`, `-3`) and `unsigned char`-widened input bytes (`0..255`), preventing sentinel collisions on strings containing `#`, `$`, `^`, spaces, or NUL bytes.
- **Multi-Tier Pre-Benchmark Verification:** 43 deterministic CSV cases (`344` assertions), 11 Manacher raw-byte collision tests, all `8,191` exhaustive binary strings ($n = 0..12$), `1,380` seeded random strings (`seed = 20261210`), and `-fsanitize=address,undefined` (ASan/UBSan).
- **Reproducible Benchmarking & 15 Publication Figures:** `std::chrono::steady_clock` median/min/max timing across 4 input families (`random`, `repetitive`, `alternating`, `palindrome_heavy`), isolated subprocess RSS probes, analytical report (`5–7` pages), visual code walkthrough, and 4-slide presentation.

---

## 2. Implemented Algorithms

| # | Algorithm | Best Time | Worst Time | Aux Space | Source Entry Points |
| :-: | :--- | :---: | :---: | :---: | :--- |
| 0 | **Brute Force Baseline** | $\Theta(n^2)$ | $\Theta(n^3)$ | $O(1)$ | `brute_force`, `brute_force_counted` |
| 1 | **Center Expansion** ($2n - 1$ odd/even centers) | $\Theta(n)$ | $\Theta(n^2)$ | $O(1)$ | `center_expansion`, `center_expansion_counted` |
| 2 | **Bottom-Up Dynamic Programming** (`vector<vector<bool>>`) | $\Theta(n^2)$ | $\Theta(n^2)$ | $\Theta(n^2)$ | `dynamic_programming`, `dynamic_programming_counted` |
| 3 | **Manacher's Algorithm** (collision-safe `int` tokens) | $\Theta(n)$ | $\Theta(n)$ | $\Theta(n)$ | `manacher`, `manacher_counted` |

---

## 3. Repository Structure

```text
.
├── CMakeLists.txt                       # CMake build definition (C++17, -Wall -Wextra -Wpedantic -Werror)
├── Makefile                             # Native GNU Make build/test/asan/clean targets
├── README.md                            # Project guide (this file)
├── references/                          # Read-only assignment PDF, handbook, before/after DOCX, PPTX, docx skill
├── src/
│   ├── palindrome_algorithms.hpp        # Answer, OpCounts, extract_substring, 8 solver declarations
│   ├── palindrome_algorithms.cpp        # Shared update_best + 4 template<bool CountOps> engines
│   └── main.cpp                         # CLI driver (--algo, --input, std::getline stdin)
├── tests/
│   ├── test_cases.csv                   # 43 deterministic & adversarial cases (inclusive bounds)
│   └── test_main.cpp                    # CSV, sentinel, 8,191 exhaustive, 1,380 random & OpCounts suite
├── benchmarks/
│   ├── benchmark.cpp                    # Timed steady_clock runner, isolated RSS probes, op-count exporter
│   ├── benchmark_config.md              # Dataset families, sizes, seeds, and measurement settings
│   ├── run_benchmarks.sh                # End-to-end build -> benchmark -> plot reproducibility script
│   └── plot_benchmarks.py               # Generates fig03, fig13, fig14, fig15 from CSVs/JSON
├── results/
│   ├── cli_sample_outputs.txt           # Captured ./build/lps output on representative inputs
│   ├── raw_benchmark_runs.csv           # 1,332 individual timed trials
│   ├── benchmark_summary.csv            # 148 aggregated (median/min/max/mean/stddev) summaries
│   ├── operation_counts.csv             # 148 un-timed *_counted step records
│   ├── environment.json                 # Host CPU/OS, compiler flags, and isolated/probe RSS data
│   └── figures/                         # 15 labelled 300-DPI PNG figures (fig01..fig15)
├── documentation/
│   ├── REQUIREMENTS_TRACEABILITY.md     # Full RTM mapping CaseStudy.pdf & Brief requirements
│   ├── ALGORITHM_DESIGN.md              # Formal contract, pseudocode, proofs, complexity derivations
│   ├── CODE_WALKTHROUGH.md              # Line-by-line C++17 walkthrough & concept explanations
│   ├── TESTING_AND_VALIDATION.md        # Validation suite design, counts, and ASan/UBSan logs
│   ├── BENCHMARK_METHODOLOGY.md         # Timing protocol, RSS probes, and empirical observations
│   ├── LIMITATIONS.md                   # Scope, DP memory wall, worst-case inputs, threats to validity
│   └── VIVA_PREPARATION.md              # 48 viva Q&As + complete dry runs for "babad" & "cbbd"
├── report/
│   ├── CASE_STUDY_73_REPORT.docx        # Analytical report (editable DOCX)
│   ├── CASE_STUDY_73_REPORT.pdf         # Rendered 5–7 page analytical report PDF
│   ├── VISUAL_CODE_WALKTHROUGH.docx     # Complete 26-section visual code walkthrough (DOCX)
│   ├── VISUAL_CODE_WALKTHROUGH.pdf      # Rendered visual walkthrough PDF
│   └── REFERENCES.md                    # External URLs (LeetCode #5, HackerRank) & course references
├── presentation/
│   └── CASE_STUDY_73_PRESENTATION.pptx  # 4-slide presentation with clickable relative hyperlinks
└── scripts/
    ├── generate_diagrams.py             # Generates fig01, fig02, fig04..fig12 (300 DPI)
    ├── ooxml_builder.py                 # Zero-dependency OOXML (.docx / .pptx) builder & validator
    ├── build_report_docx.py             # Builds report/CASE_STUDY_73_REPORT.docx
    ├── build_walkthrough_docx.py        # Builds report/VISUAL_CODE_WALKTHROUGH.docx
    ├── build_presentation_pptx.py       # Builds presentation/CASE_STUDY_73_PRESENTATION.pptx
    └── pdf_to_png.m                     # Objective-C PDFKit 2x PNG page renderer -> build/pdf_to_png
```

---

## 4. Requirements & Quick Start

### Toolchain Requirements
- **Compiler:** C++17 compiler (`Apple clang++ 21.0.0` or `g++` supporting `-std=c++17`, `-Wall -Wextra -Wpedantic -Werror`, and `-fsanitize=address,undefined`).
- **Build Tool:** GNU `make` (included via Xcode Command Line Tools on macOS; `CMakeLists.txt` is also provided for CMake >= 3.16 environments).
- **Plotting & Document Scripts:** Python 3.14 (`matplotlib`, `numpy`, `pillow`).

### Build, Run & Validate

```bash
# 1. Build the CLI binary (build/lps) with -std=c++17 -Wall -Wextra -Wpedantic -Werror -O2
make

# 2. Run on a direct --input string or via stdin (preserves spaces & empty input)
./build/lps --input "babad"
./build/lps --algo manacher --input "cbbd"
printf "a b a\n" | ./build/lps
printf "" | ./build/lps

# 3. Run the complete validation suite (deterministic, sentinel, 8,191 exhaustive, 1,380 random)
make test

# 4. Run the full suite under AddressSanitizer + UndefinedBehaviorSanitizer
make test-asan

# 5. Reproduce all benchmarks and benchmark figures (9 repeats, 2 warm-ups)
./benchmarks/run_benchmarks.sh 9 2
```

*(Direct `clang++` equivalent if `make` is unavailable: `clang++ -std=c++17 -Wall -Wextra -Wpedantic -Werror -O2 -Isrc src/main.cpp src/palindrome_algorithms.cpp -o build/lps`.)*

---

## 5. Key Reports & Presentation Deliverables

- **Analytical Report (5–7 pages):** [CASE_STUDY_73_REPORT.pdf](file:///Users/aaryan_kuchekar/Documents/ITM/Sem3/sprint2/DSA/Longest-Palindromic-Substring/report/CASE_STUDY_73_REPORT.pdf) ([.docx](file:///Users/aaryan_kuchekar/Documents/ITM/Sem3/sprint2/DSA/Longest-Palindromic-Substring/report/CASE_STUDY_73_REPORT.docx))
- **Visual Code & Dry-Run Walkthrough:** [VISUAL_CODE_WALKTHROUGH.pdf](file:///Users/aaryan_kuchekar/Documents/ITM/Sem3/sprint2/DSA/Longest-Palindromic-Substring/report/VISUAL_CODE_WALKTHROUGH.pdf) ([.docx](file:///Users/aaryan_kuchekar/Documents/ITM/Sem3/sprint2/DSA/Longest-Palindromic-Substring/report/VISUAL_CODE_WALKTHROUGH.docx))
- **4-Slide Executive Presentation:** [CASE_STUDY_73_PRESENTATION.pptx](file:///Users/aaryan_kuchekar/Documents/ITM/Sem3/sprint2/DSA/Longest-Palindromic-Substring/presentation/CASE_STUDY_73_PRESENTATION.pptx)
- **Viva Preparation & Traces:** [VIVA_PREPARATION.md](file:///Users/aaryan_kuchekar/Documents/ITM/Sem3/sprint2/DSA/Longest-Palindromic-Substring/documentation/VIVA_PREPARATION.md)
