"""Physical placement checks that read the real board, not the floorplan's description of it.

WHY THIS FILE EXISTS

`gen_shook_pcb.py` has a `self_check()` that looks for placement collisions, and it passes.
It compares **courtyards**. That is the right check for almost every footprint, and it is
worthless for a footprint whose courtyard does not contain its own pads -- because then the
courtyard is not a description of the part's physical extent, and comparing courtyards
compares the wrong rectangles.

Exactly one footprint on this board is like that, and it cost the board:
`Connector_Coaxial:BNC_PanelMountable_Vertical` draws its courtyard at
(-4.75, -4.5)-(4.5, 4.5) but puts pad 2 -- a **15.24 mm annular ring around a 9.65 mm
drill**, the hole the panel-mount BNC's body passes through -- at local (-12.7, 0),
completely outside it. Placed at `(73.95, 7.5)`, that hole lands at `(61.25, 7.5)`, which is
on top of `U10` and `U11`, the two MCP6004 quad op-amps that make up the entire detector
output stage. Seven of their pins sit **inside the drill diameter**.

Nothing in this project could see it. ERC does not read placement. DRC had never been run
because the board was unrouted. The 57 other tests read nets and values, not pad geometry.
The renders were known to be wrong for an unrelated reason (`U5` had no 3D body), so a hole
through two ICs did not stand out. And `floorplan.md` records `J3` in the Output-edge region
at `(73.95, 7.5)`, which is correct and looks entirely reasonable -- the damage is 12.7 mm
away, in the Detector region, attached to a part the floorplan lists somewhere else.

It was found by trying to route the board: the router could not connect `U11` pin 8 to pin 9,
two adjacent pins on the same package.

The two tests below are the general form of that defect, not the specific instance -- one
catches any pad-to-pad overlap between components, the other catches any footprint whose
courtyard understates its own extent, which is the root cause and the thing that makes the
first one possible.
"""
import re
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from hardware.gen.kicad_pcb import (  # noqa: E402
    _find_balanced,
    footprint_courtyard,
    footprint_pads,
    place_point,
)
from hardware.gen.gen_shook_pcb import board_edge_local_y  # noqa: E402
from hardware.gen.shook_router import read_pads  # noqa: E402

BOARD = REPO_ROOT / "hardware/shook/shook.kicad_pcb"

#: How far a declared board-edge marker may sit from the real outline before the connector
#: it belongs to stops being an edge connector. A mating face is either on the edge or it is
#: not; this is a tolerance for representation, not a design allowance.
EDGE_TOL_MM = 0.5


def _pads():
    return read_pads(BOARD.read_text())


def _board_outline() -> tuple[float, float, float, float]:
    """The `Edge.Cuts` rectangle as `(x0, y0, x1, y1)`."""
    text = BOARD.read_text()
    m = re.search(
        r'\(gr_rect\s*\(start ([-\d.]+) ([-\d.]+)\)\s*\(end ([-\d.]+) ([-\d.]+)\)'
        r'(?:(?!\(gr_rect).)*?\(layer "Edge\.Cuts"\)',
        text, re.S,
    )
    assert m, (
        "parsed no Edge.Cuts rectangle out of a board file containing "
        f"{text.count('Edge.Cuts')} Edge.Cuts mentions -- this is a PARSER failure, not an "
        "empty board. Every check below would otherwise pass by measuring against nothing."
    )
    x0, y0, x1, y1 = (float(m.group(i)) for i in (1, 2, 3, 4))
    return min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)


def _placed_footprints(text: str) -> list[tuple[str, str, float, float, float, str]]:
    """`(reference, "lib:mod", x, y, rot, value)` for every footprint written into the board.

    `value` is the footprint's own `(property "Value" ...)` text (e.g. "10uF", "1.00k"),
    added because a bare reference designator is not a stable identity on this board across
    regenerations: Phase 2 inserted thirteen new parts across four sheets, and
    `next_ref()`/`find_max_refs()` assign references in generation order, so inserting a part
    anywhere upstream shifts every same-prefix reference placed after it -- floorplan.md's own
    note ("Every designator in the table above was re-verified against the regenerated
    shook.net/shook-bom.csv...") documents this in detail; `D1` no longer means the doubler's
    rectifier diode, for instance. A caller that needs to identify a specific component's role
    should resolve it by `value` (or the BOM), not by assuming what a designator means.
    """
    out = []
    i = 0
    while (i := text.find("\t(footprint ", i)) != -1:
        block = _find_balanced(text, i + 1)
        i += 1
        libmod = re.match(r'\(footprint "([^"]+)"', block)
        ref = re.search(r'\(property "Reference" "([^"]*)"', block)
        value = re.search(r'\(property "Value" "([^"]*)"', block)
        at = re.search(r"\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)", block)
        if not (libmod and ref and value and at):
            continue
        out.append((ref.group(1), libmod.group(1), float(at.group(1)),
                    float(at.group(2)), float(at.group(3) or 0.0), value.group(1)))
    return out


