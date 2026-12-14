
import subprocess
import re
import csv
import statistics
import os
import random
import matplotlib.pyplot as plt

EXECUTABLE = "./build/task2_openmp_recur"

N_VALUES = [
    10_000,
    100_000,
    1_000_000,
    10_000_000
]

THREADS = [1, 2, 4, 8, 16]
REPEATS = 5

OUTPUT_DIR = "outputs_task2_openmp_recur"
INPUT_DIR = "inputs"

SEED = 42


def generate_points(n, filename):
    rng = random.Random(SEED + n)

    with open(filename, "w") as f:
        f.write(f"{n}\n")

        for _ in range(n):
            x = rng.uniform(-10000, 10000)
            y = rng.uniform(-10000, 10000)

            f.write(f"{x:.10f} {y:.10f}\n")


def run_program(threads, input_file):

    result = subprocess.run(
        [
            EXECUTABLE,
            str(threads),
            input_file,
            "output.txt"
        ],
        capture_output=True,
        text=True
    )

    print("Return code:", result.returncode)
    print("STDOUT:", repr(result.stdout))
    print("STDERR:", repr(result.stderr))

    if result.returncode != 0:
        raise RuntimeError("Program execution failed")

    output = result.stdout

    # Если stdout пустой, проверяем файл
    if not output.strip() and os.path.exists("output.txt"):
        with open("output.txt", "r") as f:
            output = f.read()

    match = re.search(
        r"Elapsed time\s*=\s*([\d.eE+-]+)\s*seconds",
        output
    )

    if not match:
        raise RuntimeError(
            "Execution time not found.\n"
            f"Output:\n{output}"
        )

    return float(match.group(1))


def main():

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(INPUT_DIR, exist_ok=True)

    results = []

    for n in N_VALUES:

        print("\n" + "=" * 65)
        print(f"N = {n:,}")
        print("=" * 65)

        input_file = os.path.join(
            INPUT_DIR,
            f"points_{n}.txt"
        )

        # Генерируем точки один раз для каждого N
        generate_points(n, input_file)

        for threads in THREADS:

            print(f"\nThreads = {threads}")

            times = []

            for repeat in range(REPEATS):

                elapsed = run_program(
                    threads,
                    input_file
                )

                times.append(elapsed)

                print(
                    f"Run {repeat + 1}/{REPEATS}: "
                    f"{elapsed:.6f} s"
                )

            median_time = statistics.median(times)
            mean_time = statistics.mean(times)

            row = {
                "N": n,
                "threads": threads,
                "median_time": median_time,
                "mean_time": mean_time,
                "min_time": min(times),
                "max_time": max(times)
            }

            results.append(row)

            print(
                f"Median = {median_time:.6f} s"
            )

    # =================================
    # Save CSV
    # =================================

    csv_path = os.path.join(
        OUTPUT_DIR,
        "results.csv"
    )

    with open(csv_path, "w", newline="") as f:

        writer = csv.DictWriter(
            f,
            fieldnames=results[0].keys()
        )

        writer.writeheader()
        writer.writerows(results)

    print(f"\nResults saved to {csv_path}")

    # =================================
    # Execution time
    # =================================

    plt.figure(figsize=(10, 6))

    for threads in THREADS:

        data = [
            r for r in results
            if r["threads"] == threads
        ]

        plt.loglog(
            [r["N"] for r in data],
            [r["median_time"] for r in data],
            marker="o",
            label=f"{threads} threads"
        )

    plt.xlabel("Number of points N")
    plt.ylabel("Execution time (seconds)")
    plt.title("Execution time")
    plt.grid(True, which="both")
    plt.legend()
    plt.tight_layout()

    plt.savefig(
        os.path.join(OUTPUT_DIR, "execution_time.png"),
        dpi=200
    )

    # =================================
    # Speedup
    # =================================

    for n in N_VALUES:

        data = [
            r for r in results
            if r["N"] == n
        ]

        baseline = next(
            r["median_time"]
            for r in data
            if r["threads"] == 1
        )

        speedups = []

        for threads in THREADS:

            current = next(
                r["median_time"]
                for r in data
                if r["threads"] == threads
            )

            speedups.append(baseline / current)

        plt.figure(figsize=(10, 6))

        plt.plot(
            THREADS,
            speedups,
            marker="o",
            label="Actual speedup"
        )

        plt.plot(
            THREADS,
            THREADS,
            linestyle="--",
            label="Ideal speedup"
        )

        plt.xlabel("Number of threads")
        plt.ylabel("Speedup")
        plt.title(f"Speedup, N = {n:,}")
        plt.xticks(THREADS)
        plt.grid(True)
        plt.legend()
        plt.tight_layout()

        plt.savefig(
            os.path.join(
                OUTPUT_DIR,
                f"speedup_N_{n}.png"
            ),
            dpi=200
        )

        plt.close()

        # =================================
        # Parallel efficiency
        # =================================

        efficiency = [
            speedups[i] / THREADS[i] * 100
            for i in range(len(THREADS))
        ]

        plt.figure(figsize=(10, 6))

        plt.plot(
            THREADS,
            efficiency,
            marker="o"
        )

        plt.axhline(
            y=100,
            linestyle="--",
            label="Ideal efficiency"
        )

        plt.xlabel("Number of threads")
        plt.ylabel("Parallel efficiency (%)")
        plt.title(f"Parallel efficiency, N = {n:,}")
        plt.xticks(THREADS)
        plt.grid(True)
        plt.legend()
        plt.tight_layout()

        plt.savefig(
            os.path.join(
                OUTPUT_DIR,
                f"efficiency_N_{n}.png"
            ),
            dpi=200
        )

        plt.close()

    plt.close("all")

    print("\nBenchmark completed.")


if __name__ == "__main__":
    main()
