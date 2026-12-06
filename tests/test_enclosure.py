import math
import re
from pathlib import Path

import pytest

build123d = pytest.importorskip("build123d")

from enclosure.gen_enclosure import (  # noqa: E402
    BOSS_D_MM,
    BOSS_H_MM,
    FORM4B_PRINT_TOLERANCE_MM,
    INNER_H_MM,
    PILLAR_CENTRE_R_MM,
    PILLAR_CLEARANCE_MM,
    PILLAR_FAT_D_MM,
    PILLAR_INTERFERENCE_MM,
    PILLAR_NECK_D_MM,
    PILLAR_NECK_H_MM,
    U5_BODY_HALFWIDTH_MM,
    U5_BODY_MAX_HEIGHT_MM,
    BAY_D_MM,
    BAY_W_MM,
    CELL_D_MM,
    CELL_L_MM,
    USB_APERTURE_WALL_MM,
    USB_BOSS_PROJ_MM,
    USB_C_PLUG_H_MM,
    USB_C_PLUG_W_MM,
    USB_PORT_CENTRE_Z_MM,
    USB_RECESS_DEPTH_MM,
    USB_RECESS_H_MM,
    USB_RECESS_W_MM,
    LID_OPENINGS,
    board_xy,
    board_xy_all,
    build_base,
    build_battery_hatch,
    build_lid,
    boss_centres,
    sensor_clamp_centre,
)
from wl_shook.geometry import (  # noqa: E402
    ACC_XY_MM,
    BOARD_OUTLINE_MM,
    BOARD_THICKNESS_MM,
    BOLT_XY_MM,
    WALL_MM,
)

REPO_ROOT = Path(__file__).parents[1]


def shape_volume(shape) -> float:
    """Volume of a Boolean result, in mm^3.

    build123d's `Shape.intersect()` returns a ShapeList (possibly several solids) or None
    for no overlap at all -- not a single Part with its own `.volume`. Module-level so the
    produced-solid checks in this file share one definition of "how much material is
    there"; `test_fat_neck_step_clears_u5s_real_package_height` keeps its own identical
    nested copy from Task 12c, which shadows this harmlessly.
    """
    return 0.0 if shape is None else sum(s.volume for s in shape)


def test_boss_centres_track_the_board_bolts():
    # The enclosure must not hold its own copy of these coordinates.
    assert boss_centres() == list(BOLT_XY_MM)


def test_a_boss_sits_under_the_accelerometer():
    assert ACC_XY_MM in boss_centres()


def test_bosses_do_not_overlap_each_other():
    centres = boss_centres()
    for i, (ax, ay) in enumerate(centres):
        for bx, by in centres[i + 1 :]:
            d = ((ax - bx) ** 2 + (ay - by) ** 2) ** 0.5
            assert d > BOSS_D_MM, f"bosses at ({ax},{ay}) and ({bx},{by}) overlap"


@pytest.mark.committed_board
@pytest.mark.xfail(strict=True, reason="Task 7: enclosure rework")
def test_base_encloses_the_board_with_wall_clearance():
    """Board plus one wall on every side -- and nothing else except two named features.

    Widened twice on 2026-08-15, deliberately and narrowly both times, because this
    assertion earns its keep by being exact. It read `h + 2 * WALL_MM` and correctly caught
    the USB-C surround; it then caught the battery bay. Neither time was the fix to loosen
    the tolerance, which would stop it noticing any OTHER unintended growth. Instead each
    feature allowed to exceed the envelope is named, sized from its own constants, and
    pinned to the face it belongs on:

      +Y   `USB_BOSS_PROJ_MM`   the Sec.5.4 port surround (a recess does not fit in WALL_MM)
      -Y   `BAY_D_MM + WALL_MM` the battery bay and its outer wall

    So a surround on the wrong wall, a bay on the wrong side, a second one anywhere, or any
    growth in X at all still fails. X is asserted unchanged on purpose: the cell lies along
    X inside the bay precisely so the shell does not have to grow in that direction.
    """
    bb = build_base().bounding_box()
    w, h = BOARD_OUTLINE_MM
    assert bb.size.X == pytest.approx(w + 2 * WALL_MM, abs=0.01), (
        "the shell grew in X -- the battery bay is meant to extend it in -Y only"
    )
    assert bb.size.Y == pytest.approx(
        h + 2 * WALL_MM + USB_BOSS_PROJ_MM + BAY_D_MM + WALL_MM, abs=0.01
    )
    # Each departure on the face it belongs on, checked separately -- the total above would
    # be satisfied by the two swapping sides, which would put the USB-C port inside the bay.
    assert bb.max.Y == pytest.approx(h / 2 + WALL_MM + USB_BOSS_PROJ_MM, abs=0.01), (
        "the +Y face is not the wall plus the USB-C surround"
    )
    assert bb.min.Y == pytest.approx(-(h / 2 + WALL_MM + BAY_D_MM + WALL_MM), abs=0.01), (
        "the -Y face is not the wall plus the battery bay and its own outer wall"
    )


# ---------------------------------------------------------------------------------------
# Task 12b: the sensor-boss clamp pillar. Same discipline boss_centres() already gets --
# an exact-value test tied to the imported coordinate (not a re-typed literal), a
# geometric test that fails if the pillar drifts off the boss/into U5, and a test that
# reads the actual PRODUCED solid rather than trusting build_lid()'s own code.
# ---------------------------------------------------------------------------------------


def test_sensor_clamp_centre_is_offset_south_of_the_accelerometer():
    # Same discipline as test_boss_centres_track_the_board_bolts: assert the exact tuple
    # built from the imported ACC_XY_MM, not merely a value that happens to match today.
    x, y = ACC_XY_MM
    assert sensor_clamp_centre() == (x, y - PILLAR_CENTRE_R_MM)


def test_sensor_clamp_neck_clears_u5_and_stays_inside_the_boss():
    # Fails if the clamp feature drifts off the boss: the neck's own inner edge must clear
    # U5's real body half-width, and its outer edge must stay inside the boss's own radius
    # -- both with the same PILLAR_CLEARANCE_MM margin build_lid() sizes the neck against.
    cx, cy = sensor_clamp_centre()
    ax, ay = ACC_XY_MM
    r = math.hypot(cx - ax, cy - ay)
    inner_edge = r - PILLAR_NECK_D_MM / 2
    outer_edge = r + PILLAR_NECK_D_MM / 2
    eps = 1e-9  # float-arithmetic slack only, not a design margin -- PILLAR_CLEARANCE_MM
    # is the real, documented margin this test is checking for.
    assert inner_edge >= U5_BODY_HALFWIDTH_MM + PILLAR_CLEARANCE_MM - eps, (
        "clamp neck no longer clears U5's own body by the intended margin"
    )
    assert outer_edge <= BOSS_D_MM / 2 - PILLAR_CLEARANCE_MM + eps, (
        "clamp neck no longer stays inside the boss by the intended margin"
    )


