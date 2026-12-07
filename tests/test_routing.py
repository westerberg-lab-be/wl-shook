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

2. **Where the switching nets went.** `floorplan.md` put the LM2660 doubler as far from the
   sensor as the outline allowed, because it was the only switcher in the box and the printed
   shell provides no Faraday cage (spec §7.4). One careless trace undoes that, and **DRC does
   not care where a net goes** — no rule in it is about distance from an unrelated part. The
   NP-F power change (2026-12-06) removed the doubler and added no switcher, so the router's
   `SWITCHING_NETS` is empty; the test below keeps it honest in both directions.
"""
import json
import math
import re
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from hardware.gen.shook_router import (  # noqa: E402
    RETIRED_SWITCHING_NETS,
    SWITCHING_NETS,
    SWITCHING_SLACK_MM,
    parse_segments as _segments,
    read_pads,
)

# `parse_segments` is imported, not reimplemented. This file used to carry its own copy of
# that regex, and when pcbnew's re-save changed `(net 5)` to `(net "ACC_X")` only this copy
# was fixed -- so the tests went green while `routing.md`, using the other copy, reported
# zero track segments on a fully routed board.

BOARD = REPO_ROOT / "hardware/shook/shook.kicad_pcb"

@pytest.fixture(scope="module")
def board():
    return BOARD.read_text()


@pytest.mark.committed_board
def test_the_board_actually_has_copper_on_it(board):
    """The guard for the zero-segment run described above."""
    segments = _segments(board)
    vias = len(re.findall(r"^\t\(via\b", board, re.M))
    assert len(segments) > 500, (
        f"only {len(segments)} track segments on a board with 89 routable nets -- the router "
        f"reported success and produced nothing, which is exactly how this failed before"
    )
    assert vias > 50, (
        f"only {vias} vias -- suspiciously few. Every SMD ground pad reaches the inner planes "
        f"through one, so this count cannot be small on a filled 4-layer board"
    )
    total = sum(math.dist((a, b), (c, d)) for a, b, c, d, _w, _l, _n in segments)
    assert total > 1000, f"total track length is {total:.0f}mm, which cannot route this board"


@pytest.mark.committed_board
def test_both_routed_layers_are_used_and_only_those(board):
    """Exactly `F.Cu` and `B.Cu` carry tracks -- no fewer, and no more.

    Two assertions in one equality, and on a 4-layer board they guard opposite mistakes.
    *No fewer*: a board routed entirely on one layer means the router never found the second,
    which is a silent capability loss rather than an error (the original reason for this test).
    *No more*: a track on `In1.Cu` or `In2.Cu` would mean the router had started cutting a
    ground plane -- spec Sec.5.1 is explicit that the inner layers are poured, not searched,
    and it is the premise the whole 4-layer move rests on. Zero track length on them is the
    designed result, which `routing.md`'s own by-layer table says in prose.
    """
    layers = {s[5] for s in _segments(board)}
    assert layers == {"F.Cu", "B.Cu"}, (
        f"tracks are on {sorted(layers)}. Missing one of F.Cu/B.Cu means half the routing "
        f"space went unused; an In1.Cu or In2.Cu track means a signal was routed across a "
        f"ground plane, which is the thing this stackup exists to make impossible."
    )


@pytest.mark.committed_board
def test_the_two_ground_planes_exist_and_are_filled(board):
    """TWO zones now, one per inner layer, and this test used to assert exactly one.

    It was not `xfail`-marked, because it passed on the frozen 2-layer board right up until
    Phase 3 Task 9 regenerated it -- `len(zones) == 1` was true of the artifact and false of
    the design from Task 6 onward. Updated here, at the regeneration, rather than relaxed:
    the count is still exact, it is just 2, and the layers are named.

    `hardware/gen/fill_zones.py` fills both with KiCad's own filler; this asserts that step
    was not skipped. `filled_polygon` blocks are what a fill actually produces; a zone with
    only a `polygon` outline is an empty one.
    """
    summary = R.zone_fill_summary(board)
    assert len(summary) == 2, (
        f"expected exactly two zones (the In1.Cu and In2.Cu ground planes), found "
        f"{len(summary)}: {[(z['net'], z['layer']) for z in summary]}"
    )
    assert {z["layer"] for z in summary} == {"In1.Cu", "In2.Cu"}, (
        f"the ground planes are on {sorted(z['layer'] for z in summary)}, not the two inner "
        f"layers. B.Cu is a routed signal layer now (spec Sec.2.3)."
    )
    assert {z["net"] for z in summary} == {"AGND"}, (
        f"a ground plane is on {sorted(z['net'] for z in summary)} -- one ground, not two "
        f"domains (spec's floating, battery-only scheme)"
    )
    for z in summary:
        assert z["polygons"] >= 1 and z["area_mm2"] > 0, (
            f"the {z['layer']} plane has no filled_polygon -- it was never filled. Run:\n"
            "  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/"
            "3.9/bin/python3 hardware/gen/fill_zones.py"
        )


@pytest.mark.committed_board
def test_each_ground_plane_filled_as_exactly_one_polygon(board):
    """THE PHASE 3 TASK 9 EXPERIMENT, kept as a guard instead of left as a one-off run.

    Task 9 skipped `stitch_ground_islands.py` (deleted 2026-12-06, fab-prep Task 1) on a structural argument -- the planes are inner
    layers the router never routes on (spec Sec.5.1), so no track cuts them and there are no
    islands to stitch -- and was instructed to falsify that argument rather than believe it.
    One filled polygon per plane is the falsifiable form of it. More than one means something
    genuinely fragments an inner plane, which nothing in the current model predicts, and it is
    a stop-and-investigate rather than a thing to run a layer-blind stitcher at.

    The check is LAYER-AWARE, which is the whole point: `stitch_ground_islands.py`'s own
    `filled_islands()` pools every filled polygon from the first `(zone` to end-of-file and
    discards the layer, so on a two-zone board it declares the smaller PLANE a fragment of the
    larger one. `zone_fill_summary()` keeps them apart.

    That this can FAIL is not assumed either: run `zone_fill_summary()` against the Phase 1
    board (`git show <phase-1-sha>:hardware/shook/shook.kicad_pcb`) and it reports 7 polygons
    for that board's single B.Cu pour -- one body of 4678.9 mm² and six fragments of
    0.6-24.6 mm². The parser can see fragmentation; it is this board that has none.
    """
    offenders = [z for z in R.zone_fill_summary(board) if z["polygons"] != 1]
    assert not offenders, (
        "a ground plane filled as more than one polygon:\n  "
        + "\n  ".join(f"{z['layer']} ({z['net']}): {z['polygons']} polygons, areas "
                      f"{[round(a, 1) for a in z['areas_mm2']]} mm²" for z in offenders)
        + "\n\nSTOP. This falsifies the argument Phase 3 Task 9 skipped the island stitcher "
          "on. Understand what fragments an inner plane before repairing it, and do not "
          "resurrect stitch_ground_islands.py (deleted 2026-12-06) for it -- that pass was "
          "layer-blind and would treat the other plane as the fragment."
    )


@pytest.mark.committed_board
def test_pack_sense_stays_clear_of_the_high_pass_nodes(board):
    """NP-F power's long quiet node, measured on the finished copper (Task 6 controller ruling).

    `PACK_SENSE` is the pack-sense divider's ~750 kOhm midpoint, routed from the pack entry in
    the Power corner to the swap marker's comparator in REGION_MARKER -- a path whose ends lie
    either side of the sensor shelf. The ruling: it must not route through the shelf's
    high-pass nodes; if it does, fix it by placement or net order, never by hand. A clean DRC
    cannot see this (it only knows clearance), so it is measured here.

    The floor applies to the HIGH-IMPEDANCE high-pass nodes, FA_* and FB_* (filter-internal,
    inside the shelf). HP_* are unity-follower outputs -- driven -- and must themselves cross
    the channel PACK_SENSE runs down; shook_router.DRIVEN_HP_NET_RE says why, and routing.md
    reports their approach."""
    q = R.quiet_node_separation(board)
    assert q["segments"] > 0, "PACK_SENSE has no copper -- the measurement checked nothing"
    assert q["closest_mm"] >= R.QUIET_NODE_MIN_SEPARATION_MM, (
        f"PACK_SENSE comes {q['closest_mm']:.2f} mm (edge to edge, same layer) from "
        f"{q['closest_to']}, under the {R.QUIET_NODE_MIN_SEPARATION_MM} mm floor. Fix it by "
        f"placement or net order (shook_router.net_order), never by hand.")


def test_the_separation_measure_sees_a_parallel_run():
    """Positive control for the measurement above: two parallel tracks 0.5 mm apart on the
    same layer must measure 0.5 - 0.2 = 0.3 mm edge to edge; on different layers, not at all;
    and a driven HP_* output is not in the floored set."""
    def seg(x1, y1, x2, y2, layer, net):
        return (f'\t(segment\n\t\t(start {x1} {y1})\n\t\t(end {x2} {y2})\n'
                f'\t\t(width 0.2)\n\t\t(layer "{layer}")\n\t\t(net "{net}")\n\t)\n')
    same = seg(0, 0, 10, 0, "F.Cu", "PACK_SENSE") + seg(0, 0.5, 10, 0.5, "F.Cu", "FA_X")
    q = R.quiet_node_separation(same)
    assert q["closest_mm"] == pytest.approx(0.3, abs=1e-9) and q["closest_to"] == "FA_X", q
    other = seg(0, 0, 10, 0, "F.Cu", "PACK_SENSE") + seg(0, 0.5, 10, 0.5, "B.Cu", "FA_X")
    assert R.quiet_node_separation(other)["closest_to"] is None
    crossing = seg(0, 0, 10, 0, "F.Cu", "PACK_SENSE") + seg(5, -3, 5, 3, "F.Cu", "FB_Z")
    assert R.quiet_node_separation(crossing)["closest_mm"] < 0
    driven = seg(0, 0, 10, 0, "F.Cu", "PACK_SENSE") + seg(0, 0.5, 10, 0.5, "F.Cu", "HP_X")
    assert R.quiet_node_separation(driven)["closest_to"] is None
    assert R.quiet_node_separation(driven, victims=R.DRIVEN_HP_NET_RE)["closest_to"] == "HP_X"


@pytest.mark.committed_board
def test_every_switching_net_stayed_in_its_corner(board):
    """Measured on the finished copper, not asserted about the router's intent.

    Was `test_the_doubler_switching_nets_stayed_in_their_corner`, which ended "do not delete
    this test, find the new names". NP-F power (2026-12-06) removed the doubler and there are
    no new names: every IC that change added is certified non-switching
    (`npf_budget.NON_SWITCHING`, tests/test_netlist.py), so `SWITCHING_NETS` is empty. The
    test keeps both halves: with names declared it measures them as before; with none
    declared it fails if the doubler's own nets are on the board anyway -- a switcher back
    without its constraint -- so the empty tuple cannot quietly coexist with one."""
    pads = read_pads(board)
    segments = _segments(board)
    if not SWITCHING_NETS:
        on_board = {p.net for p in pads}
        back = sorted(set(RETIRED_SWITCHING_NETS) & on_board)
        assert RETIRED_SWITCHING_NETS, "nothing to look for -- the guard is vacuous"
        assert not back, (
            f"{back} are on the board while shook_router.SWITCHING_NETS is empty: a switcher "
            f"is back without its locality constraint. Declare its nets there.")
        return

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
        f"none of {SWITCHING_NETS} were found on the board. Either the switcher is gone or "
        f"its nets were renamed; find the new names, or empty SWITCHING_NETS with the reason."
    )


@pytest.mark.committed_board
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
# Task 6 (Phase 3, 4 layers): ground planes on the inner layers.
#
# This tests what the function EMITS, the same way the tests below test the router's model on
# synthetic input rather than the board. It was written that way because the committed board
# was frozen at its 2-layer state until Task 9; Task 9 has now regenerated it, and the
# board-level counterpart lives above
# (`test_the_two_ground_planes_exist_and_are_filled`). Both are kept: this one fails if the
# generator regresses even before anyone re-routes, that one fails if the committed artifact
# stops matching the generator.
# ---------------------------------------------------------------------------
from hardware.gen.shook_router import render_ground_planes  # noqa: E402


def test_render_ground_planes_emits_one_zone_per_inner_layer():
    """Spec Sec.2.3: In1.Cu references F.Cu and In2.Cu references B.Cu. One plane would leave
    one signal layer without a reference, which is SU-001 -- the finding the 4-layer move
    exists to clear (spec Sec.5.4: "GP-001 (x41) and SU-001 clear structurally -- every signal
    on either outer layer references an unbroken plane"). B.Cu is a routed signal layer now,
    not a pour.
    """
    txt = render_ground_planes(96.0, 66.0, {"AGND": 13})
    assert txt.count("(zone") == 2
    assert '"In1.Cu"' in txt and '"In2.Cu"' in txt
    assert '"B.Cu"' not in txt, "B.Cu is a routed signal layer now, not a pour"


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
    (270, (12.0 - 2.0, 20.0 + 1.0)),
])
def test_pad_placement_handles_footprint_rotation(rot, expected):
    """A rotation error moves every pad of a rotated footprint by the same wrong amount, so
    the footprint still looks internally consistent and only its position is wrong -- the
    same class of silent, systematic error as a mirrored footprint.

    KiCad rotates a footprint's children CLOCKWISE in its own +Y-down board frame, so a pad at
    local (1, 2) on a footprint at (12, 20) rotated 90 degrees lands at (14, 19), not (10, 21).
    17 of this board's 133 footprints are placed at 90 degrees.

    The fixture writes the pad the way KiCad does: its X/Y footprint-local, its ANGLE absolute
    (library angle 0 + the footprint's rotation; kicad_pcb.py constraint 6). It used to give
    the pad no angle at all on a rotated footprint -- a file KiCad never writes -- and so it
    passed a reader that added the footprint's rotation to the pad's and swapped a real
    board's rotated pads twice, i.e. not at all (NP-F power Task 6: the balancer, a SOIC-16
    turned 90 degrees, routed straight through its own pads).
    """
    fp = f'''(footprint "Test:Part"
\t\t(layer "F.Cu")
\t\t(at 12.0 20.0 {rot})
\t\t(property "Reference" "X1"
\t\t\t(at 0 0 0)
\t\t)
\t\t(pad "1" smd rect
\t\t\t(at 1.0 2.0 {rot})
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
    # ...and a 90- or 270-degree rotation must swap the pad's own width and height, once
    if rot % 180 == 90:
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


# ---------------------------------------------------------------------------
# Task 7 (Phase 3, 4 layers): via anti-pads in the clearance model.
#
# On two layers a via passed through nothing. On four it passes through both ground planes
# (Task 6), and each needs a clearance void around the barrel -- an anti-pad -- or the via
# shorts to the plane. Because the planes are emitted UNFILLED, a DRC run on the unfilled
# board cannot see an undersized one: the clearance model tested here is the only gate.
# ---------------------------------------------------------------------------


def test_a_via_gets_an_antipad_in_both_ground_planes():
    """On four layers a via passes through both planes. Without an anti-pad it shorts to
    ground -- and because the planes are emitted unfilled, DRC on the unfilled board cannot
    see it. The clearance model is the only gate."""
    assert R.ANTIPAD_D >= R.VIA_PAD + 2 * R.CLEARANCE


def test_an_antipad_needs_more_room_than_a_via():
    """The mask a via is checked against on a 4-layer board must be strictly larger than the
    mask that only accounts for its own routed-layer pad -- the same property
    `test_a_via_needs_more_room_than_a_track` proves for VIA_PAD over a track's width, one
    size class up.

    This tests `forbidden_for()`, the underlying size relation, and is deliberately kept as
    such: it says ANTIPAD_D really is the bigger radius. WHICH obstacles it is applied to is a
    separate question, answered by `forbidden_via()` and by the test below.
    """
    g = R.Grid(12.0, 12.0)
    g.stamp_rect(R.F_CU, 6.03, 6.07, 0.8, 0.95, 7)   # a 0603 pad, off-grid, foreign net
    via = g.forbidden_for(nid=3, width=R.VIA_PAD)
    antipad = g.forbidden_for(nid=3, width=R.ANTIPAD_D)

    assert (antipad | via == antipad).all(), (
        "somewhere an antipad-sized via is allowed where a VIA_PAD-sized one is not, which "
        "is geometrically impossible"
    )
    assert antipad.sum() > via.sum(), (
        "the antipad mask is no larger than the plain via mask -- ANTIPAD_D is not actually "
        "bigger than VIA_PAD in the clearance model"
    )


def test_forbidden_via_spends_antipad_room_only_on_copper_that_pierces_the_planes():
    """**Phase 3 Task 9: the anti-pad radius applies to through objects, not to everything.**

    Task 7's argument is exact and is about ONE class of obstacle -- a foreign via or
    through-hole pad punches its own anti-pad through `In1.Cu`/`In2.Cu`, and
    `VIA_PAD/2 + CLEARANCE + ANTIPAD_D/2 = ANTIPAD_D` is what leaves the two anti-pad circles
    tangent rather than overlapping. A foreign TRACK or SMD pad punches nothing through either
    plane, so it has no anti-pad to stay clear of and the rule against it is ordinary
    clearance, `CLEARANCE + VIA_PAD/2`.

    Asserted both ways on one geometry, because either half alone is satisfiable by a mistake:
    a check that always used ANTIPAD_D passes the first assertion, and one that always used
    VIA_PAD passes the second.
    """
    def _mask(pierces: bool):
        g = R.Grid(12.0, 12.0)
        g.stamp_rect(R.F_CU, 6.0, 6.0, 0.6, 0.6, 7)      # foreign copper, one via-pad wide
        if pierces:
            g.mark_pierce_rect(6.0, 6.0, 0.6, 0.6)       # ...and it is a barrel
        return g, g.forbidden_via(nid=3)

    g, piercing = _mask(True)
    _g2, surface = _mask(False)

    assert (piercing | surface == piercing).all(), (
        "somewhere the piercing mask ALLOWS a via the surface mask forbids -- the two radii "
        "are the wrong way round"
    )
    assert piercing.sum() > surface.sum(), (
        "forbidden_via() reserves the same room against a bare track as against a via "
        "barrel. Either `pierces` is never stamped, or both branches use the same radius."
    )

    # And the GAP between the two radii is the specific one the reasoning names, not merely
    # positive. Measured as a difference rather than as two absolute distances on purpose:
    # an absolute distance from the copper's centre also carries `stamp_rect()`'s own
    # over-cover (it marks every cell the rectangle TOUCHES, so a 0.6mm bar occupies 0.75mm
    # of grid) plus the dilation disc's rounding up to a whole number of cells. Both of those
    # are shared by the two masks and cancel in the difference; what is left is exactly the
    # quantity under test.
    ix, iy0 = g.cell(6.0, 6.0)

    def _first_free(mask):
        return next(dy for dy in range(0, 40) if not mask[R.F_CU, iy0 + dy, ix]) * R.GRID

    extra = _first_free(piercing) - _first_free(surface)
    expected = (R.ANTIPAD_D - R.VIA_PAD) / 2          # 0.15mm of extra radius, by definition
    assert abs(extra - expected) <= R.GRID, (
        f"piercing copper reserves {extra:.3f}mm more room than surface copper; Task 7's "
        f"arithmetic makes that {expected:.3f}mm (to one {R.GRID}mm grid cell). Either the "
        f"wrong radius is applied to one of the two classes, or ANTIPAD_D has moved without "
        f"this reasoning being revisited."
    )


def test_the_pierces_mask_is_stamped_at_every_site_that_makes_a_hole():
    """`forbidden_via()` is only as good as the mask it reads, and that mask is stamped at
    three separate sites. A missed one does not fail loudly -- it silently downgrades an
    obstacle to surface copper and the anti-pad spacing quietly stops applying to it.

    The three sites, each asserted here:

    1. `build_grid()`, for a DRILLED pad. Gated on `p.drill > 0`, the same test `mark_hole()`
       already uses, and deliberately NOT on `p.is_th` or on "stamped to both layers":
       `build_grid()` also stamps no-net SMD pads to both layers, and they pierce nothing.
    2. `Router._commit()`, for a via it places.
    3. `_rebuild()`, replaying the via list after a rip-up. This is the one that would rot
       unnoticed: `build_grid()` rebuilds `pierces` from the pads only, so without the replay
       every via placed before a rip-up comes back as ordinary surface copper.
    """
    smd = R.Pad("R1", "1", "N", 3.0, 3.0, 0.8, 0.95, "F.Cu", False, drill=0.0)
    tht = R.Pad("J1", "1", "N", 8.0, 8.0, 1.5, 1.5, "*.Cu", True, drill=0.8)
    pads = [smd, tht]
    net_ids = {"N": 1}

    g = R.build_grid(pads, net_ids, 12.0, 12.0)
    ix_t, iy_t = g.cell(tht.x, tht.y)
    ix_s, iy_s = g.cell(smd.x, smd.y)
    assert g.pierces[iy_t, ix_t], "a drilled pad is not marked as piercing (site 1)"
    assert not g.pierces[iy_s, ix_s], (
        "an SMD pad is marked as piercing -- it has no drill and punches nothing through "
        "In1.Cu/In2.Cu, so this would spend anti-pad room on it"
    )

    # Site 2: a via placed by _commit(), reached through its real caller.
    router = R.Router(g, net_ids)
    router._commit("N", [(R.F_CU, 20, 20), (R.B_CU, 20, 20)], R.W_SIGNAL)
    vx, vy = router.vias[0][0], router.vias[0][1]
    ix_v, iy_v = g.cell(vx, vy)
    assert g.pierces[iy_v, ix_v], "a via placed by _commit() is not marked as piercing (site 2)"

    # Site 3: the same via must survive a rebuild.
    R._rebuild(router, pads, 12.0, 12.0)
    assert router.g.pierces[iy_v, ix_v], (
        "a via's barrel was lost from the pierces mask across _rebuild() -- after any rip-up "
        "it would be treated as surface copper and stop reserving anti-pad room (site 3)"
    )
    assert router.g.pierces[iy_t, ix_t], "the drilled pad was lost across _rebuild()"


def _sealed_gap(g, cx, cy, offset, length, pierces: bool):
    """Two foreign bars sealing a corridor on BOTH layers, `offset` mm either side of (cx, cy).

    `pierces` is what Phase 3 Task 9 added and is the whole point of these fixtures now: the
    same geometry is a hard stop for a via when the bars are through objects and is passable
    when they are surface copper. Before Task 9 the bars were bare `stamp_rect()` copper --
    i.e. surface copper -- and the tests below asserted that a via could NOT pass them, which
    is the behaviour the over-broad model produced and not the behaviour that is correct.
    """
    for layer in (R.F_CU, R.B_CU):
        g.stamp_rect(layer, cx, cy - offset, length, 0.4, 7)
        g.stamp_rect(layer, cx, cy + offset, length, 0.4, 7)
    if pierces:
        g.mark_pierce_rect(cx, cy - offset, length, 0.4)
        g.mark_pierce_rect(cx, cy + offset, length, 0.4)


def _assert_gap_is_at_the_boundary(g, cx, cy, offset, length):
    """Fixture self-check, both ways: this corridor must admit a via past SURFACE bars and
    refuse one past PIERCING bars. Fail loudly, not silently, if the window ever moves."""
    ix, iy = g.cell(cx, cy)

    gp = R.Grid(g.nx * R.GRID - R.GRID, g.ny * R.GRID - R.GRID)
    _sealed_gap(gp, cx, cy, offset, length, pierces=True)
    assert gp.forbidden_via(3)[R.F_CU, iy, ix] or gp.forbidden_via(3)[R.B_CU, iy, ix], (
        "the gap admits a via even past PIERCING bars -- fixture is wrong, narrow the offset"
    )

    gs = R.Grid(g.nx * R.GRID - R.GRID, g.ny * R.GRID - R.GRID)
    _sealed_gap(gs, cx, cy, offset, length, pierces=False)
    assert not (gs.forbidden_via(3)[R.F_CU, iy, ix] or gs.forbidden_via(3)[R.B_CU, iy, ix]), (
        "the gap refuses a via even past SURFACE bars -- fixture is wrong, widen the offset; "
        "as written the test below cannot tell the two radii apart"
    )


def test_route_net_reserves_the_antipad_diameter_for_a_via():
    """The constant alone proves nothing if nothing reserves it -- this exercises
    `Router.route_net()` itself, not a hand-built mask, so it only passes once the grid's
    real via-placement check uses ANTIPAD_D.

    Same construction as `test_the_router_refuses_a_via_where_only_a_track_fits` (a gap
    sealed on both layers, sized so the ONLY possible connection is a via at the gap's own
    (x, y)) but measured against the VIA_PAD-vs-ANTIPAD_D boundary instead of the
    track-vs-via one: at a 0.90mm half-gap, a VIA_PAD-sized check admits a via there and an
    ANTIPAD_D-sized one does not (measured: the window is ~0.84-0.94mm).

    **UPDATED AT PHASE 3 TASK 9, and it is now a two-sided guard.** The bars used to be bare
    `stamp_rect()` copper, i.e. SURFACE copper, and this test asserted a via could not pass
    them. That was the over-broad model's behaviour, not the correct one: a track or SMD pad
    punches no anti-pad through the planes, so there is nothing for the new via's anti-pad to
    stay tangent to. The bars are now marked as through objects, which is the case Task 7's
    arithmetic actually governs -- and the surface-copper case is asserted too, in the other
    direction, so this cannot pass again by reserving ANTIPAD_D against everything.
    """
    nid = 3
    gap_y = 6.0
    offset = 0.90
    g = R.Grid(12.0, 12.0)
    _sealed_gap(g, 6.0, gap_y, offset, 14.0, pierces=True)
    _assert_gap_is_at_the_boundary(g, 6.0, gap_y, offset, 14.0)

    router = R.Router(g, {"TESTNET": nid})
    pad_top = R.Pad("X1", "1", "TESTNET", 6.0, gap_y, 0.3, 0.3, "F.Cu", False)
    pad_bot = R.Pad("X2", "1", "TESTNET", 6.0, gap_y, 0.3, 0.3, "B.Cu", False)
    router.route_net("TESTNET", [pad_top, pad_bot], R.W_SIGNAL)

    assert router.failed, (
        "route_net() dropped a via past PIERCING bars that only clear a VIA_PAD-sized check "
        "-- ANTIPAD_D is defined but not reserved against through objects"
    )

    # The other direction: identical geometry, surface copper, and the via must now fit.
    g2 = R.Grid(12.0, 12.0)
    _sealed_gap(g2, 6.0, gap_y, offset, 14.0, pierces=False)
    router2 = R.Router(g2, {"TESTNET": nid})
    router2.route_net("TESTNET", [pad_top, pad_bot], R.W_SIGNAL)
    assert not router2.failed, (
        "route_net() refused a via past SURFACE bars at the same spacing. A track or SMD pad "
        "has no anti-pad in In1.Cu/In2.Cu, so ANTIPAD_D is not the rule against it -- this "
        "is the over-constraint Phase 3 Task 9 removed, coming back."
    )


def test_drop_to_pour_reserves_the_antipad_diameter_for_a_via():
    """Review finding: `route_net()`'s own wiring was tested, but `drop_to_pour()` and
    `repair_pour_islands()` -- the other two call sites Task 7 changed -- had no coverage at
    all, so a regression in either would have passed the whole suite. This one covers
    `drop_to_pour()`, the call site that places the FIRST via for every AGND pad.

    Same fixture technique as `test_route_net_reserves_the_antipad_diameter_for_a_via`,
    including its Phase 3 Task 9 update: the sealing bars are through objects, because that is
    the class Task 7's tangency argument governs, and the surface-copper case is asserted in
    the other direction so the test cannot pass by over-reserving against everything.
    """
    nid = 3
    gap_y = 6.0
    offset = 0.90
    g = R.Grid(12.0, 12.0)
    _sealed_gap(g, 6.0, gap_y, offset, 14.0, pierces=True)
    _assert_gap_is_at_the_boundary(g, 6.0, gap_y, offset, 14.0)

    pad = R.Pad("J1", "1", "AGND", 6.0, gap_y, 0.3, 0.3, "F.Cu", False)
    router = R.Router(g, {"AGND": nid})
    stats = router.drop_to_pour("AGND", [pad], reach_mm=3.0)
    assert stats["failed"] == ["J1.1"], (
        "drop_to_pour() dropped a via past PIERCING bars that only clear a VIA_PAD-sized "
        f"check -- ANTIPAD_D is not reserved against through objects here -- got {stats}"
    )

    g2 = R.Grid(12.0, 12.0)
    _sealed_gap(g2, 6.0, gap_y, offset, 14.0, pierces=False)
    stats2 = R.Router(g2, {"AGND": nid}).drop_to_pour("AGND", [pad], reach_mm=3.0)
    assert stats2["failed"] == [], (
        "drop_to_pour() refused a via past SURFACE bars at the same spacing -- the Phase 3 "
        f"Task 9 over-constraint is back -- got {stats2}"
    )


def test_repair_pour_islands_reserves_the_antipad_diameter_for_a_via():
    """The same wiring gap, through the third and last call site Task 7 changed.

    A small board (14mm x 3mm) so the gap corridor itself is B.Cu's only sizeable free
    region -- `pour_components()` calls it 'main' without needing extra foreign copper
    stamped elsewhere just to make the corridor dominate. With no prior `drop_to_pour()`
    call, this net has no routed copper at all, so `repair_pour_islands()` treats the pad as
    trivially stranded (an empty existing-copper set can never satisfy "already reaches
    main") and always attempts a repair -- exactly the code path this test needs to reach.

    Phase 3 Task 9 updated this the same way as its two siblings -- piercing bars for the
    assertion Task 7's argument supports, surface bars for the complementary one -- and left
    the function itself reachable here even though `REPAIR_POUR_ISLANDS` now gates its call
    site off. The method is called directly, so the gate does not hide it: if Task 10 ever
    re-enables it, this guard is still live.
    """
    nid = 3
    gap_y = 1.5
    offset = 0.90
    pad = R.Pad("J1", "1", "AGND", 7.0, gap_y, 0.3, 0.3, "F.Cu", False)

    g = R.Grid(14.0, 3.0)
    _sealed_gap(g, 7.0, gap_y, offset, 20.0, pierces=True)
    _assert_gap_is_at_the_boundary(g, 7.0, gap_y, offset, 20.0)

    stats = R.Router(g, {"AGND": nid}).repair_pour_islands("AGND", [pad], reach_mm=6.0)
    assert "J1.1" in stats["stranded"], (
        f"fixture is wrong -- expected a trivial strand (no prior routed copper), got {stats}"
    )
    assert stats["failed"] == ["J1.1"], (
        "repair_pour_islands() dropped a via past PIERCING bars that only clear a "
        f"VIA_PAD-sized check -- ANTIPAD_D is not reserved here -- got {stats}"
    )

    g2 = R.Grid(14.0, 3.0)
    _sealed_gap(g2, 7.0, gap_y, offset, 20.0, pierces=False)
    stats2 = R.Router(g2, {"AGND": nid}).repair_pour_islands("AGND", [pad], reach_mm=6.0)
    assert stats2["failed"] == [], (
        "repair_pour_islands() refused a via past SURFACE bars at the same spacing -- the "
        f"Phase 3 Task 9 over-constraint is back -- got {stats2}"
    )


# ---------------------------------------------------------------------------------------
# Pad SHAPE. `size` is a bounding box, not the copper -- see Pad.contains().
# ---------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "shape, w, h, point, expected",
    [
        # A circle fills 79% of its bounding box. The box CORNER is the failure that cost
        # 26 pads: inside `size`, outside the copper.
        ("circle", 2.0, 2.0, (0.99, 0.0), True),     # on the axis, just inside the radius
        ("circle", 2.0, 2.0, (0.70, 0.70), True),    # diagonal, r=0.990 -- inside
        ("circle", 2.0, 2.0, (0.71, 0.71), False),   # diagonal, r=1.004 -- outside,
        # and this pair is deliberate: 0.01mm apart across the boundary, because the
        # first draft of this test asserted True for BOTH and was caught by the code.
        ("circle", 2.0, 2.0, (0.9, 0.9), False),     # box corner region -- NOT copper
        ("circle", 2.0, 2.0, (1.01, 0.0), False),    # past the radius
        # KiCad's oval is a stadium, not an ellipse: the straight flanks are full-width.
        ("oval", 4.0, 2.0, (1.0, 0.99), True),       # flank, near the long edge
        ("oval", 4.0, 2.0, (1.95, 0.9), False),      # inside the box, outside the end cap
        ("rect", 2.0, 1.0, (0.99, 0.49), True),      # a rect really is its box
        ("rect", 2.0, 1.0, (1.01, 0.0), False),
    ],
)
def test_pad_contains_uses_the_real_shape_not_the_bounding_box(shape, w, h, point, expected):
    """`Pad.contains()` is what stops the router connecting to bare board beside a pad.

    The router stamps pad copper as a rectangle on purpose -- that is CONSERVATIVE for
    clearance and must stay. What may not be conservative is the choice of connection point,
    because a cell inside the box but outside the copper produces a track that starts next to
    the pad rather than on it. DRC calls that unconnected; the router cannot see it at all.
    """
    p = R.Pad("X", "1", "NET", 0.0, 0.0, w, h, "F.Cu", False, shape=shape)
    assert p.contains(*point) is expected


@pytest.mark.committed_board
def test_no_track_ends_inside_a_pads_bounding_box_but_off_its_copper(board):
    """The general form of the defect, asserted against the real board.

    A track endpoint that lands in the gap between a pad's bounding box and its actual copper
    is the exact signature: the router believes it connected, the file is valid, ERC is clean,
    and only a DRC run reports "Track [NET] ... unconnected to Pad N [NET]". It cost 26 pads
    and most of 40 unconnected items -- every through-hole part on this board -- and it
    survived a full DRC-checked routing run because an earlier fix for the same failure had
    tested the pad RECTANGLE and looked like it already covered this.
    """
    pads = R.read_pads(board)
    ends = {}
    for m in re.finditer(
        r'\(segment\s*\(start ([-\d.]+) ([-\d.]+)\)\s*\(end ([-\d.]+) ([-\d.]+)\)'
        r'\s*\(width [-\d.]+\)\s*\(layer "[^"]+"\)\s*\(net\s+(?:\d+\s+)?"?([^")]*)"?\)',
        board,
    ):
        net = m.group(5).strip('"')
        ends.setdefault(net, []).append((float(m.group(1)), float(m.group(2))))
        ends[net].append((float(m.group(3)), float(m.group(4))))
    assert ends, (
        "parsed no track endpoints from the board -- PARSER failure, not an unrouted board; "
        "this assertion would otherwise pass having checked nothing"
    )

    # The defect is a pad whose ONLY apparent connection is off its copper -- not merely any
    # endpoint in the corner region. Those two are different, and asserting the broad version
    # over-triggers: a track that PASSES THROUGH a pad puts an intermediate vertex wherever the
    # grid path bends, which can land in a rounded corner while the adjacent segment still
    # covers the pad completely. Two such vertices exist on this board (`R8.1`, `U6.9`) and DRC
    # confirms both pads are connected -- 0 dangling tracks. Flagging them would be a test
    # reporting a defect the board does not have, which is its own kind of failure.
    stranded = []
    for p in pads:
        if not p.net or p.net not in ends:
            continue
        in_box = [e for e in ends[p.net]
                  if abs(e[0] - p.x) <= p.w / 2 + 1e-9 and abs(e[1] - p.y) <= p.h / 2 + 1e-9]
        if in_box and not any(p.contains(*e) for e in in_box):
            d = min(math.dist(e, (p.x, p.y)) for e in in_box)
            stranded.append(
                f"{p.ref}.{p.num} ({p.net}, {p.shape} {p.w}x{p.h}): every track endpoint that "
                f"reaches it is off its copper -- nearest {d:.3f}mm from centre"
            )
    assert not stranded, (
        "pads whose only track endpoints lie between the bounding box and the real copper:\n  "
        + "\n  ".join(sorted(set(stranded)))
    )


# ---------------------------------------------------------------------------
# Task 8 (Phase 3, 4 layers): design rules.
#
# `write_design_rules()` writes into `shook.kicad_pro`, not the board -- tested here against
# a temp project file, never the committed one.
# ---------------------------------------------------------------------------


def test_write_design_rules_declares_four_layers_and_keeps_the_net_class_clearance(tmp_path):
    """The two assertions this task's brief states in prose: the project file declares a
    4-layer copper count, and the net-class clearance is still CLEARANCE.

    The first is asserted against `write_design_rules()`'s own return value, not a
    `shook.kicad_pro` JSON key -- investigated first (see that function's docstring):
    `board.design_settings` has no field for copper layer count anywhere in KiCad's own
    schema, checked against both the real committed project file and KiCad 10.0.5's own
    libkicommon binary. Layer count is a `.kicad_pcb`-only concept (Task 5's `kicad_pcb.py`
    already writes it correctly); inventing a same-shaped JSON key here that KiCad would
    silently ignore is exactly the failure this function's own docstring already warns
    about, one paragraph up: a value that looks checked and is not.

    The second -- both `min_clearance` (the rule-checker's floor) and the Default net
    class's own `clearance` (what DRC actually applies between two nets) -- reflects the
    docstring's second recorded lesson: setting only one of them left DRC reporting a
    violation against KiCad's own default net class while the file claimed the board was
    designed to 0.15mm.
    """
    project = tmp_path / "test.kicad_pro"
    result = R.write_design_rules(project)

    assert result["copper_layers"] == 4

    written = json.loads(project.read_text())
    rules = written["board"]["design_settings"]["rules"]
    default = next(c for c in written["net_settings"]["classes"] if c["name"] == "Default")

    assert rules["min_clearance"] == R.CLEARANCE
    assert default["clearance"] == R.CLEARANCE


# ---------------------------------------------------------------------------
# Task 9 (Phase 3): the injection anchor.
#
# A regression test for a defect that cost this task a complete route and produced a board
# that looked entirely normal. Tested against synthetic board text, never the committed
# board: the committed board is the ONE state where the bug cannot be observed, because a
# correctly injected board and a correctly-hardened injector agree on it.
# ---------------------------------------------------------------------------


class _FakeRouter:
    """Enough of `Router` for `inject_copper()`: it only reads `.segments` and `.vias`."""
    #          x1,  y1,   x2,  y2,  layer,   width, net -- render_segments()'s own order
    segments = [(1.0, 2.0, 3.0, 2.0, R.F_CU, 0.2, "AGND")]
    vias = [(4.0, 5.0, "AGND")]


def _board_text(footprint_embedded_fonts: int, net_table: bool = True) -> str:
    """A minimal board in one of the three states the real file is ever in.

    `footprint_embedded_fonts=0, net_table=True` is what `gen_shook_pcb.py` writes. One
    `(embedded_fonts no)` per footprint plus no net table is what BOTH `kicad-cli pcb upgrade`
    and a pcbnew re-save produce -- measured on the real board, see
    `assert_freshly_generated()`'s own table.
    """
    fps = "".join(
        '\t(footprint "Test:FP"\n\t\t(layer "F.Cu")\n\t\t(embedded_fonts no)\n\t)\n'
        for _ in range(footprint_embedded_fonts)
    )
    table = '\t(net 0 "")\n\t(net 13 "AGND")\n' if net_table else ""
    return ('(kicad_pcb\n\t(version 20241229)\n' + table + fps
            + "\t(embedded_fonts no)\n)\n")


def test_inject_copper_puts_copper_at_the_top_level_of_a_freshly_generated_board():
    """The good case, asserted on STRUCTURE rather than on "it did not crash".

    The bug this guards did not crash, did not unbalance the file and did not change the
    summary line. The only observable was indentation: the copper went in at two tabs,
    inside a footprint, instead of at one tab beside them.
    """
    out = R.inject_copper(_board_text(0), _FakeRouter(), {"AGND": 13}, 96.0, 66.0,
                          cutouts=())
    assert "\n\t(segment\n" in out, "no top-level `(segment` -- copper was not injected at all"
    assert "\n\t\t(segment\n" not in out, (
        "a `(segment` is indented two tabs, i.e. nested inside a footprint. That is the "
        "Task 9 defect: paren-balanced, plausible-looking, and structurally wrong."
    )
    assert "\n\t(zone\n" in out and "\n\t\t(zone\n" not in out
    # ...and the anchor itself survives exactly once, still at the top level.
    assert len(re.findall(r"^\t\(embedded_fonts no\)$", out, re.M)) == 1


def test_inject_copper_still_finds_the_right_line_on_a_resaved_board():
    """The anchor alone does NOT reject a re-saved board, and that is deliberate.

    A re-saved board has one top-level `(embedded_fonts no)` and 133 footprint-level ones, so
    the line-anchored pattern resolves it correctly and unambiguously. Asserting refusal here
    would be asserting a side effect of the OLD bug rather than a property worth having --
    what makes a re-saved board unroutable is the missing net table, which
    `assert_freshly_generated()` is responsible for and which the next test covers.
    """
    out = R.inject_copper(_board_text(3), _FakeRouter(), {"AGND": 13}, 96.0, 66.0,
                          cutouts=())
    assert "\n\t(segment\n" in out and "\n\t\t(segment\n" not in out


def test_inject_copper_refuses_a_board_with_no_anchor_at_all():
    """Zero matches is a serialisation change, and the message must send the reader at the
    anchor rather than at the workflow -- a different fix from the re-save case."""
    with pytest.raises(AssertionError, match="exactly ONE board-level"):
        R.inject_copper("(kicad_pcb\n\t(version 20241229)\n)\n",
                        _FakeRouter(), {"AGND": 13}, 96.0, 66.0, cutouts=())


def test_a_resaved_or_upgraded_board_is_refused_before_the_route_starts():
    """`assert_freshly_generated()`: the guard that says "do not route this file".

    The hazard is the numeric net table, not the indentation. Both `kicad-cli pcb upgrade` and
    `fill_zones.py`'s pcbnew re-save delete it; `read_board_nets()` then invents a fresh code
    assignment from pad names, and the router writes those invented codes into the file as
    `(net N)`. `docs/CHECKPOINT.md` records that exact mechanism silently splitting an
    unrelated net. Checked before the route because a route costs minutes and the answer does
    not change during one.
    """
    assert R.assert_freshly_generated(_board_text(0, net_table=True)) == 2
    with pytest.raises(AssertionError, match="no numeric"):
        R.assert_freshly_generated(_board_text(146, net_table=False))


@pytest.mark.committed_board
def test_the_committed_board_carries_its_copper_at_the_top_level(board):
    """The same property, asserted on the artifact that gets fabricated.

    The synthetic tests above prove the injector is right; this proves the committed file
    actually came out of it. They are not redundant -- the board could have been produced by
    an older injector, or hand-edited, and this is the one that would notice.
    """
    assert re.search(r"^\t\(segment\b", board, re.M), "no top-level track segments"
    assert not re.search(r"^\t\t\(segment\b", board, re.M), (
        "the committed board carries track segments nested two levels deep -- they are "
        "inside a footprint. Re-run the router on a freshly generated placement; do not "
        "upgrade a board between placement and routing."
    )
    assert not re.search(r"^\t\t\(zone\b", board, re.M), "a zone is nested inside a footprint"


def test_router_copper_uuids_are_derived_from_the_copper():
    """Same copper in, same UUIDs out; different copper, different UUIDs. See
    test_placement_generator.py::test_placement_is_byte_reproducible for why this matters
    (pcbnew sorts tracks by UUID within a net, so a random UUID reorders the file)."""
    from hardware.gen.shook_router import render_segments, render_vias, render_ground_planes
    codes = {"A": 1, "B": 2, "AGND": 3}
    segs = [(1.0, 2.0, 3.0, 2.0, 0, 0.2, "A"), (1.0, 2.0, 3.0, 2.0, 1, 0.2, "A"),
            (1.0, 2.0, 3.0, 2.0, 0, 0.2, "B")]
    vias = [(5.0, 5.0, "A"), (6.0, 5.0, "A")]
    assert render_segments(segs, codes) == render_segments(segs, codes)
    assert render_vias(vias, codes) == render_vias(vias, codes)
    assert render_ground_planes(96.0, 66.0, codes) == render_ground_planes(96.0, 66.0, codes)
    uu = re.findall(r'\(uuid "([^"]+)"\)', render_segments(segs, codes) + render_vias(vias, codes))
    assert len(uu) == len(set(uu)) == 5, uu


@pytest.mark.committed_board
def test_every_uuid_on_the_committed_board_is_unique():
    """Content-keyed UUIDs collide if two items share a key. KiCad tolerates a duplicate
    KIID silently in places, so this is checked on the real file rather than trusted."""
    uu = re.findall(r'\(uuid "([^"]+)"\)', BOARD.read_text())
    dup = sorted({u for u in uu if uu.count(u) > 1}) if len(uu) != len(set(uu)) else []
    assert not dup, f"{len(dup)} duplicated UUIDs on the board, e.g. {dup[:3]}"


def test_identical_copper_is_emitted_once():
    """Content-keyed UUIDs collide if the router emits the same segment or via twice, and
    pcbnew then keeps the duplicate KIID AND saves the pair in a nondeterministic order
    (measured by the post-Task-9 review) -- silently breaking byte-reproducibility. An exact
    duplicate is the same copper, so it is dropped at emission rather than written."""
    from hardware.gen.shook_router import render_segments, render_vias
    codes = {"A": 1}
    seg = (1.0, 2.0, 3.0, 2.0, 0, 0.2, "A")
    assert render_segments([seg, seg], codes) == render_segments([seg], codes)
    via = (5.0, 5.0, "A")
    assert render_vias([via, via], codes) == render_vias([via], codes)


# ---------------------------------------------------------------------------
# The planes stand back from the captive-bolt holes (fab-prep Task 3, 2026-12-06)
# ---------------------------------------------------------------------------
_BOLT_HOLE_FP = "MountingHole:MountingHole_2.2mm_M2"
#: JLCPCB "NPTH to track 0.2mm" (jlcpcb.com/capabilities/pcb-capabilities, read 2026-12-06);
#: PCBWay publishes no NPTH figure and its inner-layer isolation ring, 0.178 mm for 4 layers,
#: is looser (pcbway.com/capabilities.html, read 2026-12-06). The DFM check measured 0.1505.
_FAB_NPTH_TO_COPPER_MM = 0.2


def _bolt_holes(board: str) -> list[tuple[float, float, float]]:
    """(x, y, drill radius) of every pad of every mounting-hole footprint, found by library
    id, never by designator."""
    from hardware.gen.kicad_pcb import _find_balanced, place_point
    out = []
    i = 0
    while (i := board.find(f'\t(footprint "{_BOLT_HOLE_FP}"', i)) != -1:
        block = _find_balanced(board, i + 1)
        i += 1
        fx, fy, frot = re.search(r"\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)", block).groups()
        for px, py, drill in re.findall(
                r'\(pad "[^"]*" np_thru_hole \w+\s*\(at ([-\d.]+) ([-\d.]+)[^)]*\)'
                r'(?:(?!\(pad ).)*?\(drill ([\d.]+)\)', block, re.S):
            x, y = place_point(float(fx), float(fy), float(frot or 0), float(px), float(py))
            out.append((x, y, float(drill) / 2))
    return out


def _plane_outlines(board: str, net: str = "AGND") -> dict[str, list[list[tuple[float, float]]]]:
    """{layer: [filled polygon outline, ...]} for every zone on `net`."""
    from hardware.gen.kicad_pcb import _find_balanced
    out: dict[str, list] = {}
    for m in re.finditer(r"^\t\(zone\b", board, re.M):
        block = _find_balanced(board, m.start() + 1)
        if not (re.search(rf'\(net_name "{net}"\)', block) or re.search(rf'\(net "{net}"\)', block)):
            continue
        for fm in re.finditer(r"\(filled_polygon\b", block):
            fp = _find_balanced(block, fm.start())
            layer = re.search(r'\(layer "([^"]+)"\)', fp).group(1)
            pts = [(float(a), float(b)) for a, b in re.findall(r"\(xy ([-\d.]+) ([-\d.]+)\)", fp)]
            out.setdefault(layer, []).append(pts)
    return out


def _gap_to_outline(x, y, poly) -> tuple[bool, float]:
    """(is (x, y) inside the polygon, distance from it to the polygon's nearest edge)."""
    inside, best = False, math.inf
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
        dx, dy = x2 - x1, y2 - y1
        L = dx * dx + dy * dy
        t = 0.0 if L == 0 else max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / L))
        best = min(best, math.hypot(x1 + t * dx - x, y1 + t * dy - y))
    return inside, best


@pytest.mark.committed_board
def test_both_planes_stand_clear_of_every_bolt_hole(board):
    """Each AGND plane's filled copper keeps at least the fab's NPTH-to-copper figure, and the
    router's NPTH_PLANE_CLEARANCE, from the wall of every captive-bolt hole. Measured on the
    filled board: the hole's centre is outside every filled polygon, and every polygon edge
    is at least drill radius + clearance from it. The 0.15 mm zone clearance alone gave
    0.1505 mm (fab-prep Task 2's DFM run, 8 findings)."""
    from hardware.gen.shook_router import NPTH_PLANE_CLEARANCE
    assert NPTH_PLANE_CLEARANCE >= _FAB_NPTH_TO_COPPER_MM
    holes = _bolt_holes(board)
    assert len(holes) == 4, f"expected the four captive-bolt holes, found {holes}"
    planes = _plane_outlines(board)
    assert set(planes) == {"In1.Cu", "In2.Cu"}, f"AGND filled on {sorted(planes)}"
    short = []
    for layer, polys in planes.items():
        for hx, hy, r in holes:
            for poly in polys:
                inside, gap = _gap_to_outline(hx, hy, poly)
                wall_gap = gap - r
                if inside or wall_gap < NPTH_PLANE_CLEARANCE - 0.005:
                    short.append(f"{layer} at ({hx}, {hy}): inside={inside}, "
                                 f"{wall_gap:.4f} mm from the hole wall")
    assert not short, "\n".join(short)


def test_the_bolt_hole_measure_sees_copper_at_the_old_clearance():
    """Positive controls for the measure above: an edge round a 2.2 mm drill at the bare zone
    clearance (0.15) reads under the fab figure, and a plane with no hole at all (the
    hole's centre inside copper) is reported as inside."""
    r = 1.1 + 0.15
    ring = [(10 + r * math.cos(k * math.pi / 16), 10 + r * math.sin(k * math.pi / 16))
            for k in range(32)]
    _inside, gap = _gap_to_outline(10.0, 10.0, ring)
    assert gap - 1.1 < _FAB_NPTH_TO_COPPER_MM
    inside, _gap = _gap_to_outline(10.0, 10.0, [(0.0, 0.0), (20.0, 0.0), (20.0, 20.0), (0.0, 20.0)])
    assert inside


# ---------------------------------------------------------------------------
# fab-prep Task 8: no via in an SMD pad (kicad-happy VP-001, confirmed on the board).
#
# The board tents every via on both sides (`(tenting (front yes) (back yes))`, IPC-4761
# Type I). A pad's solder-mask aperture voids that tent wherever a via reaches into it, and
# an open 0.3 mm barrel inside a pad draws solder down the hole at reflow: a starved joint
# on one end of a 0603 (tombstoning), on an LCC castellation, on a SOIC lead. IPC-4761
# allows a via in a pad only filled and capped (Type VII). The kicad-happy PCB analyzer found
# 154; measured from the board's own geometry, 156 via centres lay inside an SMD pad and 45
# more vias overlapped a pad edge. The fix is in the router (`escape_vias_from_smd_pads()`,
# a dog-bone pass after routing), not a fab option: Type VII is a paid process, and moving a
# via off a pad costs nothing. A keep-out inside the search was tried first and does not
# close this placement -- see the pass's docstring.
# ---------------------------------------------------------------------------
_VIA_RE = re.compile(
    r'\(via\s+\(at ([-\d.]+) ([-\d.]+)\)\s+\(size ([-\d.]+)\)\s+\(drill ([-\d.]+)\)'
)


def _gap_to_pad_copper(p, x: float, y: float) -> float:
    """Distance from (x, y) to the pad's copper edge; negative inside it. Every non-circle
    shape is taken as its rectangle: a roundrect's copper lies inside its rectangle, so
    this can only over-report, never miss a via that touches."""
    if p.shape == "circle":
        return math.hypot(x - p.x, y - p.y) - p.w / 2
    dx, dy = abs(x - p.x) - p.w / 2, abs(y - p.y) - p.h / 2
    if dx <= 0 and dy <= 0:
        return max(dx, dy)
    return math.hypot(max(dx, 0.0), max(dy, 0.0))


def vias_reaching_into_smd_pads(board_text: str) -> list[str]:
    """Every via whose copper touches or enters an SMD pad's copper, any net."""
    pads = [p for p in R.read_pads(board_text) if not p.is_th]
    vias = [tuple(float(v) for v in m.groups()) for m in _VIA_RE.finditer(board_text)]
    assert pads and vias, (
        f"parsed {len(pads)} SMD pads and {len(vias)} vias -- a PARSER failure, and this check "
        f"would otherwise pass having looked at nothing"
    )
    out = []
    for x, y, size, drill in vias:
        for p in pads:
            centre_gap = _gap_to_pad_copper(p, x, y)
            if centre_gap - size / 2 <= 0:
                where = ("drill inside the pad" if centre_gap < drill / 2
                         else "ring over the pad edge")
                out.append(f"via ({x}, {y}) {where}: {p.ref}.{p.num} ({p.net})")
    return out


@pytest.mark.committed_board
def test_no_via_reaches_into_an_smd_pad(board):
    """Exactly `VIAS_LEFT_IN_SMD_PADS` VIAS remain -- vias, not (via, pad) pairs: one via
    can reach two pads -- the walled-in ones the escape pass cannot move (an owner item, see
    the constant). Equality, not `<=`: fewer means the constant is stale and should come
    down; more means a regression put vias back into pads."""
    bad = vias_reaching_into_smd_pads(board)
    vias = {re.match(r"via (\([^)]*\))", b).group(1) for b in bad}
    assert len(vias) == R.VIAS_LEFT_IN_SMD_PADS, (
        f"{len(vias)} vias reach into SMD pads ({len(bad)} via-pad pairs), where the pad's "
        f"mask aperture leaves the barrel open at reflow; VIAS_LEFT_IN_SMD_PADS says "
        f"{R.VIAS_LEFT_IN_SMD_PADS}:\n  " + "\n  ".join(bad[:40])
    )


def _one_pad_board(via_xy: tuple[float, float]) -> str:
    """A minimal board: one 0603-sized SMD pad at (10, 10) and one 0.6/0.3 via."""
    return (
        '(kicad_pcb\n\t(footprint "Resistor_SMD:R_0603_1608Metric"\n'
        '\t\t(layer "F.Cu")\n\t\t(at 10 10)\n'
        '\t\t(property "Reference" "R1")\n'
        '\t\t(pad "1" smd roundrect\n\t\t\t(at 0 0)\n\t\t\t(size 0.8 0.95)\n'
        '\t\t\t(layers "F.Cu" "F.Mask" "F.Paste")\n\t\t\t(roundrect_rratio 0.25)\n'
        '\t\t\t(net 1 "AGND")\n\t\t)\n\t)\n'
        f'\t(via\n\t\t(at {via_xy[0]} {via_xy[1]})\n\t\t(size 0.6)\n\t\t(drill 0.3)\n'
        '\t\t(layers "F.Cu" "B.Cu")\n\t\t(net 1)\n\t)\n)\n'
    )


@pytest.mark.parametrize("via_xy, caught", [
    ((10.0, 10.0), True),            # dead centre: the drill is inside the pad
    ((10.0 + 0.4 + 0.2, 10.0), True),  # centre 0.2 off the pad edge: the ring overlaps it
    ((10.0 + 0.4 + 0.3 + 0.05, 10.0), False),  # ring stops short of the pad edge
])
def test_the_via_in_pad_measure_sees_what_it_is_for(via_xy, caught):
    """Positive and negative controls for `vias_reaching_into_smd_pads()`."""
    assert bool(vias_reaching_into_smd_pads(_one_pad_board(via_xy))) is caught


def _pad(x=6.0, y=6.0, net="AGND"):
    return R.Pad("C1", "2", net, x, y, 0.8, 0.95, "F.Cu", False, shape="roundrect")


def _b_path_joins(segments, net, a, b) -> bool:
    """True if `net`'s B.Cu segments join point a to point b (axis-aligned segments)."""
    segs = [s for s in segments if s[4] == R.B_CU and s[6] == net]

    def on(s, pt):
        return (min(s[0], s[2]) - 1e-9 <= pt[0] <= max(s[0], s[2]) + 1e-9
                and min(s[1], s[3]) - 1e-9 <= pt[1] <= max(s[1], s[3]) + 1e-9)
    reached = {i for i, s in enumerate(segs) if on(s, a)}
    frontier = list(reached)
    while frontier:
        i = frontier.pop()
        for j, t in enumerate(segs):
            if j not in reached and (on(t, segs[i][:2]) or on(t, segs[i][2:4])
                                     or on(segs[i], t[:2]) or on(segs[i], t[2:4])):
                reached.add(j)
                frontier.append(j)
    return any(on(segs[i], b) for i in reached)


def test_the_router_alone_puts_a_ground_via_in_its_pad():
    """The defect, reproduced on an empty grid: the cheapest place for a ground pad's via is
    the pad itself. This is why the escape pass exists, and the RED half of its test."""
    pad = _pad()
    router = R.Router(R.build_grid([pad], {"AGND": 3}, 12.0, 12.0), {"AGND": 3})
    assert router.drop_to_pour("AGND", [pad], reach_mm=3.0)["failed"] == []
    assert R._via_reaches_pad(pad, *router.vias[0][:2]), router.vias


def test_a_ground_drop_told_to_keep_out_of_its_pad_lands_beside_it():
    """fab-prep Task 8b: the escape pass runs after the signals, and on the board the sensor's
    middle ground pin was then walled in by its own `+3V0REF` loop (pin 5 round to pin 7 on
    F.Cu), so its via could not leave. The sensor's drops are therefore told at drop time,
    before any signal exists, to keep out of its pads. Same empty grid as the test above, where
    the unconstrained drop lands in the pad."""
    pad = _pad()
    g = R.build_grid([pad], {"AGND": 3}, 12.0, 12.0)
    router = R.Router(g, {"AGND": 3})
    stats = router.drop_to_pour("AGND", [pad], reach_mm=3.0,
                                keepout=R.smd_pad_via_keepout(g, [pad]))
    assert stats["failed"] == [] and stats["vias"] == 1, stats
    (vx, vy, _n), = router.vias
    assert not R._via_reaches_pad(pad, vx, vy), (vx, vy)
    f = [s for s in router.segments if s[4] == R.F_CU]
    assert any((s[0], s[1]) == (vx, vy) or (s[2], s[3]) == (vx, vy) for s in f), f
    assert any(pad.contains(s[0], s[1]) or pad.contains(s[2], s[3]) for s in f), f


def test_a_grid_told_to_keep_vias_out_of_a_parts_pads_does_so_in_every_search():
    """fab-prep Task 8c: `build_grid()`'s `no_via_refs` (SEARCH_KEEPS_VIAS_OUT_OF_ESCAPE_FIRST).
    On the same empty grid where an unconstrained ground drop lands in its pad (the test
    above), a drop given NO keep-out of its own lands beside the pad when the grid names the
    part; and the grid keeps naming it across `_rebuild()`, which repair and the escape pass
    call. Control: a grid naming another part still lets the via into this pad."""
    assert R.SEARCH_KEEPS_VIAS_OUT_OF_ESCAPE_FIRST, "the board routes with it on"
    pad = _pad()
    for refs, kept_out in ((frozenset({"C1"}), True), (frozenset({"U99"}), False)):
        g = R.build_grid([pad], {"AGND": 3}, 12.0, 12.0, no_via_refs=refs)
        router = R.Router(g, {"AGND": 3})
        assert router.drop_to_pour("AGND", [pad], reach_mm=3.0)["failed"] == []
        (vx, vy, _n), = router.vias
        assert R._via_reaches_pad(pad, vx, vy) is not kept_out, (refs, vx, vy)
        R._rebuild(router, [pad], 12.0, 12.0)
        assert router.g.no_via_refs == refs


def test_the_escape_pass_moves_a_ground_via_beside_its_pad():
    pad = _pad()
    router = R.Router(R.build_grid([pad], {"AGND": 3}, 12.0, 12.0), {"AGND": 3})
    router.drop_to_pour("AGND", [pad], reach_mm=3.0)
    stats = R.escape_vias_from_smd_pads(router, [pad])
    assert stats == {"moved": 1, "stuck": []}, stats
    assert len(router.vias) == 1
    vx, vy, _net = router.vias[0]
    gap = _gap_to_pad_copper(pad, vx, vy) - R.VIA_PAD / 2
    assert gap > 0, f"via at ({vx}, {vy}): its ring still reaches the pad ({gap:.3f} mm)"
    # and the pad is joined to it on F.Cu: some F.Cu segment ends at the via, and the F.Cu
    # copper reaches back inside the pad
    f = [s for s in router.segments if s[4] == R.F_CU]
    assert any((s[0], s[1]) == (vx, vy) or (s[2], s[3]) == (vx, vy) for s in f), f
    assert any(pad.contains(s[0], s[1]) or pad.contains(s[2], s[3]) for s in f), f


def test_the_escape_pass_carries_a_b_cu_track_to_the_moved_via():
    """A signal via in its pad has a B.Cu track leaving it; moving the via must not orphan it."""
    pad = _pad(net="SIG")
    router = R.Router(R.build_grid([pad], {"SIG": 4}, 12.0, 12.0), {"SIG": 4})
    router.vias.append((6.0, 6.0, "SIG"))
    router.segments.append((6.0, 6.0, 6.0, 10.0, R.B_CU, R.W_SIGNAL, "SIG"))
    R._rebuild(router, [pad], 12.0, 12.0)
    stats = R.escape_vias_from_smd_pads(router, [pad])
    assert stats == {"moved": 1, "stuck": []}, stats
    (vx, vy, _n), = router.vias
    assert not R._via_reaches_pad(pad, vx, vy)
    assert _b_path_joins(router.segments, "SIG", (vx, vy), (6.0, 10.0)), router.segments


def test_the_escape_pass_reports_a_via_it_cannot_move():
    """Control: box the pad in with hard keep-out so no site exists. The via must stay and be
    reported, never silently dropped (a dropped via is an open circuit)."""
    pad = _pad()
    g = R.build_grid([pad], {"AGND": 3}, 12.0, 12.0)
    router = R.Router(g, {"AGND": 3})
    router.drop_to_pour("AGND", [pad], reach_mm=3.0)
    g.hard[:] = True
    stats = R.escape_vias_from_smd_pads(router, [pad])
    assert stats["moved"] == 0 and stats["stuck"] == ["AGND@C1.2"], stats
    assert len(router.vias) == 1 and R._via_reaches_pad(pad, *router.vias[0][:2])


def test_the_routing_report_lists_power_copper_below_the_power_width():
    """fab-prep Task 8b (Task 8 review minor 3): a power-net segment narrower than `W_POWER`
    is listed by net, with the pad it touches; a full-width one and a signal net are not."""
    def seg(x1, x2, w, net):
        return (f'\t(segment\n\t\t(start {x1} 5)\n\t\t(end {x2} 5)\n\t\t(width {w})\n'
                f'\t\t(layer "F.Cu")\n\t\t(net "{net}")\n\t)\n')
    board = (
        '(kicad_pcb\n\t(footprint "Capacitor_SMD:C_0603_1608Metric"\n\t\t(layer "F.Cu")\n'
        '\t\t(at 5 5)\n\t\t(property "Reference" "C9")\n'
        '\t\t(pad "1" smd roundrect\n\t\t\t(at 0 0)\n\t\t\t(size 0.9 0.95)\n'
        '\t\t\t(layers "F.Cu" "F.Mask" "F.Paste")\n\t\t\t(net 1 "+3V0REF")\n\t\t)\n\t)\n'
        + seg(5, 7, R.W_SIGNAL, "+3V0REF") + seg(7, 9, R.W_POWER, "+3V0REF")
        + seg(1, 3, R.W_SIGNAL, "ACC_X") + ")\n")
    text = "\n".join(R._narrowed_power_lines(board))
    assert "| `+3V0REF` | 0.2 mm | 1 | 2.00 mm | `C9.1` |" in text, text
    assert "ACC_X" not in text
    assert "Every segment" in "\n".join(R._narrowed_power_lines(seg(1, 2, R.W_POWER, "+5V5")))


def test_the_escape_pass_leaves_a_via_it_cannot_bridge_back_to_its_pad():
    """Control for the bridge (fab-prep Task 8b; Task 8 review minor 1). A via whose ring only
    overlaps a pad's edge keeps the pad joined through its own centre; once it moves, only
    the `F.Cu` bridge from the old centre into the pad does. With no bridge the move would
    leave the pad open, so the site is a failed site and the via stays, reported -- the same
    rule as a `B.Cu` track that cannot follow. The bridge search is refused here by
    intercepting the one search whose goal is the pad itself."""
    pad = _pad(net="SIG")
    router = R.Router(R.build_grid([pad], {"SIG": 4}, 12.0, 12.0), {"SIG": 4})
    via = (6.0 + 0.4 + 0.2, 6.0, "SIG")          # ring over the pad's right edge
    router.vias.append(via)
    R._rebuild(router, [pad], 12.0, 12.0)
    pad_cells = set(router._cells_of(pad, 4))
    real_search = router._search

    def no_bridge(net, starts, goals, forb, via_block):
        if set(goals) == pad_cells:
            return None
        return real_search(net, starts, goals, forb, via_block)

    router._search = no_bridge
    stats = R.escape_vias_from_smd_pads(router, [pad])
    assert stats["moved"] == 0 and stats["stuck"] == ["SIG@C1.2"], stats
    assert router.vias == [via], router.vias
    assert router.segments == [], "a failed site still laid copper"


def test_the_escape_pass_takes_the_vias_it_is_told_to_first():
    """`first`: the refs whose pads get first pick of the free sites (the sensor's, fab-prep
    Task 8b), whatever their net or position."""
    a = R.Pad("C1", "2", "AGND", 3.0, 3.0, 0.8, 0.95, "F.Cu", False, shape="roundrect")
    b = R.Pad("U9", "6", "AGND", 9.0, 9.0, 0.8, 0.95, "F.Cu", False, shape="roundrect")
    router = R.Router(R.build_grid([a, b], {"AGND": 3}, 12.0, 12.0), {"AGND": 3})
    router.vias += [(3.0, 3.0, "AGND"), (9.0, 9.0, "AGND")]
    order = [pad.ref for _v, pad in R.vias_in_smd_pads(router, [a, b])]
    assert order == ["C1", "U9"]
    order = [pad.ref for _v, pad in R.vias_in_smd_pads(router, [a, b], first=frozenset({"U9"}))]
    assert order == ["U9", "C1"]


def test_the_smd_pad_via_keepout_covers_the_pad_and_stops_where_it_should():
    """Own net included: a foreign pad was already kept clear by `forbidden_via()`."""
    pad = _pad()
    g = R.build_grid([pad], {"AGND": 3}, 12.0, 12.0)
    keep = R.smd_pad_via_keepout(g, [pad])
    cx, cy = g.cell(6.0, 6.0)
    assert keep[cy, cx], "no via keep-out on the pad's own centre"
    edge = g.cell(6.0 + 0.4 + R.VIA_PAD / 2 - R.GRID, 6.0)
    assert keep[edge[1], edge[0]], "keep-out stops short of VIA_PAD/2: a ring could enter"
    far = g.cell(6.0 + 0.4 + R.VIA_PAD / 2 + 2 * R.GRID, 6.0)
    assert not keep[far[1], far[0]], "keep-out reaches further than it should"
    assert not g.via_keepout[cy, cx], (
        "build_grid() applies the SMD keep-out itself again; inside the search it does not "
        "let this placement close (see escape_vias_from_smd_pads)")



def test_pour_tails_with_a_free_end_are_pruned_and_nothing_else_is():
    """`prune_pour_tails()` (fab-prep Task 5b): an `AGND` drop that changed layer before its
    goal left a B.Cu tail ending on nothing -- DRC's `track_dangling`. The pass removes such a
    tail, link by link, and keeps every other kind of end:
      - a pad-to-via drop on F.Cu, both ends anchored;
      - a T into the middle of another segment, while its other end is anchored;
      - a non-pour net with a free end.
    A chain that is anchored at one end only (a T at one end, nothing at the other) goes.
    """
    from types import SimpleNamespace

    pad = R.Pad("C1", "2", "AGND", 1.0, 1.0, 0.8, 0.95, '"F.Cu" "F.Mask" "F.Paste"', False)
    tht = R.Pad("J1", "1", "AGND", 9.0, 1.0, 1.6, 1.6, '"*.Cu" "*.Mask"', True, drill=0.8)
    drop = (1.0, 1.0, 2.0, 1.0, R.F_CU, 0.2, "AGND")          # pad -> via, kept
    tail1 = (2.0, 1.0, 2.0, 2.0, R.B_CU, 0.2, "AGND")         # via -> corner, pruned
    tail2 = (2.0, 2.0, 2.5, 2.0, R.B_CU, 0.2, "AGND")         # corner -> nothing, pruned
    trunk = (9.0, 1.0, 9.0, 5.0, R.B_CU, 0.2, "AGND")         # THT pad -> via, kept
    tee = (8.0, 3.0, 9.0, 3.0, R.B_CU, 0.2, "AGND")           # T into trunk; pruned once
    t_in = (6.0, 3.0, 8.0, 3.0, R.B_CU, 0.2, "AGND")          # free at 6,3 -- goes first
    branch = (9.0, 4.0, 10.0, 4.0, R.B_CU, 0.2, "AGND")       # T into trunk, other end on a via
    signal = (3.0, 3.0, 4.0, 3.0, R.F_CU, 0.2, "SIG")         # not a pour net, kept
    router = SimpleNamespace(
        segments=[drop, tail1, tail2, trunk, tee, t_in, branch, signal],
        vias=[(2.0, 1.0, "AGND"), (9.0, 5.0, "AGND"), (10.0, 4.0, "AGND")])
    removed = R.prune_pour_tails(router, [pad, tht])
    assert set(removed) == {tail1, tail2, tee, t_in}, removed
    assert router.segments == [drop, trunk, branch, signal]
    # Nothing left to prune: a second pass removes nothing.
    assert R.prune_pour_tails(router, [pad, tht]) == []
