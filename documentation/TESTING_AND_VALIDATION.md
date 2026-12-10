# Testing and Validation Report

Project: **Case Study No. 73 — Longest Palindromic Substring Investigation**  
Files Covered: [`tests/test_cases.csv`](../tests/test_cases.csv), [`tests/test_main.cpp`](../tests/test_main.cpp), [`src/palindrome_algorithms.hpp`](../src/palindrome_algorithms.hpp), [`src/palindrome_algorithms.cpp`](../src/palindrome_algorithms.cpp)  
Date Verified: `2026-12-10`

---

## 1. Validation Strategy and Oracle Design

All four C++17 solvers (`brute_force`, `center_expansion`, `dynamic_programming`, `manacher`) and their instrumented `*_counted` counterparts (`brute_force_counted`, `center_expansion_counted`, `dynamic_programming_counted`, `manacher_counted`) were validated prior to benchmarking against a three-tier verification pipeline in `tests/test_main.cpp`:

1. **Deterministic CSV Specification Suite** (`tests/test_cases.csv`): 43 hand-verified and oracle-checked test cases covering required baselines, tie policies, whitespace, punctuation, case sensitivity, odd/even overlaps, and $n = 1000$ boundary strings.
2. **Manacher Sentinel & Raw-Byte Collision Suite**: 11 targeted strings containing classic ASCII sentinel characters (`#`, `$`, `^`, `@`) and extreme byte values (`\x00`, `\x01`, `\x02`, `\xfe`, `\xff`) to prove the collision-safe integer token encoding (`-1`, `-2`, `-3`, and `0..255`).
3. **Exhaustive & Seeded Randomized Equivalence Suites**:
   - Exhaustive binary enumeration over all $2^n$ strings over `{'a', 'b'}` for $0 \le n \le 12$ ($8,191$ strings total).
   - Seeded `std::mt19937` (`seed = 20261210U`) randomized suite across $1,380$ generated strings spanning multiple alphabets, lengths ($0 \le n \le 1000$), and adversarial structural distributions.
4. **Property Invariant Oracle**: Independent structural and optimality verification checking boundaries, inclusive length identity, byte-for-byte symmetry, optimality, and earliest-start tie resolution.

### Independent Oracle Design
- For small and medium inputs ($n \le 150$), `verify_properties(..., check_optimality_oracle=true)` independently scans all index pairs $(i, j)$ with $j - i + 1 \ge \text{ans.length}$ to confirm that no strictly longer palindrome exists and no equal-length palindrome starts at $i < \text{ans.start}$.
- For `tests/test_cases.csv`, expected outputs (`expected_substring`, `expected_start`, `expected_end`, `expected_length`) were independently cross-verified using an external Python reference oracle enforcing inclusive coordinates (`length = end - start + 1`, with `{-1, -1, 0}` for `""`), byte-for-byte reversal, and earliest-start ties.
- For large randomized strings ($121 \le n \le 1000$), `center_expansion`, `dynamic_programming`, and `manacher` are cross-checked for exact `Answer` equality alongside non-oracle property invariants (bounds, length identity, symmetry, and `extract_substring` consistency).

---

## 2. Deterministic Test Dataset (`tests/test_cases.csv`)

The CSV uses RFC-4180 minimal quoting with Unix `LF` line endings and columns:
`id,input,expected_substring,expected_start,expected_end,expected_length,category,purpose`

All coordinates follow **0-based inclusive indexing** (`expected_length == expected_end - expected_start + 1`, and `""` maps to `-1, -1, 0`). Each of the 43 cases is executed against all **8** solver functions (`4` uncounted + `4` counted = `344` deterministic assertions).

### 2.1 Required Baseline Cases (`TC01`–`TC13`)

