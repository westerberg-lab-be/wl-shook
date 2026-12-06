# Task 1 report — NP-F budget module, part selection, committed_board gate

**Status: DONE_WITH_CONCERNS.** Commit `fd5fbcb` on `phase3-4layer-board` (base 58e3be6).
Suite: 160 passed (149 + 11). `-m committed_board` 33 passed, `-m "not committed_board"` 127
passed (baseline split 33 + 116 = 149).

## What was implemented

- `hardware/gen/npf_budget.py` — every interface in the brief: `Part`, `PARTS`, `NON_SWITCHING`,
  `LOAD_MA`/`design_load_a()`, `v_min_ldo()`, `gauge_thresholds_v()`, `v_start()`, bank
  constants, `required_bank_c_f()`, `bank_c_end_of_life_f()`, `OFF_DRAIN_UA`/`off_drain_ua()`,
  `MARK_R_*`/`mark_v()`, `PACK_SENSE_R_*`, `PACK_PRESENT_RISE_V/FALL_V`, `HOLD_R/HOLD_C`,
  `t_hold_s()`. Extras (used by later tasks): `PACK_REF_R_HI/LO/FB`, `PACK_BLEED_R`, `ENTRY_C_F`,
  `pack_f_fall_time_s()`, `INRUSH_R_OHM`, `inrush_peak_a()`, `inrush_drop_v()`,
  `lp2951_dropout_v()`, `bank_esr_eol_ohm()`, `bank_series_v_rated()`, `HOLD_TH_*`, and a
  `python3 -m hardware.gen.npf_budget` dump. Every constant names its source.
- `check_shook_netlist.parse_component_fields()` — ref → {field: value} from `(fields ...)`;
  an empty `(field (name "Datasheet"))` reads back as `""`. Bounded per `(comp`, so a part with
  no fields cannot borrow a neighbour's. Verified it returns the same 142 refs as
  `parse_component_values()`.
