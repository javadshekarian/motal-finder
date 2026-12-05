import serial
import struct

ser = serial.Serial('/dev/ttyACM0', 2_000_000, timeout=2)

while True:
    packet = ser.read(32)

    if len(packet) != 32:
        continue

    values = struct.unpack('<16H', packet)

    values = [v & 0x0FFF for v in values]

    print(values)