#include <mpi.h>

#include <iostream>
#include <vector>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <algorithm>

using namespace std;

using Matrix = vector<double>;

// Последовательное умножение матриц
void multiplySerial(
    const Matrix& A,
    const Matrix& B,
    Matrix& C,
    int N
) {
    for (int i = 0; i < N; ++i) {
        for (int k = 0; k < N; ++k) {
            double a = A[i * N + k];

            for (int j = 0; j < N; ++j) {
                C[i * N + j] += a * B[k * N + j];
            }
        }
    }
}

// Локальное умножение блоков
void multiplyBlocks(
    const Matrix& A,
    const Matrix& B,
    Matrix& C,
    int blockSize
) {
    for (int i = 0; i < blockSize; ++i) {
        for (int k = 0; k < blockSize; ++k) {
            double a = A[i * blockSize + k];

            for (int j = 0; j < blockSize; ++j) {
                C[i * blockSize + j] +=
                    a * B[k * blockSize + j];
            }
        }
    }
}

// Умножение матриц алгоритмом Кэннона
void cannon(
    const Matrix& A,
    const Matrix& B,
    Matrix& C,
    int N,
    int rank,
    int size,
    double& elapsed
) {
    int q = static_cast<int>(sqrt(size));

    if (q * q != size) {
        if (rank == 0) {
            cerr << "Number of processes must be a perfect square."
                 << endl;
        }
        MPI_Abort(MPI_COMM_WORLD, 1);
    }

    // Размерность дополняется до кратной q
    int paddedN = ((N + q - 1) / q) * q;
    int blockSize = paddedN / q;
    int blockElements = blockSize * blockSize;

    // Создаём двумерную декартову решётку
    int dims[2] = {q, q};
    int periods[2] = {1, 1};

    MPI_Comm cartComm;

    MPI_Cart_create(
        MPI_COMM_WORLD,
        2,
        dims,
        periods,
        0,
        &cartComm
    );

    int cartRank;
    MPI_Comm_rank(cartComm, &cartRank);

    int coords[2];
    MPI_Cart_coords(cartComm, cartRank, 2, coords);

    int row = coords[0];
    int col = coords[1];

    // Локальные блоки
    Matrix localA(blockElements, 0.0);
    Matrix localB(blockElements, 0.0);
    Matrix localC(blockElements, 0.0);

    // Упакованные блоки для Scatter/Gather
    Matrix packedA, packedB;
    Matrix gatheredC;

    if (rank == 0) {
        packedA.resize(size * blockElements);
        packedB.resize(size * blockElements);

        // Распределение блоков по процессам
        for (int p = 0; p < size; ++p) {
            int pcoords[2];
            MPI_Cart_coords(cartComm, p, 2, pcoords);

            int startRow = pcoords[0] * blockSize;
            int startCol = pcoords[1] * blockSize;

            for (int i = 0; i < blockSize; ++i) {
                for (int j = 0; j < blockSize; ++j) {
                    int globalRow = startRow + i;
                    int globalCol = startCol + j;

                    int localIndex =
                        p * blockElements +
                        i * blockSize + j;

                    if (globalRow < N && globalCol < N) {

                        int globalIndex = globalRow * N + globalCol;

                        packedA[localIndex] = A[globalIndex];
                        packedB[localIndex] = B[globalIndex];

                    } else {

                        packedA[localIndex] = 0.0;
                        packedB[localIndex] = 0.0;

                    }
                }
            }
        }

        gatheredC.resize(size * blockElements);
    }

    MPI_Barrier(cartComm);
    double start = MPI_Wtime();

    // Распределяем блоки
    MPI_Scatter(
        packedA.data(), blockElements, MPI_DOUBLE,
        localA.data(), blockElements, MPI_DOUBLE,
        0, cartComm
    );

    MPI_Scatter(
        packedB.data(), blockElements, MPI_DOUBLE,
        localB.data(), blockElements, MPI_DOUBLE,
        0, cartComm
    );

    // Определяем соседей для циклических сдвигов
    int sourceA, destA;
    int sourceB, destB;

    // A: сдвиг влево
    MPI_Cart_shift(
        cartComm, 1, -1,
        &sourceA, &destA
    );

    // B: сдвиг вверх
    MPI_Cart_shift(
        cartComm, 0, -1,
        &sourceB, &destB
    );

    // Начальное выравнивание блоков
    for (int i = 0; i < row; ++i) {
        MPI_Sendrecv_replace(
            localA.data(), blockElements, MPI_DOUBLE,
            destA, 0,
            sourceA, 0,
            cartComm, MPI_STATUS_IGNORE
        );
    }

    for (int i = 0; i < col; ++i) {
        MPI_Sendrecv_replace(
            localB.data(), blockElements, MPI_DOUBLE,
            destB, 1,
            sourceB, 1,
            cartComm, MPI_STATUS_IGNORE
        );
    }

    // Основной цикл алгоритма Кэннона
    for (int step = 0; step < q; ++step) {

        // Локальное умножение блоков
        multiplyBlocks(
            localA, localB, localC, blockSize
        );

        // Сдвиги перед следующей итерацией
        if (step < q - 1) {
            MPI_Sendrecv_replace(
                localA.data(), blockElements, MPI_DOUBLE,
                destA, 2,
                sourceA, 2,
                cartComm, MPI_STATUS_IGNORE
            );

            MPI_Sendrecv_replace(
                localB.data(), blockElements, MPI_DOUBLE,
                destB, 3,
                sourceB, 3,
                cartComm, MPI_STATUS_IGNORE
            );
        }
    }

    // Собираем результирующие блоки
    MPI_Gather(
        localC.data(), blockElements, MPI_DOUBLE,
        gatheredC.data(), blockElements, MPI_DOUBLE,
        0, cartComm
    );

    MPI_Barrier(cartComm);
    elapsed = MPI_Wtime() - start;

    // Восстанавливаем результирующую матрицу
    if (rank == 0) {
        C.assign(N * N, 0.0);

        for (int p = 0; p < size; ++p) {
            int pcoords[2];
            MPI_Cart_coords(cartComm, p, 2, pcoords);

            int startRow = pcoords[0] * blockSize;
            int startCol = pcoords[1] * blockSize;

            for (int i = 0; i < blockSize; ++i) {
                for (int j = 0; j < blockSize; ++j) {
                    int globalRow = startRow + i;
                    int globalCol = startCol + j;

                    if (globalRow < N && globalCol < N) {
                        C[globalRow * N + globalCol] =
                            gatheredC[
                                p * blockElements +
                                i * blockSize + j
                            ];
                    }
                }
            }
        }
    }

    MPI_Comm_free(&cartComm);
}

