

class _Part(Box):
    def _check(self) -> None:
        if not self.name.isidentifier():
            raise ValueError(f"object name {self.name!r} must be a Python identifier")


@dataclass(frozen=True)
class Door(_Part):
    """Everything fixed: door section, sill, neighbouring door edge, pipe guides, hasp, the cam's keeper pin."""
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = 20.0


@dataclass(frozen=True)
class Rod(_Part):
    """The lock rod with its cam and hub. ``door`` names the :class:`Door` it turns in."""
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = ROD_MASS
    door: str = "door"


@dataclass(frozen=True)
class Handle(_Part):
    """The handle. ``rod`` names the :class:`Rod` whose hub it is pinned to."""
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = HANDLE_MASS
    rod: str = "rod"


@dataclass(frozen=True)
class Keeper(_Part):
    """The hasp's flip keeper. ``door`` names the :class:`Door` whose hasp it is pinned to."""
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = KEEP_MASS
    door: str = "door"


