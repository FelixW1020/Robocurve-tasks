# -- the parts -----------------------------------------------------------------------------------------------------------

class _Part(Box):
    def _check(self) -> None:
        if not self.name.isidentifier():
            raise ValueError(f"object name {self.name!r} must be a Python identifier")


@dataclass(frozen=True)
class Outlet(_Part):
    """The fixed outlet. ``drop``: its face's height above the table; ``post``: how far along its x the post stands."""
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = 5.0
    drop: float = 0.21
    post: float = 0.30


@dataclass(frozen=True)
class Elbow(_Part):
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = ELBOW_MASS


@dataclass(frozen=True)
class Gasket(_Part):
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = GASKET_MASS


@dataclass(frozen=True)
class Half(_Part):
    """One half of the clamp: ``which`` is ``held`` or ``swing``; a swing half names the ``held`` half it hinges on."""
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = HALF_MASS
    which: str = "held"
    held: str = ""


@dataclass(frozen=True)
class Bolt(_Part):
    """The swing bolt, pivoted on the ``swing`` half's lug."""
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = BOLT_MASS
    swing: str = ""


@dataclass(frozen=True)
class Nut(_Part):
    """The wing nut on ``bolt``."""
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = NUT_MASS
    bolt: str = ""


def pieces_of(spec) -> list:
    if isinstance(spec, Outlet):
        return outlet_pieces(float(spec.drop), float(spec.post))
    if isinstance(spec, Elbow):
        return elbow_pieces()
    if isinstance(spec, Gasket):
        return gasket_pieces()
    if isinstance(spec, Half):
        return half_pieces(spec.which)
    if isinstance(spec, Bolt):
        return bolt_pieces()
    return nut_pieces()


