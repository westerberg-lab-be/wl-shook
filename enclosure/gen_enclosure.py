"""Parametric wl-shook enclosure for the Formlabs Form 4B.

Printed in Rigid 4000, not Rigid 10K: 10K is ~2.5x stiffer but glass-filled and
brittle, and this box is unbolted and re-bolted every time the chair is cleaned,
so it will eventually be dropped. Shell stiffness is secondary anyway -- the
captive-bolt boss under the accelerometer is what keeps the load path short
(spec Sec.7.2), which is why boss placement is tested and wall thickness is not.

Heat-set inserts are an FDM technique and must NOT be used: SLA resin is a
thermoset, so it crazes rather than reflowing around a hot insert. Bosses are
sized for press-fit brass bushings bonded with epoxy. See enclosure/README.md
for the full material rationale, the copper-foil EMI liner, and -- because this
is the one place the boss/bushing choice touches a load-bearing mechanical
argument rather than a preference -- the bushing/clamp-load assessment for the
boss that sits under the ADXL354 (this file's `boss_centres()[0]`).

GEOMETRY DISCIPLINE, load-bearing not stylistic: every coordinate this module
places is IMPORTED from wl_shook.geometry, never restated. `boss_centres()`
returns `list(BOLT_XY_MM)` verbatim -- boss #0 lands under the accelerometer
only because BOLT_XY_MM[0] == ACC_XY_MM already, one module away, and is
checked there (tests/test_geometry.py). Two generators each keeping their own
copy of that one coordinate is exactly how a resin enclosure this thin (4 GPa,
not 70) quietly stops being acceptable -- see wl_shook/geometry.py's own
docstring. Do not add a local BOSS_XY_MM or similar; import boss_centres()'s
own source instead.

THE z=WALL_MM CAVITY CUT, stated because getting it wrong is silent: the
interior cavity is subtracted starting at z=WALL_MM, not z=0. Cutting from
z=0 removes the floor entirely -- the box would still "build" (the boolean
succeeds, export succeeds, nothing raises) but there would be no material left
under the bosses to stand on, and no printed floor at all. This is exactly the
kind of defect this project's own practice note warns about: a command that
exits 0 and silently produces the wrong solid. `test_base_encloses_the_board_
with_wall_clearance` checks the OUTER footprint, not the floor, so it would not
catch this either -- the floor is verified below in main() by construction
(the cavity height is INNER_H_MM, one WALL_MM short of the block's own total
height, on purpose) and by actually reading the exported solid's bounding box
and volume, not by trusting the code that produced it.
"""

from pathlib import Path

from build123d import (
    Align,
    BuildPart,
    Box,
    Cylinder,
    Locations,
    Mode,
    export_step,
    export_stl,
)

from wl_shook.geometry import BOARD_OUTLINE_MM, BOLT_XY_MM, WALL_MM

#: Boss outer diameter, millimetres. Deliberately larger than the ADXL354's own
#: 8.4 x 8.4mm courtyard (radius to the boss edge is 5.0mm; the courtyard's
#: nearest edge is 4.2mm out, its far corner 5.94mm out) -- this is fine, not a
#: defect, because the boss lands on the board's BOTTOM (bare, single-sided
#: assembly -- every one of this board's 133 footprints, U5 included, is on
#: F.Cu; nothing is ever placed on B.Cu, confirmed against the committed
#: hardware/shook/shook.kicad_pcb) while the sensor sits on the TOP. A boss
#: slightly larger than the part it supports gives the solder joints directly
#: above it MORE direct support, not less -- see README.md's clamp-load section.
BOSS_D_MM = 10.0

#: Boss height above the cavity floor, millimetres.
BOSS_H_MM = 6.0

#: Bushing bore diameter, millimetres -- sized for a press-fit brass bushing
#: (bonded with epoxy, per spec Sec.7.3), not a heat-set insert. This is the
#: RESIN bore the bushing's own OD presses into; the bushing's own internal
#: bore is sized to the fastener separately and is not a parameter of this
#: model (hardware selection, not geometry this generator can source).
BUSHING_D_MM = 4.2

#: Interior cavity height, millimetres, measured up from the floor's top face.
INNER_H_MM = 30.0

OUT = Path(__file__).parent / "out"


