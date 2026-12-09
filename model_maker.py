
from pathlib import Path
import numpy as np

INPUT_FILE = Path("model/BASE.bin")
OUTPUT_NPZ = Path("model/BASE_model.npz")
OUTPUT_CSV = Path("model/BASE_model.csv")

SAMPLE_COUNT = 16
BYTES_PER_FRAME = 24

FEATURES = [
    "valid_count",
    "mean",
    "median",
    "std",
    "variance",
    "min",
    "max",
    "range",
    "min_diff",
    "max_diff",
    "min_count",
    "max_count",
    "p05",
    "p95",
]


def load_base(path):
    raw = np.fromfile(path, dtype=np.uint8)
    if len(raw) % BYTES_PER_FRAME != 0:
        raise ValueError(f"Invalid BASE.bin size: {len(raw)} bytes")

    frames = raw.reshape(-1, BYTES_PER_FRAME)
    data = np.empty((len(frames), SAMPLE_COUNT), dtype=np.float64)

    for i in range(0, SAMPLE_COUNT, 2):
        j = (i // 2) * 3

        b0 = frames[:, j].astype(np.uint16)
        b1 = frames[:, j + 1].astype(np.uint16)
        b2 = frames[:, j + 2].astype(np.uint16)

        data[:, i] = (b0 << 4) | (b1 >> 4)
        data[:, i + 1] = ((b1 & 0x0F) << 8) | b2

    data[data[:, 0] >= 4090, 0] = np.nan
    return data


def build_model(data):
    matrix = []
    column_names = []

    for sample_index in range(SAMPLE_COUNT):
        values = data[:, sample_index]
        values = values[np.isfinite(values)]

        if len(values) == 0:
            raise ValueError(f"No valid data for sample {sample_index}")

        mean = np.mean(values)
        minimum = np.min(values)
        maximum = np.max(values)
        std = np.std(values, ddof=1) if len(values) > 1 else 0.0

        stats = [
            len(values),
            mean,
            np.median(values),
            std,
            np.var(values, ddof=1) if len(values) > 1 else 0.0,
            minimum,
            maximum,
            maximum - minimum,
            minimum - mean,
            maximum - mean,
            np.count_nonzero(values == minimum),
            np.count_nonzero(values == maximum),
            np.percentile(values, 5),
            np.percentile(values, 95),
        ]

        matrix.extend(stats)
        column_names.extend(
            f"T{sample_index:02d}_{feature}"
            for feature in FEATURES
        )

    return np.array([matrix]), np.array(column_names)


def main():
    data = load_base(INPUT_FILE)
    matrix, column_names = build_model(data)

    np.savez(
        OUTPUT_NPZ,
        matrix=matrix,
        columns=column_names,
    )

    np.savetxt(
        OUTPUT_CSV,
        matrix,
        delimiter=",",
        header=",".join(column_names),
        comments="",
        fmt="%.6f",
    )

    print(f"Input frames : {len(data)}")
    print(f"Sample count : {SAMPLE_COUNT}")
    print(f"Model shape  : {matrix.shape}")
    print(f"Features     : {len(column_names)}")
    print(f"Saved        : {OUTPUT_NPZ}")
    print(f"Saved        : {OUTPUT_CSV}")

    print("\nMean values:")
    for i in range(SAMPLE_COUNT):
        print(
            f"T{i:02d}: "
            f"{matrix[0, i * len(FEATURES) + 1]:.3f}"
        )


if __name__ == "__main__":
    main()
