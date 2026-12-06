### Task 2: The power path — USB, charger and doubler out; pack entry and holdover bank in

**Files:**
- Modify: `hardware/gen/gen_shook_power.py`, `hardware/gen/gen_shook_indicators.py` (charge-status + USB-CONNECTED removal only), `hardware/gen/gen_shook_pcb.py` (power region), `tests/test_netlist.py`, `tests/test_bom.py`, `tests/test_placement_generator.py`
- Regenerate: schematic sheets, `erc.rpt`, `shook-bom.csv`

**Interfaces:**
- Consumes: `npf_budget.PARTS`, the resistor/capacitor constants from Task 1.
- Produces: `gen_shook_power.CONTRACT_NETS == ["VBAT", "+5V5", "+3V0REF", "AGND", "PACK_SENSE"]`. Power `refs` keys: `"pack_conn"` (list, J1), `"tvs"`, `"ferrite"`, `"entry_c"`, `"ideal_diode"` (list: controller + FET, or the one part), `"inrush"` (list), `"bank_c"` (list), `"bank_bal"` (list, may be empty), `"pack_sense_r"` (list), `"switch"` (list), plus the unchanged `"u_ldo"`, `"ldo_r"`, `"ldo_esr_r"`, `"ldo_c"`, `"u_ref"`, `"ref_c"`. Removed keys: `cc_r`, `j2`, `vbus_in_c`, `cmc`, `q1`, `pullup_r`, `u_chg`, `ts_r`, `iset_r`, `vcell_c`, `chgstat_pu_r`, `vin_c`, `dbl_c`, `u_dbl`, `d1`, `l_dbl`, `c_dbl`, `vbusdet_r`; indicators: `chg_r`, `usb_base_r`, `q_usb`, `usb_led_r` and their LEDs.

- [ ] **Step 1: Retire the tests for removed hardware.** Delete `test_charger_interlock_net_exists`, `test_doubler_output_is_filtered_before_it_reaches_the_ldo`, `test_usb_input_is_filtered_and_clamped`, `test_usb_return_is_isolated_through_the_choke_not_bonded_directly`, `test_cm_choke_real_winding_pairs_carry_the_intended_nets` (test_netlist), `test_doubler_reservoir_caps_carry_a_voltage_rating` (test_bom), `test_j2s_mating_face_lands_exactly_on_the_board_edge`, `test_the_pump_capacitor_sits_hard_against_the_doubler`, `test_the_doubler_lc_sits_between_the_doubler_and_the_ldo` (test_placement_generator). Update `test_netlist.CONTRACT_NETS` to drop `VBUS`, `SW_CHG_INH`, `CHG_STAT`, `VBUS_DET` and add `PACK_SENSE`.

- [ ] **Step 2: Write the failing tests** in `tests/test_netlist.py` (use `parse_netlist`, `parse_component_values`, `parse_component_fields`, `_part_between`, `_refs_on_net`):

