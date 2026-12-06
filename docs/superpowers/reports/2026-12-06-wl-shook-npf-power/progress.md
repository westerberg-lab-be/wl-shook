# SDD ledger — plan: docs/superpowers/plans/2026-12-06-wl-shook-npf-power.md

Spec: docs/superpowers/specs/2026-12-06-wl-shook-npf-power-design.md (reachable, binding).
Branch: phase3-4layer-board (not main). Start HEAD 58e3be6. Baseline 149 passed.

## Pre-flight scan

| Rows | Produces vs consumes / self-consistency | Finding |
|---|---|---|
| T1 self | tests (Step 5) vs Step 7 values: rise 5.5/fall 5.0 vs assert FALL<RISE<=5.5, FALL>=4.0; ladder r_lo=100k verified in gen_shook_indicators.py; 11 new tests = 10 budget + 1 parser | consistent |
| T1→T2 | PARTS roles / OFF_DRAIN_UA keyed by role; T2 test maps MPN→role via PARTS | consistent |
| T1→T3 | VBAT_SENSE_R_HI/LO, gauge_thresholds_v() | consistent |
| T1→T4 | MARK_R_*, HOLD_R/C, PARTS marker_* | consistent; PACK_OK/hold node names not in plan net table → implementer names them (local nets) |
| T1→T5 | run.py generates benches from npf_budget + generator values | consistent |
| T1 marker → T2..T6 | committed_board tests skipped T2–T5, full suite from T6 | consistent with Global Constraints |
| T2 self | removes power+indicator USB parts together (shared nets) ; placement updated same task | consistent |
| T2/T3/T4 share gen_shook_pcb.py, gen_shook_indicators.py | sequential, no parallel dispatch | ok |
| T3 self | LED resistor today 392Ω from TEST_BTN | consistent |
| T4 self | detector CONTRACT_NETS gains SWAP/MARK_V/BUF_IN | consistent |
| T5 self | tests skip without ngspice | ok |
| T6 self | DRC json to /tmp per README | ok |
| T7 ← T1 | plate outline from its drawing (datasheet) | ok |
| T8 self | Step 2 carries spec §8.6 bench steps | consistent |

Ruling: work on branch phase3-4layer-board without a new worktree — it is a feature branch the user is already on and the plan/spec are committed there — cost if wrong: NP-F commits are interleaved with Phase 3 history; separable by commit range.