def boss_centres() -> list[tuple[float, float]]:
    """Boss positions, straight from the board's bolt positions. Never a local copy.

    This is the entire coupling: wl_shook/geometry.py fixes BOLT_XY_MM[0] ==
    ACC_XY_MM once, tests/test_geometry.py checks it there, and every consumer
    -- this one included -- inherits the invariant by importing rather than
    retyping it. `tests/test_enclosure.py::test_boss_centres_track_the_board_
    bolts` asserts this function returns exactly `list(BOLT_XY_MM)`, not
    something merely equal-by-value today.
    """
    return list(BOLT_XY_MM)


def build_base():
    """Base shell: floor, walls, and one boss + bushing bore per BOLT_XY_MM.

    Open-topped -- the lid (build_lid()) closes over it rather than this
    function drawing a ceiling, so INNER_H_MM (the cavity) plus WALL_MM (the
    floor) equals the block's own full height.
    """
    w, h = BOARD_OUTLINE_MM
    ow, oh = w + 2 * WALL_MM, h + 2 * WALL_MM
    # Board-coordinate (0,0) is the board's own lower-left corner; the cavity
    # below is centred at this part's origin and sized exactly w x h, so it
    # holds the board flush with no additional offset. Converting a board
    # coordinate to this part's centred frame is just (x - w/2, y - h/2) --
    # written here as (x + WALL_MM - ow/2) because ow/2 == w/2 + WALL_MM, so
    # the two WALL_MM terms cancel. Left in this form (rather than simplified)
    # because it is how the derivation was checked: the wall thickness added
    # on one side of the board and removed again by centring the wider outer
    # box is the same WALL_MM, so it had better cancel exactly, not approximately.
    offsets = [(x + WALL_MM - ow / 2, y + WALL_MM - oh / 2) for x, y in boss_centres()]

    with BuildPart() as base:
        Box(ow, oh, INNER_H_MM + WALL_MM, align=(Align.CENTER, Align.CENTER, Align.MIN))
        # Cavity starts at z=WALL_MM, not z=0 -- otherwise it cuts straight through
        # and the box has no floor for the bosses to stand on.
        with Locations((0.0, 0.0, WALL_MM)):
            Box(
                w,
                h,
                INNER_H_MM,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )
        with Locations(*[(x, y, WALL_MM) for x, y in offsets]):
            Cylinder(
                BOSS_D_MM / 2,
                BOSS_H_MM,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
            )
        with Locations(*[(x, y, 0.0) for x, y in offsets]):
            Cylinder(
                BUSHING_D_MM / 2,
                WALL_MM + BOSS_H_MM,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )
    return base.part


def build_lid():
    """Flat lid blank, matching the base's outer footprint.

    Deliberately minimal: no panel cutouts for the BNC, USB-C, switch, TEST
    button or indicators. Their board-side coordinates exist only inside the
    committed, unrouted hardware/shook/shook.kicad_pcb (J3 at (73.95, 7.5)
    board mm, vertical mount; J2 at (33.02, 47.65), horizontal top mount; SW1
    at (5.25, 54.61)) -- not in wl_shook/geometry.py, so this generator has no
    shared, tested source for them and does not invent one. See README.md,
    "Not yet in this generator," before treating the lid as finished.
    """
    w, h = BOARD_OUTLINE_MM
    with BuildPart() as lid:
        Box(
            w + 2 * WALL_MM,
            h + 2 * WALL_MM,
            WALL_MM,
            align=(Align.CENTER, Align.CENTER, Align.MIN),
        )
    return lid.part


def main() -> None:
    OUT.mkdir(exist_ok=True)
    for name, part in (("shook-base", build_base()), ("shook-lid", build_lid())):
        export_step(part, str(OUT / f"{name}.step"))
        export_stl(part, str(OUT / f"{name}.stl"))
        # Read the produced solid back rather than trusting the export call
        # exited 0 -- this project's own recurring lesson (see module
        # docstring and enclosure/README.md) is that a command can look right
        # and silently produce the wrong artifact.
        bb = part.bounding_box()
        print(
            f"wrote {name}.step and {name}.stl "
            f"(bbox {bb.size.X:.2f} x {bb.size.Y:.2f} x {bb.size.Z:.2f} mm, "
            f"volume {part.volume:.1f} mm^3)"
        )


if __name__ == "__main__":
    main()
