#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${ROOT_DIR}"

REPEATS="${1:-9}"
WARMUPS="${2:-2}"

mkdir -p build results results/figures

echo "[run_benchmarks] Building release benchmark binary (-O2)..."
make benchmark

echo "[run_benchmarks] Running timed benchmarks & operation-count pass (repeats=${REPEATS}, warmups=${WARMUPS})..."
./build/benchmark --repeats "${REPEATS}" --warmups "${WARMUPS}" --out-dir results

echo "[run_benchmarks] Running isolated subprocess RSS probes and DP boundary probe..."
DP_PROBE_OUT="$(./build/benchmark --dp-probe 4000 8000 12000 16000 20000 24000 32000)"

MEM_ROWS=""
for spec in \
  "baseline random 4000" \
  "center_expansion random 4000" \
  "dynamic_programming random 4000" \
  "manacher random 4000" \
  "baseline random 8000" \
  "dynamic_programming random 8000" \
  "manacher random 8000" \
  "baseline random 16000" \
  "center_expansion random 16000" \
  "dynamic_programming random 16000" \
  "manacher random 16000" \
  "baseline random 32000" \
  "center_expansion random 32000" \
  "manacher random 32000" \
  "dynamic_programming random 32000"
do
  read -r algo fam sz <<< "${spec}"
  row="$(./build/benchmark --memory-probe "${algo}" "${fam}" "${sz}")"
  MEM_ROWS="${MEM_ROWS}${row}"$'\n'
done

echo "[run_benchmarks] Writing results/environment.json..."
DP_PROBE_OUT="${DP_PROBE_OUT}" MEM_ROWS="${MEM_ROWS}" REPEATS="${REPEATS}" WARMUPS="${WARMUPS}" python3 - <<'PY'
import json
import os
import platform
import subprocess
from datetime import datetime, timezone

def cmd_out(cmd):
    try:
        return subprocess.check_output(cmd, stderr=subprocess.STDOUT, text=True).strip()
    except Exception:
        return "unknown"

dp_probe = []
for line in os.environ["DP_PROBE_OUT"].strip().splitlines()[1:]:
    n, fam, ms, rss_mb, ans_len = line.split(",")
    dp_probe.append({
        "size": int(n),
        "family": fam,
        "elapsed_ms": float(ms),
        "cumulative_process_max_rss_mb": float(rss_mb),
        "answer_length": int(ans_len),
    })

mem_probes = []
for line in os.environ["MEM_ROWS"].strip().splitlines():
    if not line.strip():
        continue
    algo, fam, sz, rss_bytes = line.split(",")
    mem_probes.append({
        "algorithm": algo,
        "family": fam,
        "size": int(sz),
        "isolated_max_rss_bytes": int(rss_bytes),
        "isolated_max_rss_mib": round(int(rss_bytes) / (1024.0 * 1024.0), 4),
    })

env_data = {
    "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "host": {
        "os": platform.system(),
        "os_version": cmd_out(["sw_vers", "-productVersion"]),
        "os_build": cmd_out(["sw_vers", "-buildVersion"]),
        "machine": platform.machine(),
        "cpu_brand": cmd_out(["sysctl", "-n", "machdep.cpu.brand_string"]),
        "logical_cpus": int(cmd_out(["sysctl", "-n", "hw.ncpu"]) or 0),
        "physical_memory_bytes": int(cmd_out(["sysctl", "-n", "hw.memsize"]) or 0),
    },
    "toolchain": {
        "compiler": "clang++",
        "compiler_version": cmd_out(["clang++", "--version"]).splitlines()[0],
        "cxx_flags": "-std=c++17 -Wall -Wextra -Wpedantic -Werror -O2",
        "python_version": platform.python_version(),
        "matplotlib_version": cmd_out(["env", "MPLCONFIGDIR=/tmp/mpl", "python3", "-c", "import matplotlib; print(matplotlib.__version__)"]),
    },
    "benchmark_config": {
        "base_seed": 20261210,
        "clock": "std::chrono::steady_clock",
        "warmups": int(os.environ["WARMUPS"]),
        "repeats": int(os.environ["REPEATS"]),
        "families": ["random", "repetitive", "alternating", "palindrome_heavy"],
        "sizes_tested": [50, 100, 250, 500, 1000, 2000, 4000, 8000, 12000, 16000, 32000],
        "algorithm_max_sizes": {
            "brute_force": 1000,
            "dynamic_programming": 16000,
            "center_expansion": 32000,
            "manacher": 32000,
        },
        "empirical_max_practical_dp_size": 16000,
    },
    "isolated_memory_probes": mem_probes,
    "dp_boundary_probe": dp_probe,
}

with open("results/environment.json", "w", encoding="utf-8") as f:
    json.dump(env_data, f, indent=2)
    f.write("\n")
PY

echo "[run_benchmarks] Generating benchmark figures..."
MPLCONFIGDIR=/tmp/mpl python3 benchmarks/plot_benchmarks.py

echo "[run_benchmarks] All benchmarks, CSVs, environment metadata, and figures completed."
