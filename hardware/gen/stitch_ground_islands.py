"""Stitch ground-pour fragments back to the main body, using the REAL fill.

WHY THIS IS A SEPARATE PASS AND NOT PART OF THE ROUTER

On a two-layer board the ground pour is not a plane -- it is whatever copper survives between
the bottom-layer tracks, and those tracks cut it. On this board they cut it into eight pieces:
one body of ~4656 mm^2 and seven fragments of 0.6-24.6 mm^2.

`shook_router.py` drops ground vias BEFORE the signals, deliberately: a via needs its own spot
on both layers, and by the time every signal is routed the bottom layer under a fine-pitch pin
is spoken for (five AGND pads had no path to the plane when drops went last). But dropping
first means dropping onto an EMPTY B.Cu. The signals routed afterwards slice the plane out from
under vias that were perfectly placed when they were placed.

The router has its own `repair_pour_islands()` for this, working from a PREDICTED pour -- a
grid approximation of where copper can go. That prediction is not KiCad's fill, and the
difference matters: it missed `U7.8` and `U8.4`, whose drops sit on 10.4 mm^2 and 19.4 mm^2
fragments. This pass does not predict. It reads the polygons KiCad actually filled, which is
the only authority on which copper is joined to which.

A ground pad connected to a 10 mm^2 island instead of the plane is an OPEN CIRCUIT, and it is
the exact failure `drop_to_pour()`'s own docstring warns a pour makes invisible: the board
looks connected in every rendering.

    route -> fill -> THIS -> fill -> drc

The second fill is not optional: stitching adds copper, and the pour must be recomputed around
it. Run from the repo root with the ordinary interpreter (no pcbnew needed here).
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402

from shook_router import (  # noqa: E402
    B_CU,
    F_CU,
    GRID,
    VIA_PAD,
    W_SIGNAL,
    Router,
    build_grid,
    read_board_nets,
    read_pads,
    render_segments,
    render_vias,
)

BOARD_PATH = Path(__file__).resolve().parents[1] / "shook/shook.kicad_pcb"

#: Centre-to-centre keep-out around an EXISTING via, millimetres. A 0.3mm drill plus KiCad's
#: own hole-to-hole rule; generous rather than exact, because a via that cannot be placed here
#: just gets placed a fraction of a millimetre further along.
VIA_HOLE_KEEPOUT_MM = 0.8
POUR_NET = "AGND"


def filled_islands(text: str) -> list[tuple[float, list[tuple[float, float]]]]:
    """`(area_mm2, polygon)` for every island KiCad actually filled, largest first."""
    i = text.find("(zone")
    assert i != -1, f"no zone in {BOARD_PATH} -- nothing to stitch"
    out = []
    for m in re.finditer(
        r'\(filled_polygon\s*\(layer "[^"]+"\)\s*\(pts(.*?)\)\s*\)', text[i:], re.S
    ):
        xy = [(float(a), float(b))
              for a, b in re.findall(r"\(xy ([-\d.]+) ([-\d.]+)\)", m.group(1))]
        if len(xy) < 3:
            continue
        area = 0.5 * abs(sum(xy[k][0] * xy[(k + 1) % len(xy)][1]
                             - xy[(k + 1) % len(xy)][0] * xy[k][1] for k in range(len(xy))))
        out.append((area, xy))
    assert out, (
        "parsed no filled polygons from a board containing a zone -- PARSER failure, not an "
        "unfilled board. Run fill_zones.py first; this pass is meaningless without it."
    )
    return sorted(out, key=lambda p: -p[0])


def _in_poly(pt, poly) -> bool:
    x, y = pt
    inside = False
    n = len(poly)
    for k in range(n):
        x1, y1 = poly[k]
        x2, y2 = poly[(k + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-30) + x1:
            inside = not inside
    return inside


def existing_copper(text: str):
    """Every via already on the board (tracks are stamped separately, in main())."""
    vias = [(float(m.group(1)), float(m.group(2)), m.group(3).strip('"'))
            for m in re.finditer(
                r'\(via\s*\(at ([-\d.]+) ([-\d.]+)\)(?:(?!\(via).)*?\(net\s+(?:\d+\s+)?"?([^")]*)"?\)',
                text, re.S)]
    return vias


def append_copper(text: str, router: Router, net_codes) -> str:
    """ADD this pass's copper, keeping everything already on the board.

    Deliberately not `shook_router.inject_copper()`, for two reasons -- and the second is a
    trap worth knowing about:

    1. That function STRIPS all existing segments, vias and zones first, which is right for a
       fresh routing run and destroys the board for an additive pass like this one.
    2. It anchors on `(embedded_fonts no)` and takes the FIRST match. A board straight from
       `gen_shook_pcb.py` has exactly one, at top level. A board that pcbnew has re-saved --
       which is every board that has been through `fill_zones.py`, i.e. every board this pass
       ever sees -- has **134**, because pcbnew writes one inside every footprint. The first
       is then at line 282, inside `J1`, and the insert produces a file KiCad refuses to load.
       The assert passes, the write succeeds, and the corruption surfaces only on the next
       load. The documented workflow regenerates placement before routing, so `inject_copper`
       has never been run against a filled board and has never hit this -- but it would.

    Anchors on the file's own final closing paren instead, which is unambiguous at any point
    in the workflow.
    """
    body = "\n".join(x for x in (render_segments(router.segments, net_codes),
                                 render_vias(router.vias, net_codes)) if x)
    assert body.strip(), "nothing to append -- caller should not have got here"
    stripped = text.rstrip()
    assert stripped.endswith(")"), "board file does not end with a closing paren"
    return stripped[:-1] + body + "\n)\n"


def main() -> int:
    text = BOARD_PATH.read_text()
    islands = filled_islands(text)
    main_area, main_poly = islands[0]
    print(f"{len(islands)} pour islands; main body {main_area:.1f} mm^2, "
          f"fragments {[round(a, 1) for a, _ in islands[1:]]}")
    if len(islands) == 1:
        print("nothing to stitch")
        return 0

    pads = read_pads(text)
    net_codes = read_board_nets(text)
    agnd = [p for p in pads if p.net == POUR_NET]

    vias = existing_copper(text)
    stranded_vias = [(x, y) for (x, y, n) in vias
                     if n == POUR_NET and not _in_poly((x, y), main_poly)]
    print(f"AGND vias not on the main body: {len(stranded_vias)}")
    if not stranded_vias:
        print("every AGND via already reaches the main body -- nothing to stitch")
        return 0

    # Grid with the EXISTING copper stamped in, so a stitch cannot be routed through it.
    pads_by_net: dict[str, list] = {}
    for p in pads:
        if p.net and not p.net.startswith("unconnected-"):
            pads_by_net.setdefault(p.net, []).append(p)
    pads_by_net = {n: ps for n, ps in pads_by_net.items() if len(ps) > 1}
    net_ids = {n: i + 1 for i, n in enumerate(sorted(pads_by_net))}
    g = build_grid(pads, net_ids, 96.0, 66.0)
    for m in re.finditer(
        r'\(segment\s*\(start ([-\d.]+) ([-\d.]+)\)\s*\(end ([-\d.]+) ([-\d.]+)\)'
        r'\s*\(width ([-\d.]+)\)\s*\(layer "([^"]+)"\)\s*\(net\s+(?:\d+\s+)?"?([^")]*)"?\)',
        text,
    ):
        x1, y1, x2, y2 = (float(m.group(k)) for k in (1, 2, 3, 4))
        w = float(m.group(5))
        lay = F_CU if m.group(6) == "F.Cu" else B_CU
        nid = net_ids.get(m.group(7).strip('"'), 0)
        n = max(int(math.hypot(x2 - x1, y2 - y1) / (GRID / 2)), 1)
        for k in range(n + 1):
            g.stamp_rect(lay, x1 + (x2 - x1) * k / n, y1 + (y2 - y1) * k / n, w, w, nid)
    for (x, y, netname) in vias:
        g.stamp_rect(None, x, y, VIA_PAD, VIA_PAD, net_ids.get(netname, 0))
        # ...and keep NEW vias off the existing ones. Stamping copper alone is not enough:
        # a same-net via is not "foreign copper", so `forbidden_for()` happily allows another
        # via straight on top of one already there. That is legal copper and an ILLEGAL HOLE
        # -- the first run of this pass produced exactly that, one `holes_co_located` and one
        # `hole_to_hole`, on a board that had none. A drill is not a net.
        cx, cy = g.cell(x, y)
        r = int(math.ceil(VIA_HOLE_KEEPOUT_MM / GRID))
        y0, y1 = max(cy - r, 0), min(cy + r + 1, g.ny)
        x0, x1 = max(cx - r, 0), min(cx + r + 1, g.nx)
        g.via_keepout[y0:y1, x0:x1] = True

    router = Router(g, net_ids)
    nid = net_ids[POUR_NET]
    forbidden = g.forbidden_for(nid, W_SIGNAL)
    forb_via = g.forbidden_for(nid, VIA_PAD)

    # Goal set: cells over the MAIN body where a via can legally land.
    goals = set()
    for iy in range(g.ny):
        for ix in range(g.nx):
            if forb_via[F_CU, iy, ix] or forb_via[B_CU, iy, ix] or g.via_keepout[iy, ix]:
                continue
            if _in_poly(g.mm(ix, iy), main_poly):
                goals.add((B_CU, ix, iy))
    # ...plus the TOP-LAYER copper of every via that already reaches the main body. Landing a
    # new via on the plane is not the only way home: a drop already connected to the main body
    # has F.Cu copper of this net sitting on it, and joining that is electrically identical and
    # geometrically much easier -- no second via, and no need for clear plane underneath. This
    # is what rescues a fragment walled in on both layers, where every B.Cu goal is out of
    # reach but a neighbouring ground pad two millimetres away is not.
    for (vx, vy, n) in vias:
        if n != POUR_NET or not _in_poly((vx, vy), main_poly):
            continue
        cx, cy = g.cell(vx, vy)
        goals.add((F_CU, cx, cy))
        goals.add((B_CU, cx, cy))
    print(f"legal via landings on the main body: {len(goals)}")

    # Stitch the FRAGMENT, not the via.
    #
    # Starting the search at the stranded via's own cell is the obvious thing and it fails on
    # the cases that matter: a ground drop usually sits directly ON its pad (R38.2's via is
    # 0.46mm from the pad centre, C24.2's 0.55mm), and a 0603 pad in a dense cluster has no
    # room for a track to leave it in any direction on either layer. The via is not the thing
    # that needs to escape -- the ISLAND is, and an island of 10-25mm^2 has far more perimeter
    # to try than one boxed-in via does. Let the search pick where to cross.
    stitched, failed = 0, []
    for k, (area, poly) in enumerate(islands[1:], start=1):
        occupants = [(x, y) for (x, y, n) in vias if n == POUR_NET and _in_poly((x, y), poly)]
        if not occupants:
            continue  # a fragment carrying no ground copper is dead metal, not an open circuit
        # BOTH escapes, because they are different routes out and each rescues cases the
        # other cannot. The fragment's own B.Cu cells give the search a wide choice of where
        # to cross -- but leaving on B.Cu means hopping up through a via, and a fragment can
        # be hemmed in such that no cell on it will take one. The occupant vias add an F.Cu
        # start: a ground drop sits on its pad, and that pad's top-layer copper is this net's
        # copper already, so the route can simply leave on the top layer without a new via at
        # all. Offering only the B.Cu cells lost two fragments that the F.Cu start recovers.
        starts = [(B_CU, ix, iy)
                  for iy in range(g.ny) for ix in range(g.nx)
                  if not forbidden[B_CU, iy, ix] and _in_poly(g.mm(ix, iy), poly)]
        for (vx, vy) in occupants:
            cx, cy = g.cell(vx, vy)
            starts.extend([(F_CU, cx, cy), (B_CU, cx, cy)])
        if not starts:
            failed.append(f"#{k} ({area:.1f}mm^2): no routable cell on the fragment at all")
            continue
        path = router._search(POUR_NET, starts, goals, forbidden, forb_via)
        if path is None:
            failed.append(f"#{k} ({area:.1f}mm^2, {len(occupants)} via(s)): no route to the "
                          f"main body from any of its {len(starts)} cells")
            continue
        router._commit(POUR_NET, path, W_SIGNAL)
        stitched += 1
        print(f"   fragment #{k} ({area:.1f}mm^2, {len(occupants)} via(s)): stitched")
    for f in failed:
        print(f"   fragment {f}")

    if not stitched:
        print("no stitches emitted")
        return 1

    out = append_copper(text, router, net_codes)
    BOARD_PATH.write_text(out)
    print(f"wrote {BOARD_PATH}: {stitched} stitch(es), "
          f"{len(router.segments)} new segments, {len(router.vias)} new vias")
    print("RE-FILL the pour now (fill_zones.py) -- these stitches change it.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
