# this_file: tests/test_native_kerning.py
"""Native pair routing and complete validation before history or mutation."""

import sys
from types import SimpleNamespace

import pytest
from ufoLib2 import Font

from fontlab_fontport.host import NativeFontBackend
from fontlab_fontport.interchange import ExportSession
from fontlab_fontport.kerning_edit import edit_kerning
from fontlab_fontport.live import RFont
from fontlab_fontport.memory import UFOBackend
from fontlab_fontport.native_groups import read_groups, write_groups
from fontlab_fontport.native_kerning import (
    read_kerning,
    read_unresolved_kerning,
    target_master,
    write_kerning,
)


class NativePairs:
    def __init__(self):
        self.groups = {
            "Left": (["A"], "KernLeft"),
            "public.kern2.Right": (["V"], "KernRight"),
        }
        self.pairs = {(("Left", "groupMode"), ("public.kern2.Right", "groupMode")): -82}
        self.writes = []

    def items(self):
        return [
            (
                SimpleNamespace(
                    left=SimpleNamespace(id=k[0][0], mode=k[0][1]),
                    right=SimpleNamespace(id=k[1][0], mode=k[1][1]),
                ),
                v,
            )
            for k, v in self.pairs.items()
        ]

    def set(self, key, value):
        self.writes.append((key, value))
        if value == 0:
            self.pairs.pop(key, None)
        else:
            self.pairs[key] = value

    def remove(self, key):
        self.writes.append((key, None))
        self.pairs.pop(key, None)

    def scale(self, factor):
        self.pairs = {key: value * factor for key, value in self.pairs.items()}


@pytest.fixture
def native(monkeypatch):
    kern, events = NativePairs(), []
    package = SimpleNamespace(
        fgPackage=SimpleNamespace(groups={}),
        kerning=lambda: kern,
        findName=lambda name: SimpleNamespace(isNull=name not in {"A", "V"}),
        checkInitHistoryState=lambda index: events.append(("init", index)),
        mastersContainer=lambda: "masters",
        kerningContainer=lambda: "kerning",
    )
    monkeypatch.setitem(
        sys.modules,
        "fontlab",
        SimpleNamespace(
            flItems=SimpleNamespace(
                notifyChangesApplied=lambda name, objects: events.append(
                    (name, objects)
                )
            )
        ),
    )
    return package, kern, events


def test_native_read_maps_raw_and_prefixed_class_names_by_side(native):
    p, _, _ = native
    assert read_kerning(p) == {("public.kern1.Left", "public.kern2.Right"): -82}


def test_native_batch_preserves_explicit_zero_and_integer_value(native):
    p, kern, events = native
    values = {("public.kern1.Left", "public.kern2.Right"): -11, ("A", "V"): 0}
    write_kerning(p, values, "B07 batch")
    assert read_kerning(p) == values
    assert kern.pairs[(("A", "glyphMode"), ("V", "glyphMode"))] == 0
    assert len(events) == 3 and events[0] == ("init", 0)
    assert events[1] == events[2], "one before/after protocol encloses the whole batch"
    assert events[1][1] == [p, "masters", "kerning"]
    assert len(kern.writes) == 2


def test_native_remove_drops_only_pairs_and_identical_batch_is_a_noop(native):
    p, kern, events = native
    before = read_kerning(p)
    write_kerning(p, before, "unchanged")
    assert not events and not kern.writes
    before.clear()
    write_kerning(p, before, "delete")
    assert read_kerning(p) == {} and len(kern.writes) == 1
    assert len(kern.groups) == 2, "class definitions must survive pair removal"


@pytest.mark.parametrize(
    "values",
    [
        {("A", "V"): -4, ("missing", "V"): 0},
        {("A", "V"): -4, ("public.kern1.Missing", "V"): 0},
        {("A", "V"): float("nan")},
        {("public.kern2.Right", "V"): -2},
        {("A", "V"): -81.5},
        {("A", "V"): 2**31},
    ],
)
def test_native_bad_batch_does_not_create_history_or_partial_pairs(native, values):
    p, kern, events = native
    before = dict(kern.pairs)
    with pytest.raises((TypeError, ValueError, NotImplementedError)):
        write_kerning(p, values, "refuse")
    assert kern.pairs == before and not kern.writes and not events


