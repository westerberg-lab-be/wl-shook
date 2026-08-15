import math
import re
from pathlib import Path

import pytest

build123d = pytest.importorskip("build123d")

from enclosure.gen_enclosure import (  # noqa: E402
    BOSS_D_MM,
    BOSS_H_MM,
    INNER_H_MM,
    PILLAR_CENTRE_R_MM,
    PILLAR_CLEARANCE_MM,
    PILLAR_FAT_D_MM,
    PILLAR_INTERFERENCE_MM,
    PILLAR_NECK_D_MM,
    PILLAR_NECK_H_MM,
    U5_BODY_HALFWIDTH_MM,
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
    pillar_len = INNER_H_MM - BOSS_H_MM - BOARD_THICKNESS_MM + PILLAR_INTERFERENCE_MM
    fat_len = pillar_len - PILLAR_NECK_H_MM

    bb = lid.bounding_box()
    assert bb.size.X == pytest.approx(ow, abs=0.01)
    assert bb.size.Y == pytest.approx(oh, abs=0.01)
    assert bb.size.Z == pytest.approx(WALL_MM + pillar_len, abs=0.01), (
        "lid no longer reaches from its own top face down to the board's top face -- "
        "the clamp pillar is missing, or the wrong length"
    )

    flat_plate_vol = ow * oh * WALL_MM
    fat_vol = math.pi * (PILLAR_FAT_D_MM / 2) ** 2 * fat_len
    neck_vol = math.pi * (PILLAR_NECK_D_MM / 2) ** 2 * PILLAR_NECK_H_MM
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
    # (roughly 0.1-0.2mm), even though the chosen figure sits below that band on purpose
    # (see the constant's own comment for the buckling-capacity reasoning why).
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
