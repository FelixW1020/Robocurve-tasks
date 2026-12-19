

_SPAWNERS = {Door: _spawn_door, Rod: _spawn_rod, Handle: _spawn_handle, Keeper: _spawn_keeper}
_BOUNDS: dict = {}


def _points_of(spec) -> np.ndarray:
    if isinstance(spec, Door):
        return np.vstack([p[0] for p in door_pieces()])
    if isinstance(spec, Rod):
        return np.vstack([p[0] for p in rod_pieces()])
    if isinstance(spec, Handle):
        return np.vstack([p[0] for p in handle_pieces()])
    return np.vstack([p[0] for p in keeper_pieces()])


