"""Unit tests for KAN-6: Fix: Create a bug  stating  calcluator program breaking in test case 2."""

import pytest

from src.kan_6_fix_create_a_bug_stating_calclua import FixCreateABugStatingCalcluaService


def test_kan_6_happy_path() -> None:
    svc = FixCreateABugStatingCalcluaService()
    res = svc.execute({"ok": True})
    assert res["ticket"] == "KAN-6"
    assert res["status"] == "completed"


def test_kan_6_rejects_empty_payload() -> None:
    svc = FixCreateABugStatingCalcluaService()
    with pytest.raises(ValueError, match="empty"):
        svc.execute({})