def test_native_existing_fractional_values_are_read_exactly_but_not_rewritten(native):
    p, kern, events = native
    key = next(iter(kern.pairs))
    kern.pairs[key] = -81.5
    assert read_kerning(p)[("public.kern1.Left", "public.kern2.Right")] == -81.5
    write_kerning(p, read_kerning(p), "unchanged fraction")
    assert not kern.writes and not events
    with pytest.raises(NotImplementedError, match="fractional"):
        write_kerning(p, {("A", "V"): -12}, "would round history")
    assert kern.pairs[key] == -81.5 and not kern.writes and not events


def test_native_fractional_refusal_names_the_pair_and_value(native):
    p, kern, events = native
    key = next(iter(kern.pairs))
    kern.pairs[key] = -81.5
    with pytest.raises(NotImplementedError) as caught:
        write_kerning(p, {("A", "V"): -12}, "would round history")
    text = str(caught.value)
    assert (
        "public.kern1.Left public.kern2.Right = -81.5 is not a whole number" in text
    ), text
    assert "no changes applied" in text, text
    assert not kern.writes and not events


def test_native_fractional_refusal_when_master_known_then_names_it(native):
    p, _kern, _ = native
    p.master = "Bold"
    with pytest.raises(NotImplementedError, match=r"Kerning on Bold: A V = 0\.5 "):
        write_kerning(p, {("A", "V"): 0.5}, "staged fraction")


def test_native_unsupported_pair_mode_is_never_guessed_as_a_glyph(native):
    p, kern, _ = native
    kern.pairs = {(("A", "unknownMode"), ("V", "glyphMode")): 2}
    with pytest.raises(NotImplementedError, match="mode"):
        read_kerning(p)


MISSING_RIGHT = (("lslash", "glyphMode"), ("R_lslash", "groupMode"))


def test_native_fake_zero_erases_and_absent_remove_is_harmless():
    kern = NativePairs()
    key = next(iter(kern.pairs))
    kern.set(key, 0)
    assert key not in kern.pairs
    kern.remove(key)
    assert not kern.pairs


@pytest.mark.parametrize("repair", [True, False])
def test_stale_native_write_refuses_newly_visible_pair_before_history(native, repair):
    p, kern, events = native
    if repair:
        kern.pairs[MISSING_RIGHT] = 56
    values = read_kerning(p)
    if repair:
        kern.groups["R_lslash"] = (["V"], "KernRight")
    else:
        kern.pairs[(("A", "glyphMode"), ("V", "glyphMode"))] = -47
    before = dict(kern.pairs)
    values["public.kern1.Left", "public.kern2.Right"] = -90
    with pytest.raises(NotImplementedError, match="R_lslash" if repair else "A V"):
        write_kerning(p, values, "Stale edit")
    assert kern.pairs == before and not events and not kern.writes


def test_font_apply_refuses_blind_deletion_but_allows_explicit_delete(native):
    p, kern, events = native
    backend = NativeFontBackend.__new__(NativeFontBackend)
    backend._package = lambda: p
    pairs = RFont(backend).kerning
    stale = dict(pairs.items())
    kern.pairs[(("A", "glyphMode"), ("V", "glyphMode"))] = -47
    with pytest.raises(NotImplementedError, match="A V"):
        pairs.apply(stale)
    assert not events and not kern.writes
    edited = edit_kerning(
        dict(pairs.items()), "delete", ("A", "V"), groups={}, glyphs=()
    )
    pairs.apply(edited)
    assert dict(pairs.items()) == stale
    pairs.clear()
    assert not kern.pairs


def test_unresolved_sides_distinguish_same_name_glyph_and_group(native):
    p, kern, _ = native
    kern.pairs[(("A", "groupMode"), ("A", "glyphMode"))] = 42
    (pair,) = read_unresolved_kerning(p)
    assert pair.left == pair.right == "A"
    assert (pair.left_mode, pair.right_mode) == ("groupMode", "glyphMode")


def test_stale_snapshot_rejects_different_raw_pair_with_same_public_name(native):
    p, kern, events = native
    old = next(iter(kern.pairs))
    new = (("public.kern1.Left", "groupMode"), old[1])
    kern.pairs[new] = kern.pairs[old]
    snapshot = read_kerning(p)
    kern.groups["public.kern1.Left"] = kern.groups.pop("Left")
    assert read_kerning(p) == snapshot
    snapshot.clear()
    with pytest.raises(NotImplementedError, match=r"public\.kern1\.Left"):
        write_kerning(p, snapshot, "Changed native identity")
    assert kern.pairs == {old: -82, new: -82} and not events