## Progress
Task 1: dispatched (BASE 58e3be6, implementer opus)
Task 1: report DONE_WITH_CONCERNS, commit fd5fbcb (160 passed; 33 committed_board + 127).
Ruling: NP-F plate Adafruit 2089 accepted provisionally (passive, unrated current, F970 not named) — spec leaves plate choice to builder; flag to owner at finish — cost if wrong: Task 7 mount geometry redone for another plate.
Ruling: inrush bound 1.88 A from J1's 2 A rating (Sony publishes no protection data) — conservative bound — cost if wrong: inrush element re-sized.
Ruling: SW1 -> E-Switch EG1218 (JS rated 6 VDC); Task 2 generates its footprint; Task 7 changes lid opening — spec pre-authorised.
Ruling: LTC4412HV GND/CTL + PACK_F bleed return via BSS138 gated from VBAT; Task 2 adds P-FET gate-source R >= 1.5 MΩ; Task 4 adds hold-timer set diode — carried into those dispatches.
Ruling: test_placement_generator stays unmarked; Task 2 must keep it green by updating gen_shook_pcb.py (plan Task 2 Step 5/7).
Task 1 review (fd5fbcb): spec ❌, Needs fixes — I1 hold-time worst case ignores set/reset diode residual; I2 parser test lacks _ensure_netlist(); I3 inrush bound not from pack/contact data.
Task 1: Ruling: I3 (inrush bound from pack-protection/contact data) — no such data exists (Sony unpublished, Adafruit 2089 unrated); accept 1.88 A bound from J1's 2 A rating as provisional, keep UNVERIFIED label, raise with owner at finish — cost if wrong: inrush resistor + plate re-chosen later, no board rework beyond a resistor value/footprint.
Task 1: Ruling: V_start = GAUGE1 (at VBAT = bank) and V_min_LDO includes only SW1's drop — physically correct (during holdover the pack and its series parts are gone); spec §5.3/§4.3 text gets a dated correction note in fix round 1 — cost if wrong: none, the bank already has margin (0.1575 vs 0.1261 F).
Task 1: Ruling (I1): the 1.5–3.0 s hold window must hold for any pack absence >= 1 s (a deliberate swap); shorter accidental knock-outs may hold shorter but must still be >= 1.0 s — spec fixes T_hold=2 s nominal only; the 1.5 s floor was the plan's — cost if wrong: a sub-second knock-out shows a slightly shorter marker.
Task 1: minor (deferred): pack-present thresholds quoted at nominal with zero comparator VIO/VHYS error (worst rise 5.579 V).
Task 1: minor (deferred): ideal-diode forward drop not counted numerically (add series_drop_v()).
Task 1: minor (deferred): OFF_DRAIN_UA["bank_balance"]=0.1 from typical extrapolated to 65 °C, not a 25 °C max.
Task 1: minor (deferred): LP2951 comments disagree (MOSFET vs PNP pass device).
Task 1: minor (deferred): npf_budget docstring points at .superpowers/sdd report (process artifact).
Task 1: minor (deferred): PNP300 body may exceed DIN0414 footprint — check in Task 2.
Task 1: minor (deferred): parse_component_fields ends block at "(libsource" — fragile if absent.
Task 1: fix round 1 implemented (5815450; 163 passed). Re-review dispatched (sonnet).
Ruling (for Task 4): marker topology follows npf_budget (polarity and threshold source as implemented there, 1N4148W set diode, HOLD_R 576k, 1.00M/249k threshold divider), not the plan's Task 4 prose — npf_budget is the tested source of values; plan prose predates it — cost if wrong: Task 4 re-wires one comparator input.
Task 1: minor (deferred): pack absence < ~60 ms is never detected (t_hold_s returns 0) — acts as bounce rejection; document in Task 4.
Task 1: fix round 1/5 (3 addressed, 0 open; commits fd5fbcb..5815450)
Task 1: minor (deferred): hold-timer Vf is a 25 °C figure; no temperature range stated (cold raises residual).
Task 1: minor (deferred): "~400 nA leakage headroom" comment not test-checked.
Task 1: complete (commits 58e3be6..5815450, review clean after 1 fix round)
Task 2: dispatched (BASE 5815450, implementer opus)
Task 2: report DONE_WITH_CONCERNS, commit 1629acd (not committed_board: 128 passed; ERC 0).
Ruling: REGION_EXPFACE/REGION_POWER boundary moved 59/60 -> 38/39 to fit the power parts — allowed by the dispatch if stated; floorplan.md updated in Task 6 — cost if wrong: Task 6 placement/routing reworks regions.
Ruling: enclosure LID_OPENINGS touched in Task 2 (EG1218 footprint id, LED count 4->3, USB LED gone) to keep an unmarked netlist test green — minimal, Task 7 re-derives the bore — cost if wrong: none beyond Task 7.
Ruling: added 1 µF LDO input cap (SLVS582L §7.1.2) accepted — datasheet-required with bank ESR > 0.5 Ω.
Task 2: minor (deferred): gen_shook.py overwrites shook.kicad_pro with a stub (pre-existing behaviour; restored from HEAD).
Task 2 review (1629acd): spec ❌/Needs fixes — I1 OFF-drain test trusts names/MPNs, doesn't pin BSS138 gating, over-exempts VBAT-bridging parts; I2 (plan-mandated) hidden BOM params don't reach shook-bom.csv (README --fields), test truthiness-only. ⚠️ LTC4412 GATE ~0.4 V below its GND with SW1 OFF — check abs max.
Ruling: I2 fixed now in Task 2 fix round (implementer may edit hardware/README.md's BOM --fields and regenerate shook-bom.csv) rather than deferred to Task 8 — the BOM is regenerated every task, so deferring leaves it wrong for 6 tasks — cost if wrong: none.
Ruling: ⚠️ LTC4412 GATE-below-GND with SW1 OFF enters the fix round as a datasheet check — confirmed real gap until checked against abs max.
Task 2: minor (deferred): npf_budget.PARTS["inrush"].footprint still names stock DIN0414 while schematic uses FOOTPRINT_INRUSH — two sources of truth.
Task 2: minor (deferred): ESR_max field has no unit ("0.400").
Task 2: minor (deferred): PNP300 footprint silkscreen lands on pads (x=1.25/13.99 vs pads to 1.2/14.04) — will show as silk-over-copper in Task 6 DRC.
Task 2: minor (deferred): region-overlap test not updated for REGION_POWER/REGION_SENSOR overlap (39–49 x, 43–47 y); rule only in code.
Task 2: minor (deferred): no regression test for real_bbox off-centre circle fix.
Task 2: minor (deferred): enclosure comment still says count=4 beside count 3.
Task 2: minor (deferred): annotations hard-code 6.0 V and 10.8 V instead of reading npf_budget.
Task 2: minor (deferred): refs["ideal_diode"] also carries BSS138 + R_gs; pack_sense_r carries the bleed (interface deviation — tell Task 4).
Task 2: fix round 1 implemented (f0ea979; 130 passed not-committed_board; ERC 0). Added BAT54T1G clamp GND_SW->PACK_ID (LTC4412 GATE abs max -0.3 V vs GND was violated with SW1 OFF).
Ruling: cell 2.7 V rating carried in the existing BOM Voltage column instead of a new V_rated column — one column per meaning, matches how other caps' ratings already read — cost if wrong: a column rename.
Task 2: minor (deferred): BAT54 clamp margin 0.245 V vs 0.3 V holds at 25 °C only; no cold max in datasheet.
Task 2: fix round 1/5 (3 addressed, 0 open; commits 1629acd..f0ea979)
Task 2: minor (deferred): OFF-state reverse leakage of the BAT54 clamp (bank->GND_SW, bounded by already-budgeted sinks) not written down; no gnd_clamp row in OFF_DRAIN_UA.
Task 2: minor (deferred): 8-case OFF-drain mutation proof lives only in a scratch script, not committed as a test.
Task 2: minor (deferred, check in final review): pack absent + bank charged => LTC4412 GATE ~8 V above its own GND (GND_SW floats low) — not checked against 4412hvfs GATE ratings.
Task 2: complete (commits 5815450..f0ea979, review clean after 1 fix round)
Task 3: dispatched (BASE f0ea979, implementer sonnet)
Task 3: report DONE, commit e6f4eb7 (132 passed not-committed_board; ERC 0).
Task 3 review (e6f4eb7): ✅ Approved, no Critical/Important.
Task 3: minor (deferred): test_gauge_led_current_stays_inside_the_leds_rating_at_a_full_pack never checks the LED rating (parity only) — rename or add abs-max assert.
Task 3: minor (deferred): retained 1S COMMON-MODE paragraph unlabelled as 1S.
Task 3: minor (deferred): on-sheet CURRENT BUDGET SUMMARY still 1S wording; momentary draw at 8.4 V ~13.4 mA + LM339 not reflected.
Task 3: minor (deferred): schematic generators mint random uuids every run → ~1500 lines churn per regeneration (pre-existing).
Task 3: complete (commits f0ea979..e6f4eb7, review clean)
Task 4: dispatched (BASE e6f4eb7, implementer opus)
Task 4: report DONE_WITH_CONCERNS, commit 622b40d (139 passed not-committed_board; ERC 0).
Ruling: REGION_MARKER (34,3,49,15) in the previously empty sensor band accepted provisionally — the marker didn't fit REGION_DETECTOR and the power corner has 0.5 mm slack; reviewer to check floorplan.md's reason for leaving that band empty — cost if wrong: re-place ~11 parts in Task 6.
Ruling: power-on with a pack seated shows no marker (POR holds outputs low) — spec §6 does not require it; documented on sheet — cost if wrong: power-on transient not masked (it wasn't before either).
Task 4: minor (deferred, final review): existing 2.2 µF averaging caps use a footprint narrower than WIMA's 7.2 mm part (pre-existing, found in passing) — fab-relevant, check before Task 11.
Task 4: minor (deferred → Task 7): hold film cap stands 13 mm (cavity 13.9 mm).
Task 4: minor (deferred → Task 5): comparator B uses internal hysteresis only; simulate.
Task 4 review (622b40d): ✅ Approved, no Critical/Important. REGION_MARKER ruling confirmed: XY-clear of clamp pillar and boss; no floorplan constraint broken.
Task 4: carry → Task 6: update floorplan.md with REGION_MARKER row and fix "nothing else" sentence (lines ~301-309); route PACK_SENSE (~750 kΩ static node, power corner → y≤15) around the sensor shelf's high-pass nodes.
Task 4: carry → Task 7: hold cap WIMA MKS2 H13 mm at ~(35–42, 3–15) vs ~13.9 mm headroom.
Task 4: minor (deferred): test_every_power_sheet_ic_is_certified_non_switching now scans detector too; message says "power-sheet ICs".
Task 4: minor (deferred): one assert uses MCP6004 pin number "12" instead of pin name.
Task 4: minor (deferred): schematic labels overlap left-side pin names (project-wide cosmetic).
Task 4: complete (commits e6f4eb7..622b40d, review clean)
Task 5: dispatched (BASE 622b40d, implementer opus)
Task 5: report DONE_WITH_CONCERNS, commit 3ca298f (149 passed + 1 xfail strict; spice ~25 s). wl.yaml gains ngspice (correct per CLAUDE.md).
Ruling (C1, design miss, simulated): an overlong swap shows the 124 mV marker for 99–158 s while +5V5 is out of regulation from 21–35 s — violates spec §6.1 "holdover exhausted → output collapses toward 0 V". Add a rail-failure override (mechanism implementer's choice, e.g. LP2951 ERROR open-collector forcing the marker level / BUF_IN to AGND) so SHOOK_OUT < 50 mV within 2 s of +5V5 leaving regulation; flip the xfail to a pass. Constraints: no new OFF drain upstream of SW1, normal-operation error < 1 mV, no oscillator — cost if wrong: one extra part/net on the detector or power sheet.
Ruling (C3): change the three LTC1966 input-coupling caps (C25/C29/C33 class, 1 µF) to 0.1 µF so §8.4(c) passes at the 0.25 g setting too — the new ~0.2 Hz input pole sits a decade below the 2 Hz contract high-pass; implementer must show in-band gain at 2 Hz and 10 Hz changes < 1 % and the existing contract tests stay green; if not, stop and report — cost if wrong: revert three values.
Ruling (C4): resolve the simulated 0.40 V GATE-below-GND excursion at switch-off (abs max −0.3 V): confirm or refute the assumed GND-GATE junction from the 4412hvfs datasheet; if real, fix by values/parts and simulate — cost if wrong: one extra clamp part.
Ruling (C2): inrush measured from 2 µs after contact (entry-cap spike through 20 mΩ with no lead inductance is unphysical) — accepted, documented in test + results.md.
Task 5: concern fixes implemented (1350deb; 164 passed not-committed_board, no xfail; ERC 0). C1 via TLV7041 on VBAT pulling MARK_V to AGND (LP2951 ERROR trips 2.2–3.5 s too late); C3 0.1 µF (−0.49 % @2 Hz, −0.02 % @10 Hz, rests on LTC1966 typ 8 MΩ); C4 100 Ω + 1 µF snubber GND_SW→PACK_ID (−0.04 V).
Ruling: beyond ~79–158 s absence (+5V5 < ~1.6 V) the bench reads up to 131 mV as comparators release — every op-amp is below its minimum supply there, so the model, not the part, decides it; record as a bench-verification item (spec §8.6) rather than design further — cost if wrong: a dead-and-unswapped box could record a marker-like level after ~80 s; post-hoc distinguishable by duration.
Ruling: REGION_MARKER y1 15→24 accepted (pillar clearance test passes; sensor shelf y≥25) — cost if wrong: re-place in Task 6.
Task 5 review (622b40d..1350deb): ✅ Approved, no Critical/Important. "Leaves regulation" = +5V5 < 5.340 V band floor (matches spec §8.4(a)).
Task 5: minor (deferred): "placed last so no designator moves" comments false (gen_shook_power.py:539, gen_shook_detector.py:1285); report mixes numberings.
Task 5: minor (deferred): models.lib:238 wrong rationale for omitting MCP6004 VOS (absolute tests; margin holds — state margin).
Task 5: minor (deferred): results.md:85 trip range 5.518–5.655 vs budget 5.517–5.654.
Task 5: minor (deferred): report cites TLV7041 VOL/ICC to §5.8 (is §5.7).
Task 5: minor (deferred): run.py retypes RG_A_NOMINAL, FERRITE_DCR_FALLBACK, ADXL354_SENS; `run.py --results` CLI reads shook.net without re-exporting.
Task 5: carry → Task 8 (§8.6 bench list): C3 in-band margin needs LTC1966 ZIN ≥ 6.2 MΩ (8 MΩ typ, no min); >~80 s absence with +5V5 < 1.6 V output up to 131 mV (model-decided).
Task 5: complete (commits 622b40d..1350deb, review clean after controller-ruled concern fixes)
Ruling (Task 6 scope): fix the pre-existing averaging-cap footprint (2.2 µF film, footprint narrower than WIMA's 7.2 mm body) and the PNP300 silk-over-pads in Task 6, before routing — both are board-geometry defects that otherwise reach fab outputs (Task 11) — cost if wrong: small scope addition to Task 6.
Task 6: dispatched (BASE 1350deb, implementer opus)
Task 6: report DONE, commit 28207ab (full suite 196 passed, 6 xfailed strict "Task 7: enclosure rework"; 88/88 nets, 0 unconnected; byte-identical regen). Router bug fixed (absolute pad angle in rotated footprints). Routing closed on attempt 4/4 — thin margin.
Ruling: PACK_SENSE 0.55 mm from driven HP_X in a shared channel accepted — HP_X is a low-impedance op-amp output, PACK_SENSE is a static node into a comparator with ~125 mV hysteresis at the sense node; mV-level coupling cannot flip it, and the 1.0 mm floor to high-impedance FA_/FB_ nodes is tested — cost if wrong: a reroute.
Task 6: carry → Task 7: averaging caps now 13 mm tall (plus hold cap 13 mm).
Task 6: carry → Task 8: design-review.md quotes the old README BOM command.
Task 6 review (28207ab): ✅ Approved, no Critical/Important. DRC re-run by reviewer: 0 unconnected, same 4 categories (silk_overlap 194, silk_over_copper 110, courtyards_overlap 1, npth_inside_courtyard 1). Byte-identical regen = implementer claim only.
Task 6: minor (deferred): rotation test always uses library angle 0 — doesn't discriminate fix from footprint-rotation-only reader; add nonzero-library-angle cases.
Task 6: minor (deferred): read_pads doesn't assert pad angle % 90 == 0.
Task 6: minor (deferred): quiet_node_separation ignores vias (today's via approaches 11.35/19.2 mm, fine).
Task 6: minor (deferred): silk_over_copper 33→110 unexplained in routing.md (96 ref text on new 0603s, 14 pre-existing ADXL354 custom silk); check_silk_clears_pads only applied via check_tht.
Task 6: minor (deferred): stale notes — rotation docstring "17 of 133 at 90°", routing.md route-time quote, design-review.md:36 old BOM command.
Task 6: minor (deferred): local_courtyard circle → bounding box over-approximates.
Task 6: complete (commits 1350deb..28207ab, review clean)
Task 7: dispatched (BASE 28207ab, implementer opus)
Task 7: report DONE, commits a1b2b27 (feature) + 36b94cf (un-mirror enclosure in Y: bosses had missed board holes since enclosure Task 12 — KiCad y-down). 213 passed, no xfail.
Ruling: plate on a wing on the base's +X wall (not lid top) accepted — on the lid it covers every opening and insertion loads the clamp-pillar preload, both spec §7 constraints — cost if wrong: plate mount moves.
Ruling: INNER_H_MM stays 21.5 (BNC 13.70 + 0.20) with a 1.8 mm lid relief pocket over the 15.5 mm bank cells — avoids sinking the BNC barrel — cost if wrong: lid pocket re-derived.
Ruling (C1, board, from Task 7): J2 BNC mating plug's coupling sleeve (~14.5 mm OD, unsourced) likely collides with 13 mm film caps C28/C32 at 6.7/7.1 mm from the BNC axis — a real fab-blocking risk introduced when Task 6 enlarged the film caps. Fix after Task 7 review as a Task 6 fix round: source a BNC plug sleeve OD/height (cite), add a placement keep-out (no part taller than the plug's lowest sleeve edge within its radius + margin) with a test, re-place, re-route, re-fill, DRC 0 unconnected, full suite green — cost if wrong: one extra board regeneration.
Task 7 review (28207ab..36b94cf): Needs fixes. Mirror fix independently verified TRUE (reviewer's own kicad-cli exports: y negated, top=+Z); both rulings hold; xfails resolved. I1: plate's lower nuts (z 28.0, 0.5 mm above lid top) overlap lid rim in plan → lid can't be lifted with plate bolted; untested, undisclosed.
Ruling (I1): capture the plate fasteners so nothing projects inward past the wing's inner face into the lid's lift-off column (captive nut pockets / heat-set inserts from outside, screw-tail length rule); add a test that the seated lid's lift-off column misses all fastener hardware — servicing JP1/JP2 must not require de-mounting the plate — cost if wrong: wing thickens a few mm.
Task 7: minor (deferred): BUSHING_D_MM comment (gen_enclosure.py:275-280) still states the backwards stiffness claim.
Task 7: minor (deferred): face-choice table quotes RV1 distance 9.8 mm from pad 1 (should be 8.84 from the screw).
Task 7: minor (deferred): test_lid_openings_clear_the_tall_parts_next_to_them only checks bores vs other openings' parts (BNC Ø16 bore over C28/C32) — rename or widen.
Task 7: minor (deferred): "south" in sensor_clamp_centre docstring / test name vs y-down frame; floorplan.md:10 "origin lower-left".
Task 7: minor (deferred): PACK_ENVELOPE test tautological; mirror oracle doesn't assert KiCad top=+Z.
Task 7: fix round 1 implemented (f0f834e; 214 passed). Nuts captive in a 7.8 mm wing; lift-off sweep test. Base now 109.8 × 96 × 111.95 mm (wing stands up the +X wall for the 96 mm plate).
Task 7: fix round 1/5 (1 addressed, 0 open; commits 36b94cf..f0f834e)
Task 7: minor (deferred): captive plate nuts unretained when the plate is off; plate thickness at holes unpublished → screw length chosen at first article.
Task 7: complete (commits 28207ab..f0f834e, review clean after 1 fix round)
Task 6 (reopened): BNC mating-plug sleeve vs C28/C32 film caps — dispatched as Task 6 fix round 2 (BASE f0f834e) to the Task 6 implementer.
Task 6: fix round 2 implemented (0822908; 216 passed). Plug nut OD 14.50 (MilesTek MTCN0001), reach 10.52 mm below jack face (MIL-STD-348B Fig. 301-2 dim S), face 13.70 mm → lowest edge 3.18 mm; keep-out r 8.25 mm; routed attempt 3/4.
Ruling: VBAT branch to SW2.1 (TEST button: LM339 + 3 gauge LEDs, ≤ ~16 mA momentary) at 0.2 mm width accepted — far within a 0.2 mm trace's capacity — cost if wrong: one track width.
Task 6: minor (deferred): BNC jack height 13.70 mm from TE drawing, but BOM part is Amphenol 112404 — verify height before fab.
Task 6: fix round 2/5 (1 addressed, 0 open; commits f0f834e..0822908). Reviewer re-ran DRC: 0 unconnected, same 4 categories.
Task 6: minor (deferred): KEEPOUT_ROW_STEP_MM = 0.5 empirical (router chaotic w.r.t. placement).
Task 6: complete again (commits through 0822908)
Task 8: dispatched (BASE 0822908, implementer opus)
Task 8: report DONE_WITH_CONCERNS, commit ae7476e (216 passed; ERC 0; DRC 0 unconnected; wl-check pass w/ C007 note). Found wl-juicer branch wl-juicer-build §7.3 already uses NP-F (spec §9 corrected, dated); wl-juicer excludes NP-F packs with their own USB port (ground-bond) — owner item.
Ruling: LTC4412 GATE ~8 V above its GND with pack out + bank charged stays open for the final whole-branch review to check against 4412hvfs (logged since Task 2).
Task 8 review (0822908..ae7476e): Needs fixes. All numbers traced OK; no contract value moved; §7 untouched. I1: wl-works has no wl-shook line on any ref — "retire the wl-works copy" is false. I2: wl-juicer NP-F §7.3 exists only on LOCAL unpushed wl-juicer-build (69 ahead of origin) — claims must say so. I3: §8.2a omits bench item 4(d) (override path in normal operation) required by NP-F spec §8 item 6.
Task 8: minor (deferred): floorplan.md:91 REGION_MARKER row says "1.27 s hold" (nominal 2.040 s, window 1.61–2.68 s).
Task 8: minor (deferred): §8.2a rails criterion drops "+5V5 ptp < 10 mV"; "§8.4 (a)–(d)" should be "§8 item 4".
Task 8: minor (deferred): CHECKPOINT "Carried, not blocking"/"Then, in rough order" sit under the bench-items heading.
Task 8: minor (deferred): interface-note grounding row holds only for port-less packs; add a "pending owner ruling on ported packs" pointer in the swap rule.
Task 8: fix round 1 implemented (53b313d; 216 passed).
Task 8: fix round 1/5 (3 addressed, 0 open; commits ae7476e..53b313d)
Task 8: complete (commits 0822908..53b313d, review clean after 1 fix round)
Final review: dispatched over 62777ca..HEAD (NP-F work only; earlier Phase 3 commits on this branch were reviewed under their own plan).
Final review (62777ca..53b313d): With fixes. No Critical. GATE abs-max resolved COMPLIANT per 4412hvfs p.2 (GATE ≤ max(VIN,SENSE)+0.3 V). I1 ported-pack grounding qualification; I2 SW1-OFF contact back-feed unanalysed; I3 plate retention/orientation on vertical wing; M1–M7 docs/test edges. Must-fix: I1, I2, I3, M1.
Ruling: final fix wave is docs/tests/first-article only — no board/schematic/enclosure regeneration — reviewer found no design change needed — cost if wrong: a later regeneration.
Final fix wave: dispatched (BASE 53b313d) with final-fix-findings.md.
Final fix wave implemented: 394b89f, 61299a7 (218 passed). Fixer found worst-case swap cue 6.516 V incl. LM339 input currents (0–70 °C) → 11.4 s at 10 mA floor, ≥ 19.9 s at 5.94 mA datasheet load.
Final fix wave re-review: all 11 addressed, no new breakage (53b313d..61299a7).
Ruling: worst-case holdover 11.4 s (6.516 V cue, 0–70 °C, 10 mA floor) vs the 15 s requirement — not changed now; documented and surfaced to the owner; the fix if wanted is raising GAUGE1 (a resistor change + board regeneration) — cost if wrong: a swap at a worst-case cue near end of bank life could drop out before 15 s.
Ruling: plan workspace (.superpowers/sdd/2026-12-06-wl-shook-npf-power) NOT deleted — ~66 committed bare "task-N-report" mentions point into it and it holds the only copy of implementer reasoning; it is git-ignored so keeping it costs nothing — cost if wrong: stale scratch on disk the owner can rm.
