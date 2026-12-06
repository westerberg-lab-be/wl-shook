# Task 4 report: the swap marker

**Status:** DONE_WITH_CONCERNS. The placement needed a floorplan decision; see Concerns 1.
**Commit:** `622b40d` feat(detector): 0.125 V swap marker on the output, held 2 s after a pack is seated
**Tests:** `python3 -m pytest -q -m "not committed_board"` gives 139 passed, 33 deselected (baseline 132 + 7 new). ERC: 0 violations.

## The circuit, net by net

The topology follows `npf_budget`, per the controller's ruling. All values come from `hardware/gen/npf_budget.py`, and `_place_swap_marker()` reads them from there instead of retyping them.

| Net | What drives it / what is on it |
|---|---|
| `PACK_SENSE` | Consumed from the power sheet (its 3.01M/1.00M divider tap of PACK_F, found by net name). Connects to TLV7032 `INA-` (pin 2). |
| `PACK_REF` | +3V0REF → 237k → PACK_REF → 174k → AGND, plus 4.22M from PACK_ABSENT. Connects to `INA+` (pin 3). |
| `PACK_ABSENT` | TLV7032 `OUTA` (pin 1). High while no pack is seated. Feeds the 4.22M feedback resistor, the 1N4148W anode and the 576k HOLD_R. |
| `HOLD` | 1N4148W cathode, the other end of 576k, and the 2.2 µF film to AGND. Connects to `INB+` (pin 5). |
| `HOLD_TH` | +5V5 → 1.00M → HOLD_TH → 249k → AGND (ratio 0.1994). Connects to `INB-` (pin 6). |
| `SWAP` | TLV7032 `OUTB` (pin 7). High while HOLD > HOLD_TH. Drives TS12A12511 `IN` (pin 6). |
| `MARK_V` | +3V0REF → 23.2k → MARK_V → 1.00k → AGND = 124.0 mV. Goes to the switch's `NO` (pin 8). |
| `OUT_FILT` | Unchanged output-filter op-amp output. Now goes to the switch's `NC` (pin 2), no longer to the buffer. |
| `BUF_IN` | The switch's `COM` (pin 1) and MCP6004 unit 4 `+in` (pin 12). Nothing else is on this net (tested). |
| Supplies | TLV7032 `VCC`=+5V5, `VEE`=AGND. TS12A12511 `VCC`=+5V5, `GND`=AGND, `V-`=AGND (single supply). `N.C.` (pin 5) carries a no-connect flag. Each IC has its own 0.1 µF bypass cap. |

The truth table is TI SCDS248E Table 8-1: IN low connects NC to COM. Normal operation therefore needs SWAP low.

**Behaviour, from `npf_budget`:**
- **Thresholds:** PACK_F falling 4.975 V; rising 5.497 V (at +5V5 max). Both are under a low 2S pack's 6.0 V.
- **Hold time (min / nom / max):** after a 15 s swap 1.78 / 2.04 / 2.68 s; after a 1 s absence 1.70 s min.
- **Bounce:** an absence shorter than 60 ms is never detected. That is PACK_F's worst-case fall time (`pack_f_fall_time_s()`), so it acts as contact-bounce rejection. This is written in the sheet note.
- **Averaging limit:** T_hold does not follow the averaging bank. At the 1.02 s position a jolt's tail can outlast it. The spec allows documenting this instead, and the sheet note does.

**Parts:**

| Part | Value / MPN | Source |
|---|---|---|
| Comparator | TLV7032DGKR | `PARTS` |
| Switch | TS12A12511DCNR | `PARTS` |
| Hold diode | 1N4148W-7-F | `PARTS` |
| Hold capacitor | WIMA MKS2 2.2 µF 63 V J: `MKS2C042201K00JSSD`, footprint `C_Rect_L7.2mm_W7.2mm_P5.00mm_…` | WIMA MKS 2 datasheet, General Data table: 63 VDC column, 2.2 µF row, W7.2 × H13 × L7.2, PCM 5; part-number completion J/S/SD |

**Symbols:** neither IC has a stock KiCad symbol. Both were added to `gen_wl_shook_lib.py` from the datasheets' own pin tables, with a self-check round-trip:
- TLV7032: SLVSE13J §4.2, Table 4-2.
- TS12A12511: SCDS248E §5, Table 5-1 and Figure 5-2.

Both datasheets were read from TI's PDFs at the revisions `npf_budget` cites.

## Power-on decision