@pytest.mark.committed_board
def test_board_thickness_matches_the_real_pcb():
    # BOARD_THICKNESS_MM feeds directly into the pillar's own length (a silent drift here
    # would make it too short to touch the board, or too long to fit) -- read back against
    # the committed hardware/shook/shook.kicad_pcb rather than trusted as a bare literal,
    # the same "verify the artifact" discipline the rest of this project runs on. Anchored
    # specifically on the `(general (thickness ...))` block: the file has 670+ other
    # `(thickness ...)` occurrences (per-layer copper/mask thickness, text stroke width),
    # so a looser regex would risk matching the wrong one.
    pcb_text = (REPO_ROOT / "hardware/shook/shook.kicad_pcb").read_text()
    m = re.search(r"\(general\s*\(thickness\s+([\d.]+)\)", pcb_text)
    assert m, "no (general (thickness ...)) field found in the committed board file"
    assert float(m.group(1)) == BOARD_THICKNESS_MM


@pytest.mark.committed_board
def test_lid_gains_a_clamp_pillar_over_the_sensor_boss():
    # Reads the actual PRODUCED solid, not the code that is supposed to build it (this
    # project's own recurring lesson -- see enclosure/README.md). Both the bounding box
    # (the pillar reaches exactly to the board's own top face) and the volume (the pillar
    # is exactly the two cylinders build_lid() is supposed to add, no more, no less) are
    # checked independently, computed here from the same constants build_lid() uses --
    # if the pillar disappears, shrinks, or is built at the wrong length, one of these
    # two independent checks catches it.
    lid = build_lid()
    w, h = BOARD_OUTLINE_MM
    ow, oh = w + 2 * WALL_MM, h + 2 * WALL_MM

    # PILLAR_INTERFERENCE_MM (Task 12b fix round 1) is part of the pillar's real,
    # designed length now, not an extra to ignore -- omitting it here would make this
    # test fail the moment build_lid() correctly applies it, which defeats the point.
    #
    # TASK 12C FIX ROUND 2: build_lid() now charges PILLAR_INTERFERENCE_MM to the NECK
    # (neck_len), not the fat stage -- see PILLAR_NECK_H_MM's and build_lid()'s own
    # comments for why. pillar_len (the TOTAL reach) is unaffected by which segment
    # carries it, so the bounding-box assertion below is unchanged; only the fat/neck
    # volume split changes, so this test's own local re-derivation has to track that
    # split, not just re-assert the old formula and coincidentally still pass.
    pillar_len = INNER_H_MM - BOSS_H_MM - BOARD_THICKNESS_MM + PILLAR_INTERFERENCE_MM
    neck_len = PILLAR_NECK_H_MM + PILLAR_INTERFERENCE_MM
    fat_len = pillar_len - neck_len

    bb = lid.bounding_box()
    assert bb.size.X == pytest.approx(ow, abs=0.01)
    assert bb.size.Y == pytest.approx(oh, abs=0.01)
    assert bb.size.Z == pytest.approx(WALL_MM + pillar_len, abs=0.01), (
        "lid no longer reaches from its own top face down to the board's top face -- "
        "the clamp pillar is missing, or the wrong length"
    )

    # Measure the PILLAR itself rather than the whole lid. This assertion used to compare
    # total volume against flat-plate + fat + neck, which worked while the lid was a bare
    # plate and correctly failed the moment panel openings were cut into it (2026-08-15).
    # Loosening it to absorb the openings would have blunted the one thing it exists to
    # watch. Isolating the pillar instead makes it STRICTER: everything below the lid's own
    # underside is pillar and nothing else, so this now checks the feature exactly, and the
    # openings are asserted separately by test_every_lid_opening_is_cut_through_at_its_own_part.
    with build123d.BuildPart() as below:
        with build123d.Locations((0.0, 0.0, 0.0)):
            build123d.Box(
                ow, oh, pillar_len + 1.0,
                align=(build123d.Align.CENTER, build123d.Align.CENTER, build123d.Align.MAX),
            )
    fat_vol = math.pi * (PILLAR_FAT_D_MM / 2) ** 2 * fat_len
    neck_vol = math.pi * (PILLAR_NECK_D_MM / 2) ** 2 * neck_len
    assert shape_volume(lid.intersect(below.part)) == pytest.approx(
        fat_vol + neck_vol, rel=1e-3
    ), (
        "the material below the lid's underside is no longer exactly the fat stage plus the "
        "neck stage -- the clamp pillar has drifted from what build_lid() documents"
    )


# ---------------------------------------------------------------------------------------
# Task 12b fix round 1: the nominal interference (controller ruling -- zero designed
# interference at nominal is only safe at infinite precision; see PILLAR_INTERFERENCE_MM's
# own comment in gen_enclosure.py). Two checks, same "same discipline" pattern as above: a
# guard against the constant silently reverting to 0, and a check that reads the actual
# PRODUCED solid and isolates the interference's own effect from the rest of the pillar's
# geometry, rather than re-deriving the same combined formula test_lid_gains_a_clamp_
# pillar_over_the_sensor_boss already does (which would not by itself catch, say, the sign
# of PILLAR_INTERFERENCE_MM flipping while some other constant coincidentally absorbed it).
# ---------------------------------------------------------------------------------------


def test_pillar_interference_is_nonzero_and_provisional():
    # Guards the controller ruling itself: a strictly positive, named interference, not a
    # silently-reverted 0.0 (which is exactly the "hard, non-compliant bearing surface"
    # defect this ruling exists to close) and not something implausibly large either --
    # bounded above by the process-tolerance order of magnitude the ruling itself named
    # (roughly 0.1-0.2mm). TASK 12C: the chosen figure (0.15mm) now sits INSIDE that band
    # (round 1's own 0.05mm sat below it, on purpose, because the OLD geometry's buckling
    # capacity could not safely support the band itself -- see PILLAR_INTERFERENCE_MM's
    # own comment for the grown-geometry derivation that made 0.15mm safe).
    assert 0.0 < PILLAR_INTERFERENCE_MM <= 0.2


