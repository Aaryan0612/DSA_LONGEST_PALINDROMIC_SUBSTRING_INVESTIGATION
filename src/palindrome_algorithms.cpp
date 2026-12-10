#include "palindrome_algorithms.hpp"

#include <algorithm>
#include <cstddef>
#include <vector>

namespace {

// Deterministic tie-breaker: prefer strictly longer palindromes, and on ties
// prefer the earliest starting index.
inline void update_best(Answer& best, int cand_start, int cand_len) {
    if (cand_len > best.length ||
        (cand_len == best.length && cand_start < best.start)) {
        best.start = cand_start;
        best.end = cand_start + cand_len - 1;
        best.length = cand_len;
    }
}

template <bool CountOps>
Answer brute_force_impl(const std::string& s, OpCounts& ops) {
    if (s.empty()) {
        return {-1, -1, 0};
    }

    const int n = static_cast<int>(s.size());
    Answer best{-1, -1, 0};

    for (int i = 0; i < n; ++i) {
        for (int j = i; j < n; ++j) {
            if constexpr (CountOps) {
                ++ops.substrings_examined;
            }
            int left = i;
            int right = j;
            bool is_pal = true;

            while (left < right) {
                if constexpr (CountOps) {
                    ++ops.char_comparisons;
                }
                if (s[static_cast<std::size_t>(left)] !=
                    s[static_cast<std::size_t>(right)]) {
                    is_pal = false;
                    break;
                }
                ++left;
                --right;
            }

            if (is_pal) {
                update_best(best, i, j - i + 1);
            }
        }
    }

    return best;
}

template <bool CountOps>
Answer center_expansion_impl(const std::string& s, OpCounts& ops) {
    if (s.empty()) {
        return {-1, -1, 0};
    }

    const int n = static_cast<int>(s.size());
    Answer best{-1, -1, 0};

    auto expand_from = [&](int left, int right) {
        if constexpr (CountOps) {
            ++ops.centers_visited;
        }
        while (left >= 0 && right < n) {
            if constexpr (CountOps) {
                ++ops.char_comparisons;
            }
            if (s[static_cast<std::size_t>(left)] !=
                s[static_cast<std::size_t>(right)]) {
                break;
            }
            if constexpr (CountOps) {
                ++ops.successful_expansions;
            }
            --left;
            ++right;
        }
        const int cand_len = right - left - 1;
        if (cand_len > 0) {
            update_best(best, left + 1, cand_len);
        }
    };

    // Visit all 2n - 1 centers: n odd centers (i, i) and n - 1 even centers (i, i + 1).
    for (int i = 0; i < n; ++i) {
        // Odd center: s[i] itself is trivially a length-1 palindrome; expand outward.
        expand_from(i - 1, i + 1);
        if (i + 1 < n) {
            expand_from(i, i + 1);
        }
    }

    return best;
}

template <bool CountOps>
Answer dynamic_programming_impl(const std::string& s, OpCounts& ops) {
    if (s.empty()) {
        return {-1, -1, 0};
    }

    const int n = static_cast<int>(s.size());
    std::vector<std::vector<bool>> dp(
        static_cast<std::size_t>(n),
        std::vector<bool>(static_cast<std::size_t>(n), false));
    Answer best{-1, -1, 0};

    // Base case: length 1 substrings.
    for (int i = 0; i < n; ++i) {
        dp[static_cast<std::size_t>(i)][static_cast<std::size_t>(i)] = true;
        if constexpr (CountOps) {
            ++ops.valid_cells_computed;
        }
        update_best(best, i, 1);
    }

    // Base case: length 2 substrings.
    for (int i = 0; i + 1 < n; ++i) {
        const int j = i + 1;
        if constexpr (CountOps) {
            ++ops.valid_cells_computed;
            ++ops.char_comparisons;
        }
        if (s[static_cast<std::size_t>(i)] == s[static_cast<std::size_t>(j)]) {
            dp[static_cast<std::size_t>(i)][static_cast<std::size_t>(j)] = true;
            update_best(best, i, 2);
        }
    }

    // General recurrence: length >= 3, j = i + len - 1, i + len <= n.
    for (int len = 3; len <= n; ++len) {
        for (int i = 0; i + len <= n; ++i) {
            const int j = i + len - 1;
            if constexpr (CountOps) {
                ++ops.valid_cells_computed;
                ++ops.char_comparisons;
            }
            if (s[static_cast<std::size_t>(i)] == s[static_cast<std::size_t>(j)]) {
                if constexpr (CountOps) {
                    ++ops.inner_lookups;
                }
                if (dp[static_cast<std::size_t>(i + 1)][static_cast<std::size_t>(j - 1)]) {
                    dp[static_cast<std::size_t>(i)][static_cast<std::size_t>(j)] = true;
                    update_best(best, i, len);
                }
            }
        }
    }

    return best;
}

template <bool CountOps>
Answer manacher_impl(const std::string& s, OpCounts& ops) {
    if (s.empty()) {
        return {-1, -1, 0};
    }

    const int n = static_cast<int>(s.size());
    constexpr int kLeftGuard = -1;
    constexpr int kRightGuard = -2;
    constexpr int kSeparator = -3;

    // Collision-safe transformed sequence of size 2n + 3:
    // [-1, -3, b0, -3, b1, ..., -3, b_{n-1}, -3, -2]
    // Input bytes are widened via unsigned char to 0..255 so negative sentinels
    // can never collide with any input byte.
    const std::size_t m = static_cast<std::size_t>(2 * n + 3);
    std::vector<int> t(m, kSeparator);
    t[0] = kLeftGuard;
    t[m - 1] = kRightGuard;
    for (int k = 0; k < n; ++k) {
        t[static_cast<std::size_t>(2 * k + 2)] =
            static_cast<int>(static_cast<unsigned char>(s[static_cast<std::size_t>(k)]));
    }

    std::vector<int> p(m, 0);
    int center = 0;
    int right = 0;
    Answer best{-1, -1, 0};

    // Process the 2n - 1 interior centers (indices 2 .. 2n).
    for (int i = 2; i <= 2 * n; ++i) {
        if constexpr (CountOps) {
            ++ops.centers_processed;
        }
        if (i < right) {
            const int mirror = 2 * center - i;
            p[static_cast<std::size_t>(i)] =
                std::min(right - i, p[static_cast<std::size_t>(mirror)]);
        }

        while (true) {
            if constexpr (CountOps) {
                ++ops.radius_comparisons;
            }
            const int left_idx = i - 1 - p[static_cast<std::size_t>(i)];
            const int right_idx = i + 1 + p[static_cast<std::size_t>(i)];
            if (t[static_cast<std::size_t>(left_idx)] !=
                t[static_cast<std::size_t>(right_idx)]) {
                break;
            }
            ++p[static_cast<std::size_t>(i)];
            if constexpr (CountOps) {
                ++ops.successful_expansions;
            }
        }

        const int radius = p[static_cast<std::size_t>(i)];
        if (i + radius > right) {
            center = i;
            right = i + radius;
        }

        if (radius > 0) {
            // In t, i - radius is always an odd separator index 2 * start + 1.
            const int cand_start = (i - radius - 1) / 2;
            update_best(best, cand_start, radius);
        }
    }

    return best;
}

} // namespace