def test_chained_edits_compare_with_original_read(native):
    p, _, _ = native
    pair = ("A", "V")
    first = edit_kerning(read_kerning(p), "apply", pair, -20, groups={}, glyphs=pair)
    second = edit_kerning(first, "apply", pair, -30, groups={}, glyphs=pair)
    write_kerning(p, second, "Two edits")
    assert first[pair] == -20 and read_kerning(p)[pair] == -30


def test_native_read_edit_write_preserves_unmapped_pair(native):
    p, kern, _ = native
    p.master = "Medium"
    kern.pairs[MISSING_RIGHT] = 56
    kern.pairs[(("A", "glyphMode"), ("V", "glyphMode"))] = 0
    pairs = read_kerning(p)
    good = ("public.kern1.Left", "public.kern2.Right")
    assert pairs == {good: -82, ("A", "V"): 0}
    assert read_unresolved_kerning(p) == (
        ("lslash", "R_lslash", "Medium", 56, "glyphMode", "groupMode"),
    )
    pairs[good] = -90
    write_kerning(p, pairs, "Edit resolved pair")
    assert read_kerning(p) == pairs
    assert kern.pairs[MISSING_RIGHT] == 56
    assert all(key != MISSING_RIGHT for key, _ in kern.writes)
    remaining = read_kerning(p)
    remaining.clear()
    write_kerning(p, remaining, "Clear resolved pairs")
    assert kern.pairs == {MISSING_RIGHT: 56}


def test_native_new_zero_refuses_before_scaling_unmapped_pairs(native):
    p, kern, events = native
    kern.pairs[MISSING_RIGHT] = 56
    kern.pairs[(("L_h", "groupMode"), ("V", "glyphMode"))] = -2
    before = dict(kern.pairs)
    with pytest.raises(NotImplementedError) as caught:
        write_kerning(p, {("A", "V"): 0}, "Would scale everything")
    assert "lslash R_lslash" in str(caught.value) and "L_h V" in str(caught.value)
    assert kern.pairs == before and not events and not kern.writes


def test_native_replacing_unrelated_kerning_class_preserves_unmapped_pair(
    native, monkeypatch
):
    p, kern, _ = native
    kern.pairs[MISSING_RIGHT] = 56
    before = dict(kern.pairs)

    class Groups(dict):
        def asDict(self):
            return dict(self)

    def delete_group(name, *, deleteDependentKerningPairs):
        assert not deleteDependentKerningPairs
        del kern.groups[name]

    def add_group(name, members, *, kernMode):
        kern.groups[name] = (members, kernMode)
        return True

    p.fgPackage.groups = Groups()
    kern.groups = Groups(kern.groups)
    kern.keys = lambda: [pair for pair, _ in kern.items()]
    kern.deleteGroup, kern.addGroup = delete_group, add_group
    gate = SimpleNamespace(fgGroup=lambda name, *_: SimpleNamespace(name=name))
    monkeypatch.setitem(sys.modules, "fontgate", gate)
    monkeypatch.setitem(sys.modules, "fontpr", SimpleNamespace())
    kern.groups["Old"] = (["V"], "KernLeft")
    groups, _ = read_groups(p)
    groups["public.kern1.New"] = groups.pop("public.kern1.Old")
    write_groups(p, groups, "Rename unrelated class")
    assert read_groups(p)[0] == groups
    assert kern.pairs == before and not kern.writes


def test_ufo_export_omits_only_unmapped_pairs(native, tmp_path):
    p, kern, _ = native
    kern.pairs[MISSING_RIGHT] = 56
    source = NativeFontBackend.__new__(NativeFontBackend)
    source._package = lambda: p
    backend = UFOBackend(Font())
    backend.get_groups = source.get_groups
    backend.get_kerning = source.get_kerning
    session = ExportSession(backend)
    list(session.steps())
    reopened = Font.open(session.save(tmp_path / "Pairs.ufo"))
    assert dict(reopened.kerning) == {("public.kern1.Left", "public.kern2.Right"): -82}
    assert kern.pairs[MISSING_RIGHT] == 56 and not kern.writes


def test_native_ignored_setter_cannot_report_success(native):
    p, kern, _ = native
    kern.set = lambda key, value: None
    with pytest.raises(RuntimeError, match="readback"):
        write_kerning(p, {**read_kerning(p), ("A", "V"): -12}, "ignored native setter")


