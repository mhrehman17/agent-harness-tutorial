"""Tests for calculator.py. Run with: python test_calculator.py"""

from calculator import add, divide, multiply


def test_add():
    assert add(2, 3) == 5, f"add(2, 3) returned {add(2, 3)}, expected 5"


def test_multiply():
    assert multiply(4, 5) == 20, (
        f"multiply(4, 5) returned {multiply(4, 5)}, expected 20"
    )


def test_divide():
    assert divide(10, 2) == 5
    try:
        divide(1, 0)
    except ZeroDivisionError:
        pass
    else:
        raise AssertionError("divide(1, 0) should raise ZeroDivisionError")


if __name__ == "__main__":
    test_add()
    test_multiply()
    test_divide()
    print("All tests passed!")