- `committed_board` marker in `pyproject.toml`; 33 tests decorated in 5 files.
- `tests/test_npf_budget.py` (the brief's 10 tests verbatim) and
  `test_component_fields_parser_reads_the_mpn` (finds the LDO by Value, asserts MPN,
  Manufacturer, Footprint and the empty Datasheet field).

### How the committed_board set was found

Empirically, not by grep alone: I moved `shook.kicad_pcb` and `routing.md` out of the tree, ran
the suite, and restored them (git status clean afterwards). 25 failed + 19 errored. The 33 marked
are the 25 failures plus the 8 `test_routing.py` errors (its `board` fixture). The other 11
errors are `test_placement_generator.py`, whose fixture reads the committed board's bytes only
to prove the generator did not overwrite it, and builds its board in `tmp_path` — left unmarked
per the brief ("tests that build a board in tmp_path stay unmarked"). See concern 6.

## The SW1 decision — REPLACED

C&K JS Series datasheet (Farnell-hosted copy 3296256, catalog p. I-49), Specifications:
**"CONTACT RATING: 6 VDC @ 0.3A"**, contact resistance 70 mΩ max. Not rated for 8.4 V DC, so
`JS202011CQN` is replaced, as spec §4.2 item 6 pre-authorises.

Replacement: **E-Switch EG1218**, SPDT slide, THT. E-Switch drawing **P040040 Rev C** (10/30/07),
note 4 "ELECTRICAL RATING: 0.2A @30VDC", note 8 contact resistance 50 mΩ max, note 10
insulation 100 MΩ min, 3 × Ø0.90 mm holes on 2.50 mm pitch, body 11.6 × 4.0 × 5.4 mm, actuator
2.0 mm. Not in KiCad's stock library (EG1271 and EG1224 are; EG1218 is not), so `PARTS["sw1"]`
names a footprint `wl_shook:SW_Slide_SPDT_E-Switch_EG1218` that **Task 2 must generate**.

Why not C&K OS102011MS2QN1 (100 mA @ 12 V, stock KiCad footprint): its datasheet sits behind
littelfuse.com, which refused every fetch (403), and the Arrow/LCSC mirrors failed. I would only
have had DigiKey's parametric "100MA 12V" — not a datasheet. EG1218 was readable and has 2× the
current margin.

## Selected parts

| Role | MPN | Maker | Key figures (citation) |
|---|---|---|---|
| tvs | SMAJ11A | Bourns | VRWM 11 V; VBR 12.2–13.5 V; **IR 1.0 µA max @ VRWM**; VC 18.2 V @ 22 A (10/1000 µs) — Bourns SMAJ REV. 09/20, Electrical Characteristics table. Chosen over SMAJ9.0A (IR 10 µA = half the OFF budget). |
| ferrite | BLM18KG221SN1D | Murata | 220 Ω ±25 % @ 100 MHz (165 Ω min); DCR 0.050 Ω max (0.060 after test); 2200 mA @ 85 °C — Murata JENF243A_0003AN-01 §3. The 120 Ω parts fall to 90 Ω at −25 %, under the 100 Ω floor. |
| entry_c | GRM21BR71H105KA12L | Murata | 1 µF ±10 % 50 V X7R 0805; IR > 500 Ω·F — Murata reference sheet, Specs & Test Methods item 5. |
| ideal_diode | LTC4412HVIS6#TRMPBF | ADI (LTC) | 2.5–36 V; IQ 19 µA max @ 3.6 V, 32 µA max @ 36 V; VFR / VRTO 10/20/32 mV; ILEAK −3..1 µA; gate clamp 6.3–7.7 V; IG(SNK) 25 µA min; "LINEAR GATE DRIVER" — LTC4412HV datasheet `4412hvfs`, read from the RS mirror (analog.com timed out). |
| ideal_diode_fet | AO4407A | AOS | −30 V; VGS ±25 V; RDS(on) < 17 mΩ @ −6 V; IDSS 1 µA; VSD 1 V max @ 1 A; IS 3 A; RθJA 40 °C/W (t ≤ 10 s) — AOS Rev.11.1 Mar 2024. |
| power_gate (new role) | BSS138 | onsemi | IDSS 0.5 µA max @ 50 V; VGS(th) 0.8–1.5 V — onsemi BSS138/D Rev. 7. |
| inrush | PNP300JR-73-4R7 | YAGEO | 4.7 Ω ±5 % 3 W wirewound; Short Time Overload 10× rated for 5 s (IEC 60115-1 4.13); L 11.5, ØD 4.6 mm — YAGEO PNP spec V.4, 2024-04-03. |
| bank_cell (×4) | DGH105Q2R7 | Cornell Dubilier | 1.0 F; 2.7 V @ 65 °C (2.3 V @ 85 °C); Q tol −10/+30 %; DC ESR 400 mΩ; LC 8 µA (72 h); life: ΔC < 30 %, ESR < 400 %; **8 × 14 mm, seated height 15.5 mm** (L + α), 3.5 mm lead spacing — CDE DGH catalog Mar-24. |
| bank_balance | ALD810025SCLI | ALD | SAB quad: Vt 2.48/2.50/2.52 V @ 1 µA; 0.0001 µA typ @ 2.10 V; 10 µA @ 2.60 V; abs max V+ 15 V — ALD Vers. 2.0 (2014). Chosen over -27: a cell whose neighbours leak 8 µA settles ≈ 2.59 V with -25, ≈ 2.79 V (over 2.7 V) with -27. |
| sw1 | EG1218 | E-Switch | above. |
| marker_comparator | TLV7032DGKR | TI | VS 1.6–6.5 V (§5.3); ICC 750 nA/ch max (§5.9, at VS 1.8 V); VIO ±8 mV; VHYS 3–25 mV; RRI to VCC+0.1 V; push-pull; inputs high-Z to 7 V unpowered (§6.4.1) — SLVSE13J. VSSOP-8. |
| marker_switch | TS12A12511DCNR | TI | VCC 0–12 V (§6.3); at 5 V ±10 %: Ron 12.5 Ω max, OFF leakage ±50 nA, VINH 2.4 V / VINL 0.8 V, ICC 1 µA (§6.7) — SCDS248E. SOT-23-8. |
| npf_plate | 2089 | Adafruit | Passive holder + cable only; tested with NP-F750, "should fit" F550/F770/F960; 4 × Ø4 mm holes on 66 × 69 mm; 215 mm lead to a 2.1 mm plug — adafruit.com/products/2089. **UNVERIFIED**: no current rating; F970 not named. |
| pack_conn | S2B-PH-K-S(LF)(SN) | JST | existing J1. 2 A AC/DC (AWG 24); 10 mΩ — JST ePH catalog. Covers the 1.88 A inrush bound. |

`NON_SWITCHING` certifies LTC4412HV, TLV7032 and TS12A12511 (block diagrams + µA/nA supply
currents). Hand-solderable: everything is SOT-23/TSOT/VSSOP/SOIC/SMA/0603/0805 or THT.

## Budgets (from `python3 -m hardware.gen.npf_budget`)

**V_min_LDO = 5.7262 V** = 5.609 (existing worst-case-high +5V5) + 0.1167 (LP2951 dropout at
10 mA, the same Legacy-die R·I interpolation as `gen_shook_power.py`: 80 mV @ 100 µA → 450 mV
@ 100 mA) + 0.0005 (SW1 50 mΩ × 10 mA).

**Design load = 10.000 mA** (the spec's floor binds). The datasheet sum is 5.932 mA:
- LTC1966 ×3: 0.510 (170 µA max, from part-selection.md §3)
- MCP6004 ×12 amplifiers: 2.040 (170 µA max @ 5.5 V, DS20001733L)
- ADXL354: 0.150 (**typical only, no max published**, Rev. B Table 1)
- REF3030AIDBZR: 0.059 (SBVS032K §6.6, over temp)
- LP2951 ground current: 1.514 (interpolated between the tabulated 140 µA @ 100 µA and 14 mA @ 100 mA Legacy maxima)
- TLV7032 0.0015, TS12A12511 0.001, LTC4412HV 0.032
- Dividers: VBAT_SENSE 0.0105, LDO FB 0.1252, LTC1966 bias 0.0841, VBIAS 0.150, PEDREF 0.250, gauge ladder 0.0276, marker 0.1240, pack ref 0.0073, hold threshold 0.0028, pack sense 0.0021, PACK_F bleed 0.084
- Op-amp output resistor networks, every one at the full 5.609 V: 0.757 (bound; derived from today's netlist)

**Bank:** v_start = GAUGE1 = 6.9796 V. Window 6.9796 − 5.7262 − (10 mA × 6.4 Ω EOL ESR = 0.064)
= 1.189 V. **Required C = 0.1261 F.** **End-of-life C = 1.0/4 × 0.9 × 0.7 = 0.1575 F** (25 %
margin). ESR at end of life = 4 cells × 0.4 Ω × 4 (DGH "< 400 %"). Series rating 10.8 V ≥ 9.6 V.
Area ≈ 384 mm² with the SAB IC; height 15.5 mm.

**Inrush:** peak 8.4 / 4.465 Ω = **1.88 A** into a 0 V bank (bank ESR, ferrite, pack and plate
resistance ignored, so this is an upper bound). Steady drop 4.935 Ω × 10 mA = **49.4 mV** ≤ 50.
Pulse energy ≈ ½·0.325 F·8.4² ≈ 11.5 J, peak ≤ 17.5 W, τ ≈ 1.6 s, against 30 W for 5 s
(150 J) short-time overload. Pack figure: Sony publishes none; the only NP-F-format figure found
is IDX SL-F50PD/F70PD "Max Draw: 8.0A" (IDX datasheet, Feb 3 2025). The connector is the binding limit (2 A).

**OFF drain = 11.796 µA** (≤ 20): TVS 1.0; bank cell leakage 8.0; SAB balancing 0.1 (a bound,
see the comment); pack-sense divider 2.095; power_gate IDSS 0.5 (bounds the LTC4412HV and the
bleed, both returned through it); entry C 0.017; SW1 insulation 0.084; ideal_diode 0 (counted
under power_gate).

**Gauge thresholds:** 6.9796 / 7.3436 / 7.7226 V (698k/100k; within 0.5 % of 2 × today's
per-cell 3.50/3.70/3.90 ladder points).

**Marker:** 23.2k/1.00k from 3.000 V = **123.97 mV**.

**Pack present:** inverting comparator, hysteresis on the reference side (3.01M/1.00M on PACK_F;
reference 237k/174k from +3V0REF with 4.22M feedback). **Rise 5.4971 V** at +5V5 max
(5.4720 V at +5V5 min), **fall 4.9747 V**. PACK_F falls from 8.4 V to the fall threshold in
**59.9 ms** worst case (C +10 %, 100k switched bleed ∥ divider, 4 µA back-feed = LTC4412HV
ILEAK 3 µA + AO4407A IDSS 1 µA).

**Hold:** R 1.30 MΩ ±1 %, C 2.2 µF ±5 % film (WIMA MKS2, tolerance code J; IR 1250 s), threshold
½ of +5V5 by two 1 % resistors. **min / nom / max = 1.631 / 1.978 / 2.379 s** across R, C, divider,
VIO 8 mV, VHYS/2 12.5 mV, VOH drop 0–0.35 V, VOL 0–0.35 V, +5V5 5.340–5.609 V, and the film's
leakage.

## Design consequences later tasks must carry (not shown on any schematic yet)

1. **LTC4412HV GND and CTL go to the BSS138-switched node, not AGND.** If CTL went to AGND, its
   1–5.9 µA pull-down would leak from VIN when the IC's GND floats. The BSS138 gate is driven from VBAT.
2. **The AO4407A needs a gate–source resistor** to stay off while the controller is unpowered.
   It must be large enough that the LTC4412HV's 25 µA minimum gate sink can overcome it: at the
   7.7 V clamp, ≥ ~1.5 MΩ.
3. The pack-present divider's bottom goes to **AGND (unswitched)**. That keeps its node at 2.1 V,
   under the 7 V unpowered-input limit. The 100k bleed is the switched one.
4. The hold network needs a **set diode** (HOLD charged fast while the pack is absent). `t_hold`
   assumes HOLD was fully set; a very short absence would shorten the hold. Diode not selected (no role in the brief).
5. SW1 closes the bank onto VBAT's bypass capacitance. The EG1218 rating is resistive (0.2 A).
   Keep VBAT's capacitance small, or add series R.

## TDD evidence

RED — `python3 -m pytest -q tests/test_npf_budget.py`:
```
tests/test_npf_budget.py:6: in <module>
    from hardware.gen import npf_budget as B
E   ImportError: cannot import name 'npf_budget' from 'hardware.gen' (unknown location)
1 error in 0.06s
```
and `tests/test_netlist.py::test_component_fields_parser_reads_the_mpn`:
```
E   ImportError: cannot import name 'parse_component_fields' from 'hardware.gen.check_shook_netlist'
```
GREEN — `python3 -m pytest -q tests/test_npf_budget.py tests/test_netlist.py` → `38 passed`;
full `python3 -m pytest -q` → `160 passed`; `-m committed_board` → `33 passed, 127 deselected`;
`-m "not committed_board"` → `127 passed, 33 deselected`.

## Files changed

- `hardware/gen/npf_budget.py` (new)
- `tests/test_npf_budget.py` (new)
- `hardware/gen/check_shook_netlist.py` (`parse_component_fields`)
- `tests/test_netlist.py` (import + parser test)
- `pyproject.toml` (marker)
- `tests/test_board_agrees_with_schematic.py`, `test_enclosure.py`, `test_footprint.py`, `test_placement.py`, `test_routing.py` (markers; `import pytest` added to two of them)

## Concerns

1. **NP-F plate is UNVERIFIED.** Adafruit 2089 publishes no contact or current rating and does not
   name the F970 (the F960 shares its footprint). Its lead ends in a 2.1 mm plug, to be re-terminated
   to JST-PH (wire gauge unknown against PH's AWG 24–32). The commercial plates that do publish
   specs (SmallRig class) contain 12 V boost converters and would bring back a switcher. **The
   owner should confirm the plate**, or accept a bench check.
2. **No NP-F pack protection data exists from Sony.** The inrush bound rests on J1's 2 A. The
   only published pack figure, IDX's 8 A max draw, is for a different maker's pack.
3. **Figures that are typical, or tabulated at a different condition:**
   - ADXL354 supply current: typical only (150 µA).
   - LP2951 ground current at 10 mA: interpolated, and not tabulated near dropout, which is where holdover ends.
   - TLV7032 ICC: tabulated only at 1.8 V; its EC table covers VS ≤ 5 V, while +5V5 reaches 5.61 V (inside its 6.5 V operating range).
   - TS12A12511: EC table at 5 V ±10 % (to 5.5 V); we run at 5.34–5.61 V (inside its 0–12 V operating range).
   - MCP6004 IQ: tabulated at 5.5 V.
   - SAB balancing at 2.1 V: typical only.
   - LTC1966 170 µA: taken from part-selection.md, not re-read.

   With the 10 mA floor binding, the load result does not depend on any of them (sum 5.9 mA).
4. **Cold insertion with SW1 OFF** charges the bank through the AO4407A body diode, about 2 W peak.
   The tabulated RθJA (t ≤ 10 s) of 40 °C/W puts the rise near 80 °C. That is in bounds, but it
   is the hottest moment in the design, and VSD at 1.9 A is above its 1 A tabulated point.
5. **Bank cell temperature:** the DGH is rated 2.7 V only to 65 °C (2.3 V at 85 °C). The design
   needs ~2.1 V per cell and lets a cell reach ≤ 2.59 V. That is fine in a lab chair, not in a hot car.
6. **`test_placement_generator.py` stays unmarked** per the brief, but its doubler tests and
   floorplan tests will go red in Task 2 because the schematic changes. The cause is the schematic,
   not the committed board, so the marker will not hide them. The spec already retires the two
   doubler tests.
7. Seen in passing, not acted on:
   - Netlist `U4` has Value `REF3030EAIDBZR` but field MPN `REF3030AIDBZR` (different parts, different IQ; I budgeted the larger, 59 µA).
   - The existing 2.2 µF MKS2 averaging caps (C27/C31/C35) use a W4.5 mm footprint; WIMA's 2.2 µF 63 V MKS2 is 7.2 mm wide (W × H × L = 7.2 × 13 × 7.2). Same 5 mm pitch, so it affects the courtyard only.
8. `npf_budget.py` docstring says datasheet hosts are named here:
   - Farnell (JS, ADXL354), Arrow/RS (LTC4412HV), DigiKey media
   - ti.com via fetch: TLV7032, TS12A12511, LP2951, REF30
   - microchip.com (MCP6004), aldinc.com, cde.com, yageogroup.com, aosmd.com, onsemi.com, bourns.com, pim.murata.com, jst-mfg.com, wima.de, e-switch S3 (EG1218 drawing)
   - adafruit.com, IDX bigcommerce CDN

---

## Fix round 1 (2026-12-06), commit 5815450

### I1: the hold timer now models the set-diode residual

- **Premise corrected.** The old docstring said a full set takes milliseconds. That was false.
  - The diode closes the gap to one forward drop quickly.
  - The last drop closes through HOLD_R alone, with τ = R·C.
- **New signature:** `t_hold_s(worst, absence_s=T_ABSENCE_SWAP_S)`, where `T_ABSENCE_SWAP_S` = 15 s.
- **New lower bound** `hold_set_v(r, c, v_oh, t_set)` gives the start level for the `min` corner. It starts from HOLD = 0 V and runs in three phases:
  1. **Detection delay:** `pack_f_fall_time_s()`, 59.9 ms worst case.
  2. **Fast set:** while the gap exceeds Vf_max at 1 mA, the diode carries at least 1 mA, so HOLD rises at ≥ 1 mA / C. This relies on the TLV7032 sourcing 3 mA within its VOH spec.
  3. **Residual:** the remaining 0.715 V decays through HOLD_R and the film's insulation resistance, with τ = R·C. The diode's own tail current is ignored, which keeps the bound conservative.
- **Leakage:** the `min` corner also includes the diode's reverse leakage during the hold (25 nA, at most 5.609 V across it).
- **Other corners:**
  - `max` starts from full V_OH with no leakage, because the residual can only shorten the hold.
  - `nom` uses the same residual model with nominal values; no typical Vf is tabulated at these currents.
- **Diode: 1N4148W-7-F**, added to PARTS as role `hold_diode`, footprint `Diode_SMD:D_SOD-123`, stock symbol `Diode:1N4148W`. It is the same part as D2–D4.
  - Source: Diodes Inc. DS30086 Rev. 32-2, fetched from diodes.com.
  - VF 0.715 V max at 1 mA; IRM 25 nA max at VR 20 V (25 °C).
- **Not a Schottky.** BAT54 (DS11005 Rev. 35-2) has VF 320 mV max at 1 mA but IR 2.0 µA max at 25 V. Across ~0.6 MΩ that is about 1.2 V, more than the timer's whole margin.
  - With the 1N4148W, `min` at a 1 s absence stays ≥ 1.5 s up to about 400 nA of leakage, roughly 16× the 25 °C maximum. That is the headroom for warm ambient.
- **Values changed.** With the 1:1 threshold divider, no single HOLD_R met both min ≥ 1.5 s at a 1 s absence and nominal 2.0 ± 0.2 s.
  - HOLD_R: 1.30 MΩ → **576 kΩ**.
  - Threshold divider: 1.00M/1.00M → **1.00M/249k** (ratio 0.1994; new constants `HOLD_TH_R_HI` and `HOLD_TH_R_LO`).
  - HOLD_C is unchanged: 2.2 µF ±5 % WIMA MKS2.
  - The LOAD_MA entry for the hold-threshold divider was updated. The design load is still 10.000 mA (the sum is 5.933 mA).
- **Results** (`python3 -m hardware.gen.npf_budget`):

  | absence | min | nom | max |
  |---|---|---|---|
  | 0.1 s | 1.608 s | 1.869 s | 2.681 s |
  | 1.0 s | 1.705 s | 1.959 s | 2.681 s |
  | 15.0 s | 1.785 s | 2.040 s | 2.681 s |

- **Tests added** to tests/test_npf_budget.py:
  - min ≥ 1.5 s and max ≤ 3.0 s at absence_s = 1.0 and 15.0;
  - min ≥ 1.0 s at absence_s = 0.1;
  - nom within 2.0 ± 0.2 s at absence_s = 15.0.
- **Not done here:** an absence shorter than the detection delay (~60 ms) is not seen, and `t_hold_s` returns 0 for it. The plan's Task 4 topology text (PACK_OK charges through R, diode discharges, threshold from +3V0REF) differs from this module's polarity (PACK_ABSENT sets through the diode, threshold from +5V5). Task 4 should build what npf_budget models.

### I2: the parser test no longer depends on test order

`test_component_fields_parser_reads_the_mpn` now calls `_ensure_netlist()` first.

### Spec

Dated correction notes (2026-12-06) were added under §4.3's V_min_LDO sentence and under §5.3's bullets. The original sentences are unchanged. The notes say:

- During holdover the pack and its series parts (ideal diode, inrush element, ferrite) are out of the discharge path.
- So V_start is GAUGE1's realized threshold at VBAT (the bank), with no inrush-drop subtraction.
- V_min_LDO adds only SW1's contact drop, which is how npf_budget computes it.

### Commands and output

RED for the new hold tests, with the old npf_budget.py stashed:
```
$ python3 -m pytest tests/test_npf_budget.py -q
FAILED ...::test_hold_window_holds_for_a_deliberate_swap_of_one_second_or_more   (TypeError: absence_s)
FAILED ...::test_hold_after_a_short_knock_out_is_still_at_least_a_second
FAILED ...::test_nominal_hold_after_a_fifteen_second_swap_is_two_seconds
3 failed, 10 passed in 0.06s
```
RED for the parser test, run alone with shook.net deleted and before the fix:
```
$ rm -f hardware/shook/shook.net; python3 -m pytest "tests/test_netlist.py::test_component_fields_parser_reads_the_mpn" -q
FAILED tests/test_netlist.py::test_component_fields_parser_reads_the_mpn - FileNotFoundError
1 failed in 0.07s
```
GREEN, with shook.net deleted before each run:
```
$ rm -f hardware/shook/shook.net; python3 -m pytest "tests/test_netlist.py::test_component_fields_parser_reads_the_mpn" -q
1 passed in 0.99s
$ rm -f hardware/shook/shook.net; python3 -m pytest tests/test_npf_budget.py "tests/test_netlist.py::test_component_fields_parser_reads_the_mpn" -q
14 passed in 0.97s
$ python3 -m pytest -q
163 passed in 11.22s
$ python3 -m pytest -q -m committed_board          -> 33 passed, 130 deselected
$ python3 -m pytest -q -m "not committed_board"    -> 130 passed, 33 deselected   (33 + 130 = 163)
```
