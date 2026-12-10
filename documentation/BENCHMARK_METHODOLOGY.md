# Benchmark Methodology & Empirical Analysis — Case Study No. 73

## 1. Experimental Design & Fairness Guarantees

To ensure an apples-to-apples comparison across **Brute Force**, **Center Expansion**, **Dynamic Programming (DP)**, and **Manacher's Algorithm**, all experiments follow a strict separation of concerns in `benchmarks/benchmark.cpp`:

1. **Identical Seeded Datasets Outside Timing:** Each `(family, size)` input string is constructed once before benchmarking using `std::mt19937` with base seed `20261210U` (`seed = 20261210U ^ (n * 2654435761U) ^ family_offset`). Input generation time is never included in algorithm timings, and all algorithms at a given `(family, size)` receive the exact same string (recorded by 64-bit FNV-1a `input_hash` in `results/benchmark_summary.csv`).
2. **Pre-Timing Correctness Validation:** Before timed trials begin for each `(family, size)`, every active algorithm runs once to verify that (a) its `Answer{start, end, length}` satisfies `is_palindrome_span(input, ans)` and (b) all active algorithms return identical `(start, end, length)` tuples under the earliest-start tie-breaking policy.
3. **Zero Instrumentation Overhead in Timed Trials:** Timed runs invoke only the uncounted functions (`brute_force`, `center_expansion`, `dynamic_programming`, `manacher`), which instantiate `brute_force_impl<false>`, etc., via `if constexpr (CountOps)` in `src/palindrome_algorithms.cpp` so zero counter increments exist in the compiled `-O2` loop. Operation counts are collected in a separate un-timed pass calling `*_counted`.
4. **Warm-up, Repeats & Dead-Code Prevention:** Each `(family, size, algorithm)` cell executes `2` untimed warm-up runs followed by `9` timed runs (`std::chrono::steady_clock`). To prevent compiler dead-code elimination without adding branch/overhead inside `[t0, t1]`, the returned `Answer` fields are folded into `volatile std::uint64_t g_dce_sink` immediately after `t1`.
5. **Summary Statistics:** Both raw run samples (`results/raw_benchmark_runs.csv`) and aggregated `median`, `min`, `max`, `mean`, and sample `stddev` (`results/benchmark_summary.csv`) are reported. Median is emphasized in plots and tables because single-process OS scheduling jitter occasionally produces right-skewed `max` spikes on microsecond-scale runs.

---

## 2. Host Environment & Measurement Resolution

Recorded automatically in `results/environment.json`:
- **CPU / Memory:** Apple M4 (`arm64`, 10 logical CPUs, 16 GiB physical RAM)
- **OS:** macOS `26.7.3` (Darwin `25G342`)
- **Compiler:** `Apple clang version 21.0.0 (clang-2100.3.34.2)`, flags `-std=c++17 -Wall -Wextra -Wpedantic -Werror -O2`
- **Timer Granularity Note:** On Apple Silicon (`mach_absolute_time` backing `std::chrono::steady_clock`), the hardware counter ticks at `24 MHz` (~`41.67 ns` resolution). Consequently, ultra-fast sub-microsecond runs at $n = 50$ (`0.166 us` for Center Expansion on random) quantize into ~41.7 ns steps; for $n \ge 250$, durations span tens to hundreds of thousands of nanoseconds, well above timer quantization.

---

## 3. Input Families & Why All Four Matter

| Family | Pattern | Palindromic Density | Purpose in Study |
| :--- | :--- | :--- | :--- |
| **A (`random`)** | Uniform lowercase `'a'..'z'` | Sparse ($L_{\max} \approx 3\text{–}7$) | Tests typical/average behavior where mismatches occur immediately. |
| **B (`repetitive`)** | `"aaaa..."` | Maximal ($\frac{n(n+1)}{2}$ palindromes) | Worst case for Brute Force ($O(n^3)$), Center Expansion ($O(n^2)$), and DP cache writes. |
| **C (`alternating`)** | `"abab..."` | Maximal at odd lengths ($L_{\max} = n$ or $n-1$) | Triggers quadratic expansion on all odd centers while failing even centers immediately. |
| **D (`palindrome_heavy`)** | Concatenated mirrored blocks + central $n/2$ palindrome | High local + global embedded palindrome ($L_{\max} = \lfloor n/2 \rfloor$) | Tests non-uniform workloads with large embedded palindromes surrounded by mixed boundaries. |

---

## 4. Key Empirical Timing Findings

### 4.1 Small-to-Medium Baseline Comparison ($n \le 1{,}000$, Figure 3)
- On **Family B (`repetitive`)** at $n = 1{,}000$:
  - **Brute Force:** `46.668 ms` median (`83,458,250` char comparisons)
  - **Dynamic Programming:** `1.009 ms` median (`500,500` cells)
  - **Center Expansion:** `0.387 ms` median (`499,500` char comparisons)
  - **Manacher:** `0.014 ms` median (`3,998` radius comparisons — **~3,333x faster** than Brute Force!)
- On **Family A (`random`)** at $n = 1{,}000$, Brute Force drops to `0.488 ms` (`519,470` comparisons) because non-matching pairs fail on the first character ($\Theta(n^2)$ effective work), yet it remains `~89x` slower than Manacher (`0.0055 ms`) and `~157x` slower than Center Expansion (`0.0031 ms`).

