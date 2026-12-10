# Algorithm Design Document — Case Study No. 73: Longest Palindromic Substring Investigation

## 1. Formal Computational Model & Contract

### 1.1 Input & Output Specification
- **Input:** A single string `s` of length $n = |s| \ge 0$, read as one complete line via `std::getline` (preserving internal, leading, and trailing ASCII whitespace and punctuation).
- **Encoding & Character Semantics:** Exact ASCII byte-for-byte comparison (`s[l] == s[r]`, byte values `0..255`). Comparisons are **case-sensitive** (`'A' != 'a'`). Multi-byte UTF-8 grapheme clusters are out of scope; reversing or comparing UTF-8 strings byte-by-byte would split multi-byte code points.
- **Output Structure:**
  ```cpp
  struct Answer {
      int start;   // 0-based inclusive start index (-1 if empty)
      int end;     // 0-based inclusive end index (-1 if empty)
      int length;  // substring length: end - start + 1 (0 if empty)
  };
  ```
  - When $n \ge 1$, the returned substring is `s.substr(start, length)` with `0 <= start <= end < n` and `length = end - start + 1 >= 1`.
  - When $n = 0$ (`""`), no non-empty palindromic substring exists under the indexable-span contract; all algorithms return `Answer{-1, -1, 0}` and empty substring `""`.

### 1.2 Deterministic Tie-Breaking Policy
Multiple distinct substrings of `s` may share the maximum palindromic length $L_{\max}$ (for example, `"babad"` contains `"bab"` at `[0, 2]` and `"aba"` at `[1, 3]`, both of length $3$).  
**Policy:** Among all palindromic substrings of maximum length $L_{\max}$, return the candidate with the **earliest starting index** (`start` minimized):
$$\text{Update best iff } (L_{\text{cand}} > L_{\text{best}}) \;\lor\; (L_{\text{cand}} = L_{\text{best}} \land \text{start}_{\text{cand}} < \text{start}_{\text{best}}).$$
This guarantees deterministic, reproducible output across all four algorithms, enabling exact cross-algorithm equivalence testing against the brute-force oracle.

### 1.3 Constraints & Limitations Register

| Dimension | Contract / Assumption | Scope / Boundary | Practical Limitation & Safeguard |
| :--- | :--- | :--- | :--- |
| **Input Length ($n$)** | Extended beyond LeetCode ($1 \le n \le 1000$) to $n \ge 0$ | Tested up to $n = 1{,}000$ (Brute Force), $n = 16{,}000$ (DP), and $n = 32{,}000$ (Center Expansion / Manacher) | Brute Force ($O(n^3)$) reaches `46.668 ms` (`83,458,250` comparisons) at $n = 1{,}000$ repetitive; DP ($O(n^2)$ memory) hits practical RAM/latency limits at large $n$. **Empirical max practical DP input size:** `n = 16,000` (`33.19 MiB` isolated RSS, `215.186 ms` random / `626.457 ms` repetitive; `--dp-probe` at `n = 32,000` reaches `127.73 MiB` isolated RSS / `315.50 MB` cumulative process RSS and `971.126 ms` single-run latency). |
| **Alphabet** | Full 8-bit ASCII byte domain (`0..255`) | Digits, letters, punctuation, spaces, and sentinel-like characters (`#`, `$`, `^`) | Manacher uses integer sentinels (`-1`, `-2`, `-3`) outside `0..255` so no ASCII byte can collide with separators or guards. |
| **Case Sensitivity** | Strict byte equality (`'A' != 'a'`) | `"Aa"` returns `"A"` (`[0, 0]`, length 1), not `"Aa"` | Case-folding would require explicit normalization before invoking solvers (not performed here). |
| **Whitespace & Punctuation** | Preserved verbatim as characters | `"a b a"` is a valid 5-character palindrome; `"a  b a"` is not | Differs from "phrase palindrome" problems that strip spaces/punctuation. |
| **Empty Input (`""`)** | Explicitly supported extension | Returns `Answer{-1, -1, 0}` and `""` | Callers must guard against passing `start = -1` into `std::string::substr` (handled by `extract_substring`). |
| **Tie Policy** | Earliest starting index (`min start`) | `"babad"` $\to$ `"bab"` (`[0, 2]`); `"abacaba"` vs `"abc"` | Differs from LeetCode (any valid answer) and HackerRank (lexicographically smallest); see Section 2. |
| **Unicode / Multi-byte UTF-8** | Unsupported | Byte-level indices only | Multi-byte UTF-8 code points or combining marks would yield invalid UTF-8 slices if reversed byte-wise. |

