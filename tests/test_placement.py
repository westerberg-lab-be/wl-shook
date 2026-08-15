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

from hardware.gen.kicad_pcb import footprint_courtyard, footprint_pads  # noqa: E402
from hardware.gen.shook_router import read_pads  # noqa: E402

BOARD = REPO_ROOT / "hardware/shook/shook.kicad_pcb"


def _pads():
    return read_pads(BOARD.read_text())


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