@pytest.mark.committed_board
def test_a_connector_that_declares_a_board_edge_is_placed_on_one():
    """A horizontal connector's mouth must sit on the board outline, not inside it.

    `J3`'s panel-mount BNC (the defect this file was written for) failed because a pad lay
    outside its courtyard. This is the same class one layer out: a footprint carrying
    information about where the BOARD must end, placed as though it did not.

    It matters only for connectors whose mating axis is PARALLEL to the board -- a vertical
    connector mates upward and a lid hole reaches it at any setback, which is exactly why
    `gen_shook_pcb.py`'s own placement comment ("Task 12's enclosure is what aligns a panel
    cutout to them, not this generator hanging them off the bare board edge") is true for
    `J3` and false for `J2`. A horizontal receptacle recessed behind the outline cannot be
    reached by a plug at all: engagement is a few mm, and the shortfall here is measured in
    centimetres. No cutout geometry recovers it.

    Nothing else in this project can see this. ERC and DRC do not model an enclosure, and the
    enclosure generator had not yet cut the panel openings -- so the two halves that together
    describe the failure never met.
    """
    text = BOARD.read_text()
    bx0, by0, bx1, by1 = _board_outline()

    checked = 0
    offenders = []
    for ref, libmod, x, y, rot, _value in _placed_footprints(text):
        lib, mod = libmod.split(":", 1)
        edge_y = board_edge_local_y(lib, mod)
        if edge_y is None:
            continue
        checked += 1
        mx, my = place_point(x, y, rot, 0.0, edge_y)
        gap = min(abs(mx - bx0), abs(bx1 - mx), abs(my - by0), abs(by1 - my))
        if gap > EDGE_TOL_MM:
            offenders.append(
                f"{ref} ({libmod}) placed at ({x}, {y}) puts its own board-edge marker "
                f"at ({mx:.2f}, {my:.2f}), {gap:.2f}mm inside the outline "
                f"({bx0}, {by0})-({bx1}, {by1}). Its footprint declares the board must "
                f"end at its mating face; here {gap:.2f}mm of PCB stands in front of it."
            )

    assert checked, (
        "found no board-edge markers on any placed footprint. This board has a horizontal "
        "USB-C receptacle, whose stock footprint draws one -- so zero is a PARSER failure, "
        "not a clean board, and this assertion would otherwise pass having checked nothing."
    )
    assert not offenders, (
        "connectors whose footprint declares a board edge, placed away from one:\n  "
        + "\n  ".join(offenders)
    )


@pytest.mark.committed_board
def test_no_two_components_have_overlapping_pads():
    """No pad of one component may overlap a pad of another.

    This is a lower bar than DRC -- it ignores clearance entirely and asks only whether the
    copper (or, for a plated hole, the drill) of two different parts occupies the same board
    area. Anything failing here is not a rule violation to be tuned, it is two parts trying
    to be in the same place.
    """
    pads = _pads()
    by_ref: dict[str, list] = {}
    for p in pads:
        by_ref.setdefault(p.ref, []).append(p)

    overlaps = []
    refs = sorted(by_ref)
    for i, ra in enumerate(refs):
        for rb in refs[i + 1:]:
            for a in by_ref[ra]:
                for b in by_ref[rb]:
                    if (abs(a.x - b.x) < (a.w + b.w) / 2
                            and abs(a.y - b.y) < (a.h + b.h) / 2):
                        overlaps.append(
                            f"{a.ref}.{a.num} ({a.w}x{a.h}mm at {a.x},{a.y}) overlaps "
                            f"{b.ref}.{b.num} ({b.w}x{b.h}mm at {b.x},{b.y})"
                        )
    assert not overlaps, (
        "components overlap on the board:\n  " + "\n  ".join(sorted(set(overlaps)))
    )


