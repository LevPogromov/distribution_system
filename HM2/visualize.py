import matplotlib.pyplot as plt


def read_points(filename):
    with open(filename, "r") as file:
        lines = file.readlines()

    points = []

    # Ищем строку, содержащую количество точек
    try:
        n = int(lines[0].strip())
    except:
        pass
    
    try:
        n = int(lines[1].strip())
    except:
        pass

    for line in lines[2:2 + n]:
        x, y = map(float, line.split())
        points.append((x, y))

    return points


input_points = read_points("inputs/points_10000000.txt")
hull_points = read_points("output.txt")

x = [p[0] for p in input_points]
y = [p[1] for p in input_points]

hx = [p[0] for p in hull_points]
hy = [p[1] for p in hull_points]

if hull_points:
    hx.append(hx[0])
    hy.append(hy[0])

plt.figure(figsize=(10, 8))

plt.scatter(x, y, color="blue", s=10, label="Исходные точки", zorder=2)

plt.plot(hx, hy, color="red", linewidth=2,
         label="Выпуклая оболочка", zorder=3)

plt.scatter(hx[:-1], hy[:-1], color="red", s=40, zorder=4)

plt.title("Построение выпуклой оболочки")
plt.xlabel("X")
plt.ylabel("Y")

plt.grid(True)
plt.axis("equal")
plt.legend()

plt.show()