@pytest.mark.committed_board
def test_lid_pillar_is_longer_than_the_bare_nominal_gap_by_the_interference():
    # Reads the actual PRODUCED solid's own bounding box (not the formula that computed
    # it) and isolates PILLAR_INTERFERENCE_MM's own contribution: the built pillar must
    # reach exactly PILLAR_INTERFERENCE_MM past where a zero-interference pillar would
    # have stopped (INNER_H_MM - BOSS_H_MM - BOARD_THICKNESS_MM, the board's own top face
    # at nominal). Fails if the interference stops being applied even in a way that
    # leaves the combined bounding-box check above coincidentally passing.
    lid = build_lid()
    bb = lid.bounding_box()
    nominal_gap = INNER_H_MM - BOSS_H_MM - BOARD_THICKNESS_MM
    built_overshoot = bb.size.Z - (WALL_MM + nominal_gap)
    assert built_overshoot == pytest.approx(PILLAR_INTERFERENCE_MM, abs=1e-6), (
        "the produced lid no longer reaches PILLAR_INTERFERENCE_MM past the bare nominal "
        "board-contact gap -- the interference is missing, wrong-signed, or the wrong size"
    )


# ---------------------------------------------------------------------------------------
# Task 12c: grew BOSS_D_MM (10.0mm -> 11.5mm, opening PILLAR_NECK_D_MM from 1.5mm to
# 2.25mm) and PILLAR_FAT_D_MM (3.0mm -> 6.0mm) to fix a buckling-capacity shortfall an
# independent finite-element solver found in the OLD geometry. The existing neck-vs-U5/
# boss test above (test_sensor_clamp_neck_clears_u5_and_stays_inside_the_boss) has never
# covered the FAT stage at all -- it sits outside the boss's own radius by construction,
# so growing it could, in principle, reach a real neighbour with nothing catching it.
# ---------------------------------------------------------------------------------------


@pytest.mark.committed_board
def test_fat_stage_clears_the_real_neighbours_c15_and_c16():
    """Nothing before this test bounded the FAT stage's own clearance to real board
    neighbours. Reads the real, committed hardware/shook/shook.kicad_pcb -- the same
    footprint_courtyard()/place_point() technique Task 12b's own neighbour survey used
    (hardware/gen/kicad_pcb.py), not a hand-typed literal -- and fails if the fat
    stage's own radius (or the pillar's own position) ever reaches into either
    capacitor's real courtyard. C15/C16 are the nearest real parts to the pillar
    (11.375mm and 11.442mm from sensor_clamp_centre() respectively, per the module
    docstring's own neighbour survey); every other named sensor-corner part sits
    farther out, so these two are the binding case.
    """
    # Local import: only this test needs the raw-file-parsing internals below; every
    # other test in this file only needs the two PUBLIC functions the module documents
    # (footprint_courtyard, place_point).
    from hardware.gen.kicad_pcb import (
        _child_at,
        _find_balanced,
        _REF_PROP_RE,
        _split_children,
        footprint_courtyard,
        place_point,
    )

    pcb_text = (REPO_ROOT / "hardware/shook/shook.kicad_pcb").read_text()
    fp_head_re = re.compile(r'\(footprint\s+"([^"]+)"')

    def placed_courtyard(ref: str) -> tuple[float, float, float, float]:
        """ref's absolute courtyard box, read back from the real committed board --
        the footprint's own (at ...) placement, rotated onto its library courtyard's
        corners (footprint_courtyard() + place_point(), both from hardware/gen/
        kicad_pcb.py), not a coordinate typed by hand anywhere in this file."""
        for m in re.finditer(r'\(footprint "', pcb_text):
            block = _find_balanced(pcb_text, m.start())
            children = _split_children(block)
            this_ref = None
            for child in children:
                rm = _REF_PROP_RE.match(child)
                if rm:
                    this_ref = rm.group(1)
                    break
            if this_ref != ref:
                continue
            libname, modname = fp_head_re.match(block).group(1).split(":", 1)
            at_child = next(c for c in children if c.startswith("(at "))
            fx, fy, rot = _child_at(at_child)
            crtyd = footprint_courtyard(libname, modname)
            assert crtyd, f"{ref} ({libname}:{modname}) draws no courtyard"
            cx0, cy0, cx1, cy1 = crtyd
            corners = [
                place_point(fx, fy, rot, x, y) for x in (cx0, cx1) for y in (cy0, cy1)
            ]
            return (
                min(c[0] for c in corners), min(c[1] for c in corners),
                max(c[0] for c in corners), max(c[1] for c in corners),
            )
        raise AssertionError(f"{ref!r} not found as a placed footprint on the board")

    cx, cy = sensor_clamp_centre()
    fat_r = PILLAR_FAT_D_MM / 2
    for ref in ("C15", "C16"):
        x0, y0, x1, y1 = placed_courtyard(ref)
        dx = max(x0 - cx, 0.0, cx - x1)
        dy = max(y0 - cy, 0.0, cy - y1)
        dist = math.hypot(dx, dy)
        assert dist > fat_r, (
            f"the fat stage (radius {fat_r}mm) reaches into {ref}'s real courtyard "
            f"({dist:.4f}mm clear, needs > {fat_r}mm) -- PILLAR_FAT_D_MM has grown too "
            f"large, or the pillar's own position has drifted, for this neighbour"
        )


# ---------------------------------------------------------------------------------------
# Task 12c fix round 1: BOSS_D_MM (this module) and hardware/gen/gen_shook_pcb.py's own
# SENSOR_SHELF_Y0_MM are two independent constants, in two different subsystems, that
# happen to describe the same physical boundary -- how far the captive-bolt boss under the
# sensor reaches toward the sensor-sheet parts that generator starts packing at
# SENSOR_SHELF_Y0_MM. Their margin narrowed from 2.0mm (Task 12b, BOSS_D_MM=10.0) to 1.25mm
# this round (BOSS_D_MM=11.5) with nothing but a prose comment in each file keeping them
# apart -- and one of those comments had already gone stale once before (see
# enclosure/README.md's "Also fixed: the stale footnote"). BOSS_D_MM stays here rather than
# moving to wl_shook.geometry (see its own comment, and wl_shook/geometry.py's, for why) --
# this is a coupling CHECK between two already-existing constants, not a relocation of
# either one.
# ---------------------------------------------------------------------------------------


