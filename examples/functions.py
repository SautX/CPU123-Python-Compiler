# ==========================================
# CPU123 Example 5: Functions
# ==========================================

# Example 1: Simple function.

def greet():
    print("Hello from CPU123 Function!")


greet()


# Example 2: Function with parameters.

def add(a, b):

    result = a + b

    return result


sum_result = add(10, 20)

print("Addition:")
print(sum_result)


# Example 3: Subtraction.

def subtract(a, b):

    return a - b


difference = subtract(50, 20)

print("Subtraction:")
print(difference)


# Example 4: Multiplication.

def multiply(a, b):

    return a * b


product = multiply(5, 6)

print("Multiplication:")
print(product)


# Example 5: Even or odd function.

def check_even(number):

    if number % 2 == 0:
        return True

    else:
        return False


result = check_even(24)

print("Is Even:")
print(result)


# Example 6: Maximum of two numbers.

def maximum(a, b):

    if a > b:
        return a

    else:
        return b


largest = maximum(100, 200)

print("Maximum:")
print(largest)


# Example 7: Factorial function.

def factorial(number):

    result = 1

    for i in range(1, number + 1):

        result = result * i

    return result


factorial_result = factorial(5)

print("Factorial:")
print(factorial_result)


# Example 8: Recursive function.

def fibonacci(number):

    if number <= 1:
        return number

    return fibonacci(number - 1) + fibonacci(number - 2)


fib_result = fibonacci(7)

print("Fibonacci:")
print(fib_result)