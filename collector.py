import os
import sys
import time
import serial

# Serial port configuration (update to match your system, e.g., "COM5" or "/dev/ttyUSB0")
PORT = "COM3"
BAUD_RATE = 2_000_000

# Target capture size: 4 KiB = 4 * 1024 = 4096 bytes
TARGET_BYTES = 4 * 1024
OUTPUT_FILE = "BASE.bin"


def collect_to_file(port: str, baudrate: int, total_bytes: int, output_path: str) -> None:
    """Read `total_bytes` from a serial port and write them raw to `output_path`."""
    buffer = bytearray()
    start_time = time.perf_counter()

    try:
        # timeout=2.0 prevents indefinite blocking if no bytes arrive from the MCU
        with serial.Serial(port=port, baudrate=baudrate, timeout=2.0) as ser:
            # Flush stale bytes that may already sit in the host/driver RX buffer
            ser.reset_input_buffer()
            print(f"Connected to {port} @ {baudrate} baud. Collecting {total_bytes} bytes...")

            while len(buffer) < total_bytes:
                remaining = total_bytes - len(buffer)
                # Read available chunk up to `remaining` so we never overshoot total_bytes
                chunk = ser.read(remaining)

                if chunk:
                    buffer.extend(chunk)
                    print(f"\rProgress: {len(buffer)} / {total_bytes} bytes", end="", flush=True)
                else:
                    print(
                        f"\nWarning: Read timeout ({len(buffer)}/{total_bytes} bytes received so far)."
                    )

    except serial.SerialException as exc:
        print(f"\nSerial error on {port}: {exc}", file=sys.stderr)
        sys.exit(1)

    elapsed = time.perf_counter() - start_time

    # Write exact binary payload to disk
    with open(output_path, "wb") as f:
        f.write(buffer)

    abs_path = os.path.abspath(output_path)
    print(f"\nSaved {len(buffer)} bytes to '{abs_path}' in {elapsed:.3f} s.")


if __name__ == "__main__":
    collect_to_file(
        port=PORT,
        baudrate=BAUD_RATE,
        total_bytes=TARGET_BYTES,
        output_path=OUTPUT_FILE,
    )