| ID | Input | Expected Substring | Start | End | Length | Category | Purpose |
| :--- | :--- | :--- | ---: | ---: | ---: | :--- | :--- |
| `TC01` | `""` | `""` | -1 | -1 | 0 | `required_edge` | Empty string boundary case |
| `TC02` | `"a"` | `"a"` | 0 | 0 | 1 | `required_edge` | Single character string |
| `TC03` | `"ab"` | `"a"` | 0 | 0 | 1 | `required_tie` | Two distinct characters; earliest-start tie returns first char |
| `TC04` | `"aa"` | `"aa"` | 0 | 1 | 2 | `required_even` | Two identical characters; minimal even-length palindrome |
| `TC05` | `"babad"` | `"bab"` | 0 | 2 | 3 | `required_tie` | LeetCode #5 example with two length-3 ties (`bab`, `aba`); earliest-start returns `bab` |
| `TC06` | `"cbbd"` | `"bb"` | 1 | 2 | 2 | `required_even` | LeetCode #5 example with interior even-length palindrome `bb` |
| `TC07` | `"abba"` | `"abba"` | 0 | 3 | 4 | `required_even` | Full-string even-length palindrome |
| `TC08` | `"racecar"` | `"racecar"` | 0 | 6 | 7 | `required_odd` | Full-string odd-length palindrome |
| `TC09` | `"aaaaa"` | `"aaaaa"` | 0 | 4 | 5 | `required_uniform` | All identical characters (odd length) |
| `TC10` | `"abcde"` | `"a"` | 0 | 0 | 1 | `required_none` | All distinct characters; max length 1 at index 0 |
| `TC11` | `"abacdfgdcaba"` | `"aba"` | 0 | 2 | 3 | `required_lcs_trap` | Classic reverse-LCS failure trap; true LPS is `aba` at start |
| `TC12` | `"a b a"` | `"a b a"` | 0 | 4 | 5 | `required_whitespace` | Exact ASCII whitespace palindrome (spaces preserved) |
| `TC13` | `"Aa"` | `"A"` | 0 | 0 | 1 | `required_case` | Case-sensitive check where `'A' != 'a'`; earliest char `'A'` returned |

### 2.2 Adversarial & Boundary Cases (`TC14`–`TC43`)

| ID | Input (or Description) | Expected Substring | Start | End | Length | Category | Purpose |
| :--- | :--- | :--- | ---: | ---: | ---: | :--- | :--- |
| `TC14` | `"AbBa"` | `"A"` | 0 | 0 | 1 | `adversarial_case` | Mixed case breaks would-be even palindrome `abba` |
| `TC15` | `"Racecar"` | `"aceca"` | 1 | 5 | 5 | `adversarial_case` | Initial uppercase `R` breaks outer match; inner `aceca` matches |
| `TC16` | `"aBaaBa"` | `"aBaaBa"` | 0 | 5 | 6 | `adversarial_case` | Case-sensitive full palindrome matching exact uppercase `B` |
| `TC17` | `"a,b,a"` | `"a,b,a"` | 0 | 4 | 5 | `adversarial_punctuation` | Punctuation bytes are significant and symmetric |
| `TC18` | `"!radar!"` | `"!radar!"` | 0 | 6 | 7 | `adversarial_punctuation` | Leading and trailing punctuation included in full palindrome |
| `TC19` | `"madam, I'm Adam"` | `"madam"` | 0 | 4 | 5 | `adversarial_punctuation` | Classic English phrase fails exact byte-for-byte; verifies literal policy |
| `TC20` | `"\"aba\""` | `"\"aba\""` | 0 | 4 | 5 | `adversarial_punctuation` | Embedded ASCII double-quote characters surrounding palindrome (CSV quoting check) |
| `TC21` | `"a  a"` | `"a  a"` | 0 | 3 | 4 | `adversarial_whitespace` | Two internal spaces form valid even palindrome |
| `TC22` | `"a   b"` | `"   "` | 1 | 3 | 3 | `adversarial_whitespace` | Three consecutive spaces form odd palindrome of length 3 |
| `TC23` | `"  aba"` | `"aba"` | 2 | 4 | 3 | `adversarial_whitespace` | Leading spaces do not match; inner `aba` at index 2 |
| `TC24` | `"aba  "` | `"aba"` | 0 | 2 | 3 | `adversarial_whitespace` | Trailing spaces do not match; `aba` at index 0 |
| `TC25` | `"  ab "` | `"  "` | 0 | 1 | 2 | `adversarial_whitespace` | Leading double space forms length-2 palindrome over single chars |
| `TC26` | `"  abba  "` | `"  abba  "` | 0 | 7 | 8 | `adversarial_whitespace` | Symmetric double leading and trailing spaces included in full palindrome |
| `TC27` | `"12321"` | `"12321"` | 0 | 4 | 5 | `adversarial_digits` | Numeric odd-length palindrome |
| `TC28` | `"0012332100"` | `"0012332100"` | 0 | 9 | 10 | `adversarial_digits` | Numeric even-length palindrome with leading/trailing zeros |
| `TC29` | `"a1221b"` | `"1221"` | 1 | 4 | 4 | `adversarial_digits` | Digit palindrome embedded between letters |
| `TC30` | `"987654"` | `"9"` | 0 | 0 | 1 | `adversarial_digits` | All distinct digits; earliest-start returns `9` |
| `TC31` | `"abacdcxyx"` | `"aba"` | 0 | 2 | 3 | `adversarial_tie3` | Three disjoint length-3 palindromes (`aba`, `cdc`, `xyx`); earliest-start returns `aba` |
| `TC32` | `"aabccddeeff"` | `"aa"` | 0 | 1 | 2 | `adversarial_tie5` | Five length-2 palindromes (`aa`, `cc`, `dd`, `ee`, `ff`); earliest-start returns `aa` |
| `TC33` | `"abba1cddc2effe"` | `"abba"` | 0 | 3 | 4 | `adversarial_tie3` | Three disjoint length-4 even palindromes (`abba`, `cddc`, `effe`); earliest returns `abba` |
| `TC34` | `"abcdedcba1xyzyx2pqrst"` | `"abcdedcba"` | 0 | 8 | 9 | `adversarial_tie_nonmax` | Multiple shorter ties plus unique length-9 palindrome |
| `TC35` | `"abaa"` | `"aba"` | 0 | 2 | 3 | `adversarial_overlap` | Odd length-3 `aba` overlaps even length-2 `aa` |
| `TC36` | `"abbab"` | `"abba"` | 0 | 3 | 4 | `adversarial_overlap` | Even length-4 `abba` overlaps odd length-3 `bab` |
| `TC37` | `"abbbbc"` | `"bbbb"` | 1 | 4 | 4 | `adversarial_overlap` | Even length-4 `bbbb` overlaps two odd length-3 `bbb` substrings |
| `TC38` | `"aaabaa"` | `"aabaa"` | 1 | 5 | 5 | `adversarial_overlap` | Odd length-5 `aabaa` overlaps prefix odd `aaa` and even `aa` |
| `TC39` | `"aabaa"` | `"aabaa"` | 0 | 4 | 5 | `adversarial_overlap` | Full length-5 palindrome containing overlapping even `aa` and odd `aba` |
| `TC40` | `"z" * 1000` | `"z" * 1000` | 0 | 999 | 1000 | `boundary_long` | LeetCode max-length $n = 1000$ all-identical characters (worst-case stress) |
| `TC41` | `("abc" * 333) + "a"` | `"a"` | 0 | 0 | 1 | `boundary_long` | Length-1000 periodic string with no palindrome longer than 1 |
| `TC42` | `("abc" * 320) + "amanaplanacanalpanama" + ("xyz" * 6) + "x"` | `"amanaplanacanalpanama"` | 960 | 980 | 21 | `boundary_long` | Length-1000 string with embedded length-21 palindrome near the end |
| `TC43` | `("abcde" * 100) + ("edcba" * 100)` | full 1000-char mirror | 0 | 999 | 1000 | `boundary_long` | Length-1000 full even-length mirror palindrome |

