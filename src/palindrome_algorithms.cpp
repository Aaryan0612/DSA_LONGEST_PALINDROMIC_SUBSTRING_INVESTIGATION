// =============================================================
//  Longest Palindromic Substring - 4 approaches
//  Output: {start, end, length}  (0-based, end inclusive)
//  Empty input -> {-1, -1, 0}
//  TIE RULE: if two answers have the same length, keep the one
//            that starts EARLIER (smaller start index).
//
//  Every solver takes an optional OpCounts* (nullptr = no counting).
//  This lets the benchmark count steps without a second copy of the code.
// =============================================================
#include "palindrome_algorithms.hpp"

#include <algorithm>
#include <vector>

using namespace std;

// Keep the candidate only if it is longer, or equal length but starts earlier.
static void updateBest(Answer& best, int start, int len) {
    if (len > best.length || (len == best.length && start < best.start)) {
        best.start  = start;
        best.end    = start + len - 1;
        best.length = len;
    }
}

// -------------------------------------------------------------
// 0) BRUTE FORCE  -  Time O(n^3), Space O(1)
//    Check every substring s[i..j] with two pointers.
//    n^2 substrings x up to n/2 comparisons each = O(n^3)
// -------------------------------------------------------------
static Answer bruteForce(const string& s, OpCounts* ops) {
    int n = (int)s.size();
    Answer best;
    for (int i = 0; i < n; i++) {
        for (int j = i; j < n; j++) {
            if (ops) ops->substrings_examined++;
            int l = i, r = j;
            bool isPal = true;
            while (l < r) {
                if (ops) ops->char_comparisons++;
                if (s[l] != s[r]) { isPal = false; break; }
                l++; r--;
            }
            if (isPal) updateBest(best, i, j - i + 1);
        }
    }
    return best;
}

// -------------------------------------------------------------
// 1) CENTER EXPANSION  -  Time O(n^2) worst, O(n) best, Space O(1)
//    Every palindrome has a center. There are 2n-1 centers:
//      n odd centers  (on a character,    e.g. "aba")
//      n-1 even centers (between 2 chars, e.g. "abba")
//    From each center, grow outward while both ends match.
//    Worst case "aaaa...": each center expands ~n/2 -> O(n^2)
// -------------------------------------------------------------
static Answer centerExpansion(const string& s, OpCounts* ops) {
    int n = (int)s.size();
    Answer best;

    auto expand = [&](int l, int r) {
        if (ops) ops->centers_visited++;
        while (l >= 0 && r < n) {
            if (ops) ops->char_comparisons++;
            if (s[l] != s[r]) break;
            if (ops) ops->successful_expansions++;
            l--; r++;
        }
        // loop stopped one step too far on both sides
        int len = r - l - 1;
        if (len > 0) updateBest(best, l + 1, len);
    };

    for (int i = 0; i < n; i++) {
        expand(i - 1, i + 1);            // odd: s[i] is the middle
        if (i + 1 < n) expand(i, i + 1); // even: gap between s[i], s[i+1]
    }
    return best;
}

// -------------------------------------------------------------
// 2) DYNAMIC PROGRAMMING  -  Time O(n^2), Space O(n^2)
//    dp[i][j] = true if s[i..j] is a palindrome.
//    Recurrence: dp[i][j] = (s[i] == s[j]) AND dp[i+1][j-1]
//    Fill by LENGTH (1, 2, 3...) so dp[i+1][j-1] (shorter) is ready.
//    n^2/2 cells, each O(1) work -> O(n^2) time AND O(n^2) memory.
// -------------------------------------------------------------
static Answer dynamicProgramming(const string& s, OpCounts* ops) {
    int n = (int)s.size();
    Answer best;
    if (n == 0) return best;

    vector<vector<bool>> dp(n, vector<bool>(n, false));

    // length 1: every single char is a palindrome
    for (int i = 0; i < n; i++) {
        if (ops) ops->valid_cells_computed++;
        dp[i][i] = true;
        updateBest(best, i, 1);
    }

    // length 2: palindrome if both chars are equal
    for (int i = 0; i + 1 < n; i++) {
        if (ops) { ops->valid_cells_computed++; ops->char_comparisons++; }
        if (s[i] == s[i + 1]) {
            dp[i][i + 1] = true;
            updateBest(best, i, 2);
        }
    }

    // length 3..n: use the recurrence
    for (int len = 3; len <= n; len++) {
        for (int i = 0; i + len <= n; i++) {
            int j = i + len - 1;
            if (ops) { ops->valid_cells_computed++; ops->char_comparisons++; }
            if (s[i] == s[j]) {
                if (ops) ops->inner_lookups++;
                if (dp[i + 1][j - 1]) {
                    dp[i][j] = true;
                    updateBest(best, i, len);
                }
            }
        }
    }
    return best;
}