### 4.2 Common Comparison Point ($n = 4{,}000$, Figure 15)
| Algorithm | Random (`ms`) | Repetitive (`ms`) | Alternating (`ms`) | Palindrome-Heavy (`ms`) | Theoretical Space |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Center Expansion** | `0.012` | `5.975` | `2.977` | `0.013` | $O(1)$ (~48 B scalars) |
| **Dynamic Programming** | `12.371` | `21.498` | `14.695` | `12.453` | $O(n^2)$ (~2.01 MiB bit-packed) |
| **Manacher** | `0.022` | `0.047` | `0.055` | `0.035` | $O(n)$ (~62.5 KiB `int` vectors) |

### 4.3 Extended Scaling ($n = 32{,}000$, Figures 13 & 14)
- **Surprising Practical Crossover (Random & Palindrome-Heavy):** On `random` at $n = 32{,}000$, **Center Expansion** (`0.103 ms`) outperforms **Manacher** (`0.183 ms`) by **~1.77x**, and on `palindrome_heavy` (`0.116 ms` vs `0.294 ms`) by **~2.53x**. Two hardware/algorithmic reasons explain this:
  1. Center Expansion uses **$O(1)$ registers only** (zero heap allocations), whereas Manacher allocates and initializes two `std::vector<int>` buffers of length $2n + 3 = 64{,}003$ (`~500 KiB` total).
  2. As verified in `results/operation_counts.csv` at $n = 16{,}000$ (`random`), Center Expansion performs **fewer** comparisons (`33,264` byte comparisons) than Manacher (`49,241` integer-array radius comparisons, because Manacher also compares separator guards `-3` around every character).
- **Where Center Expansion Collapses (Repetitive & Alternating):** On `repetitive` at $n = 32{,}000$, Center Expansion climbs quadratically to **`378.886 ms`**, which is **978x slower** (`378.8859 / 0.387375 = 978.1x`) than Manacher (**`0.387 ms`**). On `alternating` at $n = 32{,}000$, Center Expansion takes **`189.119 ms`** vs **`0.393 ms`** for Manacher (**481x slower**). Only Manacher guarantees sub-millisecond $O(n)$ scaling across *all* four input families.

---

## 5. Memory Analysis: Theoretical vs. Isolated Subprocess RSS

We strictly separate **theoretical auxiliary space** from **measured process RSS**:

- **Theoretical Auxiliary Space:**
  - Brute Force & Center Expansion: **$O(1)$** (constant integer variables).
  - Dynamic Programming (`std::vector<std::vector<bool>>`): **$\Theta(n^2)$** bit-packed (`n * ceil(n/64) * 8 + n * sizeof(vector<bool>)` bytes $\approx n^2/8$ bytes, plus $n$ separate heap allocations). Note that a byte-per-cell `uint8_t` table would consume ~8x more memory ($n^2$ bytes: `256 MB` at $n=16{,}000$, `1.024 GB` at $n=32{,}000$).
  - Manacher (`std::vector<int> t, p` of size $2n + 3$): **$\Theta(n)$** (`2 * (2n + 3) * 4` bytes $\approx 16n$ bytes).

- **Measured Isolated Subprocess Peak RSS (`getrusage(RUSAGE_SELF).ru_maxrss`):**
  Running `--memory-probe` in separate child processes isolates per-run heap growth above the `~1.38–1.41 MiB` C++ runtime + input baseline:

| Size $n$ | Baseline RSS (`MiB`) | Center Expansion (`MiB`) | Manacher (`MiB`) | DP (`MiB`) | DP Delta Over Baseline (`MiB`) |
| :---: | :---: | :---: | :---: | :---: | :---: |
| `4,000` | `1.38` | `1.38` | `1.45` | `3.47` | `+2.09 MiB` |
| `8,000` | `1.39` | — | `1.55` | `9.44` | `+8.05 MiB` |
| `16,000` | `1.41` | `1.41` | `1.69` | `33.19` | `+31.78 MiB` |
| `32,000` | `1.41` | `1.42` | `1.94` | `127.73` | `+126.33 MiB` |

*(Isolated `ru_maxrss` measurements still include static Mach-O binary/libc pages and allocator page rounding, so the `Delta Over Baseline` column reflects incremental allocator footprint rather than pure algorithm bytes.)*

### Empirical Max Practical DP Size
- Based on both runtime and memory scaling (`--dp-probe` and full multi-family trials), **`n = 16,000`** is the empirical maximum practical DP input size for interactive/repeated benchmarking in this environment (`33.19 MiB` isolated RSS, `215.19 ms` on random, **`626.46 ms`** on repetitive due to unconditional `dp[i][j] = true` bit-writes and `dp[i+1][j-1]` lookups across $1.28 \times 10^8$ cells).
- At $n = 32{,}000$, DP consumes `127.73 MiB` isolated RSS (`315.50 MB` cumulative RSS in sequential `--dp-probe`) and `971.13 ms` for a single random run (~`2.8 s` projected on repetitive), confirming that DP's $O(n^2)$ space and cache-thrashing diagonal writes render it impractical beyond $n \approx 16{,}000$.
