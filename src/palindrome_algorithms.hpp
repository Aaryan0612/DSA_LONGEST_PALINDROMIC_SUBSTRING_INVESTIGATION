// =============================================================
//  palindrome_algorithms.hpp
//  Declarations only. The code lives in palindrome_algorithms.cpp
//  Used by: main.cpp, tests/test_main.cpp, benchmarks/benchmark.cpp
//
//  Note: a header never says "using namespace std;" because it would
//  leak into every file that includes it. So std::string is written
//  in full here, and only here.
// =============================================================
#ifndef PALINDROME_ALGORITHMS_HPP
#define PALINDROME_ALGORITHMS_HPP

#include <cstdint>
#include <string>

// The answer: 0-based, end is inclusive. Empty input -> {-1, -1, 0}
struct Answer {
    int start  = -1;
    int end    = -1;
    int length = 0;
};

// Step counters, filled only by the *_counted versions (for benchmarks)
struct OpCounts {
    std::uint64_t substrings_examined   = 0;  // brute force
    std::uint64_t char_comparisons      = 0;  // brute, center, dp
    std::uint64_t centers_visited       = 0;  // center expansion
    std::uint64_t successful_expansions = 0;  // center, manacher
    std::uint64_t valid_cells_computed  = 0;  // dp
    std::uint64_t inner_lookups         = 0;  // dp
    std::uint64_t centers_processed     = 0;  // manacher
    std::uint64_t radius_comparisons    = 0;  // manacher
};

// Returns s[start..end], or "" if the answer is empty
std::string extract_substring(const std::string& s, const Answer& ans);

Answer brute_force(const std::string& s);          // O(n^3) time, O(1) space
Answer center_expansion(const std::string& s);     // O(n^2) time, O(1) space
Answer dynamic_programming(const std::string& s);  // O(n^2) time, O(n^2) space
Answer manacher(const std::string& s);             // O(n)   time, O(n) space

// Same algorithms, but they also count their steps
Answer brute_force_counted(const std::string& s, OpCounts& ops);
Answer center_expansion_counted(const std::string& s, OpCounts& ops);
Answer dynamic_programming_counted(const std::string& s, OpCounts& ops);
Answer manacher_counted(const std::string& s, OpCounts& ops);

#endif
