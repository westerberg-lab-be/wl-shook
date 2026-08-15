# wl-shook hardware

KiCad sources and generators for the wl-shook board: a battery-powered, chair-mounted box that
measures total motion energy and emits it as one analog voltage on a BNC.

Full design rationale — the signal chain, the combiner mathematics, the power and isolation
scheme, and the calibration procedure — lives in
[`docs/superpowers/specs/2026-08-13-wl-shook-design.md`](../docs/superpowers/specs/2026-08-13-wl-shook-design.md).
The implementation plan (task breakdown, net naming convention, file layout) is at
[`docs/superpowers/plans/2026-08-13-wl-shook.md`](../docs/superpowers/plans/2026-08-13-wl-shook.md).
This document states electrical facts and tooling instructions only, and links to the spec
rather than restating its reasoning.

## Layout

- **`hardware/gen/`** — Python generators emitting `.kicad_sch`/`.kicad_pcb` files. Holds the
  vendored framework (`kicad_sch.py`, `kicad_pcb.py`) plus, as of Task 3, `gen_wl_shook_lib.py`
  (the `ADXL354` symbol), `gen_wl_shook_footprints.py` (the `ADXL354_LCC14` footprint) and
  `gen_shook.py` (the root sheet). Each child sheet's own generator (`gen_shook_<sheet>.py` —
  see the plan) belongs to that sheet's own task (4-7) and doesn't exist yet, nor does
  `gen_shook_pcb.py` (a later layout task).
- **`hardware/lib/`** — this project's own symbols and footprints for parts KiCad doesn't ship:
  `wl-shook.kicad_sym` (one symbol, `ADXL354`) and `wl-shook.pretty/` (one footprint,
  `ADXL354_LCC14`), both created by Task 3 — see "Custom symbol and footprint" below for the
  sourcing/derivation record.
