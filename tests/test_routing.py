"""What the routed board must contain, read back from the committed `.kicad_pcb`.

These do NOT re-check what `kicad-cli pcb drc` checks — DRC is the authority on clearance,
shorts and connectivity, it runs in seconds, and duplicating it here would only produce a
second, worse implementation to keep in sync. `hardware/shook/routing.md` carries the real DRC
result.

What these guard instead are the two things DRC cannot see:

1. **That there is any copper at all.** `shook_router.py`'s first two runs reported "78 of 82
   nets routed" and wrote a board containing **zero segments** — every A* search began already
   standing on its own goal. Every other check passed: the file was valid, ERC was clean, the
   footprints were placed. It was caught by one number in a summary line. A test that simply
   insists the board has tracks, vias and a filled pour makes that failure impossible to ship.

2. **Where the switching nets went.** `floorplan.md` puts the LM2660 doubler as far from the
   sensor as the outline allows, because it is the only switcher in the box and the printed
   shell provides no Faraday cage (spec §7.4). One careless trace undoes that, and **DRC does
   not care where a net goes** — no rule in it is about distance from an unrelated part.
"""
import math
import re
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from hardware.gen.shook_router import (  # noqa: E402
    SWITCHING_NETS,
    SWITCHING_SLACK_MM,
    read_pads,
)

BOARD = REPO_ROOT / "hardware/shook/shook.kicad_pcb"

# Matches BOTH serialisations, and this is not defensive programming -- it is the same bug
# this project already catalogued in wl-sync: a net regex that parsed zero nets from a file
# containing 89 of them. `shook_router.py` writes `(net 5)`; once `fill_zones.py` re-saves the
# board through pcbnew, KiCad rewrites it as `(net "ACC_RANGE")` -- a NAME, not a code -- and
# a regex expecting only digits silently matches nothing. The board was fully routed and this
# file reported zero segments.
_SEG_RE = re.compile(
    r"\(segment\s*\n\s*\(start ([-\d.]+) ([-\d.]+)\)\s*\n\s*\(end ([-\d.]+) ([-\d.]+)\)"
    r"\s*\n\s*\(width ([-\d.]+)\)\s*\n\s*\(layer \"([^\"]+)\"\)"
    r"\s*\n\s*\(net (?:(\d+)|\"([^\"]*)\")\)")


def _segments(board: str):
    """(x1, y1, x2, y2, width, layer, net) with `net` as a string, whichever form it took."""
    out = [(float(a), float(b), float(c), float(d), float(w), layer, code or name)
           for a, b, c, d, w, layer, code, name in _SEG_RE.findall(board)]
    # The wl-sync lesson, made local: parsing nothing out of a file that plainly contains
    # segments is a PARSER failure, and must never be reported as an empty board.
    assert out or "(segment" not in board, (
        "parsed zero track segments from a board file that contains `(segment` -- the "
        "serialisation changed again. Fix this regex; do not weaken the assertions that use it."
    )
    return out


@pytest.fixture(scope="module")
def board():
    return BOARD.read_text()


def test_the_board_actually_has_copper_on_it(board):
    """The guard for the zero-segment run described above."""
    segments = _segments(board)
    vias = len(re.findall(r"^\t\(via\b", board, re.M))
    assert len(segments) > 500, (
        f"only {len(segments)} track segments on a board with 82 routable nets -- the router "
        f"reported success and produced nothing, which is exactly how this failed before"
    )
    assert vias > 50, f"only {vias} vias on a two-layer board -- suspiciously few"
    total = sum(math.dist((a, b), (c, d)) for a, b, c, d, _w, _l, _n in segments)
    assert total > 1000, f"total track length is {total:.0f}mm, which cannot route this board"


def test_both_layers_are_used(board):
    """A two-layer board routed entirely on one layer means the router never found the
    second, which is a silent capability loss rather than an error."""
    layers = {s[5] for s in _segments(board)}
    assert layers == {"F.Cu", "B.Cu"}, f"copper only on {layers}"


