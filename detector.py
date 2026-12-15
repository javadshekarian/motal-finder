
from pathlib import Path
import json
import math
import time
import serial

MODEL_FILE = Path("base_model.json")
SERIAL_PORT = "/dev/ttyACM0"
BAUDRATE = 2_000_000

WINDOW_MS = 500

FRAME_DATA_SIZE = 24
WIRE_FRAME_SIZE = 25
SAMPLE_COUNT = 16

SYNC_MARKER = 0xA5
SYNC_COUNT = 3

Z_THRESHOLD = 3.0

def load_model():
    print("Loading base model...")
    if not MODEL_FILE.exists():
        raise FileNotFoundError(MODEL_FILE)

    model = json.loads(MODEL_FILE.read_text(encoding="utf-8"))
    if model["sample_count"] != SAMPLE_COUNT:
        raise ValueError("Invalid sample count in model")

    active_samples = []
    for i in range(1, SAMPLE_COUNT + 1):
        sample = model["samples"][str(i)]
        if sample["active"]:
            std = sample["std"]
            if std <= 0:
                raise ValueError(f"Invalid std for sample {i}")
            active_samples.append({
                "index": i,
                "mean": sample["mean"],
                "std": std
            })

    if not active_samples:
        raise ValueError("Model has no active samples")

    print(f"Model loaded: {len(active_samples)} active samples")
    print(f"Base waves: {model['frame_count']}")
    print()

    return active_samples

def decode_frame(frame):
    samples = []
    for i in range(0, FRAME_DATA_SIZE, 3):
        b0, b1, b2 = frame[i:i + 3]
        a = (b0 << 4) | (b1 >> 4)
        b = ((b1 & 0x0F) << 8) | b2
        samples.extend([a, b])
    return samples

class FrameParser:
    def __init__(self):
        self.buffer = bytearray()
        self.synced = False
        self.total_frames = 0
        self.dropped_bytes = 0

    def find_sync(self):
        required = SYNC_COUNT * WIRE_FRAME_SIZE
        if len(self.buffer) < required:
            return False

        for start in range(len(self.buffer) - required + 1):
            valid = True
            for n in range(SYNC_COUNT):
                marker_pos = start + n * WIRE_FRAME_SIZE + FRAME_DATA_SIZE
                if self.buffer[marker_pos] != SYNC_MARKER:
                    valid = False
                    break

            if valid:
                self.dropped_bytes += start
                del self.buffer[:start]
                self.synced = True
                return True

        keep = required - 1
        if len(self.buffer) > keep:
            remove = len(self.buffer) - keep
            self.dropped_bytes += remove
            del self.buffer[:remove]

        return False

    def feed(self, data):
        self.buffer.extend(data)
        frames = []

        while True:
            if not self.synced:
                if not self.find_sync():
                    break

            if len(self.buffer) < WIRE_FRAME_SIZE:
                break

            if self.buffer[FRAME_DATA_SIZE] != SYNC_MARKER:
                self.synced = False
                continue

            frame = bytes(self.buffer[:FRAME_DATA_SIZE])
            del self.buffer[:WIRE_FRAME_SIZE]
            frames.append(decode_frame(frame))
            self.total_frames += 1

        return frames

def analyze_wave(samples, model):
    squared_z = 0.0
    max_z = 0.0
    outliers = 0

    for item in model:
        index = item["index"] - 1
        value = samples[index]
        z = abs(value - item["mean"]) / item["std"]
        squared_z += z * z
        max_z = max(max_z, z)
        if z > Z_THRESHOLD:
            outliers += 1

    score = math.sqrt(squared_z / len(model))
    return {
        "score": score,
        "max_z": max_z,
        "outliers": outliers
    }

def report_window(wave_results, window_number, total_waves):
    if not wave_results:
        print(f"[{window_number:06d}] No complete waves | Total: {total_waves}")
        return

    scores = [x["score"] for x in wave_results]
    average_score = sum(scores) / len(scores)
    max_score = max(scores)
    flagged = sum(1 for x in wave_results if x["outliers"] > 0)

    print(
        f"[{window_number:06d}] "
        f"Waves: {len(wave_results):4d} | "
        f"Avg Score: {average_score:6.2f} | "
        f"Max Score: {max_score:6.2f} | "
        f"Flagged: {flagged:4d} | "
        f"Total: {total_waves}"
    )

def main():
    model = load_model()

    print(f"Opening serial: {SERIAL_PORT}")
    print(f"Baudrate: {BAUDRATE}")
    print(f"Window: {WINDOW_MS} ms")
    print()

    parser = FrameParser()
    window_number = 0
    total_waves = 0

    with serial.Serial(
        SERIAL_PORT,
        BAUDRATE,
        timeout=0.001
    ) as ser:
        print("Serial connected.")
        print("Waiting for synchronization...")
        print()

        while True:
            deadline = time.monotonic() + WINDOW_MS / 1000.0
            wave_results = []

            while time.monotonic() < deadline:
                waiting = ser.in_waiting
                chunk = ser.read(min(waiting, 4096) if waiting else 1)

                if not chunk:
                    continue

                frames = parser.feed(chunk)

                for samples in frames:
                    result = analyze_wave(samples, model)
                    wave_results.append(result)
                    total_waves += 1

            window_number += 1
            report_window(wave_results, window_number, total_waves)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nAnalyzer stopped.")
    except Exception as e:
        print(f"\nERROR: {e}")
        raise
