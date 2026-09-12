# wl-shook — handoff, 2026-08-16

**Read this first, then `hardware/README.md` for how to run things.** Branch `main` (renamed from
`feat/wl-shook-v1` on 2026-08-18 — older commit messages and notes still use the old name).

This is a handoff, not a history. How each defect was found lives in
`hardware/shook/design-review.md` (rows 1–16); the transferable version in
[`lessons-for-future-projects.md`](lessons-for-future-projects.md); the blow-by-blow in `git log`.
What follows is only what a fresh session needs in order to act.

---

## State

| | |
|---|---|
| Schematic | 4 sheets, ERC **0/0** |
| BOM | 65 data rows (66 lines with header), 142 components, Tolerance/Voltage/Dielectric columns populated — **not locked**: Phase 2 (2026-09-12) added 13 parts across 4 sheets; was "locked — 56 lines, 129 components" through Phase 1 |
| Board | **unchanged since Phase 1** — `hardware/shook/shook.kicad_pcb` is still placed and **fully routed: 82 of 82 nets, 0 unconnected items, DRC-clean**, but does not contain any of Phase 2's 13 new parts. This is by design, not an oversight — see "Do this next" |
| | 1360 segments, 464 vias, filled `AGND` pour on `B.Cu` |
| Enclosure | base + lid + battery hatch; all penetrations cut |
| Tests | **107 passing** |

Plan tasks 1–10, 11 (Steps 3, 3b, 4), 12, 12b, 12c and 15 are complete, and as of 2026-09-12 so is
the Phase 2 EMC/shielding plan (`docs/superpowers/plans/2026-09-12-wl-shook-phase2-emc-shielding.md`,
tasks 1–8). The 2026-08-15/16
enclosure work — cell choice, shell resize, all penetrations — is **not** a plan task; it is
written up as "Task 12d" inside `enclosure/README.md` for continuity with 12b/12c, but do not go
looking for it in the plan.

**Nothing has been fabricated, assembled or measured.** Every figure in this repository is derived
or sourced from a datasheet. Not one is a measurement. Preserve that distinction in anything you
write — several rows below exist only because it was once blurred.

Design record (renders, decisions, rulings, open gates):
<https://claude.ai/code/artifact/9840f907-2eab-4fac-a8b8-d08067168b6a>

---

## Do this next

**Phase 2 is complete; Phase 3 is the 4-layer board.** Read
`docs/superpowers/specs/2026-08-17-wl-shook-4layer-emc-design.md` §5 and the Phase 2 plan's
"Why Phase 2 does not touch the board." Phase 2 (tasks 1–8, 2026-09-12) added the EMC/shielding
features spec §4 asks for — shield-bond pad, doubler LC, output RF filter, front-end RC filters,
USB CM choke/TVS — entirely as **schematic** edits. It deliberately never ran `gen_shook_pcb.py`,
`shook_router.py`, `fill_zones.py` or `stitch_ground_islands.py`: Phase 3 re-routes this board
wholesale for the new stackup, and routing it twice buys nothing.

**Task 11 Steps 1–2 (fab outputs) is superseded, not skipped.** The section below used to send a
fresh session straight at gerbers; it predated the 4-layer spec by one day and would have produced
fab artifacts for a board Phase 3 re-routes out from under them. Step 2's three eyeball checks
*were* run, though — on 2026-09-12, against the still-current (Phase 1) board, and all three pass.
Two of them close numerically rather than by eye, independently re-verified against the live
`shook.kicad_pcb` and `hardware/gen/gen_wl_shook_footprints.py` while writing this entry:

| Check | Result |
|---|---|
| ADXL354 sits over a mounting hole | `U5` and `H1` are both at (24.00, 18.00) — concentric, not merely near |
| Pads extend past the package outline | pad envelope ±3.70 mm against a 6.00 mm body (±3.00) — **0.70 mm** of toe on every side, and `gen_wl_shook_footprints.py:246` asserts that figure (`assert abs(_OUTER - BODY_HALF - 0.70) < 1e-9`) |
| Doubler not near the sensor corner | `U2` at (70.80, 62.30), **64.44 mm** from `U5` — diagonally opposite |

