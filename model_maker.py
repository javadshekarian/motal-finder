
from pathlib import Path
import json
import math
import statistics

INPUT_FILE = Path("BASE.bin")
OUTPUT_FILE = Path("base_model.json")

SAMPLE_COUNT = 16
FRAME_SIZE = 24
Z_THRESHOLD = 3.0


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
        return float(values[0])

    position = (len(values) - 1) * p
    lower = math.floor(position)
    upper = math.ceil(position)

    if lower == upper:
        return float(values[lower])

    fraction = position - lower

    return (
        values[lower] * (1.0 - fraction)
        + values[upper] * fraction
    )


def calculate_statistics(values):
    mean = statistics.mean(values)
    median = statistics.median(values)
    variance = statistics.pvariance(values)
    std = math.sqrt(variance)

    deviations = [abs(x - median) for x in values]
    mad = statistics.median(deviations)

    minimum = min(values)
    maximum = max(values)

    return {
        "active": std > 0.0,
        "mean": mean,
        "median": median,
        "variance": variance,
        "std": std,
        "mad": mad,
        "p05": percentile(values, 0.05),
        "p95": percentile(values, 0.95),
        "min": minimum,
        "max": maximum,
        "range": maximum - minimum,
        "threshold": Z_THRESHOLD * std
    }


def main():
    print("Loading BASE data...")

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"BASE file not found: {INPUT_FILE}"
        )

    raw_data = INPUT_FILE.read_bytes()

    if len(raw_data) % FRAME_SIZE != 0:
        raise ValueError(
            f"Invalid BASE file size: {len(raw_data)} bytes. "
            f"Expected a multiple of {FRAME_SIZE}."
        )

    frame_count = len(raw_data) // FRAME_SIZE

    if frame_count == 0:
        raise ValueError("BASE file is empty.")

    print(f"Frames analyzed: {frame_count}")

    sample_values = [[] for _ in range(SAMPLE_COUNT)]

    for offset in range(0, len(raw_data), FRAME_SIZE):
        frame = raw_data[offset:offset + FRAME_SIZE]
        samples = decode_frame(frame)

        for i, value in enumerate(samples):
            sample_values[i].append(value)

    model_samples = {}

    print()
    print(
        f"{'Sample':>7} "
        f"{'Mean':>10} "
        f"{'Variance':>10} "
        f"{'Std':>9} "
        f"{'MAD':>9} "
        f"{'P05':>9} "
        f"{'P95':>9} "
        f"{'Status':>10}"
    )

    for i, values in enumerate(sample_values, start=1):
        stats = calculate_statistics(values)
        model_samples[str(i)] = stats

        status = "ACTIVE" if stats["active"] else "DISABLED"

        print(
            f"{i:7d} "
            f"{stats['mean']:10.2f} "
            f"{stats['variance']:10.2f} "
            f"{stats['std']:9.2f} "
            f"{stats['mad']:9.2f} "
            f"{stats['p05']:9.2f} "
            f"{stats['p95']:9.2f} "
            f"{status:>10}"
        )

    model = {
        "sample_count": SAMPLE_COUNT,
        "frame_count": frame_count,
        "frame_size": FRAME_SIZE,
        "input_file": str(INPUT_FILE),
        "samples": model_samples
    }

    OUTPUT_FILE.write_text(
        json.dumps(model, indent=4),
        encoding="utf-8"
    )

    active_count = sum(
        1 for sample in model_samples.values()
        if sample["active"]
    )

    print()
    print(f"Active samples: {active_count}/{SAMPLE_COUNT}")
    print(f"Model saved: {OUTPUT_FILE}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\nERROR: {e}")
        raise
