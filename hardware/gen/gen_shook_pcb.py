"""Generator for hardware/shook/shook.kicad_pcb -- Task 10 Steps 1-3
(.superpowers/sdd/2026-08-13-wl-shook/task-10-brief.md): the wl-shook board outline,
every footprint placed per hardware/shook/floorplan.md, the four captive-bolt mounting
holes, and every pad's net assigned directly from the schematic's own exported netlist.

**Scope gate, stated here because it is load-bearing, not incidental**: this generator
places. It does not route. Task 9's design review cannot be signed off yet (checklist row
11 needs a physical ADXL354C in hand to confirm pin-1 handedness, and none has been
ordered) -- but that sign-off gates INTERACTIVE ROUTING, not placement: everything this
file produces is mechanically regenerable from wl_shook/geometry.py and the four already-
committed, already-ERC-clean sheet generators, so a mirrored footprint costs one
regenerate, not a rework. Hand-routing is not regenerable, which is why the gate sits at
Step 4 (a person, in pcbnew) and not here. Do not add copper (`segment`/`via`/`arc`
elements) to this file's output; if you are here to route, stop and re-read
task-10-brief.md's own Step 4.

Prerequisites (in order -- main() checks the netlist exists and fails loudly if it
doesn't; the sheet generators are imported directly, never assumed already-run):
    kicad-cli sch export netlist --format kicadsexpr -o hardware/shook/shook.net \\
        hardware/shook/shook.kicad_sch
    python3 hardware/gen/gen_shook_pcb.py
    kicad-cli pcb upgrade hardware/shook/shook.kicad_pcb

**Order matters** (task-10-brief.md's own words): the netlist above must be exported from
the SAME hardware/shook/shook.kicad_sch being committed alongside this board, not a stale
one left over from an earlier sheet's own bring-up. hardware/shook/shook.net is gitignored
specifically so it can never be committed instead of regenerated.

WHERE FOOTPRINT/VALUE DATA COMES FROM, AND WHY NOT THE NETLIST -- this generator imports
gen_shook_power.build(), gen_shook_frontend.build(), gen_shook_detector.build() and
gen_shook_indicators.build() directly (each returns (sch, refs); `sch.footprints[ref]` and
`sch.values[ref]` are populated as a side effect of that sheet's own generator calling
Sch.place()) rather than parsing a Footprint/Value field out of the exported netlist text,
because check_shook_netlist.py's own parse_netlist() (Task 8, imported below, NOT
reimplemented per this task's own brief) deliberately returns only {reference: {pad:
net}} -- connectivity, not footprint identity. This is the same technique
../wl-sync/hardware/gen/gen_mule_pcb.py uses for its own single-sheet board, extended here
across FOUR sibling sheets: each build() is pure (no file writes -- confirmed by reading
each sheet generator's own main(), which does the writing; build() only constructs and
returns) and each one independently reads its OWN sibling .kicad_sch files off disk to
seed instance-path-prefixes and reference-number starts, so calling all four here, in any
order, reproduces byte-identical footprint/value/reference data to what is already
committed -- confirmed empirically (129 unique references out of 129 total across all four
sheets, zero collisions) before this file was written. What must NOT be read this same
way is each component's schematic UUID: gen_mule_pcb.py's own docstring records the
concrete failure mode (a first version used the in-process `sch` object's own uuids, which
are fresh random uuid4()s per PROCESS, and none of the 72 it wrote matched the committed
.kicad_sch). check_shook_netlist.py exposes no parse_component_uuids() equivalent, so this
generator omits Board.place()'s optional `sch_uuid` cross-link entirely -- Board.place()'s
own docstring confirms that argument is "not required for DRC, the ratsnest, or routing,"
only for pcbnew's own cross-probing convenience, so nothing electrical is lost.

PLACEMENT STRATEGY -- `shelf_fill()` below packs a list of references left-to-right within
a region, wrapping to a new row when the next part would overflow, deriving each part's
own footprint-local courtyard bounding box from the REAL library footprint
(kicad_pcb.footprint_courtyard()) rather than a guessed pitch -- so two parts placed by the
same shelf_fill() call are geometrically guaranteed not to overlap each other, asymmetric
courtyards (RV1's trim pot, JP1/JP2's vertical headers -- none of which are centred on
their own placement origin) included. What shelf_fill() does NOT guarantee is that a shelf
avoids a FIXED point placed outside it (a mounting hole, or U5) -- those are placed first,
individually, and the self_check() collision pass below is what actually confirms nothing
drifted into one.

THE ONE COLLISION THIS BOARD IS SUPPOSED TO HAVE -- BOLT_XY_MM[0] (wl_shook/geometry.py)
is, by construction (see that module's own docstring and floorplan.md's "Why the bolt sits
where the sensor is"), the SAME point as ACC_XY_MM. A captive-bolt clearance hole and an
8.4 x 8.4mm LCC-14 courtyard centred on the identical (X, Y) necessarily overlap in a 2D
layout check -- there is no hole small enough to avoid this while still landing on that
exact point, and moving the hole would defeat the entire reason it is there (the boss has
to sit directly under the sensor, not merely near it, for the short/stiff load-path
argument in spec Sec.7.2 to hold). This is a real, understood, mechanical-assembly-order
fact, not a layout defect: the hole is drilled into the bare board before U5 is
reflow-soldered on top of it, and the LCC-14 land pattern has no copper at its own
geometric centre for the hole to short against (hardware/README.md's own "Custom symbol
and footprint" section: 14 pads, all on the four package edges, none in the middle).
self_check() below therefore treats exactly this one pair, by name, as an EXPECTED
collision -- printed, not hidden, and asserted present (so a future change that makes it
go away, e.g. someone moving U5, is caught too) -- while every other pairwise overlap on
the board remains a hard failure. Left for a human at physical layout/DFM review, the same
way this project already defers the ADXL354 pin-1 handedness question to a physical
sample rather than guessing (hardware/README.md, "Physical-sample check priority").

A CIRCULAR-COURTYARD GOTCHA FOUND WRITING THIS GENERATOR, NOT DOCUMENTED IN kicad_pcb.py
ITSELF -- kicad_pcb.py's footprint_courtyard() (module docstring, vendored, not edited
here) collects raw (start|end|center|xy) coordinate pairs and reports their min/max as a
bounding box. That is exactly right for a rectangle (4 corner `xy` points) but silently
WRONG for a CIRCLE: an `fp_circle` is stored as one `(center cx cy)` plus one `(end ex ey)`
-- a single point on the circle's own edge, not the circle's full extent -- so the
"bounding box" this helper reports for any circular courtyard is a degenerate,
zero-height sliver from the centre out to that one point, not the true circle. Confirmed
directly against MountingHole:MountingHole_2.2mm_M2 (the footprint this generator uses for
all four bolt holes): footprint_courtyard() returns `(0.0, 0.0, 2.45, 0.0)` -- correct
radius (2.45mm), wrong shape entirely. This is silent: nothing raises, the value just
under-reports the part's real footprint by roughly a factor matching how far off-axis the
query point is, and it propagates into Board.place()'s own `self.courtyards[ref]`
bookkeeping the same way (that dict is built by transforming the same four, in this case
degenerate, corner points). `real_bbox()` below special-cases exactly this (any courtyard
whose raw box has zero width OR zero height is circular; rebuild a true square bbox from
the centre-to-edge distance) rather than trusting `b.courtyards` for round parts. No other
footprint this design places has a circular courtyard (checked: every R/C/diode/IC/
connector/switch/LED courtyard extracted while planning this file came back a proper
non-degenerate rectangle), so this fix is scoped to what was actually verified, not
generalised past it.
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_shook_netlist import DEFAULT_NET_PATH, parse_netlist  # noqa: E402
from kicad_pcb import (  # noqa: E402
    _COORD_RE,
    _child_tag,
    _split_children,
    Board,
    extract_footprint,
    footprint_courtyard,
    footprint_pads,
    read_placed_pads,
)
import gen_shook_power as _power  # noqa: E402
import gen_shook_frontend as _frontend  # noqa: E402
import gen_shook_detector as _detector  # noqa: E402
import gen_shook_indicators as _indicators  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from wl_shook.geometry import ACC_XY_MM, BOARD_OUTLINE_MM, BOLT_XY_MM, WALL_MM  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "shook"
PCB_PATH = OUT / "shook.kicad_pcb"

W, H = BOARD_OUTLINE_MM
MOUNTING_HOLE_FP = ("MountingHole", "MountingHole_2.2mm_M2")  # no pad/net -- this
# design is deliberately floating (single AGND pour, no chassis bond -- spec Sec.5.3,
# floorplan.md), and bonding a mounting hole to AGND would reintroduce exactly the
# ground path it floats to avoid.
#
# CORRECTED 2026-09-12 (Phase 2 Task 1). This comment used to add "the enclosure is
# 3D-printed resin (non-conductive) -- there is nothing conductive for a grounded
# mounting hole to bond to". That was true of a BARE shell and is FALSE once spec
# Sec.4.1's copper-foil liner exists: the interior is then conductive and held at
# AGND, and each boss carries a chair-bolted brass bushing (spec Sec.7.2). The
# CONCLUSION is unchanged and now matters more, but it rests on the float, not on the
# shell's material. The foil, which this comment never reasoned about, is kept off the
# bosses by LINER_KEEPOUT_R_MM in enclosure/gen_enclosure.py.

# ---------------------------------------------------------------------------
# Floorplan regions -- hardware/shook/floorplan.md is the rationale; these are its
# coordinates. Each is (x0, y0, x1, y1) in board mm, interior margin WALL_MM from the
# 96 x 66 outline on every side that isn't a deliberate external-connector edge.
#
# CORRECTED 2026-08-15. This comment used to read: "there are none among these five
# regions' own bulk contents -- J2/J3, the two parts of this design that mate with an
# external cable, both sit inside their region with normal margin too; Task 12's enclosure
# is what aligns a panel cutout to them, not this generator hanging them off the bare board
# edge." That is TRUE FOR J3 and WAS FALSE FOR J2, and the difference is the mating axis,
# not the fact of having a cable. J3 is a VERTICAL BNC: it mates upward, so a lid hole
# reaches it at any setback and an interior placement is genuinely free. J2 is a HORIZONTAL
# USB-C: the plug arrives parallel to the board, so its mouth must be ON the outline or
# nothing can reach it. Packed as an ordinary part it sat 14.95mm inside the edge -- roughly
# 18mm behind the outside of the shell once WALL_MM is added, against ~6.5mm of plug
# engagement. One sentence covering two parts, checked against the one it held for.
# J2 is now reserved at the edge before this region is packed (see the Experimenter face
# section in main()); board_edge_local_y() is how its position is derived, and
# tests/test_placement.py asserts the general form. design-review.md row 14.
# ---------------------------------------------------------------------------
REGION_SENSOR = (3.0, 3.0, 49.0, 47.0)      # left column, upper: ADXL354C + 3 HP stages --
# y1 grew from 45.0 (Task 10) once Phase 2's six new axis RF filters (rfi_r/rfi_c, Sec.4.4)
# joined sensor_rest: real content now reaches y=45.7 (was 43.0), and REGION_EXPFACE's own
# y0 chains off the ACTUAL y_sensor_end (main(), below) rather than off this nominal ceiling,
# so this number only has to stay a sane sanity bound for the Sensor shelf itself, not stay
# in lockstep with a second, independently hand-tuned constant below.
REGION_EXPFACE = (3.0, 43.3, 59.0, 66.0)    # bottom band, left: switch/USB-C/TEST/5 LEDs --
# wider than REGION_SENSOR above it (59 vs 49) because it shares its own Y-band with
# REGION_POWER below-right rather than with REGION_DETECTOR, which has already finished
# (see main()) by the Y this region starts at. Its own y0, 43.3 here, is a NOMINAL floor --
# main() raises it to clear REGION_SENSOR's actual end when that end moves past it (see the
# REGION_SENSOR comment above and main()'s own "Experimenter face" section). That floor has
# not been the binding number since Phase 2: y_sensor_end is 45.68, so the real y0 is 46.18.
#
# x1 GREW 58.0 -> 59.0 AT PHASE 3 TASK 3b, taking the 1.0mm strip REGION_POWER did not need
# (measured: power_rest packs to the identical y=65.02 at px0=60.0 as at 59.0, because its
# own real width use is 21.24mm of a 33-34mm allowance -- the doubler reservation, not the
# region's left edge, is what bounds it). One millimetre does not close a 2.1mm shortfall on
# its own and was never expected to: what closed it was reshaping this region (see main()'s
# own "Experimenter face" section), and this millimetre is headroom around that reshape, not
# the reshape. Stated precisely, because the difference was measured both ways: with x1 back
# at 58.0 and REGION_POWER's x0 back at 59.0 the generator STILL succeeds, to the identical
# y=65.36, and the shipped LED reservation keeps the identical 56.55-57.75 window it has here.
# What the millimetre actually buys is elsewhere in that window: over one search grid, 737 of
# the LED bar's candidate positions fit at x1=59.0 against 661 at 58.0. That is room for the
# NEXT change to land somewhere, not room this one needed.
REGION_DETECTOR = (52.0, 3.0, 93.0, 45.0)   # right column, upper: RMS/max/combiner/LPF
REGION_OUTPUT = REGION_DETECTOR             # BNC/clamp/series-R are packed INTO the same
# shelf_fill() call as the rest of the detector region (see main()) -- three small parts
# tacked onto a 51-part sorted pack cost far less board area than a separate region with
# its own row-wrap overhead would (see shelf_fill()'s own docstring for the measured
# effect of exactly this kind of fragmentation). floorplan.md still documents "Output
# edge" as its own conceptual region -- the BNC/clamp/series-R trio ends up together and
# distinct from the rest of the detector chain because they are the last, tallest-first,
# items placed and floorplan.md's own rationale (protection at the connector) is about
# adjacency, which sorted packing does not break.
REGION_POWER = (60.0, 43.0, 93.0, 66.0)     # bottom band, right: cell/charger/LDO/ref --
# narrower than REGION_DETECTOR above it (33 vs 41 wide) because it shares its own Y-band
# with REGION_EXPFACE, which needs the width REGION_DETECTOR does not.
# + the doubler, placed separately at this region's own far corner -- see main().
#
# x0 MOVED 59.0 -> 60.0 AT PHASE 3 TASK 3b, giving REGION_EXPFACE the millimetre it could
# not take from anywhere else. This is free rather than cheap, and the distinction was
# measured rather than assumed: power_rest's own packed extent is 21.24mm wide inside a
# 33mm allowance, and what actually bounds this region is the doubler cluster reserved at
# (82.0, 43.6)-(93.0, 66.0), not its left edge. Re-measured at px0=60.0 the shelf still
# ends at y=65.02 and still tolerates a py0 of up to 43.6 -- both identical to px0=59.0.
# It is NOT free to go further: px0=61.0 does not pack at any py0 (measured), so this
# region has exactly the one millimetre it just gave away and no more. Anyone tempted to
# take a second one should re-run that sweep first.
assert WALL_MM == 3.0, "region margins below are hand-tuned to WALL_MM=3.0; re-check them"

#: Y at which the sensor region's own shelf_fill() call (main(), below) starts packing
#: U5's sibling components -- named rather than left as the inline literal it used to be
#: (Task 12c fix round 1), because this Y answers the same physical question as a
#: constant that lives in a DIFFERENT file: how far the enclosure's captive-bolt boss
#: under the sensor (enclosure/gen_enclosure.py's BOSS_D_MM, centred at ACC_XY_MM) reaches
#: toward these parts. 25.0 clears U5's own 8.4mm courtyard (reaches to y=22.2, see
#: shelf_fill()'s own call below) with 2.8mm to spare -- the requirement this figure was
#: originally picked against -- and separately clears the boss's own y=23.75 reach
#: (ACC_XY_MM[1] + BOSS_D_MM/2 = 18.0 + 5.75) by 1.25mm, tighter than the 2.8mm/2.0mm
#: margins either individual clearance suggests, because BOSS_D_MM grew (10.0mm to
#: 11.5mm) at Task 12c while this literal did not move. That second margin used to be
#: enforced only by a comment in each file, in a project that has already had one of those
#: comments go stale (see enclosure/README.md's "Also fixed: the stale footnote") --
#: tests/test_enclosure.py::test_sensor_shelf_start_still_clears_the_grown_boss now checks
#: it directly, importing this constant and BOSS_D_MM independently, without either one
#: moving from where it already lives (BOSS_D_MM staying in enclosure/gen_enclosure.py
#: rather than joining wl_shook.geometry was reviewed and reaffirmed at Task 12c/fix round
#: 1 -- see that constant's own comment).
SENSOR_SHELF_Y0_MM = 25.0


def _circular_radius_if_degenerate(crtyd: tuple[float, float, float, float]) -> float | None:
    """If `crtyd` is the degenerate (centre-point, edge-point) box footprint_courtyard()
    returns for a CIRCULAR courtyard (see module docstring, "A CIRCULAR-COURTYARD GOTCHA"),
    returns its true radius; otherwise None (crtyd is a real, non-degenerate rectangle).
    Shared by local_courtyard() (below, footprint-local, used before any placement exists)
    and real_bbox() (further below, board-placed) so both apply the identical correction."""
    x0, y0, x1, y1 = crtyd
    if abs(x1 - x0) < 1e-6 or abs(y1 - y0) < 1e-6:
        return math.dist((x0, y0), (x1, y1))
    return None


def local_courtyard(lib: str, mod: str) -> tuple[float, float, float, float] | None:
    """Footprint-LOCAL courtyard bbox, corrected for the circular-courtyard gotcha this
    module's own docstring documents -- used by shelf_fill() below, which must know a part's
    TRUE extent to pack its neighbours against, before any placement (and so before
    real_bbox()'s own placed-position correction) exists.

    Found packing TP2 (`TestPoint:TestPoint_Pad_D2.5mm`, added to detector_items by this same
    change): its raw courtyard is `(0.0, 0.0, 1.75, 0.0)`, the identical degenerate shape as
    MountingHole_2.2mm_M2's own (module docstring) -- a centre point plus one point on the
    circle's edge, not the true 3.5mm-diameter circle. Uncorrected, shelf_fill() packed C40,
    R42 and R43 hard against a courtyard it believed was 1.75mm wide by 0mm tall, overlapping
    all three -- caught only by self_check()'s own (already-corrected) collision pass, after
    the whole board was already packed. Mounting holes never hit this because they are placed
    individually, outside shelf_fill(), with hole_bbox() doing this same correction by hand
    (main(), below) for the obstacle-avoidance shelf_fill() itself is given; TP2 is the first
    circular-courtyard part actually packed BY shelf_fill(), which is why this was never
    needed here before now.
    """
    crtyd = footprint_courtyard(lib, mod)
    if crtyd is None:
        return None
    r = _circular_radius_if_degenerate(crtyd)
    if r is None:
        return crtyd
    cx, cy, _ex, _ey = crtyd  # the degenerate box's first point is the circle's own centre
    return (cx - r, cy - r, cx + r, cy + r)


@dataclass(frozen=True)
class Cluster:
    """Parts that must stay together, packed by shelf_fill() as ONE item.

    `members` are (ref, dx, dy, rot) relative to the cluster origin; `box` is the union of
    the members' own courtyards in that same frame. shelf_fill() treats `box` exactly as it
    treats a single footprint's courtyard -- tallest-first sort, row wrap, obstacle
    avoidance -- and lays every member at origin + (dx, dy). It exists because the packer has
    no adjacency term at all: anything that has to sit AT another part's pins, rather than
    merely in the same region, cannot be left to it as loose items. That is how the three
    LTC1966 channels' support caps ended up 9-31 mm from their pins.
    """
    name: str
    members: tuple[tuple[str, float, float, float], ...]
    box: tuple[float, float, float, float]


#: Courtyard-to-courtyard gap inside a Cluster, mm. Small on purpose -- the point of a
#: cluster is adjacency -- but nonzero, so self_check() never sees two courtyards touch, and
#: wide enough with the pads' own set-back that one 0.2 mm track at 0.15 mm clearance still
#: passes between an 0603's pad and an MSOP-8's (0.745 mm of pad-to-pad gap; 0.5 needed).
CLUSTER_GAP = 0.15


def ltc1966_cluster(footprints: dict, u: str, cc: str, c_b: str, c_byp: str) -> Cluster:
    """One LTC1966 with the three caps that belong at its pins (gen_shook_detector.py's
    `_place_rms_axis`): the input coupling cap `cc` (pad 2 = `RMSIN_<axis>`, to IN1 = pin 2),
    the bias bypass `c_b` (pad 1 = `BIAS_<axis>`, to IN2 = pin 3) and the VDD bypass `c_byp`
    (pad 1 = `+5V5`, to VDD = pin 7).

    Every offset is DERIVED from the library footprints' own courtyards and pad positions,
    none typed:

    - `cc` and `c_b` stack on the converter's LEFT, straddling the midpoint of pins 2 and 3.
      `cc` at rot 0 already faces pin 2 with its `RMSIN` pad; `c_b` is turned 180 deg so its
      `BIAS` pad, not its `AGND` pad, is the one next to pin 3.
    - `c_byp` sits ABOVE the converter, right-aligned to its courtyard, turned 180 deg so its
      `+5V5` pad is the outer (right) one -- pin 7 escapes right and up into it -- and its
      `AGND` pad sits over pin 8, which is also ground.

    WHY ABOVE, NOT BESIDE PIN 7. Beside it (the first version) made the cluster 12.6 mm wide:
    three of them plus a film averaging cap no longer fit one 41 mm detector row, the third
    wrapped, and the row of 0603s it displaced spilled one part onto a row of its own --
    +1.2 mm of region height, which pushed REGION_POWER 0.1 mm off the board. Above, the
    cluster is ~9.5 mm wide and ~5.1 mm tall; all three share a row with the film cap.
    """
    def lm(ref):
        return footprints[ref].split(":", 1)
    ux0, uy0, ux1, uy1 = local_courtyard(*lm(u))
    upads = footprint_pads(*lm(u))
    cap_fps = {footprints[r] for r in (cc, c_b, c_byp)}
    assert len(cap_fps) == 1, f"{u}'s support caps use differing footprints {cap_fps}"
    cx0, cy0, cx1, cy1 = local_courtyard(*lm(cc))
    assert abs(cx0 + cx1) < 1e-9 and abs(cy0 + cy1) < 1e-9, (
        f"{footprints[cc]} courtyard is not centred on its origin; the 180 deg turn of "
        f"{c_b} below assumes it is")
    half_w, half_h = cx1, cy1

    def pin_y(n):
        (pos,) = upads[n]
        return pos[1]
    left_x = ux0 - CLUSTER_GAP - half_w
    mid23 = (pin_y("2") + pin_y("3")) / 2
    above_y = uy0 - CLUSTER_GAP - half_h
    members = (
        (u, 0.0, 0.0, 0),
        (cc, left_x, mid23 - half_h - CLUSTER_GAP / 2, 0),
        (c_b, left_x, mid23 + half_h + CLUSTER_GAP / 2, 180),
        (c_byp, ux1 - half_w, above_y, 180),
    )
    boxes = [(ux0, uy0, ux1, uy1)] + [
        (dx - half_w, dy - half_h, dx + half_w, dy + half_h) for _r, dx, dy, _rot in members[1:]]
    box = (min(b[0] for b in boxes), min(b[1] for b in boxes),
           max(b[2] for b in boxes), max(b[3] for b in boxes))
    return Cluster(name=f"{u} cluster", members=members, box=box)


def shelf_fill(lay_fn, footprints, items, x0, y0, max_w, pad=1.2, obstacles=()):
    """Pack `items` (ref strings) left-to-right starting at (x0, y0), wrapping to a new
    row (below the tallest item placed so far) whenever the next one would cross
    x0+max_w. Each item's placement point is derived from ITS OWN real library courtyard
    bbox (kicad_pcb.footprint_courtyard(), not a guessed pitch), so items placed by one
    call never overlap each other regardless of how differently sized they are -- true
    for asymmetric courtyards too (a part whose bbox is not centred on its own placement
    origin, e.g. RV1's trim pot or JP1/JP2's vertical headers), because the placement
    point is computed from the bbox's own corner, not its centre. Returns the Y just
    below the last row, so a caller can chain another shelf_fill() beneath this one.

    Items are packed TALLEST-FIRST (a stable sort on each item's own courtyard height,
    ties broken by the caller's own input order) -- classic shelf/guillotine bin-packing
    practice ("shelf best-fit decreasing height"), and not a cosmetic choice here: this
    board mixes a few tall parts (SOIC-14s, THT film caps, a THT trim pot) with many
    short ones (0603 R/C), and a naive left-to-right pack in caller order let a single
    tall part dictate its WHOLE row's height while short parts sharing that row wasted
    the difference -- measured directly while laying out the Detector region (51 refs):
    46.4mm of board height needed at 44mm width in caller order, 29.5mm needed for the
    IDENTICAL item set at the SAME width once sorted tallest-first. Every other region
    on this board showed the same roughly-40% cut. Sorting only ever changes placement
    ORDER within one shelf_fill() call, never which region a part ends up in -- the
    floorplan's own regional grouping (which call a ref is passed to) is unaffected.

    `obstacles`: absolute-board-coordinate keep-out boxes (x0, y0, x1, y1), e.g. a
    mounting hole that happens to fall inside this region -- BOLT_XY_MM's own four points
    were fixed by wl_shook/geometry.py before this floorplan existed (only the first is
    required to sit at the sensor; the other three land wherever a roughly-rectangular
    spread puts them), so three of the four DO land inside a populated region rather than
    in a gap between them. Before placing an item, if its candidate box would overlap any
    obstacle, the packer advances past the obstacle (same row if there is still room, a
    new row otherwise) instead of silently placing a footprint on top of a hole.
    """
    def box_of(item) -> tuple[float, float, float, float]:
        if isinstance(item, Cluster):
            return item.box
        lib, mod = footprints[item].split(":", 1)
        crtyd = local_courtyard(lib, mod)
        assert crtyd, f"{item} ({lib}:{mod}) draws no courtyard -- shelf_fill can't pack it"
        return crtyd

    def height_of(item) -> float:
        bx = box_of(item)
        return bx[3] - bx[1]

    def blocked_by(box):
        bx0, by0, bx1, by1 = box
        hits = [
            ox1 for ox0, oy0, ox1, oy1 in obstacles
            if bx0 < ox1 and ox0 < bx1 and by0 < oy1 and oy0 < by1
        ]
        return max(hits) if hits else None

    x, y, row_h, first = x0, y0, 0.0, True
    for ref in sorted(items, key=height_of, reverse=True):
        bx0, by0, bx1, by1 = box_of(ref)
        w, h = bx1 - bx0, by1 - by0
        if not first and (x + w > x0 + max_w):
            x, y, row_h = x0, y + row_h + pad, 0.0
        for _ in range(8):  # bounded: a legitimate board has few obstacles per region
            cx, cy = x - bx0, y - by0
            past = blocked_by((cx + bx0, cy + by0, cx + bx1, cy + by1))
            if past is None:
                break
            x = past + pad
            if x + w > x0 + max_w:
                x, y, row_h = x0, y + row_h + pad, 0.0
        else:
            raise AssertionError(f"{ref}: could not find an obstacle-clear spot after 8 tries")
        if isinstance(ref, Cluster):
            for mref, dx, dy, rot in ref.members:
                if rot:
                    lay_fn(mref, round(cx + dx, 3), round(cy + dy, 3), rot=rot)
                else:
                    lay_fn(mref, round(cx + dx, 3), round(cy + dy, 3))
        else:
            lay_fn(ref, round(cx, 3), round(cy, 3))
        x += w + pad
        row_h = max(row_h, h)
        first = False
    bottom = y + row_h
    assert bottom <= 66.0, f"shelf starting at ({x0},{y0}) ran to y={bottom:.1f}, off the 66mm board"
    return bottom


def real_bbox(b: Board, footprints: dict, ref: str) -> tuple[float, float, float, float] | None:
    """Absolute-board-coordinate bounding box for `ref`, as ACTUALLY PLACED, correcting
    the circular-courtyard gotcha this module's own docstring documents (a circular
    courtyard's raw box from footprint_courtyard() -- and therefore Board.place()'s own
    self.courtyards[ref], which is built from the same raw corners -- is a degenerate,
    zero-width-or-zero-height sliver, not the real circle). For every other (rectangular)
    courtyard this is exactly b.courtyards[ref]. Returns None if the part draws no
    courtyard at all (shouldn't happen for anything this generator places; shelf_fill()
    already asserts on that for shelf-packed parts, and U5/mounting holes are checked at
    their own call sites).
    """
    lib, mod = footprints[ref].split(":", 1)
    crtyd = footprint_courtyard(lib, mod)
    if crtyd is None:
        return None
    r = _circular_radius_if_degenerate(crtyd)
    if r is not None:
        # Degenerate -- circular courtyard. Rebuild from the real placement point (never
        # from b.courtyards[ref], which inherits the same degenerate corners) and the true
        # radius -- same correction local_courtyard() applies before placement, above, for
        # the same underlying gotcha.
        cx, cy, _rot = b.ref_positions[ref]
        return (cx - r, cy - r, cx + r, cy + r)
    return b.courtyards[ref]


def boxes_overlap(a: tuple[float, float, float, float], c: tuple[float, float, float, float]) -> bool:
    ax0, ay0, ax1, ay1 = a
    cx0, cy0, cx1, cy1 = c
    return ax0 < cx1 and cx0 < ax1 and ay0 < cy1 and cy0 < ay1


def board_edge_local_y(lib: str, mod: str) -> float | None:
    """The footprint-local Y at which a footprint declares the BOARD ITSELF must end.

    KiCad marks this with a line on `Dwgs.User` in an edge-mounted connector's footprint --
    the footprint stating that its mating face is not a free placement choice. Returns None
    for the footprints (almost all of them) that draw no such line.

    It matters only where the mating axis is PARALLEL to the board. A vertical connector
    mates upward and a lid hole reaches it at any setback, which is why this module's own
    region comment -- "J2/J3, the two parts of this design that mate with an external cable,
    both sit inside their region with normal margin too; Task 12's enclosure is what aligns
    a panel cutout to them" -- is true for `J3` and was false for `J2`. A horizontal
    receptacle recessed behind the outline cannot be reached by a plug at all: engagement is
    a few millimetres, and `J2` was 14.95mm inside it. No cutout geometry recovers that, and
    nothing else here could see it -- ERC and DRC do not model an enclosure, and the
    enclosure generator had not yet cut the panel openings, so the two halves that together
    describe the failure never met. tests/test_placement.py asserts the general form.

    ASSERTS rather than guesses when a footprint draws something there is no rule for (a
    marker at an angle, or two markers that disagree): the whole value of this function is
    that the footprint's own statement is honoured exactly, not approximated.

    A candidate for back-porting beside kicad_pcb.py's own footprint_courtyard(), which is
    where it would belong if wl-sync ever needs it. It lives here so the vendored copy stays
    byte-diffable -- see that file's own header.
    """
    ys = set()
    for child in _split_children(extract_footprint(lib, mod)):
        if _child_tag(child) != "fp_line":
            continue
        if '"Dwgs.User"' not in child and '"User.Drawings"' not in child:
            continue
        pts = _COORD_RE.findall(child)
        assert len(pts) == 2, f"{lib}:{mod}: board-edge marker is not a 2-point line: {pts}"
        (_, y0), (_, y1) = pts
        assert abs(float(y0) - float(y1)) < 1e-6, (
            f"{lib}:{mod}: board-edge marker runs from y={y0} to y={y1}. This generator "
            f"only knows how to honour a marker parallel to the footprint's own X axis."
        )
        ys.add(round(float(y0), 6))
    if not ys:
        return None
    assert len(ys) == 1, (
        f"{lib}:{mod}: draws {len(ys)} board-edge markers at different Y ({sorted(ys)}) -- "
        f"there is no single edge to place this footprint against."
    )
    return ys.pop()


def self_check(b: Board, footprints: dict, sensor_ref: str, hole_refs: list[str]) -> None:
    """SVG/render-plus-collision-check, PCB-side (task-10 brief's own "Practices that
    have found real defects on every sheet"): every pairwise courtyard overlap, and every
    placement that reaches outside the 96 x 66 outline. Mirrors the schematic-side
    methodology task-6-report.md/task-9-report.md record (parse real bounding boxes,
    transform to board space, check every pair, flag off-page separately) -- except here
    the transform is already done FOR this generator, by kicad_pcb.py's own
    Board.place(), so this is real_bbox() plus two nested loops, not a from-scratch
    s-expression parser.
    """
    refs = sorted(b.ref_positions)
    boxes = {r: real_bbox(b, footprints, r) for r in refs}

    expected = frozenset({sensor_ref, hole_refs[0]})  # see module docstring, "THE ONE
    # COLLISION THIS BOARD IS SUPPOSED TO HAVE" -- BOLT_XY_MM[0] is ACC_XY_MM by
    # construction, so U5's courtyard and the first mounting hole's own must overlap.

    collisions: list[tuple[str, str]] = []
    for i, r1 in enumerate(refs):
        if boxes[r1] is None:
            continue
        for r2 in refs[i + 1:]:
            if boxes[r2] is None:
                continue
            if boxes_overlap(boxes[r1], boxes[r2]):
                collisions.append((r1, r2))

    unexpected = [c for c in collisions if frozenset(c) != expected]

    # An edge-mounted connector's courtyard is SUPPOSED to hang past the outline: its body
    # sits over the edge, which is the whole point of the board-edge marker it draws (see
    # board_edge_local_y()). Judge such a part on the material that is meant to be on the
    # board -- its courtyard clipped at its own declared edge -- so this check still catches
    # a real off-board placement while not firing on the one overhang the design intends.
    # Narrow on purpose: only past the marker, only for footprints that declare one.
    def on_board_bbox(ref: str) -> tuple[float, float, float, float] | None:
        box = boxes[ref]
        if box is None:
            return None
        lib, mod = footprints[ref].split(":", 1)
        edge_y = board_edge_local_y(lib, mod)
        if edge_y is None:
            return box
        _, _, rot = b.ref_positions[ref]
        assert rot % 360 == 0, (
            f"{ref}: rotated {rot} deg with a board-edge marker -- clipping below assumes "
            f"the marker's local +Y is still the board's +Y."
        )
        _, fy, _ = b.ref_positions[ref]
        return (box[0], box[1], box[2], min(box[3], fy + edge_y))

    off_board = []
    for r in refs:
        clipped = on_board_bbox(r)
        if clipped is not None and (
            clipped[0] < 0 or clipped[1] < 0 or clipped[2] > W or clipped[3] > H
        ):
            off_board.append((r, clipped))

    print(f"self_check: {len(refs)} placed refs, {len(collisions)} raw pairwise collisions "
          f"({len(unexpected)} unexpected), {len(off_board)} off-board")
    if expected in {frozenset(c) for c in collisions}:
        print(f"  expected (by design, see module docstring): {sorted(expected)}")
    for r1, r2 in unexpected:
        print(f"  UNEXPECTED COLLISION: {r1} {boxes[r1]} overlaps {r2} {boxes[r2]}")
    for r, box in off_board:
        print(f"  OFF-BOARD: {r} at {box} (board is 0..{W} x 0..{H})")

    assert expected in {frozenset(c) for c in collisions}, (
        "the expected sensor/bolt overlap was not found -- did U5 or the first mounting "
        "hole move off ACC_XY_MM/BOLT_XY_MM[0]? If so wl_shook/geometry.py's own "
        "invariant (tests/test_geometry.py) is what should have caught it first."
    )
    assert not unexpected, f"{len(unexpected)} unexpected courtyard collision(s), see above"
    assert not off_board, f"{len(off_board)} placement(s) fall outside the board outline"


def main() -> int:
    net_path = Path(DEFAULT_NET_PATH)
    if not net_path.exists():
        print(f"error: {net_path} does not exist. Regenerate with:")
        print(
            "  kicad-cli sch export netlist --format kicadsexpr -o hardware/shook/shook.net "
            "hardware/shook/shook.kicad_sch"
        )
        return 1
    nets = parse_netlist(net_path)  # {reference: {pad: net}} -- component-keyed, Task 8's
    # own parse_netlist(), imported not reimplemented (task-10-brief.md's own instruction).

    footprints: dict[str, str] = {}
    values: dict[str, str] = {}
    role_refs: dict[str, dict] = {}
    for name, mod in (
        ("power", _power), ("frontend", _frontend),
        ("detector", _detector), ("indicators", _indicators),
    ):
        sch, refs = mod.build()
        dupes = set(sch.footprints) & set(footprints)
        assert not dupes, f"{name}.build() reused reference(s) {dupes} another sheet already used"
        footprints.update(sch.footprints)
        values.update(sch.values)
        role_refs[name] = refs
    # Derived from the netlist rather than a literal count: a hard-coded 129 (this board's
    # real count when Task 10 first wrote this file) went stale silently the moment Phase 2
    # added thirteen parts, firing this assert before placement even started rather than
    # catching the actual defect -- a part present in a sheet generator (and so in `nets`,
    # `footprints` above) but absent from one of this file's own placement lists below,
    # which is invisible to a count check against `footprints` and only shows up once the
    # written board is compared against the netlist (see tests/test_placement.py::
    # test_every_netlist_component_is_placed_on_the_board). `nets` (parsed above from the
    # same netlist) rather than a second parse_netlist(DEFAULT_NET_PATH) call -- same value,
    # one read of the file.
    expected = len(nets)
    assert len(footprints) == expected, (
        f"{len(footprints)} footprints placed against {expected} components in the "
        "netlist -- a part is in a sheet generator but not in this file's placement list"
    )

    b = Board(project="shook", width=W, height=H, sch_filename="shook.kicad_sch")

    def lay(ref: str, x: float, y: float, rot: float = 0) -> None:
        """Place `ref` at (x, y), rot=0 (see module docstring, "PLACEMENT STRATEGY" --
        this is a pre-routing placement pass; Step 4's human router is free to reorient
        anything). Footprint/value come from the merged sheet-generator data above; nets
        come straight from the exported netlist's own {pad: net} map for this reference,
        or {} for a reference the netlist doesn't mention at all (shouldn't happen for
        any real component -- would happen for a mounting hole, which is why those are
        placed via b.place() directly, not through this helper)."""
        lib_id = footprints[ref]
        assert lib_id, f"{ref} has no footprint assigned"
        libname, modname = lib_id.split(":", 1)
        b.place(
            libname, modname, ref, values.get(ref, ""),
            x, y, rot=rot, pad_nets=nets.get(ref, {}),
        )

    # === Board outline =====================================================
    b.edge_rect(0, 0, W, H)

    # === Four captive-bolt mounting holes (BOLT_XY_MM) =====================
    # H1 is BOLT_XY_MM[0] == ACC_XY_MM -- see module docstring, "THE ONE COLLISION THIS
    # BOARD IS SUPPOSED TO HAVE." No net on any of the four: see MOUNTING_HOLE_FP above.
    hole_refs = []
    for i, (hx, hy) in enumerate(BOLT_XY_MM, start=1):
        href = f"H{i}"
        hole_refs.append(href)
        b.place(*MOUNTING_HOLE_FP, href, "M2 captive-bolt clearance", hx, hy, rot=0)
        footprints[href] = ":".join(MOUNTING_HOLE_FP)  # so real_bbox()/self_check() can
        # look holes up the same way as every one of the real components.

    def bbox_of(ref: str) -> tuple[float, float, float, float]:
        lib, mod = footprints[ref].split(":", 1)
        return footprint_courtyard(lib, mod)

    hole_r = math.dist(bbox_of(hole_refs[0])[:2], bbox_of(hole_refs[0])[2:])  # true
    # circular radius (see module docstring, "A CIRCULAR-COURTYARD GOTCHA") -- same fix
    # real_bbox() applies, needed again here so shelf_fill() can route packing AROUND a
    # hole rather than just detecting the overlap after the fact.

    def hole_bbox(i: int) -> tuple[float, float, float, float]:
        hx, hy = BOLT_XY_MM[i]
        return (hx - hole_r, hy - hole_r, hx + hole_r, hy + hole_r)

    # === Sensor corner (frontend.kicad_sch's own 23 references) ============
    fr = role_refs["frontend"]
    u_sensor = fr["u_sensor"]
    lay(u_sensor, *ACC_XY_MM)  # U5 -- MUST be exactly here; this is the other half of
    # the coincidence tests/test_geometry.py checks on the geometry-module side alone.

    sx0, sy0, sx1, sy1 = REGION_SENSOR
    sensor_rest = [
        *fr["sensor_c"], fr["jp_range"], fr["tp_temp"],
        fr["u_opamp"], *fr["vbias_r"], fr["vbias_c"], fr["opamp_byp_c"],
        *fr["filter_r"], *fr["filter_c"], *fr["rfi_r"], *fr["rfi_c"],
    ]  # everything on this sheet except U5 itself: decoupling, RANGE jumper, ACC_TEMP
    # test point, the quad op-amp realising the three HP stages plus its own bias/bypass
    # network, the three axis filter stages' own 2R+2C each, and the Sec.4.4 axis RF
    # filters (rfi_r/rfi_c, R14/R17/R20 + C16/C19/C22 -- Phase 2 Task 5) that sit right
    # beside them on the same per-axis path -- one sorted shelf,
    # started clear below U5's own 8.4mm courtyard (which reaches to y=22.2) -- see
    # SENSOR_SHELF_Y0_MM's own comment, above, for what else this figure has to clear.
    y_sensor_end = shelf_fill(lay, footprints, sensor_rest, sx0, SENSOR_SHELF_Y0_MM, sx1 - sx0)
    assert y_sensor_end <= sy1, f"sensor region ran to y={y_sensor_end:.1f}, region ends {sy1}"

    # === Detector + Output edge (all 57 of detector.kicad_sch's references, was 54 before
    # Phase 2 added FB1/C40/TP2 here -- see floorplan.md's Detector region row) ===
    # R48 (series), FB1/C40 (Sec.4.3 ferrite/shunt, Phase 2 Task 4), D6 (clamp) and J3 (BNC)
    # -- floorplan.md's own "Output edge" -- are included in this SAME sorted shelf rather
    # than packed separately: small parts tacked onto an already-sorted pack cost far less
    # board area than giving them their own region and paying shelf_fill()'s per-call
    # row-wrap overhead a second time (see that function's own docstring for the measured
    # effect of fragmenting one pack into several). "Protection at the connector"
    # (floorplan.md's rationale) is about this group staying adjacent to each other, not
    # about which call placed them, and tallest-first packing does not break adjacency
    # within the input list. (R48/D6, not R45/D5: Phase 2 inserted parts ahead of both in
    # generation order -- see floorplan.md's own renumbering note.)
    #
    # TP2 is the one exception -- see the reservation right after this shelf_fill() call.
    dt = role_refs["detector"]
    dx0, dy0, dx1, dy1 = REGION_DETECTOR

    # THE THREE RMS CHANNELS ARE PACKED AS CLUSTERS, not as loose parts -- see
    # ltc1966_cluster(). Each converter's three pin-local caps (input coupling, bias
    # bypass, VDD bypass) travel with it; its film averaging cap `c_ave` (7.2 x 4.5 mm THT)
    # stays a loose item, because it is on the RMS output node, not a pin-local bypass, and
    # it is taller than the whole cluster.
    _axis_c = dt["axis_c"]
    assert len(_axis_c) == 4 * len(dt["ltc"]), (
        f"expected (cc, c_b, c_ave, c_byp) per converter, got {_axis_c} for {dt['ltc']}")
    _rms_clusters, _rms_film = [], []
    for _i, _u in enumerate(dt["ltc"]):
        _cc, _c_b, _c_ave, _c_byp = _axis_c[4 * _i:4 * _i + 4]
        _rms_clusters.append(ltc1966_cluster(footprints, _u, _cc, _c_b, _c_byp))
        _rms_film.append(_c_ave)
    detector_items = [
        *_rms_clusters, *dt["axis_r"], *_rms_film,
        dt["u_max"], *dt["max_d"], dt["r_bleed"], dt["max_byp_c"],
        *dt["r_sum"], *dt["sumv_gain_r"], dt["u_sum"],
        *dt["comb_r"], dt["rv_gain"], dt["r_fs"], dt["jp_fs"],
        *dt["ped_r"], *dt["lpf"], dt["sum_byp_c"],
        dt["r_series"], dt["fb_out"], dt["c_out_rf"],
        dt["d_clamp"], dt["j_bnc"],
    ]  # dt["tp_shield"] (TP2) is NOT in this list -- see below.

    # THE SHIELD-BOND PAD'S OWN SLOT, RESERVED BEFORE THIS SHELF PACKS (spec Sec.4.1;
    # floorplan.md's "Phase 3 placement constraints"; Phase 3 Task 4). "One tie point...
    # any second tie point silently recreates the loop" -- TP2 has to sit beside J3, not
    # merely somewhere in the same region. Folded into detector_items with the other 55
    # references, shelf_fill()'s tallest-first sort has no adjacency term at all and
    # measurably put them 31.6mm apart (this task's own before-measurement; reproduced by
    # putting tp_shield back into the list above and deleting this block).
    #
    # WHY THIS IS A RESERVED SLOT, NOT A JOINT CLUSTER LIKE THE DOUBLER'S (below). J3
    # (11.0mm courtyard) is the SINGLE tallest item in the entire 57-reference detector
    # list (verified directly: the next tallest, U10/U11, is 9.16mm), so shelf_fill()'s
    # tallest-first sort places it first, unconditionally, at this region's own top-left
    # corner -- true whether or not TP2 is in the same list. A first attempt pulled J3 OUT
    # of detector_items to pack it jointly with TP2 (the same technique the doubler cluster
    # below uses); that measurably cost 2.86mm of extra region height, not the sub-1mm this
    # region can spend (floorplan.md's own "~0.6mm spendable" figure) -- because removing
    # J3 shrank row 1's own height from 11.0mm to 9.16mm (U10/U11 becoming its tallest
    # members instead), which shifted every later row up by that difference and changed
    # which row lands on the H3 mounting hole, cascading into a measurably worse pack.
    # Leaving J3 IN detector_items keeps row 1 at its real 11.0mm height and every row
    # below it exactly where it already was; only TP2's own reserved slot is new.
    j3_lib, j3_mod = footprints[dt["j_bnc"]].split(":", 1)
    j3_x0, j3_y0, j3_x1, _j3_y1 = local_courtyard(j3_lib, j3_mod)
    j3_x, j3_y = dx0 - j3_x0, dy0 - j3_y0  # derived, not typed -- (57.5, 8.5) today

    tp_lib, tp_mod = footprints[dt["tp_shield"]].split(":", 1)
    tp_x0, tp_y0, tp_x1, tp_y1 = local_courtyard(tp_lib, tp_mod)
    # One pad-width past J3's own right edge, top-aligned to the same row -- exactly the
    # slot shelf_fill() itself would give a second row-1 item placed right after J3.
    tp_x = (j3_x + j3_x1) + 1.2 - tp_x0
    tp_y = dy0 - tp_y0
    tp_reserved = (tp_x + tp_x0, tp_y + tp_y0, tp_x + tp_x1, tp_y + tp_y1)

    y_detector_end = shelf_fill(
        lay, footprints, detector_items, dx0, dy0, dx1 - dx0,
        obstacles=[hole_bbox(2), tp_reserved],
    )  # BOLT_XY_MM[2] == (78, 18) falls inside this region -- H3.
    assert y_detector_end <= dy1, f"detector region ran to y={y_detector_end:.1f}, region ends {dy1}"

    # J3's REAL landing place, confirmed rather than assumed before TP2 is placed beside
    # it: if a future footprint substitution ever makes J3 no longer the tallest detector
    # item, it would land somewhere shelf_fill() chose instead of the corner this
    # reservation assumed, and tp_reserved above would then guard the wrong square of
    # board -- this is what catches that rather than silently mis-placing TP2 next to
    # empty space (or into whatever the obstacle-avoidance routed into it instead).
    assert b.ref_positions[dt["j_bnc"]][:2] == (round(j3_x, 3), round(j3_y, 3)), (
        f"J3 landed at {b.ref_positions[dt['j_bnc']][:2]}, not the {(round(j3_x, 3), round(j3_y, 3))} "
        f"this reservation assumed -- J3 is no longer the tallest item in detector_items, so "
        f"TP2's reserved slot is no longer beside it"
    )
    lay(dt["tp_shield"], round(tp_x, 3), round(tp_y, 3))
    _tp_j3_d = math.dist(b.ref_positions[dt["tp_shield"]][:2], b.ref_positions[dt["j_bnc"]][:2])
    assert _tp_j3_d < 15.0, (
        f"TP2 (shield tie) is {_tp_j3_d:.2f}mm from J3's shell bond -- spec Sec.4.1 wants one "
        f"co-located tie point, not a second ground reference at the far end of a trace. "
        f"tests/test_placement_generator.py asserts the same threshold against the written "
        f"board, independently of how this placement was produced."
    )

    # === Power corner ========================================================
    # Its own y0 is chained off y_detector_end (+ a real gap) rather than a hand-picked
    # constant, so the two can never end up separated by less clearance than shelf_fill()
    # actually needed above -- a fixed REGION_POWER top edge is exactly the kind of number
    # that silently stops being true the moment REGION_DETECTOR's own content (or the
    # obstacle it routes around) changes.
    pw = role_refs["power"]
    px0, _py0_nominal, px1, py1 = REGION_POWER
    py0 = max(_py0_nominal, y_detector_end + 2.0)

    # The doubler cluster's own footprint is computed and RESERVED first, anchored at
    # this region's own far corner (max X, max Y -- diagonally opposite the sensor corner
    # near the board origin, the farthest a part in this region can be from ACC_XY_MM).
    # power_rest (below) is then packed with this box as an OBSTACLE, so it flows around
    # the doubler rather than being stacked strictly beneath it -- stacking sequentially
    # (pack power_rest first, place the doubler in the space left over) cost an extra
    # ~7mm of otherwise-unnecessary height when this was tried: the doubler's own 4 parts
    # don't need the full region width, and reserving its corner up front lets power_rest
    # use the space beside it instead of only the space below it. See floorplan.md, "Why
    # the doubler is in the far corner."
    #
    # Phase 2 Task 3's Sec.4.2 output LC (L2, C6) joins this cluster -- floorplan.md places
    # it "between U2 and U3, not routed across the board and back." L2 was, until Phase 3
    # Task 1, a Bourns SRR1210A power inductor (13.4 x 12.5mm) that this region genuinely
    # could not fit alongside its existing content at any packing this file's own tallest-
    # first algorithm could find -- confirmed empirically (needed roughly 12mm more region
    # width than any adjacent region had to spare) and left as a documented, open gap rather
    # than solved by inventing a floorplan change (.superpowers/sdd/2026-09-12-wl-shook-
    # phase3-4layer-board/task-1-report.md, repo root, carries the full finding). It was
    # re-selected to Bourns SRN6045TA-101M (7.0 x 6.5mm courtyard) instead -- see
    # gen_shook_power.py's own FOOTPRINT_L comment for the electrical reasoning; this file
    # only cares that it is now small enough to actually place.
    #
    # The width this cluster needs is still not a sum to compute by hand -- it depends on
    # how shelf_fill()'s own tallest-first algorithm wraps six differently-sized parts. So
    # MEASURE it: run the real packer once, at a throwaway origin, to see what it actually
    # produces, then reserve exactly that (this file's own "measures the artifact rather than
    # the arithmetic that produced it" precedent -- see main()'s own re-read of the written
    # board, below -- applied here before writing rather than after).
    #
    # THE CEILING CHOSEN IS NOT THE ONE THAT MINIMISES THE CLUSTER'S OWN AREA. A wider
    # ceiling (~18mm) lets shelf_fill() mix the six parts into a shorter, wider 16.2 x
    # 14.4mm shape (233mm^2) -- smaller than what follows -- but that shape's own left edge
    # then falls inside BOLT_XY_MM[3]'s (H4) own (x, y) footprint, which the ORIGINAL
    # 4-part-only cluster (5.4mm tall) never reached far enough up to hit. Routing shelf_fill()
    # around H4 from there costs more height back than the smaller shape saved, AND makes
    # this reservation's own size depend on an obstacle the measurement pass (a throwaway,
    # board-position-agnostic call) cannot see -- confirmed empirically, not assumed, before
    # settling on the ceiling below instead. A narrower ~12mm ceiling ties the six parts into
    # a taller, narrower 10.5 x 21.9mm shape whose right-aligned placement clears H4
    # ENTIRELY ON THE X AXIS (no Y-overlap check needed, so no obstacle-routing dependency
    # either) -- confirmed by direct measurement: stable (identical resulting shape) for any
    # ceiling from 11.0mm to 13.0mm, so this is not a razor's-edge value.
    dbl_ic_items = [pw["u_dbl"], *pw["dbl_c"], pw["d1"]]
    dbl_items = [*dbl_ic_items, pw["l_dbl"], pw["c_dbl"]]
    dbl_probe_w = 12.0  # see "THE CEILING CHOSEN," above -- not derived from a formula;
    # empirically the middle of the stable 11.0-13.0mm plateau that clears H4 by X-position.
    _probe_xy: dict[str, tuple[float, float]] = {}

    def _record_probe(ref: str, x: float, y: float) -> None:
        _probe_xy[ref] = (x, y)

    dbl_h = shelf_fill(_record_probe, footprints, dbl_items, 0.0, 0.0, dbl_probe_w)
    # started at (0, 0), so the returned bottom IS the cluster's true height.
    dbl_w = (
        max(_probe_xy[r][0] + bbox_of(r)[2] for r in dbl_items)
        - min(_probe_xy[r][0] + bbox_of(r)[0] for r in dbl_items)
    )
    # 0.5mm board-edge clearance here, not the 1.0mm used elsewhere in this region: this
    # corner is genuinely tight with the LC included (confirmed empirically -- 1.0mm left
    # this cluster's own top edge only 0.1mm above py0, an uncomfortably thin margin for a
    # bound meant to guarantee two things never overlap). 0.5mm still clears DFM, and
    # self_check() below verifies every real courtyard regardless of this number.
    dbl_x0, dbl_y0 = px1 - dbl_w - 0.5, py1 - dbl_h - 0.5
    dbl_reserved = (dbl_x0, dbl_y0, dbl_x0 + dbl_w + 0.5, dbl_y0 + dbl_h + 0.5)
    assert dbl_x0 >= hole_bbox(3)[2], (
        f"doubler cluster's own left edge ({dbl_x0:.2f}) no longer clears H4's right edge "
        f"({hole_bbox(3)[2]:.2f}) -- the X-only H4 clearance this cluster relies on (see "
        "\"THE CEILING CHOSEN,\" above) assumed this and did not add H4 as an obstacle to "
        "either the measurement or the real placement call below; if a future change makes "
        "this false, both calls need obstacles=[hole_bbox(3)] restored, and the measurement "
        "pass reworked to account for the resulting detour before it is trustworthy again."
    )

    # THE LDO'S OWN SLOT, RESERVED FOR THE SAME REASON TP2's IS (spec Sec.4.2; floorplan.md's
    # "Phase 3 placement constraints"). "The Sec.4.2 LC (L2, C6) sits between U2 and U3, not
    # routed across the board and back" -- but the LC (in the doubler cluster, above) and U3
    # (left to power_rest's own tallest-first pack) had no term tying them together either.
    # Measured before this fix: L2-U3 13.75mm, C6-U3 22.08mm -- U3 landing at (71.8, 45.7),
    # 10.2mm in X from the doubler cluster's own near edge, is what put C6 (the far end of
    # that cluster, 21.9mm tall) 22mm away. This closes the gap the same way TP2's slot does:
    # reserve U3's spot BEFORE power_rest packs, so the rest of the region routes around it,
    # then place U3 there directly rather than leaving it wherever the generic pack put it.
    #
    # Position: 0.5mm clear of the doubler cluster's own left edge, and the same 0.5mm clear
    # of H4's own top -- U3's row-1 courtyard (top-aligned at py0, 5.4mm tall) ends at
    # 48.4mm regardless, well inside H4's y0=49.55, so this clearance is headroom, not a
    # tight fit. Both edges DERIVED, not typed: from the doubler cluster's own measured
    # corner and H4's own hole_bbox(), so a footprint substitution on either follows instead
    # of silently drifting apart. The 0.5mm itself is real, not merely floating-point safety
    # (found the hard way: hole_bbox(3)[1] alone, with no margin, put U3's box one float ulp
    # ABOVE H4's own y0 -- 49.550000000000004 against 49.55 -- which self_check()'s strict
    # `<` overlap test read as a genuine collision).
    u3_ref = pw["u_ldo"]
    u3_lib, u3_mod = footprints[u3_ref].split(":", 1)
    u3_cx0, u3_cy0, u3_cx1, u3_cy1 = local_courtyard(u3_lib, u3_mod)
    u3_box_x1 = dbl_x0 - 0.5           # 0.5mm clear of the doubler cluster's own left edge
    u3_box_y1 = hole_bbox(3)[1] - 0.5  # 0.5mm clear of H4's own top
    u3_x, u3_y = u3_box_x1 - u3_cx1, u3_box_y1 - u3_cy1
    u3_reserved = (u3_x + u3_cx0, u3_y + u3_cy0, u3_box_x1, u3_box_y1)
    assert u3_reserved[0] >= px0, (
        f"U3's reserved slot starts at x={u3_reserved[0]:.2f}, left of REGION_POWER's own "
        f"x0={px0} -- the doubler cluster or H4 moved and there is no longer room for it here"
    )

    power_rest = [
        *pw["cell_conn"], pw["q1"], pw["pullup_r"],
        pw["u_chg"], pw["ts_r"], pw["iset_r"], pw["vcell_c"], pw["chgstat_pu_r"], pw["vin_c"],
        *pw["ldo_r"], pw["ldo_esr_r"], *pw["ldo_c"],
        pw["u_ref"], *pw["ref_c"], *pw["vbusdet_r"],
    ]  # everything on power.kicad_sch except the doubler cluster (IC + Sec.4.2 LC, above),
    # U3 itself (reserved above, not packed here -- its own passives (ldo_r/ldo_esr_r/ldo_c)
    # stay in this shelf, unmoved: only U3's own adjacency to the LC is a spec constraint,
    # not its decoupling network's), and the three parts that physically belong on the
    # Experimenter face instead (SW1, J2, and the Sec.4.5 CM choke + TVS L1/D1 --
    # floorplan.md; see exp_items below).
    y_power_end = shelf_fill(
        lay, footprints, power_rest, px0, py0, px1 - px0,
        obstacles=[hole_bbox(3), dbl_reserved, u3_reserved],  # BOLT_XY_MM[3]==(78,52) (H4),
        # the doubler cluster, and U3's own slot just above.
    )
    assert y_power_end <= py1, f"power region ran to y={y_power_end:.1f}, region ends {py1}"
    assert dbl_y0 >= py0, (
        f"doubler cluster at y={dbl_y0:.1f} starts above this region's own top ({py0:.1f}) "
        f"-- REGION_POWER is too short for both power_rest and the doubler"
    )
    shelf_fill(lay, footprints, dbl_items, dbl_x0, dbl_y0, dbl_probe_w)  # same item list,
    # same max_w as the measurement pass above -- shelf_fill() is deterministic given both,
    # so this reproduces exactly the layout that was measured, merely translated onto the
    # real board at (dbl_x0, dbl_y0) instead of the probe's throwaway (0, 0). No `obstacles`
    # needed here: the assert just above already confirms this cluster's own left edge
    # clears H4 on the X axis alone (see "THE CEILING CHOSEN," above), so there is nothing
    # for this call to route around.
    lay(u3_ref, round(u3_x, 3), round(u3_y, 3))

    _l2_xy = b.ref_positions[pw["l_dbl"]][:2]
    _c6_xy = b.ref_positions[pw["c_dbl"]][:2]
    _u3_xy = b.ref_positions[u3_ref][:2]
    _u2_xy = b.ref_positions[pw["u_dbl"]][:2]
    _lc_radius = 20.0
    for _label, _d in (
        ("L2-U3", math.dist(_l2_xy, _u3_xy)), ("C6-U3", math.dist(_c6_xy, _u3_xy)),
        ("L2-C6", math.dist(_l2_xy, _c6_xy)), ("L2-U2", math.dist(_l2_xy, _u2_xy)),
        ("C6-U2", math.dist(_c6_xy, _u2_xy)),
    ):
        assert _d < _lc_radius, (
            f"{_label} is {_d:.2f}mm -- spec Sec.4.2's LC (L2, C6) must sit between the "
            f"doubler and the LDO, not routed across the board and back. "
            f"tests/test_placement_generator.py asserts the same threshold against the "
            f"written board, independently of how this placement was produced."
        )

    # === Experimenter face (nothing here faces the animal) ==================
    ind = role_refs["indicators"]
    ex0, _ey0_nominal, ex1, ey1 = REGION_EXPFACE
    # Its own y0 is chained off y_sensor_end (+ a real gap), the same pattern REGION_POWER
    # already uses against y_detector_end, above, and for the same reason: REGION_SENSOR and
    # REGION_EXPFACE share a Y-band (see this module's own REGION_* comments) with only a
    # sliver of nominal overlap tolerance between them, and Phase 2's six new axis RF filters
    # (rfi_r/rfi_c, packed into sensor_rest above) grew the Sensor region's real content past
    # the fixed 43.3 nominal this constant used to be used as directly. A fixed REGION_EXPFACE
    # top edge is exactly the kind of number that silently stops being true the moment
    # REGION_SENSOR's own content changes -- which is exactly what just happened.
    #
    # Gap is 0.5, not REGION_POWER's own 2.0: this region ALSO grew (Phase 2 Task 6's CM
    # choke + TVS, cmc/tvs below) and ey1=66.0 is the physical board edge, not a margin --
    # there is no slack here to spend on a bigger safety gap the way REGION_POWER's own
    # (comparatively roomy) budget affords. 0.5 is a packing buffer, not the real safety
    # net: self_check() below verifies every real courtyard pairwise regardless of this
    # number, so a genuine collision is still caught even if this gap were 0.
    ey0 = max(_ey0_nominal, y_sensor_end + 0.5)

    # J2 is RESERVED at the board edge before anything else here is packed, the same
    # pattern as the doubler cluster above and for a stronger reason: its position is not a
    # packing preference, it is a constraint the footprint itself states. J2 is a HORIZONTAL
    # receptacle -- the plug arrives parallel to the board -- so its mouth has to be on the
    # outline or no plug can reach it. shelf_fill() packed it as an ordinary part until
    # 2026-08-15 and left it 14.95mm inside the edge, which no ERC, DRC or test could see
    # (see board_edge_local_y(), and tests/test_placement.py for the general assertion).
    #
    # The Y is DERIVED from the footprint's own marker, never typed as a literal: if the
    # footprint is ever swapped the number follows it instead of silently becoming wrong,
    # which is exactly how the J3 BNC change went wrong once already.
    j2_ref = pw["j2"]
    j2_lib, j2_mod = footprints[j2_ref].split(":", 1)
    j2_edge_y = board_edge_local_y(j2_lib, j2_mod)
    assert j2_edge_y is not None, (
        f"{j2_ref} ({j2_lib}:{j2_mod}) draws no board-edge marker, so this reservation "
        f"cannot know where its mating face is. If it is now a VERTICAL receptacle it no "
        f"longer needs one -- pack it with exp_items again and delete this block."
    )
    j2_x0, j2_y0, j2_x1, j2_y1 = footprint_courtyard(j2_lib, j2_mod)
    j2_at_y = H - j2_edge_y            # mating face flush with the board's own outline
    # X MOVED AT PHASE 3 TASK 3b: was `ex0 - j2_x0 + 24.0` ("inboard of SW1's corner, clear
    # of the H2 obstacle"), which put this connector's 10.74 x 8.25mm body in the MIDDLE of
    # the region's X range. Only its Y was ever a constraint -- the board-edge marker above
    # -- and the middle is the worst place its X can be: this reservation spans y 57.05 to
    # 67.70, so it lies across the band exp_items' own second, third and fourth rows occupy,
    # and a mid-region obstacle costs each of those rows the 13.14mm it has to detour around.
    # Measured directly: exp_items packs to y=65.36 with this reservation absent and y=68.12
    # with it here, one whole extra 1.46mm row plus its pad. Flush against the region's own
    # right edge instead, the same rows simply end 13.14mm earlier and wrap normally.
    #
    # 0.5mm off that edge, the same clearance the doubler cluster above takes from its own
    # corner and for the same reason. Derived from the region and the footprint's own
    # courtyard, never typed: if REGION_EXPFACE or this footprint changes, this follows.
    #
    # Right rather than left is not arbitrary either, and both halves were checked:
    # ELECTRICALLY this puts VBUS's entry beside REGION_POWER (x0=60.0), where the charger
    # it feeds lives, instead of 45mm away across the face; MECHANICALLY the enclosure's
    # USB surround is USB_RECESS_W_MM + 2*USB_BOSS_SURROUND_MM = 19.0mm wide and centred on
    # this X (enclosure/gen_enclosure.py, build_base()), so at the LEFT end it would reach
    # board x=-1.13 -- 1.87mm from the shell's own outside corner -- while here it spans
    # 43.6..62.6, clear of both corners. enclosure/gen_enclosure.py reads this X off the
    # written board (usb_port_board_x()), so the port pocket follows this move by itself.
    j2_at_x = ex1 - j2_x1 - 0.5
    # BOUNDED, for the same reason the gauge bar below is -- but guarding a different failure
    # than the obvious one, and the difference was derived rather than assumed. Because this
    # formula subtracts the courtyard's own `j2_x1`, the RIGHT edge lands at `ex1 - 0.5` for
    # ANY footprint: substituting a wider or narrower receptacle moves only the left edge, so
    # a substitution ALONE cannot drift this connector into the 1.0mm inter-region gap at
    # x 59..60. (Checked across courtyard widths 4mm to 60mm; the left edge leaves the region
    # only past 55.5mm, which no USB-C receptacle approaches.)
    #
    # What this assert therefore catches is a change to the FORMULA, which is the thing that
    # has actually gone wrong on this board before -- J2's X was `ex0 - j2_x0 + 24.0` until
    # this task, and its Y was a typed literal until 2026-08-15 left it 14.95mm inside the
    # outline. Verified against three plausible sign/term slips (`ex1 - j2_x0 - 0.5`,
    # `ex1 + j2_x1 - 0.5`, `ex1 - j2_x1 + 0.5`): each lands the courtyard at 58.50..69.24 or
    # 48.76..59.50, and each is caught here. That matters because a connector sitting alone
    # in the inter-region gap collides with nothing -- self_check() passes, DRC passes -- and
    # the first symptom would be the enclosure aiming its USB pocket at REGION_POWER's margin.
    assert ex0 <= j2_at_x + j2_x0 and j2_at_x + j2_x1 <= ex1, (
        f"{j2_ref}'s courtyard spans x {j2_at_x + j2_x0:.2f}..{j2_at_x + j2_x1:.2f}, outside "
        f"REGION_EXPFACE's own x {ex0}..{ex1} -- its X is derived from this region's right "
        f"edge and its own courtyard half-width ({j2_x1:.2f}mm), so a footprint substitution "
        f"is what moves it. REGION_POWER starts at {REGION_POWER[0]}; the gap between is not "
        f"a place to put a connector."
    )
    assert abs((j2_at_y + j2_edge_y) - H) < 1e-9, (
        f"{j2_ref}'s own board-edge marker lands at y={j2_at_y + j2_edge_y:.6f}, not on the "
        f"{H}mm outline -- a horizontal receptacle recessed behind the edge cannot be mated "
        f"(design-review.md row 14)."
    )
    lay(j2_ref, round(j2_at_x, 3), round(j2_at_y, 3))
    j2_reserved = (j2_at_x + j2_x0 - 1.2, j2_at_y + j2_y0 - 1.2,
                   j2_at_x + j2_x1 + 1.2, j2_at_y + j2_y1 + 1.2)

    # The four gauge-group LEDs -- the 3-segment momentary gauge (gauge_led, [D7,D8,D9])
    # plus the charge-status LED (chg_led, [D10]), all value APT3216SGC -- get their OWN
    # dedicated shelf_fill() run, chained ahead of exp_items below exactly the way this
    # whole generator already chains one group off another (REGION_POWER off
    # y_detector_end, REGION_EXPFACE's own ey0 off y_sensor_end, both above). This is the
    # fix for the usability defect docs/CHECKPOINT.md carries ("one segment 37mm from the
    # other three, with the charge-status indicator between them"): floorplan.md's own
    # "one panel cutout, one purpose" reasoning, and it also unblocked the enclosure's
    # light-pipe selection (enclosure/README.md, "Blocked on Phase 3").
    #
    # WHY A DEDICATED CALL: shelf_fill()'s tallest-first stable sort already keeps these
    # four adjacent in ITERATION order today (nothing else on this face shares
    # LED_1206_3216Metric's 2.26mm courtyard height, confirmed directly, so no other item
    # can sort between them) -- but adjacent in iteration order is not adjacent in PLACED
    # position. Folded back into exp_items they sort into a row that a reservation (J2's,
    # or now the bar's own) sits astride, so the packer places one, detours past the
    # obstacle on the very next item, and strands that one on the near side while the
    # other three land on the far side -- confirmed by reproducing it against the
    # generator as it then stood, a live defect independent of whatever produced the
    # frozen board's own (different) 37mm gap. A dedicated call is what makes "one bar"
    # a property of the placement rather than a hope about sort order.
    #
    # ind["gauge_led"] is already [D7, D8, D9] and ind["chg_led"] is [D10], in that order,
    # because gen_shook_indicators.py's build() calls _place_gauge_comparator() (which
    # allocates the three gauge LEDs, one per GAUGE_CHANNELS row) before
    # _place_charge_status() -- so concatenating them is "ascending designator order"
    # without re-sorting or hard-coding a reference string here. Placing gauge before
    # charge-status also means the charge-status LED (chg_led) lands at the FAR end of
    # the run rather than the middle, and the USB-CONNECTED LED (usb_led, a different
    # value and a different, THT footprint) is not part of this list at all -- both
    # satisfy the brief's "keep the charge-status and USB indicators out of the middle
    # of that run" without any extra logic.
    #
    # WHERE THE RUN GOES, AND WHY THAT IS THE WHOLE OF PHASE 3 TASK 3b's FIX. Until this
    # task the run was chained ABOVE exp_items -- its own shelf at (ex0, ey0), with
    # exp_items starting at y_led_end + 0.5 below it. That cost this region a FULL-WIDTH
    # row: the four LEDs are 21.84mm of a 56mm shelf, so 34mm of that row was dead, and the
    # 2.26 + 0.5 = 2.76mm it consumed is what took the region 2.1mm past the board edge
    # (Task 3 measured this exactly and stopped rather than invent a floorplan change).
    #
    # It is now RESERVED instead -- the same pattern as J2 above and the doubler cluster in
    # REGION_POWER -- and exp_items packs AROUND it from ey0 directly. A reservation costs
    # only the rows it actually crosses, so the LED bar now lives in space the pack was
    # already leaving idle: measured, exp_items ends at y=65.36 either way, which is to say
    # the four LEDs are now free. Task 3's own report ruled out two reservation positions
    # (row 1, and the start of row 2) and both were genuinely worse; the position below is a
    # third it did not try, and it only became available once J2 moved off the middle of the
    # region (see j2_at_x above) -- with J2 where it used to be, NO reservation position for
    # this run fits at all. The two changes are one fix, not two.
    #
    # Position is DERIVED, like J2's: the far end of the same band J2 occupies, at this
    # region's own left edge. That is a real panel as well as a packing result -- the face
    # reads [gauge bar] ... [TEST/POWER] ... [USB] left to right -- and it keeps the bar
    # clear of H2 (BOLT_XY_MM[1], y 49.55..54.45) without needing it as an obstacle.
    # Verified stable rather than assumed: an exhaustive sweep of this reservation's own
    # (x, y) at 0.25mm resolution found 376 fitting positions around this one, not a
    # razor's edge -- though the region as a whole still ends 0.64mm from the board edge,
    # which is the real remaining margin here and is reported as such.
    led_run = [*ind["gauge_led"], *ind["chg_led"]]
    led_y0 = j2_reserved[1]
    shelf_fill(lay, footprints, led_run, ex0, led_y0, ex1 - ex0, obstacles=[hole_bbox(1)])
    # H2 does not actually lie in this band (it is at y 49.55..54.45, the bar at 57.05..59.31),
    # so this obstacle costs nothing today. It is passed anyway because led_y0 is DERIVED from
    # J2's footprint: swap that footprint for a taller one and the bar slides down into H2's
    # band, and a shelf_fill() without this argument would place a LED on the hole silently.
    _led_boxes = [real_bbox(b, footprints, r) for r in led_run]
    assert all(bx is not None for bx in _led_boxes), "a gauge LED draws no courtyard"
    led_reserved = (min(bx[0] for bx in _led_boxes) - 1.2, min(bx[1] for bx in _led_boxes) - 1.2,
                    max(bx[2] for bx in _led_boxes) + 1.2, max(bx[3] for bx in _led_boxes) + 1.2)
    assert not boxes_overlap(led_reserved, j2_reserved), (
        f"the gauge-LED bar's reservation {led_reserved} overlaps J2's {j2_reserved} -- the "
        "two are meant to sit at opposite ends of the same band on this face"
    )
    assert (min(bx[0] for bx in _led_boxes) >= ex0
            and max(bx[2] for bx in _led_boxes) <= ex1
            and max(bx[3] for bx in _led_boxes) <= ey1), (
        f"the gauge-LED bar's own courtyards span x {min(bx[0] for bx in _led_boxes):.2f}.."
        f"{max(bx[2] for bx in _led_boxes):.2f}, y to {max(bx[3] for bx in _led_boxes):.2f} -- "
        f"outside REGION_EXPFACE ({ex0}, {ey0:.2f}, {ex1}, {ey1})"
    )
    # "One bar behind one cutout" asserted HERE, not left to a test that is xfail'd until the
    # board is regenerated (tests/test_placement.py::test_the_four_gauge_leds_are_contiguous
    # reads the committed .kicad_pcb, which still predates all of this). Same threshold, same
    # resolve-by-value discipline -- these four are role_refs entries, not typed designators.
    _led_xy = [b.ref_positions[r][:2] for r in led_run]
    assert len({round(y, 6) for _x, y in _led_xy}) == 1, (
        f"the four gauge LEDs are on {len({round(y, 6) for _x, y in _led_xy})} different rows "
        f"({_led_xy}) -- they are meant to read as one bar, not as separate indicators"
    )
    _led_span = max(x for x, _y in _led_xy) - min(x for x, _y in _led_xy)
    assert _led_span < 25.0, f"the four gauge LEDs span {_led_span:.2f}mm in x, not one bar"

    exp_items = [
        pw["switch"][0], *pw["cc_r"], pw["vbus_in_c"],                 # SW1 + J2's CC/bypass
        pw["cmc"], pw["tvs"],           # Sec.4.5 CM choke + TVS (L1, D1, Phase 2 Task 6) --
        # role_refs["power"] refs, but floorplan.md places them on this face, not the Power
        # corner: "the Sec.4.5 CM choke and TVS (L1, D1... `D1` is this part, not the
        # doubler's rectifier; see the Power corner row above)."
        ind["test_btn"], ind["u_gauge"], *ind["vbat_sense_r"], ind["gauge_byp_c"],  # SW2 + gauge comparator
        *ind["gauge_ref_r"], *ind["gauge_led_r"], ind["chg_r"],   # gauge/charge series+ref R --
        # the LEDs themselves are led_run, above, not this list.
        ind["usb_base_r"], ind["q_usb"], ind["usb_led_r"], *ind["usb_led"],  # USB-CONNECTED LED
    ]  # J2 (above) and the four gauge/charge LEDs (led_run, above) are both RESERVED
    # before this list is packed, not packed inside it -- exp_items flows around both.
    #
    # THIS REGION IS THE TIGHTEST ON THE BOARD AND STAYS THAT WAY. It starts at ey0 (46.18
    # as of Phase 3, chained off y_sensor_end) and ends at 65.36 against an ey1 of 66.0
    # that is the PHYSICAL BOARD EDGE, not a margin: 0.64mm. That 0.64mm is not a number
    # this task chose, and no arrangement of these parts improves on it -- exp_items alone,
    # with both reservations removed entirely, still ends at exactly 65.36, because the
    # binding constraint is that its fourth row exists at all. Nor can the region be given
    # more area to spend: an exhaustive sweep of all four REGION_* boxes' own X boundaries
    # (3399 combinations -- sensor x1 44.0-54.0, detector x0, expface x1 50.0-64.0, power
    # x0, at every gap from 0.5 to 3.0mm) found ZERO that fit while every other region's
    # own assertion still held. REGION_POWER tops out at py0=43.6 and does not pack at all
    # at px0=61.0; REGION_DETECTOR cannot narrow past 41mm without ending at y=44.63
    # instead of 40.87, which pushes REGION_POWER's own py0 to 46.63 and overflows it.
    #
    # So the next part added to this face does not fit, and that is a floorplan-level
    # decision rather than a packing one. The board is only 33.9% covered by courtyard
    # (2144.9mm^2 of 6336mm^2) -- the space exists, but it is in REGION_SENSOR's lower
    # band (x 3..49, y 3..25: 1012mm^2 holding U5's 70.6mm^2 and nothing else), which is
    # reserved not by this generator's own choice but by SENSOR_SHELF_Y0_MM clearing the
    # enclosure's captive-bolt boss AND its lid clamp pillar (BOSS_D_MM 11.5 at ACC_XY_MM;
    # PILLAR_FAT_D_MM 8.0 on an axis PILLAR_CENTRE_R_MM below it, reaching down to y=9.625).
    # Reclaiming any of it means reasoning about that pillar's Z-profile against per-part
    # heights this generator does not model, and getting it wrong crushes the one clamped
    # joint spec Sec.7.2's whole load path depends on. Deliberately not attempted here.
    y_exp_end = shelf_fill(
        lay, footprints, exp_items, ex0, ey0, ex1 - ex0,
        obstacles=[hole_bbox(1), j2_reserved, led_reserved],
    )  # BOLT_XY_MM[1] == (24, 52) falls inside this region -- H2.
    assert y_exp_end <= ey1, f"experimenter-face region ran to y={y_exp_end:.1f}, region ends {ey1}"

    print(
        "region extents (y, mm): sensor->{:.1f}, detector->{:.1f}, power->{:.1f}, "
        "expface->{:.1f} (board height {:.0f})".format(
            y_sensor_end, y_detector_end, y_power_end, y_exp_end, H,
        )
    )

    board_text = b.render()

    OUT.mkdir(parents=True, exist_ok=True)
    PCB_PATH.write_text(board_text)
    print(f"wrote {PCB_PATH} ({PCB_PATH.stat().st_size} bytes)")
    print(f"{len(b.net_codes) - 1} nets, {len(b.footprints_text)} footprints placed "
          f"({expected} components + {len(hole_refs)} mounting holes)")

    self_check(b, footprints, u_sensor, hole_refs)

    # Read the file back and re-measure the one distance this whole task's coupling
    # depends on -- see module docstring and gen_mule_pcb.py's own precedent ("measures
    # the artifact rather than the arithmetic that produced it").
    placed = read_placed_pads(PCB_PATH.read_text())
    u5_pads = [pos for (ref, _pad), pos in placed.items() if ref == u_sensor]
    # OUTCOME check, independent of how the fix that makes it pass actually works: until
    # task-10 fix round 1 (2026-08-13/14, task-10-report.md), ADXL354_LCC14.kicad_mod
    # (hardware/lib/wl-shook.pretty/, gen_wl_shook_footprints.py) encoded its Reference/
    # Value using the LEGACY `(fp_text reference "REF**" ...)` form, which kicad_pcb.py's
    # own Board.place() does not filter out of a library footprint (`_DROP_TAGS` has no
    # `fp_text` entry, only `"property"`) -- so the stale text survived placement sitting
    # alongside Board.place()'s own correct `(property "Reference" "U5" ...)`, and
    # `kicad-cli pcb upgrade` later promoted the stale one over the correct one. Since
    # read_placed_pads() identifies a footprint by its `(property "Reference" ...)` text,
    # it found U5's instance keyed under "REF**" instead of "U5": this exact list came
    # back empty even though all 14 pads were present and correctly netted in the file.
    # gen_wl_shook_footprints.py now emits the modern `property` form instead (matching
    # every stock footprint this board places, and MountingHole:MountingHole_2.2mm_M2),
    # which lets Board.place()'s existing `_DROP_TAGS` drop the stale placeholder itself
    # -- fixed at the root, not patched here. This check stays regardless: it verifies
    # the written artifact, not whether the root fix holds. Asserting 14 here, not just
    # truthiness, confirms every pad resolved under the RIGHT name, not merely that the
    # name resolved at all.
    assert len(u5_pads) == 14, (
        f"found {len(u5_pads)} pads under reference {u_sensor!r} in the written file "
        f"(ADXL354_LCC14 has 14) -- if this is 0, U5's silkscreen reference likely "
        f"reverted to a stale placeholder (check ADXL354_LCC14.kicad_mod for a "
        f"reintroduced legacy `fp_text reference/value` -- see task-10-report.md)"
    )
    hole1_pos = [pos for (ref, _pad), pos in placed.items() if ref == hole_refs[0]]
    assert hole1_pos, f"{hole_refs[0]} has no pad in the written file"
    hx, hy = hole1_pos[0]
    d = math.dist((hx, hy), ACC_XY_MM)
    print(f"{hole_refs[0]} (bolt) measured at ({hx}, {hy}) in the written file; "
          f"ACC_XY_MM={ACC_XY_MM}; distance {d:.6f}mm")
    assert d < 1e-6, f"{hole_refs[0]} is {d:.6f}mm from ACC_XY_MM in the written file, not 0"
    u5_ref_pos = b.ref_positions[u_sensor][:2]
    print(f"{u_sensor} (sensor) placed at {u5_ref_pos}; ACC_XY_MM={ACC_XY_MM}")
    assert u5_ref_pos == ACC_XY_MM, f"{u_sensor} placed at {u5_ref_pos}, not ACC_XY_MM"

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
