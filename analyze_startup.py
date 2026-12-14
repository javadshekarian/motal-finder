from pathlib import Path
import csv

import numpy as np
import matplotlib.pyplot as plt


FILE = Path("BASE.bin")

FRAME_SIZE = 24
SAMPLE_COUNT = 16

DISPLAY_COUNT = 240
STARTUP_COUNT = 80


def load_samples():
    raw = FILE.read_bytes()
    frame_count = len(raw) // FRAME_SIZE

    samples = np.empty(
        (frame_count, SAMPLE_COUNT),
        dtype=np.uint16
    )

    for frame_index in range(frame_count):
        offset = frame_index * FRAME_SIZE
        frame = raw[offset:offset + FRAME_SIZE]

        for i in range(0, FRAME_SIZE, 3):
            b0 = frame[i]
            b1 = frame[i + 1]
            b2 = frame[i + 2]

            sample_index = (i // 3) * 2

            samples[frame_index, sample_index] = (
                (b0 << 4) | (b1 >> 4)
            )

            samples[frame_index, sample_index + 1] = (
                ((b1 & 0x0F) << 8) | b2
            )

    return samples


def calculate_statistics(data):
    return {
        "Mean": np.mean(data, axis=0),
        "Median": np.median(data, axis=0),
        "Min": np.min(data, axis=0),
        "Max": np.max(data, axis=0),
        "Range": np.ptp(data, axis=0),
        "Variance": np.var(data, axis=0),
        "Std": np.std(data, axis=0),
        "P05": np.percentile(data, 5, axis=0),
        "P95": np.percentile(data, 95, axis=0),
    }


def print_statistics(title, statistics):
    print(f"\n{title}")
    print("-" * 180)

    header = f"{'Statistic':<12}"
    for i in range(SAMPLE_COUNT):
        header += f"{i + 1:>10}"

    print(header)
    print("-" * len(header))

    for name, values in statistics.items():
        row = f"{name:<12}"
        for value in values:
            row += f"{value:>10.2f}"
        print(row)


def plot_samples(data):
    fig, axes = plt.subplots(
        4, 4,
        figsize=(18, 12),
        sharex=True
    )

    fig.suptitle(
        "ADC Startup Behavior - First 240 Waves",
        fontsize=16
    )

    x = np.arange(DISPLAY_COUNT)

    for i, ax in enumerate(axes.flat):
        ax.plot(x, data[:, i], linewidth=0.8)

        ax.axvspan(
            0,
            STARTUP_COUNT,
            color="red",
            alpha=0.10
        )

        ax.axvline(
            STARTUP_COUNT,
            color="red",
            linestyle="--",
            linewidth=1
        )

        initial_mean = np.mean(data[:STARTUP_COUNT, i])
        later_mean = np.mean(data[STARTUP_COUNT:, i])

        ax.axhline(
            initial_mean,
            color="red",
            linestyle=":",
            linewidth=1,
            label="Waves 0-79 mean"
        )

        ax.axhline(
            later_mean,
            color="green",
            linestyle=":",
            linewidth=1,
            label="Waves 80-239 mean"
        )

        ax.set_title(f"Sample {i + 1}")
        ax.set_ylabel("ADC Value")
        ax.grid(True, alpha=0.3)

    axes[3, 0].set_xlabel("Wave Index")
    axes[3, 1].set_xlabel("Wave Index")
    axes[3, 2].set_xlabel("Wave Index")
    axes[3, 3].set_xlabel("Wave Index")

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper right")

    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig("startup_instability.png", dpi=200)
    plt.close()


def plot_std_comparison(initial_std, later_std):
    x = np.arange(SAMPLE_COUNT)
    width = 0.35

    fig, ax = plt.subplots(figsize=(14, 6))

    ax.bar(
        x - width / 2,
        initial_std,
        width,
        label="Waves 0-79"
    )

    ax.bar(
        x + width / 2,
        later_std,
        width,
        label="Waves 80-239"
    )

    ax.set_title("ADC Standard Deviation Comparison")
    ax.set_xlabel("Sample Number")
    ax.set_ylabel("Standard Deviation")

    ax.set_xticks(x)
    ax.set_xticklabels(x + 1)

    ax.grid(axis="y", alpha=0.3)
    ax.legend()

    plt.tight_layout()
    plt.savefig("startup_std_comparison.png", dpi=200)
    plt.close()


def save_statistics_csv(initial_stats, later_stats):
    with open(
        "startup_statistics.csv",
        "w",
        newline=""
    ) as file:
        writer = csv.writer(file)

        writer.writerow([
            "Sample",
            "Initial Mean",
            "Initial Std",
            "Initial Variance",
            "Later Mean",
            "Later Std",
            "Later Variance",
        ])

        for i in range(SAMPLE_COUNT):
            writer.writerow([
                i + 1,
                initial_stats["Mean"][i],
                initial_stats["Std"][i],
                initial_stats["Variance"][i],
                later_stats["Mean"][i],
                later_stats["Std"][i],
                later_stats["Variance"][i],
            ])


def main():
    samples = load_samples()

    if len(samples) < DISPLAY_COUNT:
        raise ValueError(
            f"BASE.bin contains only {len(samples)} waves; "
            f"{DISPLAY_COUNT} waves are required."
        )

    # Exactly the first 240 waves
    data = samples[:DISPLAY_COUNT]

    # Waves 0-79
    initial_data = data[:STARTUP_COUNT]

    # Waves 80-239
    later_data = data[STARTUP_COUNT:DISPLAY_COUNT]

    initial_stats = calculate_statistics(initial_data)
    later_stats = calculate_statistics(later_data)

    print(f"Total waves in file : {len(samples)}")
    print(f"Analyzed waves      : {len(data)}")
    print(f"Initial segment     : 0-{STARTUP_COUNT - 1}")
    print(f"Later segment       : {STARTUP_COUNT}-{DISPLAY_COUNT - 1}")

    print_statistics("Waves 0-79", initial_stats)
    print_statistics("Waves 80-239", later_stats)

    plot_samples(data)

    plot_std_comparison(
        initial_stats["Std"],
        later_stats["Std"]
    )

    save_statistics_csv(
        initial_stats,
        later_stats
    )

    print("\nGenerated files:")
    print("  startup_instability.png")
    print("  startup_std_comparison.png")
    print("  startup_statistics.csv")


if __name__ == "__main__":
    main()