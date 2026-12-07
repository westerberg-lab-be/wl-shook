# wl-shook Fab Prep Implementation Plan

> **Re-scoped 2026-12-06 (owner): PCBWay only, 5 boards, 1 assembled.** Where a task below names JLCPCB's BOM/CPL, LCSC numbers or JLCPCB's quote form, read PCBWay's turnkey BOM, centroid and quote form instead. Task 2's JLCPCB stack-up stays as the board's nominal build (PCBWay builds its own); the DFM check keeps JLCPCB's figures except where PCBWay publishes a stricter one, and its text height is PCBWay's 0.8 mm. LCSC numbers in the parts map are optional and informational. The ledger carries the rulings.

> **Added 2026-12-06 (owner): Tasks 8 and 9** — independent design analysis and real-part simulation. **They run after Task 4 and before Task 5** (execution order 1, 2, 3, 4, 8, 9, 5, 6, 7), so a finding can still change the board before the fab files are made. Task 7 also gains a 1:1 print sheet and a bring-up checklist.
>
> **Added 2026-12-07 (owner): Task 8b** — Task 8's analyzers found the ADXL354's supply and LDO capacitors 19–33 mm from its pins, and 69 vias left inside SMD pads. The owner chose to move the capacitors beside the sensor, and to clear as many in-pad vias as the layout allows, ordering the rest filled and capped. Execution order is now 1, 2, 3, 4, 8, 8b, 9, 5, 6, 7.
>
> **Added 2026-12-07 (owner): Task 8c**, a circuit change the owner approved. The ADXL354 data sheet (Rev. B, Figure 58, p. 22) draws 0.1 µF in parallel with 1 µF at each of the four supply pins; this board had 0.1 µF only. The owner chose to match Figure 58 exactly ("do what ever makes the best board, regardless of design time"). The Global Constraint "No circuit change" is lifted for this task alone, and only for these parts. Execution order is now 1, 2, 3, 4, 8, 8b, 8c, 9, 5, 6, 7.
>
> **Added 2026-12-07 (owner): Task 9b**, a circuit change the owner approved. Task 9's real-part benches found three LM339 inputs on `VBAT_SENSE` where the budget counted one. That moves the worst-case swap cue from 6.516 V to 5.963 V, and the end-of-life holdover from 11.4 s to 2.7 s at 10 mA. The owner chose a divider 10× lower in impedance with the same ratio. Task 9b runs inside Task 9: Task 9 stops at its finding, Task 9b lands, and then Task 9's remaining benches run on the new netlist.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the NP-F board ready to quote and order at JLCPCB and PCBWay. That means DRC with zero violations, the JLCPCB build's stack-up, the lab's branding on the back, a parts map, deterministic fab outputs and quote notes. This also closes Phase 3 Tasks 10 and 11.

**Architecture:** This ports `wl-sync`'s fab pipeline (`../wl-sync/hardware/gen/export_fab.py`, `silk_art.py`, `hardware/breakout/fab/`) into wl-shook's generator-driven flow. Every board change goes into a generator. Each time, the board is re-placed, re-routed and re-filled, and it must regenerate byte-identically. The fab outputs are written by one command from the committed board and schematic, and a test fails when they go stale.