def test_the_ground_pour_exists_and_is_filled(board):
    """`AGND` is carried by the pour, not by tracks, so an unfilled pour is an open circuit
    across most of the board -- and it looks completely normal in the file.

    `hardware/gen/fill_zones.py` fills it with KiCad's own filler; this asserts that step was
    not skipped. `filled_polygon` blocks are what fill actually produces; a zone with only a
    `polygon` outline is an empty one.
    """
    zones = re.findall(r"^\t\(zone\b", board, re.M)
    assert len(zones) == 1, f"expected exactly one zone (the AGND pour), found {len(zones)}"
    # `(net_name "AGND")` as the router writes it, or `(net "AGND")` once pcbnew re-saves it.
    assert re.search(r'\(net(?:_name)? "AGND"\)', board), "the zone is not on AGND"
    assert "filled_polygon" in board, (
        "the AGND pour has no filled_polygon -- it was never filled. Run:\n"
        "  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/"
        "3.9/bin/python3 hardware/gen/fill_zones.py"
    )


def test_the_doubler_switching_nets_stayed_in_their_corner(board):
    """Measured on the finished copper, not asserted about the router's intent."""
    pads = read_pads(board)
    segments = _segments(board)

    checked = 0
    for net in SWITCHING_NETS:
        pts = [(p.x, p.y) for p in pads if p.net == net]
        if not pts:
            continue
        cluster = math.dist((min(x for x, _ in pts), min(y for _, y in pts)),
                            (max(x for x, _ in pts), max(y for _, y in pts)))
        xs = [x for x, _ in pts]
        ys = [y for _, y in pts]
        for a, b, c, d, _w, _l, n in segments:
            if n == net:
                xs += [a, c]
                ys += [b, d]
        routed = math.dist((min(xs), min(ys)), (max(xs), max(ys)))
        assert routed <= cluster + SWITCHING_SLACK_MM, (
            f"{net} spans {routed:.2f}mm of board from a {cluster:.2f}mm pad cluster. The "
            f"doubler's far-corner placement is being undone by routing, and nothing else "
            f"in this project -- DRC included -- would notice."
        )
        checked += 1
    assert checked, (
        f"none of {SWITCHING_NETS} were found on the board. Either the doubler is gone or "
        f"its nets were renamed; do not delete this test, find the new names -- it is the "
        f"only EMI constraint anything here enforces."
    )


def test_every_track_belongs_to_a_real_net(board):
    """A segment on net 0 is copper attached to nothing, which DRC reports as dangling but
    which is worth catching at the source: it means the router emitted geometry it could not
    name."""
    pad_nets = {p.net for p in read_pads(board) if p.net}
    bad = {s[6] for s in _segments(board) if s[6] in ("0", "") or s[6] not in pad_nets}
    assert not bad, (
        f"track segments on nets {sorted(bad)} that no pad on this board belongs to -- "
        f"copper attached to nothing"
    )


# ---------------------------------------------------------------------------
# The router's own model, tested on synthetic input
#
# The board-level tests above and `kicad-cli pcb drc` both check the OUTPUT. These check the
# two pieces of the router whose errors are silent and systematic rather than visible: a
# clearance model that under-blocks produces a board that looks routed and shorts, and a
# rotation bug misplaces every pad on a rotated footprint identically, so nothing looks odd.
# ---------------------------------------------------------------------------
from hardware.gen import shook_router as R  # noqa: E402


