# Limitations, Assumptions, and Threats to Validity

Project: **Case Study No. 73 — Longest Palindromic Substring Investigation**  
Date Updated: `2026-12-10`

---

## 1. Input Representation & Language-Scope Limitations

1. **ASCII Byte-Based `std::string` Indexing vs. Unicode / UTF-8:**
   - All four solvers in [palindrome_algorithms.cpp](file:///Users/aaryan_kuchekar/Documents/ITM/Sem3/sprint2/DSA/Longest-Palindromic-Substring/src/palindrome_algorithms.cpp) operate on raw bytes (`s[i]` cast via `unsigned char` to `0..255`).
   - Multi-byte UTF-8 characters (e.g., `"é"` = `0xC3 0xA9`, emojis, or combining diacritics) are asymmetric at the byte level. Byte-wise reversal treats `"é"` as two distinct bytes rather than one character and cannot recognize multi-byte Unicode palindromes. Supporting UTF-8 properly would require decoding into `std::vector<char32_t>` code points (or Unicode grapheme clusters) and mapping token indices back to byte offsets.
2. **Strict Case Sensitivity (`'A' != 'a'`):**
   - Exact byte equality means `"Aa"` returns `"A"` (`[0, 0]`, length 1) and `"Racecar"` returns `"aceca"` (`[1, 5]`, length 5). Case-insensitive matching requires explicit pre-normalization (e.g., ASCII `std::tolower` or Unicode case folding), which is intentionally outside this contract.
3. **Verbatim Whitespace & Punctuation:**
   - Spaces and punctuation are preserved as significant characters (`"a b a"` is a 5-character palindrome; `"madam, I'm Adam"` returns `"madam"`, length 5, not the full phrase). Real-world natural-language palindrome detectors often strip punctuation and whitespace first.
4. **Empty String Extension & `int` Indexing Bounds:**
   - Empty input `""` is supported as an explicit extension (`Answer{-1, -1, 0}`), whereas LeetCode #5 requires $1 \le |s| \le 1000$.
   - `Answer` stores 32-bit signed `int` coordinates (`start`, `end`, `length`), and Manacher builds `std::vector<int>` of size `2 * n + 3`. Strings larger than $\approx 10^9$ bytes would overflow `int` (already unreachable under DP's $O(n^2)$ memory wall).

---

## 2. Algorithmic & Scalability Limitations (Backed by Phase 5 Evidence)

| Algorithm | Limitation / Failure Mode | Empirical Evidence (`Apple M4`, `-O2`, `seed=20261210`) | Required Safeguard |
| :--- | :--- | :--- | :--- |
| **Brute Force (`Alg 0`)** | $\Theta(n^3)$ worst-case cubic blowup on repetitive/alternating inputs. | At `n = 1,000` repetitive: `46.668 ms` and `83,458,250` char comparisons (vs. `0.014 ms` for Manacher — **3,314×** slower). | Restrict to small inputs ($n \le 1{,}000$) and differential oracle verification only. |
| **Center Expansion (`Alg 1`)** | Degrades from $\Theta(n)$ expected time to $\Theta(n^2)$ worst-case on repetitive (`"aaa..."`) or alternating (`"abab..."`) strings where every center expands to the boundary. | At `n = 32,000`: `0.103 ms` (`random`) and `0.116 ms` (`palindrome_heavy`), **but** spikes to **`378.886 ms`** (`511,984,000` char comparisons) on `repetitive` and **`189.119 ms`** (`256,015,999` comparisons) on `alternating` (vs. `0.387 ms` / `0.393 ms` for Manacher — **978×** / **481×** slower). | Switch to Manacher when worst-case latency SLA is required or inputs may contain long repetitive/periodic runs. |
| **Dynamic Programming (`Alg 2`)** | Unconditional $\Theta(n^2)$ time across all families plus $\Theta(n^2)$ heap memory (`n + 1` separate `vector<bool>` allocations), causing L2/L3 cache thrashing and rapid RAM growth. | **Empirical max practical DP size = `16,000`**: `33.19 MiB` isolated RSS, `215.186 ms` (`random`), `626.457 ms` (`repetitive`). Probing `n = 32,000` (`--dp-probe`) escalates to **`127.73 MiB` isolated RSS** (`315.50 MB` cumulative process max RSS) and **`971.126 ms`** single-run latency. | Cap DP inputs at $n \le 16{,}000$ (or flatten to upper-triangular 1D storage if all-pairs lookup is truly required). |
| **Manacher (`Alg 3`)** | Higher implementation complexity (sentinel collision risk if using `char`, mirror clamping `min(right - i, p[mirror])`, `(i - radius - 1) / 2` conversion) and $O(n)$ vector allocation overhead (`2 * n + 3` ints) on tiny/random inputs. | At `n = 50`..`32,000` on `random` and `palindrome_heavy`, Manacher (`0.183 ms` random / `0.294 ms` palindrome-heavy at `n = 32,000`) is **1.8×–2.5× slower** than Center Expansion (`0.103 ms` / `0.116 ms`) because it unconditionally builds two `2n+3` integer vectors and inspects `2n-1` centers with `2n+1` to `~3n` radius checks. | Enforce collision-safe integer sentinels (`-1`, `-2`, `-3` + `unsigned char` `0..255`), verify against Brute Force oracle, and prefer Center Expansion on strict $O(1)$-RAM or tiny-$n$ non-repetitive workloads. |

---

## 3. Experimental, Hardware & Measurement Threats to Validity

1. **Single-Host Hardware & OS Dependence:**
   - All timings were measured on one machine (`Darwin 26.7.3`, `Apple M4`, 10 logical CPUs, 16 GiB RAM, `Apple clang 21.0.0 -O2`) recorded in [environment.json](file:///Users/aaryan_kuchekar/Documents/ITM/Sem3/sprint2/DSA/Longest-Palindromic-Substring/results/environment.json). Absolute latencies and cache-pressure thresholds (such as DP's `n = 16,000` inflection) will shift on x86_64 CPUs, other compilers (`g++`), or systems with smaller L2/L3 caches.
2. **Microsecond Scheduling Jitter at Small $n$:**
   - At $n = 50..250$, sub-microsecond runs (`0.208–0.792 µs`) approach timer resolution and OS scheduling noise (seen as occasional single-trial `max_us` spikes in [benchmark_summary.csv](file:///Users/aaryan_kuchekar/Documents/ITM/Sem3/sprint2/DSA/Longest-Palindromic-Substring/results/benchmark_summary.csv), e.g., `random n=50 manacher` median `0.459 µs`, max `4.333 µs`). Reporting **median** alongside min/max across 9 repeats (after 2 warm-ups) mitigates outlier distortion.
3. **Theoretical Auxiliary Space vs. Process RSS:**
   - OS `getrusage(RUSAGE_SELF)` (`ru_maxrss`) includes shared dynamic libraries, page-table granularity, and binary static segments (`1.375 MiB` baseline at `n = 4,000`, `1.4062 MiB` at `n = 32,000`). Isolated subprocess probes isolate `DP` (`33.19 MiB` at `16,000`, `127.73 MiB` at `32,000`) and `Manacher` (`1.9375 MiB` at `32,000`) growth cleanly, while `O(1)` Center Expansion stays flat at `1.4219 MiB` (`+0.0156 MiB` over baseline).
4. **Testing Scope Limitations:**
   - Exhaustive enumeration covers all `8,191` binary (`{'a','b'}`) strings for `n = 0..12`—larger lengths and full 256-byte alphabets are covered via `1,380` seeded randomized cases, `43` deterministic CSV cases, and `11` Manacher byte/sentinel collision inputs (`0` failures under `-O2` and ASan/UBSan). Exhaustive coverage beyond $n = 12$ is combinatorially infeasible ($2^{13} \dots 2^n$).
5. **External Reference Verification Limit:**
   - HackerRank *Challenging Palindromes* (*Build a Palindrome*) problem rules and $\sum |a|, \sum |b| \le 10^5$ bounds were verified via search grounding on `2026-12-10`, whereas the exact per-query bound on `q` was not printed in the retrieved search summary and could not be directly fetched due to sandbox network boundaries (documented in [REFERENCES.md](file:///Users/aaryan_kuchekar/Documents/ITM/Sem3/sprint2/DSA/Longest-Palindromic-Substring/report/REFERENCES.md)).
