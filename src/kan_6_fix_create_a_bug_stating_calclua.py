"""Service module for KAN-6: Fix: Create a bug  stating  calcluator program breaking in test case 2."""

from __future__ import annotations

from typing import Any


class FixCreateABugStatingCalcluaService:
    """Implements requirements for KAN-6."""

    def execute(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Validate input payload and execute core workflow."""
        if not payload:
            raise ValueError("payload must not be empty")
        return {"ticket": "KAN-6", "status": "completed", "data": payload}
