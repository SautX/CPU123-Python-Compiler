# ==========================================
# CPU123 Example 7: FIR Digital Filter
# ==========================================

# FIR filter coefficients.
coefficients = [
    0.25,
    0.25,
    0.25,
    0.25
]

# Input signal.
input_samples = [
    1.0,
    2.0,
    3.0,
    4.0,
    5.0,
    6.0,
    7.0,
    8.0
]

# Number of coefficients.
tap_count = 4

# Input history buffer.
history = [
    0.0,
    0.0,
    0.0,
    0.0
]

# Output array.
output_samples = [
    0.0,
    0.0,
    0.0,
    0.0,
    0.0,
    0.0,
    0.0,
    0.0
]

# Total number of samples.
sample_count = 8


# FIR filtering process.
for n in range(0, sample_count):

    # Shift previous samples.
    for k in range(tap_count - 1, 0, -1):

        history[k] = history[k - 1]

    # Insert current sample.
    history[0] = input_samples[n]

    # Initialize accumulator.
    accumulator = 0.0

    # Multiply-Accumulate operation.
    for k in range(0, tap_count):

        product = coefficients[k] * history[k]

        accumulator = accumulator + product

    # Store output sample.
    output_samples[n] = accumulator


# Display results.
print("FIR Filter Coefficients:")
print(coefficients)

print("Input Signal:")
print(input_samples)

print("FIR Output:")

for n in range(0, sample_count):

    print(output_samples[n])


# FIR statistics.
print("Number of Samples:")
print(sample_count)

print("Number of Taps:")
print(tap_count)

print("FIR Filtering Completed.")