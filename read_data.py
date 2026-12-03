import numpy as np

data = np.fromfile("BASE.bin", dtype="<u2")

zero_indices = np.where(data == 0)[0]

print("Total samples:", len(data))
print("Zero samples:", len(zero_indices))

if len(zero_indices):
    print("First zero index:", zero_indices[0])
    print("Last samples:", data[-30:])