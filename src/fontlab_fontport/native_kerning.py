# this_file: src/fontlab_fontport/native_kerning.py
"""Explicit key-master native pairs with a measured history precision boundary."""

from collections.abc import Mapping
from typing import Any

from .errors import UnsupportedCapability
from .groups import PREFIXES, _text
from .kerning import KerningSnapshot, Pair, UnresolvedKerningPair, stage_kerning
from .native_groups import read_groups


def _read(
    package: Any, master: str | None = None
) -> tuple[dict, dict, dict[tuple, UnresolvedKerningPair], dict]:
    pairs = package.kerning() if master is None else package.kerning(master)
    _, routes = read_groups(package, kerning=pairs)
    names = {
        (side, native): name
        for name, (kind, native) in routes.items()
        for side, prefix in enumerate(PREFIXES)
        if kind == "kerning" and name.startswith(prefix)
    }
    values, keys, unresolved = {}, {}, {}
    for native, value in pairs.items():
        pair = []
        key = []
        for side, obj in enumerate((native.left, native.right)):
            key.append((obj.id, obj.mode))
            if obj.mode == "glyphMode":
                pair.append(obj.id)
            elif obj.mode == "groupMode":
                if (side, obj.id) in names:
                    pair.append(names[side, obj.id])
            else:
                raise UnsupportedCapability(
                    "kerning.nativeMapping",
                    f"Unsupported native kerning mode: {obj.mode}",
                )
        if len(pair) == 2:
            pair = tuple(pair)
            values[pair], keys[pair] = value, tuple(key)
        else:
            unresolved[tuple(key)] = UnresolvedKerningPair(
                native.left.id,
                native.right.id,
                master or getattr(package, "master", None),
                value,
                native.left.mode,
                native.right.mode,
            )
    return stage_kerning(values), keys, unresolved, routes


def read_kerning(package: Any, master: str | None = None) -> KerningSnapshot:
    """Read resolved explicit pairs from items(), preserving zero and fractions.

    ``master`` selects ``flPackage.kerning(master)``; None is the current master.
    """
    values, keys, unresolved, _ = _read(package, master)
    return KerningSnapshot(
        values,
        master or getattr(package, "master", None),
        tuple(unresolved.values()),
        keys,
    )


def read_unresolved_kerning(
    package: Any, master: str | None = None
) -> tuple[UnresolvedKerningPair, ...]:
    """Return pairs omitted from read_kerning, with both raw native IDs."""
    return tuple(_read(package, master)[2].values())


def target_master(package: Any) -> str | None:
    """Name font-level kerning's master: the default master, never the UI's current one."""
    name = getattr(package, "defaultMaster", None)
    return name if isinstance(name, str) else None


def _refuse_fraction(master: Any, pair: Pair, value: float) -> None:
    where = f" on {master}" if isinstance(master, str) else ""
    raise UnsupportedCapability(
        "kerning.fractionalHistory",
        f"Kerning{where}: {pair[0]} {pair[1]} = {value:g} is not a whole "
        "number; native kerning history rounds fractional values. "
        "Round that pair first; no changes applied.",
    )


def _check_history_value(master: str | None, pair: Pair, value: float) -> None:
    """History covers even the pairs we cannot address through UFO keys."""
    if type(value) not in (int, float) or not -(2**31) <= value <= 2**31 - 1:
        raise UnsupportedCapability(
            "kerning.nativeMapping",
            f"Kerning on {master or 'current master'}: {pair[0]} {pair[1]} = {value!r} "
            "needs a finite signed 32-bit value",
        )
    if value != int(value):
        _refuse_fraction(master, pair, value)


def _check_other_masters(package: Any, target: str | None) -> None:
    """Native history rounds every master's fractions, so refuse any of them."""
    for name in getattr(package, "masters", ()):
        if name == target:
            continue
        try:
            values, _, unresolved, _ = _read(package, name)
        except (TypeError, ValueError) as error:
            raise UnsupportedCapability(
                "kerning.fractionalHistory",
                f"Kerning on {name}: {error}; no changes applied.",
            ) from error
        for item in unresolved.values():
            _check_history_value(name, (item.left, item.right), item.value)
        for pair, value in values.items():
            if value != int(value):
                _refuse_fraction(name, pair, value)


