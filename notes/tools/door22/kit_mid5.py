

def _rule(environment) -> None:
    """The kit's one force law, applied for the coming control step: the door seal's push-back on each rod."""
    for rod in (n for n, s in _SPECS.items() if isinstance(s, Rod) and n in _PATHS):
        try:
            _, rq = _rel(environment, rod)
        except Exception:                            # noqa: BLE001
            continue
        r = _rotation(rq)
        theta = -math.degrees(math.atan2(r[1, 0], r[0, 0]))
        _wrench(environment, rod, (0.0, 0.0, -seal_torque(theta)))