**With a pack seated, no marker shows at power-on.**
- The TLV703x power-on reset holds both outputs low below the minimum supply voltage (SLVSE13J §6.4: "For the TLV703x, the POR circuit holds the output low").
- Once powered, PACK_SENSE (≥ 1.50 V at a 6.0 V pack) is above PACK_REF (≤ 1.37 V). While +3V0REF is still ramping, PACK_REF is lower still. So PACK_ABSENT stays low, HOLD stays empty, and SWAP stays low.

Why this is deliberate: 0.125 V then means only "alive, pack being swapped". The power-on transient already reads the way the existing contract describes it.

If the device is switched on with no pack (running on the bank alone), the marker shows, which is correct. This is all in the on-sheet SWAP MARKER note.

## Normal-operation error budget (on-sheet)

Switch figures are from TS12A12511 SCDS248E §6.7 (5 V, −40 to 85 °C): R_on 12.5 Ω max; ON and OFF leakage 50 nA max each.

- **R_on × buffer input bias.** MCP6004 I_B is 1 pA typ, 19 pA at 85 °C and 1.1 nA at 125 °C (DS20001733L publishes no maximum). 1.1 nA × 12.5 Ω = **14 nV**.
- **Leakage through R_on.** Both channels together are at most 100 nA, giving **1.25 µV**.
- **Leakage into OUT_FILT.** OUT_FILT is a unity-feedback op-amp output, so R_out = R_o / (1 + A_ol), with A_ol ≥ 88 dB. Reaching 1 mV would need R_o ≥ 250 MΩ, and an output that resistive could not source the 23 mA short-circuit current the datasheet gives as typical.
- **Total: under 2 µV**, three decades below 1 mV.

**Marker level:** 124.0 mV, with these error terms:
- ±2.4 mV from the 1 % resistor pair;
- ±4.5 mV buffer offset;
- 49 µV of leakage into the 959 Ω divider source.

That gives about 117 to 131 mV, clear of 0 V and of the 0.250 V pedestal.

**Output contract:** unchanged. The 100 Ω series resistor, the 1 nF shunt and the clamps are untouched, and their tests pass.

**Supply range note:** +5V5 reaches 5.609 V, which is above the 5 V ±10 % table. The switch is still inside its recommended V_CC of 0 to 12 V (§6.3). Its 12 V table gives a lower R_on (8 Ω) and the same 50 nA leakage.

## Placement

**Switch group.** The SPDT, its bypass cap and the MARK_V divider form one `ic_side_cluster` column at the output buffer MCP6004's right edge. Pins 8–14, including pin 12 (+in), are on that side. The switch centre is 6.6 mm from the buffer; the test limit is 8 mm.

To keep that 11.7 mm cluster in row 1, JP2 (the full-scale gain jumper) is turned 90°. Unturned, it would lead row 2 alone and cost 3.3 mm of height. The detector region now ends at y = 39.56, against 39.42 before.

**Hold timer.** The TLV7032, the film cap, the diode, eight resistors and one bypass cap form a new `grid_cluster` (14.2 × 11.8 mm) in a new `REGION_MARKER = (34, 3, 49, 15)`. See Concern 1.

## TDD evidence

**RED**, after writing the tests and before any implementation:

```
python3 -m pytest -q -m "not committed_board" tests/test_netlist.py tests/test_placement_generator.py \
  -k "marker or switched or hold_timer or pack_present or contract_net or non_switching"
FAILED test_every_contract_net_exists - contract nets missing: ['BUF_IN', 'MARK_V', 'SWAP']
FAILED test_every_power_sheet_ic_is_certified_non_switching - the marker_comparator was not checked
FAILED test_output_buffer_input_is_switched_between_out_filt_and_the_marker - expected exactly one marker_comparator (TLV7032DGKR), found []
FAILED test_marker_level_divider_comes_from_the_reference      (same)
FAILED test_marker_logic_is_powered_from_the_held_up_rail      (same)
FAILED test_pack_present_comparator_matches_the_budget         (same)
FAILED test_hold_timer_values_match_the_budget                 (same)
FAILED test_the_marker_switch_sits_next_to_the_output_buffer   (KeyError u_mark_sw)
8 failed, 39 deselected
```

**GREEN:**
- The same netlist selection: 7 passed.
- `tests/test_placement_generator.py`: 11 passed.
- Full suite: `python3 -m pytest -q -m "not committed_board"` gives **139 passed, 33 deselected**.
- `kicad-cli sch erc --exit-code-violations` gives **Found 0 violations**.

