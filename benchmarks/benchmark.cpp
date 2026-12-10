#include "palindrome_algorithms.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <random>
#include <sstream>
#include <stdexcept>
#include <string>
#include <sys/resource.h>
#include <vector>

namespace {

enum class Family {
    Random = 0,
    Repetitive = 1,
    Alternating = 2,
    PalindromeHeavy = 3
};

enum class Algo {
    BruteForce = 0,
    CenterExpansion = 1,
    DynamicProgramming = 2,
    Manacher = 3
};

struct FamilyInfo {
    Family id;
    const char* name;
    const char* label;
    std::uint32_t seed_offset;
};

constexpr FamilyInfo kFamilies[] = {
    {Family::Random, "random", "Family A: Random (a-z)", 101U},
    {Family::Repetitive, "repetitive", "Family B: Repetitive (aaaa...)", 202U},
    {Family::Alternating, "alternating", "Family C: Alternating (abab...)", 303U},
    {Family::PalindromeHeavy, "palindrome_heavy", "Family D: Palindrome-Heavy", 404U},
};

struct AlgoInfo {
    Algo id;
    const char* name;
    const char* display_name;
    const char* theoretical_time;
    const char* theoretical_space;
};

constexpr AlgoInfo kAlgos[] = {
    {Algo::BruteForce, "brute_force", "Brute Force", "O(n^3)", "O(1)"},
    {Algo::CenterExpansion, "center_expansion", "Center Expansion", "O(n^2)", "O(1)"},
    {Algo::DynamicProgramming, "dynamic_programming", "Dynamic Programming", "O(n^2)", "O(n^2)"},
    {Algo::Manacher, "manacher", "Manacher", "O(n)", "O(n)"},
};

constexpr std::uint32_t kBaseSeed = 20261210U;

volatile std::uint64_t g_dce_sink = 0;

std::uint64_t fnv1a_64(const std::string& s) {
    std::uint64_t h = 14695981039346656037ULL;
    for (unsigned char c : s) {
        h ^= static_cast<std::uint64_t>(c);
        h *= 1099511628211ULL;
    }
    return h;
}

std::string hex64(std::uint64_t v) {
    std::ostringstream oss;
    oss << std::hex << std::setw(16) << std::setfill('0') << v;
    return oss.str();
}

std::string make_mirrored_palindrome(std::mt19937& rng, int len) {
    if (len <= 0) {
        return "";
    }
    std::uniform_int_distribution<int> dist(0, 25);
    std::string out(static_cast<std::size_t>(len), 'a');
    const int half = len / 2;
    for (int i = 0; i < half; ++i) {
        const char ch = static_cast<char>('a' + dist(rng));
        out[static_cast<std::size_t>(i)] = ch;
        out[static_cast<std::size_t>(len - 1 - i)] = ch;
    }
    if (len % 2 == 1) {
        out[static_cast<std::size_t>(half)] = static_cast<char>('a' + dist(rng));
    }
    return out;
}

std::string generate_input(Family family, int n) {
    if (n <= 0) {
        return "";
    }
    const std::uint32_t seed =
        kBaseSeed ^ (static_cast<std::uint32_t>(n) * 2654435761U) ^
        kFamilies[static_cast<int>(family)].seed_offset;
    std::mt19937 rng(seed);
    std::uniform_int_distribution<int> letter_dist(0, 25);

    switch (family) {
        case Family::Random: {
            std::string s(static_cast<std::size_t>(n), 'a');
            for (int i = 0; i < n; ++i) {
                s[static_cast<std::size_t>(i)] =
                    static_cast<char>('a' + letter_dist(rng));
            }
            return s;
        }
        case Family::Repetitive: {
            return std::string(static_cast<std::size_t>(n), 'a');
        }
        case Family::Alternating: {
            std::string s(static_cast<std::size_t>(n), 'a');
            for (int i = 0; i < n; ++i) {
                s[static_cast<std::size_t>(i)] = (i % 2 == 0) ? 'a' : 'b';
            }
            return s;
        }
        case Family::PalindromeHeavy: {
            // Structure: concatenated palindrome blocks + a long embedded palindrome (~n/2)
            // + concatenated palindrome blocks, separated by single non-matching bridge chars.
            std::string s;
            s.reserve(static_cast<std::size_t>(n));
            const int target_prefix = n / 4;
            const int target_long = std::max(1, n / 2);

            // Prefix blocks
            while (static_cast<int>(s.size()) < target_prefix) {
                const int rem = target_prefix - static_cast<int>(s.size());
                const int block_len = std::min(rem, 12 + (static_cast<int>(rng() % 25)));
                s += make_mirrored_palindrome(rng, block_len);
                if (static_cast<int>(s.size()) < target_prefix) {
                    s.push_back(static_cast<char>('a' + letter_dist(rng)));
                }
            }

            // Long embedded palindrome
            const int long_len = std::min(target_long, n - static_cast<int>(s.size()));
            s += make_mirrored_palindrome(rng, long_len);

            // Suffix palindrome blocks
            while (static_cast<int>(s.size()) < n) {
                const int rem = n - static_cast<int>(s.size());
                if (rem <= 2) {
                    s += make_mirrored_palindrome(rng, rem);
                    break;
                }
                const int block_len = std::min(rem - 1, 10 + (static_cast<int>(rng() % 29)));
                s += make_mirrored_palindrome(rng, block_len);
                if (static_cast<int>(s.size()) < n) {
                    s.push_back(static_cast<char>('a' + letter_dist(rng)));
                }
            }
            if (static_cast<int>(s.size()) > n) {
                s.resize(static_cast<std::size_t>(n));
            }
            return s;
        }
    }
    return "";
}

Answer run_uncounted(Algo algo, const std::string& s) {
    switch (algo) {
        case Algo::BruteForce:
            return brute_force(s);
        case Algo::CenterExpansion:
            return center_expansion(s);
        case Algo::DynamicProgramming:
            return dynamic_programming(s);
        case Algo::Manacher:
            return manacher(s);
    }
    return {-1, -1, 0};
}

Answer run_counted(Algo algo, const std::string& s, OpCounts& ops) {
    switch (algo) {
        case Algo::BruteForce:
            return brute_force_counted(s, ops);
        case Algo::CenterExpansion:
            return center_expansion_counted(s, ops);
        case Algo::DynamicProgramming:
            return dynamic_programming_counted(s, ops);
        case Algo::Manacher:
            return manacher_counted(s, ops);
    }
    return {-1, -1, 0};
}

bool is_palindrome_span(const std::string& s, const Answer& ans) {
    if (s.empty()) {
        return ans.start == -1 && ans.end == -1 && ans.length == 0;
    }
    if (ans.start < 0 || ans.end < ans.start ||
        ans.end >= static_cast<int>(s.size()) ||
        ans.length != ans.end - ans.start + 1) {
        return false;
    }
    int l = ans.start;
    int r = ans.end;
    while (l < r) {
        if (s[static_cast<std::size_t>(l)] != s[static_cast<std::size_t>(r)]) {
            return false;
        }
        ++l;
        --r;
    }
    return true;
}

bool same_answer(const Answer& a, const Answer& b) {
    return a.start == b.start && a.end == b.end && a.length == b.length;
}

bool should_run(Algo algo, int n) {
    switch (algo) {
        case Algo::BruteForce:
            return n <= 1000;
        case Algo::CenterExpansion:
            return n <= 32000;
        case Algo::DynamicProgramming:
            return n <= 16000;
        case Algo::Manacher:
            return n <= 32000;
    }
    return false;
}

struct Stats {
    int repeats = 0;
    double median_us = 0.0;
    double min_us = 0.0;
    double max_us = 0.0;
    double mean_us = 0.0;
    double stddev_us = 0.0;
};

Stats compute_stats(std::vector<double> samples) {
    Stats st;
    st.repeats = static_cast<int>(samples.size());
    if (samples.empty()) {
        return st;
    }
    std::sort(samples.begin(), samples.end());
    st.min_us = samples.front();
    st.max_us = samples.back();
    const std::size_t mid = samples.size() / 2;
    if (samples.size() % 2 == 1) {
        st.median_us = samples[mid];
    } else {
        st.median_us = 0.5 * (samples[mid - 1] + samples[mid]);
    }
    const double sum = std::accumulate(samples.begin(), samples.end(), 0.0);
    st.mean_us = sum / static_cast<double>(samples.size());
    double sq_diff = 0.0;
    for (double v : samples) {
        const double d = v - st.mean_us;
        sq_diff += d * d;
    }
    const double denom = (samples.size() > 1) ? static_cast<double>(samples.size() - 1) : 1.0;
    st.stddev_us = std::sqrt(sq_diff / denom);
    return st;
}

std::uint64_t get_max_rss_bytes() {
    struct rusage ru {};
    if (getrusage(RUSAGE_SELF, &ru) != 0) {
        return 0;
    }
#ifdef __APPLE__
    return static_cast<std::uint64_t>(ru.ru_maxrss);
#else
    return static_cast<std::uint64_t>(ru.ru_maxrss) * 1024ULL;
#endif
}

int run_memory_probe(const std::string& algo_name, const std::string& family_name, int n) {
    Family fam = Family::Random;
    bool fam_found = false;
    for (const auto& f : kFamilies) {
        if (family_name == f.name) {
            fam = f.id;
            fam_found = true;
            break;
        }
    }
    if (!fam_found) {
        std::cerr << "Unknown family: " << family_name << "\n";
        return 1;
    }

    const std::string input = generate_input(fam, n);
    if (algo_name == "baseline") {
        g_dce_sink ^= fnv1a_64(input);
        std::cout << algo_name << "," << family_name << "," << n << "," << get_max_rss_bytes() << "\n";
        return 0;
    }

    for (const auto& a : kAlgos) {
        if (algo_name == a.name) {
            const Answer ans = run_uncounted(a.id, input);
            g_dce_sink ^= static_cast<std::uint64_t>(ans.start + ans.end + ans.length);
            std::cout << algo_name << "," << family_name << "," << n << "," << get_max_rss_bytes() << "\n";
            return 0;
        }
    }
    std::cerr << "Unknown algorithm: " << algo_name << "\n";
    return 1;
}

int run_dp_probe(const std::vector<int>& sizes) {
    std::cout << "n,family,elapsed_ms,max_rss_mb,answer_len\n";
    for (int n : sizes) {
        const std::string input = generate_input(Family::Random, n);
        const auto t0 = std::chrono::steady_clock::now();
        const Answer ans = dynamic_programming(input);
        const auto t1 = std::chrono::steady_clock::now();
        g_dce_sink ^= static_cast<std::uint64_t>(ans.length);
        const double ms =
            std::chrono::duration<double, std::milli>(t1 - t0).count();
        const double rss_mb = static_cast<double>(get_max_rss_bytes()) / (1024.0 * 1024.0);
        std::cout << n << ",random," << std::fixed << std::setprecision(3) << ms
                  << "," << std::setprecision(2) << rss_mb << "," << ans.length << "\n";
    }
    return 0;
}

} // namespace