```python
REMOVED_NETS = {"VBUS", "VBUS_F", "VBUS_RTN", "VBUS_CHG", "VBUS_DET", "CHG_STAT",
                "SW_CHG_INH", "VCELL", "VDBL_RAW", "VDBL_FILT"}

def test_no_usb_charger_or_doubler_net_survives():
    assert not (REMOVED_NETS & nets())

def test_pack_entry_runs_tvs_ferrite_ideal_diode_bank_switch_in_that_order():
    # PACK_RAW: J1 pin 1 and a TVS to AGND; a ferrite (L/FB) PACK_RAW->PACK_F;
    # the ideal-diode/inrush parts bridge PACK_F->VHOLD; SW1 bridges VHOLD->VBAT.
    ...

def test_holdover_bank_sits_upstream_of_the_power_switch():
    # every capacitor >= 0.01 F has one pad on VHOLD (directly or through the series string)
    # and none on VBAT
    ...

def test_ldo_runs_straight_from_vbat():
    # the LP2951 (found by MPN) has its IN pin on VBAT
    ...

def test_every_part_upstream_of_the_switch_is_in_the_off_drain_budget():
    # every ref with a pad on PACK_RAW, PACK_F or VHOLD maps (by MPN) to a role in
    # npf_budget.OFF_DRAIN_UA, except passives with no DC path (capacitors other than bank cells)
    ...

def test_every_power_sheet_ic_is_certified_non_switching():
    # every U/Q ref on the power sheet whose MPN is in npf_budget.PARTS is in NON_SWITCHING
    ...
```
  Fill each `...` with the assertions its comment states; the comments are the specification.
  Add to `tests/test_placement_generator.py`: `test_the_holdover_bank_and_ideal_diode_sit_inside_the_power_region` (each `bank_c` and `ideal_diode` ref's courtyard lies within `REGION_POWER`).

- [ ] **Step 3: Run to see them fail.** `python3 -m pytest -q -m "not committed_board" tests/test_netlist.py tests/test_placement_generator.py`.

- [ ] **Step 4: Rewrite the power sheet.** In `gen_shook_power.py`: replace `_place_cell_and_switch` with `_place_pack_entry(sch, refs)` (J1, TVS, ferrite, entry C, pack-sense divider + bleed, ideal diode, inrush, bank + balancing, `SW1` with pole 2 unconnected and marked no-connect); delete `_place_charger`, `_place_doubler`'s pump/D1/LC (keep the LDO block — move it into `_place_ldo(sch, refs)` with its `IN` on `VBAT`), `_place_vbus_det`; update `CONTRACT_NETS`, the PWR_FLAG set (flag `VBAT` and `AGND`; add `VHOLD`/`PACK_F` only if ERC reports `power_pin_not_driven` on them), `build()` and the module docstring. Rewrite `_place_annotations` and the headroom-budget text block to the Task 1 numbers (`V_min_LDO`, VBAT 6.0–8.4 V, no doubler). Hidden BOM parameters: bank cells carry `V_rated`, `ESR_max`, `I_leak_max`; TVS carries `V_standoff`, `V_clamp_max`.
  In `gen_shook_indicators.py`: delete `_place_charge_status`, `_place_usb_connected` and their annotations; drop `VBUS`, `VBUS_DET`, `CHG_STAT` from its consumed nets.

- [ ] **Step 5: Rework the power placement** in `gen_shook_pcb.py`: delete the doubler-cluster reservation, U3's reserved slot and the J2 board-edge logic; pack the new power parts with `shelf_fill` in `REGION_POWER`, keeping the LDO's output and ESR parts beside it (cluster them with `Cluster` the way `ltc1966_cluster` does if the shelf packer separates them). Remove the indicators' USB/charge parts from the indicators placement list. Update the `assert len(footprints) == …` count to the netlist's new total.

- [ ] **Step 6: Regenerate the schematic** (recipe above). Expected: ERC `0 violations`.

- [ ] **Step 7: Run.** `python3 -m pytest -q -m "not committed_board"` → all pass. `python3 hardware/gen/gen_shook_pcb.py` into a scratch copy succeeds (the placement-generator fixture does this).

- [ ] **Step 8: Re-evaluate design-review row 12** (`+5V5` loop stability) in `hardware/shook/design-review.md`: the LP2951's input now sees the bank's ESR behind `SW1`, not the doubler/LC. Re-read the LP2951 output-capacitor/ESR stability requirement and state whether the existing 1 Ω ESR resistor and output cap still satisfy it. Mark the row "re-derived 2026-12-06, not measured". Do not touch §7 sign-off.

- [ ] **Step 9: Commit.**

```bash
git add hardware/gen/gen_shook_power.py hardware/gen/gen_shook_indicators.py hardware/gen/gen_shook_pcb.py \
        hardware/shook/sheets hardware/shook/shook.kicad_sch hardware/shook/erc.rpt hardware/shook/shook-bom.csv \
        hardware/shook/design-review.md tests/
git commit -m "feat(power): NP-F entry and holdover bank replace USB charging and the doubler"
```

---