- **`hardware/shook/`** — the KiCad project. Holds `sym-lib-table`, `fp-lib-table`,
  `shook.kicad_pro` and `shook.kicad_sch` (Task 3's root sheet: four hierarchical sheet symbols
  — `power`, `frontend`, `detector`, `indicators` — each referencing a `sheets/<name>.kicad_sch`
  child that doesn't exist yet). `sheets/*.kicad_sch` (Tasks 4-7), `shook.kicad_pcb` and `fab/`
  (later layout tasks) don't exist yet.

As of Task 3, `hardware/shook/shook.kicad_sch` is a real, ERC-clean schematic, but it places no
components — it's purely the four-sheet hierarchy every later hardware task hangs its own
circuit off of.

## Toolchain

- **KiCad 10.0.5 or later.** `kicad-cli version` prints the installed version.
- **`kicad-cli` on `PATH`.** On macOS this is a symlink to
  `/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli`.
- **`hardware/sym-lib-table`** — a project-scoped symbol library table registering the stock
  KiCad libraries this design draws parts from: `Device`, `Amplifier_Operational`, `Connector`,
  `Connector_Generic`, `Sensor_Motion`, `Diode`, `Switch`, `Regulator_Linear`, `power`. Extend
  it, don't replace it, if a later sheet needs a stock library not yet listed.
- **`hardware/shook/sym-lib-table`** — the same nine libraries, plus a `wl-shook` entry (`uri`
  relative to `${KIPRJMOD}`, pointing back up to `hardware/lib/wl-shook.kicad_sym`) for this
  project's own custom symbols, drawn by Task 3.
- **`hardware/shook/fp-lib-table`** — the footprint-side equivalent: `Resistor_SMD`,
  `Capacitor_SMD`, `Diode_SMD`, `Package_SO` (SOIC/TSSOP, the finest pitch the BOM allows),
  `Package_TO_SOT_SMD` (regulators and the precision reference), `Connector_Coaxial` (the BNC
  output), `Connector_USB` (the USB-C charge port), plus a `wl-shook` entry for this project's
  own footprints (the ADXL354C's castellated LCC, at minimum). Extend it the same way, as later
  sheets place parts in package families not yet listed here.
- **`hardware/lib/wl-shook.kicad_sym`** and **`hardware/lib/wl-shook.pretty/`** — this project's
  own symbols and footprints for parts KiCad doesn't ship. Task 3 created both, starting from
  nothing rather than a stub: one symbol (`ADXL354`, 14 pins) and one footprint
  (`ADXL354_LCC14`, 14 castellated-LCC land-pattern pads) — see "Custom symbol and footprint"
  below.
- **`hardware/gen/kicad_sch.py`** and **`kicad_pcb.py`** — a reusable Python framework for
  generating KiCad files programmatically, vendored from `wl-sync` (see "Gotchas" below).
  `kicad_sch.py` exposes `Sch` and `extract_symbol()`: pull a symbol's definition out of a stock
  KiCad library, place instances on a grid, and attach a global label at each pin's connection
  point so connectivity is by label name rather than wire geometry. `kicad_pcb.py` exposes
  `Board` and `extract_footprint()`, the same idea applied to layout: pull a footprint out of a
  stock `.pretty` library, place instances at floorplan coordinates, and assign each pad's net
  from an exported netlist. Neither file has a `__main__` entry point — they are a library later
  generators import, not something that emits a file on its own. Every later schematic-capture
  and layout task imports one or both directly rather than re-deriving the technique.

## Custom symbol and footprint: ADXL354 / ADXL354_LCC14

One symbol (`ADXL354`, `hardware/gen/gen_wl_shook_lib.py`) and one footprint
(`ADXL354_LCC14`, `hardware/gen/gen_wl_shook_footprints.py`), both in `hardware/lib/wl-shook.*`.
**`hardware/part-selection.md` §2 is the authoritative source for every ADXL354 body/pin
dimension** — package identity, body size, terminal count/pitch/width, the full 14-pin name
table, and Figure 80's raw pad size/envelope numbers — and is not duplicated here. This section
records only what part-selection.md doesn't already cover: the land-pattern geometry Task 3
derived from those raw numbers, and a pin-orientation discrepancy found while doing so.

### Land pattern derivation (new — not in part-selection.md)

part-selection.md §2.4 gives Figure 80's numbers verbatim (pad size 1.8×0.68mm; envelope/gap
dimensions 3.22mm, 0.70mm ×2, 3.80mm ×2, 4.5mm) but explicitly defers the exact pad layout to
Task 3: *"Task 3 should look at the figure directly... rather than re-deriving it from this
description alone."* Task 3 did that — viewed Figure 80 (PCB Footprint Pattern, p.44) and
Figure 6 (Pin Configuration, p.11) directly from the datasheet PDF via a real browser session
(`analog.com` blocks plain HTTP fetch tools the same way part-selection.md's own retrieval note
describes; the PDF was fetched from inside an actual Chrome tab instead, matching how
part-selection.md itself was sourced) — and derived the full 14-pad layout from there: **3 pads
each on the top/bottom edges, 4 pads each on the left/right edges**, matching Figure 6's own
by-side pin count exactly (RANGE/ST1/ST2/TEMP on one 4-pin side, VDDIO/VSSIO/STBY on one 3-pin
side, V1P8DIG/VSS/V1P8ANA/VSUPPLY on the other 4-pin side, XOUT/YOUT/ZOUT on the other 3-pin
side).

| Value | Formula | Result | Cross-check |
|---|---|---|---|
| `SUBPITCH` — adjacent same-side pad pitch | (3.22mm row envelope − 0.68mm pad width) / 2 | 1.27mm exactly | 3×1.27+0.68 = 4.49mm, rounds to the datasheet's printed 4.5mm column envelope |
| `INNER` — pad inner-edge distance from package centre | 3.80mm inner-gap ÷ 2 | 1.90mm | — |
| `CENTER_OFF` — pad-centre distance from centre, along its radial axis | `INNER` + 1.8mm/2 | 2.80mm | — |
| Outward extension past the 6.00mm body edge | (`INNER`+1.8mm) − 3.00mm body half-width | 0.70mm | **Matches Figure 80's own separate 0.70mm dimension exactly** |

**Confidence: High.** Three independent numbers printed on the same figure (3.22mm, 4.5mm,
0.70mm) are all reproduced exactly, or to the datasheet's own 1-decimal rounding, by one
consistent `SUBPITCH`/`INNER` pair — that's what makes this a derivation rather than a fit to
one number with the others left unchecked. Full working (with pixel/figure cross-references) is
in `gen_wl_shook_footprints.py`'s own module docstring; `PIN_POSITIONS` in that file is the
resulting pin-number-to-physical-position table, checked by that generator's own `self_check()`
against every placed pad's parsed position before the file is written.

### Pin 1 orientation: a discrepancy between Figure 6 and Figure 80, and how it was resolved

Figure 6 ("ADXL354 Pin Configuration") marks pin 1 (`RANGE`) at the corner adjacent to the 4-pin
**left** side, confirmed two independent ways within that one figure: a standard pin-1 index
dot printed next to the "RANGE 1" label, and the full 14-pin numbering sequence tracing one
continuous counterclockwise loop starting there. Figure 80 ("PCB Footprint Pattern")'s own small
triangular "Detail A" pin-1 marker instead sits in the quadrant nearest the package's **top-right**
corner — the opposite (4-pin right) side.

Figure 80 also draws one pad with a distinctive notched/flag outline at that same top-right
position, which first looked like it might BE the pin-1 marker's target pad — but Figure 6 draws
an identical notched lead symbol at its OWN top-right corner pin (pin 11, `VSUPPLY`, nowhere near
pin 1), which shows that shape is a generic corner-lead drafting artifact in ADI's own package
template, not a pin-1 indicator, in at least one of the two figures.

**Resolution: this footprint follows Figure 6's handedness** (pin 1 = `RANGE`, on the side with
`ST1`/`ST2`/`TEMP`) — Figure 6 is the purpose-built, doubly-self-confirming pin-definition
figure, while Figure 80's pin-1 evidence is comparatively weaker (a marker placed "near" pin 1 on
the die's top surface per its own caption, not literally on a specific pad) and coincides with a
shape that Figure 6 shows is unrelated to pin 1 elsewhere in the same drawing style.