def test_sensor_shelf_start_still_clears_the_grown_boss():
    """hardware/gen/gen_shook_pcb.py's SENSOR_SHELF_Y0_MM and this module's BOSS_D_MM are
    set independently but describe the same physical boundary in board Y: how far the
    captive-bolt boss (centred at ACC_XY_MM, this generator's own feature) reaches toward
    the sensor-sheet parts the other generator starts packing at SENSOR_SHELF_Y0_MM. Fails
    the moment BOSS_D_MM grows enough -- alone, or together with some future change to
    SENSOR_SHELF_Y0_MM -- to erase that margin, rather than relying on a human noticing a
    comment has gone stale (this project's own recurring failure mode: the "2.8mm" footnote
    this same margin already had, fixed once, see enclosure/README.md).
    """
    from hardware.gen.gen_shook_pcb import SENSOR_SHELF_Y0_MM

    boss_reach_y = ACC_XY_MM[1] + BOSS_D_MM / 2
    assert SENSOR_SHELF_Y0_MM > boss_reach_y, (
        f"the sensor shelf starts packing components at y={SENSOR_SHELF_Y0_MM}mm, which no "
        f"longer clears the boss's own reach to y={boss_reach_y}mm -- BOSS_D_MM and "
        f"SENSOR_SHELF_Y0_MM have drifted into each other"
    )


# ---------------------------------------------------------------------------------------
# Task 12c fix round 2: PILLAR_NECK_H_MM's own comment budgets U5_BODY_MAX_HEIGHT_MM +
# PILLAR_CLEARANCE_MM (2.25+0.25=2.5mm) on the assumption the fat/neck step sits that far
# above the board regardless of PILLAR_INTERFERENCE_MM. build_lid() broke that assumption
# by folding the interference into fat_len, which pushed the step down by the same amount
# -- silently eating PILLAR_INTERFERENCE_MM's own length out of the U5 clearance budget
# and leaving only 0.10mm of real clearance at the 0.15mm interference this project
# settled on (thinner than PILLAR_CLEARANCE_MM's own 0.25mm standard, and thinner than
# FORM4B_PRINT_TOLERANCE_MM itself). Not a present collision -- the fat stage sits in a
# different Z-band from U5's real package -- but a margin defect nothing before this round
# bounded axially (the neck-vs-U5/boss test above only ever bounded the RADIAL clearance).
# Fixed by charging the interference to the neck instead of the fat stage; see
# PILLAR_NECK_H_MM's and build_lid()'s own comments in gen_enclosure.py for the full
# derivation.
# ---------------------------------------------------------------------------------------


@pytest.mark.committed_board
def test_fat_neck_step_clears_u5s_real_package_height():
    """Three independent checks, same discipline as the rest of this file.

    An analytic clearance bound alone is NOT enough here and would not have caught the
    actual Task 12c fix round 2 defect: PILLAR_NECK_H_MM's own VALUE never changed (it was
    always U5_BODY_MAX_HEIGHT_MM + PILLAR_CLEARANCE_MM = 2.5mm) -- what broke was
    build_lid() folding PILLAR_INTERFERENCE_MM into fat_len instead of neck_len, which
    moved the fat/neck STEP without moving PILLAR_NECK_H_MM's own value at all. A bare
    arithmetic check on the constants would pass unchanged on the buggy code (confirmed:
    see the round-2 report). So this test reads the PRODUCED SOLID directly -- probing thin
    slabs of the actual `build_lid()` output (the same `Part.intersect()` technique every
    prior round's own README verification used) and checking which radius (fat or neck) is
    actually present at specific heights -- plus a real Boolean intersection against a box
    standing in for U5's actual footprint at its actual datasheet Max height, the same check
    an arbitrating review ran by hand against this exact defect.
    """
    # --- Analytic sanity: guards U5_BODY_MAX_HEIGHT_MM, PILLAR_CLEARANCE_MM and
    # PILLAR_NECK_H_MM's own values directly (not build_lid()'s use of them -- see the
    # slice probes below for that).
    clearance = PILLAR_NECK_H_MM - U5_BODY_MAX_HEIGHT_MM
    eps = 1e-9  # float-arithmetic slack only, not a design margin
    assert clearance >= PILLAR_CLEARANCE_MM - eps, (
        f"PILLAR_NECK_H_MM is only {clearance:.4f}mm above U5's real Max height, less "
        f"than PILLAR_CLEARANCE_MM ({PILLAR_CLEARANCE_MM}mm)"
    )
    assert clearance - FORM4B_PRINT_TOLERANCE_MM > 0.0, (
        f"PILLAR_NECK_H_MM's own clearance to U5 does not survive Form 4B's own "
        f"+-{FORM4B_PRINT_TOLERANCE_MM}mm print tolerance"
    )

    lid = build_lid()
    w, h = BOARD_OUTLINE_MM
    ow, oh = w + 2 * WALL_MM, h + 2 * WALL_MM
    ax, ay = ACC_XY_MM
    lx, ly = ax + WALL_MM - ow / 2, ay + WALL_MM - oh / 2
    board_top_z = -(INNER_H_MM - BOSS_H_MM - BOARD_THICKNESS_MM)

    def shape_volume(shape) -> float:
        # build123d's Shape.intersect() returns a ShapeList (possibly multiple solids) or
        # None for no overlap at all -- not a single Part with its own .volume.
        return 0.0 if shape is None else sum(s.volume for s in shape)

    def local_radius_at(z: float, thickness: float = 0.02) -> float:
        """The pillar's own cross-sectional radius in the PRODUCED lid at height z
        (this part's local frame), found by intersecting a thin real slab against the
        actual solid and back-computing radius from the measured area -- not read from
        any formula. thickness=0.02mm is small next to every gap this test probes across
        (>=0.05mm in every call below), so it cannot itself straddle a step.
        """
        with build123d.BuildPart() as slab:
            with build123d.Locations((lx, ly, z)):
                build123d.Box(
                    200, 200, thickness,
                    align=(build123d.Align.CENTER, build123d.Align.CENTER, build123d.Align.CENTER),
                )
        vol = shape_volume(lid.intersect(slab.part))
        return math.sqrt((vol / thickness) / math.pi)

    neck_r, fat_r = PILLAR_NECK_D_MM / 2, PILLAR_FAT_D_MM / 2

    # --- The PRODUCED SOLID, not the formula: the fat/neck step's real height above the
    # board must be PILLAR_NECK_H_MM, independent of PILLAR_INTERFERENCE_MM -- probe
    # 0.05mm below the CORRECT step (computed here from INNER_H_MM/BOSS_H_MM/
    # BOARD_THICKNESS_MM/PILLAR_NECK_H_MM directly, not from build_lid()'s own fat_len, so
    # this cannot coincidentally re-derive whatever bug it is trying to catch) and confirm
    # the solid has ALREADY narrowed to the neck's own radius there. This is what actually
    # catches the interference being charged to the wrong segment: on the pre-fix
    # build_lid() (interference folded into fat_len), this exact probe measures the FAT
    # radius (4.0mm), not the neck's (1.125mm) -- confirmed by reconstructing that exact
    # prior formula in a scratch check before this test was trusted.
    correct_step_z = -(INNER_H_MM - BOSS_H_MM - BOARD_THICKNESS_MM - PILLAR_NECK_H_MM)
    r_below_step = local_radius_at(correct_step_z - 0.05)
    assert r_below_step == pytest.approx(neck_r, abs=0.01), (
        f"0.05mm below where the fat/neck step belongs (independent of "
        f"PILLAR_INTERFERENCE_MM), the produced lid measures radius {r_below_step:.4f}mm, "
        f"not the neck's {neck_r}mm -- the interference is moving the step again, most "
        f"likely by being folded into fat_len instead of neck_len"
    )

    # --- Real margin at Form 4B's own worst case, not just non-negative arithmetic: even
    # FORM4B_PRINT_TOLERANCE_MM closer to the board than U5's real Max height, the material
    # must still read as the (narrow) neck, not the (wide) fat stage.
    worst_case_z = board_top_z + U5_BODY_MAX_HEIGHT_MM + FORM4B_PRINT_TOLERANCE_MM
    r_worst_case = local_radius_at(worst_case_z)
    assert r_worst_case == pytest.approx(neck_r, abs=0.01), (
        f"at Form 4B's own +-{FORM4B_PRINT_TOLERANCE_MM}mm worst case above U5's real Max "
        f"height, the produced lid measures radius {r_worst_case:.4f}mm, not the neck's "
        f"{neck_r}mm -- the fat stage reaches this far, thinner margin than it survives"
    )

    # --- Real Boolean intersection against the produced solid, not arithmetic alone (the
    # same check an arbitrating review ran by hand for this exact defect). U5's real
    # footprint (U5_BODY_HALFWIDTH_MM half-width square) standing straight up from the
    # board's own nominal top face to its real datasheet Max height -- board -> part-local
    # conversion matches build_lid()'s own (see that function's own comment).
    def u5_box(height: float):
        with build123d.BuildPart() as part:
            with build123d.Locations((lx, ly, board_top_z)):
                build123d.Box(
                    2 * U5_BODY_HALFWIDTH_MM,
                    2 * U5_BODY_HALFWIDTH_MM,
                    height,
                    align=(build123d.Align.CENTER, build123d.Align.CENTER, build123d.Align.MIN),
                )
        return part.part

    nominal_overlap = shape_volume(lid.intersect(u5_box(U5_BODY_MAX_HEIGHT_MM)))
    assert nominal_overlap == pytest.approx(0.0, abs=1e-9), (
        f"the lid's clamp pillar intersects U5's real footprint at its real Max height "
        f"({nominal_overlap:.6f}mm^3 overlap) -- clamp load would go through the sensor "
        f"package, not the board"
    )
    # Confirm this Boolean check can actually detect a real collision -- not vacuously
    # zero because the box or the pillar are mispositioned relative to each other.
    gross_overlap = shape_volume(
        lid.intersect(u5_box(U5_BODY_MAX_HEIGHT_MM + PILLAR_NECK_H_MM))
    )
    assert gross_overlap > 0.0, (
        "sanity check failed: a box reaching all the way up through the neck's own span "
        "shows zero overlap with the produced lid -- the Boolean check above is not "
        "actually exercising real geometry"
    )