def test_the_clearance_model_actually_keeps_nets_apart():
    """`forbidden_for()` must block every cell a foreign net's track centre could sit in and
    still violate clearance.

    Honest about its reach: this asserts the model is SOUND, and it does not discriminate
    between the radius used before and after the quantisation fix -- both pass it, checked.
    The real clearance failures were found by DRC, not here, and DRC remains the authority.
    What this catches is the model going badly wrong: the original per-net halo, stored
    first-come-first-served so two nets could each route into the shared cells, would fail it
    outright.
    """
    g = R.Grid(10.0, 10.0)
    # one cell of foreign copper in the middle, on F.Cu
    cx = cy = 5.0
    g.stamp_rect(R.F_CU, cx, cy, R.W_SIGNAL, R.W_SIGNAL, 7)   # net id 7
    forbidden = g.forbidden_for(nid=3, width=R.W_SIGNAL)      # a different net

    ix, iy = g.cell(cx, cy)
    assert forbidden[R.F_CU, iy, ix], "the foreign copper's own cell is not blocked"

    # Every cell that is NOT blocked must be far enough away that two 0.2mm tracks there
    # would still clear each other by CLEARANCE.
    need = R.CLEARANCE + R.W_SIGNAL          # centre-to-centre for two W_SIGNAL tracks
    worst = None
    for dy in range(-8, 9):
        for dx in range(-8, 9):
            x, y = ix + dx, iy + dy
            if not (0 <= x < g.nx and 0 <= y < g.ny):
                continue
            if forbidden[R.F_CU, y, x]:
                continue
            d = math.dist(g.mm(x, y), (cx, cy))
            if worst is None or d < worst:
                worst = d
    assert worst is not None, "everything nearby is blocked -- the model is unusably coarse"
    assert worst >= need - 1e-9, (
        f"the nearest ALLOWED cell is {worst:.4f}mm from foreign copper, but two "
        f"{R.W_SIGNAL}mm tracks need {need:.4f}mm centre-to-centre to clear by "
        f"{R.CLEARANCE}mm. The clearance model under-blocks."
    )


def test_the_clearance_model_does_not_block_the_net_it_is_for():
    """The mirror of the above: a net must be free to route up to and along its own copper,
    or nothing connects. A model that blocked everything would pass the test above."""
    g = R.Grid(10.0, 10.0)
    g.stamp_rect(R.F_CU, 5.0, 5.0, R.W_SIGNAL, R.W_SIGNAL, 7)
    own = g.forbidden_for(nid=7, width=R.W_SIGNAL)
    ix, iy = g.cell(5.0, 5.0)
    assert not own[R.F_CU, iy, ix], "net 7 is forbidden from its own copper"


def test_hard_blocked_regions_stay_blocked_for_every_net():
    g = R.Grid(10.0, 10.0)
    g.block_rect(5.0, 5.0, 1.0, 1.0)
    ix, iy = g.cell(5.0, 5.0)
    for nid in (1, 2, 99):
        assert g.forbidden_for(nid, R.W_SIGNAL)[R.F_CU, iy, ix], (
            f"a hard-blocked cell is routable by net {nid}"
        )


@pytest.mark.parametrize("rot,expected", [
    (0,   (12.0 + 1.0, 20.0 + 2.0)),
    (90,  (12.0 + 2.0, 20.0 - 1.0)),
    (180, (12.0 - 1.0, 20.0 - 2.0)),
])
def test_pad_placement_handles_footprint_rotation(rot, expected):
    """A rotation error moves every pad of a rotated footprint by the same wrong amount, so
    the footprint still looks internally consistent and only its position is wrong -- the
    same class of silent, systematic error as a mirrored footprint.

    KiCad rotates a footprint's children CLOCKWISE in its own +Y-down board frame, so a pad at
    local (1, 2) on a footprint at (12, 20) rotated 90 degrees lands at (14, 19), not (10, 21).
    17 of this board's 133 footprints are placed at 90 degrees.
    """
    fp = f'''(footprint "Test:Part"
\t\t(layer "F.Cu")
\t\t(at 12.0 20.0 {rot})
\t\t(property "Reference" "X1"
\t\t\t(at 0 0 0)
\t\t)
\t\t(pad "1" smd rect
\t\t\t(at 1.0 2.0)
\t\t\t(size 0.8 0.4)
\t\t\t(layers "F.Cu" "F.Mask" "F.Paste")
\t\t\t(net 5 "TESTNET")
\t\t)
\t)
'''
    pads = R.read_pads(fp)
    assert len(pads) == 1, pads
    p = pads[0]
    assert (p.x, p.y) == pytest.approx(expected), (
        f"pad at local (1,2) on a footprint at (12,20) rotated {rot} landed at "
        f"({p.x}, {p.y}), expected {expected}"
    )
    # ...and a 90-degree rotation must swap the pad's own width and height
    if rot == 90:
        assert (p.w, p.h) == pytest.approx((0.4, 0.8)), (p.w, p.h)
    else:
        assert (p.w, p.h) == pytest.approx((0.8, 0.4)), (p.w, p.h)


