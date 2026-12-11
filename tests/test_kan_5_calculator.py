"""Unit tests for KAN-5 CalculatorService."""

import pytest

from src.kan_5_calculator import CalculatorService


def test_calculator_operations() -> None:
    calc = CalculatorService()
    assert calc.add(2, 3) == 5.0
    assert calc.subtract(10, 4) == 6.0
    assert calc.multiply(3, 7) == 21.0
    assert calc.divide(15, 3) == 5.0


def test_calculator_divide_by_zero_raises() -> None:
    calc = CalculatorService()
    with pytest.raises(ValueError, match="zero"):
        calc.divide(10, 0)

# Review fix (KAN-5): write more test cases to support positive and negativ scenarios
