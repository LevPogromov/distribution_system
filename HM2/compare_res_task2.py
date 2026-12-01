
import os
import pandas as pd
import matplotlib.pyplot as plt


# ==========================================
# Configuration
# ==========================================

ROOT_DIR = "."

EXPERIMENT_DIRS = [
    "outputs_task2",
    "outputs_task2_recur",
    "outputs_task2_openmp",
    "outputs_task2_openmp_recur"
]

CSV_FILENAME = "results.csv"
OUTPUT_DIR = "comparison"

TIME_COLUMN = "median_time"

LABELS = {
    "outputs_task2": "Sequential",
    "outputs_task2_recur": "Sequential recursive",
    "outputs_task2_openmp": "OpenMP",
    "outputs_task2_openmp_recur": "OpenMP recursive"
}


# ==========================================
# Load results
# ==========================================

def load_results():

    dataframes = []

    for experiment in EXPERIMENT_DIRS:

        file = os.path.join(
            ROOT_DIR,
            experiment,
            CSV_FILENAME
        )

        if not os.path.exists(file):
            print(f"File not found: {file}")
            continue

        df = pd.read_csv(file)

        required_columns = {
            "N",
            "threads",
            TIME_COLUMN
        }

        missing = required_columns - set(df.columns)

        if missing:
            print(f"Skipping {file}: missing columns {missing}")
            continue

        df["experiment"] = experiment
        dataframes.append(df)

        print(f"Loaded: {file}")

    if not dataframes:
        raise RuntimeError("No valid CSV files found")

    return pd.concat(dataframes, ignore_index=True)


# ==========================================
# Prepare data
# ==========================================

def prepare_data(df):

    df = (
        df.groupby(
            ["experiment", "N", "threads"],
            as_index=False
        )[TIME_COLUMN]
        .median()
    )

    # Baseline: one-thread execution of each implementation
    baseline = (
        df[df["threads"] == 1][
            ["experiment", "N", TIME_COLUMN]
        ]
        .rename(columns={TIME_COLUMN: "baseline_time"})
    )

    df = df.merge(
        baseline,
        on=["experiment", "N"],
        how="left"
    )

    df["speedup"] = (
        df["baseline_time"] / df[TIME_COLUMN]
    )

    df["efficiency"] = (
        df["speedup"] / df["threads"] * 100
    )

    return df


# ==========================================
# Common X axis formatting
# ==========================================

def format_x_axis(df):

    all_n = sorted(df["N"].unique())

    plt.xticks(
        all_n,
        [f"{n:,}".replace(",", " ") for n in all_n],
        rotation=45,
        ha="right",
        fontsize=10
    )

    plt.xlabel(
        "Number of points",
        fontsize=13,
        labelpad=12
    )

    plt.grid(
        True,
        alpha=0.35
    )


def save_plot(filename):

    plt.tight_layout()
    plt.subplots_adjust(bottom=0.22)

    plt.savefig(
        os.path.join(OUTPUT_DIR, filename),
        dpi=200,
        bbox_inches="tight"
    )

    plt.close()


# ==========================================
# 1. Execution time
# ==========================================

def plot_execution_time(df):

    plt.figure(figsize=(14, 8))

    for experiment in EXPERIMENT_DIRS:

        subset = df[
            df["experiment"] == experiment
        ]

        if subset.empty:
            continue

        for threads in sorted(subset["threads"].unique()):

            # Sequential implementations use only one thread
            if "openmp" not in experiment and threads != 1:
                continue

            data = subset[
                subset["threads"] == threads
            ].sort_values("N")

            if data.empty:
                continue

            if "openmp" in experiment:
                label = (
                    f"{LABELS[experiment]} "
                    f"({threads} threads)"
                )
            else:
                label = LABELS[experiment]

            plt.plot(
                data["N"],
                data[TIME_COLUMN],
                marker="o",
                linewidth=2,
                markersize=7,
                label=label
            )

    plt.ylabel("Execution time (seconds)", fontsize=13)

    plt.title(
        "Execution Time Comparison",
        fontsize=16
    )

    format_x_axis(df)

    plt.legend(
        loc="upper left",
        bbox_to_anchor=(1.02, 1),
        fontsize=10
    )

    plt.tight_layout()

    save_plot("execution_time_comparison.png")


# ==========================================
# 2. Speedup
# ==========================================

def plot_speedup(df):

    plt.figure(figsize=(14, 8))

    for experiment in EXPERIMENT_DIRS:

        if "openmp" not in experiment:
            continue

        subset = df[
            df["experiment"] == experiment
        ]

        if subset.empty:
            continue

        for threads in sorted(subset["threads"].unique()):

            if threads == 1:
                continue

            data = subset[
                subset["threads"] == threads
            ].sort_values("N")

            if data.empty:
                continue

            label = (
                f"{LABELS[experiment]} "
                f"({threads} threads)"
            )

            plt.plot(
                data["N"],
                data["speedup"],
                marker="o",
                linewidth=2,
                markersize=7,
                label=label
            )

    plt.ylabel("Speedup", fontsize=13)

    plt.title(
        "Speedup Comparison",
        fontsize=16
    )

    format_x_axis(df)

    plt.legend(
        loc="upper left",
        bbox_to_anchor=(1.02, 1),
        fontsize=10
    )

    save_plot("speedup_comparison.png")


# ==========================================
# 3. Parallel efficiency
# ==========================================

def plot_efficiency(df):

    plt.figure(figsize=(14, 8))

    for experiment in EXPERIMENT_DIRS:

        if "openmp" not in experiment:
            continue

        subset = df[
            df["experiment"] == experiment
        ]

        if subset.empty:
            continue

        for threads in sorted(subset["threads"].unique()):

            if threads == 1:
                continue

            data = subset[
                subset["threads"] == threads
            ].sort_values("N")

            if data.empty:
                continue

            label = (
                f"{LABELS[experiment]} "
                f"({threads} threads)"
            )

            plt.plot(
                data["N"],
                data["efficiency"],
                marker="o",
                linewidth=2,
                markersize=7,
                label=label
            )

    plt.axhline(
        y=100,
        linestyle="--",
        linewidth=1.5,
        label="Ideal efficiency"
    )

    plt.ylabel("Parallel efficiency (%)", fontsize=13)

    plt.title(
        "Parallel Efficiency Comparison",
        fontsize=16
    )

    format_x_axis(df)

    plt.legend(
        loc="upper left",
        bbox_to_anchor=(1.02, 1),
        fontsize=10
    )

    save_plot("efficiency_comparison.png")


# ==========================================
# Main
# ==========================================

def main():

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    df = load_results()

    df = prepare_data(df)

    df.to_csv(
        os.path.join(OUTPUT_DIR, "combined_results.csv"),
        index=False
    )

    plot_execution_time(df)
    plot_speedup(df)
    plot_efficiency(df)

    print("\nBenchmark comparison completed.")
    print(f"Results saved in: {OUTPUT_DIR}/")


if __name__ == "__main__":
    main()
