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
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_shook_netlist import DEFAULT_NET_PATH, parse_netlist  # noqa: E402
from kicad_pcb import (  # noqa: E402
    Board, _child_tag, _find_balanced, _split_children,
    footprint_courtyard, read_placed_pads,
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
MOUNTING_HOLE_FP = ("MountingHole", "MountingHole_2.2mm_M2")  # no pad/net -- see
# main()'s own comment on why: the enclosure is 3D-printed resin (non-conductive), and
# this design is deliberately floating (single AGND pour, no chassis bond -- spec
# Sec.5.3, floorplan.md) -- there is nothing conductive for a grounded mounting hole to
# bond to, and bonding one to AGND would reintroduce exactly the ground path this design
# is floating to avoid.

# ---------------------------------------------------------------------------
# Floorplan regions -- hardware/shook/floorplan.md is the rationale; these are its
# coordinates. Each is (x0, y0, x1, y1) in board mm, interior margin WALL_MM from the
# 96 x 66 outline on every side that isn't a deliberate external-connector edge (there are
# none among these five regions' own bulk contents -- J2/J3, the two parts of this design
# that mate with an external cable, both sit inside their region with normal margin too;
# Task 12's enclosure is what aligns a panel cutout to them, not this generator hanging
# them off the bare board edge).
# ---------------------------------------------------------------------------
REGION_SENSOR = (3.0, 3.0, 49.0, 45.0)      # left column, upper: ADXL354C + 3 HP stages
REGION_EXPFACE = (3.0, 43.3, 58.0, 66.0)    # bottom band, left: switch/USB-C/TEST/5 LEDs --
# wider than REGION_SENSOR above it (58 vs 49) because it shares its own Y-band with
# REGION_POWER below-right rather than with REGION_DETECTOR, which has already finished
# (see main()) by the Y this region starts at.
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
REGION_POWER = (59.0, 43.0, 93.0, 66.0)     # bottom band, right: cell/charger/LDO/ref --
# narrower than REGION_DETECTOR above it (34 vs 41 wide) because it shares its own Y-band
# with REGION_EXPFACE, which needs the width REGION_DETECTOR does not.
# + the doubler, placed separately at this region's own far corner -- see main().
assert WALL_MM == 3.0, "region margins below are hand-tuned to WALL_MM=3.0; re-check them"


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
    def height_of(ref: str) -> float:
        lib, mod = footprints[ref].split(":", 1)
        crtyd = footprint_courtyard(lib, mod)
        assert crtyd, f"{ref} ({lib}:{mod}) draws no courtyard -- shelf_fill can't pack it"
        return crtyd[3] - crtyd[1]

    def blocked_by(box):
        bx0, by0, bx1, by1 = box
        hits = [
            ox1 for ox0, oy0, ox1, oy1 in obstacles
            if bx0 < ox1 and ox0 < bx1 and by0 < oy1 and oy0 < by1
        ]
        return max(hits) if hits else None

    x, y, row_h, first = x0, y0, 0.0, True
    for ref in sorted(items, key=height_of, reverse=True):
        lib, mod = footprints[ref].split(":", 1)
        bx0, by0, bx1, by1 = footprint_courtyard(lib, mod)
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
        lay_fn(ref, round(cx, 3), round(cy, 3))
        x += w + pad
        row_h = max(row_h, h)
        first = False
    bottom = y + row_h
    assert bottom <= 66.0, f"shelf starting at ({x0},{y0}) ran to y={bottom:.1f}, off the 66mm board"
    return bottom


_LEGACY_FP_TEXT_RE = re.compile(r'^\(fp_text\s+(reference|value)\b')


def drop_stale_legacy_reference_text(board_text: str) -> tuple[str, int]:
    """Strip any leftover `(fp_text reference "...")` / `(fp_text value "...")` child
    from every placed footprint in `board_text`. Returns (fixed_text, count_removed).

    WHY THIS EXISTS -- a real defect found writing this generator, not a hypothetical:
    `wl-shook:ADXL354_LCC14` (hardware/lib/wl-shook.pretty/, Task 3's own custom
    footprint) encodes its Reference/Value using the LEGACY `(fp_text reference "REF**"
    ...)` / `(fp_text value "ADXL354_LCC14" ...)` form, not the modern `(property
    "Reference" ...)` / `(property "Value" ...)` form every STOCK footprint this board
    places uses instead (confirmed directly: Resistor_SMD:R_0603_1608Metric carries
    `property` entries for Reference/Value plus a SEPARATE, harmless `(fp_text user
    "${REFERENCE}" ...)` -- a live-substituted F.Fab label, not a stale duplicate; this
    function's own type check, `(reference|value)` only, leaves that `user`-typed one
    alone on purpose). kicad_pcb.py's own `Board.place()` drops every LIBRARY `property`
    child (`_DROP_TAGS` includes `"property"`) before writing its own fresh one carrying
    the REAL reference -- but `_DROP_TAGS` has no entry for `fp_text`, so a footprint
    using the legacy form keeps its stale `(fp_text reference "REF**" ...)` sitting
    alongside Board.place()'s own correct `(property "Reference" "U5" ...)`, silently:
    nothing in generation raises, and `self_check()`'s own courtyard-overlap check can't
    see it either, since it is pure silkscreen text, not geometry. The collision only
    became visible re-reading the WRITTEN file with kicad_pcb.py's own read_placed_pads()
    after `kicad-cli pcb upgrade` -- confirmed empirically that the upgrade step is what
    actually converts the legacy `fp_text` into a second, competing `(property
    "Reference" ...)`, and that the STALE one wins: U5's own silkscreen reference read
    "REF**" in the upgraded file, not "U5", even though every one of its 14 pads,
    correctly netted, were untouched (this is a SILKSCREEN-TEXT-ONLY defect, not an
    electrical one -- no pad, no net, no courtyard is affected, which is also why
    self_check()'s own collision gate above stayed clean throughout).

    FIX SCOPE, AND WHY IT LIVES HERE RATHER THAN IN THE FOOTPRINT ITSELF -- the root
    cause is in a Task 3 deliverable (gen_wl_shook_footprints.py / the .kicad_mod it
    writes), already reviewed and committed before this task existed, and
    hardware/gen/kicad_pcb.py is vendored and must stay byte-identical (this task's own
    brief). Both are out of this task's own scope to edit. This function is the
    contained alternative: a post-process this generator applies to its OWN output only,
    written generically (any footprint's stale `fp_text reference`/`value`, not
    hardcoded to ADXL354_LCC14 specifically) rather than special-cased to the one part
    that happens to exhibit it today. Recommending the real fix (regenerate
    ADXL354_LCC14.kicad_mod emitting `property`, not `fp_text`) is left to
    task-10-report.md for a human to action deliberately, the same "Fix round" pattern
    every earlier task in this project already uses for a defect found in reviewing
    committed work, rather than silently folding an edit to another task's file into
    this one's own commit.
    """
    # Surgical, not reconstructive: each offending child is removed from the ORIGINAL
    # block text as an exact substring match (found via the same _split_children() that
    # confirmed it is a real top-level child, not a reconstruction of the block from its
    # parts) -- everything else in the file, including whitespace this generator did not
    # author, is untouched. Positions are re-found on the CURRENT (possibly already
    # shortened) board_text on every iteration, via a forward-only cursor, rather than
    # off a match list computed once up front -- board_text's own length changes each
    # time a block is edited, which would silently invalidate any earlier match's own
    # offset into it.
    removed = 0
    cursor = 0
    while True:
        m = re.search(r'\(footprint "', board_text[cursor:])
        if not m:
            break
        start = cursor + m.start()
        block = _find_balanced(board_text, start)
        offenders = [
            child for child in _split_children(block)
            if _child_tag(child) == "fp_text" and _LEGACY_FP_TEXT_RE.match(child)
        ]
        fixed_block = block
        for child in offenders:
            # Board.place() joins a footprint's kept children with a bare "\n" (each
            # child's own first line carries no extra tab -- its OWN nested lines do,
            # confirmed against a real b.place() call's raw output before assuming it).
            candidate = fixed_block.replace("\n" + child, "", 1)
            assert candidate != fixed_block, (
                f"expected to find {child[:40]!r} preceded by a newline in its own block"
            )
            fixed_block = candidate
            removed += 1
        if fixed_block != block:
            board_text = board_text[:start] + fixed_block + board_text[start + len(block):]
        cursor = start + len(fixed_block)
    return board_text, removed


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
    x0, y0, x1, y1 = crtyd
    if abs(x1 - x0) < 1e-6 or abs(y1 - y0) < 1e-6:
        # Degenerate -- circular courtyard. Rebuild from the real placement point (never
        # from b.courtyards[ref], which inherits the same degenerate corners) and the
        # true radius (distance between the two raw points footprint_courtyard() found).
        cx, cy, _rot = b.ref_positions[ref]
        r = math.dist((x0, y0), (x1, y1))
        return (cx - r, cy - r, cx + r, cy + r)
    return b.courtyards[ref]


def boxes_overlap(a: tuple[float, float, float, float], c: tuple[float, float, float, float]) -> bool:
    ax0, ay0, ax1, ay1 = a
    cx0, cy0, cx1, cy1 = c
    return ax0 < cx1 and cx0 < ax1 and ay0 < cy1 and cy0 < ay1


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
    off_board = [
        (r, boxes[r]) for r in refs
        if boxes[r] is not None and (
            boxes[r][0] < 0 or boxes[r][1] < 0 or boxes[r][2] > W or boxes[r][3] > H
        )
    ]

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
    assert len(footprints) == 129, f"expected 129 unique component references, got {len(footprints)}"

    b = Board(project="shook", width=W, height=H, sch_filename="shook.kicad_sch")

    def lay(ref: str, x: float, y: float) -> None:
        """Place `ref` at (x, y), rot=0 (see module docstring, "PLACEMENT STRATEGY" --
        this is a pre-routing placement pass; Step 4's human router is free to reorient
        anything). Footprint/value come from the merged sheet-generator data above; nets
        come straight from the exported netlist's own {pad: net} map for this reference,
        or {} for a reference the netlist doesn't mention at all (shouldn't happen for
        any of the 129 real components -- would happen for a mounting hole, which is why
        those are placed via b.place() directly, not through this helper)."""
        lib_id = footprints[ref]
        assert lib_id, f"{ref} has no footprint assigned"
        libname, modname = lib_id.split(":", 1)
        b.place(
            libname, modname, ref, values.get(ref, ""),
            x, y, rot=0, pad_nets=nets.get(ref, {}),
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
        # look holes up the same way as every one of the 129 real components.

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
        *fr["filter_r"], *fr["filter_c"],
    ]  # everything on this sheet except U5 itself: decoupling, RANGE jumper, ACC_TEMP
    # test point, the quad op-amp realising the three HP stages plus its own bias/bypass
    # network, and the three axis filter stages' own 2R+2C each -- one sorted shelf,
    # started clear below U5's own 8.4mm courtyard (which reaches to y=22.2).
    y_sensor_end = shelf_fill(lay, footprints, sensor_rest, sx0, 25.0, sx1 - sx0)
    assert y_sensor_end <= sy1, f"sensor region ran to y={y_sensor_end:.1f}, region ends {sy1}"

    # === Detector + Output edge (all 54 of detector.kicad_sch's references) ===
    # R45 (series), D5 (clamp) and J3 (BNC) -- floorplan.md's own "Output edge" -- are
    # included in this SAME sorted shelf rather than packed separately: three small parts
    # tacked onto an already-sorted 51-part pack cost far less board area than giving them
    # their own region and paying shelf_fill()'s per-call row-wrap overhead a second time
    # (see that function's own docstring for the measured effect of fragmenting one pack
    # into several). "Protection at the connector" (floorplan.md's rationale) is about
    # those three staying adjacent to each other, not about which call placed them, and
    # tallest-first packing does not break adjacency within the input list.
    dt = role_refs["detector"]
    dx0, dy0, dx1, dy1 = REGION_DETECTOR
    detector_items = [
        *dt["ltc"], *dt["axis_r"], *dt["axis_c"],
        dt["u_max"], *dt["max_d"], dt["r_bleed"], dt["max_byp_c"],
        *dt["r_sum"], *dt["sumv_gain_r"], dt["u_sum"],
        *dt["comb_r"], dt["rv_gain"], dt["r_fs"], dt["jp_fs"],
        *dt["ped_r"], *dt["lpf"], dt["sum_byp_c"],
        dt["r_series"], dt["d_clamp"], dt["j_bnc"],
    ]
    y_detector_end = shelf_fill(
        lay, footprints, detector_items, dx0, dy0, dx1 - dx0, obstacles=[hole_bbox(2)],
    )  # BOLT_XY_MM[2] == (78, 18) falls inside this region -- H3.
    assert y_detector_end <= dy1, f"detector region ran to y={y_detector_end:.1f}, region ends {dy1}"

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
    dbl_items = [pw["u_dbl"], *pw["dbl_c"], pw["d1"]]
    dbl_boxes = [bbox_of(r) for r in dbl_items]
    dbl_w = sum(b_[2] - b_[0] + 1.2 for b_ in dbl_boxes) - 1.2
    dbl_h = max(b_[3] - b_[1] for b_ in dbl_boxes)
    dbl_x0, dbl_y0 = px1 - dbl_w - 1.0, py1 - dbl_h - 1.0
    dbl_reserved = (dbl_x0, dbl_y0, dbl_x0 + dbl_w + 1.0, dbl_y0 + dbl_h + 1.0)

    power_rest = [
        *pw["cell_conn"], pw["q1"], pw["pullup_r"],
        pw["u_chg"], pw["ts_r"], pw["iset_r"], pw["vcell_c"], pw["chgstat_pu_r"], pw["vin_c"],
        pw["u_ldo"], *pw["ldo_r"], pw["ldo_esr_r"], *pw["ldo_c"],
        pw["u_ref"], *pw["ref_c"], *pw["vbusdet_r"],
    ]  # everything on power.kicad_sch except the doubler cluster (above) and the two
    # parts that physically belong on the Experimenter face instead (SW1, J2 -- floorplan.md).
    y_power_end = shelf_fill(
        lay, footprints, power_rest, px0, py0, px1 - px0,
        obstacles=[hole_bbox(3), dbl_reserved],  # BOLT_XY_MM[3]==(78,52) (H4) + the doubler
    )
    assert y_power_end <= py1, f"power region ran to y={y_power_end:.1f}, region ends {py1}"
    assert dbl_y0 >= py0, (
        f"doubler cluster at y={dbl_y0:.1f} starts above this region's own top ({py0:.1f}) "
        f"-- REGION_POWER is too short for both power_rest and the doubler"
    )
    shelf_fill(lay, footprints, dbl_items, dbl_x0, dbl_y0, dbl_w + 1.0)

    # === Experimenter face (nothing here faces the animal) ==================
    ind = role_refs["indicators"]
    ex0, ey0, ex1, ey1 = REGION_EXPFACE
    exp_items = [
        pw["switch"][0], pw["j2"], *pw["cc_r"], pw["vbus_in_c"],       # SW1, J2 + CC/bypass
        ind["test_btn"], ind["u_gauge"], *ind["vbat_sense_r"], ind["gauge_byp_c"],  # SW2 + gauge comparator
        *ind["gauge_led"], *ind["gauge_ref_r"], *ind["gauge_led_r"],   # 3x gauge LED + R
        ind["chg_r"], *ind["chg_led"],                                  # charge-status LED
        ind["usb_base_r"], ind["q_usb"], ind["usb_led_r"], *ind["usb_led"],  # USB-CONNECTED LED
    ]
    y_exp_end = shelf_fill(
        lay, footprints, exp_items, ex0, ey0, ex1 - ex0, obstacles=[hole_bbox(1)],
    )  # BOLT_XY_MM[1] == (24, 52) falls inside this region -- H2.
    assert y_exp_end <= ey1, f"experimenter-face region ran to y={y_exp_end:.1f}, region ends {ey1}"

    print(
        "region extents (y, mm): sensor->{:.1f}, detector->{:.1f}, power->{:.1f}, "
        "expface->{:.1f} (board height {:.0f})".format(
            y_sensor_end, y_detector_end, y_power_end, y_exp_end, H,
        )
    )

    board_text, n_legacy_refs = drop_stale_legacy_reference_text(b.render())
    print(
        f"dropped {n_legacy_refs} stale legacy (fp_text reference/value ...) "
        f"child(ren) -- see drop_stale_legacy_reference_text()'s own docstring"
    )
    assert n_legacy_refs >= 1, (
        "expected to find and drop at least ADXL354_LCC14's own stale (fp_text "
        "reference \"REF**\") -- if this footprint was regenerated to emit `property` "
        "instead, drop_stale_legacy_reference_text() and this assertion are now dead "
        "code and should be removed, not silently left passing on zero matches"
    )

    OUT.mkdir(parents=True, exist_ok=True)
    PCB_PATH.write_text(board_text)
    print(f"wrote {PCB_PATH} ({PCB_PATH.stat().st_size} bytes)")
    print(f"{len(b.net_codes) - 1} nets, {len(b.footprints_text)} footprints placed "
          f"(129 components + {len(hole_refs)} mounting holes)")

    self_check(b, footprints, u_sensor, hole_refs)

    # Read the file back and re-measure the one distance this whole task's coupling
    # depends on -- see module docstring and gen_mule_pcb.py's own precedent ("measures
    # the artifact rather than the arithmetic that produced it").
    placed = read_placed_pads(PCB_PATH.read_text())
    u5_pads = [pos for (ref, _pad), pos in placed.items() if ref == u_sensor]
    # This is the check that would have caught drop_stale_legacy_reference_text()'s own
    # reason for existing, directly: before that fix, read_placed_pads() -- which
    # identifies a footprint by its own (property "Reference" ...) text -- found U5's
    # instance keyed under "REF**" instead of "U5" (the stale legacy fp_text had
    # silently won out over Board.place()'s own correct property after `kicad-cli pcb
    # upgrade`), so this exact list came back empty even though all 14 pads were present
    # and correctly netted in the file. Asserting 14 here, not just truthiness, confirms
    # every pad resolved under the RIGHT name, not merely that the name resolved at all.
    assert len(u5_pads) == 14, (
        f"found {len(u5_pads)} pads under reference {u_sensor!r} in the written file "
        f"(ADXL354_LCC14 has 14) -- if this is 0, U5's silkscreen reference likely "
        f"reverted to the library's own stale placeholder; see "
        f"drop_stale_legacy_reference_text()'s own docstring"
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