**Tech Stack:** Python 3.11+, pytest, KiCad 10.0.5 (`kicad-cli`, KiCad's bundled Python for fills), jlcsearch (LCSC part data; the kicad-happy `lcsc` skill documents it).

**Spec:** `docs/superpowers/specs/2026-12-06-wl-shook-fab-prep-design.md`. The board's own design authority is `docs/superpowers/specs/2026-12-06-wl-shook-npf-power-design.md` and the 2026-08-13 spec.

## Global Constraints

- The owner's decisions (spec table) are binding:
  - JLCPCB **and** PCBWay; quantity **2 assembled at JLCPCB, 5 assembled at PCBWay** (the bare-board quantity at JLCPCB is whatever its form requires: confirm, do not assume).
  - 1.6 mm, 1 oz copper on all four layers, ENIG.
  - **Black** mask, white silk.
  - No fabricator's mark.
  - Back branding: the **wl-style one-colour avatar ~25 mm** plus stroke text "Westerberg Lab", "westerberglab.be", "wl-shook".
- **Never hand-edit the board.** Every change goes through a generator. After any board change:
  - run the full pipeline (`hardware/README.md` "Routing");
  - DRC must show 0 unconnected;
  - two runs must be byte-identical, with `shook.kicad_pro` restored from git and never committed (`gen_shook.py` rewrites it).
- **No circuit change.** ERC 0. Netlist and BOM values are unchanged (Task 5 may add sourcing columns only).
- Resolve parts by net, value or function, **never by designator**.
- **Nothing is measured.** Every figure is derived, cites a page or datasheet with the date read, or is labelled simulated.
- **No MPN is ever invented.** An unmatched part stays visibly flagged.
- `wl-sync` (`../wl-sync`) is **read-only**. Ported code is vendored with a header naming the wl-sync commit and a `diff` command, as `hardware/gen/kicad_sch.py` does.
- Before writing any claim about another repository, read that repository's own passage (repo CLAUDE.md).
- Lab colours are exact hex values only; `#050C19` and `#0D1B33` are retired. This only matters if a render or doc uses colour.
- **No uploading, quoting or ordering**; no push. design-review.md §7 sign-off is the owner's.
- The full `python3 -m pytest -q` is green at the end of every task (baseline 218 passed).
- `wl.yaml`: update `third_party` if a dependency is added; run `pip install git+https://github.com/westerberg-lab-be/wl-manifest.git && wl-check`.

## Review Focus

1. **Silkscreen moved off copper but onto other text,** or out of the board outline. Test: Task 3's zero-violation DRC test runs `--severity-all` on the committed filled board and fails on any category not in the exception list.
2. **A part the fab places with the wrong rotation or polarity** (diodes, LEDs, SOT-23, the ADXL354 LCC, the 0.65 mm parts). Test: Task 6 asserts every polarized part's CPL rotation equals its KiCad rotation. Its `fab/README.md` lists the families to check in each fab's placement preview.
3. **A BOM line that silently swaps a part for a cheaper one** with a different tolerance, voltage, dielectric or film type. Test: Task 5's map test checks each mapped part against the BOM's own `Tolerance`, `Voltage` and `Dielectric` columns, and flags any it cannot check.
4. **Stale fab files after a later board change.** Test: Task 6's test regenerates into a scratch directory and byte-compares it with `hardware/shook/fab/`. It is skipped only where `kicad-cli` is missing, and it says so.
5. **The 96 × 66 mm board falls below JLCPCB Standard PCBA's 70 × 70 mm minimum** (per wl-sync's README §1; re-read the page). Rails or panelization are needed. Task 7 documents this in the quote notes, re-reads JLCPCB's assembly-capabilities page and cites it.

---

### Task 1: Retire the island stitcher; correct the BNC-height bench item