Gerbers were deliberately **not** generated. `hardware/shook/fab/` still does not exist, and
that is now load-bearing: it is what makes every deferral below safe, because no fabrication
artifact has ever been produced from a board that disagrees with the schematic.

**Phase 3 entry criteria — the board is stale in three distinct ways, and all three must close
before any fab output is generated.** "Stale" here does not mean "old"; it means the board file,
the schematic and the BOM now disagree with each other in ways a person ordering parts or
reading a designator off silkscreen would not expect:

1. **The board does not contain the thirteen parts Phase 2 added.** 133 footprints in
   `shook.kicad_pcb` against 142 components in the schematic/BOM (`wc -l hardware/shook/shook-bom.csv`
   → 66 lines, 65 data rows, Qty sums to 142). The schematic and BOM have them; the `.kicad_pcb`
   does not, because Phase 2 is schematic-only by design. Phase 3's regeneration picks them up
   from the netlist automatically — **provided `gen_shook_pcb.py`'s `role_refs` lists are updated
   first**; see `hardware/shook/floorplan.md`'s "Phase 3 placement constraints" section, which
   this criterion depends on and does not repeat here.
2. **The schematic/PCB *value* desync — 67 references, not the 15 spec §5.3 enumerates.**
   Re-derived mechanically on 2026-09-12 (final whole-branch review), not by hand: every
   footprint's `(property "Value" ...)` in `shook.kicad_pcb` diffed against the same
   designator's schematic `Value` via `tests/test_bom.py`'s own `parse_placed_parts()`. 129
   designators exist in both files; **67 of them disagree.** §5.3's own count of 15 was correct
   when it was written — Phase 2's reference cascade added the other 52, because a designator
   that moves takes a *different part's* value with it. **Do not work from §5.3's enumeration
   table.** It is wrong on content as well as on count: it maps board `D1` = `1N5817` to
   schematic `B5817W`, but schematic `D1` is now the USB-input TVS (`TVS 5.5V`, `D_SMA`) and the
   Schottky it means is schematic `D2`. Re-derive, do not transcribe.
