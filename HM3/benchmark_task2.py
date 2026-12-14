import subprocess
import re
import csv
import os
import statistics
from pathlib import Path


# =========================
# Configuration
# =========================

MACHINE = "MacBook Air M4, macOS 26.5.2, ARM64"

PROCESSES = [1, 4, 9, 16]
INPUT = [500, 1000, 1500, 2000]

PROGRAM = "./build/task2"

ATTEMPTS = 10
CSV_FILE = "cannon_benchmark.csv"


# =========================
# Run one experiment
# =========================

def run_once(processes, matrix_size):
    command = [
        "mpiexec",
        "--oversubscribe",
        "-n", str(processes),
        PROGRAM,
        str(matrix_size)
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=600
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"MPI execution failed.\n"
            f"Processes: {processes}\n"
            f"Matrix size: {matrix_size}\n"
            f"Error:\n{result.stderr}\n"
            f"Output:\n{result.stdout}"
        )

    match = re.search(
        r"Parallel time:\s*([0-9]+(?:\.[0-9]+)?)",
        result.stdout
    )

    if not match:
        raise ValueError(
            "Could not find 'Parallel time' in program output:\n"
            + result.stdout
        )

    return float(match.group(1))


# =========================
# Statistics
# =========================

def get_statistics(times):
    return {
        "min": min(times),
        "max": max(times),
        "avg": statistics.mean(times),
        "median": statistics.median(times)
    }


# =========================
# Main benchmark
# =========================

def main():
    if not Path(PROGRAM).exists():
        raise FileNotFoundError(
            f"Executable not found: {PROGRAM}\n"
            "Check the PROGRAM variable."
        )

    results = []

    print("=" * 75)
    print("CANNON ALGORITHM BENCHMARK")
    print("=" * 75)
    print(f"Machine:       {MACHINE}")
    print(f"Processes:     {PROCESSES}")
    print(f"Matrix sizes:  {INPUT}")
    print(f"Attempts:      {ATTEMPTS}")
    print("=" * 75)

    for matrix_size in INPUT:
        print(f"\nMatrix size: {matrix_size} x {matrix_size}")

        # Run with one process to obtain the baseline.
        baseline_times = []

        print("\nRunning with 1 process...")

        for attempt in range(ATTEMPTS):
            elapsed = run_once(1, matrix_size)
            baseline_times.append(elapsed)

            print(
                f"  Attempt {attempt + 1}/{ATTEMPTS}: "
                f"{elapsed:.6f} sec"
            )

        baseline_stats = get_statistics(baseline_times)
        baseline_time = baseline_stats["avg"]

        print(f"  Average baseline time: {baseline_time:.6f} sec")

        # Run with other process counts.
        for processes in PROCESSES:
            if processes == 1:
                parallel_stats = baseline_stats
                speedup = 1.0
                efficiency = 1.0

            else:
                parallel_times = []

                print(f"\nRunning with {processes} processes...")

                for attempt in range(ATTEMPTS):
                    elapsed = run_once(processes, matrix_size)
                    parallel_times.append(elapsed)

                    print(
                        f"  Attempt {attempt + 1}/{ATTEMPTS}: "
                        f"{elapsed:.6f} sec"
                    )

                parallel_stats = get_statistics(parallel_times)

                speedup = baseline_time / parallel_stats["avg"]
                efficiency = speedup / processes

            row = {
                "machine": MACHINE,
                "algorithm": "Cannon",
                "processes": processes,
                "matrix_size": matrix_size,
                "attempts": ATTEMPTS,
                "parallel_min": parallel_stats["min"],
                "parallel_max": parallel_stats["max"],
                "parallel_avg": parallel_stats["avg"],
                "parallel_median": parallel_stats["median"],
                "speedup": speedup,
                "efficiency": efficiency
            }

            results.append(row)

            print(
                f"\n  Result for {processes} processes:\n"
                f"    Average time: {parallel_stats['avg']:.6f} sec\n"
                f"    Speedup:      {speedup:.4f}\n"
                f"    Efficiency:   {efficiency:.4f}"
            )

    # =========================
    # Save CSV
    # =========================

    fieldnames = [
        "machine",
        "algorithm",
        "processes",
        "matrix_size",
        "attempts",
        "parallel_min",
        "parallel_max",
        "parallel_avg",
        "parallel_median",
        "speedup",
        "efficiency"
    ]

    with open(CSV_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print("\n" + "=" * 75)
    print("BENCHMARK COMPLETED")
    print(f"Results saved to: {CSV_FILE}")
    print("=" * 75)

    # =========================
    # Final summary
    # =========================

    print(
        f"\n{'Matrix':>10} "
        f"{'Processes':>10} "
        f"{'Time (sec)':>14} "
        f"{'Speedup':>12} "
        f"{'Efficiency':>12}"
    )

    print("-" * 65)

    for row in results:
        print(
            f"{row['matrix_size']:>10} "
            f"{row['processes']:>10} "
            f"{row['parallel_avg']:>14.6f} "
            f"{row['speedup']:>12.4f} "
            f"{row['efficiency']:>12.4f}"
        )


if __name__ == "__main__":
    main()