"""Generator for hardware/lib/wl-shook.3dshapes/ADXL354_LCC14.step -- the 3D body for the
one custom footprint on this board (Task 11 Step 3b).

WHY THIS IS GENERATED RATHER THAN DOWNLOADED

The plan's Step 3b says "download ADI's STEP model for the E-14-1 package." That turned out
not to be available on the terms the rest of this project works on:

  * `analog.com` blocks unauthenticated fetches outright (the same behaviour
    `hardware/part-selection.md`'s own sourcing note describes, and the reason the datasheet
    figures had to be read through a real browser session).
  * The vendor-verified library mirrors that do carry an E-14-1 solid -- SnapEDA/SnapMagic,
    Ultra Librarian -- are login-gated, and SnapEDA specifically prices the 3D STEP for this
    part as a paid request rather than a free download.

So the choice was a hand-placed binary blob of unclear provenance and licence, or a solid
built from the vendor's own published dimensions. This project's whole discipline is the
second: every artifact is generated from a sourced number, in a file that shows its working.
A downloaded STEP would be the only object in this repository nobody could check.

WHAT IT IS FOR, AND WHAT IT IS NOT FOR

`U5` renders as empty space without it -- the accelerometer is invisible in every board
render, which is what Task 11 Step 3b exists to fix. It is a VISUALISATION and
mechanical-clearance aid.

**It is not a substitute for the datasheet, and nothing electrical depends on it.** In
particular it plays no part in the pin-1 question: that was settled from ADI's own eval-board
IPC-D-356A exports (see `gen_wl_shook_footprints.py`), which state pin NUMBERS at
coordinates. A solid model only states shape. This model is built to AGREE with that
resolution, so it can corroborate but can never independently confirm it -- said plainly here
because Step 3b was originally billed as "a second, independent check on pin-1 handedness,"
and once this file derives its terminal positions from `PIN_POSITIONS` that is no longer
true.

SOURCING -- every dimension below is from ADI's own E-14-1 package drawing (ADXL354/ADXL355
Data Sheet Rev.A Figure 77 / Rev.D Figure 79, "14-Terminal Ceramic Leadless Chip Carrier
[LCC] (E-14-1), Dimensions shown in millimetres") or from this project's own already-sourced
constants. Marked VERBATIM (printed on the drawing), DERIVED (computed, with the derivation
shown), or APPROXIMATED (chosen for the render because the drawing does not constrain it --
these are the ones not to trust for anything mechanical).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gen_wl_shook_footprints import PIN_POSITIONS, SUBPITCH  # noqa: E402

OUT_DIR = Path(__file__).resolve().parent.parent / "lib" / "wl-shook.3dshapes"
STEP_NAME = "ADXL354_LCC14.step"

# -- body ---------------------------------------------------------------------------
BODY_SQ = 6.00          # VERBATIM  "6.00 SQ" (Typ; drawing also gives 6.25 Max / 5.85 Min)
BODY_H = 2.05           # VERBATIM  Typ height (Max 2.25, Min 1.85). Typ is right for a
#                       #           RENDER; the enclosure's own clearance maths deliberately
#                       #           uses Max instead -- see enclosure/gen_enclosure.py's
#                       #           U5_BODY_MAX_HEIGHT_MM, which is 2.25 and must stay that
#                       #           way. Do not "unify" these two numbers: they answer
#                       #           different questions (what it looks like vs what it might
#                       #           be at worst).
BODY_CORNER_R = 0.25    # VERBATIM  "R 0.25 (4 PLCS)"
PIN1_INDEX_SQ = 0.30    # VERBATIM  "0.30 SQ (PIN 1 INDEX)"

# -- terminals ----------------------------------------------------------------------
TERM_R = 0.914 / 2      # DERIVED   "0.914 BSC" read as the castellation's full width across
#                       #           the notch, so the semicircular notch radius is half it.
TERM_METAL_T = 0.06     # APPROXIMATED. The drawing does not dimension the plating
#                       #           thickness. Cosmetic only -- it exists so the terminals
#                       #           read as metal against ceramic in a render.
PIN1_DOT_R = 0.25       # APPROXIMATED. Figure 78 ("Branding Information") states a "PIN ONE
#                       #           LOCATOR" is marked on the package top but gives it no
#                       #           dimension. Size chosen to be legible at render scale.
PIN1_DOT_DEPTH = 0.05   # APPROXIMATED, ditto.

BODY_HALF = BODY_SQ / 2


def _terminal_positions() -> list[tuple[float, float, str]]:
    """The 14 castellation centres, on the body edge, in the footprint's own +Y-up frame.

    Derived from `PIN_POSITIONS` rather than restated, so this model cannot disagree with the
    footprint about where pin 1 is. `PIN_POSITIONS` holds PAD centres, which sit outboard of
    the body; a castellation is the notch in the body wall those pads run up to, so only the
    along-edge coordinate carries over and the outward one is replaced by the body edge.
    """
    out = []
    for num, (x, y, side) in PIN_POSITIONS.items():
        if side == "col":                      # left/right walls: y is along-edge
            out.append((BODY_HALF if x > 0 else -BODY_HALF, y, "col"))
        else:                                  # top/bottom walls: x is along-edge
            out.append((x, BODY_HALF if y > 0 else -BODY_HALF, "row"))
    assert len(out) == 14
    return out


def build_adxl354_lcc14():
    """The E-14-1 solid, origin at the package centre on the board plane, +Z up.

    KiCad's own 3D-model convention: the model's origin coincides with the footprint's
    origin, and the part sits on the z=0 board surface.
    """
    from build123d import (  # imported lazily so this module can be imported without CAD
        Align, Axis, Box, Cylinder, Location, Mode, Part, Plane, Pos, Rectangle,
        RectangleRounded, extrude,
    )

    # Ceramic body, rounded at the four corners per "R 0.25 (4 PLCS)".
    body = extrude(
        RectangleRounded(BODY_SQ, BODY_SQ, BODY_CORNER_R), amount=BODY_H
    )

    # Castellations: a through-height half-cylinder notch cut into the wall at each terminal,
    # plus a thin metal shell lining it. The notch is what makes this package hand-solderable
    # and inspectable -- the property the whole part choice rests on (spec decision 6) -- so a
    # render that omitted it would misrepresent the one thing this package is here for.
    notches = Part()
    metal = Part()
    for x, y, _side in _terminal_positions():
        cut = Cylinder(TERM_R, BODY_H, align=(Align.CENTER, Align.CENTER, Align.MIN))
        shell = Cylinder(TERM_R, BODY_H, align=(Align.CENTER, Align.CENTER, Align.MIN)) - \
            Cylinder(TERM_R - TERM_METAL_T, BODY_H, align=(Align.CENTER, Align.CENTER, Align.MIN))
        notches += Pos(x, y, 0) * cut
        metal += Pos(x, y, 0) * shell
    body -= notches
    # keep only the half of each metal shell that is actually inside the body footprint
    metal = metal & extrude(RectangleRounded(BODY_SQ, BODY_SQ, BODY_CORNER_R), amount=BODY_H)

    # Pin-1 index, 0.30 SQ, on the BOTTOM face -- which is where ADI's own outline drawing
    # puts it, and the single most important detail in this file. That bottom-view placement
    # is the mechanism behind the Figure 6 / Figure 80 disagreement that cost this project a
    # blocking review row: the same triangle, drawn on a bottom view, was pasted into a
    # top-view land pattern without being mirrored. Modelling it on the correct face keeps
    # that fact visible in the geometry instead of only in prose.
    p1x, p1y, _ = _terminal_positions()[0]
    ix = -(BODY_HALF - 0.75) if p1x < 0 else (BODY_HALF - 0.75)
    iy = (BODY_HALF - 0.75) if p1y > 0 else -(BODY_HALF - 0.75)
    body -= Pos(ix, iy, 0) * Box(
        PIN1_INDEX_SQ, PIN1_INDEX_SQ, 0.10, align=(Align.CENTER, Align.CENTER, Align.MIN)
    )
    # ...and the top-side "PIN ONE LOCATOR" from Figure 78's branding diagram, so the part is
    # identifiable in a render, where the underside is never visible.
    body -= Pos(ix, iy, BODY_H - PIN1_DOT_DEPTH) * Cylinder(
        PIN1_DOT_R, PIN1_DOT_DEPTH, align=(Align.CENTER, Align.CENTER, Align.MIN)
    )

    return body + metal


def self_check(part) -> None:
    """Verify the solid before it is written, in the same spirit as the footprint
    generator's own `self_check()`: confirm the produced geometry, not the intent.

    A CAD script that silently produces an empty or wrongly-sized compound is exactly the
    "reported success while checking nothing" failure docs/CHECKPOINT.md closes on -- and a
    Boolean that quietly returns nothing is specifically named there as one that already bit
    this project once, in the enclosure generator.
    """
    bb = part.bounding_box()
    assert part.volume > 0, "produced an empty solid"
    for axis, lo, hi in (("X", bb.min.X, bb.max.X), ("Y", bb.min.Y, bb.max.Y)):
        assert abs(lo + BODY_HALF) < 1e-6 and abs(hi - BODY_HALF) < 1e-6, (
            f"{axis} extent is ({lo:.4f}, {hi:.4f}), expected +-{BODY_HALF}"
        )
    assert abs(bb.min.Z) < 1e-6, f"model does not sit on z=0 (min Z = {bb.min.Z:.4f})"
    assert abs(bb.max.Z - BODY_H) < 1e-6, f"height is {bb.max.Z:.4f}, expected {BODY_H}"

    # Volume, checked against a DERIVED expectation rather than a loose fraction of the
    # bounding block. A fraction-of-block bound was tried first and was useless: a plain
    # un-notched 6x6x2.05 box passed it, because the castellations only remove ~13% and
    # floating-point slop swallowed the upper bound. That is precisely the "check that
    # reports success while checking nothing" this project keeps finding, so it is derived
    # here instead.
    #
    # An un-notched body with the R0.25 corners is 36 - (4-pi)*0.25^2 = 35.946mm^2 in plan,
    # 73.69mm^3 extruded. Each castellation removes about half a cylinder of radius TERM_R
    # through the full height; 14 of them is ~9.4mm^3, and the metal shells add a little
    # back. The real solid lands near 66.6mm^3. Requiring a MINIMUM removal is what makes
    # this assertion able to fail on a body whose notches silently did not cut.
    import math

    plan_area = BODY_SQ * BODY_SQ - (4 - math.pi) * BODY_CORNER_R**2
    unnotched = plan_area * BODY_H
    notch_estimate = 14 * 0.5 * math.pi * TERM_R**2 * BODY_H
    assert part.volume < unnotched - 0.5 * notch_estimate, (
        f"volume {part.volume:.3f}mm^3 is barely under the {unnotched:.3f}mm^3 of an "
        f"UN-NOTCHED body -- the castellations did not cut. That is not cosmetic: the "
        f"castellated side terminals are the entire reason this package was chosen "
        f"(spec decision 6), and a render without them misrepresents the part."
    )
    assert part.volume > unnotched - 2.0 * notch_estimate, (
        f"volume {part.volume:.3f}mm^3 is far below the {unnotched:.3f}mm^3 un-notched "
        f"body -- a Boolean has removed much more than the 14 castellations should"
    )


def main() -> None:
    from build123d import export_step

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    part = build_adxl354_lcc14()
    self_check(part)
    out_path = OUT_DIR / STEP_NAME
    export_step(part, str(out_path))
    assert out_path.exists() and out_path.stat().st_size > 0, "export_step wrote nothing"
    print(
        f"wrote {out_path} ({out_path.stat().st_size} bytes), "
        f"volume {part.volume:.3f}mm^3, {BODY_SQ}x{BODY_SQ}x{BODY_H}mm"
    )


if __name__ == "__main__":
    main()
