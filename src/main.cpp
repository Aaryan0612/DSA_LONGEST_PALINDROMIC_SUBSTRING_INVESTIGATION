// =============================================================
//  main.cpp - command line program
//  Usage:
//    ./build/lps --input "babad"                 (runs all 4 algorithms)
//    ./build/lps --algo manacher --input "cbbd"  (runs one)
//    echo "babad" | ./build/lps                  (reads from keyboard/stdin)
//  --algo can be: brute, center, dp, manacher, all
// =============================================================
#include "palindrome_algorithms.hpp"

#include <chrono>
#include <iomanip>
#include <iostream>
#include <string>
#include <vector>

using namespace std;

string formatOps(const string& key, const OpCounts& ops) {
    if (key == "brute") {
        return "substrings_examined=" + to_string(ops.substrings_examined) +
               ", char_comparisons=" + to_string(ops.char_comparisons);
    }
    if (key == "center") {
        return "centers_visited=" + to_string(ops.centers_visited) +
               ", char_comparisons=" + to_string(ops.char_comparisons) +
               ", successful_expansions=" + to_string(ops.successful_expansions);
    }
    if (key == "dp") {
        return "valid_cells_computed=" + to_string(ops.valid_cells_computed) +
               ", char_comparisons=" + to_string(ops.char_comparisons) +
               ", inner_lookups=" + to_string(ops.inner_lookups);
    }
    return "centers_processed=" + to_string(ops.centers_processed) +
           ", radius_comparisons=" + to_string(ops.radius_comparisons) +
           ", successful_expansions=" + to_string(ops.successful_expansions);
}

struct Algorithm {
    string key;                                      // name typed after --algo
    string name;                                     // name printed in output
    string timeComplexity;                           // theoretical time bound
    string spaceComplexity;                          // theoretical auxiliary space
    Answer (*solve)(const string&);                  // uncounted solver (timed)
    Answer (*solveCounted)(const string&, OpCounts&); // instrumented solver
};

void printResult(const Algorithm& a, const string& s, const Answer& ans,
                 double runtimeUs, const OpCounts& ops) {
    cout << "Algorithm         : " << a.name << "\n"
         << "Input length      : " << s.size() << "\n"
         << "Returned substring: \"" << extract_substring(s, ans) << "\"\n"
         << "Start index       : " << ans.start << "\n"
         << "End index         : " << ans.end << "\n"
         << "Length            : " << ans.length << "\n"
         << "Time complexity   : " << a.timeComplexity << "\n"
         << "Auxiliary space   : " << a.spaceComplexity << "\n"
         << fixed << setprecision(3)
         << "Measured runtime  : " << runtimeUs << " us (" << (runtimeUs / 1000.0) << " ms)\n"
         << "Operation counts  : " << formatOps(a.key, ops) << "\n";
}

void printUsage(const string& prog) {
    cout << "Usage: " << prog << " [--algo brute|center|dp|manacher|all] [--input text]\n"
         << "If --input is missing, one line is read from stdin.\n";
}

int main(int argc, char* argv[]) {
    string algo = "all";
    string input;
    bool hasInput = false;

    // ---- 1. read command line arguments ----
    for (int i = 1; i < argc; i++) {
        string arg = argv[i];
        if (arg == "-h" || arg == "--help") {
            printUsage(argv[0]);
            return 0;
        } else if (arg == "--algo" && i + 1 < argc) {
            algo = argv[++i];
        } else if (arg == "--input" && i + 1 < argc) {
            input = argv[++i];
            hasInput = true;
        } else {
            cerr << "Error: bad or incomplete argument '" << arg << "'.\n";
            printUsage(argv[0]);
            return 1;
        }
    }

    // ---- 2. no --input given? read one line (empty stdin = empty string) ----
    if (!hasInput && !getline(cin, input)) input = "";

    // ---- 3. run the chosen algorithm(s) ----
    vector<Algorithm> algorithms = {
        {"brute",    "Brute Force",         "O(n^3)",            "O(1)",   brute_force,         brute_force_counted},
        {"center",   "Center Expansion",    "O(n^2) worst case", "O(1)",   center_expansion,    center_expansion_counted},
        {"dp",       "Dynamic Programming", "O(n^2)",            "O(n^2)", dynamic_programming, dynamic_programming_counted},
        {"manacher", "Manacher",            "O(n)",              "O(n)",   manacher,            manacher_counted},
    };

    bool ranSomething = false;
    for (const Algorithm& a : algorithms) {
        if (algo == "all" || algo == a.key) {
            if (ranSomething) cout << "\n";
            auto t0 = chrono::steady_clock::now();
            Answer ans = a.solve(input);
            auto t1 = chrono::steady_clock::now();
            double runtimeUs = chrono::duration<double, micro>(t1 - t0).count();

            OpCounts ops;
            a.solveCounted(input, ops);

            printResult(a, input, ans, runtimeUs, ops);
            ranSomething = true;
        }
    }

    if (!ranSomething) {
        cerr << "Error: invalid --algo '" << algo
             << "'. Use: brute, center, dp, manacher, all.\n";
        return 1;
    }
    return 0;
}