---

## 2. External References & Scope Distinction

### 2.1 LeetCode Problem 5 — *Longest Palindromic Substring*
- **Reference:** `https://leetcode.com/problems/longest-palindromic-substring/` (accessed `2026-12-10`).
- **Platform Contract vs. Our Contract:**
  - *Length & Alphabet:* LeetCode restricts inputs to $1 \le |s| \le 1000$ consisting of digits and English letters only. Our investigation supports empty strings ($n = 0$), full ASCII (whitespace, punctuation, mixed case), and scalability benchmarks well beyond $n = 1000$.
  - *Tie-Breaking:* LeetCode accepts *any* maximum-length palindromic substring (e.g., for `s = "babad"`, both `"bab"` and `"aba"` are accepted). Our contract mandates **earliest starting index** (`"bab"`, `[0, 2]`) so all implementations produce byte-identical `Answer` structs for automated differential testing.
  - *Output:* LeetCode returns only the substring; our contract returns `(start, end, length)` plus the extracted substring as required by Case Study 73 ("return the longest palindromic substring and its boundaries").

### 2.2 HackerRank — *Challenging Palindromes* (*Build a Palindrome*)
- **Reference:** `https://www.hackerrank.com/challenges/challenging-palindromes/problem` (accessed `2026-12-10`).
- **Problem Contrast:**
  - *Two-String Concatenation:* Given two strings $a$ and $b$, construct $s = a_{\text{sub}} + b_{\text{sub}}$ using non-empty contiguous substrings from each such that $s$ is palindromic and $|s|$ is maximized (or `-1` if impossible).
  - *Lexicographic Tie Rule:* HackerRank breaks equal-length ties by choosing the **lexicographically smallest** palindrome, whereas our single-string investigation uses **earliest starting index** (`O(1)` comparison vs. $O(L)$ or suffix-array rank comparison).
  - *Constraints:* Lowercase English letters (`a`–`z`), $\sum |a| \le 10^5$ and $\sum |b| \le 10^5$ across queries (note: the exact upper bound on query count `q` could not be verified from the search summary due to sandbox network restrictions).

### 2.3 Substring vs. Subsequence Comparison

> **Key Distinction: Longest Palindromic Substring (LPS) vs. Longest Palindromic Subsequence (LPSq)**
>
> | Property | Longest Palindromic **Substring** (This Study) | Longest Palindromic **Subsequence** (Distinct Problem) |
> | :--- | :--- | :--- |
> | **Contiguity** | Must be **contiguous**: $s[i..j]$ with no skipped characters. | May **skip** characters while preserving relative left-to-right order. |
> | **Example: `s = "babad"`** | `"bab"` (or `"aba"`), length **3** | `"bab"` or `"aba"` (length **3**; coincides here) |
> | **Example: `s = "bbbab"`** | `"bbb"` (`[0, 2]`), length **3** | `"bbbb"` (indices `0,1,2,4`), length **4** |
> | **Example: `s = "abacdfgdcaba"`** | `"aba"` (`[0, 2]`), length **3** | `"abacdgdcaba"` (length **11**) or `"abacdfdcaba"` (**11**) |
> | **Optimal Time Complexity** | **$O(n)$** via Manacher's algorithm ($O(n^2)$ DP / Center Expansion) | **$O(n^2)$** via 2D DP (`dp[i][j] = 2 + dp[i+1][j-1]` or `max(dp[i+1][j], dp[i][j-1])`); no linear-time Manacher equivalent exists because palindromes are not tied to contiguous centers. |

---

## 3. Algorithms: Pseudocode, Data Structures & Correctness Arguments

### 3.1 Algorithm 0 — Brute Force Baseline ($O(n^3)$ Time, $O(1)$ Space)

