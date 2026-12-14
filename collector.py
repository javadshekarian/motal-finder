
import os
import sys
import time
import serial

PORT = "/dev/ttyACM0"
BAUD_RATE = 2_000_000

FRAME_SIZE = 24
SYNC_MARKER = b"\xA5"
WIRE_FRAME_SIZE = FRAME_SIZE + 1

CAPTURE_DURATION = 5.0

OUTPUT_FILE = "BASE.bin"
READ_TIMEOUT = 0.01


def capture_to_ram(ser):
    """
    Read serial data for exactly CAPTURE_DURATION seconds
    and append raw bytes to RAM without frame processing.
    """

    raw_data = bytearray()

    start_time = time.perf_counter()
    deadline = start_time + CAPTURE_DURATION

    while time.perf_counter() < deadline:

        # Read all currently available bytes.
        # If no bytes are available, wait for one byte.
        chunk = ser.read(ser.in_waiting or 1)

        if chunk:
            raw_data.extend(chunk)

    elapsed = time.perf_counter() - start_time

    return raw_data, elapsed


def find_sync_triplet(data, start):
    """
    Find three consecutive synchronization markers
    separated by exactly WIRE_FRAME_SIZE bytes.

    This makes accidental 0xA5 values inside ADC payload
    much less likely to be mistaken for real markers.
    """

    pos = start
    data_length = len(data)

    while True:

        pos = data.find(SYNC_MARKER, pos)

        if pos == -1:
            return -1

        third_marker = pos + (2 * WIRE_FRAME_SIZE)

        if third_marker >= data_length:
            return -1

        if (
            data[pos + WIRE_FRAME_SIZE] == 0xA5
            and data[third_marker] == 0xA5
        ):
            return pos

        pos += 1


def process_ram_data(raw_data):
    """
    Extract complete and synchronized ADC frames from RAM.

    Only the 24-byte payload of each valid frame is saved.
    Synchronization markers are discarded.
    """

    valid_frames = 0
    discarded_regions = 0

    # Find three consecutive markers to establish synchronization.
    sync_pos = find_sync_triplet(raw_data, 0)

    if sync_pos == -1:
        print("No valid synchronization sequence found.")
        return 0, 0

    # Discard everything before the synchronization point.
    if sync_pos > 0:
        discarded_regions += 1

    # Use the second marker as the current frame boundary.
    current_marker = sync_pos + WIRE_FRAME_SIZE

    with open(OUTPUT_FILE, "wb") as output:

        while True:

            next_marker = current_marker + WIRE_FRAME_SIZE

            # Not enough bytes for another complete frame.
            if next_marker >= len(raw_data):
                break

            # Expected synchronization marker found.
            if raw_data[next_marker] == 0xA5:

                # Extract exactly 24 payload bytes.
                payload_start = current_marker + 1
                payload_end = next_marker

                payload = raw_data[payload_start:payload_end]

                if len(payload) == FRAME_SIZE:
                    output.write(payload)
                    valid_frames += 1

                current_marker = next_marker

            else:
                # Synchronization lost.
                # Search for another valid sequence of three markers.
                new_sync = find_sync_triplet(
                    raw_data,
                    current_marker + 1
                )

                if new_sync == -1:
                    discarded_regions += 1
                    break

                discarded_regions += 1

                # Resume from the second marker of the new sequence.
                current_marker = new_sync + WIRE_FRAME_SIZE

    saved_bytes = valid_frames * FRAME_SIZE

    return valid_frames, discarded_regions


def collect_to_file():

    raw_data = bytearray()
    capture_elapsed = 0.0

    try:

        with serial.Serial(
            port=PORT,
            baudrate=BAUD_RATE,
            timeout=READ_TIMEOUT
        ) as ser:
            print(f"Connected: {PORT} @ {BAUD_RATE}")
            print(f"Capture duration: {CAPTURE_DURATION} seconds")
            print("Capturing raw data into RAM...")

            # Do not clear the input buffer.
            # Opening the Uno serial port normally resets the board.

            raw_data, capture_elapsed = capture_to_ram(ser)

            print("\nCapture completed.")

    except KeyboardInterrupt:
        print("\nCapture interrupted by user.")

    except serial.SerialException as exc:
        print(f"\nSerial error: {exc}", file=sys.stderr)

    if not raw_data:
        print("No data received.")
        return

    # -------------------------------------------------
    # POST-CAPTURE PROCESSING
    # No serial reading happens from this point onward.
    # -------------------------------------------------

    print("\nProcessing RAM data...")

    processing_start = time.perf_counter()

    valid_frames, discarded_regions = process_ram_data(raw_data)

    processing_elapsed = time.perf_counter() - processing_start

    actual_size = os.path.getsize(OUTPUT_FILE)

    print("\n========== RESULTS ==========")

    print(f"Raw bytes in RAM: {len(raw_data)}")
    print(f"Capture time: {capture_elapsed:.3f} seconds")

    print(f"Valid frames: {valid_frames}")
    print(f"Saved payload bytes: {actual_size}")

    print(f"Discarded regions: {discarded_regions}")
    print(f"Processing time: {processing_elapsed:.3f} seconds")

    print(f"File: {os.path.abspath(OUTPUT_FILE)}")

    print("=============================")


if __name__ == "__main__":
    collect_to_file()
