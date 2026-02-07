# Calculator Module

A simple Python calculator module providing basic arithmetic operations.

## Overview

The `calculator.py` module contains four fundamental mathematical functions for performing addition, subtraction, multiplication, and division operations. Each function accepts two numeric arguments and returns the computed result.

## Installation

No installation required. Simply place `calculator.py` in your project directory and import the functions:

python
from calculator import add, subtract, multiply, divide


## Usage

### Functions

#### `add(a, b)`
Adds two numbers together.

**Parameters:**
- `a` (int/float): First number
- `b` (int/float): Second number

**Returns:** Sum of a and b

**Example:**
python
result = add(5, 3)
print(result)  # Output: 8


#### `subtract(a, b)`
Subtracts the second number from the first.

**Parameters:**
- `a` (int/float): Number to subtract from
- `b` (int/float): Number to subtract

**Returns:** Difference of a and b

**Example:**
python
result = subtract(10, 4)
print(result)  # Output: 6


#### `multiply(a, b)`
Multiplies two numbers.

**Parameters:**
- `a` (int/float): First number
- `b` (int/float): Second number

**Returns:** Product of a and b

**Example:**
python
result = multiply(6, 7)
print(result)  # Output: 42


#### `divide(a, b)`
Divides the first number by the second.

**Parameters:**
- `a` (int/float): Numerator
- `b` (int/float): Denominator

**Returns:** Quotient of a divided by b

**Example:**
python
result = divide(20, 4)
print(result)  # Output: 5.0


## Error Handling

### Division by Zero

The `divide()` function includes error handling for division by zero. When attempting to divide by zero, the function will raise a `ZeroDivisionError` exception:

python
try:
    result = divide(10, 0)
except ZeroDivisionError:
    print("Error: Cannot divide by zero")


**Best Practice:** Always wrap division operations in try-except blocks when the denominator value is uncertain or user-provided.

## Complete Example

python
from calculator import add, subtract, multiply, divide

# Basic operations
sum_result = add(15, 25)           # 40
diff_result = subtract(50, 18)     # 32
prod_result = multiply(8, 9)       # 72

# Division with error handling
try:
    quot_result = divide(100, 5)   # 20.0
    print(f"Result: {quot_result}")
except ZeroDivisionError:
    print("Cannot divide by zero")


## License

This module is provided as-is for educational and practical use.