- **Data Structures:** Only scalar integer loop indices (`i`, `j`, `l`, `r`, `best`) — zero heap allocations and zero substring copies during candidate evaluation.
- **Pseudocode:**
```text
BRUTE_FORCE(s):
    n <- length(s)
    if n == 0: return Answer(-1, -1, 0)
    best <- Answer(0, 0, 1)
    for i <- 0 to n - 1:
        for j <- i to n - 1:
            len <- j - i + 1
            if len <= best.length: continue   // cannot beat or tie with earlier start
            if IS_PALINDROME(s, i, j):
                best <- Answer(i, j, len)
    return best

IS_PALINDROME(s, l, r):
    while l < r:
        if s[l] != s[r]: return false
        l <- l + 1; r <- r - 1
    return true
```
- **Correctness Argument:**
  1. *Exhaustiveness:* The outer pair `(i, j)` with $0 \le i \le j < n$ ranges over every non-empty contiguous substring of `s`.
  2. *Helper Invariant (`IS_PALINDROME`):* At the start of each `while` iteration at offset $k \ge 0$, $s[i..i+k-1] = \text{rev}(s[j-k+1..j])$. Termination occurs either on mismatch (`false`) or when $l \ge r$, proving $s[i..j]$ equals its reverse.
  3. *Tie-Breaking:* Since `i` iterates in strictly ascending order $0, 1, \dots, n-1$, the first substring achieving the global maximum length $L_{\max}$ is guaranteed to have the smallest `i`. Skipping `len <= best.length` never discards a strictly longer palindrome or an equal-length palindrome with smaller `start`.

---

### 3.2 Algorithm 1 — Center Expansion ($O(n^2)$ Worst Time, $O(1)$ Space)

- **Data Structures:** Scalar indices only (`center_idx`, `l`, `r`, `best`), $O(1)$ auxiliary memory.
- **Idea:** Every palindrome mirrors around a unique center. A string of length $n$ has $2n - 1$ possible centers: $n$ single-character centers `(c, c)` (for odd lengths) and $n - 1$ inter-character centers `(c, c + 1)` (for even lengths).
- **Pseudocode:**
```text
CENTER_EXPANSION(s):
    n <- length(s)
    if n == 0: return Answer(-1, -1, 0)
    best <- Answer(0, 0, 1)
    for c <- 0 to 2*n - 2:
        l <- floor(c / 2)
        r <- l + (c mod 2)
        while l >= 0 and r < n and s[l] == s[r]:
            cand_len <- r - l + 1
            if cand_len > best.length or (cand_len == best.length and l < best.start):
                best <- Answer(l, r, cand_len)
            l <- l - 1
            r <- r + 1
    return best
```
- **Correctness Argument:**
  1. *Bijection with Centers:* Any non-empty palindrome $s[i..j]$ has midpoint $i + j \in \{0, 1, \dots, 2n-2\}$. Setting $c = i + j$ gives $l_0 = \lfloor c/2 \rfloor, r_0 = l_0 + (c \bmod 2)$, and expanding $k = (j - i)/2$ (odd) or $(j - i - 1)/2$ (even) steps reaches $(l, r) = (i, j)$ because every nested substring $s[i+t..j-t]$ is also a palindrome.
  2. *Loop Invariant:* Whenever the `while` condition `s[l] == s[r]` holds, the inner span $s[l+1..r-1]$ is already a verified palindrome (vacuously true at initialization: empty for odd $l=r$ or empty between $l$ and $r$ for even $r=l+1$), so $s[l..r]$ is a valid palindrome.
  3. *Tie-Breaking:* Checking `(cand_len == best.length && l < best.start)` explicitly enforces earliest-start regardless of whether an odd or even center expands further.

---

### 3.3 Algorithm 2 — Bottom-Up Dynamic Programming ($O(n^2)$ Time, $O(n^2)$ Space)

- **Data Structure Choice & Justification:**
  - State table: `std::vector<std::vector<bool>> dp(n, std::vector<bool>(n, false))`.
  - *Justification:* Allows $O(1)$ subproblem lookup `dp[i+1][j-1]`. Note that `std::vector<bool>` in C++ is bit-packed (8 booleans per byte, ~`n^2 / 8` bytes for row data plus `n` vector headers) rather than `uint8_t` (1 byte per cell), reducing heap consumption by ~8x at a small bit-masking CPU cost. Row-by-row $n \times n$ allocation avoids irregular jagged-array index math while keeping `dp[i][j]` directly readable.
