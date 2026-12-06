# Task 2 report: NP-F entry and holdover bank replace USB charging and the doubler

Status: DONE_WITH_CONCERNS
Commit: 1629acd feat(power): NP-F entry and holdover bank replace USB charging and the doubler
Branch: phase3-4layer-board (base 5815450)

## What was implemented

- **`hardware/gen/gen_shook_power.py`** was rewritten.
  - `_place_pack_entry` builds the NP-F entry, ideal diode, inrush resistor, holdover bank, balancer and power switch.
  - In `_place_ldo`, the LP2951 IN pin is on VBAT, with a new 1 µF input capacitor.
  - `_place_reference` is unchanged.
  - `_place_annotations` was rewritten (chain, OFF state, inrush labelled UNVERIFIED, headroom from `npf_budget`, bank, reference, switch).
  - `CONTRACT_NETS = ["VBAT", "+5V5", "+3V0REF", "AGND", "PACK_SENSE"]`.
  - PWR_FLAGs: VBAT, AGND, PACK_F, VHOLD, GND_SW.
- **`hardware/gen/gen_shook_indicators.py`**: the charge-status and USB-CONNECTED indicators were removed, along with their constants, notes and VBUS budget lines. `CONSUMED_NETS_DOCUMENTED` = VBAT, +3V0REF, AGND.
- **`hardware/gen/gen_wl_shook_lib.py`**: the LM2660 symbol was replaced by ALD810025 (SOIC-16).
- **`hardware/gen/gen_wl_shook_footprints.py`**: generates `SW_Slide_SPDT_E-Switch_EG1218` and `R_Axial_PNP300_L12.5mm_D5.1mm_P15.24mm_Horizontal`. The PNP300 courtyard covers L 12.5 × ØD 5.1 + 0.25 mm. A THT round-trip check was added.
- **`npf_budget.py`**: the SW1 footprint nickname was fixed (`wl-shook:`).
- **`sym-lib-table`**: added Power_Management, which the LTC4412 needs.
- **`hardware/gen/gen_shook_pcb.py`** placement changes:
  - Region boundary moved (see below).
  - The J1 + holdover-bank strip is reserved along the bottom edge first.
  - Every IC's passives travel with it as a Cluster: LDO, ideal diode, pack entry, reference, and the gauge comparator with its 12 resistors and capacitors.
  - The J2, doubler and U3 reservations are gone.
  - The gauge LED bar is now 3 LEDs, anchored on the region rather than on J2.
  - New helpers `ic_side_cluster` and `row_cluster` (row_cluster handles rot 0/90 via `place_point`'s transform).
  - Bug fix in `real_bbox`: a circular courtyard is centred on the raw box's first point, not on the placement point. `CP_Radial_D8.0mm` is centred 1.75 mm off its origin, and the old code reported false bank-cell collisions.
- **`enclosure/gen_enclosure.py`** `LID_OPENINGS` follows the current netlist:
  - EG1218 footprint id, same bore;
  - the USB LED opening removed;
  - LED_1206 count 4 → 3.

  This was needed because the unmarked `test_lid_openings_resolve_correctly_against_the_current_netlist` failed otherwise. The bore re-derivation is left to Task 7.
- **`hardware/shook/design-review.md`** row 12: a re-derivation was appended. §7 sign-off is untouched.
- **Regenerated**: the sheets, `shook.kicad_sch`, `erc.rpt`, `shook-bom.csv` (README field list), `wl-shook.kicad_sym` and the 2 new `.kicad_mod` files. `shook.kicad_pcb` was NOT regenerated (Task 6).

## Topology, net by net

| Net | Parts (current refs) |
|---|---|
| PACK_RAW | J1 pin 1 (NP-F +); D1 SMAJ11A to AGND (V_standoff 11 V, V_clamp_max 18.2 V); FB1 220R@100MHz (Z_min 165R, I_rated_min 1.88 A) |
| AGND | J1 pin 2 (NP-F −), the system ground |
| PACK_F | FB1 out; C 1 µF 50 V X7R to AGND; R 3.01 M to PACK_SENSE; R 100 k bleed to GND_SW; LTC4412HV VIN (1); AO4407A drain |
| PACK_SENSE | 3.01 M / 1.00 M divider midpoint (contract net, consumed by Task 3) |
| GND_SW | LTC4412 GND (2) and CTL (3); bleed return; BSS138 drain. The BSS138 gate is on VBAT and its source on AGND, so with SW1 OFF the controller and bleed float and draw nothing. |
| ID_GATE | LTC4412 GATE (5); AO4407A gate; 1.50 M gate-source resistor to PACK_ID |
| PACK_ID | AO4407A source; LTC4412 SENSE (6); inrush R 4.7 Ω PNP300 to VHOLD |
| VHOLD / BANK_3 / BANK_2 / BANK_1 | 4 × 1 F, 2.7 V cells in series to AGND; ALD810025 balancer across the taps; SW1 common |
| VBAT | SW1 throw; LP2951 IN (8); new 1 µF IN cap; BSS138 gate; gauge divider (indicators) |
| +5V5 / LDO_OUT_ESR / LDO_FB | Unchanged: R8 1.0 Ω + C7 10 µF, 34.8 k / 10.0 k divider, C6 10 nF feedforward |
| +3V0REF | REF3030 from +5V5 (unchanged) |

SW1 pin 3 and LTC4412 STAT (4) are no-connects. The body diode charges the bank while OFF, which is expected per the ruling.

## Parts

**Removed**:
- USB-C J2, CM choke, USB TVS, CC pull-downs and entry cap;
- BQ21040 charger and its program/thermistor parts;
- the 18650 cell holder;
- LM2660 doubler, pump caps, B5817W bootstrap Schottky, doubler LC (L2 + shunt);
- charge-status LED and resistor;
- USB-CONNECTED indicator (MMBT3904, 5 mm LED, 2 resistors).

**Added**:
- J1;
- SMAJ11A;
- 220R ferrite;
- entry cap;
- 3 resistors (sense divider + bleed);
- LTC4412HV, AO4407A, 1.50 M gate-source resistor, BSS138;
- 4.7 Ω PNP300;
- 4 × 1 F cells;
- ALD810025;
- EG1218 SW1;
- LDO input cap.

The placed count went from 142 to 131.

## Region boundary move (the ruling's "state exactly what and why")

`REGION_EXPFACE` x1 moved from 59.0 to 38.0, and `REGION_POWER` x0 from 60.0 to 39.0.

The new power content is about 770 mm² of courtyard. The old 33 × 23 mm box held about 735 mm² after H4.

| Attempt | Packed to y (board ends at 66) |
|---|---|
| Single tallest-first pack, 33 mm wide | 83.8 |
| Single tallest-first pack, every boundary from x=45 down to x=31 | 72.4 |
| Two-pass strip + clusters (final) | power 65.5, expface 61.5 |

The two-pass placement fits only in a narrow window:
- Below x1 = 37.15, SW2 no longer fits beside H2.
- Above px0 = 39.9, the J1 + bank strip (53.1 mm) wraps.

Because REGION_POWER now starts left of REGION_SENSOR's right edge (49), there is an explicit obstacle on the sensor band. `self_check` reports 0 unexpected collisions and 0 off-board.

`floorplan.md` still describes the old split (Task 6, Step 6).

## Row 12 re-evaluation

Appended to the row, labelled "Re-derived 2026-12-06, not measured":
- The output side is unchanged: R8 1.0 Ω + C7 10 µF, which is inside both the Legacy (30 mΩ–5 Ω) and new-die (0–2 Ω) windows.
- The six direct bypass caps (C9, C28, C32, C36, C37, C41) still total 0.33 µF, so the corner is still 482 kHz. C6 is still the excluded feedforward.
- The input source changed: VBAT now comes from the bank through SW1. Bank ESR is 1.6 Ω new and 6.4 Ω at end of life, both from `npf_budget`. That is above 0.5 Ω, so SLVS582L §7.1.2 calls for an input cap, and C8 (1 µF) was added.
- Verdict: still pass on analysis only, gated by Task 14 check 10.

## ERC

`kicad-cli sch erc --exit-code-violations` reports 0 violations, rc=0. This was re-run after restoring `shook.kicad_pro`.

## TDD evidence

RED: `python3 -m pytest -q tests/test_netlist.py tests/test_placement_generator.py` gave "6 failed, 23 passed, 9 errors". The failing tests were:
- the five new netlist tests;
- the LDO-from-VBAT test;
- every placement-fixture test, which errored on "LM2660 not found" after the library change.

The full output is at a session scratch file (`red.txt`, not kept).

GREEN:
- `python3 -m pytest -q -m "not committed_board" tests/test_placement_generator.py tests/test_netlist.py` gave 38 passed.
- The full run `python3 -m pytest -q -m "not committed_board"` gave 128 passed, 33 deselected.
- `ruff check` on every changed Python file passes, as it did at HEAD.

## Files changed (commit 1629acd)

- enclosure/gen_enclosure.py
- hardware/gen/gen_shook_indicators.py
- hardware/gen/gen_shook_pcb.py
- hardware/gen/gen_shook_power.py
- hardware/gen/gen_wl_shook_footprints.py
- hardware/gen/gen_wl_shook_lib.py
- hardware/gen/npf_budget.py
- hardware/lib/wl-shook.kicad_sym
- hardware/lib/wl-shook.pretty/R_Axial_PNP300_L12.5mm_D5.1mm_P15.24mm_Horizontal.kicad_mod (new)
- hardware/lib/wl-shook.pretty/SW_Slide_SPDT_E-Switch_EG1218.kicad_mod (new)
- hardware/shook/design-review.md
- hardware/shook/erc.rpt
- hardware/shook/sheets/{detector,frontend,indicators,power}.kicad_sch
- hardware/shook/shook.kicad_sch
- hardware/shook/shook-bom.csv
- hardware/shook/sym-lib-table
- tests/test_bom.py
- tests/test_netlist.py
- tests/test_placement_generator.py

## Self-review findings and concerns

1. **Region boundary moved by 21 mm.** This is the ruling's alternative to BLOCKED. Task 6 must update `floorplan.md` and should look at the result on the real board; only `self_check` has verified it. The margins are thin: 0.85 mm on the expface side and 0.9 mm on the power side.
2. **`gen_shook.py` overwrites `hardware/shook/shook.kicad_pro`** with a minimal stub that drops the net classes and design settings. I restored it from HEAD and did not commit it. Anyone following the regeneration recipe will hit this. It predates this task.
3. **Enclosure `LID_OPENINGS` was edited outside the brief's file list** to keep an unmarked test green. The bore is still the old switch's, and Task 7 must re-derive it. The `committed_board`-marked enclosure tests still name the old footprints; they run against the frozen board.
4. **The hidden fields don't reach the CSV.** The new fields (V_rated, ESR_max, I_leak_max, V_standoff, V_clamp_max, Z_min) are not in the README's BOM `--fields` list. test_bom checks them from the schematic, but they never reach `shook-bom.csv`. Adding them to the README recipe is a Task 8 or owner decision.
5. **The LDO input cap (1 µF, VBAT) is not in the brief.** It was added per SLVS582L §7.1.2 because the bank's ESR exceeds 0.5 Ω.
6. **EG1218 footprint geometry is an assumption.** The body is assumed centred on pad 2, and the footprint has not been checked against a physical part.
7. **Task 3's work is still pending in the indicators sheet**: the VBAT "3.0–4.2 V" text and the 301 k gauge divider.
8. **The enclosure still reads J2 from the committed board.** `usb_port_board_x()` reads it, which is fine until Task 6 regenerates the board; Task 7 removes it.
9. **`test_bom` was rewritten to resolve parts by net** (OUT_PROT–SHOOK_OUT ferrite, PACK_RAW–PACK_F ferrite, PACK_RAW–AGND TVS, the 1 F cells) instead of the old L1/L2/FB1 designators. KNOWN_VALUES was re-verified. With the B5817W gone, the THT_ONLY check now rests on the 1N4148W alone.
10. **Nothing was measured.** The 1.88 A inrush keeps its UNVERIFIED label.

---

## Fix round 1 (commit f0ea979)

Status: DONE_WITH_CONCERNS

### Datasheet check: LTC4412HV GATE vs GND with SW1 OFF. It was a violation, and the circuit is now fixed.

The datasheet is 4412hvfs, read from the RS mirror nonprod.docs.rs-online.com/942b/0900766b8139281e.pdf.

- **The rating.** Absolute Maximum Ratings gives GATE as "–0.3V to the Higher of VIN + 0.3V or SENSE + 0.3V". The Electrical Characteristics header states: "All voltages are referenced to GND, unless otherwise specified."
- **The violation.** With SW1 OFF, the BSS138 is off. The 100 k bleed lifts GND_SW toward PACK_F, while GATE sits at PACK_ID through the 1.50 M resistor. PACK_ID is a body-diode drop (0.4–1 V) below PACK_F. That puts GATE 0.4–1 V below GND, past the –0.3 V limit.
- **The fix.** A BAT54T1G was added, with anode on GND_SW and cathode on PACK_ID. It is D2 in Device:D_Schottky on Diode_SMD:D_SOD-123, which is hand-solderable.
- **Why the fix holds.**
  - The clamp holds GND_SW at most one Schottky drop above PACK_ID.
  - The 1.50 M resistor pulls GATE to PACK_ID.
  - Nothing inside the unpowered controller can pull GATE below its own GND.
  - So GATE – GND ≥ –VF.
- **The numbers.**
  - Worst-case clamp current is a pack seated onto an empty bank: 8.4 V / 100 k plus the LTC4412's IQFH 32 µA, which is 116 µA.
  - onsemi BAT54T1/D Rev. 12 gives VF max 0.24 V at 0.1 mA and 0.32 V at 1 mA, at 25 °C.
  - Log-interpolated at 116 µA, that is 0.245 V, inside the 0.3 V limit.
  - These figures are in npf_budget: PARTS["gnd_clamp"], LTC4412_GATE_MIN_V, gnd_clamp_current_max_a() and gnd_clamp_vf_max_v().
  - They are cited on the sheet in the OFF note and the module docstring, and asserted in test_npf_budget.
- **Why the cathode is on PACK_ID, not on GATE.** A clamp on GATE would be the "external opposing leakage" that 4412hvfs says its few-µA IG(SRC) pull-up cannot overcome.
- **Current paths.**
  - The clamp's current flows pack → bleed → clamp → bank. That is charging, not OFF drain.
  - While SW1 is ON, the clamp is reverse-biased by the bank (IR 2 µA max at 25 V), which is a bank-only load.
- **The P-FET still cannot turn on while OFF.** The controller's gate drive cannot go below its GND, and its GND is at or above PACK_ID. So body-diode charging is unchanged.

### Important #1: the OFF-drain test now pins the gating

In tests/test_netlist.py:

- **New helper `_gated_controller_return`.** It resolves parts by MPN and pin NAME (from the netlist pinfunction, via `_pin_functions`), never by designator. It asserts that:
  - the LTC4412's GND and CTL share one net, and that net is not AGND;
  - the only path to AGND is an N-FET with D on that net, S on AGND and G on VBAT;
  - every resistor on the net has its other end on PACK_F (the bleed);
  - the only other part is the gnd_clamp MPN, with A on the net and K on PACK_ID;
  - anything else on the net fails.
- **New test** `test_the_ideal_diode_controller_returns_to_agnd_only_through_the_vbat_gated_fet` runs the helper.
- **The OFF-drain test's body moved into `_off_drain_unbudgeted`.** It calls the helper first.
  - A resistor maps to `power_gate` only if the helper proved it is the bleed. `_RESISTOR_ROLE_BY_NET` is gone.
  - VBAT was removed from `_CHAIN_NETS`.
  - SW1 is not exempted. It is budgeted instead, through its MPN as role `sw1`, which `OFF_DRAIN_UA` already counts (open-contact insulation). This is stricter than an exemption.
- **Proof that each assertion bites.** A session scratch script (`mutate_off.py`, not kept) feeds mutated copies of the real netlist to the test code. Command: `python3 a session scratch file (`mutate_off.py`, not kept)`

```
baseline: {'net': 'GND_SW', 'gate_fet': 'Q2', 'bleed': {'R3'}, 'clamp': 'D2'} unbudgeted: []
M1 LTC4412 GND/CTL->AGND: CAUGHT (assert: U1's GND is AGND itself: its 19-32 uA quiescent then drains the pack with SW1 OFF, and npf_budget.OFF_DRAIN_UA['ideal_diode'] = 0.0 is false)
M2 bleed->AGND: CAUGHT (unbudgeted: ["R3 (MPN '', role None, nets ['AGND', 'PACK_F'])"])
M3 R PACK_F-VBAT: CAUGHT (unbudgeted: ["R999 (MPN '', role None, nets ['PACK_F', 'VBAT'])"])
M4 R VHOLD-VBAT: CAUGHT (unbudgeted: ["R998 (MPN '', role None, nets ['VBAT', 'VHOLD'])"])
M5 BSS138 gate on PACK_F: CAUGHT (assert: parts on U1's GND net 'GND_SW' that are not the VBAT-gated return, a PACK_F bleed or the PACK_ID clamp -- each is a path the open switch may not inter)
M6 clamp K->AGND: CAUGHT (assert: parts on U1's GND net 'GND_SW' that are not the VBAT-gated return, a PACK_F bleed or the PACK_ID clamp -- each is a path the open switch may not inter)
M7 R GND_SW-AGND: CAUGHT (assert: parts on U1's GND net 'GND_SW' that are not the VBAT-gated return, a PACK_F bleed or the PACK_ID clamp -- each is a path the open switch may not inter)
M8 clamp removed: CAUGHT (assert: 'GND_SW' needs the BAT54T1G clamp to PACK_ID (the GATE -0.3 V absolute maximum while SW1 is OFF), found [])
```

### Important #2: the NP-F limits reach shook-bom.csv

- **hardware/README.md.** The BOM `--fields`/`--labels` lists now include ESR_max, I_leak_max, V_standoff, V_clamp_max and Z_min (16 columns). I added a note (6) that records why.
- **The cells' rating goes in Voltage, not a new V_rated column.** Voltage is the column every other capacitor's rating already uses. The reported problem, a blank Voltage on the 1 F row, is fixed by that. A second rating column would invite the two to disagree. **This deviates from the literal instruction to add V_rated**, so please confirm.
- **Units.**
  - ESR_max is now "0.4ohm", matching DCR_max's "0.5ohm".
  - Z_min is now "165ohm@100MHz".
- **Values now come from npf_budget**, not literals in the generator. New constants: TVS_V_STANDOFF_V, TVS_V_CLAMP_MAX_V, FERRITE_Z_MIN_OHM.
- **shook-bom.csv was regenerated** with the README command. The rows are:

```
"Reference","Value","Tolerance","Voltage","Dielectric","DCR_max","I_rated_min","ESR_max","I_leak_max","V_standoff","V_clamp_max","Z_min","Footprint","MPN","Manufacturer","Qty"
"C2-C5","1F","-10/+30%","2.7V","","","","0.4ohm","8uA","","","","Capacitor_THT:CP_Radial_D8.0mm_P3.50mm","DGH105Q2R7","Cornell Dubilier (Knowles)","4"
"D1","SMAJ11A","","","","","","","","11V","18.2V","","Diode_SMD:D_SMA","SMAJ11A","Bourns","1"
"D2","BAT54T1G","","","","","","","","","","","Diode_SMD:D_SOD-123","BAT54T1G","onsemi","1"
"FB1","220R@100MHz","","","","","1.88A","","","","","165ohm@100MHz","Inductor_SMD:L_0603_1608Metric","BLM18KG221SN1D","Murata","1"
```

- **test_bom compares values, not truthiness.** `test_parts_chosen_on_a_hidden_parameter_carry_it_to_the_bom` reads each limit from both the schematic and the committed CSV (`_bom_rows` expands grouped references) and compares it to the npf_budget figure:
  - Voltage, ESR_max and I_leak_max against BANK_CELL_*;
  - V_standoff and V_clamp_max against TVS_*;
  - Z_min against FERRITE_Z_MIN_OHM;
  - I_rated_min against inrush_peak_a() rounded to 2 dp;
  - the output ferrite's DCR_max for presence only, because it is not an npf_budget figure.
- **Proof that it bites.** Command: `python3 mutate_bom.py` (a session scratch script, not kept)

```
CSV from commit 1629acd (old 11-column --fields): CAUGHT: C2 Voltage: blank on the bom_mut.csv; C2 ESR_max: blank on the bom_mut.csv; C2 I_leak_max: blank on the bom_mut.csv
ESR_max blanked on the 1F row: CAUGHT: C2 ESR_max: blank on the bom_mut.csv; C3 ESR_max: blank on the bom_mut.csv; C4 ESR_max: blank on the bom_mut.csv
V_standoff 11V -> 9V: CAUGHT: D1 V_standoff: '9V' on the bom_mut.csv, npf_budget says 11
I_leak_max 8uA -> 8mA: CAUGHT: C2 I_leak_max: '8mA' on the bom_mut.csv, npf_budget says 8e-06; C3 I_leak_max: '8mA' on the bom_mut.csv, npf_budget says 8e-06; C4 I_leak_max: '8mA' on the bom_mut.csv, npf_budget says 8e-06
Z_min 165 -> 120: CAUGHT: FB1 Z_min: '120ohm@100MHz' on the bom_mut.csv, npf_budget says 165
```

### Other effects

- **Count and designators.** The placed count went from 131 to 132. The new clamp is D2, so the detector's 1N4148W moved from D2 to D3. test_bom's KNOWN_VALUES and count were re-verified. The row-12 references (R8, C7, C8, C6, C9, C28, C32, C36, C37, C41) were re-checked and are unchanged.
- **PCB.** The clamp is its own column in the ideal-diode Cluster. A probe redirected to the scratchpad gives power → 65.5 and expface → 61.5, with 0 unexpected collisions. The committed shook.kicad_pcb is untouched.
- **shook.kicad_pro.** gen_shook.py overwrote it again, and I restored it from HEAD again. It is not committed.

### Commands and output

- `kicad-cli sch erc --exit-code-violations -o hardware/shook/erc.rpt hardware/shook/shook.kicad_sch` gave "Found 0 violations".
- `python3 -m pytest -q -m "not committed_board" tests/test_bom.py tests/test_netlist.py` gave 35 passed.
- `python3 -m pytest -q tests/test_npf_budget.py` gave 14 passed.
- `python3 -m pytest -q -m "not committed_board"` gave 130 passed, 33 deselected.
- `ruff check` on the changed Python files gave "All checks passed!".

### Fix-round concerns

1. **The clamp's VF margin is stated at 25 °C only.** It is 0.245 V against 0.3 V. The datasheet tabulates no cold maximum, and Schottky VF rises when cold. The worst case is a transient (a cold insertion onto an empty bank). In steady state OFF, the clamp current is a few µA and VF is well under 0.2 V.
2. **V_rated was folded into Voltage** rather than added as its own column. This needs confirmation.
3. **The minors stay deferred, as instructed.**
