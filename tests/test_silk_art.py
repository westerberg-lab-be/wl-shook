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


# ---- size ---------------------------------------------------------------------------------
# Measured on the art in its own units (fab-prep Task 4 report: raster morphology of the
# glyphs as silk_art paints them, 0.025 units per pixel, disks by exact distance transform).
# THINNEST: an opening by a disk 2.2 units across leaves both glyphs whole; only taper tips
# and serif corners go (at 1.0 unit, 0.15 mm here, 0.057 mm^2 in all). A stroke thinner than
# the disk would break its glyph. The open circle's ring is 3.74 units (the file's stroke).
THINNEST_STROKE_UNITS = 2.2
RING_STROKE_UNITS = 3.74


def _glyph_gap(art) -> float:
    """The least distance, in art units, between two separate parts of the ink: a glyph and
    the other glyph, or a glyph and a ring item (vertex to edge, which the flattening
    tolerance bounds), and item to item (centre distance less radii)."""
    def seg_d(p, a, b):
        ax, ay = a
        dx, dy = b[0] - ax, b[1] - ay
        L = dx * dx + dy * dy
        t = 0 if L == 0 else max(0, min(1, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L))
        return math.dist(p, (ax + t * dx, ay + t * dy))

    loops = [[c for c in g] for g in art.glyphs]
    items = [(x, y, r) for x, y, r in art.disks] + \
            [(x, y, r + w / 2) for x, y, r, w in art.rings] + \
            [(x + w / 2, y + h / 2, math.hypot(w, h) / 2) for x, y, w, h in art.rects]
    best = math.inf
    for i, a in enumerate(loops):
        for j, b in enumerate(loops):
            if i == j:
                continue
            for c in a:
                for p in c:
                    for d in b:
                        for k in range(len(d)):
                            best = min(best, seg_d(p, d[k], d[(k + 1) % len(d)]))
        for x, y, r in items:
            best = min(best, min(math.dist(p, (x, y)) for c in a for p in c) - r)
    for i, (x0, y0, r0) in enumerate(items):
        for x1, y1, r1 in items[i + 1:]:
            best = min(best, math.dist((x0, y0), (x1, y1)) - r0 - r1)
    return best


def test_the_smallest_strokes_and_gaps_print_at_015_mm(art):
    """PCBWay's least silkscreen line, 0.15 mm (pcbway.com/capabilities.html, read
    2026-12-06), against the art's thinnest stroke, its ring, and its narrowest gap between
    separate parts, each at AVATAR_SCALE. The gap is computed here; it is the glyphs' 8.3
    units (with the target square's corner bounded by its circumscribed circle)."""
    gap = _glyph_gap(gen.avatar_art(0.01))
    assert gap > 5.0
    for units in (THINNEST_STROKE_UNITS, RING_STROKE_UNITS, gap):
        assert gen.AVATAR_SCALE * units >= 0.15, units
    assert gen.CAPTION_SIZE >= 1.0 and gen.CAPTION_SIZE * 0.15 >= 0.15


def test_the_mark_is_about_25_mm_square():
    """The owner's "about 25 mm square" (fab-prep design, 2026-12-06): 24.0 mm at 0.15."""
    x0, y0, x1, y1 = gen.avatar_box()
    assert x1 - x0 == pytest.approx(y1 - y0) and 23.5 <= x1 - x0 <= 27.5


# ---- on the committed board ---------------------------------------------------------------
BOARD = ROOT / "hardware" / "shook" / "shook.kicad_pcb"


def _drilled_pads(text: str) -> list[tuple[str, str, tuple[float, float, float, float] | None,
                                      tuple[float, float, float] | None]]:
    """(ref, kind, rect, circle) for every through-hole and unplated pad: an axis-aligned
    rectangle (x0, y0, x1, y1) for rect/roundrect/oval pads, a circle (x, y, r) for round
    ones. Read from the re-saved board, where a pad's angle is absolute."""
    from kicad_pcb import place_point
    out = []
    for f in re.split(r"\n\t\(footprint ", text)[1:]:
        ref = re.search(r'\(property "Reference" "([^"]+)"', f).group(1)
        m = re.search(r"\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)", f)
        fx, fy, rot = float(m.group(1)), float(m.group(2)), float(m.group(3) or 0)
        for p in re.finditer(r'\(pad "[^"]*" (thru_hole|np_thru_hole) (\w+)\s*'
                             r"\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)\s*"
                             r"\(size ([-\d.]+) ([-\d.]+)\)", f):
            kind, shape = p.group(1), p.group(2)
            x, y = place_point(fx, fy, rot, float(p.group(3)), float(p.group(4)))
            ang = float(p.group(5) or 0)
            w, h = float(p.group(6)), float(p.group(7))
            assert ang % 90 == 0, (ref, ang)
            if ang % 180:
                w, h = h, w
            if shape == "circle":
                out.append((ref, kind, None, (x, y, w / 2)))
            else:
                out.append((ref, kind, (x - w / 2, y - h / 2, x + w / 2, y + h / 2), None))
    return out


