
import csv
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt


FILE = Path("BASE.bin")

FRAME_SIZE = 24
SAMPLE_COUNT = 16
SAMPLE_INTERVAL_US = 5

SAMPLE_TIMES = np.arange(SAMPLE_COUNT) * SAMPLE_INTERVAL_US


def load_data():
    raw = np.fromfile(FILE, dtype=np.uint8)

    if len(raw) < FRAME_SIZE:
        raise ValueError("BASE.bin does not contain a complete waveform.")

    frame_count = len(raw) // FRAME_SIZE
    remainder = len(raw) % FRAME_SIZE

    if remainder:
        print(f"WARNING: Ignoring {remainder} trailing bytes.")

    frames = raw[:frame_count * FRAME_SIZE]
    frames = frames.reshape(frame_count, FRAME_SIZE)

    return frames


def decode_data(frames):
    b0 = frames[:, 0::3].astype(np.uint16)
    b1 = frames[:, 1::3].astype(np.uint16)
    b2 = frames[:, 2::3].astype(np.uint16)

    a = (b0 << 4) | (b1 >> 4)
    b = ((b1 & 0x0F) << 8) | b2

    samples = np.empty(
        (len(frames), SAMPLE_COUNT),
        dtype=np.uint16
    )

    samples[:, 0::2] = a
    samples[:, 1::2] = b

    return samples


def sample_statistics(samples):
    x = samples.astype(np.float64)

    mean = np.mean(x, axis=0)
    std = np.std(x, axis=0, ddof=1) if len(x) > 1 else np.zeros(SAMPLE_COUNT)

    minimum = np.min(x, axis=0)
    maximum = np.max(x, axis=0)

    p05 = np.percentile(x, 5, axis=0)
    p95 = np.percentile(x, 95, axis=0)

    peak_to_peak = maximum - minimum

    cv = np.divide(
        std * 100,
        np.abs(mean),
        out=np.full(SAMPLE_COUNT, np.nan),
        where=np.abs(mean) > 1
    )

    return {
        "mean": mean,
        "std": std,
        "min": minimum,
        "max": maximum,
        "p05": p05,
        "p95": p95,
        "p2p": peak_to_peak,
        "cv": cv
    }


def wave_statistics(samples, mean_wave):
    x = samples.astype(np.float64)

    difference = x - mean_wave

    rmse = np.sqrt(np.mean(difference ** 2, axis=1))
    max_error = np.max(np.abs(difference), axis=1)

    correlations = []

    for wave in x:
        if np.std(wave) == 0 or np.std(mean_wave) == 0:
            correlations.append(np.nan)
        else:
            correlations.append(
                np.corrcoef(wave, mean_wave)[0, 1]
            )

    return {
        "rmse": rmse,
        "max_error": max_error,
        "correlation": np.array(correlations)
    }


def consecutive_statistics(samples):
    x = samples.astype(np.float64)

    differences = np.diff(x, axis=0)

    mae = np.mean(np.abs(differences), axis=1)
    rmse = np.sqrt(np.mean(differences ** 2, axis=1))
    max_error = np.max(np.abs(differences), axis=1)

    return mae, rmse, max_error


def print_sample_statistics(stats):
    print("\n" + "=" * 105)
    print("PER-SAMPLE REPEATABILITY")
    print("=" * 105)

    print(
        f"{'Index':>5} {'Time':>6} {'Mean':>10} "
        f"{'STD':>9} {'Min':>7} {'Max':>7} "
        f"{'P-P':>7} {'P05':>8} {'P95':>8} {'CV%':>9}"
    )

    for i in range(SAMPLE_COUNT):
        cv = stats["cv"][i]
        cv_text = f"{cv:.3f}" if np.isfinite(cv) else "N/A"

        print(
            f"{i:5d} "
            f"{SAMPLE_TIMES[i]:5d}us "
            f"{stats['mean'][i]:10.3f} "
            f"{stats['std'][i]:9.3f} "
            f"{stats['min'][i]:7.0f} "
            f"{stats['max'][i]:7.0f} "
            f"{stats['p2p'][i]:7.0f} "
            f"{stats['p05'][i]:8.1f} "
            f"{stats['p95'][i]:8.1f} "
            f"{cv_text:>9}"
        )