def _j2_board_xy() -> tuple[float, float]:
    """`J2`'s placed origin, read out of the committed board by its own footprint id.

    Read rather than typed for the same reason `boss_centres()` returns `BOLT_XY_MM`
    verbatim: a second, locally-typed copy of a coordinate the board owns is exactly how
    the two drift apart with nothing saying so. `J2` has already moved once (design-review
    row 14), and `enclosure/README.md` carried `J3`'s pre-move coordinate for a while
    without anything noticing.

    Keyed on the USB-C receptacle's own footprint id, not the string `"J2"`, for the same
    reason `board_xy_all()` replaced every other by-designator lookup in this generator
    (Task 8b -- see that function's own docstring). Deliberately independent of
    `board_xy_all()`/`usb_port_board_x()` rather than calling either: this helper re-derives
    the position from the raw board text so a bug shared between the test and the code under
    test would not cancel out, the same discipline `board_xy()` vs. the production resolver
    already kept before this task.
    """
    text = (REPO_ROOT / "hardware/shook/shook.kicad_pcb").read_text()
    marker = '(footprint "Connector_USB:USB_C_Receptacle_GCT_USB4125-xx-x_6P_TopMnt_Horizontal"'
    i = text.find(marker)
    assert i != -1, "no USB-C receptacle footprint in the board -- cannot locate the USB-C port"
    m = re.search(r"\(at ([-\d.]+) ([-\d.]+)", text[i:])
    assert m, "USB-C receptacle has no (at ...) -- PARSER failure, not an unplaced part"
    return float(m.group(1)), float(m.group(2))


@pytest.mark.committed_board
@pytest.mark.xfail(strict=True, reason="Task 7: enclosure rework")
def test_a_usb_c_plug_can_actually_reach_the_receptacle():
    """The wall must have a clear path from outside to `J2`'s mating face.

    This is design-review row 14's defect one step further out. Moving `J2` to the board
    edge made the connector reachable IN PRINCIPLE; it is only actually reachable once the
    shell has an opening in front of it, and an opening that clears the plug's SHELL rather
    than merely existing. Nothing else here can see that -- DRC does not model an enclosure
    and the board does not model a wall -- so it is asserted against the produced solid,
    not against the code that cuts it, the same discipline every other geometry check in
    this file uses.

    The plug path is built from the REAL board (`J2`'s placed origin) and the real shell
    frame, so it cannot coincidentally re-derive whatever the generator did.
    """
    w, h = BOARD_OUTLINE_MM
    ow, oh = w + 2 * WALL_MM, h + 2 * WALL_MM
    j2_x, _j2_y = _j2_board_xy()

    # Board -> part frame, the same conversion build_base() documents: (x - w/2, y - h/2).
    port_x = j2_x - w / 2
    board_top_z = WALL_MM + BOSS_H_MM + BOARD_THICKNESS_MM
    port_z = board_top_z + USB_PORT_CENTRE_Z_MM
    inner_face_y, outer_face_y = h / 2, oh / 2  # the +Y wall the Experimenter face exits

    base = build_base()

    def plug_path(width: float, height: float):
        """The volume a plug shell sweeps crossing the wall, as a solid."""
        with build123d.BuildPart() as part:
            with build123d.Locations((port_x, (inner_face_y + outer_face_y) / 2, port_z)):
                build123d.Box(width, outer_face_y - inner_face_y, height)
        return part.part

    obstructed = shape_volume(
        base.intersect(plug_path(USB_C_PLUG_W_MM, USB_C_PLUG_H_MM))
    )
    assert obstructed == pytest.approx(0.0, abs=1e-9), (
        f"{obstructed:.4f}mm^3 of shell stands in the path of a USB Type-C plug reaching "
        f"J2. The receptacle is at the board edge but the wall in front of it is not open, "
        f"so the port is no more usable than it was at 14.95mm inside the outline."
    )

    # The same check must be able to FAIL, or it proves nothing: a path displaced sideways
    # into untouched wall material has to show solid.
    with build123d.BuildPart() as control:
        with build123d.Locations(
            (port_x + USB_RECESS_W_MM + 10.0,
             (inner_face_y + outer_face_y) / 2, port_z)
        ):
            build123d.Box(USB_C_PLUG_W_MM, outer_face_y - inner_face_y, USB_C_PLUG_H_MM)
    assert shape_volume(base.intersect(control.part)) > 0.0, (
        "sanity check failed: a plug path aimed at solid wall shows no material, so the "
        "assertion above is not exercising real geometry"
    )