def _box_circle(box, x, y, r) -> bool:
    x0, y0, x1, y1 = box
    return math.hypot(max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1)) < r


def _box_box(a, b) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _boss_radius() -> float:
    """enclosure/gen_enclosure.py's BOSS_D_MM / 2, read from its text (importing it needs
    build123d): the printed boss that bears on the back of the board at each bolt."""
    src = (ROOT / "enclosure" / "gen_enclosure.py").read_text()
    return float(re.search(r"^BOSS_D_MM = ([\d.]+)", src, re.M).group(1)) / 2


def _vias(text: str) -> list[tuple[float, float, float, str]]:
    """(x, y, pad diameter, the via's own block) for every via on the board."""
    out = []
    for m in re.finditer(r"\n\t\(via\b", text):
        block = text[m.start() + 2:text.index("\n\t)", m.start() + 2) + 3]
        at = re.search(r"\(at ([-\d.]+) ([-\d.]+)\)", block)
        size = re.search(r"\(size ([-\d.]+)\)", block)
        out.append((float(at.group(1)), float(at.group(2)), float(size.group(1)), block))
    return out


@pytest.mark.committed_board
def test_the_mark_its_clear_space_and_the_caption_hold_no_pad_hole_slot_or_keepout():
    """The art with BRAND.md's clear space, and the caption, hold no through-hole or unplated
    pad (by its real extent), no bolt boss (enclosure BOSS_D_MM, which bears on the back), no
    slot (the board's one Edge.Cuts item is its outline) and no rule area. Vias may run under
    them, tented (the controller's ruling, 2026-12-06; the next test)."""
    text = BOARD.read_text()
    boxes = {"mark and clear space": gen.avatar_clear_box(), "caption": gen.caption_box()}
    pads = _drilled_pads(text)
    assert len(pads) >= 58 and sum(k == "np_thru_hole" for _r, k, _a, _b in pads) >= 4
    boss_r = _boss_radius()
    assert boss_r == pytest.approx(5.75)
    for name, box in boxes.items():
        assert 0 < box[0] and box[2] < gen.W and 0 < box[1] and box[3] < gen.H, name
        hit = [r for r, _k, rect, circ in pads
               if (rect and _box_box(box, rect)) or (circ and _box_circle(box, *circ))]
        assert not hit, (name, hit)
        for bx, by in gen.BOLT_XY_MM:
            assert not _box_circle(box, bx, by, boss_r), (name, bx, by)
    assert text.count('(layer "Edge.Cuts")') == 1
    assert "(keepout" not in text
    # the caption sits one clear space from the art, beside it
    ax0 = gen.avatar_box()[0]
    cx1 = gen.caption_box()[2]
    assert ax0 - cx1 == pytest.approx(22 * gen.AVATAR_SCALE)


def _seg_dist(p, a, b) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
    return math.dist(p, (a[0] + t * dx, a[1] + t * dy))


def _touches_ink(x: float, y: float, r: float, shapes, text_boxes) -> bool:
    """Whether a disk of radius r at (x, y) meets the inked art or a caption line's box."""
    for s in shapes:
        if s[0] == "disk" and math.dist((x, y), s[1:3]) < s[3] + r:
            return True
        if s[0] == "ring" and abs(math.dist((x, y), s[1:3]) - s[3]) < s[4] / 2 + r:
            return True
        if s[0] == "rect" and _box_circle(s[1:], x, y, r):
            return True
        if s[0] == "poly":
            pts = s[1]
            if sa.inside((x, y), pts) or min(
                    _seg_dist((x, y), pts[i], pts[(i + 1) % len(pts)])
                    for i in range(len(pts))) < r:
                return True
    return any(_box_circle(b, x, y, r) for b in text_boxes)