---

## 3. Manacher Sentinel Collision, Exhaustive, Randomized & Property Checks

### 3.1 Manacher Sentinel & Binary-Byte Collision Suite
11 targeted inputs (`"#"`, `"###"`, `"^#a#$"`, `"$#@^"`, `"#a#b#a#"`, `"a#b#a"`, `"^racecar$"`, `"\x01\x02\x01"`, `"\xff\xfe\xff"`, `"\0a\0"`, `"\x01#\xff#\x01"`) confirm that Manacher's negative integer sentinels (`-1`, `-2`, `-3`) and `unsigned char`-widened byte tokens (`0..255`) match `brute_force`, `center_expansion`, and `dynamic_programming` exactly, including strings containing embedded NUL bytes (`\0`) and `0xff`.

### 3.2 Exhaustive Binary Enumeration ($0 \le n \le 12$)
Every binary string over `{'a', 'b'}` of length $0$ through $12$ is generated and evaluated across all 4 algorithms:
- Total strings verified: $\sum_{n=0}^{12} 2^n = 2^{13} - 1 = 8,191$ strings ($32,764$ solver invocations).
- Every string verifies exact `Answer {start, end, length}` agreement against `brute_force` plus boundary and symmetry invariants.

### 3.3 Seeded Randomized Suite (`seed = 20261210U`, `std::mt19937`)
Total randomized strings verified: **1,380**, partitioned into three groups:
1. **Uniform random across 4 alphabets** ($n \in [0, 120]$, oracle-checked against `brute_force`):
   - `{"ab"}`: 350 strings
   - `{"abc"}`: 250 strings
   - `{"abcdefghijklmnopqrstuvwxyz"}`: 250 strings
   - `{"AaBbCc0123 #$^!.,\""}`: 250 strings
2. **Structured adversarial families** ($n \in [1, 120]$, 200 strings total, oracle-checked against `brute_force`):
   - Repetitive runs with stochastic mutations (50 strings)
   - Alternating `abab...` patterns with mutations (50 strings)
   - Palindrome-heavy mirrored chunk concatenations (50 strings)
   - Multi-tie strings with 3 equal-length planted palindromes (50 strings)
3. **Large-length cross-solver equivalence** ($n \in [121, 1000]$, 80 strings across 4 alphabets):
   - Cross-checks `center_expansion`, `dynamic_programming`, and `manacher` against each other and property invariants.