@pytest.mark.committed_board
@pytest.mark.xfail(strict=True, reason="Task 7: enclosure rework")
def test_the_usb_c_opening_is_recessed_not_a_flush_hole():
    """Spec Sec.5.4 requires the connector RECESSED with a sealing plug, and says so as a
    geometric requirement on wall thickness -- not a finish detail.

    It is one of exactly three mitigations for the hazard Sec.5.4 concedes cannot be
    interlocked (a cable left plugged in bonds ground through the VBUS return and defeats
    the floating supply). The other two are built: `D11` is the indicator, and the
    checklist line is `wl-works`'s. A flush hole would satisfy the *cutout* and silently
    drop the mitigation, which is precisely what happened for the years this was tracked
    nowhere -- so the recess is asserted, not assumed.

    Checked by probing the produced solid at the pocket's own depth rather than by
    re-reading the constants, so a generator that defines a recess and forgets to cut it
    still fails.
    """
    w, h = BOARD_OUTLINE_MM
    oh = h + 2 * WALL_MM
    j2_x, _ = _j2_board_xy()
    port_x = j2_x - w / 2
    port_z = WALL_MM + BOSS_H_MM + BOARD_THICKNESS_MM + USB_PORT_CENTRE_Z_MM
    base = build_base()

    # The pocket's mouth is the OUTER face of the raised surround, not the wall's own
    # outer face -- a recess this deep does not fit in WALL_MM (see USB_BOSS_PROJ_MM).
    # Getting this wrong is not hypothetical: probing relative to `oh / 2` alone put the
    # first version of this test at y=40.7, outside the solid entirely, where it passed
    # while checking nothing.
    mouth_y = oh / 2 + USB_BOSS_PROJ_MM

    # The surround has to EXIST before "is the pocket open?" means anything. Without this,
    # every probe inside the pocket reads empty air and the test passes on a shell that has
    # no port at all -- which is exactly what the first version of it did.
    assert base.bounding_box().max.Y == pytest.approx(mouth_y, abs=0.01), (
        f"the shell reaches only y={base.bounding_box().max.Y:.2f}, not the "
        f"y={mouth_y:.2f} a {USB_RECESS_DEPTH_MM}mm recess needs. A pocket that deep does "
        f"not fit in WALL_MM={WALL_MM}mm, so with no raised surround the connector is "
        f"flush at best -- and Sec.5.4's mitigation is silently gone."
    )

    def probe(depth_from_outer: float, width: float, height: float, thickness=0.2):
        """A thin slab across the port, `depth_from_outer` in from the pocket's mouth."""
        y = mouth_y - depth_from_outer
        assert oh / 2 - WALL_MM <= y <= mouth_y, (
            f"probe at y={y:.2f} is outside the shell's own wall span "
            f"({oh / 2 - WALL_MM:.2f}..{mouth_y:.2f}) -- it would measure empty air and "
            f"pass having checked nothing"
        )
        with build123d.BuildPart() as part:
            with build123d.Locations((port_x, y - thickness / 2, port_z)):
                build123d.Box(width, thickness, height)
        return shape_volume(base.intersect(part.part))

    # Just inside the pocket mouth the full recess section must be open...
    at_mouth = probe(0.3, USB_RECESS_W_MM - 1.0, USB_RECESS_H_MM - 1.0)
    assert at_mouth == pytest.approx(0.0, abs=1e-9), (
        f"{at_mouth:.4f}mm^3 of material sits inside the recess pocket's own mouth -- the "
        f"opening is not the {USB_RECESS_W_MM} x {USB_RECESS_H_MM}mm pocket a plug's grip "
        f"has to enter"
    )
    # ...and past the pocket, the aperture must have NARROWED to the plug shell, which is
    # what makes it a recess rather than a plain hole of pocket size straight through.
    deep = probe(USB_RECESS_DEPTH_MM + USB_APERTURE_WALL_MM / 2,
                 USB_RECESS_W_MM - 1.0, USB_RECESS_H_MM - 1.0)
    assert deep > 0.0, (
        "the opening is the full recess section all the way through the wall: that is a "
        "flush hole with a chamfer, not a recessed connector. Sec.5.4's sealing plug has "
        "nothing to seat against."
    )


@pytest.mark.committed_board
@pytest.mark.xfail(strict=True, reason="Task 7: enclosure rework")
def test_the_battery_bay_accepts_a_worst_case_protected_18650():
    """A protected 18650 at its LARGEST published size must drop into the bay.

    Sized to the maximum across vendors on purpose: a protected cell carries a PCB under
    its wrap and runs 68.9-70.0mm against a bare cell's 65.0, and vendors differ by more
    than a millimetre. Choosing a standard form factor is worth nothing if the bay only
    fits one supplier's version of it, so this asserts the worst case rather than a
    nominal.

    Checked against the produced solid, not the constants: a cylinder standing in for the
    real cell must find no material anywhere along its length.
    """
    base = build_base()
    w, h = BOARD_OUTLINE_MM

    # Bay interior in the part frame (origin at the board's centre, as build_base() uses):
    # -Y of the board cavity, one wall down.
    bay_y1 = -(h / 2 + WALL_MM)
    cell_axis_z = WALL_MM + CELL_D_MM / 2

    # The bay has to EXIST before "does the cell fit?" means anything: a cell suspended in
    # the air beyond an unchanged shell intersects nothing and passes. That is exactly what
    # the first version of this test did, and it is the second time in two features here --
    # see test_the_usb_c_opening_is_recessed_not_a_flush_hole.
    assert base.bounding_box().min.Y == pytest.approx(bay_y1 - BAY_D_MM - WALL_MM, abs=0.01), (
        f"the shell stops at y={base.bounding_box().min.Y:.2f}; a bay for the cell needs it "
        f"to reach y={bay_y1 - BAY_D_MM - WALL_MM:.2f}. With no bay the cell below is "
        f"floating outside the solid and every check here passes having touched nothing."
    )

    with build123d.BuildPart() as cell:
        with build123d.Locations(
            build123d.Location(
                (0.0, bay_y1 - BAY_D_MM / 2, cell_axis_z),
                (0.0, 90.0, 0.0),  # lying along X
            )
        ):
            build123d.Cylinder(CELL_D_MM / 2, CELL_L_MM)

    fouled = shape_volume(base.intersect(cell.part))
    assert fouled == pytest.approx(0.0, abs=1e-6), (
        f"{fouled:.3f}mm^3 of shell stands where a worst-case protected 18650 "
        f"({CELL_L_MM} x {CELL_D_MM}mm) has to sit -- the bay does not accept the cell "
        f"this enclosure was sized around"
    )

    # The bay must not have been cut straight through into the board cavity: the divider
    # wall is what keeps a loose cell off the electronics.
    with build123d.BuildPart() as divider:
        with build123d.Locations((0.0, bay_y1 + WALL_MM / 2, WALL_MM + 1.0)):
            build123d.Box(BAY_W_MM, WALL_MM * 0.8, 2.0)
    assert shape_volume(base.intersect(divider.part)) > 0.0, (
        "no material between the battery bay and the board cavity -- the bay has been cut "
        "through the divider wall, leaving a loose cell free to reach the electronics"
    )


