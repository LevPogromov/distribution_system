import subprocess
import statistics
import csv
import matplotlib.pyplot as plt

NO_OPT_PROGRAM = "./task3_no_opt"
SEQ_PROGRAM = "./task3"
OMP_PROGRAM = "./task3_omp"

GRID_SIZES = [50, 100, 150, 200, 250, 300]
THREADS = [2, 4, 8, 16]

BLOCK_SIZE = 10
C = 20
EPS = 0.00000001
RUNS = 5

def run_program(command):
    result = subprocess.run(command, capture_output=True, text=True, check=True)
    output = result.stdout.strip()
    return float(output)

def measure(command):
    times = []

    for _ in range(RUNS):
        elapsed = run_program(command)
        times.append(elapsed)

    return statistics.median(times)

results = []
sequential_results = []
no_opt_results = []

for n in GRID_SIZES:
    print(f"Размер сетки: {n}")
    no_opt_command = [NO_OPT_PROGRAM, str(n), str(C), str(EPS)]
    t_no_opt = measure(no_opt_command)

    no_opt_results.append({"n": n, "time": t_no_opt})
    print(f"Неоптимизированная версия: {t_no_opt:.6f} с")

    seq_command = [SEQ_PROGRAM, str(n), str(C), str(EPS)]
    t1 = measure(seq_command)

    sequential_results.append({"n": n, "time": t1})
    print(f"Оптимизированная последовательная версия: {t1:.6f} с")

    for p in THREADS:
        omp_command = [OMP_PROGRAM, str(p), str(n), str(BLOCK_SIZE), str(C), str(EPS)]
        tp = measure(omp_command)
        speedup = t1 / tp
        efficiency = speedup / p * 100
        results.append({"n": n, "threads": p, "time": tp, "speedup": speedup, "efficiency": efficiency, "sequential_time": t1})

        print(f"  Потоков: {p:2d} | " f"Время: {tp:.6f} с | " f"Ускорение: {speedup:.3f} | " f"Эффективность: {efficiency:.2f}%")

    print()

with open("results.csv", "w", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=["n", "threads", "time", "speedup", "efficiency", "sequential_time"])
    writer.writeheader()
    writer.writerows(results)

plt.figure(figsize=(10, 6))
for n in GRID_SIZES:
    data = [r for r in results if r["n"] == n]
    plt.plot([r["threads"] for r in data], [r["time"] for r in data], marker="o", label=f"n = {n}")

plt.xlabel("Количество потоков")
plt.ylabel("Время выполнения, с")
plt.title("Зависимость времени выполнения от количества потоков")
plt.xticks(THREADS)
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.savefig("execution_time.png", dpi=300)

plt.figure(figsize=(10, 6))
for n in GRID_SIZES:
    data = [r for r in results if r["n"] == n]
    plt.plot([r["threads"] for r in data], [r["speedup"] for r in data], marker="o", label=f"n = {n}")

plt.plot(THREADS, THREADS, linestyle="--", label="Идеальное ускорение")

plt.xlabel("Количество потоков")
plt.ylabel("Ускорение")
plt.title("Зависимость ускорения от количества потоков")
plt.xticks(THREADS)
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.savefig("speedup.png", dpi=300)

plt.figure(figsize=(10, 6))
for n in GRID_SIZES:
    data = [r for r in results if r["n"] == n]
    plt.plot([r["threads"] for r in data], [r["efficiency"] for r in data], marker="o", label=f"n = {n}")

plt.xlabel("Количество потоков")
plt.ylabel("Эффективность, %")
plt.title("Зависимость эффективности от количества потоков")
plt.xticks(THREADS)
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.savefig("efficiency.png", dpi=300)

plt.figure(figsize=(12, 7))

plt.plot([r["n"] for r in no_opt_results], [r["time"] for r in no_opt_results], marker="o", linewidth=2, label="Неоптимизированная последовательная")
plt.plot([r["n"] for r in sequential_results], [r["time"] for r in sequential_results], marker="s", linewidth=2, label="Оптимизированная последовательная")

for p in THREADS:
    data = [r for r in results if r["threads"] == p]
    plt.plot( [r["n"] for r in data], [r["time"] for r in data], marker="o", label=f"OpenMP ({p} потоков)")

plt.xlabel("Размер сетки")
plt.ylabel("Время выполнения, с")
plt.title("Сравнение производительности различных реализаций")
plt.xticks(GRID_SIZES)
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.savefig("comparison.png", dpi=300)
plt.show()