"""hardware/gen/silk_art.py and the lab's mark for the back silkscreen (fab-prep Task 4,
2026-12-06). Adapted from wl-sync's tests/hardware/test_silk_art.py (wl-sync 6f7267a). No
KiCad needed: the artwork is read from the copied SVG.

The art is wl-style's outlined one-colour avatar, not wl-sync's domain lockup, so the
viewBox, item count and hash differ from wl-sync's test; the checks are the same.
"""
from __future__ import annotations

import hashlib
import math
import random
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "hardware" / "gen"))
import silk_art as sa  # noqa: E402
import gen_shook_pcb as gen  # noqa: E402

SVG = ROOT / "hardware" / "shook" / "art" / "westerberg-lab-avatar-black.svg"


@pytest.fixture(scope="module")
def art():
    return gen.avatar_art(0.025)


def test_the_art_is_wl_styles_outlined_one_color_avatar_unchanged():
    """Copied from wl-style 01-logo/svg/outlined/ (added at b53eb36), byte for byte."""
    assert SVG == gen.AVATAR_SVG
    assert hashlib.sha256(SVG.read_bytes()).hexdigest() == (
        "ab6f5fa1a89325093e910015b1d1ba02e68e21c2bd92a8245fddd46623dff0cd")
    text = SVG.read_text()
    assert "one color" in text and "#C9187B" not in text.upper()


def test_the_vendored_module_is_wl_syncs_unchanged_below_its_header():
    """The drift check the header's `diff` command performs, against the copy's own content:
    the header is comment lines only, and the first code line is wl-sync's first line."""
    lines = (ROOT / "hardware" / "gen" / "silk_art.py").read_text().splitlines()
    k = next(i for i, ln in enumerate(lines) if not ln.startswith("#"))
    assert "wl-sync @ 6f7267a" in lines[0]
    assert lines[k].startswith('"""The lab\'s mark as silkscreen')


def test_the_mark_is_brand_md_s_one_color_ring(art):
    """BRAND.md section 1: eight of ten ring positions (0 and 324 degrees cleared), the
    singleton at 144 degrees an open circle, the target square at 252 degrees, items d = 22,
    R = 66. Positions are checked against BRAND.md's own formula, left = R (1 + cos t),
    top = R (1 - sin t), in the ring box's coordinates, which the avatar's group translate
    (0.5, 3) places in its 160 x 160 viewBox."""
    assert (art.width, art.height) == (160.0, 160.0)
    assert len(art.disks) == 6 and len(art.rings) == 1 and len(art.rects) == 1
    r_ring, d = 66, 22
    ox, oy = 0.5, 3.0                     # the file's <g transform="translate(0.5, 3)">

    def centre(deg):
        t = math.radians(deg)
        return (ox + r_ring * (1 + math.cos(t)) + d / 2, oy + r_ring * (1 - math.sin(t)) + d / 2)

    def at(deg, x, y):
        return math.dist(centre(deg), (x, y)) < 0.01

    for deg in (36, 72, 108, 180, 216, 288):
        assert sum(at(deg, x, y) for x, y, _r in art.disks) == 1, deg
    assert all(r == 11 for *_c, r in art.disks)
    (rx, ry, rr, rw), = art.rings
    assert at(144, rx, ry) and rr + rw / 2 == pytest.approx(11)
    sx, sy, sw, sh = art.rects[0]
    assert at(252, sx + sw / 2, sy + sh / 2) and sw == sh == 22
    for cleared in (0, 324):
        everything = [(x, y) for x, y, _r in art.disks] + [(rx, ry), (sx + sw / 2, sy + sh / 2)]
        assert not any(at(cleared, x, y) for x, y in everything)
    assert len(art.glyphs) == 2           # the `w` and the italic `l`


def test_curves_are_flattened_within_the_tolerance():
    p0, p1, p2 = (0.0, 0.0), (5.0, 10.0), (10.0, 0.0)
    pts = [p0] + sa._quad(p0, p1, p2, 0.01)
    for a, b in zip(pts, pts[1:]):
        t = (a[0] / 10 + b[0] / 10) / 2
        mid = (10 * t, 20 * t * (1 - t))
        chord = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        assert math.dist(mid, chord) <= 0.01 + 1e-12


def test_counters_are_cut_and_overlaps_merged_as_nonzero_fill_paints_them(art):
    """The glyphs' contours overlap and cross themselves (a variable font's instance); what
    silk_art writes, each outline with its counters cut in, read even-odd, must paint
    exactly what SVG's nonzero rule paints, at every sampled point."""
    rng = random.Random(7)
    checked = 0
    for g in art.glyphs:
        regs = [sa.fracture(o, h) for o, h in sa.fill_regions(g)]
        xs = [p[0] for c in g for p in c]
        ys = [p[1] for c in g for p in c]
        for _ in range(1000):
            p = (rng.uniform(min(xs), max(xs)), rng.uniform(min(ys), max(ys)))
            want = sa.winding(p, g) != 0
            got = any(sa.inside(p, r) for r in regs)
            assert got == want, p
            checked += want
    assert checked > 600


def test_a_self_crossing_contour_is_painted_by_nonzero():
    """A bow tie wound one way, and a square with a same-way square over it: their union."""
    bow = [(0, 0), (2, 2), (2, 0), (0, 2)]
    loops = sa.nonzero_loops([bow])
    assert len(loops) == 2 and all(abs(sa.area(c)) == pytest.approx(1) for c in loops)
    a = [(0, 0), (2, 0), (2, 2), (0, 2)]
    b = [(1, 1), (3, 1), (3, 3), (1, 3)]
    (u,) = sa.nonzero_loops([a, b])
    assert sa.area(u) == pytest.approx(7)
    hole = [(0.5, 0.5), (0.5, 1.5), (1.5, 1.5), (1.5, 0.5)]
    (reg,) = sa.fill_regions([[(0, 0), (2, 0), (2, 2), (0, 2)], hole])
    assert len(reg[1]) == 1
    f = sa.fracture(*reg)
    assert not sa.inside((1, 1), f) and sa.inside((0.25, 1), f)


def test_the_back_reads_from_the_back():
    """Mirrored: art x runs toward smaller board x."""
    assert sa.to_board((10, 5), (100, 50), 0.2, mirror=True) == (98.0, 51.0)
    assert sa.to_board((10, 5), (100, 50), 0.2, mirror=False) == (102.0, 51.0)

