# ==========================================
# CPU123 Example 3: Conditional Statements
# ==========================================

# Example 1: Positive or negative number.

number = 15

if number > 0:
    print("Positive Number")
elif number < 0:
    print("Negative Number")
else:
    print("Zero")


# Example 2: Even or odd.

number = 24

if number % 2 == 0:
    print("Even Number")
else:
    print("Odd Number")


# Example 3: Grade calculation.

marks = 85

if marks >= 90:
    print("Grade A+")

elif marks >= 80:
    print("Grade A")

elif marks >= 70:
    print("Grade B")

elif marks >= 60:
    print("Grade C")

elif marks >= 40:
    print("Grade D")

else:
    print("Fail")


# Example 4: Nested if.

age = 22
has_identity_card = True

if age >= 18:

    if has_identity_card:
        print("Entry Allowed")

    else:
        print("Identity Card Required")

else:
    print("Entry Not Allowed")


# Example 5: Logical AND.

temperature = 25
humidity = 60

if temperature >= 20 and humidity >= 50:
    print("Comfortable Environment")


# Example 6: Logical OR.

day = 6

if day == 6 or day == 7:
    print("Weekend")

else:
    print("Working Day")


# Example 7: Logical NOT.

is_raining = False

if not is_raining:
    print("Go Outside")

else:
    print("Stay Inside")