- **State, Base Cases & Recurrence:**
  - **State:** `dp[i][j] == true` $\iff$ substring $s[i..j]$ is a palindrome ($0 \le i \le j < n$).
  - **Base Case (`len = 1`):** `dp[i][i] = true` for all $0 \le i < n$.
  - **Base Case (`len = 2`):** `dp[i][i+1] = (s[i] == s[i+1])` for all $0 \le i \le n - 2$.
  - **Recurrence (`len >= 3`, $j = i + \text{len} - 1$, $i + \text{len} \le n$):**
    $$\text{dp}[i][j] = (s[i] = s[j]) \land \text{dp}[i+1][j-1].$$
- **Pseudocode:**
```text
DYNAMIC_PROGRAMMING(s):
    n <- length(s)
    if n == 0: return Answer(-1, -1, 0)
    dp <- n x n boolean table initialized to false
    best <- Answer(0, 0, 1)

    for i <- 0 to n - 1:
        dp[i][i] <- true

    for i <- 0 to n - 2:
        if s[i] == s[i + 1]:
            dp[i][i + 1] <- true
            if 2 > best.length: best <- Answer(i, i + 1, 2)

    for len <- 3 to n:
        for i <- 0 to n - len:
            j <- i + len - 1
            if s[i] == s[j] and dp[i + 1][j - 1]:
                dp[i][j] <- true
                if len > best.length:     // first i for this len is earliest-start!
                    best <- Answer(i, j, len)
    return best
```
- **Correctness Argument:**
  1. *Topological Dependency Order:* Evaluating `dp[i][j]` of length `len` depends only on `dp[i+1][j-1]`, whose length is `(j - 1) - (i + 1) + 1 = len - 2`. Since the outer loop runs strictly in increasing order `len = 1, 2, 3, ..., n`, `dp[i+1][j-1]` is already finalized before `dp[i][j]` is read.
  2. *Base Case & Inductive Step:* Length-1 substrings are trivially palindromes; length-2 substrings are palindromes iff their two bytes match. For $\text{len} \ge 3$, $s[i..j] = \text{rev}(s[i..j]) \iff s[i] = s[j] \land s[i+1..j-1] = \text{rev}(s[i+1..j-1])$, matching the recurrence.
  3. *Tie-Breaking:* For each `len`, `i` scans $0, 1, \dots, n - \text{len}$ in ascending order. Using `if (len > best.length)` updates `best` exclusively on the *first* `i` of each newly achieved maximum length, guaranteeing minimum `start`.

---

### 3.4 Algorithm 3 — Manacher's Algorithm ($O(n)$ Time, $O(n)$ Space)

- **Collision-Safe Transformed Sequence (`std::vector<int>`):**
  Classic textbook implementations insert `'#'` separators and `'^'` / `'$'` sentinels into a `std::string`. If an arbitrary ASCII input contains `'#'`, `'^'`, or `'$'`, those input bytes collide with structural sentinels and corrupt bounds or parity!  
  To eliminate sentinel collisions across all 256 byte values (`0..255`), we transform `s` of length $n$ into an integer vector `T` of size $m = 2n + 3$:
  - `T[0] = -1` (left guard sentinel)
  - `T[1] = -3` (separator)
  - `T[2k + 2] = static_cast<int>(static_cast<unsigned char>(s[k]))` $\in [0, 255]$ for $0 \le k < n$
  - `T[2k + 3] = -3` (separator after each character, up to `T[2n + 1] = -3`)
  - `T[2n + 2] = -2` (right guard sentinel, distinct from `-1` so `T[0] != T[2n+2]`)

  For example, `"cbbd"` ($n=4$) becomes `T` of length $11$:
  `[-1, -3, 'c', -3, 'b', -3, 'b', -3, 'd', -3, -2]` (where characters represent their ASCII integers).