// -------------------------------------------------------------
// 3) MANACHER  -  Time O(n), Space O(n)
//    Step 1: insert a separator between chars so odd & even
//            palindromes become the same (all odd-length):
//              "abba" -> ^ # a # b # b # a # $
//            We use NEGATIVE ints as ^ # $ so they can never
//            match a real character (chars are 0..255).
//    Step 2: p[i] = radius of palindrome centred at t[i].
//            Radius in t == length of the palindrome in s.
//    Step 3: keep the palindrome that reaches furthest right
//            (center C, right edge R). If i < R, its mirror
//            2C - i already knows a lower bound -> skip work.
//    R only moves right, at most 2n+3 times -> O(n) total.
// -------------------------------------------------------------
static Answer manacher(const string& s, OpCounts* ops) {
    int n = (int)s.size();
    Answer best;
    if (n == 0) return best;

    const int START = -1, END = -2, SEP = -3;
    int m = 2 * n + 3;
    vector<int> t(m, SEP);
    t[0] = START;
    t[m - 1] = END;
    for (int k = 0; k < n; k++)
        t[2 * k + 2] = (unsigned char)s[k];   // real char lives at 2k+2

    vector<int> p(m, 0);
    int C = 0, R = 0;

    for (int i = 2; i <= 2 * n; i++) {
        if (ops) ops->centers_processed++;

        if (i < R) {
            int mirror = 2 * C - i;
            p[i] = min(R - i, p[mirror]);     // reuse mirror's answer
        }

        // try to grow beyond what we already know
        while (true) {
            if (ops) ops->radius_comparisons++;
            if (t[i - 1 - p[i]] != t[i + 1 + p[i]]) break;
            p[i]++;
            if (ops) ops->successful_expansions++;
        }

        if (i + p[i] > R) {   // new palindrome reaches further right
            C = i;
            R = i + p[i];
        }

        if (p[i] > 0) {
            int start = (i - p[i] - 1) / 2;   // convert t-index -> s-index
            updateBest(best, start, p[i]);    // radius == length in s
        }
    }
    return best;
}

// ================= public functions (used by main/tests/benchmark) =================
string extract_substring(const string& s, const Answer& a) {
    if (a.length <= 0 || a.start < 0 || a.end >= (int)s.size()) return "";
    return s.substr(a.start, a.length);
}

Answer brute_force(const string& s)          { return bruteForce(s, nullptr); }
Answer center_expansion(const string& s)     { return centerExpansion(s, nullptr); }
Answer dynamic_programming(const string& s)  { return dynamicProgramming(s, nullptr); }
Answer manacher(const string& s)             { return manacher(s, nullptr); }

Answer brute_force_counted(const string& s, OpCounts& ops)         { ops = OpCounts{}; return bruteForce(s, &ops); }
Answer center_expansion_counted(const string& s, OpCounts& ops)    { ops = OpCounts{}; return centerExpansion(s, &ops); }
Answer dynamic_programming_counted(const string& s, OpCounts& ops) { ops = OpCounts{}; return dynamicProgramming(s, &ops); }
Answer manacher_counted(const string& s, OpCounts& ops)            { ops = OpCounts{}; return manacher(s, &ops); }
