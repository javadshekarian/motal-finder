
import os
import sys
import time
import serial

PORT = "/dev/ttyACM0"
BAUD_RATE = 2_000_000

FRAME_SIZE = 24
TARGET_BYTES = 17000 * FRAME_SIZE

OUTPUT_FILE = "BASE.bin"
READ_TIMEOUT = 2.0


def collect_to_file():
    received = 0
    start_time = time.perf_counter()

    try:
        with serial.Serial(
            port=PORT,
            baudrate=BAUD_RATE,
            timeout=READ_TIMEOUT
        ) as ser:

            print(f"Connected: {PORT} @ {BAUD_RATE}")
            print(f"Target: {TARGET_BYTES} bytes")

            # Do not clear the input buffer.
            # Opening the Uno serial port normally resets the board.

            with open(OUTPUT_FILE, "wb") as output:

                while received < TARGET_BYTES:

                    remaining = TARGET_BYTES - received

                    chunk = ser.read(min(1024, remaining))

                    if not chunk:
                        raise TimeoutError(
                            f"No data received for {READ_TIMEOUT} seconds."
                        )

                    output.write(chunk)
                    received += len(chunk)

                    print(
                        f"\rReceived: {received}/{TARGET_BYTES}",
                        end="",
                        flush=True
                    )

    except KeyboardInterrupt:
        print("\nCollection interrupted.")

    except (serial.SerialException, TimeoutError) as exc:
        print(f"\nError: {exc}", file=sys.stderr)

    finally:
        elapsed = time.perf_counter() - start_time

        if os.path.exists(OUTPUT_FILE):
            actual_size = os.path.getsize(OUTPUT_FILE)
        else:
            actual_size = 0

        print(f"\nReceived: {received} bytes")
        print(f"Saved: {actual_size} bytes")
        print(f"Elapsed: {elapsed:.3f} seconds")
        print(f"File: {os.path.abspath(OUTPUT_FILE)}")


if __name__ == "__main__":
    collect_to_file()
