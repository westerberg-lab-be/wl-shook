import pytest

build123d = pytest.importorskip("build123d")

from enclosure.gen_enclosure import BOSS_D_MM, build_base, boss_centres  # noqa: E402
from wl_shook.geometry import ACC_XY_MM, BOARD_OUTLINE_MM, BOLT_XY_MM, WALL_MM  # noqa: E402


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
