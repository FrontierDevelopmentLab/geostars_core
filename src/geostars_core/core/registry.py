"""Generic typed component registry (stdlib-only)."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Generic, TypeVar

from geostars_core.core.errors import RegistryError

T = TypeVar("T")


class ComponentRegistry(Generic[T]):
    """Type-safe named registry for pluggable nodes, validators, and backends."""

    def __init__(self, kind: str = "component") -> None:
        self._kind = kind
        self._items: dict[str, T] = {}

    @property
    def kind(self) -> str:
        """Human-readable label describing the registered component category."""
        return self._kind

    def register(self, name: str, component: T, *, overwrite: bool = False) -> T:
        """Register a component under ``name``."""
        normalized = name.strip()
        if not normalized:
            raise RegistryError(f"Cannot register {self._kind} with an empty name.")
        if normalized in self._items and not overwrite:
            raise RegistryError(f"{self._kind.capitalize()} '{normalized}' is already registered.")
        self._items[normalized] = component
        return component

    def decorator(self, name: str, *, overwrite: bool = False) -> Callable[[T], T]:
        """Return a decorator registering a class or callable under ``name``."""

        def _wrap(component: T) -> T:
            return self.register(name, component, overwrite=overwrite)

        return _wrap

    def get(self, name: str) -> T:
        """Retrieve a component by ``name``, raising ``RegistryError`` if absent."""
        try:
            return self._items[name]
        except KeyError as exc:
            available = ", ".join(sorted(self._items)) or "<none>"
            raise RegistryError(
                f"Unknown {self._kind} '{name}'. Registered {self._kind}s: {available}."
            ) from exc

    def unregister(self, name: str) -> None:
        """Remove ``name`` from the registry."""
        if name not in self._items:
            raise RegistryError(f"Cannot unregister unknown {self._kind} '{name}'.")
        del self._items[name]

    def names(self) -> tuple[str, ...]:
        """Return registered component names in deterministic sorted order."""
        return tuple(sorted(self._items))

    def items(self) -> tuple[tuple[str, T], ...]:
        """Return ``(name, component)`` pairs sorted by name."""
        return tuple(sorted(self._items.items(), key=lambda pair: pair[0]))

    def copy(self) -> ComponentRegistry[T]:
        """Create a shallow copy of this registry for isolated extension or testing."""
        cloned = ComponentRegistry[T](kind=self._kind)
        cloned._items = dict(self._items)
        return cloned

    def __contains__(self, name: object) -> bool:
        return isinstance(name, str) and name in self._items

    def __len__(self) -> int:
        return len(self._items)

    def __iter__(self) -> Iterator[str]:
        return iter(self.names())