def _seated_hatch(lap=None, lip=None):
    """`build_battery_hatch()` moved to where it sits on the shell, for Boolean checks."""
    h = BOARD_OUTLINE_MM[1]
    bay_y1 = -(h / 2 + WALL_MM)
    bay_centre_y = bay_y1 - BAY_D_MM / 2
    top_z = WALL_MM + INNER_H_MM
    return build_battery_hatch().moved(
        build123d.Location((0.0, bay_centre_y, top_z))
    )


@pytest.mark.committed_board
@pytest.mark.xfail(strict=True, reason="Task 7: enclosure rework")
def test_the_battery_hatch_closes_the_bay_and_seats_on_the_shell():
    """The bay is covered by its OWN plate, not by the main lid.

    That is a deliberate split: the main lid carries the sensor clamp pillar, a preloaded
    member whose seating force runs to hundreds of newtons (see README.md, "Task 12d").
    Sharing one lid would mean paying that force for a routine cell change, and re-seating
    a structural preload every time someone swaps a battery.

    Checked against the produced solids: the plate must actually span the opening, and it
    must not foul the shell it lands on.
    """
    base, hatch = build_base(), _seated_hatch()
    h = BOARD_OUTLINE_MM[1]
    bay_y1 = -(h / 2 + WALL_MM)
    top_z = WALL_MM + INNER_H_MM

    # It seats rather than jams: the lip drops into the opening, the plate lands on the rim.
    fouled = shape_volume(base.intersect(hatch))
    assert fouled == pytest.approx(0.0, abs=1e-6), (
        f"{fouled:.3f}mm^3 of interference between the battery hatch and the shell -- the "
        f"plate does not seat"
    )

    # It closes the opening: a slab spanning the bay mouth must be fully covered.
    with build123d.BuildPart() as mouth:
        with build123d.Locations((0.0, bay_y1 - BAY_D_MM / 2, top_z + WALL_MM / 2)):
            build123d.Box(BAY_W_MM, BAY_D_MM, 0.4)
    uncovered = shape_volume(mouth.part) - shape_volume(hatch.intersect(mouth.part))
    assert uncovered == pytest.approx(0.0, abs=1e-3), (
        f"{uncovered:.3f}mm^3 of the bay mouth is not covered by the hatch -- a cell is "
        f"exposed through the gap"
    )


@pytest.mark.committed_board
def test_every_lid_opening_is_cut_through_at_its_own_part():
    """Each panel penetration must be OPEN, and open above the part it serves.

    Reads the produced lid and the live board independently: the probe is positioned from
    `board_xy_all()`'s own source (the committed `.kicad_pcb`), so a lid drawn from stale
    coordinates fails here rather than being discovered against a printed part. That is not
    a hypothetical -- the 2026-08-15 re-pack moved `SW1` 32mm and scattered `D6`-`D9`.

    Probes EVERY instance of a multi-instance footprint (all four light-pipe bores), not
    just one -- a lid that cuts three of the four gauge/status bores and silently skips the
    fourth is exactly the shape of defect a single-sample probe cannot see.
    """
    lid = build_lid()
    w, h = BOARD_OUTLINE_MM

    blocked = []
    for footprint_id, count, bore_d, _dish_d, purpose in LID_OPENINGS:
        for idx, (bx, by) in enumerate(board_xy_all(footprint_id, count)):
            px, py = bx - w / 2, by - h / 2
            # A rod of the bore's own diameter, spanning the lid's full thickness.
            with build123d.BuildPart() as rod:
                with build123d.Locations((px, py, -1.0)):
                    build123d.Cylinder(
                        bore_d / 2, WALL_MM + 2.0,
                        align=(build123d.Align.CENTER, build123d.Align.CENTER,
                               build123d.Align.MIN),
                    )
            left = shape_volume(lid.intersect(rod.part))
            if left > 1e-6:
                blocked.append(
                    f"{footprint_id}[{idx}] ({purpose}): {left:.3f}mm^3 of lid still in the way"
                )
    assert not blocked, "lid openings not cut through:\n  " + "\n  ".join(blocked)


@pytest.mark.committed_board
@pytest.mark.xfail(strict=True, reason="Task 7: enclosure rework")
def test_lid_openings_clear_the_tall_parts_next_to_them():
    """A dish is cut in the lid's OUTER face, so it cannot foul anything -- but a bore can
    expose a neighbour, and an oversized one would sit over a part that is not its own.

    The binding pairs, surveyed against the live board: the gain trim (11.1mm tall) is
    9.6mm from the BNC's centre, and the USB-CONNECTED indicator (11.6mm) is 8.3mm from the
    power switch's. Both bores must stay inside those distances, or the opening stops being
    an opening for one part and becomes a hole over two.

    Expressed through footprint ids, like every opening in this table as of Task 8b, rather
    than through `"J3"`/`"RV1"`/`"SW1"`/`"D10"` -- each of the four footprints below is a
    single-instance part on this board (verified: `board_xy_all(..., 1)`), so resolving them
    this way is exactly as unambiguous as a designator and does not go stale the way `D10`
    would the moment Task 9 regenerates the board.
    """
    bores = {fp: bore_d for fp, _count, bore_d, _d, _p in LID_OPENINGS}
    bnc = "Connector_Coaxial:BNC_TEConnectivity_1478204_Vertical"
    trimpot = "Potentiometer_THT:Potentiometer_Bourns_3296W_Vertical"
    power_switch = "Button_Switch_THT:SW_CK_JS202011CQN_DPDT_Straight"
    usb_connected_led = "LED_THT:LED_D5.0mm"
    for fp, neighbour in ((bnc, trimpot), (power_switch, usb_connected_led)):
        (ax, ay), = board_xy_all(fp, 1)
        (bx, by), = board_xy_all(neighbour, 1)
        d = math.hypot(bx - ax, by - ay)
        assert bores[fp] / 2 < d, (
            f"{fp}'s bore (Ø{bores[fp]}) reaches {bores[fp] / 2:.2f}mm, past its neighbour "
            f"at {d:.2f}mm -- the opening covers a part it is not for"
        )