- **Radius Array & Index Conversion:**
  Let `P[i]` be the palindrome radius around center `i` in `T` (excluding `T[i]` itself), so `T[i - P[i] .. i + P[i]]` is the maximal palindrome centered at `i`.
  - Even center `i = 2k + 2` (original character `s[k]`): `T[i]` is in `[0, 255]`; maximal palindrome endpoints `i ± P[i]` must be separators `-3` (odd indices), so `P[i]` is odd and `i - P[i] - 1` is even.
  - Odd center `i = 2k + 1` (separator `-3`): endpoints `i ± P[i]` are again separators `-3` (odd indices), so `P[i]` is even and `i - P[i] - 1` is even.
  - **Unified Conversion Formula (valid whenever $P[i] > 0$):**
    $$\text{length} = P[i], \qquad \text{start} = \frac{i - P[i] - 1}{2}, \qquad \text{end} = \text{start} + \text{length} - 1.$$
    *(Verification: for `"cbbd"` at $i = 5$, $P[5] = 2 \implies \text{length} = 2,\; \text{start} = (5 - 2 - 1)/2 = 1,\; \text{end} = 2 \implies \text{"bb"}$. For `"babad"` at $i = 4$, $P[4] = 3 \implies \text{length} = 3,\; \text{start} = (4 - 3 - 1)/2 = 0,\; \text{end} = 2 \implies \text{"bab"}$.)*

- **Pseudocode:**
```text
MANACHER(s):
    n <- length(s)
    if n == 0: return Answer(-1, -1, 0)

    m <- 2*n + 3
    T <- integer array of size m
    T[0] <- -1; T[1] <- -3
    for k <- 0 to n - 1:
        T[2*k + 2] <- unsigned_byte(s[k])
        T[2*k + 3] <- -3
    T[m - 1] <- -2

    P <- integer array of size m initialized to 0
    C <- 0; R <- 0
    best <- Answer(0, 0, 1)

    for i <- 1 to m - 2:
        mirror <- 2*C - i
        if i < R:
            P[i] <- min(R - i, P[mirror])
        while T[i + 1 + P[i]] == T[i - 1 - P[i]]:
            P[i] <- P[i] + 1
        if i + P[i] > R:
            C <- i
            R <- i + P[i]
        if P[i] > 0:
            cand_len <- P[i]
            cand_start <- (i - cand_len - 1) / 2
            if cand_len > best.length or (cand_len == best.length and cand_start < best.start):
                best <- Answer(cand_start, cand_start + cand_len - 1, cand_len)
    return best
```

- **Correctness Argument (Mirror-Radius Invariant & Guard Safety):**
  1. *Guard Safety:* Because `T[0] = -1` and `T[m-1] = -2` are distinct from every byte in `[0, 255]`, from `-3`, and from each other, the `while` loop at any `1 <= i <= m - 2` always terminates cleanly without array-bounds checks (`i - 1 - P[i] >= 0` and `i + 1 + P[i] <= m - 1`).
  2. *Mirror Invariant:* Maintain $(C, R)$ such that $T[C - (R - C) .. R]$ is a palindrome centered at $C$ with the largest right endpoint $R$ seen so far. For any $i < R$, let $i' = 2C - i$ be its reflection across $C$. Since $C - (R - C) < i' < C < i < R$, any palindrome centered at $i'$ that remains strictly inside $[2C - R, R]$ (radius $\le R - i$) reflects identically around $C$ to a valid palindrome centered at $i$ of radius $\ge \min(R - i, P[i'])$.
  3. *Tie-Breaking:* Explicit check `(cand_len == best.length && cand_start < best.start)` (also naturally satisfied because `start = (i - L - 1)/2` increases monotonically with `i` for fixed `L`).

---

## 4. Mathematical Complexity Derivations

### 4.1 Brute Force Baseline
- **Total Substrings:** Number of index pairs $(i, j)$ with $0 \le i \le j < n$ is:
  $$\sum_{i=0}^{n-1} (n - i) = \frac{n(n+1)}{2} = \Theta(n^2).$$
- **Best Case Time ($\Theta(n^2)$):** When all characters are distinct (e.g., `"abcdefgh..."` or any string with no repeated characters), every pair with $i < j$ mismatches on the *very first* comparison $s[i] \ne s[j]$ ($1$ comparison per pair), giving $\binom{n}{2} + n = \Theta(n^2)$ total comparisons.
- **Worst Case Time ($\Theta(n^3)$):** On an all-identical string `"aaa...a"`, every substring of length $L$ is a palindrome and performs $\lfloor L/2 \rfloor$ character comparisons:
  $$T_{\text{worst}}(n) = \sum_{L=1}^{n} (n - L + 1)\left\lfloor \frac{L}{2} \right\rfloor \approx \int_0^n (n - L)\frac{L}{2}\,dL = \frac{n^3}{12} = \Theta(n^3).$$
  *(Note: the early-skip optimization `if (len <= best.length) continue;` mitigates inputs where a large palindrome is found early—for example on `"aaa...a"` if `i=0, j=n-1` were checked first, though iterating `j` from `i` to `n-1` still visits $\sum_{L=1}^n \dots$ because `best.length` grows only up to $n-i$ per row `i`, still performing $\Theta(n^3)$ comparisons across `i=0` and early rows! Specifically for `i=0`, `best.length` reaches `j+1` on every `j`, so every `j` passes `len > best.length` and checks $\lfloor (j+1)/2 \rfloor$ pairs $\implies \Omega(n^2)$ in row `0` alone, and when `s = "baaa...a"` or alternating/palindromic suffixes are deferred, full $\Theta(n^3)$ occurs.)*
