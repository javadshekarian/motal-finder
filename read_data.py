from pathlib import Path

FILE = Path("BASE.bin")

FRAME_SIZE = 24
SAMPLE_COUNT = 16
DISPLAY_COUNT = 18000

TIMES = [i * 5 for i in range(SAMPLE_COUNT)]

def main():
    raw = FILE.read_bytes()

    frame_count = len(raw) // FRAME_SIZE
    remainder = len(raw) % FRAME_SIZE

    if remainder:
        print(f"Warning: {remainder} trailing bytes ignored")

    print(f"File Size: {len(raw)} bytes")
    print(f"Frames: {frame_count}")
    print(f"Displaying: {min(frame_count, DISPLAY_COUNT)} frames")
    print()

    header = f"{'Wave':>5}"
    for t in TIMES:
        header += f"{t:>7}us"

    print(header)
    print("-" * len(header))

    for frame_index in range(min(frame_count, DISPLAY_COUNT)):
        offset = frame_index * FRAME_SIZE
        frame = raw[offset:offset + FRAME_SIZE]

        samples = []
        for i in range(0, FRAME_SIZE, 3):
            b0 = frame[i]
            b1 = frame[i + 1]
            b2 = frame[i + 2]

            a = (b0 << 4) | (b1 >> 4)
            b = ((b1 & 0x0F) << 8) | b2

            samples.extend([a, b])

        line = f"{frame_index:5d}"
        for value in samples:
            line += f"{value:9d}"
        print(line)

if __name__ == "__main__":
    main()