@pytest.mark.committed_board
def test_every_footprints_courtyard_encloses_its_own_pads():
    """The precondition `gen_shook_pcb.py`'s collision self-check silently depends on.

    A courtyard is supposed to bound the area a part needs. When one does not enclose its own
    pads, every courtyard-based check downstream of it is comparing a rectangle that is not
    the part. This test does not fix such a footprint -- it refuses to let one be placed
    without someone noticing, which is the whole difference between the defect above being
    found in a test run and being found in an assembled board.

    If this fails for a stock KiCad footprint, the footprint is not necessarily wrong for its
    own purposes (a panel-mount connector's body hole is arguably not "courtyard"), but it IS
    wrong as an input to a courtyard-based collision check, and the placement code must then
    account for the pad explicitly.
    """
    text = BOARD.read_text()
    bad = []
    for libmod in sorted({m.group(1) for m in re.finditer(r'\(footprint "([^"]+)"', text)}):
        lib, mod = libmod.split(":", 1)
        courtyard = footprint_courtyard(lib, mod)
        if not courtyard:
            continue
        x0, y0, x1, y1 = courtyard
        for num, instances in footprint_pads(lib, mod).items():
            for (px, py, _rot) in instances:
                if not (x0 - 1e-6 <= px <= x1 + 1e-6 and y0 - 1e-6 <= py <= y1 + 1e-6):
                    bad.append(
                        f"{libmod}: pad {num} at ({px}, {py}) lies outside its own "
                        f"courtyard {courtyard}"
                    )
    assert not bad, (
        "footprints whose courtyard understates their real extent -- every courtyard-based "
        "collision check is blind to the difference:\n  " + "\n  ".join(sorted(set(bad)))
    )


@pytest.mark.committed_board
def test_nothing_is_placed_inside_a_mounting_or_body_hole():
    """Any plated hole big enough to be a body/mounting hole must have nothing else in it.

    Separate from the overlap test above because it is the failure that actually destroys
    boards: a 9.65 mm drill does not merely short a pad against something, it removes the
    fibreglass the part was sitting on. Stated as its own assertion so a failure reads as what it is.
    """
    pads = _pads()
    big = [p for p in pads if min(p.w, p.h) >= 5.0]
    victims = []
    for hole in big:
        r = min(hole.w, hole.h) / 2
        for p in pads:
            if p.ref == hole.ref:
                continue
            if ((p.x - hole.x) ** 2 + (p.y - hole.y) ** 2) ** 0.5 < r:
                victims.append(f"{p.ref}.{p.num} ({p.net}) is inside {hole.ref}.{hole.num}'s "
                               f"{min(hole.w, hole.h)}mm hole at ({hole.x}, {hole.y})")
    assert not victims, "parts placed inside another part's hole:\n  " + "\n  ".join(victims)


@pytest.mark.committed_board
def test_every_netlist_component_is_placed_on_the_board():
    """The board must contain every component the schematic declares.

    Phase 2 added thirteen parts that gen_shook_pcb.py's own role_refs lists did not
    know about. A part missing from a placement list is never passed to lay(), so it
    is silently absent from the board while present in the netlist -- and no DRC,
    ERC or routing check can see the absence, because every net that part sits on is
    still routed through its other pads.

    MARKER REMOVED AT PHASE 3 TASK 9, which regenerated the board. This was
    `xfail(strict=True)` while the committed hardware/shook/shook.kicad_pcb predated
    Phase 2 entirely: the fix (role_refs) landed in an earlier task, the artifact it
    corrects could not follow until the one task that routes the board. It is a real
    pass now -- 142 components declared, 142 placed (plus four mechanical mounting
    holes the schematic does not declare).
    """
    from hardware.gen.check_shook_netlist import DEFAULT_NET_PATH, parse_netlist
    placed = {ref for ref, *_ in _placed_footprints(BOARD.read_text())}
    declared = set(parse_netlist(DEFAULT_NET_PATH).keys())
    missing = sorted(declared - placed)
    assert not missing, f"in the netlist but not on the board: {missing}"


