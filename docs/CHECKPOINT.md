# wl-shook — handoff, 2026-12-06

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
| Board | **4 layers as of Phase 3 Task 9 (2026-09-13)** — `F.Cu` signal / `In1.Cu` ground / `In2.Cu` ground / `B.Cu` signal. Regenerated from the netlist, so it now carries all 142 components (146 footprints, including the four mounting holes). **89 of 89 nets, 0 unconnected, 0 blocking DRC** (2026-12-06, re-placed and re-routed after the Task 9 review). The 58 remaining DRC findings — silkscreen overlaps, and the deliberate `H1`/`U5` coincidence — are accepted with reasons in `routing.md`. (Between Task 9 and its review this row said "0 blocking DRC" while `RMSIN_Y` was still open: it counted violations and left the unconnected item out. "Blocking" here counts both.) |
| | 1097 segments, 3765 mm of track, 444 vias, two `AGND` plane zones. `F.Cu` 1972 mm (52%) / `B.Cu` 1793 mm (48%); the inner planes carry no track length **by design** — they are poured, not routed |
| | **How `RMSIN_Y` closed — read this before blaming the router next time.** Task 9 left it open (`U8.2` ↔ `C29.2`) and called it congestion, on four probes including "all 89 nets route alone on an empty board". The congestion was real but it was *caused by placement*: the shelf packer has no adjacency term, and it laid the three LTC1966 channels' nine pin-local caps (input coupling, bias bypass, VDD bypass) out as one row, 9–31 mm from the pins they serve; the Y input — on the walled-in left side of a 0.65 mm-pitch MSOP — had to cross the cluster. A first fix reordered that row: it closed `RMSIN_Y` but pushed the bias and VDD bypasses further out, and the second review caught the trade. **The fix that stands** (2026-12-06): `gen_shook_pcb.py`'s `ltc1966_cluster()` packs each converter with its three caps as ONE `Cluster` item, every offset derived from library pads — all nine caps now 2.0–2.3 mm from their own pins, the board routes completely on the second attempt, and the detector region came out 1.5 mm *shorter*. Guarded by `tests/test_placement.py::test_each_rms_converters_support_caps_sit_at_their_own_pins` (2-D distance, resolved by net). Cost: tighter clusters put more reference labels over pads — `silk_over_copper` 24 → 33, `silk_overlap` 22 → 23, both in the accepted cosmetic set. "Routes alone on an empty board" rules out a router bug; it does not rule out a placement that makes a route needlessly hard |
| Enclosure | base + lid + battery hatch; all penetrations cut. Every penetration now resolves by **footprint library id with an asserted instance count**, never by designator (Phase 3 Task 8b) |
| Tests | **149 passing**, 0 xfailed, 0 skipped |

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

**Phase 3 Task 9 was reviewed on 2026-12-06** (commits `bd7347e`..`442f31f`). Verdict: *ready
for Task 10, with fixes before Task 11.* It verified the board against every count this page
states, reproduced the committed copper by full regeneration, and mutation-tested both the
board/schematic agreement test and the anti-pad clearance fix. It found three things that matter:

- **`RMSIN_Y` was open and the plan's bar is "0 unconnected".** The Phase 1 board had 0, so it
  was a regression, not a carried gap. **CLOSED 2026-12-06** through the generator — see the
  State table above for how, and why "congestion" was the wrong diagnosis.
- **The docs claimed the plane fills were optional for connectivity.** They are not: `AGND` is a
  pour net, so its SMD pads reach ground only through the filled planes. Corrected in
  `hardware/README.md`, the `render_ground_planes()` and `net_order()` docstrings, and the plan's
  Task 6 (dated correction note).
- **Regeneration reproduced the geometry but not the file.** ~70k non-UUID lines differed
  between two regenerations of unchanged geometry. **CLOSED 2026-12-06.** Cause: every run
  minted random UUIDs, and pcbnew's re-save (in `fill_zones.py`) writes footprints in UUID
  order and tracks by net, then UUID — so random UUIDs shuffled the file. `kicad_pcb.uid(key)`
  now derives each board UUID from a content key (a footprint by reference, a track by its
  net/layer/coordinates). Measured: two independent full regenerations — place, route, fill,
  fill — are **byte-identical**, which is stronger than the plan's "every diff line a UUID".
  Guarded by `test_placement_is_byte_reproducible`, `test_router_copper_uuids_are_derived_from_the_copper`
  and `test_every_uuid_on_the_committed_board_is_unique`. The commit that introduced it
  re-keys every UUID once, so its board diff is large; from then on a board diff is real.

