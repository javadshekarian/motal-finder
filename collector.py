import os
import sys
import time
import serial

PORT = "/dev/ttyACM0"
BAUD_RATE = 1_000_000

PAYLOAD_SIZE = 24
FRAME_END_MARKER = 0xA5
FRAME_SIZE = PAYLOAD_SIZE + 1

TARGET_FRAMES = 17_000
TARGET_BYTES = TARGET_FRAMES * PAYLOAD_SIZE

OUTPUT_FILE = "Base.bin"
READ_TIMEOUT = 2.0

def read_exactly(ser, size):
    data = bytearray()

    while len(data) < size:
        chunk = ser.read(size - len(data))

        if not chunk:
            if not data:
                raise TimeoutError(
                    f"No Data Received For {READ_TIMEOUT} Seconds."
                )

            raise TimeoutError(
                f"Incomlete Frame: Receive {len(data)}/{size} Byte "
                f"Before Timeout."
            )

        data.extend(chunk)

    return bytes(data)

def collect_to_file():
    received_frames = 0
    received_bytes = 0

    start_time = time.perf_counter()

    try:
        while serial.Serial(
            port=PORT,
            baudrate=BAUD_RATE,
            timeout=READ_TIMEOUT
        ) as ser:
            print(f"Connected: {PORT} @ {BAUD_RATE}")
            print(f"Frame size: {FRAME_SIZE} bytes")
            print(f"Payload size: {PAYLOAD_SIZE} bytes")
            print(f"End marker: 0x{FRAME_END_MARKER:02X}")
            print(f"Target: {TARGET_FRAMES} frames")
            print(f"Output size: {TARGET_BYTES} bytes")

            with open(OUTPUT_FILE, "wb") as output:
                while received_frames < TARGET_FRAMES:
                    frame = read_exactly(ser, FRAME_SIZE)
                    marker = frame[PAYLOAD_SIZE]
                    if marker != FRAME_END_MARKER:
                        raise RuntimeError(
                            f"Invalid end marker in frame "
                            f"{received_frames + 1}: "
                            f"expected 0x{FRAME_END_MARKER:02X}, "
                            f"received 0x{marker:02X}."
                        )

                    
