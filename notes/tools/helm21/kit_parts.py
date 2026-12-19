

# -- the parts -----------------------------------------------------------------------------------------------------------

class _Part(Box):
    def _check(self) -> None:
        if not self.name.isidentifier():
            raise ValueError(f"object name {self.name!r} must be a Python identifier")


@dataclass(frozen=True)
class Head(_Part):
    quat: tuple = (0.0, 0.0, 0.0, 1.0)


@dataclass(frozen=True)
class Post(_Part):
    quat: tuple = (0.0, 0.0, 0.0, 1.0)


@dataclass(frozen=True)
class Helmet(_Part):
    quat: tuple = (0.0, 0.0, 0.0, 1.0)


@dataclass(frozen=True)
class Link(_Part):
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    before: str = ""            # what its first end is joined to: a helmet (or, for a test rig, a head), or the link before
    after: str = ""             # the buckle half, for the last link
    side: float = 1.0           # +1: the strap on the helmet's left (+y)
    at: tuple = ()              # for a test rig without a helmet: the anchor in the ``before`` body's frame


@dataclass(frozen=True)
class Half(_Part):
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    kind: str = "socket"


@dataclass(frozen=True)
class Prong(_Part):
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    plug: str = ""
    side: float = 1.0


@dataclass(frozen=True)
class KitState(ObjectState):
    """A kit object as the simulator has it; ``pos`` is its own origin (see each class)."""

    joints: dict = field(default_factory=dict)