- **Auxiliary Space:** **$O(1)$** (constant number of integer variables).

### 4.2 Center Expansion
- **Number of Centers:** $n$ odd centers + $(n - 1)$ even centers $= 2n - 1$.
- **Best Case Time ($\Theta(n)$):** On strings with no adjacent or 1-apart equal characters (e.g., `"abcdef..."` or `"abcabc..."`), each center fails on its first expansion check ($O(1)$ work per center), yielding $(2n - 1) \cdot O(1) = \Theta(n)$ comparisons.
- **Worst Case Time ($\Theta(n^2)$):** On an all-identical string `"aaa...a"` (or `"abab...ab"` where every odd center expands to the nearest boundary), center `c` expands $\min(c+1, n-c)$ times:
  $$T_{\text{worst}}(n) \approx 2 \sum_{k=1}^{\lfloor n/2 \rfloor} 2k \approx \frac{n^2}{2} = \Theta(n^2).$$
- **Auxiliary Space:** **$O(1)$** (constant number of integer variables).

### 4.3 Bottom-Up Dynamic Programming
- **Valid States & Time Complexity ($\Theta(n^2)$ in ALL cases):**
  - Base cases: $n$ cells (`len = 1`) + $(n - 1)$ cells (`len = 2`).
  - General recurrence (`len = 3..n`): $\sum_{L=3}^{n} (n - L + 1) = \frac{(n-2)(n-1)}{2}$ cells.
  - Total valid upper-triangular cells computed: $\frac{n(n+1)}{2}$.
  - Because every cell $(i, j)$ with $i \le j$ is evaluated unconditionally regardless of input family, **Best Case = Average Case = Worst Case = $\Theta(n^2)$**.
- **Auxiliary Space ($\Theta(n^2)$):**
  - Logical cells allocated: $n^2$ entries in `dp[n][n]` (even though only $\frac{n(n+1)}{2} \approx 50\%$ upper-triangular cells are used).
  - With C++ `std::vector<std::vector<bool>>`, bit-packing uses $\approx n \cdot \lceil n / 64 \rceil \cdot 8$ bytes plus $n \cdot \text{sizeof}(\text{vector}\langle\text{bool}\rangle)$ overhead ($\approx n^2/8$ bytes asymptotically), which still grows quadratically ($\Theta(n^2)$) and limits scalability for large $n$.

