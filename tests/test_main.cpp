#include "palindrome_algorithms.hpp"

#include <cassert>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <random>
#include <sstream>
#include <string>
#include <vector>

namespace {

struct TestCase {
    std::string id;
    std::string input;
    std::string expected_substring;
    int expected_start = -1;
    int expected_end = -1;
    int expected_length = 0;
    std::string category;
    std::string purpose;
};

bool is_palindrome_range(const std::string& s, int l, int r) {
    while (l < r) {
        if (s[static_cast<std::size_t>(l)] != s[static_cast<std::size_t>(r)]) {
            return false;
        }
        ++l;
        --r;
    }
    return true;
}

// Parses one RFC-4180 CSV line (handles quoted fields, escaped "", empty fields, optional trailing '\r').
std::vector<std::string> parse_csv_row(const std::string& line) {
    std::vector<std::string> fields;
    std::string current;
    bool in_quotes = false;
    std::size_t len = line.size();
    if (len > 0 && line[len - 1] == '\r') {
        --len;
    }

    for (std::size_t i = 0; i < len; ++i) {
        char c = line[i];
        if (in_quotes) {
            if (c == '"') {
                if (i + 1 < len && line[i + 1] == '"') {
                    current.push_back('"');
                    ++i;
                } else {
                    in_quotes = false;
                }
            } else {
                current.push_back(c);
            }
        } else {
            if (c == '"') {
                in_quotes = true;
            } else if (c == ',') {
                fields.push_back(current);
                current.clear();
            } else {
                current.push_back(c);
            }
        }
    }
    fields.push_back(current);
    return fields;
}

std::vector<TestCase> load_csv_cases(const std::string& primary_path,
                                     const std::string& fallback_path) {
    std::ifstream in(primary_path);
    if (!in.is_open()) {
        in.open(fallback_path);
    }
    if (!in.is_open()) {
        std::cerr << "FATAL: Unable to open test cases CSV at '" << primary_path
                  << "' or '" << fallback_path << "'\n";
        std::exit(1);
    }

    std::vector<TestCase> cases;
    std::string line;
    bool header_seen = false;
    while (std::getline(in, line)) {
        if (!header_seen) {
            header_seen = true;
            continue;
        }
        if (line.empty()) {
            continue;
        }
        std::vector<std::string> cols = parse_csv_row(line);
        if (cols.size() != 8) {
            std::cerr << "FATAL: Malformed CSV row (" << cols.size()
                      << " cols): " << line << "\n";
            std::exit(1);
        }
        TestCase tc;
        tc.id = cols[0];
        tc.input = cols[1];
        tc.expected_substring = cols[2];
        tc.expected_start = std::stoi(cols[3]);
        tc.expected_end = std::stoi(cols[4]);
        tc.expected_length = std::stoi(cols[5]);
        tc.category = cols[6];
        tc.purpose = cols[7];
        cases.push_back(tc);
    }
    return cases;
}

bool answers_equal(const Answer& a, const Answer& b) {
    return a.start == b.start && a.end == b.end && a.length == b.length;
}

bool verify_properties(const std::string& s, const Answer& ans,
                       bool check_optimality_oracle,
                       std::string& err_msg) {
    if (s.empty()) {
        if (ans.start != -1 || ans.end != -1 || ans.length != 0) {
            err_msg = "Empty input did not return {-1, -1, 0}";
            return false;
        }
        if (!extract_substring(s, ans).empty()) {
            err_msg = "extract_substring on empty input was non-empty";
            return false;
        }
        return true;
    }

    const int n = static_cast<int>(s.size());
    if (ans.start < 0 || ans.end < ans.start || ans.end >= n) {
        err_msg = "Out-of-bounds indices";
        return false;
    }
    if (ans.length != ans.end - ans.start + 1) {
        err_msg = "Length invariant (end - start + 1) violated";
        return false;
    }
    if (ans.length < 1) {
        err_msg = "Non-empty input produced length < 1";
        return false;
    }
    if (!is_palindrome_range(s, ans.start, ans.end)) {
        err_msg = "Returned substring is not a palindrome";
        return false;
    }
    if (extract_substring(s, ans) !=
        s.substr(static_cast<std::size_t>(ans.start),
                 static_cast<std::size_t>(ans.length))) {
        err_msg = "extract_substring mismatch";
        return false;
    }

    if (check_optimality_oracle) {
        // Check no longer palindrome exists, and no equal-length palindrome starts earlier.
        for (int i = 0; i < n; ++i) {
            for (int j = i + ans.length - 1; j < n; ++j) {
                const int len = j - i + 1;
                if (len > ans.length && is_palindrome_range(s, i, j)) {
                    err_msg = "Found strictly longer palindrome";
                    return false;
                }
                if (len == ans.length && i < ans.start && is_palindrome_range(s, i, j)) {
                    err_msg = "Found equal-length palindrome with earlier start";
                    return false;
                }
            }
        }
    }
    return true;
}

int test_deterministic_csv() {
    const auto cases = load_csv_cases("tests/test_cases.csv", "../tests/test_cases.csv");
    if (cases.size() < 40) {
        std::cerr << "FAIL: Expected >= 40 CSV test cases, found " << cases.size() << "\n";
        return 1;
    }

    int failures = 0;
    for (const auto& tc : cases) {
        const Answer expected{tc.expected_start, tc.expected_end, tc.expected_length};
        const Answer bf = brute_force(tc.input);
        const Answer ce = center_expansion(tc.input);
        const Answer dp = dynamic_programming(tc.input);
        const Answer ma = manacher(tc.input);

        OpCounts op_bf, op_ce, op_dp, op_ma;
        const Answer bfc = brute_force_counted(tc.input, op_bf);
        const Answer cec = center_expansion_counted(tc.input, op_ce);
        const Answer dpc = dynamic_programming_counted(tc.input, op_dp);
        const Answer mac = manacher_counted(tc.input, op_ma);

        const Answer results[8] = {bf, ce, dp, ma, bfc, cec, dpc, mac};
        const char* names[8] = {
            "brute_force", "center_expansion", "dynamic_programming", "manacher",
            "brute_force_counted", "center_expansion_counted", "dynamic_programming_counted", "manacher_counted"
        };

        for (int k = 0; k < 8; ++k) {
            std::string err;
            if (!answers_equal(results[k], expected)) {
                std::cerr << "FAIL [" << tc.id << "] " << names[k]
                          << ": got {" << results[k].start << "," << results[k].end
                          << "," << results[k].length << "}, expected {"
                          << expected.start << "," << expected.end << ","
                          << expected.length << "}\n";
                ++failures;
            } else if (extract_substring(tc.input, results[k]) != tc.expected_substring) {
                std::cerr << "FAIL [" << tc.id << "] " << names[k]
                          << ": substring mismatch\n";
                ++failures;
            } else if (!verify_properties(tc.input, results[k], tc.input.size() <= 150, err)) {
                std::cerr << "FAIL [" << tc.id << "] " << names[k]
                          << ": property check failed: " << err << "\n";
                ++failures;
            }
        }
    }

    std::cout << (failures == 0 ? "[PASS] " : "[FAIL] ")
              << "Deterministic CSV suite: " << cases.size()
              << " cases x 8 solver variants (" << (cases.size() * 8)
              << " checks), failures=" << failures << "\n";
    return failures == 0 ? 0 : 1;
}

int test_manacher_sentinel_and_byte_collisions() {
    std::vector<std::string> inputs = {
        "#",
        "###",
        "^#a#$",
        "$#@^",
        "#a#b#a#",
        "a#b#a",
        "^racecar$",
        std::string("\x01\x02\x01", 3),
        std::string("\xff\xfe\xff", 3),
        std::string(1, '\0') + "a" + std::string(1, '\0'),
        std::string("\x01#\xff#\x01", 5)
    };

    int failures = 0;
    for (std::size_t idx = 0; idx < inputs.size(); ++idx) {
        const std::string& s = inputs[idx];
        const Answer bf = brute_force(s);
        const Answer ce = center_expansion(s);
        const Answer dp = dynamic_programming(s);
        const Answer ma = manacher(s);

        std::string err;
        if (!answers_equal(bf, ce) || !answers_equal(bf, dp) || !answers_equal(bf, ma) ||
            !verify_properties(s, ma, true, err)) {
            std::cerr << "FAIL [sentinel_collision #" << idx << "]: mismatch or invalid property ("
                      << err << ")\n";
            ++failures;
        }
    }

    std::cout << "[PASS] Manacher sentinel/byte-collision suite: " << inputs.size()
              << " cases x 4 algorithms, failures=" << failures << "\n";
    return failures == 0 ? 0 : 1;
}

int test_exhaustive_binary() {
    std::uint64_t total_strings = 0;
    int failures = 0;

    for (int len = 0; len <= 12; ++len) {
        const std::uint32_t limit = 1U << len;
        for (std::uint32_t mask = 0; mask < limit; ++mask) {
            std::string s(static_cast<std::size_t>(len), 'a');
            for (int bit = 0; bit < len; ++bit) {
                if ((mask >> bit) & 1U) {
                    s[static_cast<std::size_t>(bit)] = 'b';
                }
            }
            ++total_strings;

            const Answer bf = brute_force(s);
            const Answer ce = center_expansion(s);
            const Answer dp = dynamic_programming(s);
            const Answer ma = manacher(s);

            if (!answers_equal(bf, ce) || !answers_equal(bf, dp) || !answers_equal(bf, ma)) {
                std::cerr << "FAIL [exhaustive len=" << len << "] s='" << s << "'\n";
                ++failures;
                break;
            }
            std::string err;
            if (!verify_properties(s, ma, false, err)) {
                std::cerr << "FAIL [exhaustive property] s='" << s << "': " << err << "\n";
                ++failures;
                break;
            }
        }
    }

    std::cout << "[PASS] Exhaustive binary suite (n=0..12): " << total_strings
              << " strings x 4 algorithms, failures=" << failures << "\n";
    return failures == 0 ? 0 : 1;
}

std::string random_string(std::mt19937& rng, int len, const std::string& alphabet) {
    std::uniform_int_distribution<std::size_t> dist(0, alphabet.size() - 1);
    std::string s;
    s.reserve(static_cast<std::size_t>(len));
    for (int i = 0; i < len; ++i) {
        s.push_back(alphabet[dist(rng)]);
    }
    return s;
}

int test_seeded_random() {
    std::mt19937 rng(20261210U);
    const std::vector<std::pair<std::string, int>> alphabets = {
        {"ab", 350},
        {"abc", 250},
        {"abcdefghijklmnopqrstuvwxyz", 250},
        {"AaBbCc0123 #$^!.,\"", 250}
    };

    int total = 0;
    int failures = 0;

    // 1) Uniform random across alphabets (length 0..120, brute-force oracle)
    for (const auto& cfg : alphabets) {
        std::uniform_int_distribution<int> len_dist(0, 120);
        for (int i = 0; i < cfg.second; ++i) {
            const int len = len_dist(rng);
            const std::string s = random_string(rng, len, cfg.first);
            ++total;

            const Answer bf = brute_force(s);
            const Answer ce = center_expansion(s);
            const Answer dp = dynamic_programming(s);
            const Answer ma = manacher(s);

            if (!answers_equal(bf, ce) || !answers_equal(bf, dp) || !answers_equal(bf, ma)) {
                std::cerr << "FAIL [random small] len=" << len << "\n";
                ++failures;
                break;
            }
            std::string err;
            if (!verify_properties(s, ma, true, err)) {
                std::cerr << "FAIL [random property] " << err << "\n";
                ++failures;
                break;
            }
        }
    }

    // 2) Structured randomized families (length 1..120): repetitive runs, alternating,
    //    palindrome-heavy concatenations, and multi-tie constructions
    std::uniform_int_distribution<int> len120(1, 120);
    std::uniform_int_distribution<int> char_az('a', 'z');
    std::uniform_int_distribution<int> coin(0, 9);
    for (int i = 0; i < 200; ++i) {
        const int mode = i % 4;
        const int len = len120(rng);
        std::string s;
        if (mode == 0) {
            // Repetitive runs with occasional mutations
            char base = static_cast<char>(char_az(rng));
            for (int k = 0; k < len; ++k) {
                s.push_back(coin(rng) == 0 ? static_cast<char>(char_az(rng)) : base);
            }
        } else if (mode == 1) {
            // Alternating abab... with occasional mutations
            char c0 = static_cast<char>(char_az(rng));
            char c1 = static_cast<char>(char_az(rng));
            for (int k = 0; k < len; ++k) {
                char c = (k % 2 == 0) ? c0 : c1;
                s.push_back(coin(rng) == 0 ? static_cast<char>(char_az(rng)) : c);
            }
        } else if (mode == 2) {
            // Palindrome-heavy: mirror halves stitched together
            while (static_cast<int>(s.size()) < len) {
                int half = 2 + (rng() % 8);
                std::string chunk = random_string(rng, half, "abcde");
                std::string rev(chunk.rbegin(), chunk.rend());
                s += chunk + rev;
            }
            s.resize(static_cast<std::size_t>(len));
        } else {
            // Multi-tie: repeated disjoint palindromes separated by delimiters
            std::string p = random_string(rng, 4, "abcd");
            std::string pal = p + std::string(p.rbegin(), p.rend());
            for (int rep = 0; rep < 3; ++rep) {
                s += pal;
                s.push_back(static_cast<char>('x' + rep));
            }
        }
        ++total;

        const Answer bf = brute_force(s);
        const Answer ce = center_expansion(s);
        const Answer dp = dynamic_programming(s);
        const Answer ma = manacher(s);
        std::string err;
        if (!answers_equal(bf, ce) || !answers_equal(bf, dp) || !answers_equal(bf, ma) ||
            !verify_properties(s, ma, true, err)) {
            std::cerr << "FAIL [random structured mode=" << mode << "] " << err << "\n";
            ++failures;
            break;
        }
    }

    // 3) Larger lengths (121..1000) comparing Center Expansion, DP, and Manacher
    const std::vector<std::string> large_alphabets = {"ab", "abcd", "abcdefghijklmnopqrstuvwxyz", "Aa01 !#"};
    std::uniform_int_distribution<int> large_len_dist(121, 1000);
    for (int i = 0; i < 80; ++i) {
        const int len = large_len_dist(rng);
        const std::string& alpha = large_alphabets[static_cast<std::size_t>(i) % large_alphabets.size()];
        const std::string s = random_string(rng, len, alpha);
        ++total;

        const Answer ce = center_expansion(s);
        const Answer dp = dynamic_programming(s);
        const Answer ma = manacher(s);

        std::string err;
        if (!answers_equal(ce, dp) || !answers_equal(ce, ma) ||
            !verify_properties(s, ma, false, err)) {
            std::cerr << "FAIL [random large] len=" << len << " (" << err << ")\n";
            ++failures;
            break;
        }
    }

    std::cout << (failures == 0 ? "[PASS] " : "[FAIL] ")
              << "Seeded randomized suite (seed=20261210): " << total
              << " strings verified, failures=" << failures << "\n";
    return failures == 0 ? 0 : 1;
}

int test_op_counts() {
    int failures = 0;

    // Empty string should yield zero counts
    {
        OpCounts bf, ce, dp, ma;
        brute_force_counted("", bf);
        center_expansion_counted("", ce);
        dynamic_programming_counted("", dp);
        manacher_counted("", ma);
        if (bf.substrings_examined != 0 || ce.centers_visited != 0 ||
            dp.valid_cells_computed != 0 || ma.centers_processed != 0) {
            std::cerr << "FAIL [op_counts] Non-zero op counts for empty string\n";
            ++failures;
        }
    }

    // "aaaaa" (n = 5) exact theoretical structural counts
    {
        const std::string s = "aaaaa";
        const std::uint64_t n = s.size();
        OpCounts bf, ce, dp, ma;
        brute_force_counted(s, bf);
        center_expansion_counted(s, ce);
        dynamic_programming_counted(s, dp);
        manacher_counted(s, ma);

        if (bf.substrings_examined != n * (n + 1) / 2) {
            std::cerr << "FAIL [op_counts] Brute force substrings_examined="
                      << bf.substrings_examined << "\n";
            ++failures;
        }
        if (ce.centers_visited != 2 * n - 1) {
            std::cerr << "FAIL [op_counts] Center expansion centers_visited="
                      << ce.centers_visited << "\n";
            ++failures;
        }
        if (dp.valid_cells_computed != n * (n + 1) / 2) {
            std::cerr << "FAIL [op_counts] DP valid_cells_computed="
                      << dp.valid_cells_computed << "\n";
            ++failures;
        }
        if (ma.centers_processed != 2 * n - 1) {
            std::cerr << "FAIL [op_counts] Manacher centers_processed="
                      << ma.centers_processed << "\n";
            ++failures;
        }
    }

    std::cout << (failures == 0 ? "[PASS] " : "[FAIL] ")
              << "Operation-count instrumentation sanity checks, failures="
              << failures << "\n";
    return failures == 0 ? 0 : 1;
}

} // namespace

int main() {
    int status = 0;
    status |= test_deterministic_csv();
    status |= test_manacher_sentinel_and_byte_collisions();
    status |= test_exhaustive_binary();
    status |= test_seeded_random();
    status |= test_op_counts();

    if (status == 0) {
        std::cout << "ALL TESTS PASSED\n";
    } else {
        std::cout << "SOME TESTS FAILED\n";
    }
    return status;
}