def _native_pair(package: Any, pair: Pair, routes: dict) -> tuple:
    key = []
    for side, name in enumerate(pair):
        if name.startswith(PREFIXES[side]):
            if name not in routes:
                raise UnsupportedCapability(
                    "kerning.danglingNames", f"Kerning group does not exist: {name}"
                )
            key.append((routes[name][1], "groupMode"))
        else:
            glyph = package.findName(name)
            if glyph is None or glyph.isNull:
                raise UnsupportedCapability(
                    "kerning.danglingNames", f"Kerning glyph does not exist: {name}"
                )
            key.append((name, "glyphMode"))
    if any(not all(33 <= ord(char) <= 126 for char in name) for name, _ in key):
        raise UnsupportedCapability(
            "kerning.nativeMapping",
            "Native kerning names require printable ASCII without spaces",
        )
    return tuple(key)


def _check_snapshot(
    values: Mapping, current: dict, existing: dict, master: str | None
) -> None:
    """Only a pair visible in the caller's original table may be deleted."""
    if isinstance(values, KerningSnapshot):
        if values.master is not None and values.master != master:
            raise UnsupportedCapability(
                "kerning.stale",
                f"Read master {values.master}, write target is {master}",
            )
        changed = {pair for pair, _ in values.original.items() ^ current.items()}
        if values.native_keys is not None:
            changed.update(
                pair
                for pair, key in existing.items()
                if values.native_keys.get(pair) != key
            )
    else:
        changed = current.keys() - values.keys()
    if changed:
        names = ", ".join(f"{left} {right}" for left, right in sorted(changed))
        raise UnsupportedCapability(
            "kerning.stale",
            f"Kerning on {master or 'current master'} changed or was omitted: {names}. "
            "Read the pairs again and edit the returned snapshot. No changes applied.",
        )


def write_kerning(package: Any, values: Mapping, undo_name: str) -> None:
    """Replace resolved explicit pairs after preflight, with first Undo/Redo.

    Native setters and history round fractions, so edits requiring fractional
    history are refused before mutation. Zero entries are seeded nonzero then
    scaled to zero; all nonzero pairs are restored inside the same checkpoint.
    The before/after history protocol adds an extra no-op history row.
    """
    if not _text(undo_name).strip():
        raise ValueError("Undo name must not be blank")
    staged = stage_kerning(values)
    target = target_master(package)
    current, existing, unresolved, routes = _read(package, target)
    desired = {pair: _native_pair(package, pair, routes) for pair in staged}
    _check_other_masters(package, target)
    if staged == current:
        return
    master = target or getattr(package, "master", None)
    for item in unresolved.values():
        _check_history_value(master, (item.left, item.right), item.value)
    for pair, value in (*current.items(), *staged.items()):
        _check_history_value(master, pair, value)
    new_zeros = [
        pair for pair, value in staged.items() if value == 0 and current.get(pair) != 0
    ]
    if new_zeros and unresolved:
        names = ", ".join(f"{p.left} {p.right}" for p in unresolved.values())
        raise UnsupportedCapability(
            "kerning.nativeMapping",
            f"Setting zero would scale unresolved pairs on {master or 'current master'}: "
            f"{names}. No changes applied.",
        )
    _check_snapshot(values, current, existing, master)
    import fontlab

    native = package.kerning() if target is None else package.kerning(target)
    package.checkInitHistoryState(0)
    history = [package, package.mastersContainer(), package.kerningContainer()]
    fontlab.flItems.notifyChangesApplied(undo_name, history)
    for pair in current.keys() - staged.keys():
        native.remove(existing[pair])
    for pair in new_zeros:
        native.set(desired[pair], 1)
    if new_zeros:
        native.scale(0.0)
    for pair, value in staged.items():
        if value != 0 and (new_zeros or pair not in current or current[pair] != value):
            native.set(desired[pair], value)
    native.scale(1.0)
    fontlab.flItems.notifyChangesApplied(undo_name, history)
    applied, _, remaining, _ = _read(package, target)
    if applied != staged or remaining != unresolved:
        raise RuntimeError("Native kerning readback differs from the applied pairs")