int main(int argc, char* argv[]) {
    if (argc >= 2 && std::string(argv[1]) == "--memory-probe") {
        if (argc != 5) {
            std::cerr << "Usage: " << argv[0] << " --memory-probe <algo|baseline> <family> <n>\n";
            return 1;
        }
        return run_memory_probe(argv[2], argv[3], std::stoi(argv[4]));
    }

    if (argc >= 2 && std::string(argv[1]) == "--dp-probe") {
        std::vector<int> probe_sizes = {4000, 8000, 12000, 16000, 20000, 24000};
        if (argc > 2) {
            probe_sizes.clear();
            for (int i = 2; i < argc; ++i) {
                probe_sizes.push_back(std::stoi(argv[i]));
            }
        }
        return run_dp_probe(probe_sizes);
    }

    int repeats = 9;
    int warmups = 2;
    std::string out_dir = "results";

    for (int i = 1; i < argc; ++i) {
        const std::string arg = argv[i];
        if (arg == "--repeats" && i + 1 < argc) {
            repeats = std::stoi(argv[++i]);
        } else if (arg == "--warmups" && i + 1 < argc) {
            warmups = std::stoi(argv[++i]);
        } else if (arg == "--out-dir" && i + 1 < argc) {
            out_dir = argv[++i];
        } else {
            std::cerr << "Unknown argument: " << arg << "\n";
            return 1;
        }
    }

    if (repeats < 7) {
        std::cerr << "Error: repeats must be >= 7 (got " << repeats << ")\n";
        return 1;
    }

    std::filesystem::create_directories(out_dir);

    std::ofstream raw_csv(out_dir + "/raw_benchmark_runs.csv");
    std::ofstream sum_csv(out_dir + "/benchmark_summary.csv");
    std::ofstream ops_csv(out_dir + "/operation_counts.csv");
    if (!raw_csv || !sum_csv || !ops_csv) {
        std::cerr << "Error: failed to open output CSV files in " << out_dir << "\n";
        return 1;
    }

    raw_csv << "family,size,algorithm,run_idx,elapsed_us,elapsed_ms,input_hash,answer_start,answer_end,answer_length\n";
    sum_csv << "family,size,algorithm,repeats,median_us,min_us,max_us,mean_us,stddev_us,median_ms,min_ms,max_ms,mean_ms,stddev_ms,theoretical_time,theoretical_space,answer_start,answer_end,answer_length,input_hash\n";
    ops_csv << "family,size,algorithm,substrings_examined,char_comparisons,centers_visited,successful_expansions,valid_cells_computed,inner_lookups,centers_processed,radius_comparisons,primary_op_metric_name,primary_op_count,answer_start,answer_end,answer_length\n";

    // Sizes spanning Brute Force small sizes, common comparison sizes, DP scaling boundary,
    // and extended Center Expansion & Manacher sizes.
    const std::vector<int> sizes = {50, 100, 250, 500, 1000, 2000, 4000, 8000, 12000, 16000, 32000};

    for (const auto& fam : kFamilies) {
        for (int n : sizes) {
            // Generate dataset OUTSIDE timed region
            const std::string input = generate_input(fam.id, n);
            const std::string input_hash = hex64(fnv1a_64(input));

            // 1. Cross-algorithm correctness verification OUTSIDE timed region
            bool have_ref = false;
            Answer ref_ans{};
            for (const auto& algo : kAlgos) {
                if (!should_run(algo.id, n)) {
                    continue;
                }
                const Answer ans = run_uncounted(algo.id, input);
                if (!is_palindrome_span(input, ans)) {
                    std::cerr << "VALIDATION ERROR: invalid palindrome for "
                              << algo.name << " on " << fam.name << " n=" << n << "\n";
                    return 2;
                }
                if (!have_ref) {
                    ref_ans = ans;
                    have_ref = true;
                } else if (!same_answer(ref_ans, ans)) {
                    std::cerr << "VALIDATION ERROR: mismatch between algorithms on "
                              << fam.name << " n=" << n << " (" << algo.name << ")\n";
                    return 2;
                }
            }

            // 2. Separate un-timed instrumented operation-count pass
            for (const auto& algo : kAlgos) {
                if (!should_run(algo.id, n)) {
                    continue;
                }
                OpCounts ops{};
                const Answer ans = run_counted(algo.id, input, ops);
                if (!same_answer(ref_ans, ans)) {
                    std::cerr << "VALIDATION ERROR: counted mismatch on "
                              << fam.name << " n=" << n << " (" << algo.name << ")\n";
                    return 2;
                }

                const char* primary_name = "";
                std::uint64_t primary_count = 0;
                switch (algo.id) {
                    case Algo::BruteForce:
                        primary_name = "char_comparisons";
                        primary_count = ops.char_comparisons;
                        break;
                    case Algo::CenterExpansion:
                        primary_name = "char_comparisons";
                        primary_count = ops.char_comparisons;
                        break;
                    case Algo::DynamicProgramming:
                        primary_name = "valid_cells_computed";
                        primary_count = ops.valid_cells_computed;
                        break;
                    case Algo::Manacher:
                        primary_name = "radius_comparisons";
                        primary_count = ops.radius_comparisons;
                        break;
                }

                ops_csv << fam.name << "," << n << "," << algo.name << ","
                        << ops.substrings_examined << ","
                        << ops.char_comparisons << ","
                        << ops.centers_visited << ","
                        << ops.successful_expansions << ","
                        << ops.valid_cells_computed << ","
                        << ops.inner_lookups << ","
                        << ops.centers_processed << ","
                        << ops.radius_comparisons << ","
                        << primary_name << ","
                        << primary_count << ","
                        << ans.start << "," << ans.end << "," << ans.length << "\n";
            }

            // 3. Timed runs (uncounted implementations only)
            for (const auto& algo : kAlgos) {
                if (!should_run(algo.id, n)) {
                    continue;
                }

                for (int w = 0; w < warmups; ++w) {
                    const Answer warm_ans = run_uncounted(algo.id, input);
                    g_dce_sink ^= static_cast<std::uint64_t>(warm_ans.start) ^
                                  (static_cast<std::uint64_t>(warm_ans.end) << 16U) ^
                                  (static_cast<std::uint64_t>(warm_ans.length) << 32U);
                }

                std::vector<double> samples_us;
                samples_us.reserve(static_cast<std::size_t>(repeats));

                for (int r = 1; r <= repeats; ++r) {
                    const auto t0 = std::chrono::steady_clock::now();
                    const Answer ans = run_uncounted(algo.id, input);
                    const auto t1 = std::chrono::steady_clock::now();

                    g_dce_sink ^= static_cast<std::uint64_t>(ans.start) ^
                                  (static_cast<std::uint64_t>(ans.end) << 16U) ^
                                  (static_cast<std::uint64_t>(ans.length) << 32U);

                    const double us =
                        std::chrono::duration<double, std::micro>(t1 - t0).count();
                    samples_us.push_back(us);

                    raw_csv << fam.name << "," << n << "," << algo.name << "," << r << ","
                            << std::fixed << std::setprecision(3) << us << ","
                            << std::setprecision(6) << (us / 1000.0) << ","
                            << input_hash << ","
                            << ans.start << "," << ans.end << "," << ans.length << "\n";
                }

                const Stats st = compute_stats(samples_us);
                sum_csv << fam.name << "," << n << "," << algo.name << "," << st.repeats << ","
                        << std::fixed << std::setprecision(3)
                        << st.median_us << "," << st.min_us << "," << st.max_us << ","
                        << st.mean_us << "," << st.stddev_us << ","
                        << std::setprecision(6)
                        << (st.median_us / 1000.0) << "," << (st.min_us / 1000.0) << ","
                        << (st.max_us / 1000.0) << "," << (st.mean_us / 1000.0) << ","
                        << (st.stddev_us / 1000.0) << ","
                        << algo.theoretical_time << "," << algo.theoretical_space << ","
                        << ref_ans.start << "," << ref_ans.end << "," << ref_ans.length << ","
                        << input_hash << "\n";
            }
        }
        std::cout << "[bench] Completed family: " << fam.name << std::endl;
    }

    std::cout << "[bench] Done. DCE sink=" << g_dce_sink << "\n";
    return 0;
}
