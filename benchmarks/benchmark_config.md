# Benchmark Configuration — Case Study No. 73

**Runner:** `benchmarks/run_benchmarks.sh`  
**Harness Source:** `benchmarks/benchmark.cpp`  
**Plotter:** `benchmarks/plot_benchmarks.py`  
**Environment Record:** `results/environment.json`

---

## 1. Compiler, Timing & Trial Settings

| Parameter | Configured Value | Notes |
| :--- | :--- | :--- |
| **Compiler** | `Apple clang version 21.0.0` (`clang++`) | `arm64-apple-darwin25.6.0` |
| **Compile Flags** | `-std=c++17 -Wall -Wextra -Wpedantic -Werror -O2` | Matches `Makefile` release target `benchmark` |
| **Timer Clock** | `std::chrono::steady_clock` | Monotonic hardware clock (~41.67 ns / 24 MHz tick on Apple M4) |
| **Warm-up Runs** | `2` per `(family, size, algorithm)` | Executed outside timed accumulation |
| **Timed Repeats** | `9` per `(family, size, algorithm)` | Exceeds minimum requirement (`>= 7`) for every cell (`148` summary rows, `1,332` raw runs) |
| **DCE Safeguard** | `volatile std::uint64_t g_dce_sink` | Updated from `Answer{start, end, length}` immediately after `t1` |
| **Correctness Guard** | Cross-algorithm `Answer` equality + palindrome check | Executed once per `(family, size)` outside timed loop |
| **Op-Count Pass** | Separate un-timed pass calling `*_counted` | Zero instrumentation overhead in timed runs |

---

## 2. Deterministic Dataset Generation

All inputs are generated **outside** the timed loop using `std::mt19937` seeded per `(family, size)` via:
```cpp
seed = 20261210U ^ (uint32_t(n) * 2654435761U) ^ family_seed_offset;
```
Every algorithm at a given `(family, size)` receives the exact same `std::string` instance (verified by identical 64-bit FNV-1a `input_hash` recorded in `results/raw_benchmark_runs.csv` and `results/benchmark_summary.csv`).

| Family ID | Name | Construction Rule | Longest Palindrome Scaling |
| :--- | :--- | :--- | :--- |
| **A** | `random` | Uniform lowercase ASCII `'a'..'z'` | $O(\log n)$ typical (`len = 3..7` for $n \le 32{,}000$) |
| **B** | `repetitive` | Constant `'a'` repeated $n$ times (`"aaaa..."`) | $n$ (every substring is a palindrome) |
| **C** | `alternating` | Periodic `"abab..."` (`i % 2 == 0 ? 'a' : 'b'`) | $n - 1$ for even $n$, $n$ for odd $n$ |
| **D** | `palindrome_heavy` | Prefix concatenated mirrored blocks (~$n/4$) + embedded mirrored palindrome (~$n/2$) + suffix mirrored blocks (~$n/4$) with 1-char random bridges | $\lfloor n/2 \rfloor$ (`25` at $n=50$ up to `16,000` at $n=32{,}000$) |

---

## 3. Input Sizes & Algorithm Budget Cutoffs

Tested size grid: `50, 100, 250, 500, 1000, 2000, 4000, 8000, 12000, 16000, 32000`.

| Algorithm | Function | Tested Sizes ($n$) | Cutoff & Justification |
| :--- | :--- | :--- | :--- |
| **Brute Force** | `brute_force` | `50, 100, 250, 500, 1000` | Excluded for $n > 1{,}000$: at $n=1{,}000$ repetitive it already takes `46.67 ms` (`83.46M` comparisons); $O(n^3)$ scales to ~`3.0 s` at $n=4{,}000$ per run. |
| **Dynamic Programming** | `dynamic_programming` | `50 .. 16000` (10 sizes) | **Empirical max practical DP size = `16,000`**: at $n=16{,}000$ bit-packed `vector<vector<bool>>` reaches `33.19 MiB` isolated RSS and `626.46 ms` on repetitive (`215.19 ms` on random); probing $n=32{,}000$ reaches `127.73 MiB` isolated RSS (`315.50 MB` cumulative process RSS) and `971.13 ms` single-run latency (`--dp-probe`). |
| **Center Expansion** | `center_expansion` | `50 .. 32000` (all 11 sizes) | $O(1)$ space; worst-case $O(n^2)$ reaches `378.89 ms` on repetitive at $n=32{,}000$, while remaining `0.103 ms` on random. |
| **Manacher** | `manacher` | `50 .. 32000` (all 11 sizes) | $O(n)$ time and space; bounded at `0.183–0.393 ms` across all 4 families at $n=32{,}000$. |

---

## 4. Output Artifacts Generated

- `results/raw_benchmark_runs.csv` — `1,332` individual trial timings (`148` `(family, size, algorithm)` cells $\times$ `9` repeats)
- `results/benchmark_summary.csv` — `148` aggregated rows (`median`, `min`, `max`, `mean`, `stddev` in both `us` and `ms`)
- `results/operation_counts.csv` — `148` un-timed operation-count rows from `*_counted` variants
- `results/environment.json` — Host specs, compiler flags, isolated subprocess `getrusage` RSS probes, and `--dp-probe` ceiling curve
- `results/figures/fig03_brute_vs_optimized.png`
- `results/figures/fig13_runtime_comparison.png`
- `results/figures/fig14_operation_counts.png`
- `results/figures/fig15_tradeoff_comparison.png`