This is a reasoned choice, not a certainty — and the space of explanations is wider than "one of
the two figures is simply wrong." The ordinary **top-view-vs-bottom-view mirroring convention**
common to leadless-package datasheets could equally explain the disagreement: Figure 80 may
simply be drawn from the opposite side of the part, in which case both figures are individually
correct and only the viewing convention differs, not the physical part. Nothing found while
researching this ruled that possibility out, and the resolution taken here doesn't depend on
ruling it out — either explanation is settled by physical inspection, not by further reading of
the PDF, so Figure 6 is what's implemented now (the more authoritative source available without
a physical sample), with the check deferred to the priority list below. Flagged here, in
`gen_wl_shook_footprints.py`'s module docstring, and in the physical-sample check priority below
specifically because a wrong choice here is a topology error (every pin silently rotated to the
wrong physical position) of exactly the kind this project's tooling (`kicad_sch.py`'s own module
docstring) is built to avoid — and a footprint error here is not caught until boards are
assembled.

### Physical-sample check priority (Task 11 Step 3 / part-selection.md §2.7)

part-selection.md §2.7 already lists terminal count/pitch/castellation-visibility as the
cheapest, most decisive physical-sample check. Task 3 adds one item **ahead of** that list,
because it's a topological risk rather than a dimensional one:

1. **Pin 1 corner (new, highest priority).** Confirm the real ADXL354C's chamfered/notched
   pin-1 terminal (part-selection.md §2.5's "0.30 SQ (PIN 1 INDEX)") sits on the side carrying
   `RANGE`/`ST1`/`ST2`/`TEMP` (this footprint's pins 1-4), not the side carrying
   `V1P8DIG`/`VSS`/`V1P8ANA`/`VSUPPLY`. If it's the other side, `PIN_POSITIONS` in
   `gen_wl_shook_footprints.py` needs a genuine left-right mirror: **negate `x` on all 14
   entries** — `"col"` pins (1-4, 8-11) *and* `"row"` pins (5-7, 12-14) alike.

   **Flipping only the `"col"` entries is wrong, and it's important to say why so this
   mistake isn't re-derived later**: `"col"`/`"row"` in that table is a pad-*orientation* tag
   (which axis a pad's long side lies along, purely for sizing its `(w, h)`) — it has nothing
   to do with which pins move under a mirror. *Every* pin's `x` must flip together, because a
   left-right mirror acts on the whole package, not on a subset selected by an unrelated
   internal label. Flipping `"col"` only leaves the six `"row"` pads (5, 6, 7, 12, 13, 14)
   sitting where they were, which breaks physical adjacency between consecutive pin numbers at
   all four corners: measured directly from `PIN_POSITIONS`, every real corner transition (as
   drawn, and under a genuine full mirror) is 1.7725mm, but a `"col"`-only flip opens pin 4 to
   pin 5 (and 7→8, 11→12, 14→1) out to 4.1672mm — not a valid layout for any
   perimeter-numbered LCC, since pin numbers on a real part always run sequentially around the
   physical edge.

   **Nothing in this repo's automated checks would catch a botched mirror**: `self_check()`
   only verifies the footprint against its own (possibly wrong) `PIN_POSITIONS` table, and
   neither `kicad-cli sch erc` nor `pcb drc` ever compares a footprint against the datasheet.
   After regenerating following any mirror, re-verify by eye against Figure 6/Figure 80 (a 1:1
   print or an on-screen side-by-side) before trusting it — don't rely on the generator's own
   internal consistency check to catch a geometrically wrong mirror, because it can't. See "Pin
   1 orientation" above for exactly which discrepancy this resolves.
2. Terminal count, pitch, castellation visibility (part-selection.md §2.7, unchanged, still
   open).

## Gotchas found the hard way

These cost real debugging time to find (here, or in `wl-sync`, where a fix is one `cd` away from
mattering here too). Recorded so later tasks don't rediscover them.

- **The vendored generators are copied, not imported, and that's a deliberate trade — it costs
  drift.** `wl-sync`'s generators (`hardware/gen/kicad_sch.py`, `kicad_pcb.py`) live under its
  own `hardware/gen/`, not inside its installable `wl_sync` package, so there is nothing to
  depend on without restructuring that repo. Vendored from `wl-sync @ 5d9c16a` instead (header
  comment at the top of both files, above the module docstring) — copying is the cheaper trade,
  but it means a fix made in one copy does not reach the other on its own. The mitigation is
  recording the source commit and diffing on purpose:
  ```bash
  diff hardware/gen/kicad_sch.py ../wl-sync/hardware/gen/kicad_sch.py
  diff hardware/gen/kicad_pcb.py ../wl-sync/hardware/gen/kicad_pcb.py
  ```
  A fix found in either copy belongs upstream in `wl-sync` first, back-ported here second — not
  the other way around, or the two copies diverge on which one is correct.
- **A project's `sym-lib-table` (and `fp-lib-table`) must sit next to its `.kicad_pro`, not just
  anywhere upstream.** KiCad does not search parent directories for either table. `wl-sync`
  confirmed this empirically (identical schematic, identical stock symbol, ERC clean one
  directory level and not the next — see its own README) after losing real time to it; applied
  here pre-emptively rather than rediscovered. `hardware/sym-lib-table` alone would satisfy a
  project whose `.kicad_pro` lived directly in `hardware/`, but `hardware/shook/shook.kicad_pro`
  (Task 3) needs its own copy in `hardware/shook/` — hence `hardware/shook/sym-lib-table` and
  `hardware/shook/fp-lib-table` both exist already, ready for that file to land beside them,
  rather than being added after an ERC run comes back with every stock symbol unresolved.

## Electrical facts (output contract)

The settled interface every later hardware task designs to. Derivation, the combiner
mathematics, and the calibration procedure are in spec §3, §4 and §8 — not restated here.

| Property | Value |
|---|---|
| Connector | BNC, single-ended, shield is signal return |
| Full-scale output | 5.000 V |
| Resting output (pedestal) | 0.250 V |
| Full-scale acceleration `FS` | 1.0 g vector RMS default; 0.25 g by internal jumper |
| Averaging time constant | 200 ms default; 50 ms / 1 s by internal solder-selectable bank |
| High-pass corner | 2 Hz, 2nd order, solder-selectable |
| Output bandwidth | ~10 Hz, 2-pole |
| Output impedance | 100 Ω series, protected |
| Polarity | Non-inverted |
| Grounding | Floating — battery only, no supply drawn from the rig |

## Regenerating

```bash
# Custom symbol, custom footprint, root sheet (in this order -- gen_shook.py doesn't depend on
# the other two, but this is the order the plan's Task 3 brief specifies)
python3 hardware/gen/gen_wl_shook_lib.py
python3 hardware/gen/gen_wl_shook_footprints.py
python3 hardware/gen/gen_shook.py

# Bring the generated schematic to the current file format, then check it
kicad-cli sch upgrade hardware/shook/shook.kicad_sch
kicad-cli sch erc --exit-code-violations -o hardware/shook/erc.rpt hardware/shook/shook.kicad_sch
```

Each `gen_*.py` above is deterministic and idempotent (safe to re-run after any edit to the
generator itself) but is NOT idempotent across a `kicad-cli sch upgrade` in between: upgrade
rewrites the file in place (bumping its version string, reformatting some whitespace, and
re-ordering sibling `(sheet ...)` blocks arbitrarily) — re-running `gen_shook.py` after upgrading
overwrites that rewrite with fresh generator output again, which is fine, just not a no-op diff.

Each child sheet's own task (4-7) adds its own `gen_shook_<sheet>.py` alongside these three, and
its own `sheets/<name>.kicad_sch` output; ERC treats a `(sheet ...)` referencing a not-yet-created
child file as empty (zero violations), so this sequence stays green as later tasks land one sheet
at a time. Once a board exists, the remaining standard `kicad-cli` invocations are:

```bash
# Design rules check
kicad-cli pcb drc --exit-code-violations -o hardware/shook/drc.rpt hardware/shook/shook.kicad_pcb

# Gerbers and drill files
kicad-cli pcb export gerbers -o hardware/shook/fab/ hardware/shook/shook.kicad_pcb
kicad-cli pcb export drill -o hardware/shook/fab/ hardware/shook/shook.kicad_pcb

# Bill of materials -- NOT the bare `kicad-cli sch export bom -o ... schook.kicad_sch` form.
# Task 9 found two real defects in that naive command: (1) it emits no Tolerance column at
# all, even though every fixed resistor and film capacitor on this board carries a real,
# structured Tolerance property (see gen_shook_*.py's own two_pin() helpers and the
# FILM_DIELECTRIC dicts) -- ordering from the naive BOM would silently accept 5% parts
# wherever 1%/5% is required; (2) the field name "Qty" is not a real kicad-cli field --
# only "QUANTITY" is -- so a BOM asking for "Qty" gets a silently EMPTY quantity column,
# not an error. Both are load-bearing; see hardware/shook/design-review.md Sec.1 for the
# full explanation.
kicad-cli sch export bom \
  --fields "Reference,Value,Tolerance,Footprint,MPN,Manufacturer,QUANTITY" \
  --labels "Reference,Value,Tolerance,Footprint,MPN,Manufacturer,Qty" \
  --group-by Value \
  -o hardware/shook/shook-bom.csv hardware/shook/shook.kicad_sch
```

All of these are deterministic from the checked-in source files once they exist, and fab
outputs (`fab/`, the BOM CSV) are committed alongside them so a board can be re-ordered without
re-running layout. `hardware/.gitignore` excludes only KiCad's own transient files — backups,
lock files, the footprint-info cache — not fab outputs.

## BOM lock and pre-layout design review (Task 9)

`hardware/shook/shook-bom.csv` and `hardware/shook/design-review.md` are the pre-layout gate —
**do not proceed to Task 10 (layout) without design-review.md's own Sign-off section
completed by a person**, per the plan. The review carries forward every still-open item from
Tasks 0a/3–8 that bears on ordering or layout (ADXL354 pin-1 handedness, the MSOP-8-vs-
"SOIC/TSSOP" reading, the unverified switch throw-pairing, the still-provisional gauge
thresholds) rather than treating a clean ERC/test run as the whole story — see that file
directly rather than a summary here.
