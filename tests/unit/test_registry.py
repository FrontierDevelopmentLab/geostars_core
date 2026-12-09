"""Unit tests for geostars_core.core.registry."""

from __future__ import annotations

import pytest

from geostars_core.core.errors import RegistryError
from geostars_core.core.registry import ComponentRegistry


def test_register_lookup_and_order() -> None:
    reg = ComponentRegistry[int]("operator")
    reg.register("beta", 2)
    reg.register("alpha", 1)

    assert len(reg) == 2
    assert "alpha" in reg
    assert "gamma" not in reg
    assert reg.get("alpha") == 1
    assert reg.names() == ("alpha", "beta")
    assert list(reg) == ["alpha", "beta"]
    assert reg.items() == (("alpha", 1), ("beta", 2))


def test_duplicate_and_overwrite() -> None:
    reg = ComponentRegistry[str]("validator")
    reg.register("v1", "first")

    with pytest.raises(RegistryError, match="already registered"):
        reg.register("v1", "second")

    reg.register("v1", "second", overwrite=True)
    assert reg.get("v1") == "second"


def test_decorator_copy_and_unregister() -> None:
    reg = ComponentRegistry[object]("node")

    @reg.decorator("custom")
    class _Sample:
        pass

    cloned = reg.copy()
    cloned.unregister("custom")

    assert "custom" in reg
    assert "custom" not in cloned

    with pytest.raises(RegistryError, match="Unknown node"):
        cloned.get("custom")

    with pytest.raises(RegistryError, match="empty name"):
        reg.register("   ", object())
