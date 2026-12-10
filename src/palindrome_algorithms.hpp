#ifndef PALINDROME_ALGORITHMS_HPP
#define PALINDROME_ALGORITHMS_HPP

#include <cstdint>
#include <string>

/**
 * @brief Represents the longest palindromic substring location in 0-based
 *        inclusive coordinates.
 *
 * For an empty input or no valid substring, returns {-1, -1, 0}.
 * For non-empty valid results, length == end - start + 1.
 */
struct Answer {
    int start = -1;
    int end = -1;
    int length = 0;
};

/**
 * @brief Algorithm-specific operation counters collected by *_counted variants.
 *
 * Uncounted primary functions never touch OpCounts and incur zero counting
 * overhead in timed benchmarks.
 */
struct OpCounts {
    // Brute Force
    std::uint64_t substrings_examined = 0;
    // Shared by Brute Force, Center Expansion, and Dynamic Programming
    std::uint64_t char_comparisons = 0;

    // Center Expansion
    std::uint64_t centers_visited = 0;
    // Shared by Center Expansion and Manacher
    std::uint64_t successful_expansions = 0;

    // Dynamic Programming
    std::uint64_t valid_cells_computed = 0;
    std::uint64_t inner_lookups = 0;

    // Manacher's Algorithm
    std::uint64_t centers_processed = 0;
    std::uint64_t radius_comparisons = 0;
};

/**
 * @brief Extracts the substring described by @p ans from @p s.
 * @return Substring s[ans.start .. ans.end], or "" when empty/invalid.
 */
std::string extract_substring(const std::string& s, const Answer& ans);

// Alg 0: Brute Force baseline (O(n^3) time, O(1) auxiliary space)
Answer brute_force(const std::string& s);
Answer brute_force_counted(const std::string& s, OpCounts& ops);

// Alg 1: Center Expansion (O(n^2) worst-case time, O(1) auxiliary space)
Answer center_expansion(const std::string& s);
Answer center_expansion_counted(const std::string& s, OpCounts& ops);

// Alg 2: Bottom-Up Dynamic Programming (O(n^2) time, O(n^2) auxiliary space)
Answer dynamic_programming(const std::string& s);
Answer dynamic_programming_counted(const std::string& s, OpCounts& ops);

// Alg 3: Manacher's Algorithm (O(n) time, O(n) auxiliary space)
Answer manacher(const std::string& s);
Answer manacher_counted(const std::string& s, OpCounts& ops);

#endif // PALINDROME_ALGORITHMS_HPP