@pytest.mark.committed_board
def test_every_via_under_the_ink_or_the_caption_is_tented_on_the_back_mask():
    """By geometry: each via whose pad meets the mark's ink or a caption line is tented on
    B.Mask, so the silkscreen prints on mask over it, not on an exposed ring (where the fab
    would clip it). A via is tented by the board's setup `(tenting (front yes) (back yes))`
    unless it carries its own `(tenting ...)` override; none may override the back to no.
    Caption lines are bounded by CAPTION_CHAR_W x size per character, 1.7 x size high."""
    text = BOARD.read_text()
    setup = _find_setup(text)
    assert re.search(r"\(tenting\s*\(front yes\)\s*\(back yes\)\s*\)", setup), \
        "the board's setup no longer tents vias on both sides"
    shapes = gen.avatar_shapes()
    text_boxes = [(tx - len(t) * gen.CAPTION_CHAR_W * gen.CAPTION_SIZE, ty, tx,
                   ty + 1.7 * gen.CAPTION_SIZE) for t, tx, ty in gen.caption_lines()]
    vias = _vias(text)
    assert len(vias) > 300
    under = [(x, y, block) for x, y, d, block in vias
             if _touches_ink(x, y, d / 2, shapes, text_boxes)]
    assert under, "no via under the branding: this test no longer exercises anything"
    # no via there overrides the board's tenting (an override could open the back)
    overridden = [(x, y) for x, y, block in under if "(tenting" in block]
    assert not overridden, overridden


def _find_setup(text: str) -> str:
    from kicad_pcb import _find_balanced
    return _find_balanced(text, text.index("\n\t(setup") + 2)


@pytest.mark.committed_board
def test_the_board_carries_the_mark_and_caption_on_the_back_mirrored():
    """Every back-silkscreen item at the board's top level is the mark's or the caption's,
    each caption line is mirrored to read from the back, and the mark's items are the art's:
    six disks, the open circle (stroked, not filled), the square, and the glyphs' outlines,
    all inside the art box."""
    text = BOARD.read_text()
    items = re.findall(r"\n\t\(gr_(poly|circle|rect|text|line|arc)\b(.*?)\n\t\)", text, re.S)
    back = [(k, body) for k, body in items if '(layer "B.SilkS")' in body]
    kinds = sorted(k for k, _b in back)
    n_poly = len(sa.board_shapes(gen.avatar_art(gen.AVATAR_TOL_MM / gen.AVATAR_SCALE),
                                       gen.AVATAR_AT, gen.AVATAR_SCALE, mirror=True)) - 8
    assert kinds == sorted(["circle"] * 7 + ["rect"] + ["poly"] * n_poly + ["text"] * 3)
    for line in gen.CAPTION:
        body = next(b for k, b in back if k == "text" and b.startswith(f' "{line}"'))
        assert "(justify left top mirror)" in body
        h = re.search(r"\(size ([\d.]+) ([\d.]+)\)", body)
        t = re.search(r"\(thickness ([\d.]+)\)", body)
        assert float(h.group(1)) >= 1.0 and float(t.group(1)) >= 0.15
    x0, y0, x1, y1 = gen.avatar_box()
    for k, body in back:
        if k == "text":
            continue
        xs = [float(v) for v in re.findall(r"\((?:xy|start|end|center) ([-\d.]+) [-\d.]+\)", body)]
        ys = [float(v) for v in re.findall(r"\((?:xy|start|end|center) [-\d.]+ ([-\d.]+)\)", body)]
        assert xs and min(xs) >= x0 - 1e-6 and max(xs) <= x1 + 1e-6, k
        assert min(ys) >= y0 - 1e-6 and max(ys) <= y1 + 1e-6, k
    rings = [b for k, b in back if k == "circle" and "(fill no)" in b]
    assert len(rings) == 1
    # mirrored: the open circle (144 degrees, upper left as read) is at the art's larger
    # board x, the target square (252 degrees, lower left) likewise
    cx = float(re.search(r"\(center ([-\d.]+) ", rings[0]).group(1))
    assert cx > (x0 + x1) / 2