Then, in order:

0. ~~Close `RMSIN_Y` and make the board file deterministic~~ — both done 2026-12-06. "0
   unconnected" stays a gate on Task 11, checked by DRC on the **filled** board — re-check it
   after any regeneration.
1. **Task 10 — retire the island stitcher.** The evidence it needs is already measured and sitting
   in `hardware/shook/routing.md` under *"Ground planes as filled"*: **one filled polygon per
   plane**, 5697.4 mm² each. There is nothing to stitch on this stackup, and
   `stitch_ground_islands.py` is worse than redundant here — its `filled_islands()` discards the
   captured layer, so on a two-zone board it pools both planes and calls the smaller one a
   fragment of the larger. Task 9 left the file untouched on purpose; it is Task 10's.
   `repair_pour_islands()` is the same question inside the router and now has a **measured**
   answer rather than an argued one — see design-review row 16 and `## 11` below.
2. **Task 11 — fab outputs.** `hardware/shook/fab/` still does not exist. **Gate: DRC on the
   filled board reports 0 unconnected.** Read the superseded-not-skipped note further down before
   generating anything. The review also found the board footprints carry none of the schematic's
   MPN/Tolerance/Voltage fields (KiCad's parity check lists 114) and that `TP1`/`TP2`'s
   exclude-from-BOM flag differs between board and schematic — both matter to position and BOM
   files generated from the board.
3. **The final whole-branch review**, then `superpowers:finishing-a-development-branch`.

**Carried, not blocking, for whoever does the next documentation pass:**
`enclosure/README.md:1255` and `:1260` still state live clearance constraints keyed to the
designators `J3`, `SW1`, `SW2`. Nothing in that file documents those three ever drifting identity
— unlike the `D` prefix, which drifted twice — so they are the general fragility rather than a
proven-imminent failure. Phase 3 Tasks 8b–8d retired every other instance.

**Then, in rough order of value:**

1. **Close the unsourced hardware.** It accumulated across the enclosure work and is the last
   thing standing between this design and a parts order: the **captive panel screws** (blocked on
   the chair bracket, which spec §7.3 assigns to the owner — the *bushing* half of this is now
   closed, `BUSHING_D_MM` = 3.30 mm, the Tappex `002M2` location hole), **cell spring contacts**
   (Keystone `5207` identified, one compressed-height check outstanding against
   `CELL_SPRING_ALLOWANCE_MM = 3.0`), **hatch retention**, **light pipes** for the four flat 1206
   gauge/charge-status LEDs and, separately, for the proud 5 mm THT indicator — those need
   different pipe *types*, not merely different lengths — and the **USB-C sealing plug**, without
   which spec §5.4's mitigation is only two-thirds present. See `enclosure/README.md`'s
   "Sourcing pass on the unselected hardware" for what was already searched and what blocks each.
   Note that the light pipes were blocked on the LEDs moving; **they have now moved**, so that
   half of the blocker is discharged and the parts are sizeable against a real board.
2. **Procurement columns** — stock, price, lead time, lifecycle on all 65 lines (was 56 through
   Phase 1; `shook-bom.csv` has no Stock/Price/Lead-time field at all yet, on the original lines
   or Phase 2's). Left until near ordering on purpose; the data is volatile.

**Two items that used to sit in this list are closed, recorded here so nobody re-opens them:**
the **CK JS202011CQN throw-pairing** (design-review row 1, open since Phase 1 Task 9) resolved
against the manufacturer datasheet — commons at pins 2 and 5, pairs {1,4} and {3,6}, so the
charge-inhibit interlock works in the direction the design assumes; and the **gauge-LED
regrouping**, which Phase 3 Task 3b fixed in `gen_shook_pcb.py` and Task 9's regeneration
realised on the board — the four now share one row and span under 25 mm, asserted both at
generation time and by `tests/test_placement.py::test_the_four_gauge_leds_are_contiguous`.

---

### Discharged: the Phase 3 entry criteria

**Everything from here to the end of this section is history, kept because the reasoning was
sound and a reader needs to know these gates were closed rather than forgotten.** All three
staleness criteria below closed on 2026-09-13 when Task 9 regenerated the board: it now contains
all 142 components, and `tests/test_board_agrees_with_schematic.py` asserts board-vs-schematic
agreement on every value and footprint on every suite run, which is the durable form of what
these three criteria checked by hand.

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

**The routing workflow is now four steps, not five** — `route → fill → fill → drc`, commands in
`hardware/README.md`. **Skipping either fill still makes the DRC report structurally incapable of
telling a good board from a bad one**, and that has not changed. What changed is the *stitch* step
between them; see the next trap.

**A pour is not a plane — ON TWO LAYERS.** That was true of this board through Phase 2 and is the
reason `stitch_ground_islands.py` and the router's own `repair_pour_islands()` both exist: bottom-
layer tracks cut the `B.Cu` pour into 8 islands, and a ground via left on a 10 mm² island is an
**open circuit that every rendering hides**.

**On four layers the premise is void, and it was measured rather than argued.** `In1.Cu` and
`In2.Cu` are poured and never routed, so nothing can cut them; a through via reaches both planes
the instant it exists, and `B.Cu` copper has no planar adjacency to inner-plane copper. Measured on
the regenerated board: **one filled polygon per plane**, 5697.4 mm² each (`routing.md`,
*"Ground planes as filled"*; asserted every run by
`test_each_ground_plane_filled_as_exactly_one_polygon`). The same parser pointed at the Phase 1
board still reports **7** polygons, which is what makes that "1" a measurement and not a parser
that can only say one thing.

**So do not run `stitch_ground_islands.py` on this board.** Beyond being redundant it is now
*wrong* here: its `filled_islands()` regex-matches every `filled_polygon` from the first `(zone` to
end-of-file and **discards the captured layer**, so on a two-zone board it pools both planes and
treats the smaller as a fragment of the larger — stitching two layers that are the same net and
were never disconnected. Task 10 owns retiring it. `repair_pour_islands()` is worse than inert: it
folds unrepairable strands into the same `failed` list `main()` reads as "ground pad with no
plane", so it can **raise a false open and change which routing attempt the loop keeps** (measured:
+8 vias, +48 segments, and a false failure reported on `U9.1`, a pad `drop_to_pour()` had already
connected). Design-review row 16.

**Appending copper to a filled board must use net NAMES, not codes.** `render_segments()` writes
`(net 66)`; pcbnew writes `(net "SUMV_AVG")`, and a pcbnew-re-saved board has **zero** top-level
`(net N "name")` declarations. A bare code resolves to whatever that number now means — it silently
split an unrelated net in half and produced dangling vias. Same file, same class: `inject_copper()`
anchors on `(embedded_fonts no)`, of which a re-saved board has **134** rather than 1, and it
*strips* existing copper — so it is wrong for any additive pass.

**An assert whose anchor is a SUBSTRING of a longer form passes while the thing it guards is
silently wrong.** This one cost a full route on 2026-09-13 and every check in the pipeline missed
it. `inject_copper()` anchored on `(embedded_fonts no)`; a footprint's own two-tab
`\t\t(embedded_fonts no)` *contains* the board-level one-tab form, so on a board that had been
through `kicad-cli pcb upgrade` the anchor matched **inside the first footprint** — and 1402
segments, 450 vias and both ground planes were written one level deep inside it. The assert meant
to catch exactly this passed, because it too was a substring test. The board opened, filled and
DRC'd without complaint. Two assertions and four tests now guard it; the general form is **anchor
on a parse, or on a line-anchored pattern, never on a bare `in` against text you did not write**.

**Regenerating the root schematic sheet silently orphans every child sheet.** `gen_shook.py` mints
a new UUID each run and the children embed it. ERC, netlist export, PCB generation and the whole
test suite once all passed with two of four sheets pointing at a root UUID that no longer existed.
Regenerate all four children after the root.

**Design rules do not live in the `.kicad_pcb`.** A `(rules ...)` block there makes KiCad refuse to
load the board; they belong in `shook.kicad_pro`. And `min_clearance` there is a *floor*, not the
clearance DRC applies between nets — that comes from the net class.

**`INNER_H_MM` = 21.5 is not a free number.** Three things bound it at once: the 18650 in its floor
bay (18.5 + clearance), `D11` (19.20 above the cavity floor — the THT `WP7113ID` USB-CONNECTED
indicator; until the Phase 3 regeneration the board called it `D10` while the schematic called
it `D11`, and since then both say `D11`), and `J3`'s barrel tip (21.30, i.e.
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
