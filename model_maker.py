
from pathlib import Path
import json
import math
from statistics import median

FILE = Path("BASE.bin")
OUTPUT = Path("base_model.json")

FRAME_SIZE = 24
SAMPLE_COUNT = 16


def decode_frame(frame):
    samples = []

    for i in range(0, FRAME_SIZE, 3):
        b0, b1, b2 = frame[i:i + 3]

        a = (b0 << 4) | (b1 >> 4)
        b = ((b1 & 0x0F) << 8) | b2

        samples.extend([a, b])

    return samples


def percentile(values, p):
    values = sorted(values)

    if len(values) == 1:
        return values[0]

    pos = (len(values) - 1) * p
    low = math.floor(pos)
    high = math.ceil(pos)

    if low == high:
        return values[low]

    return values[low] + (values[high] - values[low]) * (pos - low)


def calculate_statistics(values):
    mean = sum(values) / len(values)
    med = median(values)

    deviations = [abs(x - med) for x in values]
    mad = median(deviations)

    variance = sum((x - mean) ** 2 for x in values) / len(values)
    std = math.sqrt(variance)

    return {
        "mean": round(mean, 4),
        "median": round(med, 4),
        "std": round(std, 4),
        "mad": round(mad, 4),
        "p05": round(percentile(values, 0.05), 4),
        "p95": round(percentile(values, 0.95), 4),
        "min": min(values),
        "max": max(values),
        "range": max(values) - min(values),
    }


def main():
    raw = FILE.read_bytes()

    frame_count = len(raw) // FRAME_SIZE
    remainder = len(raw) % FRAME_SIZE

    if remainder:
        print(f"Warning: {remainder} trailing bytes ignored")

    if frame_count == 0:
        raise RuntimeError("No valid frames found")

    data = [[] for _ in range(SAMPLE_COUNT)]

    for i in range(frame_count):
        offset = i * FRAME_SIZE
        frame = raw[offset:offset + FRAME_SIZE]

        samples = decode_frame(frame)

        for j, value in enumerate(samples):
            data[j].append(value)

    model = {
        "version": 1,
        "frame_count": frame_count,
        "sample_count": SAMPLE_COUNT,
        "sample_interval_us": 5,
        "adc_bits": 12,
        "samples": {}
    }

    print(f"Frames analyzed: {frame_count}")
    print()

    print(
        f"{'Sample':>7} {'Mean':>10} {'Std':>9} "
        f"{'MAD':>9} {'P05':>9} {'P95':>9} {'Status':>10}"
    )

    print("-" * 75)

    for i, values in enumerate(data):
        stats = calculate_statistics(values)

        # Samples with no variation are disabled.
        active = stats["std"] > 0

        # Initial anomaly threshold: 3 standard deviations.
        threshold = 3.0 * stats["std"]

        model["samples"][str(i + 1)] = {
            **stats,
            "threshold": round(threshold, 4),
            "active": active
        }

        status = "ACTIVE" if active else "DISABLED"

        print(
            f"{i + 1:7d} "
            f"{stats['mean']:10.2f} "
            f"{stats['std']:9.2f} "
            f"{stats['mad']:9.2f} "
            f"{stats['p05']:9.2f} "
            f"{stats['p95']:9.2f} "
            f"{status:>10}"
        )

    OUTPUT.write_text(
        json.dumps(model, indent=4),
        encoding="utf-8"
    )

    print()
    print(f"Model saved: {OUTPUT}")


if __name__ == "__main__":
    main()