def print_wave_statistics(stats):
    rmse = stats["rmse"]
    corr = stats["correlation"]

    median_rmse = np.median(rmse)

    mad = np.median(np.abs(rmse - median_rmse))
    threshold = median_rmse + 6 * 1.4826 * mad

    outliers = np.flatnonzero(rmse > threshold)

    valid_corr = corr[np.isfinite(corr)]

    print("\n" + "=" * 65)
    print("WAVEFORM REPEATABILITY")
    print("=" * 65)

    print(f"Average RMSE:     {np.mean(rmse):.4f}")
    print(f"Median RMSE:      {np.median(rmse):.4f}")
    print(f"STD of RMSE:      {np.std(rmse):.4f}")
    print(f"95th percentile:  {np.percentile(rmse, 95):.4f}")
    print(f"Worst RMSE:       {np.max(rmse):.4f}")
    print(f"Worst wave:       {np.argmax(rmse)}")

    if len(valid_corr):
        print(f"Mean correlation: {np.mean(valid_corr):.6f}")
        print(f"Minimum corr:     {np.min(valid_corr):.6f}")

    print(f"\nOutlier threshold: {threshold:.4f}")
    print(f"Outlier count:     {len(outliers)}")

    for index in outliers:
        print(
            f"  Wave {index}: "
            f"RMSE={rmse[index]:.4f}, "
            f"MaxError={stats['max_error'][index]:.0f}"
        )


def print_consecutive_statistics(samples):
    mae, rmse, max_error = consecutive_statistics(samples)

    print("\n" + "=" * 65)
    print("CONSECUTIVE WAVE DIFFERENCES")
    print("=" * 65)

    print(f"Average MAE:       {np.mean(mae):.4f}")
    print(f"Average RMSE:      {np.mean(rmse):.4f}")
    print(f"Maximum difference:{np.max(max_error):8.0f}")
    print(f"Worst pair:        {np.argmax(rmse)} -> {np.argmax(rmse) + 1}")


def print_drift(samples):
    x = samples.astype(np.float64)

    midpoint = len(x) // 2

    first_half = x[:midpoint]
    second_half = x[midpoint:]

    first_mean = np.mean(first_half, axis=0)
    second_mean = np.mean(second_half, axis=0)

    drift = second_mean - first_mean

    slopes = np.array([
        np.polyfit(np.arange(len(x)), x[:, i], 1)[0]
        for i in range(SAMPLE_COUNT)
    ])

    print("\n" + "=" * 75)
    print("DRIFT ANALYSIS: FIRST HALF VS SECOND HALF")
    print("=" * 75)

    print(
        f"{'Index':>5} {'Time':>7} "
        f"{'First Mean':>12} {'Second Mean':>12} "
        f"{'Drift':>10} {'Slope/100':>12}"
    )

    for i in range(SAMPLE_COUNT):
        print(
            f"{i:5d} "
            f"{SAMPLE_TIMES[i]:6d}us "
            f"{first_mean[i]:12.3f} "
            f"{second_mean[i]:12.3f} "
            f"{drift[i]:10.3f} "
            f"{slopes[i] * 100:12.3f}"
        )


def find_sample_outliers(samples):
    x = samples.astype(np.float64)

    median = np.median(x, axis=0)
    mad = np.median(np.abs(x - median), axis=0)

    robust_sigma = 1.4826 * mad

    distance = np.abs(x - median)

    mask = np.where(
        robust_sigma > 0,
        distance > 6 * robust_sigma,
        distance > 0
    )

    positions = np.argwhere(mask)

    print("\n" + "=" * 65)
    print("SAMPLE OUTLIERS (ROBUST 6-MAD)")
    print("=" * 65)

    print(f"Outlier count: {len(positions)}")

    for wave, sample in positions[:50]:
        value = x[wave, sample]

        print(
            f"Wave {wave:4d} | "
            f"Sample {sample:2d} | "
            f"Time {SAMPLE_TIMES[sample]:2d} us | "
            f"Value {value:.0f} | "
            f"Median {median[sample]:.1f}"
        )

    if len(positions) > 50:
        print(f"... and {len(positions) - 50} more")