std::string extract_substring(const std::string& s, const Answer& ans) {
    if (ans.length <= 0 || ans.start < 0 || ans.end < ans.start ||
        ans.end - ans.start + 1 != ans.length ||
        static_cast<std::size_t>(ans.end) >= s.size()) {
        return "";
    }
    return s.substr(static_cast<std::size_t>(ans.start),
                    static_cast<std::size_t>(ans.length));
}

Answer brute_force(const std::string& s) {
    OpCounts unused;
    return brute_force_impl<false>(s, unused);
}

Answer brute_force_counted(const std::string& s, OpCounts& ops) {
    ops = OpCounts{};
    return brute_force_impl<true>(s, ops);
}

Answer center_expansion(const std::string& s) {
    OpCounts unused;
    return center_expansion_impl<false>(s, unused);
}

Answer center_expansion_counted(const std::string& s, OpCounts& ops) {
    ops = OpCounts{};
    return center_expansion_impl<true>(s, ops);
}

Answer dynamic_programming(const std::string& s) {
    OpCounts unused;
    return dynamic_programming_impl<false>(s, unused);
}

Answer dynamic_programming_counted(const std::string& s, OpCounts& ops) {
    ops = OpCounts{};
    return dynamic_programming_impl<true>(s, ops);
}

Answer manacher(const std::string& s) {
    OpCounts unused;
    return manacher_impl<false>(s, unused);
}

Answer manacher_counted(const std::string& s, OpCounts& ops) {
    ops = OpCounts{};
    return manacher_impl<true>(s, ops);
}