def test_native_bad_history_label_fails_before_any_mutation(native):
    p, kern, events = native
    with pytest.raises(ValueError, match="blank"):
        write_kerning(p, {}, "  ")
    assert len(kern.pairs) == 1 and not kern.writes and not events


@pytest.mark.parametrize("name", ["glyph Ω", "has space", "bad\x7f"])
def test_native_unrepresentable_existing_glyph_name_is_refused_before_history(
    native, name
):
    p, kern, events = native
    p.findName = lambda key: SimpleNamespace(isNull=False)
    before = dict(kern.pairs)
    with pytest.raises(NotImplementedError, match="name"):
        write_kerning(p, {(name, "V"): -12}, "unsupported native name")
    assert kern.pairs == before and not kern.writes and not events


@pytest.fixture
def masters(native):
    """Package whose current master (Bold) differs from its default (Light)."""
    p, _, events = native
    per = {"Light": NativePairs(), "Bold": NativePairs()}
    calls = []

    def kerning(*master):
        calls.append(master)
        return per[master[0] if master else "Bold"]

    p.kerning, p.master = kerning, "Bold"
    p.defaultMaster, p.masters = "Light", ("Light", "Bold")
    return p, per, calls, events


def test_native_write_when_current_master_is_not_default_then_targets_default(masters):
    p, per, calls, _ = masters
    key = next(iter(per["Light"].pairs))
    write_kerning(
        p, {("public.kern1.Left", "public.kern2.Right"): -90}, "default master"
    )
    assert per["Light"].pairs[key] == -90, "default master written"
    assert per["Bold"].pairs[key] == -82, "current master untouched"
    assert not per["Bold"].writes, "current master never written"
    assert ("Light",) in calls, "pairs read and written through the default master"


def test_backend_default_groups_match_pairs_and_ufo_when_current_differs(
    masters, tmp_path
):
    p, per, _, events = masters
    per["Light"].groups["R_lslash"] = (["A"], "KernRight")
    per["Light"].pairs[MISSING_RIGHT] = 56
    source = NativeFontBackend.__new__(NativeFontBackend)
    source._package = lambda: p
    backend = UFOBackend(Font())
    backend.get_groups = source.get_groups
    backend.get_kerning = source.get_kerning
    session = ExportSession(backend)
    list(session.steps())
    reopened = Font.open(session.save(tmp_path / "Default.ufo"))
    group = "public.kern2.R_lslash"
    assert reopened.kerning["lslash", group] == 56
    assert reopened.groups[group] == ["A"]
    assert source.get_groups() == source.get_master_groups("Light")
    assert group not in source.get_master_groups("Bold")
    assert source.get_master_groups("Brace") is None
    with pytest.raises(NotImplementedError, match="Light"):
        source.set_groups({})
    assert not events


def test_native_read_when_current_master_is_not_default_then_reads_default(masters):
    p, per, _calls, _ = masters
    per["Light"].pairs = {k: 5 for k in per["Light"].pairs}
    assert target_master(p) == "Light", "font-level target is the default master"
    assert set(read_kerning(p, target_master(p)).values()) == {5}


def test_native_clear_uses_target_groups_even_when_current_master_resolves_pair(
    masters,
):
    p, per, _, events = masters
    per["Bold"].groups["R_lslash"] = (["V"], "KernRight")
    for kern in per.values():
        kern.pairs[MISSING_RIGHT] = 56
    p.findName = lambda name: SimpleNamespace(isNull=False)
    pair = ("lslash", "public.kern2.R_lslash")
    assert read_kerning(p, "Bold")[pair] == 56
    assert pair not in read_kerning(p, "Light")
    with pytest.raises(NotImplementedError, match="R_lslash"):
        write_kerning(p, {pair: 10}, "Invalid on Light")
    assert not events
    light = read_kerning(p, "Light")
    light.clear()
    write_kerning(p, light, "Clear Light")
    assert per["Light"].pairs == {MISSING_RIGHT: 56}
    assert not per["Bold"].writes


def test_native_fraction_on_non_target_master_when_writing_then_refused_naming_it(
    masters,
):
    p, per, _, events = masters
    key = next(iter(per["Bold"].pairs))
    per["Bold"].pairs[key] = -56.5
    with pytest.raises(NotImplementedError) as caught:
        write_kerning(p, {("A", "V"): -12}, "other master fraction")
    text = str(caught.value)
    assert (
        "Kerning on Bold: public.kern1.Left public.kern2.Right = -56.5 is not a whole number"
        in text
    ), text
    assert not per["Light"].writes and not per["Bold"].writes and not events