### 4.4 Manacher's Algorithm
- **Amortized Linear Time Proof ($\Theta(n)$ in ALL cases):**
  Let $m = 2n + 3$. Consider the total number of comparisons executed by the inner `while (T[i + 1 + P[i]] == T[i - 1 - P[i]])` loop across all $i \in \{1, \dots, m - 2\}$.
  1. Each iteration of the `while` loop can fail at most **once** per center `i`, contributing at most $m - 2 = 2n + 1$ failing comparisons overall.
  2. Now count *successful* `while` iterations (where `P[i]` is incremented by $1$). At the start of the `while` loop for center `i`:
     - If $i \ge R$, `P[i]` starts at $0$, so each successful iteration increases $i + P[i]$ past $R$, and the subsequent update sets $R \leftarrow i + P[i]$.
     - If $i < R$ and $P[i'] < R - i$, then by symmetry around $C$, the palindrome at $i'$ is bounded strictly inside $[2C - R, R]$, meaning the characters immediately outside radius $P[i']$ around $i$ are unequal (`T[i + 1 + P[i']] != T[i - 1 - P[i']]`). Therefore the `while` loop makes **0 successful iterations**!
     - If $i < R$ and $P[i'] \ge R - i$, `P[i]` is initialized to $R - i$, so $i + P[i] = R$. Every successful `while` iteration strictly increases $i + P[i]$ beyond $R$, which increases $R$ by the exact same amount at the end of step `i`.
  3. Since $R$ starts at $0$, never decreases, and is bounded above by $m - 1 = 2n + 2$, the total number of successful `while` increments over the *entire* algorithm is at most $2n + 2$.
  4. Total inner-loop comparisons $\le (2n + 1) + (2n + 2) = 4n + 3 = \Theta(n)$ in **every** input family (Best = Average = Worst = $\Theta(n)$).
- **Auxiliary Space ($\Theta(n)$):** Two integer vectors `T` and `P` of length $2n + 3$ ($\approx 8(2n+3)$ bytes for 32-bit `int`).

- **Illustrative Trace on `s = "babad"` ($n = 5$, $m = 13$):**

| `i` | `T[i]` | `mirror` | Initial `P[i]` | Final `P[i]` | Updated `(C, R)` | Original Span `(start, end, len)` |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `1` | `-3` | `0` | `0` | `0` | `(1, 1)` | — |
| `2` | `'b'` | `0` | `0` | `1` | `(2, 3)` | `[0, 0]`, len 1 (`"b"`) |
| `3` | `-3` | `1` | `0` | `0` | `(2, 3)` | — |
| `4` | `'a'` | `0` | `0` | `3` | `(4, 7)` | `[0, 2]`, len 3 (`"bab"`) |
| `5` | `-3` | `3` | `min(2,0)=0` | `0` | `(4, 7)` | — |
| `6` | `'b'` | `2` | `min(1,1)=1` | `3` | `(6, 9)` | `[1, 3]`, len 3 (`"aba"` — tie, keep `[0, 2]`) |
| `7` | `-3` | `5` | `min(2,0)=0` | `0` | `(6, 9)` | — |
| `8` | `'a'` | `4` | `min(1,3)=1` | `1` | `(6, 9)` | `[2, 2]`, len 1 |
| `9` | `-3` | `3` | `0` | `0` | `(6, 9)` | — |
| `10` | `'d'` | — | `0` | `1` | `(10, 11)` | `[4, 4]`, len 1 |
| `11` | `-3` | `9` | `0` | `0` | `(10, 11)` | — |

Result: `start = 0, end = 2, length = 3` (`"bab"`).

---

## 5. Comparative Trade-Off Table & Engineering Suitability Guide

| Criterion | Brute Force (`Alg 0`) | Center Expansion (`Alg 1`) | Dynamic Programming (`Alg 2`) | Manacher's Algorithm (`Alg 3`) |
| :--- | :--- | :--- | :--- | :--- |
| **Best-Case Time** | $\Theta(n^2)$ | $\Theta(n)$ | $\Theta(n^2)$ | $\Theta(n)$ |
| **Worst-Case Time** | $\Theta(n^3)$ | $\Theta(n^2)$ | $\Theta(n^2)$ | $\Theta(n)$ |
| **Auxiliary Space** | $O(1)$ | $O(1)$ | $\Theta(n^2)$ | $\Theta(n)$ |
| **Implementation Risk** | Very Low (trivial) | Low (odd/even indices) | Medium (`len` loop & `j` bounds) | High (sentinel collisions, mirror clamp, `(i-P[i]-1)/2`) |
| **Best Workload** | Tiny $n$ / Differential oracle | General strings, tight RAM, small–medium $n$ ($n \le 10^4$) | Teaching DP table states; reusing `isPal[i][j]` for multiple queries | Large inputs ($n \gg 10^3$), repetitive or palindrome-heavy text streams |
| **Worst Workload** | Repetitive / palindrome-heavy | All-identical (`"aaa..."`) or alternating (`"abab..."`) at large $n$ | Large $n$ (memory pressure + unconditional $\frac{n(n+1)}{2}$ table writes) | Extremely tiny strings ($n < 50$) where $2n+3$ vector allocation overhead outweighs $O(n^2)$ cache-local loops |
| **Primary Engineering Trade-Off** | Simplicity vs. cubic blowup | Zero heap allocation vs. quadratic worst case | Precomputed subproblem reuse vs. quadratic RAM | Optimal asymptotic speed vs. $O(n)$ space & higher index-bug risk |