int main(int argc, char** argv) {
    MPI_Init(&argc, &argv);

    int rank, size;

    MPI_Comm_rank(MPI_COMM_WORLD, &rank);
    MPI_Comm_size(MPI_COMM_WORLD, &size);

    if (argc < 2) {
        if (rank == 0) {
            cout << "Usage: mpirun -np P ./cannon N" << endl;
        }

        MPI_Finalize();
        return 0;
    }

    int N = atoi(argv[1]);

    if (N <= 0) {
        if (rank == 0) {
            cerr << "Matrix size must be positive." << endl;
        }

        MPI_Finalize();
        return 1;
    }

    int q = static_cast<int>(sqrt(size));

    if (q * q != size) {
        if (rank == 0) {
            cerr << "Use a square number of processes: "
                 << "1, 4, 9, 16, 25..." << endl;
        }

        MPI_Finalize();
        return 1;
    }

    Matrix A, B, C;

    if (rank == 0) {
        A.resize(N * N);
        B.resize(N * N);

        srand(42);

        for (int i = 0; i < N * N; ++i) {
            A[i] = rand() % 10;
            B[i] = rand() % 10;
        }
    }

    double parallelTime = 0.0;

    cannon(
        A, B, C, N,
        rank, size,
        parallelTime
    );

    if (rank == 0) {
        // Последовательное умножение для сравнения
        Matrix serialC(N * N, 0.0);

        // Проверка корректности
        bool correct = true;

        for (int i = 0; i < N * N; ++i) {
            if (abs(C[i] - serialC[i]) > 1e-8) {
                correct = false;
                break;
            }
        }


        cout << fixed << setprecision(6);

        cout << "\n===== Cannon Algorithm =====\n";
        cout << "Matrix size:       " << N << " x " << N << endl;
        cout << "Processes:         " << size << endl;
        cout << "Process grid:      " << q << " x " << q << endl;
        cout << "Parallel time:     " << parallelTime << " sec\n";
        cout << "Correctness:       "
             << (correct ? "OK" : "ERROR") << endl;
    }

    MPI_Finalize();
    return 0;
}
