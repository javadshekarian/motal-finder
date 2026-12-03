import numpy as np
import struct

FILE = "BASE.bin"
MODEL_FILE = "BASE_MODEL.bin"

WAVE_COUNT = 13
SAMPLES_PER_WAVE = 16

MAGIC = b"PIBASE01"
VERSION = 1

raw = np.fromfile(FILE, dtype="<u2")

if len(raw) % SAMPLES_PER_WAVE != 0:
    raise ValueError("Invalid BASE.bin size")

data = raw.reshape(-1, SAMPLES_PER_WAVE)

waves = [[] for _ in range(WAVE_COUNT)]

for wave in data:
    for sample_index, value in enumerate(wave):
        if (value >> 12) != sample_index:
            raise ValueError("Invalid sample index")

    counter_low = (wave[1] >> 10) & 0b11
    counter_high = (wave[2] >> 10) & 0b11

    phase = (counter_high << 2) | counter_low

    if phase >= WAVE_COUNT:
        raise ValueError(f"Invalid phase: {phase}")

    adc_values = wave & 0x03FF
    waves[phase].append(adc_values)

counts = np.array([len(wave) for wave in waves])

if np.any(counts == 0):
    raise ValueError("Some phases have no data")

BASE_MEAN = np.zeros(
    (WAVE_COUNT, SAMPLES_PER_WAVE),
    dtype=np.float32
)

MIN_NOISE = np.zeros_like(BASE_MEAN)
MAX_NOISE = np.zeros_like(BASE_MEAN)

for phase in range(WAVE_COUNT):
    phase_data = np.array(
        waves[phase],
        dtype=np.float32
    )

    mean = np.mean(phase_data, axis=0)

    BASE_MEAN[phase] = mean
    MIN_NOISE[phase] = np.min(phase_data - mean, axis=0)
    MAX_NOISE[phase] = np.max(phase_data - mean, axis=0)

with open(MODEL_FILE, "wb") as file:
    file.write(struct.pack("<8sHH", MAGIC, VERSION, WAVE_COUNT))
    file.write(BASE_MEAN.astype("<f4").tobytes())
    file.write(MIN_NOISE.astype("<f4").tobytes())
    file.write(MAX_NOISE.astype("<f4").tobytes())

print("Model created")
print(f"File: {MODEL_FILE}")
print(f"Size: {12 + 3 * WAVE_COUNT * SAMPLES_PER_WAVE * 4} bytes")

for i, count in enumerate(counts):
    print(f"Wave {i+1:02d}: {count}")