import serial
import time
import struct

PORT = "/dev/ttyACM0"
BAUD = 1000000
CAPTURE_SECONDS = 2.0

ser = serial.Serial(PORT, BAUD, timeout=0.01)
ser.reset_input_buffer()

data = bytearray()
start = time.perf_counter()

while time.perf_counter() - start < CAPTURE_SECONDS:
    count = ser.in_waiting

    if count:
        data.extend(ser.read(count))

ser.close()

data = data[:len(data) // 2 * 2]

samples = struct.unpack("<" + "H" * (len(data) // 2), data)

samples = [sample & 0x0FFF for sample in samples]

with open("BASE.bin", "wb") as f:
    f.write(struct.pack("<" + "H" * len(samples), *samples))

print(f"Samples: {len(samples)}")
print(f"Duration: {CAPTURE_SECONDS} seconds")
print(f"File size: {len(samples) * 2} bytes")
print("Saved: BASE.bin")