**New tests:**
- In `test_netlist.py`:
  - `test_output_buffer_input_is_switched_between_out_filt_and_the_marker`
  - `test_marker_level_divider_comes_from_the_reference`
  - `test_marker_logic_is_powered_from_the_held_up_rail`
  - `test_pack_present_comparator_matches_the_budget`
  - `test_hold_timer_values_match_the_budget`, adapted to `npf_budget`'s topology: R and C on PACK_ABSENT/HOLD, the diode's anode on PACK_ABSENT and cathode on HOLD, and the threshold divider.
- In `test_placement_generator.py`:
  - `test_the_marker_switch_sits_next_to_the_output_buffer`
  - `test_the_marker_region_stays_clear_of_the_sensor_clamp`

**Changed tests:**
- `test_every_power_sheet_ic_is_certified_non_switching` now also scans the detector sheet. It asserts that both marker ICs are among the parts it checked, so it cannot pass vacuously.
- `test_netlist.CONTRACT_NETS` grows from 25 to 28.
- The region test maps the hold-timer parts to `REGION_MARKER`.
- `test_bom.test_parser_actually_sees_the_board` count goes from 132 to 146. This is the 14 new parts, and the change is intended.

## Files changed

- `hardware/gen/gen_shook_detector.py`:
  - Added `_place_swap_marker`, `_swap_marker_note`, `_ohms` and `_farads`.
  - The buffer's +in is now `BUF_IN`.
  - Updated `CONTRACT_NETS` (12) and `CONSUMED_NETS` (7, adds `PACK_SENSE`), with their length asserts.
  - New refs keys: `u_mark_cmp`, `u_mark_sw`, `mark_r`, `hold_rc`, `mark_byp_c`, plus `mark_sense_r`, `hold_th_r` and `hold_d`.
- `hardware/gen/gen_shook_pcb.py`: `REGION_MARKER`, `grid_cluster()`, the buffer and switch cluster, and JP2 turned.
- `hardware/gen/gen_wl_shook_lib.py` and `hardware/lib/wl-shook.kicad_sym`: the TLV7032 and TS12A12511 symbols.
- Regenerated: `hardware/shook/shook.kicad_sch`, `sheets/*.kicad_sch`, `erc.rpt`, `shook-bom.csv`. The BOM was produced with the README's command.
- Tests: `tests/test_netlist.py`, `tests/test_placement_generator.py`, `tests/test_bom.py`.
- Not touched: `hardware/shook/shook.kicad_pcb` and `shook.kicad_pro` (the pro file was restored after `gen_shook.py` overwrote it).

## Concerns

1. **Floorplan decision: the hold timer is in the Sensor corner's top band.**
   - It did not fit the Detector region. Measured: the region ran to y = 46.9 with the hold cluster inside it (60.7 with the taller cluster shape), against the 41.0 limit before REGION_POWER's chained y0 moves. The Power corner has only 0.5 mm of slack of its own. Widening REGION_DETECTOR to x0 = 49.5 still gave 46.3 to 46.9.
   - floorplan.md had deliberately left this band empty because of the lid's clamp pillar.
   - `REGION_MARKER` (x 34–49, y 3–15) is disjoint in XY from the pillar's fat stage (reaches x = 28.0), the boss (x = 29.75) and U5's courtyard (x = 28.2). A new test asserts that against `enclosure/gen_enclosure.py`'s own constants.
   - This is still a re-balance the controller should accept or overrule. floorplan.md was not edited; plan Task 6 owns that file.
2. **The hold capacitor is 13 mm tall** (WIMA H13), under the lid at about (35, 7). The cavity above the board is 13.9 mm today. The 15.5 mm bank cells already exceed that, so this is for Task 7's height survey.
3. **Footprint mismatch in the averaging bank (not mine, found in passing).** The three existing 2.2 µF averaging film caps use the W4.5 placeholder footprint. WIMA's own table gives MKS2 2.2 µF 63 V as 7.2 mm wide. That placeholder was already flagged as unverified; this is now a confirmed mismatch.
4. **Cosmetic: label overlap on the schematic.** The vendored `kicad_sch.label()` always justifies left, so labels on left-side pins overlap the pin names on the TLV7032, TS12A12511 and diode. This is the same as every other left-side pin in the project, and it was left alone because `kicad_sch.py` is not to be edited.
5. **JP2 orientation changed** (90°) in the placement generator. Nothing in the lid openings or tests depends on it.
6. **Comparator B has only internal hysteresis** (TLV7032 VHYS 3–25 mV), exactly as `npf_budget` models it. HOLD is a 2.2 µF, 1.27 s node, so chatter is not expected, but nothing has simulated it. That is Task 5's ngspice work.
