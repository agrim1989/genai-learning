"""Unit tests for KAN-6: Calcluator program breaking in test case 2."""

import pytest

from src.kan_6_calcluator_program_breaking_in_t import CalcluatorProgramBreakingInTService


def test_kan_6_happy_path() -> None:
    svc = CalcluatorProgramBreakingInTService()
    res = svc.execute({"ok": True})
    assert res["ticket"] == "KAN-6"
    assert res["status"] == "completed"


def test_kan_6_rejects_empty_payload() -> None:
    svc = CalcluatorProgramBreakingInTService()
    with pytest.raises(ValueError, match="empty"):
        svc.execute({})