**Files:**
- Modify: `hardware/gen/stitch_ground_islands.py` (delete it, or reduce it to a stub, per Step 2's finding)
- Modify: `hardware/README.md`, `docs/CHECKPOINT.md`
- Modify: `docs/superpowers/specs/2026-08-13-wl-shook-design.md` §8.2a
- Modify: `docs/superpowers/specs/2026-12-06-wl-shook-npf-power-design.md`
- Modify: `enclosure/gen_enclosure.py` (`PART_HEIGHTS_MM` citation comment only)
- Test: `tests/test_routing.py` or the file that holds `zone_fill_summary` tests

- [ ] **Step 1: Measure.** Run `zone_fill_summary()` (`hardware/gen/shook_router.py`) on the committed board. Record the polygon count per plane.
- [ ] **Step 2: Decide.**
  - If each plane is exactly 1 polygon: delete `stitch_ground_islands.py` and anything that imports it. The README's "Why there is no stitch pass" section becomes history with the measured count.
  - If any plane has more than 1 polygon: stop and report. That is a board defect, not a retirement.
- [ ] **Step 3: Test.** Add (or confirm one exists) a committed-board test asserting one filled polygon per inner plane, by net name. Show it failing on a mutated fill, then passing.
- [ ] **Step 4: BNC height.** `gen_shook_detector.py` (2026-08-17 note) already derives 13.70 mm from Amphenol dwg 112404: 18.20 mm overall less 4.50 mm pin protrusion.
  - Re-read that note.
  - Make `PART_HEIGHTS_MM`'s BNC citation name Amphenol 112404 (TE as the original).
  - Reword every place the NP-F work called the height "TE vs Amphenol, unverified": CHECKPOINT, §8.2a, the NP-F spec and design-review. They should say the height is sourced from 112404's drawing.
  - Keep "mate a real plug" as a first-article check.
- [ ] **Step 5:** Run the full suite, then commit.

### Task 2: The JLCPCB build's stack-up, finish, mask and DFM rules

**Files:**
- Modify: `hardware/gen/gen_shook_pcb.py` (the board's `stackup` block and `setup`)
- Create: `hardware/shook/fab/sources/jlc-stackup-4L-1.6mm-1oz-1oz-2026-12-05.json`
- Create: `hardware/shook/fab/jlc-dfm.kicad_dru` *(renamed `fab-dfm.kicad_dru` in Task 7, 2026-12-07, when the order became PCBWay's alone; the plan's text keeps the old name)*
- Test: `tests/test_placement_generator.py` or a new `tests/test_fab_stackup.py`

- [ ] **Step 1: Copy the stack-up record.** Copy wl-sync's `hardware/breakout/fab/sources/jlc-stackup-4L-1.6mm-1oz-1oz-2026-12-05.json` unchanged. Cite where it came from (wl-sync commit and its README §3: the request and the date fetched).
- [ ] **Step 2: Write the failing test.**
  - The board's stack-up layers and thicknesses equal `JLC041611-7628`'s from that record: F.Cu 0.035, prepreg 0.203, In1.Cu 0.030, core 1.03, In2.Cu 0.030, prepreg 0.203, B.Cu 0.035.
  - The finish is ENIG.
  - Both mask layers are present.
  - Read the values from the JSON, not from literals.
- [ ] **Step 3: Implement.** Change the generator's stack-up. Then check every place that relied on 35 µm inner copper: inner-plane current, `routing.md` figures, spec §5. Re-state each at 30 µm or confirm it is unaffected.
- [ ] **Step 4: DFM rules.** Adapt wl-sync's `jlc-dfm.kicad_dru`. Re-read JLCPCB's capabilities page (jlcpcb.com/capabilities/pcb-capabilities) and cite it with the date. Black mask's bridge is 0.13 mm.
- [ ] **Step 5: Regenerate.** Re-place, route, fill twice, DRC: 0 unconnected, byte-identical. Run the full suite. Commit.

### Task 3: DRC with zero violations — the silkscreen

**Files:**
- Modify: `hardware/gen/gen_shook_pcb.py` (reference-text placement, size and stroke)
- Modify: `hardware/gen/gen_wl_shook_footprints.py` (only for custom footprints' silk)
- Modify: `hardware/shook/routing.md` (via its generator)
- Test: `tests/test_placement.py` (committed-board DRC test)

- [ ] **Step 1: Write the failing test.**
  - Run `kicad-cli pcb drc --severity-all` on the committed filled board.
  - Assert that every violation is in an explicit exception list. Key each exception by type and by the parts' function (footprint lib id and net), never by designator.
  - The list starts empty, except possibly the `U5`/`H1` captive-bolt pair (Step 3).
  - It fails today with silk_overlap 194 and silk_over_copper 110.
- [ ] **Step 2: Implement a silkscreen pass in the generator.**
  - Reference text goes clear of pads, other text, the outline and holes.
  - Text height is at least JLCPCB's published minimum. Re-read it: wl-sync records 1.0 mm at JLCPCB and 0.8 mm at PCBWay. If 1.0 mm won't fit, use 0.8 mm and list it for the owner, as wl-sync did.
  - Stroke is ≥ 0.15 mm.
  - Footprint silk lines are ≥ 0.15 mm, raised in the generator as wl-sync's `SILK_STROKE_MIN_MM` does.
  - Where no clear place exists, hide that reference and list it in Task 7's fab-look.
- [ ] **Step 3: The `U5`/`H1` pair** (`courtyards_overlap`, `npth_inside_courtyard`).
  - Read why it is deliberate: the floorplan.md / enclosure captive bolt.
  - Either remove the violation without moving the sensor's mechanical relationship, or keep it as the test's one documented exception, with the reason and the doc that rules it.
  - Ruling: the sensor-to-bolt geometry is load-bearing (enclosure clamp pillar), so prefer the documented exception.
- [ ] **Step 4: Regenerate** (full pipeline, byte-identical). Show the DRC test going from failing to passing. Run the full suite, including `tests/test_enclosure.py`. Commit.

### Task 4: The lab's branding on the back

**Files:**
- Create: `hardware/gen/silk_art.py` (vendored from wl-sync, with a drift header)
- Create: `hardware/shook/art/westerberg-lab-avatar-black.svg` (copied unchanged from wl-style `01-logo/svg/outlined/`)
- Modify: `hardware/gen/gen_shook_pcb.py` (`AVATAR_*` constants and placement, plus the three stroke-text lines)
- Test: `tests/test_silk_art.py` (adapted from wl-sync's `tests/hardware/test_silk_art.py`)

- [ ] **Step 1: Read the sources.**
  - wl-sync's README §4a and `silk_art.py`.
  - wl-style `BRAND.md` §1: one-colour form, clear space of one item diameter, the avatar's definition.
  - Confirm `westerberg-lab-avatar-black.svg` is the one-colour form, with the open-circle singleton. If not, find the outlined one-colour avatar and say which file.
  - Record the wl-style commit.
- [ ] **Step 2: Write the failing tests.**
  - The art file's hash.
  - The ring's positions, per BRAND.md.
  - The converted glyphs paint what nonzero fill paints.
  - Thinnest stroke and narrowest gap on the board are ≥ 0.15 mm (compute at the chosen scale).
  - The lockup, its clear space and the three text lines hold no pad, hole, via or keep-out on the committed board.
  - Everything is on `B.SilkS` and mirrored to read from the back.
- [ ] **Step 3: Implement placement.**
  - Scale ≈ 0.158–0.17 mm per art unit (~25–27 mm square). Text is KiCad stroke font, ≥ 1.0 mm high, ≥ 0.15 mm stroke, one clear space from the mark.
  - Placement goes where the back is free of THT pads and holes: the mounting holes are at (24, 18), (24, 52), (78, 18), (78, 52) in board mm, y down.
  - Render the back (`kicad-cli pcb render --side bottom`) and state the render's path in the report.
- [ ] **Step 4: Regenerate** (byte-identical; DRC test from Task 3 still passes). Run the full suite. Commit.

### Task 9b: The battery-sense divider, ten times stiffer

**Runs inside Task 9.** Owner decision, 2026-12-07: "10× lower divider". **A circuit change, approved by the owner, for the `VBAT_SENSE` divider's two values only.**

**Files:**
- Modify: the power or indicator sheet generator that draws `VBAT_SENSE`'s divider, plus the generated schematic, netlist, BOM and board
- Modify: `hardware/gen/npf_budget.py` (the bias-current and dropout models), `hardware/spice/results.md`, `docs/interface-note.md` and `hardware/shook/design-review.md` wherever the cue or holdover figures appear
- Test: the budget tests and the netlist and BOM tests

- [ ] **Step 1: Correct the budget, then write the failing tests.**
  - `gauge1_cue_min_v()` counts the bias current of every comparator input on `VBAT_SENSE`, found from the netlist, never typed in by hand.
  - `lp2951_dropout_v()` takes its value at 10 mA from SNVS764R Figure 6-12, read as a typical value and labelled as one. The worst-case margin above it is stated.
  - Tests pin the corrected corners.
- [ ] **Step 2: Change the values.**
  - The divider keeps its ratio, with values 10× lower (698 k / 100 k becomes 69.8 k / 10 k, or the E96 pair nearest that ratio). The tolerance class stays the same.
  - Derive the battery drain the change adds, and its cost in holdover if the divider loads the bank during a swap.
  - Check every other net or part that relies on the divider's impedance.
- [ ] **Step 3: Regenerate.**
  - Run the schematic and the full board pipeline.
  - ERC must show 0. DRC must show zero violations under Task 3's test, with 0 unconnected, and two runs must be byte-identical.
- [ ] **Step 4: Re-derive and re-simulate.**
  - Re-derive the swap cue at 25 °C and over 0–70 °C, and the end-of-life holdover at 10 mA and at 5.94 mA.
  - Re-run the 15 s swap bench from the worst-case cue.
  - Update the interface note, design-review (the holdover row) and results.md. Every figure is labelled.
  - Run the full suite, then commit.

### Task 5: The parts map — every line a maker part, and who places it

**Files:**
- Create: `hardware/shook/fab/parts-map.csv` (hand-kept; columns adapted from wl-sync's `jlc-parts.csv`, plus each line's check evidence)
- Test: `tests/test_parts_map.py`

- [ ] **Step 1: Read the sources.** wl-sync's `jlc-parts.csv` and its README §5. Then wl-shook's `shook-bom.csv` (74 lines, 31 with an MPN) and `non-bom-items.csv`.
- [ ] **Step 2: Write the failing test.**
  - Every schematic part matches exactly one map row, using Value and Footprint fnmatch with first match winning, as wl-sync does.
  - Every row has a placement class: `jlc` | `hand-fit` | `dnp` | `no-part`.
  - Every row whose BOM line has an MPN keeps that MPN.
  - For every mapped commodity part, its `Tolerance`, `Voltage` and `Dielectric` are met or bettered by the mapped part's data. The row records the data source (LCSC/jlcsearch with the date, or the datasheet).
  - Film capacitors map only to film parts (the BOM's "NOT ceramic" note).
  - A row with no maker part says "NO MPN" and is counted in the report.
- [ ] **Step 3: Fill the map.**
  - Use jlcsearch for LCSC numbers, stock and Basic/Extended status, with the date read.
  - Prefer JLCPCB Basic parts for commodity R and C only when they meet the BOM's columns. Example: 0.1 % R55/R56 and C0G 300 pF must stay at their grade.
  - Parts JLCPCB doesn't stock or place are `hand-fit`: the WIMA film caps, the DGH supercaps, J1, J2 BNC, JP1/JP2 headers and test points are likely.
  - The 43 lines without an MPN get the maker part of the matched LCSC part. Never invent one.
- [ ] **Step 4:** Run the full suite. Commit.

### Task 5b: The film capacitors the prototype can actually get

**Runs after Task 5, before Task 6.** Owner decision, 2026-12-07: "TDK 5 %, widen footprint". No 5 % 2.2 µF PET part in the 7.2 mm body is stocked: WIMA and KEMET quote 26–29 weeks.

- [ ] **Step 1: Read the part.** Read the TDK B32529D0225J000 data sheet: body width and pitch, tolerance, rated voltage and insulation resistance (or its time constant), with pages. Check it against every spec on the four lines, including C43's 1250 s insulation requirement. If it fails any of them, stop and report.
- [ ] **Step 2: Footprint.**
  - Widen the footprint for these four lines only, chosen by value and function, so it fits the TDK body.
  - Clear the courtyard and the lid's height model.
- [ ] **Step 3: Map and records.**
  - The parts map's primary becomes the TDK part, with WIMA and KEMET MMK5 J as alternates.
  - Update the budget only if a figure moves.
- [ ] **Step 4: Regenerate.**
  - Run the full pipeline. ERC must show 0. DRC must show zero violations under Task 3's test, with 0 unconnected, and two runs must be byte-identical.
  - Update the ratchets only if they move, and give the reason.
  - Run the full suite, then commit.

### Task 6: `export_fab.py` and the fab outputs

**Files:**
- Create: `hardware/gen/export_fab.py` (ported from wl-sync, with a drift header; names `shook-*`)
- Create: `hardware/shook/fab/` contents:
  - `gerber/`;
  - `shook-gerber-jlc.zip`;
  - `shook-pos.csv`;
  - `shook-bom-jlc.csv`, `shook-cpl-jlc.csv`;
  - `shook-sourcing-jlc.csv`;
  - `shook-bom-pcbway.csv`, `shook-cpl-pcbway.csv`.
- Test: `tests/test_export_fab.py` (adapted from wl-sync's)

- [ ] **Step 1: Write the failing tests** (adapted from wl-sync):
  - the outputs regenerate byte-identically into a scratch directory (skip only without `kicad-cli`, with a reason);
  - the PTH/NPTH split;
  - BOM and CPL columns per each fab's cited guide;
  - the CPL lists only the BOM's SMD parts;
  - the `NO MPN` count is reported;
  - every polarized part's CPL rotation equals the board's.
- [ ] **Step 2: Port `export_fab.py`.**
  - Keep its no-refill rule and fixed time stamps.
  - Gerber settings follow JLCPCB's KiCad guide. Re-read the page and cite it with the date.
  - Use standard library only, plus `kicad-cli`.
- [ ] **Step 3: Generate and commit the outputs.** Run the full suite. Commit.

### Task 7: Quote notes, DFM table, Phase 3 Task 11's checks, the one look

**Files:**
- Create: `hardware/shook/fab/README.md`, `hardware/shook/fab-look.md`
- Modify: `docs/CHECKPOINT.md`, `hardware/README.md` (fab section), `hardware/shook/design-review.md` (rows only, never §7), `docs/superpowers/plans/2026-09-12-wl-shook-phase3-4layer-board.md` (tick Tasks 10 and 11 with dated notes), `wl.yaml` if needed

- [ ] **Step 1: `fab/README.md`.** Follow wl-sync's structure: quote forms for JLCPCB (§1) and PCBWay (§1a), with the owner's decisions; the files and how to regenerate them; the stack-up; the DFM table; branding; assembly; what still waits.
  - Re-read every fab page you cite and date it.
  - Include the 70 × 70 mm Standard PCBA minimum against the 96 × 66 mm board, and what to ask for (rails or panel).
  - Include both fabs' fiducials and rails.
  - Note the per-family rotation-preview checks.
  - Include PCBWay's 5-piece assembly minimum, JLCPCB's 2-piece assembly order volume, and a note that the two quotes are for different quantities and do not compare per board.
- [ ] **Step 2: DFM table.** Each row is JLCPCB's published figure against the board's own figure, read from the board with pcbnew or from DRC runs using `jlc-dfm.kicad_dru`. Cover:
  - track and space;
  - vias and rings;
  - drills;
  - hole-to-hole and hole-to-copper;
  - copper to edge;
  - mask bridge on black at the finest pitch;
  - silk height and stroke;
  - same-net gaps;
  - ENIG and fine pitch.
- [ ] **Step 3: Phase 3 Task 11's visual checks** on the final board, rendering top and bottom:
  - the ADXL354 is not over a mounting hole;
  - its pads do not reach past the package outline;
  - the third check is moot (there is no doubler), so say so.

  Record the results and the render paths.
- [ ] **Step 4: `fab-look.md`.** One look for the owner: every DRC-legal item a person should see before ordering, and every flagged part (NO MPN, hand-fit, unstocked). Nothing signs off.
- [ ] **Step 5: CHECKPOINT and design-review.** Update CHECKPOINT: `fab/` now exists, so the safety argument that rested on its absence is replaced by the board/schematic agreement test and Task 6's staleness test. Update the owner's open items. Add design-review rows (derived, never measured).
- [ ] **Step 5a: First-article aids.**
  - A 1:1 print sheet of the top copper, paste and courtyards (PDF via `kicad-cli pcb export pdf`, scale 1), for laying every hand-fit and mechanical part on paper before ordering.
  - `hardware/shook/bring-up.md`: power the first board section by section from a current-limited supply (entry and ideal diode, bank, LDO, reference, sensor, signal chain, marker, output). Give each step's expected values from `npf_budget.py` and simulation, labelled derived or simulated, and its stop condition.
- [ ] **Step 6: Manifest and final checks.** Run `wl-check`. Run the full suite, ERC 0, and DRC zero violations (except the documented exception). Commit.

---

### Task 8: Independent design analysis — kicad-happy analyzers

**Runs after Task 4, before Task 5.**

**Files:**
- Create: `hardware/shook/analysis/kicad-happy-review.md` (findings and their disposition)
- Modify: only what a confirmed finding requires, through generators

- [ ] **Step 1: Read the skills.** `~/.claude/plugins/cache/kicad-happy/kicad-happy/2.1.0/skills/kicad/SKILL.md` and `.../emc/SKILL.md`. Follow their documented procedure on `hardware/shook/shook.kicad_sch` and `shook.kicad_pcb`.
- [ ] **Step 2: Run them.** Run the schematic and PCB analysis (pin usage, power tree, regulator and divider checks, footprint and pad checks, DFM) and the EMC pre-compliance pass. Keep the raw outputs under `hardware/shook/analysis/`.
- [ ] **Step 3: Disposition every finding:**
  - **confirmed defect:** fix it through a generator, add a test, regenerate;
  - **false positive:** say why, citing the datasheet or design doc;
  - **accepted:** say who decides; an owner item goes to Task 7's fab-look.

  Never wave a finding away without a reason.
- [ ] **Step 4:** If the board changed, run the full pipeline: DRC zero violations (Task 3's test), byte-identical. Run the full suite. Commit.

### Task 8b: The sensor's capacitors beside it, and vias out of its pads

**Runs after Task 8, before Task 9.** Owner decisions, 2026-12-07: "Move them close" and "Fix more, then fill the rest".

**Files:**
- Modify: `hardware/gen/gen_shook_pcb.py` (placement), `hardware/gen/shook_router.py` (via escape), `hardware/shook/floorplan.md` (the sensor-band rule), `hardware/shook/routing.md`, `hardware/shook/analysis/kicad-happy-review.md` (DC-001 and VP-001 dispositions)
- Modify if the lid must change: `enclosure/gen_enclosure.py`
- Test: `tests/test_placement.py`, `tests/test_routing.py`, `tests/test_enclosure.py`

- [ ] **Step 1: Write the failing tests.** Resolve every part by net and function, never by designator.
  - **Decoupling distance.** For each of the ADXL354's supply nets, take the nearest pad of a capacitor on that net and measure its distance from the sensor's pin, pad centre to pad centre (*derived*). The nets are VSUPPLY, VDDIO, `ACC_1V8A` and `ACC_1V8D`. Each distance must be at most `SENSOR_DECOUPLING_MAX_MM`, a named constant with its reason.
  - **No via in the sensor's pads.** No via may reach into any ADXL354 pad.
  - **The ratchet.** `VIAS_LEFT_IN_SMD_PADS` falls, and stays two-sided.
- [ ] **Step 2: The sensor band.**
  - Replace the rule "the band is for `U5` alone" with a per-part height model: each part in the band must clear the lid's clamp pillar and the captive-bolt boss. Use the enclosure's own geometry, imported, not copied.
  - Place the capacitors beside the pins they serve.
  - Record the change and its reason in floorplan.md.
- [ ] **Step 3: Via escape.**
  - Clear the ADXL354's pads first, then as many more as the layout allows.
  - Fix the latent gap in `escape_vias_from_smd_pads`: a site with no bridge is a failed site, and the via does not move.
- [ ] **Step 4: Regenerate.**
  - Run the full pipeline.
  - DRC must show zero violations under Task 3's test, with 0 unconnected, and two runs must be byte-identical.
  - The enclosure tests pass.
  - Re-run the kicad-happy analyzers (pass `--output` explicitly) and update DC-001 and VP-001 in the review.
  - List the in-pad vias that remain. Task 7 orders them filled and capped.
- [ ] **Step 5:** Run the full suite, then commit.

### Task 8c: The sensor's supply capacitors as ADI draws them

**Runs after Task 8b, before Task 9.** Owner decision, 2026-12-07: match ADXL354 Rev. B Figure 58 exactly. **A circuit change, approved by the owner, for these parts only.**

**Files:**
- Modify: `hardware/gen/gen_shook_frontend.py` (schematic), `hardware/gen/gen_shook_pcb.py` (placement), and the generated `hardware/shook/` schematic, netlist, BOM and board
- Modify: `hardware/shook/floorplan.md`, `hardware/shook/design-review.md` (a row for the change), `hardware/shook/analysis/kicad-happy-review.md` (DC-001)
- Test: `tests/test_placement.py`, plus the netlist and BOM tests that pin part counts

- [ ] **Step 1: Read the passage.** Read Figure 58 (p. 22) and the pin table. Record exactly what is drawn at each supply pin: VSUPPLY, V1P8ANA, V1P8DIG and VDDIO. Give the page.
- [ ] **Step 2: Write the failing tests.** Resolve parts by net and function.
  - Each of the four supply nets carries a 0.1 µF and a 1 µF capacitor, each within the distance rule of its own pin.
  - VDDIO has its own 0.1 µF, so the VDDIO allowance from Task 8b is retired.
  - Each test has a control.
- [ ] **Step 3: Check the loads this adds.**
  - **The reference.** VSUPPLY and VDDIO hang on `+3V0REF`. Read the reference's data sheet for its allowed output capacitance and its start-up behaviour, and show that the total capacitance on `+3V0REF` is within it. If it is not, stop and report.
  - **The power budget.** Update `npf_budget.py` and the inrush figures only if the change moves them. Label each figure derived or cited.
  - **The simulations.** If any bench models `+3V0REF`'s load, update it.
- [ ] **Step 4: Generate.**
  - Add the parts in the schematic generator. Choose the capacitor dielectric, voltage rating and package for the parts map in Task 5, and give the reason.
  - Place them beside their pins under the height model from Task 8b.
  - Run the full pipeline. ERC must show 0. DRC must show zero violations under Task 3's test, with 0 unconnected, and two runs must be byte-identical.
  - Update the in-pad via ratchet; none may be in the sensor's pads.
- [ ] **Step 5: Correct the record.**
  - Fix every place that misquotes Figure 58: floorplan.md, kicad-happy-review.md, and the comments in gen_shook_pcb.py.
  - Give each citation a page and say where the copy lives.
  - Re-run the analyzers. Add a row to design-review.md.
  - Run the full suite, then commit.

### Task 9: Real-part simulation — maker models in LTspice and ngspice

**Runs after Task 8, before Task 5.**

**Files:**
- Create: `hardware/spice/vendor/` (manufacturer models as downloaded; each with source URL, version and date; check each licence permits keeping a copy in the repository, otherwise record the URL and checksum only)
- Create: `hardware/spice/real/` (benches using the real models)
- Modify: `hardware/spice/results.md`, `tests/test_spice.py`

- [ ] **Step 1: Find the models.**
  - **LTspice** (`/Applications/LTspice.app`; the owner is installing it 2026-12-06) ships Analog Devices' models for **LTC4412** and **LTC1966**. Confirm they are present and how LTspice runs headless on macOS (batch mode on a netlist). If headless runs aren't possible, report it.
  - **TI's PSpice models** for TLV7032, TLV7041, TS12A12511, REF3030, LP2951 and the signal-chain op-amps, from ti.com product pages. Try them in ngspice (`hardware/spice` already runs ngspice-47). Record which load and which are encrypted or unsupported.
  - The ADXL354 has no SPICE model: it stays an ideal source.
- [ ] **Step 2: Real-model benches**, generated like `run.py`'s from the netlist and `npf_budget`:
  - **(a) Hot swap with the real LTC4412:** pack out, 15 s holdover, re-seat; the GATE dip at switch-off; inrush. Compare each result with the behavioural result in `results.md`.
  - **(b) LTC1966 chain with the real model:** in-band gain at 2 and 10 Hz, settling after a step, accuracy at the 0.25 g setting, and the 0.1 µF coupling-cap change.
  - **(c) Marker path with TI models where they load:** thresholds, hold, the TLV7041 override.
- [ ] **Step 3: Noise and tolerance.**
  - `.noise` on the signal chain to output (µV rms in band), labelled simulated.
  - Monte Carlo over the 1 % / 0.1 % resistors and REF3030 for the gauge and marker thresholds. Compare with `npf_budget`'s worst-case figures.
- [ ] **Step 4: Results.**
  - `results.md` gains a "real-part models" section. Every disagreement with the behavioural results is explained.
  - A design-changing finding stops the task with a report: no circuit change without a controller ruling.
  - Tests in `test_spice.py` skip cleanly where LTspice or a model is absent, and say so.
  - Update `wl.yaml` (`third_party`: LTspice, why) and run `wl-check`.
  - Run the full suite. Commit.
