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
    build_base,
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


def test_base_encloses_the_board_with_wall_clearance():
    bb = build_base().bounding_box()
    w, h = BOARD_OUTLINE_MM
    assert bb.size.X == pytest.approx(w + 2 * WALL_MM, abs=0.01)
    assert bb.size.Y == pytest.approx(h + 2 * WALL_MM, abs=0.01)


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

    flat_plate_vol = ow * oh * WALL_MM
    fat_vol = math.pi * (PILLAR_FAT_D_MM / 2) ** 2 * fat_len
    neck_vol = math.pi * (PILLAR_NECK_D_MM / 2) ** 2 * neck_len
    expected_vol = flat_plate_vol + fat_vol + neck_vol
    assert lid.volume == pytest.approx(expected_vol, rel=1e-3), (
        "lid volume no longer matches flat plate + fat stage + neck stage -- the clamp "
        "pillar feature has drifted from what build_lid() is documented to build"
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
