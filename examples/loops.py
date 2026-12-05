# ==========================================
# CPU123 Example 4: Loop Statements
# ==========================================

# Example 1: For loop.

print("For Loop:")

for i in range(1, 6):
    print(i)


# Example 2: While loop.

print("While Loop:")

counter = 1

while counter <= 5:
    print(counter)
    counter = counter + 1


# Example 3: Sum of first 10 natural numbers.

total = 0

for i in range(1, 11):
    total = total + i

print("Sum of Natural Numbers:")
print(total)


# Example 4: Multiplication table.

number = 5

print("Multiplication Table:")

for i in range(1, 11):
    result = number * i
    print(result)


# Example 5: Nested loops.

print("Nested Loop:")

for i in range(1, 4):

    for j in range(1, 4):

        print(i * j)


# Example 6: Break statement.

print("Break Example:")

for i in range(1, 10):

    if i == 5:
        break

    print(i)


# Example 7: Continue statement.

print("Continue Example:")

for i in range(1, 6):

    if i == 3:
        continue

    print(i)


# Example 8: Factorial using while loop.

number = 5
factorial = 1

counter = 1

while counter <= number:

    factorial = factorial * counter

    counter = counter + 1

print("Factorial:")
print(factorial)