@pytest.mark.committed_board
def test_board_xy_agrees_with_board_xy_all():
    """The cross-check that keeps `board_xy()` worth keeping, now that Task 8b left it with
    zero callers of its own (`ruff` does not flag an unused top-level function and this repo
    has no dead-code linter, so a zero-caller parser had no CI signal at all -- it could stop
    matching this project's own `.kicad_pcb` format and nothing would notice until someone
    reached for it in exactly the ad hoc diagnostic session its docstring imagines).

    This is not a formality to keep a linter quiet -- `board_xy()` and `board_xy_all()` read
    the SAME committed file by two genuinely different routes, so their agreement is a real
    invariant, not a tautology. `board_xy()` locates its block by searching for the quoted
    REFERENCE DESIGNATOR (`f'"{ref}"'`), walks backward to the nearest preceding `(footprint`
    marker, and takes the first `(at ...)` in everything from there to the end of the file.
    `board_xy_all()` locates its block by searching for the quoted FOOTPRINT LIBRARY ID instead
    (`f'(footprint "{footprint_id}"'`), and bounds the block at BOTH ends -- start and the next
    `(footprint` marker -- before taking its own first `(at ...)`. Different key, different
    block-slicing: if the two ever disagree, one of them has drifted from what KiCad actually
    writes, not merely from each other.

    `J3` (the BNC) is the obvious part to check it against: a single-instance footprint
    (confirmed by `board_xy_all(..., 1)` elsewhere in this file), so there is exactly one
    designator and exactly one footprint block for the two routes to agree or disagree about.
    """
    bnc = "Connector_Coaxial:BNC_TEConnectivity_1478204_Vertical"
    # The BNC's designator is read from the current netlist, never typed: it was `J3` until
    # NP-F power (2026-12-06) removed the USB-C receptacle `J2`, and the BNC became `J2`.
    (bnc_ref,) = _netlist_footprint_designators(bnc)
    assert board_xy(bnc_ref) == board_xy_all(bnc, 1)[0]


_NETLIST_PATH = REPO_ROOT / "hardware/shook/shook.net"
#: `(ref ...)(value ...)(footprint ...)`, `\s+`-tolerant between tokens for the same reason
#: `hardware/gen/check_shook_netlist.py`'s own `_COMP_REF_VALUE_RE` is (KiCad 10.0.5
#: pretty-prints a netlist's `(comp ...)` blocks across many lines) -- confirmed against
#: THIS file, not assumed: matches all 142 `(comp ...)` blocks in `hardware/shook/shook.net`
#: with none left over. Not imported from that module or from `tests/test_placement.py`
#: because neither already returns a footprint per reference: `check_shook_netlist.py`'s
#: `parse_netlist()` is net-keyed pad connectivity and `parse_component_values()` stops at
#: `(value ...)`; `test_placement.py`'s own `_placed_footprints()` parses the same shape out
#: of the BOARD, not the netlist. This is one field further than the nearest existing parser,
#: not a second copy of one that already does this job.
_NETLIST_COMP_RE = re.compile(
    r'\(comp\s*\(ref\s+"([^"]+)"\)\s*\(value\s+"[^"]*"\)\s*\(footprint\s+"([^"]+)"\)'
)


def _netlist_footprint_designators(footprint_id: str) -> list[str]:
    """Every designator in the CURRENT `hardware/shook/shook.net` whose own `(footprint
    ...)` is `footprint_id` -- the board Task 9 is about to build, not the frozen one
    committed today.
    """
    text = _NETLIST_PATH.read_text()
    return [ref for ref, fp in _NETLIST_COMP_RE.findall(text) if fp == footprint_id]


def test_lid_openings_resolve_correctly_against_the_current_netlist():
    """The actual guard this task exists to install.

    Every other check in this file probes the FROZEN, deliberately stale committed board --
    which is exactly what let `D6`-`D10` look fine right up until someone diffed them against
    a regeneration (`hardware/shook/floorplan.md`'s "same warning one level worse" note).
    `LID_OPENINGS` must also resolve correctly against `hardware/shook/shook.net`, the
    netlist Task 9 will actually build the next board from -- that is the property that
    makes this table's footprint choice correct for the board about to exist, not only for
    the one sitting in git today, and it is exactly what a designator-keyed table could not
    promise (`D6`, `D10` both "exist" in both files and resolve to the wrong part in one of
    them).
    """
    bad = []
    for footprint_id, count, _bore_d, _dish_d, purpose in LID_OPENINGS:
        refs = _netlist_footprint_designators(footprint_id)
        if len(refs) != count:
            bad.append(
                f"{footprint_id} ({purpose}): expected {count} in the current netlist, "
                f"found {len(refs)} ({', '.join(refs) or 'none'})"
            )
    assert not bad, (
        "LID_OPENINGS entries that do not resolve correctly against the CURRENT netlist "
        "(hardware/shook/shook.net), i.e. the board Task 9 is about to produce:\n  "
        + "\n  ".join(bad)
    )


def test_liner_keepout_clears_the_bolt_boss():
    # The copper-foil liner is tied to AGND (spec Sec.4.1). Each bolt boss carries a
    # brass bushing that is bolted to the chair (spec Sec.7.2's load path). Foil
    # touching a bushing bonds AGND to the chair and destroys the float -- the exact
    # ground path gen_shook_pcb.py:134-139 leaves the mounting holes unnetted to avoid.
    # That comment's premise ("nothing conductive for a grounded hole to bond to")
    # holds only while the shell is bare. This keep-out is what keeps it true.
    from enclosure.gen_enclosure import BOSS_D_MM, LINER_KEEPOUT_R_MM
    assert LINER_KEEPOUT_R_MM > BOSS_D_MM / 2, (
        "the liner keep-out must be larger than the boss it clears, or the foil "
        "can still reach the bushing"
    )
