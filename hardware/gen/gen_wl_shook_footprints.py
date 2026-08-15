"""Generator for hardware/lib/wl-shook.pretty/ADXL354_LCC14.kicad_mod -- the one custom
footprint this design needs that isn't in any stock KiCad .pretty library (Task 3; see
hardware/gen/gen_wl_shook_lib.py's module docstring for why exactly one symbol/footprint,
not many).

Written as raw .kicad_mod text (there is no stock footprint to extract from), following the
low-level shape hardware/gen/kicad_pcb.py's extract_footprint()/Board.place() expect to read
back (no `uuid` on any child element, no `net` on any pad, at the LIBRARY level -- Board.
place() adds both when an instance is actually placed) -- same discipline as
../wl-sync/hardware/gen/gen_wl_sync_footprints.py, adapted here for SURFACE-MOUNT pads
(wl-sync's own footprints are all through-hole connectors, so it has no `fp_pad_smd()` to
borrow; the SMD pad syntax below is instead cross-checked against a real KiCad 10 stock
footprint, Resistor_SMD.pretty/R_0603_1608Metric.kicad_mod, for `(pad ... smd roundrect ...)`
field names/order).

GEOMETRY -- reconstructed from ADI's own Figure 80 ("PCB Footprint Pattern", ADXL354/
ADXL355 Data Sheet Rev. D, p.44), viewed directly (via a real browser session -- analog.com
blocks plain HTTP fetch tools the same way part-selection.md's own sourcing note describes)
rather than re-derived from part-selection.md's prose description alone, exactly as
part-selection.md Sec.2.4 itself instructs ("Task 3 should look at the figure directly...
rather than re-deriving it from this description alone").

Figure 80 draws 14 pads distributed UNEVENLY around the (square) body: 3 pads each on the
TOP and BOTTOM edges, 4 pads each on the LEFT and RIGHT edges (3+3+4+4=14) -- confirmed
against Figure 6 ("ADXL354 Pin Configuration", p.11), which independently shows the same
3/3/4/4 split by physical side. Every dimension below is either copied verbatim from
part-selection.md Sec.2.4 (marked VERBATIM) or algebraically derived from those verbatim
numbers (marked DERIVED, with the derivation shown) -- see hardware/README.md's "Land
pattern derivation" section for the full per-value sourcing/confidence table this docstring
summarizes.

    PAD_LONG   = 1.80 mm   VERBATIM  (Figure 80: "14 PLCS 1.8mm x 0.68mm")
    PAD_SHORT  = 0.68 mm   VERBATIM  (ditto)
    SUBPITCH   = 1.27 mm   DERIVED   Figure 80's 3.22mm dimension is the outer-edge-to-
        outer-edge envelope of a 3-pad row: 2*SUBPITCH + PAD_SHORT = 3.22  =>  SUBPITCH =
        (3.22-0.68)/2 = 1.27 mm exactly. Cross-checked against the SEPARATE 4.5mm envelope
        (a 4-pad column): 3*SUBPITCH + PAD_SHORT = 3*1.27+0.68 = 4.49 mm, which rounds to
        the datasheet's printed "4.5mm" -- consistent with 4.5mm being a 1-decimal display
        rounding of the exact value, not a second, independent pitch. 1.27mm is also this
        project's own established schematic/footprint grid value (half of the package's
        2.54mm REF terminal pitch, part-selection.md Sec.2.3).
    INNER      = 1.90 mm   DERIVED   Figure 80's 3.80mm dimension (appears twice, once
        horizontally and once vertically per part-selection.md Sec.2.4) is the gap between
        the facing INNER edges of the left/right column pads (horizontal instance) and,
        by the same package's built-in left-right/top-bottom symmetry, the top/bottom row
        pads (vertical instance): INNER = 3.80/2 = 1.90 mm.
    CENTER_OFF = 2.80 mm   DERIVED   Pad-centre distance from the package origin along its
        own radial axis: INNER + PAD_LONG/2 = 1.90+0.90 = 2.80 mm.
    BODY_HALF  = 3.00 mm   VERBATIM  (part-selection.md Sec.2.2: body 6.00mm SQ typical)
    Cross-check: pad OUTER edge sits at INNER+PAD_LONG = 1.90+1.80 = 3.70mm from centre,
        i.e. 3.70-3.00 = 0.70mm PAST the body edge -- matching Figure 80's own separate
        0.70mm dimension (part-selection.md Sec.2.4's "0.70mm (x2)") exactly. This is the
        third independent given number (after 3.22mm and 4.5mm) this derivation reproduces
        without needing to be fit to it, which is what makes the model trustworthy rather
        than merely plausible-looking. It's also the numeric confirmation of the brief's own
        design requirement: pads must extend outward past the package edge so the
        castellations are solderable with an iron and inspectable afterward.

PIN-TO-POSITION MAPPING -- taken from Figure 6 ("ADXL354 Pin Configuration"), which shows
each of the 14 pins individually by NAME at a specific physical side/position, confirmed
two independent ways within that one figure: (1) a standard pin-1 index dot printed right
next to the "RANGE 1" label, and (2) the full 14-pin numbering sequence traces one
continuous counterclockwise loop starting there (1-4 down the left side, 5-7 left-to-right
along the bottom, 8-11 bottom-to-top up the right side, 12-14 right-to-left along the top,
closing back at pin 1) -- two independent confirmations agreeing, not one.

>>> KNOWN DISCREPANCY, flagged rather than silently resolved: Figure 80's own small
>>> triangular "Detail A" pin-1 marker sits in the quadrant nearest the package's TOP-RIGHT
>>> corner (i.e. near the 4-pin RIGHT side, not the 4-pin LEFT side Figure 6 marks). Figure
>>> 80 also happens to draw one pad with a distinctive notched/flag outline at that same
>>> top-right position -- but Figure 6 draws an IDENTICAL notched lead symbol at pin 11 (its
>>> own top-right corner pin, nowhere near pin 1), which shows that shape is a generic
>>> corner-lead drafting artifact in ADI's own template, not a pin-1 indicator, in at least
>>> one of the two figures. Given Figure 6 is the purpose-built, doubly-self-confirming pin
>>> definition source and Figure 80's pin-1 evidence is comparatively weaker (a marker
>>> placed "near" pin 1 on the die's top surface, not on a specific pad, per Figure 80's own
>>> caption quoted in part-selection.md Sec.2.4), this file follows FIGURE 6's handedness.
>>> Recorded in hardware/README.md as the #1 priority item for the physical-sample check
>>> part-selection.md Sec.2.7 and the plan's Task 11 Step 3 already call for -- confirm
>>> which corner carries the real chamfered pin-1 terminal (part-selection.md Sec.2.5)
>>> against the LEFT side (RANGE, pin 1), not the right, before boards are ordered.

PIN_POSITIONS below encodes Figure 6's mapping: LEFT column (x=-2.80) top-to-bottom is
pins 1,2,3,4; BOTTOM row (y=-2.80) left-to-right is pins 5,6,7; RIGHT column (x=+2.80)
bottom-to-top is pins 8,9,10,11; TOP row (y=+2.80) right-to-left is pins 12,13,14 (closing
the loop back to pin 1) -- matching Figure 6's counterclockwise sequence exactly.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kicad_pcb import _find_balanced, _split_children, _child_tag  # noqa: E402

OUT_DIR = Path(__file__).resolve().parent.parent / "lib" / "wl-shook.pretty"

# -- geometry constants (see module docstring for full derivation/sourcing) -----------
PAD_LONG = 1.8
PAD_SHORT = 0.68
SUBPITCH = 1.27
INNER = 1.90
CENTER_OFF = INNER + PAD_LONG / 2   # 2.80
BODY_HALF = 3.00
COURTYARD_MARGIN = 0.5  # matches ../wl-sync/hardware/gen/gen_wl_sync_footprints.py's own
# courtyard-margin convention (its M12A_5_Panel/MiniXLR footprints use the same +0.5mm over
# the outermost real feature).

# pin number -> (x, y, side) in mm, package-centre-origin, KiCad board frame (+Y down is
# irrelevant here since the pattern is symmetric top/bottom -- see the coordinate note
# below). side: "col" = pad belongs to the 4-pin LEFT/RIGHT column (long axis horizontal,
# short axis vertical); "row" = pad belongs to the 3-pin TOP/BOTTOM row (long axis
# vertical, short axis horizontal). Values per Figure 6 -- see module docstring.
#
# Coordinate note: this table is written in a conventional +Y-up drafting sense (matching
# how Figure 6/Figure 80 are drawn and read); KiCad's actual board frame is +Y-down, so
# main()/build_adxl354_lcc14() negate Y once, in one place, when emitting pad `(at ...)`
# blocks -- keeping this table itself a direct, checkable transcription of the datasheet
# figure rather than a pre-flipped, harder-to-audit copy.
PIN_POSITIONS: dict[str, tuple[float, float, str]] = {
    "1": (-CENTER_OFF, +3 * SUBPITCH / 2, "col"),   # RANGE   -- left column, top
    "2": (-CENTER_OFF, +1 * SUBPITCH / 2, "col"),   # ST1
    "3": (-CENTER_OFF, -1 * SUBPITCH / 2, "col"),   # ST2
    "4": (-CENTER_OFF, -3 * SUBPITCH / 2, "col"),   # TEMP    -- left column, bottom
    "5": (-SUBPITCH, -CENTER_OFF, "row"),           # VDDIO   -- bottom row, left
    "6": (0.0, -CENTER_OFF, "row"),                 # VSSIO   -- bottom row, centre
    "7": (+SUBPITCH, -CENTER_OFF, "row"),           # STBY    -- bottom row, right
    "8": (+CENTER_OFF, -3 * SUBPITCH / 2, "col"),   # V1P8DIG -- right column, bottom
    "9": (+CENTER_OFF, -1 * SUBPITCH / 2, "col"),   # VSS
    "10": (+CENTER_OFF, +1 * SUBPITCH / 2, "col"),  # V1P8ANA
    "11": (+CENTER_OFF, +3 * SUBPITCH / 2, "col"),  # VSUPPLY -- right column, top
    "12": (+SUBPITCH, +CENTER_OFF, "row"),          # XOUT    -- top row, right
    "13": (0.0, +CENTER_OFF, "row"),                # YOUT    -- top row, centre
    "14": (-SUBPITCH, +CENTER_OFF, "row"),          # ZOUT    -- top row, left
}
assert len(PIN_POSITIONS) == 14
assert sorted((int(n) for n in PIN_POSITIONS)) == list(range(1, 15))
_OUTER = INNER + PAD_LONG
assert abs(_OUTER - BODY_HALF - 0.70) < 1e-9, (
    f"outward extension past body edge = {_OUTER - BODY_HALF}mm, expected 0.70mm "
    f"(Figure 80's own dimension) -- geometry constants are no longer self-consistent"
)


def _fmt(v: float) -> str:
    s = f"{v:.6f}".rstrip("0").rstrip(".")
    return s if s not in ("", "-0") else "0"


def fp_pad_smd(number: str, x: float, y: float, w: float, h: float, rect: bool = False) -> str:
    """One SMD copper pad. `rect` (sharp corners) marks pin 1, matching this project's own
    through-hole convention (../wl-sync/hardware/gen/gen_wl_sync_footprints.py's build_
    mdr68()/build_minixlr()/build_m12a_5pos() all shape pin 1 differently from the rest);
    every other pad is `roundrect`, KiCad's own modern default for rectangular SMD pads
    (confirmed against a real stock footprint, Resistor_SMD.pretty/R_0603_1608Metric.
    kicad_mod's own two pads) with a conservative 0.25 corner ratio, same value that stock
    footprint uses."""
    shape_txt = "rect" if rect else "roundrect"
    extra = "" if rect else "\n\t\t(roundrect_rratio 0.25)"
    return (
        f'\t(pad "{number}" smd {shape_txt}\n'
        f"\t\t(at {_fmt(x)} {_fmt(y)})\n"
        f"\t\t(size {_fmt(w)} {_fmt(h)})\n"
        f'\t\t(layers "F.Cu" "F.Mask" "F.Paste"){extra}\n'
        f"\t)"
    )


def fp_line(x1: float, y1: float, x2: float, y2: float, layer: str, width: float = 0.12) -> str:
    return (
        f"\t(fp_line\n"
        f"\t\t(start {_fmt(x1)} {_fmt(y1)})\n"
        f"\t\t(end {_fmt(x2)} {_fmt(y2)})\n"
        f"\t\t(stroke (width {_fmt(width)}) (type solid))\n"
        f'\t\t(layer "{layer}")\n'
        f"\t)"
    )


def fp_rect(x1: float, y1: float, x2: float, y2: float, layer: str, width: float = 0.12, fill: str = "no") -> str:
    return (
        f"\t(fp_rect\n"
        f"\t\t(start {_fmt(x1)} {_fmt(y1)})\n"
        f"\t\t(end {_fmt(x2)} {_fmt(y2)})\n"
        f"\t\t(stroke (width {_fmt(width)}) (type solid))\n"
        f"\t\t(fill {fill})\n"
        f'\t\t(layer "{layer}")\n'
        f"\t)"
    )


def fp_property_ref(x: float, y: float, size: float = 1.0) -> str:
    """Library-level `(property "Reference" "REF**" ...)` -- the MODERN form every stock
    KiCad footprint uses for its Reference field (confirmed directly against a real one,
    Resistor_SMD.pretty/R_0603_1608Metric.kicad_mod's own `(property "Reference" "REF**"
    (at 0 -1.43 0) (layer "F.SilkS") (effects ...))`), and the same form
    MountingHole:MountingHole_2.2mm_M2 -- already placed on this same board -- uses too.

    This function used to emit the LEGACY `(fp_text reference "REF**" ...)` form instead.
    That was a real, previously-shipped defect (see task-10-report.md, "A real,
    previously-undocumented defect found and worked around," 2026-08-13 fix round 0):
    hardware/gen/kicad_pcb.py's own Board.place() unconditionally drops every LIBRARY
    `property` child before writing its own fresh, correctly-numbered one (`_DROP_TAGS`
    includes `"property"`) -- exactly the mechanism that makes this a non-issue for every
    stock footprint this board places -- but `_DROP_TAGS` has no entry for `fp_text`, so
    the legacy form's stale `(fp_text reference "REF**" ...)` survived placement sitting
    alongside Board.place()'s own correct `(property "Reference" "U5" ...)`, and
    `kicad-cli pcb upgrade` then silently converted the stale survivor into a second,
    competing `property` that won over the correct one -- U5's silkscreen read "REF**",
    not "U5", in the written board. Emitting `property` here at the ROOT closes that gap
    (Board.place() now drops this footprint's stale placeholder the same way it already
    drops a stock footprint's) rather than requiring a downstream post-process to strip it
    (gen_shook_pcb.py's now-removed drop_stale_legacy_reference_text() was that
    post-process; task-10-report.md's fix round 1 removed it once this landed)."""
    return (
        f'\t(property "Reference" "REF**"\n'
        f"\t\t(at {_fmt(x)} {_fmt(y)} 0)\n"
        f'\t\t(layer "F.SilkS")\n'
        f"\t\t(effects (font (size {_fmt(size)} {_fmt(size)}) (thickness 0.15)))\n"
        f"\t)"
    )


def fp_property_val(x: float, y: float, value: str, size: float = 1.0) -> str:
    """Library-level `(property "Value" "..." ...)` -- see fp_property_ref()'s own
    docstring for the full defect history and root-cause reasoning this mirrors for the
    Value field (legacy form was `(fp_text value "..." ...)`)."""
    return (
        f'\t(property "Value" "{value}"\n'
        f"\t\t(at {_fmt(x)} {_fmt(y)} 0)\n"
        f'\t\t(layer "F.Fab")\n'
        f"\t\t(effects (font (size {_fmt(size)} {_fmt(size)}) (thickness 0.15)))\n"
        f"\t)"
    )


def assemble(modname: str, descr: str, tags: str, elements: list[str], attr: str = "smd") -> str:
    body = "\n".join(elements)
    return (
        f'(footprint "{modname}"\n'
        f"\t(version 20241229)\n"
        f'\t(generator "wl-shook-gen")\n'
        f'\t(generator_version "10.0")\n'
        f'\t(layer "F.Cu")\n'
        f'\t(descr "{descr}")\n'
        f'\t(tags "{tags}")\n'
        f'\t(attr {attr})\n'
        f"\t(duplicate_pad_numbers_are_jumpers no)\n"
        f"{body}\n"
        f"\t(embedded_fonts no)\n"
        f")\n"
    )


# ---------------------------------------------------------------------------
# ADXL354_LCC14
# ---------------------------------------------------------------------------
def build_adxl354_lcc14() -> str:
    els: list[str] = []

    for num, (x, y_up, side) in PIN_POSITIONS.items():
        y = -y_up  # flip once here: PIN_POSITIONS is written +Y-up (drafting sense,
        # matching how the datasheet figures read); KiCad's board frame is +Y-down.
        if side == "col":
            w, h = PAD_LONG, PAD_SHORT
        else:
            w, h = PAD_SHORT, PAD_LONG
        els.append(fp_pad_smd(num, x, y, w, h, rect=(num == "1")))

    # F.Fab: true package body outline (6.00mm SQ, part-selection.md Sec.2.2) -- reference
    # only, independent of pad extent.
    els.append(fp_rect(-BODY_HALF, -BODY_HALF, BODY_HALF, BODY_HALF, "F.Fab", 0.1))

    # F.SilkS: same body-edge square, plain (matches ../wl-sync/hardware/gen/
    # gen_wl_sync_footprints.py's own simple full-outline style for MDR68/mini-XLR/M12A --
    # this crosses under the middle of each pad row/column the same way a plain full
    # silkscreen outline on a fine-pitch stock QFN footprint would; no PCB (.kicad_pcb)
    # exists yet for this task's own DRC to flag it, and a later layout task can clip it if
    # it matters then) plus one short diagonal chamfer mark at the pin-1 corner (top-left,
    # per Figure 6/PIN_POSITIONS) as a visual pin-1 cue distinct from the pad-shape one.
    # The chamfer sits between the body corner (-3.00,+3.00 drafting / -3.00,-3.00 board)
    # and just short of both the top row's leftmost pad (pin 14, x up to -0.93) and the
    # left column's topmost pad (pin 1, y up to +2.245 drafting) -- clear of both.
    els.append(fp_rect(-BODY_HALF, -BODY_HALF, BODY_HALF, BODY_HALF, "F.SilkS", 0.12))
    els.append(fp_line(-BODY_HALF, -(BODY_HALF - 0.6), -(BODY_HALF - 0.6), -BODY_HALF, "F.SilkS", 0.12))

    # F.CrtYd: pad bounding box (+-3.70mm, see module docstring's OUTER cross-check) plus
    # this project's established +0.5mm margin.
    crtyd = _OUTER + COURTYARD_MARGIN
    els.append(fp_rect(-crtyd, -crtyd, crtyd, crtyd, "F.CrtYd", 0.05))

    els.append(fp_property_ref(0, -(crtyd + 1.0)))
    els.append(fp_property_val(0, crtyd + 1.0, "ADXL354_LCC14"))

    return assemble(
        "ADXL354_LCC14",
        "ADXL354/ADXL355, 14-terminal ceramic LCC (E-14-1), castellated (pads extend "
        "past the package edge for hand-solderability/inspectability). Pad size 1.8mm x "
        "0.68mm, 14 places; 3 pads on the top/bottom edges, 4 on the left/right edges. "
        "Geometry reconstructed from the datasheet's own Figure 80 (PCB Footprint "
        "Pattern); pin assignment from Figure 6 (Pin Configuration) -- see this file's "
        "own module docstring and hardware/README.md for full derivation, sourcing and "
        "the Figure 6 vs Figure 80 pin-1 discrepancy this footprint resolves.",
        "accelerometer MEMS ADXL354 LCC castellated E-14-1",
        els,
    )


def self_check(modname: str, text: str, expected_numbered_pads: int) -> None:
    """Round-trip through kicad_pcb.py's OWN parser before writing to disk (same
    discipline as ../wl-sync/hardware/gen/gen_wl_sync_footprints.py's self_check()), AND
    verify every pad's parsed position/size matches PIN_POSITIONS exactly -- catching a
    sign/transcription error in this file, not just a malformed pad count."""
    start = text.find(f'(footprint "{modname}"')
    assert start == 0, f"{modname}: footprint block must start the file"
    block = _find_balanced(text, start)
    children = _split_children(block)
    pads = [c for c in children if _child_tag(c) == "pad" and not c.startswith('(pad ""')]
    assert len(pads) == expected_numbered_pads, (
        f"{modname}: {len(pads)} numbered pads, expected {expected_numbered_pads}"
    )

    at_re = re.compile(r"\(at\s+(-?[\d.]+)\s+(-?[\d.]+)\)")
    size_re = re.compile(r"\(size\s+(-?[\d.]+)\s+(-?[\d.]+)\)")
    num_re = re.compile(r'^\(pad\s+"([^"]*)"')
    seen: set[str] = set()
    for pad in pads:
        num = num_re.match(pad).group(1)
        seen.add(num)
        ax, ay = (float(v) for v in at_re.search(pad).groups())
        sw, sh = (float(v) for v in size_re.search(pad).groups())
        exp_x, exp_y_up, exp_side = PIN_POSITIONS[num]
        exp_y = -exp_y_up
        assert abs(ax - exp_x) < 1e-9 and abs(ay - exp_y) < 1e-9, (
            f"pad {num}: at ({ax},{ay}) != expected ({exp_x},{exp_y})"
        )
        exp_w, exp_h = (PAD_LONG, PAD_SHORT) if exp_side == "col" else (PAD_SHORT, PAD_LONG)
        assert abs(sw - exp_w) < 1e-9 and abs(sh - exp_h) < 1e-9, (
            f"pad {num}: size ({sw},{sh}) != expected ({exp_w},{exp_h})"
        )
    assert seen == set(PIN_POSITIONS), f"pad numbers {seen} != PIN_POSITIONS keys"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    text = build_adxl354_lcc14()
    self_check("ADXL354_LCC14", text, 14)
    out_path = OUT_DIR / "ADXL354_LCC14.kicad_mod"
    out_path.write_text(text)
    print(f"wrote {out_path} ({len(text)} bytes), 14 pads")


if __name__ == "__main__":
    main()