def test_native_nonfinite_on_other_master_when_writing_then_refused_naming_it(masters):
    p, per, _, events = masters
    key = next(iter(per["Bold"].pairs))
    per["Bold"].pairs[key] = float("nan")
    with pytest.raises(NotImplementedError, match=r"Kerning on Bold: .*finite"):
        write_kerning(p, {("A", "V"): -12}, "other master nan")
    assert not per["Light"].writes and not events


def test_native_unchanged_staged_when_other_master_fractional_then_still_refused(
    masters,
):
    p, per, _, _ = masters
    key = next(iter(per["Bold"].pairs))
    per["Bold"].pairs[key] = 0.5
    same = read_kerning(p)
    with pytest.raises(NotImplementedError, match="Kerning on Bold"):
        write_kerning(p, same, "no-op must not hide a fraction")


def test_backend_get_kerning_when_current_master_is_not_default_then_reads_default(
    masters,
):
    p, per, _calls, _ = masters
    per["Light"].pairs = {k: 5 for k in per["Light"].pairs}
    backend = NativeFontBackend.__new__(NativeFontBackend)
    backend._package = lambda: p
    assert set(backend.get_kerning().values()) == {5}, "default master's pairs"
    assert set(per["Bold"].pairs.values()) != {5}, "current master differs"


def test_font_kerning_unresolved_reports_raw_names_for_selected_master(masters):
    p, per, _, _ = masters
    per["Light"].pairs[MISSING_RIGHT] = 56
    per["Bold"].pairs[(("Missing", "groupMode"), ("V", "glyphMode"))] = 0
    backend = NativeFontBackend.__new__(NativeFontBackend)
    backend._package = lambda: p
    font = RFont(backend)
    assert dict(font.kerning.items()) == {
        ("public.kern1.Left", "public.kern2.Right"): -82
    }
    (omitted,) = font.kerning.unresolved()
    assert (omitted.left, omitted.right, omitted.master, omitted.value) == (
        "lslash",
        "R_lslash",
        "Light",
        56,
    )
    assert font.kerning.unresolved("Bold") == (
        ("Missing", "V", "Bold", 0, "groupMode", "glyphMode"),
    )
    with pytest.raises(KeyError):
        font.kerning.unresolved("Unknown")
    del per["Light"].pairs[MISSING_RIGHT]
    assert font.kerning.unresolved() == ()


@pytest.mark.parametrize("master", ["Light", "Bold"])
def test_unresolved_fraction_still_blocks_native_history(masters, master):
    p, per, _, events = masters
    per[master].pairs[MISSING_RIGHT] = 30.5
    with pytest.raises(
        NotImplementedError, match=rf"{master}.*lslash.*R_lslash.*30\.5"
    ):
        write_kerning(p, {("A", "V"): -25}, "Unsafe history")
    assert not events and not per["Light"].writes and not per["Bold"].writes
    assert per[master].pairs[MISSING_RIGHT] == 30.5


@pytest.mark.parametrize(
    "operation", ["scaleBy", "update", "asDict", "copyData", "apply"]
)
def test_native_bulk_kerning_warns_about_omitted_source_pairs(masters, operation):
    p, per, _, _ = masters
    per["Light"].pairs[MISSING_RIGHT] = 56
    backend = NativeFontBackend.__new__(NativeFontBackend)
    backend._package = lambda: p
    source = RFont(backend)
    target = RFont(UFOBackend(Font()))
    pair = ("public.kern1.Left", "public.kern2.Right")
    with pytest.warns(RuntimeWarning, match=r"lslash.*R_lslash.*Light.*56"):
        if operation == "scaleBy":
            source.kerning.scaleBy(2)
            assert source.kerning[pair] == -164
        elif operation == "update":
            target.kerning.update(source.kerning)
            assert dict(target.kerning.items()) == {pair: -82}
        elif operation == "copyData":
            target.kerning.copyData(backend.get_kerning())
            assert dict(target.kerning.items()) == {pair: -82}
        elif operation == "apply":
            target.kerning.apply(backend.get_kerning())
            assert dict(target.kerning.items()) == {pair: -82}
        else:
            assert source.kerning.asDict() == {pair: -82}
    assert per["Light"].pairs[MISSING_RIGHT] == 56