@pytest.mark.committed_board
def test_the_four_gauge_leds_are_contiguous():
    """floorplan.md's own "one panel cutout, one purpose" reasoning. Resolved by
    VALUE, not designator: Phase 2's insertions renumbered the D-prefix and the
    board and schematic disagree about which number these are.

    MARKER REMOVED AT PHASE 3 TASK 9. This was `xfail(strict=True)` for two reasons at
    once, and the regeneration cleared both: the frozen board predated the contiguity
    fix, AND it predated Phase 2's BOM-closure value-string correction, so its four
    LEDs still carried the stale Value "APTL3216SGC" and this test failed on
    `len(leds) == 4` with zero found rather than on the span check
    (docs/CHECKPOINT.md and gen_shook_indicators.py's own module docstring,
    "BOM-CLOSURE FIX", carry that history). The regenerated board spells them
    "APT3216SGC" and places them as one bar, so both halves of the assertion now mean
    what they say.

    Note what this test does NOT resolve by, and why the enclosure does it differently:
    `enclosure/gen_enclosure.py`'s `LID_OPENINGS` keys on the FOOTPRINT library id, not
    on this value, because the value is precisely what moved across this regeneration.
    Resolving by value is right here -- a test may go red for one task -- and was wrong
    there, where production geometry twenty other tests call cannot."""
    leds = [(ref, x, y) for ref, _libmod, x, y, _rot, value in _placed_footprints(BOARD.read_text())
            if value == "APT3216SGC"]
    assert len(leds) == 4, f"expected four gauge LEDs, found {[r for r, _, _ in leds]}"
    # A COMMON ROW, checked before the span. Added 2026-09-13 (Phase 3 Task 3b review): the
    # span check alone does not test contiguity, and saying so is the point -- four LEDs at
    # (5,10), (10,20), (15,30), (20,40) span 15mm in x and pass it, while being a diagonal
    # scatter across 30mm of Y that no single cutout could ever expose. "One bar behind one
    # cutout" is a statement about both axes; only this assertion carries the second one.
    # gen_shook_pcb.py asserts the same pair at generation time, deliberately duplicated:
    # that one fails the build early and with the packer's own numbers to hand, this one is
    # the durable guard that survives someone editing the generator.
    ys = {round(y, 6) for _ref, _x, y in leds}
    assert len(ys) == 1, (
        f"the four gauge LEDs sit on {len(ys)} different rows (y={sorted(ys)}) -- they are "
        f"meant to read as one bar behind one cutout, so they share a row; a set of "
        f"indicators scattered in Y can still pass the x-span check below"
    )
    xs = sorted(x for _, x, _ in leds)
    span = xs[-1] - xs[0]
    assert span < 25.0, (
        f"gauge LEDs span {span:.2f}mm in x -- they are meant to read as one bar "
        f"behind one cutout, not as separate indicators"
    )



#: Pad-to-pad distance, mm, within which each LTC1966 support cap must sit from the pin it
#: serves. An 0603 butted against an MSOP-8's courtyard lands ~2 mm from the nearest pin; 4 mm
#: allows one courtyard gap's worth of slack and nothing more. The Phase 3 shelf packing put
#: these 9-31 mm away -- "local" decoupling that does not decouple.
LTC1966_SUPPORT_CAP_MAX_MM = 4.0


@pytest.mark.committed_board
def test_each_rms_converters_support_caps_sit_at_their_own_pins():
    """Every LTC1966 has three caps that belong AT its pins, not merely in its region:

    - the input coupling cap, on `RMSIN_<axis>` -- the node between it and IN1 (pin 2), a
      high-impedance analog input that wants the shortest copper on the board;
    - the bias bypass, on `BIAS_<axis>` -- IN2 (pin 3)'s 100k/100k mid-supply divider node;
    - a VDD bypass on `+5V5` -- the datasheet's 0.01 uF VDD-to-GND cap, at pin 7.

    The shelf packer has no adjacency term. Packed as one row of nine 0603s under three
    converters, they landed 9-31 mm from their pins, and the Y input did not route at all
    (the unconnected item the Phase 3 Task 9 review held fab on). A reorder fixed the input
    caps by pushing the others further out; the second review caught that trade.
    `gen_shook_pcb.py` now places each converter with its three caps as one cluster.

    Resolved by NET and pin number, never by designator: the converter is whichever IC (`U`)
    carries `RMSIN_<axis>` on pad 2, and each cap is the capacitor pad on the right net
    nearest that converter's pin. Distance is 2-D (pad centre to pad centre): an x-only
    check passed a cap that wrapped to a different row directly below its pin."""
    import math
    pads = _pads()
    by_ref: dict[str, dict[str, object]] = {}
    for p in pads:
        by_ref.setdefault(p.ref, {})[p.num] = p
    caps = [p for p in pads if p.ref.startswith("C")]
    found = {}
    for axis in ("X", "Y", "Z"):
        conv = [r for r, ps in by_ref.items()
                if r.startswith("U") and getattr(ps.get("2"), "net", None) == f"RMSIN_{axis}"]
        assert len(conv) == 1, f"expected one converter with RMSIN_{axis} on pad 2, got {conv}"
        u = by_ref[conv[0]]
        for label, pin, net in (("input cap", "2", f"RMSIN_{axis}"),
                                ("bias cap", "3", f"BIAS_{axis}"),
                                ("VDD bypass", "7", "+5V5")):
            assert u[pin].net == net, f"{conv[0]} pin {pin} is {u[pin].net}, expected {net}"
            cands = [c for c in caps if c.net == net]
            assert cands, f"no capacitor on {net}"
            d, ref = min((math.dist((c.x, c.y), (u[pin].x, u[pin].y)), c.ref) for c in cands)
            found[f"{conv[0]}.{pin} {label}"] = (ref, round(d, 2))
    far = {k: v for k, v in found.items() if v[1] > LTC1966_SUPPORT_CAP_MAX_MM}
    assert not far, (f"support cap more than {LTC1966_SUPPORT_CAP_MAX_MM} mm from its pin: "
                     f"{far}\n(all: {found})")
