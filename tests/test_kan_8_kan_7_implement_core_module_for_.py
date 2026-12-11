"""Unit tests for KAN-8: [KAN-7] Implement core module for Implement: GenAI tool that import PDF and help in QNA from t."""

import pytest

from src.kan_8_kan_7_implement_core_module_for_ import Kan7ImplementCoreModuleForService


def test_kan_8_happy_path() -> None:
    svc = Kan7ImplementCoreModuleForService()
    res = svc.execute({"ok": True})
    assert res["ticket"] == "KAN-8"
    assert res["status"] == "completed"


def test_kan_8_rejects_empty_payload() -> None:
    svc = Kan7ImplementCoreModuleForService()
    with pytest.raises(ValueError, match="empty"):
        svc.execute({})