### 3.4 Property Invariants Checked
On every test invocation, `verify_properties()` enforces:
1. **Empty invariant**: `s.empty()` $\iff$ `ans == {-1, -1, 0}` and `extract_substring(s, ans) == ""`.
2. **Index bounds**: For non-empty `s`, $0 \le \text{start} \le \text{end} < n$.
3. **Length identity**: $\text{length} == \text{end} - \text{start} + 1 \ge 1$.
4. **Palindrome symmetry & extraction**: `s[start..end]` equals its reverse byte-for-byte and matches `extract_substring(s, ans)`.
5. **Optimality & earliest-start policy** ($n \le 150$): No substring has strictly greater length, and no palindrome of equal maximum length starts at an index $< \text{start}$.

### 3.5 Operation-Count Sanity Checks
Verified that `*_counted` variants produce `0` structural counts on `""`, and on `"aaaaa"` ($n = 5$) satisfy exact theoretical structural bounds:
- `brute_force_counted`: `substrings_examined` $= n(n+1)/2 = 15$.
- `center_expansion_counted`: `centers_visited` $= 2n - 1 = 9$.
- `dynamic_programming_counted`: `valid_cells_computed` $= n(n+1)/2 = 15$.
- `manacher_counted`: `centers_processed` $= 2n - 1 = 9$ (interior centers `2..2n`).

---

## 4. Build, Compiler Warnings & Sanitizer Verification

All builds and test runs were executed on `macOS arm64-apple-darwin25.6.0` using **Apple clang version 21.0.0** (`clang-2100.3.34.2`) with strict warning flags (`-std=c++17 -Wall -Wextra -Wpedantic -Werror`) and both `-O2` and AddressSanitizer + UndefinedBehaviorSanitizer (`-fsanitize=address,undefined -fno-omit-frame-pointer`).

### Captured Command Output (`make test && make test-asan`)

```text
$ make test && make test-asan
clang++ -std=c++17 -Wall -Wextra -Wpedantic -Werror -O2 -Isrc tests/test_main.cpp build/palindrome_algorithms.o -o build/test_main
./build/test_main
[PASS] Deterministic CSV suite: 43 cases x 8 solver variants (344 checks), failures=0
[PASS] Manacher sentinel/byte-collision suite: 11 cases x 4 algorithms, failures=0
[PASS] Exhaustive binary suite (n=0..12): 8191 strings x 4 algorithms, failures=0
[PASS] Seeded randomized suite (seed=20261210): 1380 strings verified, failures=0
[PASS] Operation-count instrumentation sanity checks, failures=0
ALL TESTS PASSED
mkdir -p build
clang++ -std=c++17 -Wall -Wextra -Wpedantic -Werror -g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer -Isrc tests/test_main.cpp src/palindrome_algorithms.cpp -o build/test_main_asan
./build/test_main_asan
[PASS] Deterministic CSV suite: 43 cases x 8 solver variants (344 checks), failures=0
[PASS] Manacher sentinel/byte-collision suite: 11 cases x 4 algorithms, failures=0
[PASS] Exhaustive binary suite (n=0..12): 8191 strings x 4 algorithms, failures=0
[PASS] Seeded randomized suite (seed=20261210): 1380 strings verified, failures=0
[PASS] Operation-count instrumentation sanity checks, failures=0
ALL TESTS PASSED
```

- **Compiler warnings**: `0` (enforced via `-Wall -Wextra -Wpedantic -Werror`).
- **ASan/UBSan findings**: `0` memory safety errors, out-of-bounds reads/writes, signed integer overflows, or memory leaks.

---

## 5. Testing Limitations

1. **Exhaustive Horizon**: Complete exhaustive enumeration covers all binary strings up to $n = 12$ ($8,191$ strings); larger lengths rely on deterministic boundary strings ($n = 1000$) and seeded randomized sampling rather than exhaustive enumeration ($2^{13}$ and above grow exponentially).
2. **Oracle Cutoff at $n > 150$**: The $O(n^3)$ independent optimality check in `verify_properties` is disabled for $n > 150$ to keep test runtime fast; for $121 \le n \le 1000$, correctness rests on three-way agreement across `center_expansion`, `dynamic_programming`, and `manacher` plus symmetry/bounds checks.
3. **Encoding & Platform Scope**: All tests target single-byte ASCII/raw-byte strings (`std::string`) on macOS `arm64` with `clang++ 21.0.0`. Multi-byte UTF-8 grapheme/codepoint palindromes and Windows/Linux ABI behaviors are outside the specification and untested.
4. **CLI Wrapper Coverage**: `tests/test_main.cpp` links directly against `palindrome_algorithms.cpp`; `src/main.cpp` CLI flags (`--algo`, `--input`, `stdin` via `std::getline`) were verified separately via smoke commands rather than inside `test_main.cpp`.