3. **A schematic/PCB *footprint* desync §5.3 does not mention at all — 15 references, not
   `C4`/`C5`.** Same mechanical derivation as item 2, same run. §5.3 lists *values* only, and
   this criterion previously named only the two capacitors Task 2 moved from
   `Capacitor_SMD:C_1206_3216Metric` to `Capacitor_SMD:C_1210_3225Metric` (spec §3.6 — a 16 V
   X5R 1206 at `VDBL_RAW`'s ~8.4 V bias loses 50–70% of its marked capacitance). The real set is
   `C4`, `C5`, `C6`, `C7`, `C8`, `C15`, `C16`, `C19`, `C21`, `C24`, `C35`, `D1`, `D5`, `D6`,
   `D10`.

   **Seven of those fifteen are through-hole ↔ surface-mount flips**, not package-size changes:
   board `C15`/`C16`/`C19` are WIMA box-film THT where the schematic says 0603 SMD, board
   `C21`/`C24`/`C35` are 0603 SMD where the schematic says box-film THT, and board `D10` is a
   5 mm THT LED where the schematic says `LED_1206`. The remaining three diode rows change SMD
   outline (`D1` SOD-123→SMA, `D5` SOT-23→SOD-123, `D6` LED_1206→SOT-23). **A drilled hole where
   the schematic expects a land, or a land where it expects a hole, is not a value mismatch a
   BOM edit can absorb.**

   This criterion's own warning applied to itself: it said that reconciling values alone leaves
   a 1206 land pattern under a 1210 part, while itself under-counting the footprint set by
   thirteen. The union of items 2 and 3 is **69 references** of the 129 shared — more than half
   the board.

   **The sharpest consequence, worth stating on its own:** `D1` now means the USB-input TVS in
   the schematic and the BOM, and the `1N5817`-family Schottky doubler diode on the board — the
   same designator, two different parts, depending on which file you read. A build sheet that
   mixes a reference from the BOM with a coordinate from the board can send someone to solder the
   wrong part at the wrong location without any tool objecting.

   **No test covers any of this.** `tests/test_bom.py`'s `parse_placed_parts()` reads only
   `.kicad_sch`, so nothing can see a `.kicad_pcb` that disagrees with the schematic — on value,
   footprint, or which physical part a designator now names. Phase 3 must add that test, and it
   has to **compare `Value` AND `Footprint` across the full shared reference set, derived from
   the two files**, not work from §5.3's enumeration table or from the lists in items 2–3 above.
   Those lists are a snapshot of one derivation on one day; the reference cascade that produced
   them is the same mechanism that will invalidate them the next time a part is added. A test
   that hardcodes a designator list re-creates the defect it exists to catch — which is exactly
   how §5.3's count of 15 became 67 without anyone noticing. The absence of any such test is the
   reason items 1–3 went unnoticed rather than a detail of them.

**Then, in rough order of value:**

1. **Close the unsourced hardware.** It accumulated across the enclosure work and now blocks the
   last uncut geometry: the **bushing** (`BUSHING_D_MM` is flagged "unsourced until a real bushing
   is selected"), **captive panel screws** (what blocks the boss counterbores), **cell spring
   contacts**, **hatch retention**, **light pipes for `D6`–`D9`** (the board's own designators for
   these four `APTL3216SGC` LEDs, and `enclosure/gen_enclosure.py`'s own penetration-list keys for
   them too — the schematic/BOM call the same four parts `D7`–`D10`, value `APT3216SGC` (no `L`,
   procurement-check.md's own dual form); see the `D1` note above), and the **USB-C sealing plug**
   — without which spec §5.4's mitigation is only two-thirds present. All catalogue work.
2. **Design-review row 1 — the CK JS202011CQN switch throw-pairing.** Open since Task 9, still
   unverified against any document. KiCad's own footprint cites the datasheet
   (`ckswitches.com/media/1422/js.pdf`). A real electrical question: which pole pairs with which
   throw decides whether the charge-inhibit interlock works in the direction everyone assumes.
   Currently deferred to Task 14 check 8.
3. **Regroup the gauge LEDs — but only *before* any hand-routing.** On the frozen board (these are
   its own designators, verified directly against `shook.kicad_pcb`, not the schematic/BOM's — the
   same four LEDs are `D7`–`D10` there; see the `D1` note above) `D6` is at x=53.32 while
   `D7`/`D8`/`D9` sit at 5.28/11.04/16.80, so a three-segment battery gauge has one segment 37 mm
   from the other two with charge-status between them. Nothing is electrically wrong; it is a
   usability defect against `floorplan.md`'s own "one panel cutout, one purpose" reasoning. It
   needs a re-place and re-route, so doing it *after* someone hand-finishes the board wastes that.
4. **Procurement columns** — stock, price, lead time, lifecycle on all 65 lines (was 56 through
   Phase 1; `shook-bom.csv` has no Stock/Price/Lead-time field at all yet, on the original lines
   or Phase 2's). Left until near ordering on purpose; the data is volatile.

---

## Still open, and why

- **`design-review.md` §7 is unsigned, deliberately.** Every row is evaluated, including the four
  added during layout (13–16). The signature is a person's; an agent ticking its own boxes would
  defeat the instrument. Routing proceeded past this gate on the owner's explicit instruction.
- **Row 12, `+5V5` loop stability** — passes on analysis; no measurement exists. Task 14 check 10.
- **Procurement half closed.** `procurement-check.md` has a real orderable MPN per line and found
  three BOM defects in the writing: through-hole diode part numbers on SMD footprints; `JP1`/`JP2`
  with no shunts on the BOM at all; `C4`/`C5` needing a DC-bias check (a 16 V X5R at the doubler's
  ~8.4 V typically loses 50–70% of its capacitance).
- **Gauge thresholds still provisional.** No citable low-rate discharge curve exists for any
  candidate cell. `gauge-thresholds.md` establishes the thresholds are being read off the *wrong
  kind* of curve — this device draws C/200 (~1 mV IR sag) against published 0.2C curves (~48 mV) —
  and the error runs the unfavourable way, so the only warning this design has fires later than
  intended. **Free fix: Task 14 check 7's runtime test *is* the experiment that produces the real
  curve. Log `VBAT` during it.**
- **The BNC is marginal, and it is a first-article check.** `J3`'s barrel is 11 mm of a 13.7 mm
  connector; a coupling nut needs ~5 mm proud of whatever it descends against. The lid's Ø24 dish
  and Ø16 bore leave roughly 4 mm of knurl exposed — grippable, not comfortable, and the best a
  flat lid can do at this cavity depth. **Try a real plug.** If it fails: a right-angle BNC (board
  change) or a panel-mount BNC on a pigtail (BOM change).
- **`SW1`/`SW2` are finger-reachable but 9–11 mm recessed.** Workable. A printed slider cap and a
  captive plunger are the improvements; both need a fastener nobody has picked.
- **What genuinely needs hardware** is all *measuring the built device*: spin calibration (**trim
  to 4.670 V** — not 5.000, and no longer 4.663), tap test, temperature sweep against `ACC_TEMP`,
  and the first-article print check — measure the clamp pillar for **neck bow as well as contact**.

---

## Traps that will bite you specifically

**The routing workflow is five steps and the order is load-bearing** — `route → fill → stitch →
fill → drc`, commands in `hardware/README.md`. Skipping either fill makes the DRC report
structurally incapable of telling a good board from a bad one, because `AGND` is carried by a pour
rather than by tracks.

**A pour is not a plane.** Bottom-layer tracks cut it — here into 8 islands. A ground via left on a
10 mm² island is an **open circuit that every rendering hides**. That is what
`stitch_ground_islands.py` exists for, and it reads the polygons KiCad *actually filled* rather
than predicting them, which is why it has to run after a fill and be followed by another.

**Appending copper to a filled board must use net NAMES, not codes.** `render_segments()` writes
`(net 66)`; pcbnew writes `(net "SUMV_AVG")`, and a pcbnew-re-saved board has **zero** top-level
`(net N "name")` declarations. A bare code resolves to whatever that number now means — it silently
split an unrelated net in half and produced dangling vias. Same file, same class: `inject_copper()`
anchors on `(embedded_fonts no)`, of which a re-saved board has **134** rather than 1, and it
*strips* existing copper — so it is wrong for any additive pass.

**Regenerating the root schematic sheet silently orphans every child sheet.** `gen_shook.py` mints
a new UUID each run and the children embed it. ERC, netlist export, PCB generation and the whole
test suite once all passed with two of four sheets pointing at a root UUID that no longer existed.
Regenerate all four children after the root.

**Design rules do not live in the `.kicad_pcb`.** A `(rules ...)` block there makes KiCad refuse to
load the board; they belong in `shook.kicad_pro`. And `min_clearance` there is a *floor*, not the
clearance DRC applies between nets — that comes from the net class.

**`INNER_H_MM` = 21.5 is not a free number.** Three things bound it at once: the 18650 in its floor
bay (18.5 + clearance), `D10` (19.20 above the cavity floor — `D10` is the board's and
`enclosure/gen_enclosure.py`'s own designator for the THT `WP7113ID` USB-CONNECTED indicator; the
schematic/BOM call this same part `D11`, see the `D1` note above), and `J3`'s barrel tip (21.30, i.e.
0.20 below the lid). Raising it "to give the BNC room" does not work — a plug cannot reach a barrel
that ends flush with a lid at *any* cavity height — and it costs battery and board clearance. The
clamp pillar's entire buckling chain derives from it (`enclosure/README.md`, "Task 12d"), and note
that shortening it made the margin **worse**, not better: only the fat segment shortened, so
capacity rose 6.8% while axial stiffness rose 17.6%.

**A generic KiCad symbol's pin pairing is not the real part's pin pairing — and this is the most
valuable thing Phase 2 learned.** `Device:L_Coupled`, the generic 4-pin coupled-inductor symbol,
draws its two windings as pins `{1,2}` and `{3,4}`. The Würth 744224 (WE-SL2) common-mode choke
Phase 2 Task 7 actually selected for it does not wind that way: its real windings are `{1,4}` and
`{2,3}`, straight across the body — confirmed two independent ways, from the datasheet's own
schematic diagram and, needing no datasheet at all, directly from the installed
`L_CommonMode_Wuerth_WE-SL2.kicad_mod` footprint's pad geometry (pads 1 and 4 sit on one row,
pads 2 and 3 on the other). Phase 2 Task 6 wired the choke against the *symbol's* pairing, and that
task's own review verified the wiring rigorously — including independently re-deriving the dot
convention from mutual-inductance flux linkage — and was entirely correct about the artifact it
examined. The defect was invisible to that review because nothing in a schematic-only phase checks
a symbol's pin numbering against a real part's footprint; it only became visible in Task 7, once a
real MPN existed to check the footprint against. Under the symbol's pairing, the real part would
have put `VBUS` and `AGND` on the **same physical winding** — raw USB 5 V onto the board's own
ground reference through tens of milliohms, bypassing `Q1`'s charge-inhibit interlock entirely —
while `VBUS_F` and `VBUS_RTN` shared the *other* winding, leaving the charger's own input fed by
nothing. Plugging in a charger would have shorted the supply and never charged.

The transferable lesson is narrower and more useful than "double-check your parts": **verifying
connectivity against a generic symbol proves nothing about a real part until its footprint's pin
numbering is checked against that same part's own datasheet.** This is an instance of this
document's own lesson, below — "A correct check with a narrow scope reads exactly like a broad
one" — which itself distills `lessons-for-future-projects.md` §0's *"a correct check with a
narrow scope is indistinguishable from a broad one unless it states its boundary."* Task 6's
review was not sloppy, it was scoped to an artifact (the symbol) that cannot answer the question a
real part's pinout answers. Note also that the generated sheet still *draws*
the pairing the symbol implies (KiCad renders `Device:L_Coupled` the same way regardless of which
real part's footprint is attached), so it visually resembles the short it now avoids — a future
reader "fixing" the wiring to match what the symbol's artwork seems to show would reintroduce it.
`tests/test_netlist.py::test_cm_choke_real_winding_pairs_carry_the_intended_nets` and the on-sheet
annotation beside `L1` in the generated power sheet are what defend the corrected wiring against
exactly that.

---

## The habit worth carrying forward

**Nineteen** times in this project a check reported success while checking nothing, or while
checking the wrong thing. Full table in `lessons-for-future-projects.md` §0. Two items from it that
a fresh session should actually hold onto:

**A correct check with a narrow scope reads exactly like a broad one.** The procurement audit's
*"top-mount horizontal — matches the footprint exactly"* was true, and did confirm the MPN against
the footprint. Nothing asked whether the footprint suited where the part was *placed* — and the
USB-C sat 14.95 mm behind the board edge, unmatable by any plug. **Write down what a check did not
look at.**

**A plateau at a constant number is a signal, not a limit.** Twice here a bug was mistaken for an
algorithmic ceiling: "20 unrouted is this router's ceiling" (it was the clearance model) and "38–39
is where the strategies land" (it was the pad-shape model — the real answer is **0**). Both times
the tell was identical: several different configurations landing on suspiciously similar numbers.
Both times the conclusion *reduced the work left to do*, which is exactly the kind that deserves
more scrutiny rather than less.
