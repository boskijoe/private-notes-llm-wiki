---
title: Python Basics
tags: [python, programming, learning]
created: 2024-01-15
---

# Python Basics

Python is a high-level, interpreted programming language known for its clean
syntax and readability. It was created by Guido van Rossum and first released
in 1991.

## Key concepts

### Variables and types
Python uses dynamic typing — you don't need to declare a variable's type before
using it. Common types include `int`, `float`, `str`, `bool`, `list`, `dict`.

```python
name = "Alice"
age = 30
scores = [95, 87, 92]
person = {"name": "Alice", "age": 30}
```

### Functions
Functions are defined with the `def` keyword. They can accept parameters and
return values.

```python
def greet(name):
    return f"Hello, {name}!"

print(greet("world"))  # Hello, world!
```

### Control flow
Python uses indentation (4 spaces) to define code blocks.

```python
if age >= 18:
    print("adult")
else:
    print("minor")

for score in scores:
    print(score)
```

## Why I'm learning Python

I want to build local AI tools and automate my note-taking workflow. Python has
excellent libraries for both of these goals.

## Related topics

- [[virtual-environments]] — how to isolate project dependencies
- [[pip-and-packages]] — installing third-party libraries
- [[pathlib]] — working with file paths in Python

## Resources

- Official docs: https://docs.python.org
- Real Python tutorials: https://realpython.com
