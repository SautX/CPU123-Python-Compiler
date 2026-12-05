# ==========================================
# CPU123 Example 8: IIR Digital Filter
# ==========================================

# IIR filter coefficients.
b0 = 0.5
a1 = -0.5

# Input signal.
input_samples = [
    1.0,
    0.0,
    0.0,
    0.0,
    0.0,
    0.0,
    0.0,
    0.0
]

# Number of samples.
sample_count = 8

# Output signal initialized to zero.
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

# Previous output sample.
previous_output = 0.0

# IIR filtering process.
for n in range(0, sample_count):

    # Read current input sample.
    current_input = input_samples[n]

    # Feedforward operation.
    feedforward = b0 * current_input

    # Feedback operation.
    feedback = a1 * previous_output

    # Calculate current output.
    current_output = (
        feedforward - feedback
    )

    # Store output.
    output_samples[n] = current_output

    # Update feedback history.
    previous_output = current_output


# Display results.
print("IIR Filter Coefficients:")
print(b0)
print(a1)

print("Input Signal:")
print(input_samples)

print("IIR Output:")

for n in range(0, sample_count):

    print(output_samples[n])


# IIR statistics.
print("Number of Samples:")
print(sample_count)

print("IIR Filtering Completed.")