#include "palindrome_algorithms.hpp"

#include <iostream>
#include <string>
#include <vector>

namespace {

void print_usage(const char* prog_name) {
    std::cout << "Usage: " << prog_name
              << " [--algo <brute|center|dp|manacher|all>] [--input <text>]\n"
              << "\n"
              << "Options:\n"
              << "  --algo <name>    Algorithm to run (default: all)\n"
              << "  --input <text>   Input string (if omitted, reads one line from stdin)\n"
              << "  -h, --help       Show this help message\n";
}

struct AlgoEntry {
    const char* key;
    const char* label;
    Answer (*fn)(const std::string&);
};

void print_result(const char* label, const std::string& input, const Answer& ans) {
    const std::string sub = extract_substring(input, ans);
    std::cout << "Algorithm         : " << label << "\n"
              << "Input length      : " << input.size() << "\n"
              << "Returned substring: \"" << sub << "\"\n"
              << "Start index       : " << ans.start << "\n"
              << "End index         : " << ans.end << "\n"
              << "Length            : " << ans.length << "\n";
}

} // namespace

int main(int argc, char* argv[]) {
    std::string algo = "all";
    bool has_input = false;
    std::string input;

    for (int i = 1; i < argc; ++i) {
        const std::string arg = argv[i];
        if (arg == "-h" || arg == "--help") {
            print_usage(argv[0]);
            return 0;
        }
        if (arg == "--algo") {
            if (i + 1 >= argc) {
                std::cerr << "Error: --algo requires a value.\n";
                return 1;
            }
            algo = argv[++i];
        } else if (arg == "--input") {
            if (i + 1 >= argc) {
                std::cerr << "Error: --input requires a value.\n";
                return 1;
            }
            input = argv[++i];
            has_input = true;
        } else {
            std::cerr << "Error: unknown argument '" << arg << "'.\n";
            print_usage(argv[0]);
            return 1;
        }
    }

    if (!has_input) {
        if (!std::getline(std::cin, input)) {
            // Treat immediate EOF (empty stdin) as empty string "".
            input.clear();
        }
    }

    const std::vector<AlgoEntry> algos = {
        {"brute", "Brute Force", brute_force},
        {"center", "Center Expansion", center_expansion},
        {"dp", "Dynamic Programming", dynamic_programming},
        {"manacher", "Manacher", manacher},
    };

    if (algo == "all") {
        for (std::size_t idx = 0; idx < algos.size(); ++idx) {
            if (idx > 0) {
                std::cout << "\n";
            }
            const Answer ans = algos[idx].fn(input);
            print_result(algos[idx].label, input, ans);
        }
        return 0;
    }

    for (const auto& entry : algos) {
        if (algo == entry.key) {
            const Answer ans = entry.fn(input);
            print_result(entry.label, input, ans);
            return 0;
        }
    }

    std::cerr << "Error: invalid --algo '" << algo
              << "'. Expected one of: brute, center, dp, manacher, all.\n";
    return 1;
}
