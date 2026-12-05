# ==========================================
# CPU123 Example 6: Arrays and Lists
# ==========================================

# Example 1: Array creation.

numbers = [10, 20, 30, 40, 50]

print("Original Array:")
print(numbers)


# Example 2: Array indexing.

first = numbers[0]
second = numbers[1]
last = numbers[4]

print("First Element:")
print(first)

print("Second Element:")
print(second)

print("Last Element:")
print(last)


# Example 3: Updating an element.

numbers[2] = 100

print("Updated Array:")
print(numbers)


# Example 4: Array traversal.

print("Array Elements:")

for i in range(0, 5):

    print(numbers[i])


# Example 5: Array sum.

total = 0

for i in range(0, 5):

    total = total + numbers[i]

print("Array Sum:")
print(total)


# Example 6: Find maximum element.

maximum = numbers[0]

for i in range(1, 5):

    if numbers[i] > maximum:

        maximum = numbers[i]

print("Maximum Element:")
print(maximum)


# Example 7: Find minimum element.

minimum = numbers[0]

for i in range(1, 5):

    if numbers[i] < minimum:

        minimum = numbers[i]

print("Minimum Element:")
print(minimum)


# Example 8: Linear search.

search_value = 40

found = False

for i in range(0, 5):

    if numbers[i] == search_value:

        found = True
        break


if found:
    print("Element Found")

else:
    print("Element Not Found")


# Example 9: Two-dimensional array.

matrix = [
    [1, 2, 3],
    [4, 5, 6],
    [7, 8, 9]
]

print("Matrix Elements:")

for i in range(0, 3):

    for j in range(0, 3):

        print(matrix[i][j])


# Example 10: Matrix diagonal sum.

diagonal_sum = 0

for i in range(0, 3):

    diagonal_sum = diagonal_sum + matrix[i][i]

print("Diagonal Sum:")
print(diagonal_sum)