def test_a_via_needs_more_room_than_a_track():
    """The mask a via is checked against must be strictly larger than a track's.

    A via on this board is a 0.6mm pad; a signal track is 0.2mm. Checking a layer change
    against the track mask lets the router drop a via into a gap only wide enough for a
    trace -- on both layers at once. That produced **275 of 279 clearance violations** in a
    real DRC run (235 Track-Via, 31 Pad-Via, 9 Via-Via) while the router reported the board
    routed and every other check passed. The only clue was the pairing in the DRC report:
    almost every violation had a via on one side of it.
    """
    g = R.Grid(12.0, 12.0)
    g.stamp_rect(R.F_CU, 6.03, 6.07, 0.8, 0.95, 7)   # a 0603 pad, off-grid, foreign net
    track = g.forbidden_for(nid=3, width=R.W_SIGNAL)
    via = g.forbidden_for(nid=3, width=R.VIA_PAD)

    assert (via | track == via).all(), (
        "somewhere a via is allowed where a track is not, which is geometrically impossible"
    )
    assert via.sum() > track.sum(), (
        "the via mask is no larger than the track mask -- a 0.6mm via is being checked "
        "against a 0.2mm track's clearance"
    )


def test_the_router_refuses_a_via_where_only_a_track_fits():
    """End to end through `_search`: a layer change must be rejected at a cell that is clear
    for a track but not for a via. Constructed so the ONLY route to the goal is a via at such
    a cell, so a router that used the track mask would find a path and the correct one
    cannot."""
    g = R.Grid(12.0, 12.0)
    nid = 3
    # Foreign copper on both layers, leaving a gap wide enough for a 0.2mm track's centre but
    # not for a 0.6mm via's.
    # 0.75mm offset chosen by measurement, not guessed: below ~0.68mm the gap admits
    # neither, above ~0.95mm it admits both, and the fixture assertions below fail loudly
    # rather than silently testing nothing if that window ever moves.
    gap_y = 6.0
    for layer in (R.F_CU, R.B_CU):
        # full board width, so the channel is sealed left and right by the edge margin and
        # a via inside it is genuinely the only way to the other layer -- otherwise the
        # router simply walks around the ends and the test proves nothing
        g.stamp_rect(layer, 6.0, gap_y - 0.75, 14.0, 0.4, 7)
        g.stamp_rect(layer, 6.0, gap_y + 0.75, 14.0, 0.4, 7)

    track = g.forbidden_for(nid, R.W_SIGNAL)
    via = g.forbidden_for(nid, R.VIA_PAD)
    ix, iy = g.cell(6.0, gap_y)
    assert not track[R.F_CU, iy, ix], "the gap does not admit a track -- fixture is wrong"
    assert via[R.F_CU, iy, ix] or via[R.B_CU, iy, ix], (
        "the gap admits a via too -- fixture is wrong, widen the foreign copper"
    )

    router = R.Router(g, {"TESTNET": nid})
    start = [(R.F_CU, ix, iy)]
    goal = {(R.B_CU, ix, iy)}

    # With the correct mask the layer change is refused, so there is no route.
    assert router._search("TESTNET", start, goal, track, via) is None, (
        "the router placed a via in a gap that only fits a track"
    )
    # Negative control: hand it the TRACK mask for vias -- the bug -- and it finds one.
    assert router._search("TESTNET", start, goal, track, track) is not None, (
        "the fixture cannot distinguish the two masks, so the test above proves nothing"
    )
