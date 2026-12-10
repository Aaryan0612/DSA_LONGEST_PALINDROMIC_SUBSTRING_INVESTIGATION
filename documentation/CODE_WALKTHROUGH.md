# Source Code Walkthrough — Longest Palindromic Substring (Case Study 73)

This walkthrough explains every line of the C++17 implementation across [`src/palindrome_algorithms.hpp`](file:///Users/aaryan_kuchekar/Documents/ITM/Sem3/sprint2/DSA/Longest-Palindromic-Substring/src/palindrome_algorithms.hpp), [`src/palindrome_algorithms.cpp`](file:///Users/aaryan_kuchekar/Documents/ITM/Sem3/sprint2/DSA/Longest-Palindromic-Substring/src/palindrome_algorithms.cpp), and [`src/main.cpp`](file:///Users/aaryan_kuchekar/Documents/ITM/Sem3/sprint2/DSA/Longest-Palindromic-Substring/src/main.cpp) so a B.Tech CSE student can trace every variable, loop, boundary condition, and C++17 construct without guessing.

---

## 1. Architecture Overview & C++ Concepts in Context

The codebase separates the public interface, the algorithm implementations, and the command-line driver into three files:

1. **`src/palindrome_algorithms.hpp`** — Declares the `Answer` and `OpCounts` data structures, `extract_substring`, and all eight algorithm entry points (four uncounted, four `*_counted`).
2. **`src/palindrome_algorithms.cpp`** — Implements `update_best`, the four `template<bool CountOps>` internal engines (`brute_force_impl`, `center_expansion_impl`, `dynamic_programming_impl`, `manacher_impl`), `extract_substring`, and the eight public wrapper functions.
3. **`src/main.cpp`** — Parses CLI arguments (`--algo`, `--input`, `-h`/`--help`), reads stdin via `std::getline` when `--input` is omitted, invokes the selected algorithm(s), and prints structured output.

### Key C++17 Concepts Used in This Codebase

| C++ Concept | Where Used | Why It Matters Here |
| :--- | :--- | :--- |
| `struct` | `Answer`, `OpCounts` (`hpp` L14–44); `AlgoEntry` (`main.cpp` L19–23) | Groups related fields into a single return/record type. Default member initializers (`= -1`, `= 0`) ensure an uninitialized `Answer` starts in the safe empty state and every `OpCounts` field starts at `0`. |
| `template<bool CountOps>` + `if constexpr` | `*_impl` helpers (`cpp` L20, L60, L105, L162) | Generates two distinct machine-code specializations at compile time: `CountOps == false` discards all counter increments with **zero** runtime branches or memory writes in timed benchmarks, while `CountOps == true` shares the exact same algorithm logic without code duplication. |
| `std::string::size()` & `empty()` | All `*_impl` functions, `extract_substring`, `main` | `size()` returns `std::size_t` (unsigned). Checking `s.empty()` first avoids signed/unsigned bugs on length `0` and immediately returns `{-1, -1, 0}`. |
| `static_cast` | Index & byte conversions (`cpp` L26, L42, L183, etc.) | Explicitly converts between `std::size_t` (used by `std::string::operator[]` and `std::vector::operator[]`) and signed `int` (needed for `left >= 0` countdowns and `-1` coordinates), silencing `-Wsign-conversion` / narrowing warnings cleanly. Crucially, `static_cast<int>(static_cast<unsigned char>(s[k]))` maps every byte to `0..255` instead of sign-extending negative `char` values into `-128..-1`. |
| `std::vector` (1D) | `t` and `p` in Manacher (`cpp` L178, L186); `algos` in `main.cpp` (L75) | Dynamically sized contiguous array on the heap (`std::vector<int> t(m, kSeparator)`), automatically freed when leaving scope (RAII). |
| 2D `std::vector<std::vector<bool>>` | `dp` table (`cpp` L112–114) | Allocates an $n \times n$ boolean table initialized to `false`. Note that C++ `std::vector<bool>` is a bit-packed specialization (~1 bit per entry plus vector header overhead per row), trading bit-mask access cost for compact storage. |
| `for` & nested loops | Pair enumeration (`cpp` L29–30), DP diagonals (L140–141), CLI argv parsing (`main.cpp` L42) | Controls deterministic traversal order (`i` outer, `j` inner; `len` outer, `i` inner) so earlier starting indices are visited cleanly. |
| `while` loops | Palindrome verification (`cpp` L38), center expansion (L73), Manacher expansion (L202) | Repeats outward/inward character comparisons only while bounds hold and characters match, stopping immediately on the first mismatch or sentinel. |
| Lambda & function pointers | `expand_from` (`cpp` L69); `AlgoEntry::fn` (`main.cpp` L22) | `expand_from` captures local state (`n`, `s`, `best`, `ops`) by reference `[&]` so odd and even centers share one loop; `AlgoEntry::fn` stores a pointer to any `Answer (*)(const std::string&)` function for table-driven dispatch in `main`. |
| `std::getline` | `main.cpp` L69 | Reads an entire line including spaces and punctuation up to `'\n'` (unlike `std::cin >> s`, which stops at whitespace). |
| `std::string::substr` | `extract_substring` (`cpp` L242) | Copies `s[start .. start+length-1]` **once** after the algorithm finishes; never called inside the search loops so Brute Force and Center Expansion remain $O(1)$ auxiliary space. |

---

## 2. Public Interface: `src/palindrome_algorithms.hpp`

```cpp
   1: #ifndef PALINDROME_ALGORITHMS_HPP
   2: #define PALINDROME_ALGORITHMS_HPP
   3:
   4: #include <cstdint>
   5: #include <string>
   6:
   7: /**
   8:  * @brief Represents the longest palindromic substring location in 0-based
   9:  *        inclusive coordinates.
  10:  *
  11:  * For an empty input or no valid substring, returns {-1, -1, 0}.
  12:  * For non-empty valid results, length == end - start + 1.
  13:  */
  14: struct Answer {
  15:     int start = -1;
  16:     int end = -1;
  17:     int length = 0;
  18: };
  19:
  20: /**
  21:  * @brief Algorithm-specific operation counters collected by *_counted variants.
  22:  *
  23:  * Uncounted primary functions never touch OpCounts and incur zero counting
  24:  * overhead in timed benchmarks.
  25:  */
  26: struct OpCounts {
  27:     // Brute Force
  28:     std::uint64_t substrings_examined = 0;
  29:     // Shared by Brute Force, Center Expansion, and Dynamic Programming
  30:     std::uint64_t char_comparisons = 0;
  31:
  32:     // Center Expansion
  33:     std::uint64_t centers_visited = 0;
  34:     // Shared by Center Expansion and Manacher
  35:     std::uint64_t successful_expansions = 0;
  36:
  37:     // Dynamic Programming
  38:     std::uint64_t valid_cells_computed = 0;
  39:     std::uint64_t inner_lookups = 0;
  40:
  41:     // Manacher's Algorithm
  42:     std::uint64_t centers_processed = 0;
  43:     std::uint64_t radius_comparisons = 0;
  44: };
  45:
  46: std::string extract_substring(const std::string& s, const Answer& ans);
  47:
  48: // Alg 0..3 declarations (lines 53-66)
  53: Answer brute_force(const std::string& s);
  54: Answer brute_force_counted(const std::string& s, OpCounts& ops);
  57: Answer center_expansion(const std::string& s);
  58: Answer center_expansion_counted(const std::string& s, OpCounts& ops);
  61: Answer dynamic_programming(const std::string& s);
  62: Answer dynamic_programming_counted(const std::string& s, OpCounts& ops);
  65: Answer manacher(const std::string& s);
  66: Answer manacher_counted(const std::string& s, OpCounts& ops);
  68: #endif // PALINDROME_ALGORITHMS_HPP
```

### Line-Reference Table (`src/palindrome_algorithms.hpp`)

| Code Line | What It Does | Why It Is Needed | Example |
| :--- | :--- | :--- | :--- |
| L1–2, L68 | Include guard (`#ifndef` / `#define` / `#endif`). | Prevents duplicate struct/prototype errors if the header is included across multiple translation units. | `main.cpp` and `test_main.cpp` both include this file. |
| L4–5 | Includes `<cstdint>` and `<string>`. | Provides fixed-width `std::uint64_t` (64-bit unsigned integer) and `std::string`. | `substrings_examined` can exceed $2^{31}-1$ on large inputs, so `int` would overflow. |
| L14–18 | Defines `struct Answer` with `start`, `end`, `length`. | Returns exact 0-based inclusive bounds without copying substrings during search. | `"cbbd"` produces `{1, 2, 2}`; `""` produces `{-1, -1, 0}`. |
| L26–44 | Defines `struct OpCounts` with 8 `uint64_t` fields initialized to `0`. | Captures algorithm-specific operation metrics cleanly in one uniform record. | `brute_force_counted("babad", ops)` sets `ops.substrings_examined = 15`. |
| L50 | Declares `extract_substring(s, ans)`. | Materializes the substring safely only when needed for printing or assertions. | `extract_substring("babad", {0, 2, 3})` returns `"bab"`. |
| L53–66 | Declares timed vs. counted pairs for all 4 algorithms. | Keeps timed calls free of any `OpCounts` reference parameter while enabling exact step instrumentation via `*_counted`. | `manacher(s)` for timing; `manacher_counted(s, ops)` for operation CSVs. |

---

## 3. Core Helper Functions: `update_best` & `extract_substring`

### `update_best` (`src/palindrome_algorithms.cpp` L7–18)

```cpp
   7: namespace {
   8:
   9: // Deterministic tie-breaker: prefer strictly longer palindromes, and on ties
  10: // prefer the earliest starting index.
  11: inline void update_best(Answer& best, int cand_start, int cand_len) {
  12:     if (cand_len > best.length ||
  13:         (cand_len == best.length && cand_start < best.start)) {
  14:         best.start = cand_start;
  15:         best.end = cand_start + cand_len - 1;
  16:         best.length = cand_len;
  17:     }
  18: }
```

- **Key Variables:** `best` (`Answer&`, current best solution updated in place), `cand_start` (0-based candidate start), `cand_len` (candidate length $\ge 1$).
- **Boundary Conditions:** When `best` starts as `{-1, -1, 0}`, any `cand_len >= 1` satisfies `cand_len > best.length`, initializing `best` safely without hitting `cand_start < best.start` (where `best.start == -1`).

| Code Line | What It Does | Why It Is Needed | Example |
| :--- | :--- | :--- | :--- |
| L7, L234 | Anonymous `namespace { ... }`. | Gives internal helpers (`update_best`, `*_impl`) internal linkage so they are private to this `.cpp` file. | Avoids symbol collisions at link time. |
| L11–13 | Checks `cand_len > best.length` OR equal length with `cand_start < best.start`. | Enforces the deterministic earliest-start tie policy across all 4 algorithms uniformly. | On `"babad"`, `"bab"` (`start=0, len=3`) wins; later `"aba"` (`start=1, len=3`) fails `1 < 0`, so `"bab"` stays. |
| L14–16 | Sets `start`, inclusive `end = cand_start + cand_len - 1`, and `length`. | Maintains the invariant `length == end - start + 1` everywhere. | `cand_start=1, cand_len=2` gives `{1, 2, 2}` (`"bb"`). |

### `extract_substring` (`src/palindrome_algorithms.cpp` L236–244)

```cpp
 236: std::string extract_substring(const std::string& s, const Answer& ans) {
 237:     if (ans.length <= 0 || ans.start < 0 || ans.end < ans.start ||
 238:         ans.end - ans.start + 1 != ans.length ||
 239:         static_cast<std::size_t>(ans.end) >= s.size()) {
 240:         return "";
 241:     }
 242:     return s.substr(static_cast<std::size_t>(ans.start),
 243:                     static_cast<std::size_t>(ans.length));
 244: }
```

- **I/O & Boundary Conditions:** Validates `ans` defensively before calling `std::string::substr` so passing `{-1, -1, 0}` (empty input) or any out-of-bounds/inconsistent `Answer` never throws `std::out_of_range`.

| Code Line | What It Does | Why It Is Needed | Example |
| :--- | :--- | :--- | :--- |
| L237–241 | Guards against empty (`length <= 0`), negative indices, inverted bounds, inconsistent length, or `end >= s.size()`. | Guarantees `substr` is only called with valid in-bounds unsigned offsets. | `extract_substring("", {-1, -1, 0})` hits `ans.length <= 0` and returns `""`. |
| L242–243 | Calls `s.substr(start, length)`. | Extracts the exact slice `s[start .. end]` in $O(\text{length})$ time. | `extract_substring("cbbd", {1, 2, 2})` returns `"bb"`. |

---

## 4. Algorithm 0: Brute Force (`src/palindrome_algorithms.cpp` L20–58, L246–254)

```cpp
  20: template <bool CountOps>
  21: Answer brute_force_impl(const std::string& s, OpCounts& ops) {
  22:     if (s.empty()) {
  23:         return {-1, -1, 0};
  24:     }
  25:
  26:     const int n = static_cast<int>(s.size());
  27:     Answer best{-1, -1, 0};
  28:
  29:     for (int i = 0; i < n; ++i) {
  30:         for (int j = i; j < n; ++j) {
  31:             if constexpr (CountOps) {
  32:                 ++ops.substrings_examined;
  33:             }
  34:             int left = i;
  35:             int right = j;
  36:             bool is_pal = true;
  37:
  38:             while (left < right) {
  39:                 if constexpr (CountOps) {
  40:                     ++ops.char_comparisons;
  41:                 }
  42:                 if (s[static_cast<std::size_t>(left)] !=
  43:                     s[static_cast<std::size_t>(right)]) {
  44:                     is_pal = false;
  45:                     break;
  46:                 }
  47:                 ++left;
  48:                 --right;
  49:             }
  50:
  51:             if (is_pal) {
  52:                 update_best(best, i, j - i + 1);
  53:             }
  54:         }
  55:     }
  56:
  57:     return best;
  58: }
  ...
 246: Answer brute_force(const std::string& s) {
 247:     OpCounts unused;
 248:     return brute_force_impl<false>(s, unused);
 249: }
 250:
 251: Answer brute_force_counted(const std::string& s, OpCounts& ops) {
 252:     ops = OpCounts{};
 253:     return brute_force_impl<true>(s, ops);
 254: }
```

- **Key Variables:** `n` (input length), `i` (substring start $0 \dots n-1$), `j` (substring end $i \dots n-1$), `left`/`right` (two-pointer indices checking `s[i..j]`), `is_pal` (flag set `false` on first mismatch), `best` (running optimum).
- **Worked Execution (`s = "cbbd"`, $n=4$):**
  - `i=0`: checks `(0,0)` `"c"` -> `best={0,0,1}`; `(0,1)` `"cb"` fails `'c'!='b'`; `(0,2)` `"cbb"` fails `'c'!='b'`; `(0,3)` `"cbbd"` fails `'c'!='d'`.
  - `i=1`: checks `(1,1)` `"b"` (len 1, tie loses to `start=0`); `(1,2)` `"bb"` compares `s[1]==s[2]` (`'b'=='b'`), `is_pal=true`, `update_best` sets `best={1,2,2}`; `(1,3)` `"bbd"` fails `'b'!='d'`.
  - `i=2,3`: lengths $\le 2$ with `i > 1`, cannot beat `{1,2,2}`.
  - Totals for `"cbbd"`: `substrings_examined = 10` ($4 \times 5 / 2$), `char_comparisons = 6`.

| Code Line | What It Does | Why It Is Needed | Example |
| :--- | :--- | :--- | :--- |
| L22–24 | Early return `{-1, -1, 0}` if `s.empty()`. | Empty string has no non-empty palindromic substring. | `brute_force("")` -> `{-1, -1, 0}`. |
| L26–27 | Stores `n` as `int` and initializes `best`. | Avoids repeated `s.size()` casts inside nested loops. | `"babad"` -> `n = 5`. |
| L29–33 | Enumerates every `(i, j)` with `0 <= i <= j < n`; increments `substrings_examined`. | Covers all $n(n+1)/2$ non-empty substrings without copying memory. | For `n = 5`, examines 15 substrings. |
| L34–38 | Initializes `left = i`, `right = j`, `is_pal = true`; loops while `left < right`. | Stops at middle character (`left == right` for odd length) or crossing (`left > right` for even length). | Single char `(i, i)` skips the `while` loop (`is_pal = true`). |
| L39–49 | Counts `char_comparisons`, breaks immediately on mismatch, else advances `left++`, `right--`. | Early exit avoids scanning the rest of non-palindromic substrings. | `"abac"` breaks at `left=0, right=3` (`'a'!='c'`). |
| L51–53 | Calls `update_best(best, i, j - i + 1)` if `is_pal`. | Records candidate using inclusive length `j - i + 1`. | `(0, 2)` on `"babad"` passes `i=0, len=3`. |
| L246–254 | Public wrappers (`false` vs. `true`), resetting `ops = OpCounts{}` in `*_counted`. | Ensures reused `OpCounts` structs never carry stale counts from an earlier call. | Calling `brute_force_counted` twice in a loop gives clean per-call counts. |

---

## 5. Algorithm 1: Center Expansion (`src/palindrome_algorithms.cpp` L60–103, L256–264)

```cpp
  60: template <bool CountOps>
  61: Answer center_expansion_impl(const std::string& s, OpCounts& ops) {
  62:     if (s.empty()) {
  63:         return {-1, -1, 0};
  64:     }
  65:
  66:     const int n = static_cast<int>(s.size());
  67:     Answer best{-1, -1, 0};
  68:
  69:     auto expand_from = [&](int left, int right) {
  70:         if constexpr (CountOps) {
  71:             ++ops.centers_visited;
  72:         }
  73:         while (left >= 0 && right < n) {
  74:             if constexpr (CountOps) {
  75:                 ++ops.char_comparisons;
  76:             }
  77:             if (s[static_cast<std::size_t>(left)] !=
  78:                 s[static_cast<std::size_t>(right)]) {
  79:                 break;
  80:             }
  81:             if constexpr (CountOps) {
  82:                 ++ops.successful_expansions;
  83:             }
  84:             --left;
  85:             ++right;
  86:         }
  87:         const int cand_len = right - left - 1;
  88:         if (cand_len > 0) {
  89:             update_best(best, left + 1, cand_len);
  90:         }
  91:     };
  92:
  93:     // Visit all 2n - 1 centers: n odd centers (i, i) and n - 1 even centers (i, i + 1).
  94:     for (int i = 0; i < n; ++i) {
  95:         // Odd center: s[i] itself is trivially a length-1 palindrome; expand outward.
  96:         expand_from(i - 1, i + 1);
  97:         if (i + 1 < n) {
  98:             expand_from(i, i + 1);
  99:         }
 100:     }
 101:
 102:     return best;
 103: }
```

- **Key Variables:** `i` (index $0 \dots n-1$), `left`/`right` (current outward probe indices), `cand_len = right - left - 1` (because when the `while` loop ends, the valid inclusive range is `[left + 1 .. right - 1]`, whose length is `(right - 1) - (left + 1) + 1 = right - left - 1`).
- **Worked Execution (`s = "babad"`, $n=5$):**
  - `i=0`: odd `expand_from(-1, 1)` stops immediately (`cand_len = 1 - (-1) - 1 = 1`), `best={0,0,1}`; even `expand_from(0, 1)` fails `'b'!='a'`, `cand_len=0`.
  - `i=1`: odd `expand_from(0, 2)` matches `s[0]==s[2]` (`'b'=='b'`), moves to `(-1, 3)` and stops, `cand_len = 3 - (-1) - 1 = 3`, `start = -1 + 1 = 0` -> `best={0,2,3}`; even `expand_from(1, 2)` fails `'a'!='b'`.
  - `i=2`: odd `expand_from(1, 3)` matches `'a'=='a'`, then `(-1? no: 0, 4)` fails `'b'!='d'`, `cand_len = 4 - 0 - 1 = 3`, `start = 1`; `1 < 0` is false so `best` stays `{0,2,3}`.
  - Total `centers_visited = 2(5)-1 = 9`.

| Code Line | What It Does | Why It Is Needed | Example |
| :--- | :--- | :--- | :--- |
| L69–72 | Defines lambda `expand_from(left, right)` and increments `centers_visited`. | Avoids duplicating the outward-expansion loop for odd vs. even centers. | Visits $n$ odd + $(n-1)$ even = $2n-1$ centers. |
| L73–86 | While in bounds (`left >= 0 && right < n`), compares `s[left]` and `s[right]`; breaks on mismatch, else expands outward (`--left`, `++right`). | Grows the palindrome symmetrically around the center in $O(1)$ space. | On `"abba"`, even `(1,2)` expands `(1,2)` -> `(0,3)` -> `(-1,4)` (stops). |
| L87–90 | Computes `cand_len = right - left - 1` and updates `best` at `left + 1` if `cand_len > 0`. | Converts the post-loop exclusive bounds `(left, right)` back to inclusive `[left+1 .. right-1]`. | For `expand_from(0, 1)` mismatching immediately: `1 - 0 - 1 = 0` (skipped). For odd `(i-1, i+1)` failing at boundary: `(i+1) - (i-1) - 1 = 1` (single char `s[i]`). |
| L94–100 | Calls `expand_from(i - 1, i + 1)` and, if `i + 1 < n`, `expand_from(i, i + 1)`. | Starting odd expansion at `(i - 1, i + 1)` avoids a redundant self-comparison `s[i] == s[i]`. | `i = n - 1` only calls odd center, keeping total centers exactly `2n - 1`. |

---

## 6. Algorithm 2: Bottom-Up Dynamic Programming (`src/palindrome_algorithms.cpp` L105–160, L266–274)

```cpp
 105: template <bool CountOps>
 106: Answer dynamic_programming_impl(const std::string& s, OpCounts& ops) {
 107:     if (s.empty()) {
 108:         return {-1, -1, 0};
 109:     }
 110:
 111:     const int n = static_cast<int>(s.size());
 112:     std::vector<std::vector<bool>> dp(
 113:         static_cast<std::size_t>(n),
 114:         std::vector<bool>(static_cast<std::size_t>(n), false));
 115:     Answer best{-1, -1, 0};
 116:
 117:     // Base case: length 1 substrings.
 118:     for (int i = 0; i < n; ++i) {
 119:         dp[static_cast<std::size_t>(i)][static_cast<std::size_t>(i)] = true;
 120:         if constexpr (CountOps) {
 121:             ++ops.valid_cells_computed;
 122:         }
 123:         update_best(best, i, 1);
 124:     }
 125:
 126:     // Base case: length 2 substrings.
 127:     for (int i = 0; i + 1 < n; ++i) {
 128:         const int j = i + 1;
 129:         if constexpr (CountOps) {
 130:             ++ops.valid_cells_computed;
 131:             ++ops.char_comparisons;
 132:         }
 133:         if (s[static_cast<std::size_t>(i)] == s[static_cast<std::size_t>(j)]) {
 134:             dp[static_cast<std::size_t>(i)][static_cast<std::size_t>(j)] = true;
 135:             update_best(best, i, 2);
 136:         }
 137:     }
 138:
 139:     // General recurrence: length >= 3, j = i + len - 1, i + len <= n.
 140:     for (int len = 3; len <= n; ++len) {
 141:         for (int i = 0; i + len <= n; ++i) {
 142:             const int j = i + len - 1;
 143:             if constexpr (CountOps) {
 144:                 ++ops.valid_cells_computed;
 145:                 ++ops.char_comparisons;
 146:             }
 147:             if (s[static_cast<std::size_t>(i)] == s[static_cast<std::size_t>(j)]) {
 148:                 if constexpr (CountOps) {
 149:                     ++ops.inner_lookups;
 150:                 }
 151:                 if (dp[static_cast<std::size_t>(i + 1)][static_cast<std::size_t>(j - 1)]) {
 152:                     dp[static_cast<std::size_t>(i)][static_cast<std::size_t>(j)] = true;
 153:                     update_best(best, i, len);
 154:                 }
 155:             }
 156:         }
 157:     }
 158:
 159:     return best;
 160: }
```

- **Key Variables:** `dp[i][j]` (`true` iff `s[i..j]` is a palindrome), `len` (current substring length $3 \dots n$), `i` (start index $0 \dots n-\text{len}$), `j = i + len - 1` (inclusive end index).
- **Boundary Conditions:**
  - `len = 1` handles $n \ge 1$.
  - `len = 2` loop condition `i + 1 < n` runs $0$ times if $n = 1$ (no out-of-bounds read).
  - `len >= 3` loop condition `len <= n` runs $0$ times if $n \le 2$; inside, `i + 1 <= j - 1` is always true because `j - i = len - 1 >= 2`.

| Code Line | What It Does | Why It Is Needed | Example |
| :--- | :--- | :--- | :--- |
| L112–114 | Allocates $n \times n$ `dp` table initialized to `false`. | Stores subproblem solutions for $O(1)$ reuse. Only upper triangle ($i \le j$) is populated. | For `"babad"` ($n=5$), 25 cells allocated, 15 upper-triangle cells computed. |
| L118–124 | Marks `dp[i][i] = true` for all $i$; increments `valid_cells_computed`. | Base case: every 1-char substring is a palindrome. | `i=0` sets `best = {0, 0, 1}`. |
| L127–137 | Checks adjacent pairs `(i, i+1)`; marks `dp[i][i+1] = true` when equal. | Base case: 2-char palindromes have no non-empty inner substring `dp[i+1][j-1]`. | On `"cbbd"`, `i=1, j=2` (`'b'=='b'`) sets `dp[1][2] = true`, `best={1,2,2}`. |
| L140–142 | Iterates `len` from `3` to `n`, then `i` from `0` while `i + len <= n`, computing `j = i + len - 1`. | Guarantees `dp[i+1][j-1]` (length `len - 2`) is already computed before `dp[i][j]`. | `len=3, i=0` gives `j=2`; `i+1=1, j-1=1` (already computed at `len=1`). |
| L147–155 | Checks `s[i] == s[j]`; only if equal, increments `inner_lookups` and reads `dp[i+1][j-1]`. | Models C++ short-circuiting accurately: `dp[i+1][j-1]` is only read when outer endpoints match. | On `"babad"`, `(0,2)` checks `'b'=='b'` -> reads `dp[1][1]` (`true`) -> sets `dp[0][2]=true`, `best={0,2,3}`. |

---

## 7. Algorithm 3: Manacher's Algorithm (`src/palindrome_algorithms.cpp` L162–232, L276–284)

```cpp
 162: template <bool CountOps>
 163: Answer manacher_impl(const std::string& s, OpCounts& ops) {
 164:     if (s.empty()) {
 165:         return {-1, -1, 0};
 166:     }
 167:
 168:     const int n = static_cast<int>(s.size());
 169:     constexpr int kLeftGuard = -1;
 170:     constexpr int kRightGuard = -2;
 171:     constexpr int kSeparator = -3;
 172:
 173:     // Collision-safe transformed sequence of size 2n + 3:
 174:     // [-1, -3, b0, -3, b1, ..., -3, b_{n-1}, -3, -2]
 175:     // Input bytes are widened via unsigned char to 0..255 so negative sentinels
 176:     // can never collide with any input byte.
 177:     const std::size_t m = static_cast<std::size_t>(2 * n + 3);
 178:     std::vector<int> t(m, kSeparator);
 179:     t[0] = kLeftGuard;
 180:     t[m - 1] = kRightGuard;
 181:     for (int k = 0; k < n; ++k) {
 182:         t[static_cast<std::size_t>(2 * k + 2)] =
 183:             static_cast<int>(static_cast<unsigned char>(s[static_cast<std::size_t>(k)]));
 184:     }
 185:
 186:     std::vector<int> p(m, 0);
 187:     int center = 0;
 188:     int right = 0;
 189:     Answer best{-1, -1, 0};
 190:
 191:     // Process the 2n - 1 interior centers (indices 2 .. 2n).
 192:     for (int i = 2; i <= 2 * n; ++i) {
 193:         if constexpr (CountOps) {
 194:             ++ops.centers_processed;
 195:         }
 196:         if (i < right) {
 197:             const int mirror = 2 * center - i;
 198:             p[static_cast<std::size_t>(i)] =
 199:                 std::min(right - i, p[static_cast<std::size_t>(mirror)]);
 200:         }
 201:
 202:         while (true) {
 203:             if constexpr (CountOps) {
 204:                 ++ops.radius_comparisons;
 205:             }
 206:             const int left_idx = i - 1 - p[static_cast<std::size_t>(i)];
 207:             const int right_idx = i + 1 + p[static_cast<std::size_t>(i)];
 208:             if (t[static_cast<std::size_t>(left_idx)] !=
 209:                 t[static_cast<std::size_t>(right_idx)]) {
 210:                 break;
 211:             }
 212:             ++p[static_cast<std::size_t>(i)];
 213:             if constexpr (CountOps) {
 214:                 ++ops.successful_expansions;
 215:             }
 216:         }
 217:
 218:         const int radius = p[static_cast<std::size_t>(i)];
 219:         if (i + radius > right) {
 220:             center = i;
 221:             right = i + radius;
 222:         }
 223:
 224:         if (radius > 0) {
 225:             // In t, i - radius is always an odd separator index 2 * start + 1.
 226:             const int cand_start = (i - radius - 1) / 2;
 227:             update_best(best, cand_start, radius);
 228:         }
 229:     }
 230:
 231:     return best;
 232: }
```

- **Key Variables:**
  - `t` (`std::vector<int>` of length `2n + 3`): transformed sequence with negative sentinels (`-1`, `-2`, `-3`) and unsigned byte values (`0..255`).
  - `p[i]`: palindrome radius around center `i` in `t`, which equals the exact palindrome length in `s`.
  - `center`, `right`: center and inclusive right boundary of the palindrome in `t` reaching farthest right so far.
  - `mirror = 2 * center - i`: symmetric partner of `i` across `center`.
- **Worked Execution (`s = "cbbd"`, $n=4$, $m=11$):**
  - `t = [-1, -3, 'c', -3, 'b', -3, 'b', -3, 'd', -3, -2]` (indices `0..10`).
  - `i=2` (`'c'`): `p[2]=1` (`-3=='-3'`, stops at `-1 != -3`), `center=2, right=3`, `cand_start=(2-1-1)/2=0, len=1` -> `best={0,0,1}`.
  - `i=4` (`'b'`): `p[4]=1`, `center=4, right=5`.
  - `i=5` (`-3` between `'b'` and `'b'`): `i < right` is `5 < 5` (`false`), expands `'b'=='b'` (`p=1`) and `-3=='-3'` (`p=2`), stops at `'c'!='d'`; `center=5, right=7`; `cand_start=(5-2-1)/2=1, len=2` -> `best={1,2,2}`.
  - `i=6` (`'b'`): `i < right` (`6 < 7`), `mirror = 2*5 - 6 = 4`, `p[6] = min(7-6, p[4]) = 1`; next check `t[4] != t[8]` (`'b'!='d'`) fails immediately in 1 comparison!

| Code Line | What It Does | Why It Is Needed | Example |
| :--- | :--- | :--- | :--- |
| L169–171 | Defines `kLeftGuard = -1`, `kRightGuard = -2`, `kSeparator = -3`. | Distinct negative sentinels eliminate boundary `if` checks in the `while` loop and can never collide with `#`, `$`, spaces, or binary bytes `0..255`. | Input `"a#a"` works identically to `"aba"` without sentinel corruption. |
| L177–184 | Builds `t` of size `2n+3`, places `-1` at `0`, `-2` at `2n+2`, and places `s[k]` at `2k+2` via `unsigned char`. | Unifies odd-length (even `i`) and even-length (odd `i`) palindromes into odd-length palindromes in `t`. | `"ab"` -> `[-1, -3, 97, -3, 98, -3, -2]`. |
| L192–195 | Iterates `i = 2 .. 2n` (`2n - 1` centers). | Indices `1` and `2n+1` are boundary separators adjacent to `-1`/`-2` and always have radius `0`. | `n=5` processes 9 centers. |
| L196–200 | If `i < right`, initializes `p[i] = min(right - i, p[2 * center - i])`. | Reuses previously verified symmetry inside `[2*center - right, right]` to avoid re-scanning characters. | Guarantees `right` advances linearly overall ($O(n)$ total). |
| L202–216 | Expands `p[i]` while `t[i - 1 - p[i]] == t[i + 1 + p[i]]`. | Safely terminates at `-1` vs `-2` (or mismatch) without explicit bounds checks; counts `radius_comparisons` and `successful_expansions`. | On `"aaaaa"` ($n=5$), `centers_processed=9`, `radius_comparisons=18`, `successful_expansions=9`. |
| L218–222 | Updates `center = i`, `right = i + radius` when `i + radius > right`. | Tracks the rightmost known palindrome boundary for future mirror lookups. | Keeps `right <= 2n + 1` monotonically non-decreasing. |
| L224–228 | Maps `radius` to `cand_start = (i - radius - 1) / 2` and calls `update_best`. | Because `i - radius` is always the separator `-3` at `2 * start + 1`, `(i - radius - 1) / 2` gives exact 0-based `start` for both odd and even centers. | `"cbbd"` center `i=5, radius=2`: `(5 - 2 - 1)/2 = 1`, length `2` -> `"bb"`. |

---

## 8. Command-Line Driver: `src/main.cpp`

```cpp
   1: #include "palindrome_algorithms.hpp"
   2:
   3: #include <iostream>
   4: #include <string>
   5: #include <vector>
   6:
   7: namespace {
   8:
   9: void print_usage(const char* prog_name) {
  10:     std::cout << "Usage: " << prog_name
  11:               << " [--algo <brute|center|dp|manacher|all>] [--input <text>]\n"
  12:               << "\n"
  13:               << "Options:\n"
  14:               << "  --algo <name>    Algorithm to run (default: all)\n"
  15:               << "  --input <text>   Input string (if omitted, reads one line from stdin)\n"
  16:               << "  -h, --help       Show this help message\n";
  17: }
  18:
  19: struct AlgoEntry {
  20:     const char* key;
  21:     const char* label;
  22:     Answer (*fn)(const std::string&);
  23: };
  24:
  25: void print_result(const char* label, const std::string& input, const Answer& ans) {
  26:     const std::string sub = extract_substring(input, ans);
  27:     std::cout << "Algorithm         : " << label << "\n"
  28:               << "Input length      : " << input.size() << "\n"
  29:               << "Returned substring: \"" << sub << "\"\n"
  30:               << "Start index       : " << ans.start << "\n"
  31:               << "End index         : " << ans.end << "\n"
  32:               << "Length            : " << ans.length << "\n";
  33: }
  34:
  35: } // namespace
  36:
  37: int main(int argc, char* argv[]) {
  38:     std::string algo = "all";
  39:     bool has_input = false;
  40:     std::string input;
  41:
  42:     for (int i = 1; i < argc; ++i) {
  43:         const std::string arg = argv[i];
  44:         if (arg == "-h" || arg == "--help") {
  45:             print_usage(argv[0]);
  46:             return 0;
  47:         }
  48:         if (arg == "--algo") {
  49:             if (i + 1 >= argc) {
  50:                 std::cerr << "Error: --algo requires a value.\n";
  51:                 return 1;
  52:             }
  53:             algo = argv[++i];
  54:         } else if (arg == "--input") {
  55:             if (i + 1 >= argc) {
  56:                 std::cerr << "Error: --input requires a value.\n";
  57:                 return 1;
  58:             }
  59:             input = argv[++i];
  60:             has_input = true;
  61:         } else {
  62:             std::cerr << "Error: unknown argument '" << arg << "'.\n";
  63:             print_usage(argv[0]);
  64:             return 1;
  65:         }
  66:     }
  67:
  68:     if (!has_input) {
  69:         if (!std::getline(std::cin, input)) {
  70:             // Treat immediate EOF (empty stdin) as empty string "".
  71:             input.clear();
  72:         }
  73:     }
  74:
  75:     const std::vector<AlgoEntry> algos = {
  76:         {"brute", "Brute Force", brute_force},
  77:         {"center", "Center Expansion", center_expansion},
  78:         {"dp", "Dynamic Programming", dynamic_programming},
  79:         {"manacher", "Manacher", manacher},
  80:     };
  81:
  82:     if (algo == "all") {
  83:         for (std::size_t idx = 0; idx < algos.size(); ++idx) {
  84:             if (idx > 0) {
  85:                 std::cout << "\n";
  86:             }
  87:             const Answer ans = algos[idx].fn(input);
  88:             print_result(algos[idx].label, input, ans);
  89:         }
  90:         return 0;
  91:     }
  92:
  93:     for (const auto& entry : algos) {
  94:         if (algo == entry.key) {
  95:             const Answer ans = entry.fn(input);
  96:             print_result(entry.label, input, ans);
  97:             return 0;
  98:         }
  99:     }
 100:
 101:     std::cerr << "Error: invalid --algo '" << algo
 102:               << "'. Expected one of: brute, center, dp, manacher, all.\n";
 103:     return 1;
 104: }
```

### Line-Reference Table (`src/main.cpp`)

| Code Line | What It Does | Why It Is Needed | Example |
| :--- | :--- | :--- | :--- |
| L9–17 | `print_usage(prog_name)` prints CLI flags. | Helps users discover `--algo`, `--input`, and `--help`. | `./build/lps --help` exits `0`. |
| L19–23 | `struct AlgoEntry` pairs CLI key, display label, and function pointer. | Enables table-driven execution instead of repetitive `if/else` blocks. | `{"manacher", "Manacher", manacher}`. |
| L25–33 | `print_result` calls `extract_substring` and formats 6 labeled lines. | Prints consistent, machine- and human-readable output with quoted substring. | `Returned substring: "a b a"`. |
| L38–66 | Parses `argv[1..argc-1]` for `-h`/`--help`, `--algo`, `--input`, rejecting missing values or unknown flags with exit code `1`. | Validates CLI inputs cleanly before touching stdin or running algorithms. | `./build/lps --input ""` sets `has_input = true, input = ""`. |
| L68–73 | Reads one complete line from `std::cin` via `std::getline` when `--input` was omitted; clears `input` on immediate EOF. | Preserves spaces (`"a b a"`) and handles empty piped stdin (`printf "" \| ./build/lps`) gracefully. | `printf "a b a\n" \| ./build/lps --algo dp`. |
| L75–99 | Dispatches `"all"` (all 4 algorithms separated by blank lines) or a single matching `entry.key`. | Supports comparing all 4 algorithms side-by-side or running one targeted method. | `--algo center` prints only Center Expansion. |
| L101–103 | Prints an error to `std::cerr` and returns `1` on unknown `--algo`. | Fails fast on invalid algorithm names instead of silently defaulting. | `--algo foo` -> exit code `1`. |
