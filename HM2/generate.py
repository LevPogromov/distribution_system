import random

n = int(input("Количество точек: "))

with open("input.txt", "w") as f:
    f.write(f"{n}\n")

    for _ in range(n):
        x = random.uniform(0.0, 100.0)
        y = random.uniform(0.0, 100.0)
        f.write(f"{x:.6f} {y:.6f}\n")

print("Точки записаны в points.txt")