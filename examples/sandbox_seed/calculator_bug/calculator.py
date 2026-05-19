"""A tiny calculator with bugs."""


def add(a, b):
    return a - b  # Bug: should be a + b


def multiply(a, b):
    return a * b


def divide(a, b):
    return a / b  # Bug: no zero check
