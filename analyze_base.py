from pathlib import Path
import numpy as np

FILE = Path("BASE.bin")

FRAME_SIZE = 24
SAMPLE_COUNT = 16
START_FRAME = 80


def main():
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

    data = samples[START_FRAME:]

    statistics = {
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

    print(f"Analyzed waves: {len(data)}")
    print()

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


if __name__ == "__main__":
    main()