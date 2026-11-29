#include <iostream>
#include <cstdlib>
#include <vector>
#include <cmath>
#include <chrono>
#include <omp.h>

int main(int argc, char* argv[]) {
    if (argc < 6) {
        std::cout << "Using: ./task3 <thread count> <size of grid> <block size> <c> <eps>\n";
        return 1;
    }

    int thread_count = strtol(argv[1], NULL, 10);
    int n = strtol(argv[2], NULL, 10);
    int block_size = strtol(argv[3], NULL, 10);
    double c = strtod(argv[4], nullptr);
    double eps = strtod(argv[5], nullptr);

    double h = 1.0 / (n - 1);
    double h2 = h * h;

    std::vector<double> v(n * n, c);
    std::vector<double> f(n * n, 0.0);

    double max_diff = __INT_MAX__;

    auto start = std::chrono::high_resolution_clock::now();
#pragma omp parallel for num_threads(thread_count) schedule(static)
    for (int i = 1; i < n - 1; i++) {
        for (int j = 1; j < n - 1; j++) {
            double x = i * h;
            double y = j * h;
            f[i * n + j] = -2.0 * M_PI * M_PI * sin(M_PI * x) * sin(M_PI * y);
        }
    }

    int blocks = (n - 2 + block_size - 1) / block_size;
    int waves = 2 * blocks - 1;
    int iterations = 0;

    while (max_diff > eps) {
        iterations++;
        max_diff = 0;
        for (int wave = 0; wave < waves; wave++) {
            int start_block_i = std::max(0, wave - blocks + 1);
            int end_block_i = std::min(wave, blocks - 1);
#pragma omp parallel for num_threads(thread_count) reduction(max:max_diff) schedule(static)
            for (int block_i = start_block_i; block_i <= end_block_i; block_i++) {
                int block_j = wave - block_i;

                int start_i = 1 + block_i * block_size;
                int start_j = 1 + block_j * block_size;

                int end_i = std::min(start_i + block_size, n - 1);
                int end_j = std::min(start_j + block_size, n - 1);
                for (int i = start_i; i < end_i; i++) {
                    for (int j = start_j; j < end_j; j++) {
                        int idx = i * n + j;
                        double old_value = v[idx];
                        double new_value = (v[idx - n] + v[idx + n] + v[idx - 1] + v[idx + 1] - h2 * f[idx]) / 4.0;
                        v[idx] = new_value;
                        double diff = std::abs(new_value - old_value);
                        max_diff = std::max(max_diff, diff);
                    }
                }
            }
        }
    }

    if (iterations < 2) {
        std::cout << "Use a smaller epsilon value" << std::endl;
        return 0;
    }

    auto end = std::chrono::high_resolution_clock::now();
    double max_error = 0.0;
    for (int i = 1; i < n; i++) {
        for (int j = 1; j < n; j++) {
            double x = i * h;
            double y = j * h;
            double exact = c + sin(M_PI * x) * sin(M_PI * y);
            double error = std::abs(v[i * n + j] - exact);
            max_error = std::max(max_error, error);
        }
    }
    /*
    std::cout << "Max error: " << max_error << std::endl;
    std::cout << "Iterations: " << iterations << std::endl;
    std::cout << "Center temperature: " << v[(n / 2) * n + (n / 2)] << std::endl;
    */
    double elapsed = std::chrono::duration<double>(end - start).count();
    std::cout << elapsed << std::endl;
}