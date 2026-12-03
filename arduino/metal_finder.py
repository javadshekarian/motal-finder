import time
import struct
import serial
import numpy as np

PORT = "/tmp/arduino-proxy"
BAUD = 1_000_000

MODEL_FILE = "BASE_MODEL.bin"
RESULT_FILE = "result.txt"

WAVE_COUNT = 13
SAMPLES_PER_WAVE = 16
FRAME_SIZE = 32

CAPTURE_TIME = WAVE_COUNT * SAMPLES_PER_WAVE * 400e-6

MAGIC = b"PIBASE01"
VERSION = 1


def load_model():
    with open(MODEL_FILE, "rb") as file:
        header = file.read(12)

        if len(header) != 12:
            raise ValueError("Invalid model header")

        magic, version, wave_count = struct.unpack("<8sHH", header)

        if magic != MAGIC:
            raise ValueError("Invalid model magic")

        if version != VERSION:
            raise ValueError("Unsupported model version")

        if wave_count != WAVE_COUNT:
            raise ValueError("Invalid wave count")

        matrix_size = WAVE_COUNT * SAMPLES_PER_WAVE * 4

        base_mean = np.frombuffer(
            file.read(matrix_size),
            dtype="<f4"
        ).copy().reshape(WAVE_COUNT, SAMPLES_PER_WAVE)

        min_noise = np.frombuffer(
            file.read(matrix_size),
            dtype="<f4"
        ).copy().reshape(WAVE_COUNT, SAMPLES_PER_WAVE)

        max_noise = np.frombuffer(
            file.read(matrix_size),
            dtype="<f4"
        ).copy().reshape(WAVE_COUNT, SAMPLES_PER_WAVE)

        remaining = file.read()

        if remaining:
            raise ValueError(
                f"Unexpected data at end of model: {len(remaining)} bytes"
            )

    return base_mean, min_noise, max_noise


def capture_data(ser):
    data = bytearray()
    start = time.monotonic()

    while time.monotonic() - start < CAPTURE_TIME:
        chunk = ser.read(ser.in_waiting or 1)

        if chunk:
            data.extend(chunk)

    return data


def decode_wave(frame):
    if len(frame) != FRAME_SIZE:
        return None

    words = struct.unpack("<16H", frame)

    for sample_index, word in enumerate(words):
        if (word >> 12) != sample_index:
            return None

    counter_low = (words[1] >> 10) & 0b11
    counter_high = (words[2] >> 10) & 0b11

    phase = (counter_high << 2) | counter_low

    if phase >= WAVE_COUNT:
        return None

    adc_values = np.array(
        [word & 0x03FF for word in words],
        dtype=np.uint16
    )

    return phase, adc_values


def extract_13_waves(data):
    waves = {}

    offset = 0

    while offset + FRAME_SIZE <= len(data):
        frame = data[offset:offset + FRAME_SIZE]

        decoded = decode_wave(frame)

        if decoded is not None:
            phase, adc_values = decoded

            if phase not in waves:
                waves[phase] = adc_values

            offset += FRAME_SIZE
        else:
            offset += 1

        if len(waves) == WAVE_COUNT:
            break

    if len(waves) != WAVE_COUNT:
        return None

    matrix = np.zeros(
        (WAVE_COUNT, SAMPLES_PER_WAVE),
        dtype=np.uint16
    )

    for phase in range(WAVE_COUNT):
        matrix[phase] = waves[phase]

    return matrix


def calculate_result(data, base_mean, min_noise, max_noise):
    new_matrix = extract_13_waves(data)

    if new_matrix is None:
        return None

    difference = (
        new_matrix.astype(np.float32) - base_mean
    )

    result_matrix = np.zeros(
        (WAVE_COUNT, SAMPLES_PER_WAVE),
        dtype=np.float32
    )

    positive = difference > max_noise
    negative = difference < min_noise

    result_matrix[positive] = (
        difference[positive] - max_noise[positive]
    )

    result_matrix[negative] = (
        np.abs(difference[negative]) - np.abs(min_noise[negative])
    )

    result_matrix[result_matrix < 0] = 0

    return float(np.sum(result_matrix))


def main():
    base_mean, min_noise, max_noise = load_model()

    with serial.Serial(
        PORT,
        BAUD,
        timeout=0.001
    ) as ser:

        while True:
            ser.reset_input_buffer()

            captured_data = capture_data(ser)

            result = calculate_result(
                captured_data,
                base_mean,
                min_noise,
                max_noise
            )

            if result is None:
                continue

            with open(RESULT_FILE, "a") as file:
                file.write(f"{result}\n")


if __name__ == "__main__":
    main()