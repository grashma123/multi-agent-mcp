from tools import execute_python_code

code = """
a = 10
b = 20

print("Sum:", a + b)
print("Product:", a * b)
"""

result = execute_python_code(code)

print("Execution Result:")
print(result)