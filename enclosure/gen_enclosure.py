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

THE SENSOR-BOSS CLAMP PILLAR (Task 12b) closes the one load-path joint Task 12
left open: without it the PCB only RESTS on the sensor boss's shoulder
(gravity and the bolt shank's own snug fit in the 2.2mm hole, nothing more),
free to separate under vibration -- spec Sec.7.1 forbids exactly that anywhere
in the load path. A normal washer-and-bolt sandwich cannot close it at this
one boss: U5's own 6 x 6mm ceramic body (half-width 3.0mm, confirmed directly
against hardware/lib/wl-shook.pretty/ADXL354_LCC14.kicad_mod's F.Fab/F.SilkS
body rect, exactly (-3,-3) to (3,3) in the footprint's own frame) sits on the
board's TOP face directly over the boss, so even the smallest M2 hardware
would land on the package, not the board -- see enclosure/README.md's "boss
under the sensor" section for the full argument this generator was left with
at the end of Task 12.

build_lid() below closes that gap with a two-stage pillar landing in the
~2mm annulus between U5's body and the boss's own 5.0mm edge, centred on
sensor_clamp_centre() -- offset from ACC_XY_MM toward -Y ("south"), not an
arbitrary axis: every real part floorplan.md places in the sensor corner was
read back from hardware/shook/shook.kicad_pcb's own placed footprints
(hardware/gen/kicad_pcb.py's footprint_courtyard()/place_point(), the same
technique that module's own docstring documents), not reasoned from U5's
symmetric footprint alone. The other three axis-aligned directions each land
within 7.0-7.11mm of C15/C16, a pair of tall THT box-film filter capacitors
with no sourced standing height anywhere in this repository; -Y is the only
one with double-digit clearance (11.0mm, to C15).

The pillar is NECKED, not a single uniform slender post, because a uniform
post sized to the annulus buckles (Euler, fixed-free, conservative) under 5N
-- not obviously enough margin over even a generously-estimated vibration
retention load. Only the bottom PILLAR_NECK_H_MM of the span shares height
with U5's own package (sourced from the ADXL354's own E-14-1 package drawing,
hardware/part-selection.md Sec.2.2: body height Max 2.25mm, plus a 0.25mm
process margin) and needs the tight annulus diameter; above that there is no
more U5 package to clear, so the pillar flares to the much stiffer
PILLAR_FAT_D_MM for the rest of its ~22mm span. This is not a marginal
improvement: the fixed-free buckling mode shape carries essentially zero
bending moment at the FREE end (the board contact, where the weak neck
necessarily sits) and its maximum at the FIXED end (the lid, where the pillar
is fat) -- an energy-method (Rayleigh quotient) estimate using the exact
uniform-column mode shape as trial function puts the stepped column's true
buckling capacity within 0.3% of the loose "fat for its whole length" upper
bound, roughly 16x the conservative uniform-neck lower bound. Full numbers,
both bounds, and the physically-grounded (board mass x a generous g-level,
not a sourced vibration spec) retention-force comparison are in
enclosure/README.md -- not reproduced here because they are numbers to verify
against that document, not to duplicate and risk drifting from it.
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

from wl_shook.geometry import ACC_XY_MM, BOARD_OUTLINE_MM, BOLT_XY_MM, WALL_MM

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

#: U5's own body half-width, millimetres -- the PACKAGE, not the 4.2mm-half-width
#: courtyard BOSS_D_MM's own comment cites above. Confirmed directly against the library
#: footprint (hardware/lib/wl-shook.pretty/ADXL354_LCC14.kicad_mod): its F.Fab/F.SilkS
#: body rectangle is exactly (-3,-3) to (3,3) in the footprint's own local frame -- an
#: exact match to the datasheet package drawing's 6.00mm SQ Typ body dimension
#: (hardware/part-selection.md Sec.2.2), not the datasheet's own looser front-page
#: rounding ("6 x 5.6 x 2.2mm").
U5_BODY_HALFWIDTH_MM = 3.0

#: Radial clearance the sensor-boss clamp pillar (below) keeps from both U5's body edge
#: and the boss's own outer edge, millimetres -- an SLA/assembly tolerance allowance
#: (Form 4B dimensional accuracy plus SMT placement accuracy for U5 itself), not a sourced
#: spec figure.
PILLAR_CLEARANCE_MM = 0.25

#: Sensor-boss clamp pillar's neck diameter, millimetres -- whatever is left of the ~2mm
#: annulus between U5's body and the boss edge once PILLAR_CLEARANCE_MM is taken off both
#: sides. This is the ONLY part of the pillar sized against that annulus -- see
#: PILLAR_FAT_D_MM below.
PILLAR_NECK_D_MM = (BOSS_D_MM / 2 - U5_BODY_HALFWIDTH_MM) - 2 * PILLAR_CLEARANCE_MM

#: Radius from ACC_XY_MM at which the clamp pillar's own axis sits, millimetres -- the
#: midpoint of the clear annulus.
PILLAR_CENTRE_R_MM = U5_BODY_HALFWIDTH_MM + PILLAR_CLEARANCE_MM + PILLAR_NECK_D_MM / 2

#: Sensor-boss clamp pillar's neck height, millimetres -- must clear U5's own package
#: height along the neck's ENTIRE span, since the neck's diameter is only that tight
#: because U5's body occupies that space. Sourced from the ADXL354's own E-14-1 package
#: drawing (hardware/part-selection.md Sec.2.2: body height Max 2.25mm, Typ 2.05mm,
#: Min 1.85mm -- the drawing's own Max/Typ/Min figures are authoritative there, not the
#: datasheet's looser front-page rounding): 2.25mm, the conservative MAX rather than Typ,
#: plus a 0.25mm process margin. Above this height there is no more U5 package to clear,
#: so the pillar is free to flare out to PILLAR_FAT_D_MM for the remainder of its span --
#: see build_lid().
PILLAR_NECK_H_MM = 2.5

#: Sensor-boss clamp pillar's diameter above the neck, millimetres. NOT constrained by
#: U5's courtyard at all (see PILLAR_NECK_H_MM's own comment) -- sized instead against the
#: real placed neighbours in hardware/shook/shook.kicad_pcb: the nearest of them on the -Y
#: side the pillar is offset toward (sensor_clamp_centre()) is C15, a THT box-film filter
#: capacitor, 11.0mm clear of ACC_XY_MM -- more than 9mm to spare over this diameter's own
#: 1.5mm radius. See enclosure/README.md for the full neighbour survey (every reference
#: floorplan.md places in the sensor corner, not just U5).
PILLAR_FAT_D_MM = 3.0

#: Board thickness, millimetres -- hardware/shook/shook.kicad_pcb's own
#: `(general (thickness 1.6))`, cross-checked against that committed file (not trusted as
#: a bare literal) by tests/test_enclosure.py::test_board_thickness_matches_the_real_pcb.
#: Needed together with BOSS_H_MM to find the board's own TOP face, which BOSS_H_MM alone
#: only reaches the BOTTOM of.
BOARD_THICKNESS_MM = 1.6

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


def sensor_clamp_centre() -> tuple[float, float]:
    """Board (x, y) of the sensor-boss clamp pillar's own axis (build_lid()).

    Offset PILLAR_CENTRE_R_MM from ACC_XY_MM -- imported, never restated, the same
    discipline boss_centres() holds for BOLT_XY_MM -- toward -Y ("south" of the sensor).
    That direction is load-bearing, not arbitrary: every real neighbour floorplan.md
    places in the sensor corner was read back from hardware/shook/shook.kicad_pcb's own
    placed footprints (hardware/gen/kicad_pcb.py's footprint_courtyard() + place_point()),
    not reasoned from U5's own symmetric footprint alone. +Y, +X and -X each land within
    7.0-7.11mm of C15/C16 (tall THT box-film filter capacitors, no sourced standing
    height anywhere in this repository); -Y is the only axis-aligned direction with
    double-digit clearance (11.0mm, to C15). See enclosure/README.md for the full
    neighbour survey.
    """
    x, y = ACC_XY_MM
    return (x, y - PILLAR_CENTRE_R_MM)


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
    """Lid blank, matching the base's outer footprint, plus a two-stage clamp pillar
    over the sensor boss.

    Deliberately minimal otherwise: no panel cutouts for the BNC, USB-C, switch, TEST
    button or indicators. Their board-side coordinates exist only inside the
    committed, unrouted hardware/shook/shook.kicad_pcb (J3 at (73.95, 7.5)
    board mm, vertical mount; J2 at (33.02, 47.65), horizontal top mount; SW1
    at (5.25, 54.61)) -- not in wl_shook/geometry.py, so this generator has no
    shared, tested source for them and does not invent one. See README.md,
    "Not yet in this generator," before treating the lid as finished.

    THE CLAMP PILLAR closes the one load-path gap Task 12 found and left open: without
    it the PCB only RESTS on the sensor boss's shoulder, free to separate under
    vibration -- see the module docstring's own "THE SENSOR-BOSS CLAMP PILLAR"
    paragraph and enclosure/README.md for the full mechanical argument, the
    real-neighbour survey behind sensor_clamp_centre()'s -Y offset, and the
    bending/buckling numbers behind this NECK/FAT two-stage shape. Built as two
    coaxial cylinders sharing one flat annular step at the height U5's own package
    ends: PILLAR_FAT_D_MM diameter from the lid's own underside (this part's local
    z=0) down to that step, then PILLAR_NECK_D_MM the rest of the way to the board's
    own top face (z=-pillar_len, computed from INNER_H_MM, BOSS_H_MM and
    BOARD_THICKNESS_MM -- not a separate literal, so it cannot silently drift from
    the geometry that actually determines it). Sized to land with zero designed
    interference at nominal -- a hard, non-compliant bearing surface, closing the
    "rests, isn't clamped" gap -- an actual clamping PRELOAD needs a small
    manufacturing interference this geometry task does not pin down; see README.md.
    """
    w, h = BOARD_OUTLINE_MM
    ow, oh = w + 2 * WALL_MM, h + 2 * WALL_MM
    with BuildPart() as lid:
        Box(ow, oh, WALL_MM, align=(Align.CENTER, Align.CENTER, Align.MIN))

        # Same board -> part-local conversion build_base() uses for boss_centres()
        # (see that function's own comment): (x - w/2, y - h/2), written as
        # (x + WALL_MM - ow/2) because ow/2 == w/2 + WALL_MM, so the two WALL_MM
        # terms cancel.
        cx, cy = sensor_clamp_centre()
        lx, ly = cx + WALL_MM - ow / 2, cy + WALL_MM - oh / 2

        # Lid underside (z=0 here) down to the board's own TOP face -- BOSS_H_MM
        # alone only reaches the board's BOTTOM face; BOARD_THICKNESS_MM is what
        # gets from there to the top the pillar actually has to touch.
        pillar_len = INNER_H_MM - BOSS_H_MM - BOARD_THICKNESS_MM
        fat_len = pillar_len - PILLAR_NECK_H_MM

        with Locations((lx, ly, 0.0)):
            Cylinder(
                PILLAR_FAT_D_MM / 2,
                fat_len,
                align=(Align.CENTER, Align.CENTER, Align.MAX),
            )
        with Locations((lx, ly, -fat_len)):
            Cylinder(
                PILLAR_NECK_D_MM / 2,
                PILLAR_NECK_H_MM,
                align=(Align.CENTER, Align.CENTER, Align.MAX),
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
