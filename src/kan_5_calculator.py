"""Calculator service implementing KAN-5: Implement: Create a calculator application."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CalculatorService:
    """Type-safe arithmetic service with explicit validation."""

    def add(self, a: float, b: float) -> float:
        """Return the sum of ``a`` and ``b``."""
        return float(a) + float(b)

    def subtract(self, a: float, b: float) -> float:
        """Return ``a - b``."""
        return float(a) - float(b)

    def multiply(self, a: float, b: float) -> float:
        """Return the product of ``a`` and ``b``."""
        return float(a) * float(b)

    def divide(self, a: float, b: float) -> float:
        """Return ``a / b``, raising ValueError on division by zero."""
        if float(b) == 0.0:
            raise ValueError("Cannot divide by zero")
        return float(a) / float(b)