def save_csv(samples, sample_stats, wave_stats):
    with open("BASE_sample_statistics.csv", "w", newline="") as f:
        writer = csv.writer(f)

        writer.writerow([
            "sample", "time_us", "mean", "std",
            "min", "max", "peak_to_peak",
            "p05", "p95", "cv_percent"
        ])

        for i in range(SAMPLE_COUNT):
            writer.writerow([
                i,
                SAMPLE_TIMES[i],
                sample_stats["mean"][i],
                sample_stats["std"][i],
                sample_stats["min"][i],
                sample_stats["max"][i],
                sample_stats["p2p"][i],
                sample_stats["p05"][i],
                sample_stats["p95"][i],
                sample_stats["cv"][i]
            ])

    with open("BASE_wave_statistics.csv", "w", newline="") as f:
        writer = csv.writer(f)

        writer.writerow([
            "wave", "rmse", "max_error", "correlation"
        ])

        for i in range(len(samples)):
            writer.writerow([
                i,
                wave_stats["rmse"][i],
                wave_stats["max_error"][i],
                wave_stats["correlation"][i]
            ])

    print("\nCSV files saved.")


def plot_results(samples, sample_stats, wave_stats):
    x = samples.astype(np.float64)

    mean = sample_stats["mean"]
    std = sample_stats["std"]

    fig, axes = plt.subplots(2, 2, figsize=(15, 10))

    # 1. All waveforms and average waveform
    ax = axes[0, 0]

    for wave in x:
        ax.plot(SAMPLE_TIMES, wave, alpha=0.12, linewidth=0.8)

    ax.plot(
        SAMPLE_TIMES,
        mean,
        linewidth=2.5,
        label="Mean waveform"
    )

    ax.fill_between(
        SAMPLE_TIMES,
        mean - std,
        mean + std,
        alpha=0.2,
        label="Mean +/- 1 STD"
    )

    ax.set_title("Waveform Repeatability")
    ax.set_xlabel("Time (us)")
    ax.set_ylabel("ADC Value")
    ax.set_xticks(SAMPLE_TIMES)
    ax.grid(True)
    ax.legend()

    # 2. Heatmap
    ax = axes[0, 1]

    image = ax.imshow(
        x,
        aspect="auto",
        interpolation="nearest",
        origin="lower"
    )

    ax.set_title("Waveform Heatmap")
    ax.set_xlabel("Sample Index")
    ax.set_ylabel("Wave Number")

    ax.set_xticks(range(SAMPLE_COUNT))
    ax.set_xticklabels(SAMPLE_TIMES)

    fig.colorbar(image, ax=ax, label="ADC Value")

    # 3. Per-wave RMSE
    ax = axes[1, 0]

    rmse = wave_stats["rmse"]

    median_rmse = np.median(rmse)
    mad = np.median(np.abs(rmse - median_rmse))
    threshold = median_rmse + 6 * 1.4826 * mad

    ax.plot(rmse, linewidth=1)
    ax.axhline(
        median_rmse,
        linestyle="--",
        label="Median RMSE"
    )
    ax.axhline(
        threshold,
        linestyle=":",
        label="Outlier threshold"
    )

    ax.set_title("Per-Wave Deviation From Mean")
    ax.set_xlabel("Wave Number")
    ax.set_ylabel("RMSE (ADC counts)")
    ax.grid(True)
    ax.legend()

    # 4. Per-sample standard deviation
    ax = axes[1, 1]

    ax.bar(SAMPLE_TIMES, std, width=3.5)

    ax.set_title("Standard Deviation Per Sample")
    ax.set_xlabel("Time (us)")
    ax.set_ylabel("STD (ADC counts)")
    ax.set_xticks(SAMPLE_TIMES)
    ax.grid(True, axis="y")

    fig.suptitle("BASE Reproducibility Analysis", fontsize=15)

    plt.tight_layout()
    plt.savefig("BASE_repeatability.png", dpi=150)
    plt.show()


def main():
    print(f"Loading {FILE}...")

    frames = load_data()
    samples = decode_data(frames)

    print(f"\nFrames: {len(samples)}")
    print(f"Samples per frame: {SAMPLE_COUNT}")
    print(f"Total samples: {samples.size}")

    sample_stats = sample_statistics(samples)

    mean_wave = sample_stats["mean"]

    wave_stats = wave_statistics(samples, mean_wave)

    print_sample_statistics(sample_stats)
    print_wave_statistics(wave_stats)
    print_consecutive_statistics(samples)
    print_drift(samples)
    find_sample_outliers(samples)

    save_csv(samples, sample_stats, wave_stats)

    plot_results(samples, sample_stats, wave_stats)


if __name__ == "__main__":
    main()
