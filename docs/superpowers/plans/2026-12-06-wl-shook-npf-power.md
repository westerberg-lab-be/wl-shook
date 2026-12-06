# wl-shook NP-F Power, Hot-Swap and Swap Marker — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the 18650 + on-board USB charging with an external Sony NP-F plate, a 15 s holdover capacitor bank for hot-swaps, and a 0.125 V swap marker on the BNC output — schematic, board, enclosure, simulation and documents.

**Architecture:** Every number the design rests on is computed once, in a new pure-Python budget module (`hardware/gen/npf_budget.py`) whose constants carry their datasheet sources and whose functions the tests call — so the paper budgets the spec demands are executable, not prose. The schematic generators change sheet by sheet (power path, gauge, marker), the placement generator follows each change so it never breaks, and the board is regenerated, routed and filled **once**, in Task 6. ngspice testbenches with behavioural models prove the hot-swap and marker behaviour before the board is regenerated.

**Tech Stack:** Python 3.11+, pytest, numpy, KiCad 10.0.5 (`kicad-cli`, KiCad's bundled Python for `fill_zones.py`), ngspice 47 (`/opt/homebrew/bin/ngspice`), build123d (enclosure).

**Spec:** [`docs/superpowers/specs/2026-12-06-wl-shook-npf-power-design.md`](../specs/2026-12-06-wl-shook-npf-power-design.md). Read it in full before any task. It supersedes §5.1–§5.4 and two §6 rows of [`2026-08-13-wl-shook-design.md`](../specs/2026-08-13-wl-shook-design.md) and amends that spec's §3 output contract.

## Global Constraints

Every task's requirements implicitly include these.

- **Nothing has been fabricated, assembled or measured.** Every figure is derived, datasheet-sourced or *simulated*. Never write a number in a way that implies measurement; simulation results are labelled "simulated".
- **No switching regulator, charge pump or internal oscillator in any part this plan adds** (spec §2 anti-goals). Each new IC's datasheet must say so, and the citation goes in `npf_budget.NON_SWITCHING` (Task 1).
- **Grounding: Floating.** Battery only; no chassis bond, no earth reference, no netted mounting holes. NP-F `−` is `AGND`.
- **Output contract values do not move:** full-scale 5.000 V; pedestal 0.250 V; ~10 Hz output bandwidth; 2 Hz high-pass; τ 187 ms; 100 Ω series output with clamp diodes. The marker is an addition below the pedestal.
- **Swap marker:** **0.125 V**, tolerance **±25 mV** at the BNC; asserted within **100 ms** of pack removal; held **T_hold = 2 s** nominal (**1.5–3.0 s** worst case) after the pack-present edge.
- **Holdover:** **15 s** at the design load, from **V_start = GAUGE1's realized threshold** down to **V_min_LDO**.
- **OFF-state drain:** everything upstream of `SW1` together **≤ 20 µA**, datasheet maxima at 25 °C.
- **Inrush element:** steady-state series drop at design load **≤ 50 mV**.
- **Hand-solderable packages only**; nothing faces the animal; the gauge stays momentary.
- **Resolve parts by net, value and function — never by designator.** Removing ~25 parts renumbers almost everything.
- **Hand-editing `hardware/shook/shook.kicad_pcb` is forbidden.** It is regenerated in Task 6 only.
- **`kicad-cli sch erc` reports 0 violations** at the end of Tasks 2–8.
- **Tests:** baseline is **149 passed**. Run `python3 -m pytest -q` before Task 1; if it is not 149, stop and report. From Task 2 to the end of Task 5 the schematic is ahead of the committed board, so run `python3 -m pytest -q -m "not committed_board"` and require it green; from Task 6 onward the **full** suite must be green.
- **`wl.yaml`:** no change expected; Task 8 confirms with `wl-check`.

## Review Focus

Inputs the spec implies but no happy-path test exercises, most likely first. Each is pinned by a named test in the owning task.

1. **Contact bounce on seating** — the pack makes and breaks several times in 20 ms. Expect one marker, with the hold timed from the *last* edge. → Task 5, `test_contact_bounce_gives_one_marker_timed_from_the_last_edge`.
2. **First-ever insertion / insertion after the holdover ran out** — the bank is at 0 V. Expect bounded inrush and a normal power-on. → Task 5, `test_first_insertion_into_an_empty_bank_is_current_limited`.
3. **A swap longer than the holdover** (pack out 60 s). Expect the output to collapse below 50 mV ("dead"), not to sit at the marker. → Task 5, `test_an_overlong_swap_reads_as_dead_not_as_a_swap`.
4. **Switching OFF with a pack seated.** Expect the output to fall promptly (bank is upstream of `SW1`), and the pack to see only the ≤ 20 µA budget. → Task 5, `test_switching_off_drops_the_output_within_one_second`; Task 1, `test_off_state_drain_is_within_twenty_microamps`.
5. **The plate's contacts after the pack is removed** — a finger touches them. Expect them dead (< 0.5 V within 1 s), never back-fed from the bank. → Task 5, `test_plate_contacts_go_dead_once_the_pack_is_off`.

   > **Scope, 2026-12-06 (final review).** That test, and so "never back-fed", covers `SW1` **ON** only. With `SW1` OFF and the pack out, the LTC4412HV is still powered from the charged bank and its ground current returns only through the 100 k bleed and the 4.01 MΩ sense divider, so `PACK_RAW` may sit at a µA-limited ~0.4 V to several volts — derived, not simulated. Open; a bench item in the original spec's §8.2a. The item above is left as written.

---

## Net names (fixed here so every task uses the same ones)

| Net | Where | Meaning |
|---|---|---|
| `PACK_RAW` | power | `J1` pin 1, the NP-F `+` lead, before anything |
| `PACK_F` | power | after the ferrite; entry capacitor and pack-sense divider sit here |
| `VHOLD` | power | after ideal diode + inrush element; the holdover bank's top; `SW1` common |
| `VBAT` | power (contract) | after `SW1`; LDO input, gauge, everything downstream |
| `PACK_SENSE` | power → detector (contract) | divided `PACK_F`, read by the marker comparator |
| `SWAP` | detector | high = show the marker |
| `MARK_V` | detector | the 0.125 V marker level, divided from `+3V0REF` |
| `BUF_IN` | detector | output buffer's `+in`, switched between `OUT_FILT` and `MARK_V` |

Removed for good: `VBUS`, `VBUS_F`, `VBUS_RTN`, `VBUS_CHG`, `VBUS_DET`, `CHG_STAT`, `SW_CHG_INH`, `VCELL`, `VDBL_RAW`, `VDBL_FILT`, and the doubler's pump nets.

## File Structure

| File | Responsibility | Change |
|---|---|---|
| `hardware/gen/npf_budget.py` | **NEW.** Every selected part's datasheet constants and the derived budgets: `V_min_LDO`, design load, holdover C, OFF drain, gauge and marker dividers, hold timer | Create — Task 1 |
| `tests/test_npf_budget.py` | **NEW.** The budgets as assertions | Create — Task 1 |
| `hardware/gen/check_shook_netlist.py` | Gains `parse_component_fields()` (MPN per ref) | Modify — Task 1 |
| `pyproject.toml` | Registers the `committed_board` marker | Modify — Task 1 |
| `hardware/gen/gen_shook_power.py` | Removes USB/charger/doubler; adds the pack entry chain, bank, pack sense | Modify — Task 2 |
| `hardware/gen/gen_shook_indicators.py` | Removes charge-status and USB-CONNECTED; rescales the gauge | Modify — Tasks 2, 3 |
| `hardware/gen/gen_shook_detector.py` | Adds the marker (comparators, hold timer, analog switch, `MARK_V`) ahead of the output buffer | Modify — Task 4 |
| `hardware/gen/gen_shook_pcb.py` | Power-region placement without the doubler/USB; new parts placed | Modify — Tasks 2–4 |
| `hardware/spice/*.cir`, `hardware/spice/run.py`, `hardware/spice/results.md` | **NEW.** Behavioural testbenches, runner, labelled results | Create — Task 5 |
| `tests/test_spice.py` | **NEW.** Acceptance §8.4 as assertions | Create — Task 5 |
| `tests/test_netlist.py`, `tests/test_bom.py`, `tests/test_placement_generator.py`, `tests/test_placement.py` | Retire USB/doubler tests; add new-chain tests | Modify — Tasks 2–4, 6 |
| `hardware/shook/shook.kicad_pcb`, `routing.md`, `floorplan.md`, `shook-bom.csv` | Regenerated | Task 6 |
| `enclosure/gen_enclosure.py`, `enclosure/README.md`, `tests/test_enclosure.py` | Bay/hatch/USB/LED removed; NP-F plate mount; `INNER_H_MM` re-derived | Modify — Task 7 |
| `docs/interface-note.md`, `docs/CHECKPOINT.md`, `README.md`, `hardware/README.md`, `hardware/shook/design-review.md`, `docs/superpowers/specs/2026-08-13-wl-shook-design.md` | Contract amendment, supersession notes, review rows | Modify — Task 8 |

## Regeneration recipe (used by Tasks 2–6)

Schematic (from repo root), per `hardware/README.md` "Regenerating":

```bash
python3 hardware/gen/gen_wl_shook_lib.py && python3 hardware/gen/gen_wl_shook_footprints.py
python3 hardware/gen/gen_shook.py
for s in power frontend detector indicators; do python3 hardware/gen/gen_shook_$s.py; done
kicad-cli sch upgrade hardware/shook/shook.kicad_sch
kicad-cli sch erc --exit-code-violations -o hardware/shook/erc.rpt hardware/shook/shook.kicad_sch
kicad-cli sch export netlist --format kicadsexpr -o hardware/shook/shook.net hardware/shook/shook.kicad_sch
```

then the BOM export exactly as `hardware/README.md` gives it (the long `kicad-cli sch export bom` form, not the bare one). Board (Task 6 only): place → route → fill → fill, with `fill_zones.py` run under KiCad's bundled Python (`/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3`).

---

### Task 1: The budget module, part selection, and the test gate

**Files:**
- Create: `hardware/gen/npf_budget.py`, `tests/test_npf_budget.py`
- Modify: `hardware/gen/check_shook_netlist.py` (add `parse_component_fields`), `pyproject.toml`, every test function that reads `hardware/shook/shook.kicad_pcb` or `routing.md`

**Interfaces:**
- Produces (all in `hardware/gen/npf_budget.py`, importable as `from hardware.gen import npf_budget as B`):
  - `@dataclass(frozen=True) class Part: role: str; mpn: str; manufacturer: str; footprint: str; datasheet: str` — `datasheet` is document number + revision + section/table, as the repo's existing citations are written.
  - `PARTS: dict[str, Part]` keyed by role: `"tvs"`, `"ferrite"`, `"entry_c"`, `"ideal_diode"` (controller; plus `"ideal_diode_fet"` if discrete), `"inrush"`, `"bank_cell"`, `"bank_balance"` (omit if the chosen cells need none), `"sw1"`, `"marker_comparator"`, `"marker_switch"`, `"npf_plate"`, `"pack_conn"`.
  - `BANK_CELLS_IN_SERIES: int`, `BANK_CELL_C_F: float`, `BANK_CELL_ESR_OHM: float`, `BANK_CELL_V_RATED: float`, `BANK_C_TOL: float` (e.g. `0.20`), `BANK_AGEING: float` (end-of-life fraction lost).
  - `def v_min_ldo() -> float` — `5.609 + LP2951 dropout at the design load` (+ `SW1` contact drop). Reuse the existing figures from `gen_shook_power.py`'s headroom budget (5.609 V worst-case-high target; ~117 mV dropout at 10 mA) — cite them, do not re-derive them differently.
  - `def design_load_a() -> float` — `max(sum(LOAD_MA.values()) * 1e-3, 0.010)`; `LOAD_MA: dict[str, float]` is datasheet-max continuous current per IC on `VBAT`/`+5V5`/`+3V0REF`, keyed by MPN, **plus** every resistive divider's current at 8.4 V.
  - `def gauge_thresholds_v() -> tuple[float, float, float]` — realized 2S thresholds from `VBAT_SENSE_R_HI`, `VBAT_SENSE_R_LO` and the unchanged ladder (`243k/226k/210k` over `100k` from 3.000 V).
  - `def v_start() -> float` — `gauge_thresholds_v()[0]`.
  - `def required_bank_c_f() -> float` — `I × 15 / (v_start() − v_min_ldo() − I × bank ESR)`.
  - `def bank_c_end_of_life_f() -> float` — series capacitance × `(1 − BANK_C_TOL)` × `(1 − BANK_AGEING)`.
  - `OFF_DRAIN_UA: dict[str, float]` — max standing current at 8.4 V per part upstream of `SW1` (bank leakage at rated temperature after the datasheet's stated soak, balancing, ideal-diode Iq, TVS leakage at 8.4 V, pack-sense divider/bleed), keyed by role; `def off_drain_ua() -> float`.
  - `MARK_R_HI`, `MARK_R_LO` (E96 ohms), `def mark_v() -> float`; `PACK_SENSE_R_HI`, `PACK_SENSE_R_LO`, `PACK_PRESENT_RISE_V`, `PACK_PRESENT_FALL_V`; `HOLD_R`, `HOLD_C`, `def t_hold_s(worst: str) -> float` with `worst in {"min", "nom", "max"}` across R/C/threshold tolerances.
  - `NON_SWITCHING: dict[str, str]` — MPN → the datasheet sentence/section showing it has no internal oscillator or charge pump.
- Produces (in `hardware/gen/check_shook_netlist.py`): `def parse_component_fields(path: str | Path) -> dict[str, dict[str, str]]` — ref → `{field name: value}` from the netlist's `(fields ...)` blocks (MPN, Manufacturer, and the hidden parameters).

- [ ] **Step 1: Confirm the baseline.** Run `python3 -m pytest -q`. Expected: `149 passed`.

- [ ] **Step 2: Add the `committed_board` marker.** In `pyproject.toml` under `[tool.pytest.ini_options]` add `markers = ["committed_board: reads hardware/shook/shook.kicad_pcb or routing.md, so it is stale while the schematic is ahead of the board (Tasks 2–5)"]`. Decorate every test that reads the committed board or `routing.md` (find them with `grep -n "shook.kicad_pcb\|routing.md" tests/*.py` and follow each fixture to its tests). Tests that build a board in `tmp_path` or from synthetic text stay unmarked.
  Verify: `python3 -m pytest -q -m committed_board` and `-m "not committed_board"` both pass and sum to 149.

- [ ] **Step 3: Decide `SW1`.** Read C&K's JS series datasheet for `JS202011CQN`'s DC contact rating. If it is rated **≥ 8.4 V DC** and for the switched current, keep it. Otherwise select a THT slide switch rated ≥ 12 V DC at ≥ 100 mA (SPDT is enough; pole 2 is no longer used) and record it as `PARTS["sw1"]`. Either way the citation goes in `PARTS["sw1"].datasheet`.

- [ ] **Step 4: Select every other part** in `PARTS`, against these criteria from the spec:
  - TVS: standoff ≥ 9.0 V, clamp at its rated pulse ≤ 20 V (margin below the LP2951's 30 V absolute maximum), leakage at 8.4 V counted in `OFF_DRAIN_UA`.
  - Ferrite + entry capacitor: impedance ≥ 100 Ω at 100 MHz, DCR ≤ 0.1 Ω; entry capacitor ≤ 1 µF (so the pack-sense node can fall within 100 ms).
  - Ideal diode: P-FET-based or discrete, **no charge pump** (`NON_SWITCHING`); reverse leakage keeps `PACK_F` from being back-fed; forward drop counted in the inrush/series budget.
  - Inrush element: bounds the current into a 0 V bank to what the chosen NP-F protection and the plate contacts tolerate (cite both); steady-state drop ≤ 50 mV.
  - Bank cells: series voltage rating ≥ 9.6 V with balancing, or cells that need none; `bank_c_end_of_life_f() ≥ required_bank_c_f()`; height recorded (Task 7 needs it).
  - Marker comparator (dual, push-pull, rail-to-rail input, nanopower, runs on 5.34–5.61 V) and analog switch (SPDT, supply range covers 5.61 V, `R_on ≤ 100 Ω`, logic threshold compatible with the comparator).
  - NP-F plate: a commercial plate with its own contacts and rails that accepts NP-F550 through F970, mountable by screws; `PARTS["pack_conn"]` is the board connector for its lead — reuse the existing JST-PH `J1` footprint if its current rating covers the inrush bound.
  - Prefer parts already in KiCad's stock libraries; any custom symbol or footprint goes through `gen_wl_shook_lib.py` / `gen_wl_shook_footprints.py`.
  **Stop condition:** if no bank satisfies `bank_c_end_of_life_f() ≥ required_bank_c_f()` within ~600 mm² of board area and the enclosure's height, stop and report to the owner — approach B (two plates) is the spec's fallback, not a bigger compromise.

- [ ] **Step 5: Write the failing tests** in `tests/test_npf_budget.py`:

```python
from hardware.gen import npf_budget as B

def test_gauge_thresholds_are_twice_todays_per_cell_thresholds():
    per_cell_today = [3.0 * 100 / (100 + r) / (100 / 401) for r in (243, 226, 210)]
    for got, cell in zip(B.gauge_thresholds_v(), per_cell_today):
        assert abs(got - 2 * cell) / (2 * cell) < 0.01

def test_v_min_ldo_is_built_on_the_existing_headroom_budget():
    assert 5.72 <= B.v_min_ldo() <= 5.85

def test_design_load_is_at_least_the_specs_ten_milliamps():
    assert B.design_load_a() >= 0.010

def test_bank_holds_fifteen_seconds_from_the_swap_cue_at_end_of_life():
    assert B.bank_c_end_of_life_f() >= B.required_bank_c_f()

def test_off_state_drain_is_within_twenty_microamps():
    assert B.off_drain_ua() <= 20.0

def test_marker_level_is_an_eighth_of_a_volt():
    assert abs(B.mark_v() - 0.125) <= 0.005   # divider alone; ±25 mV is the BNC budget

def test_pack_present_thresholds_have_hysteresis_and_clear_a_low_pack():
    assert B.PACK_PRESENT_FALL_V < B.PACK_PRESENT_RISE_V <= 5.5
    assert B.PACK_PRESENT_FALL_V >= 4.0

def test_hold_time_stays_inside_its_window_at_every_corner():
    assert B.t_hold_s("min") >= 1.5 and B.t_hold_s("max") <= 3.0
    assert abs(B.t_hold_s("nom") - 2.0) <= 0.2

def test_every_new_ic_is_certified_non_switching():
    ics = {"ideal_diode", "marker_comparator", "marker_switch"}
    for role in ics & B.PARTS.keys():
        assert B.PARTS[role].mpn in B.NON_SWITCHING

def test_every_part_carries_a_datasheet_citation():
    for p in B.PARTS.values():
        assert p.mpn and p.manufacturer and p.datasheet
```

- [ ] **Step 6: Run them to see them fail.** `python3 -m pytest -q tests/test_npf_budget.py` → fails on import.

- [ ] **Step 7: Implement `npf_budget.py`** with the Interfaces above. Each constant gets a comment naming its datasheet table/section. `VBAT_SENSE_R_HI` is the E96 value nearest `702 kΩ` (`698k`), `VBAT_SENSE_R_LO = 100k`. `MARK_R_HI/LO` divide `+3V0REF` to 0.125 V (e.g. `23.2k`/`1.00k`). Pack-sense: `PACK_SENSE_R_HI/LO` scale `PACK_F` so the comparator, referenced to a `+3V0REF` divider, trips at `PACK_PRESENT_RISE_V` (5.5 V) and `PACK_PRESENT_FALL_V` (5.0 V) via positive feedback; include the bleed needed for `PACK_F` to fall from 8.4 V below the fall threshold within 100 ms with the chosen entry capacitor — and count that bleed in `OFF_DRAIN_UA` (if it cannot fit, switch its ground return with an N-FET gated from `VBAT`, so it draws only while `SW1` is ON).

- [ ] **Step 8: Add `parse_component_fields`** to `check_shook_netlist.py` with a test in `tests/test_netlist.py`: `test_component_fields_parser_reads_the_mpn` — some ref whose value is `LP2951ACM/NOPB`'s MPN (found by footprint/value, not designator) has `fields["MPN"] == "LP2951ACM/NOPB"`.

- [ ] **Step 9: Run.** `python3 -m pytest -q` → `149 + 11 passed`.

- [ ] **Step 10: Commit.**

```bash
git add hardware/gen/npf_budget.py tests/test_npf_budget.py hardware/gen/check_shook_netlist.py tests/ pyproject.toml
git commit -m "feat(npf): budget module, part selection, committed_board test marker"
```

---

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

### Task 3: Rescale the battery gauge to 2S

**Files:**
- Modify: `hardware/gen/gen_shook_indicators.py`, `tests/test_netlist.py`

**Interfaces:**
- Consumes: `npf_budget.VBAT_SENSE_R_HI`, `VBAT_SENSE_R_LO`, `gauge_thresholds_v()`.
- Produces: no new nets; `GAUGE_CHANNELS` unchanged; the `VBAT_SENSE` divider and the gauge LED resistors change value.

- [ ] **Step 1: Write the failing tests:**

```python
def test_gauge_reads_two_cell_thresholds_from_the_netlist():
    # realized thresholds from the netlist's VBAT->VBAT_SENSE->AGND divider values and the
    # three +3V0REF ladder dividers equal npf_budget.gauge_thresholds_v() within 0.5 %
    ...

def test_gauge_led_current_stays_inside_the_leds_rating_at_a_full_pack():
    # for each gauge LED resistor (found as the R in series with an APT3216SGC):
    # (8.4 V - LED Vf_min) / R <= the current the existing design targets at its own maximum
    ...
```

- [ ] **Step 2: Run to see them fail.**

- [ ] **Step 3: Implement.** `_place_vbat_sense` uses `npf_budget` values (`698k`/`100k`). Re-size each gauge LED's series resistor so its current at 8.4 V equals the current today's design gives at 4.2 V (read the existing value and Vf from the generator's own derivation; keep the same LED). Update the module docstring's threshold section: per-cell targets unchanged, 2S realized values from `gauge_thresholds_v()`, GAUGE1 is the swap cue.

- [ ] **Step 4: Regenerate the schematic; ERC 0.** Run `python3 -m pytest -q -m "not committed_board"` → pass.

- [ ] **Step 5: Commit** — `feat(gauge): read 2S pack voltage; lowest bar is the swap cue`.

---

### Task 4: The swap marker

**Files:**
- Modify: `hardware/gen/gen_shook_detector.py` (new `_place_swap_marker`; `_place_output_buffer`'s `+in` moves from `OUT_FILT` to `BUF_IN`), `hardware/gen/gen_shook_pcb.py` (detector placement), `tests/test_netlist.py`, `tests/test_placement_generator.py`

**Interfaces:**
- Consumes: `PACK_SENSE` (power contract net), `+5V5`, `+3V0REF`, `AGND`; `npf_budget` marker/hold constants and `PARTS["marker_comparator"]`, `PARTS["marker_switch"]`.
- Produces: detector `CONTRACT_NETS` gains `SWAP`, `MARK_V`, `BUF_IN`; `CONSUMED_NETS` gains `PACK_SENSE`. `refs` keys `"u_mark_cmp"`, `"u_mark_sw"`, `"mark_r"` (list), `"hold_rc"` (list), `"mark_byp_c"` (list).

Topology (fixed here; values from `npf_budget`): comparator A compares `PACK_SENSE` with a `+3V0REF` divider, hysteresis by positive feedback → `PACK_OK`. `PACK_OK` charges `HOLD_C` through `HOLD_R`; a diode across `HOLD_R` discharges it at once when `PACK_OK` falls. Comparator B compares the `HOLD_C` node with a `+3V0REF` divider → `SWAP` (high while the cap is below threshold — no pack, or within `T_hold` of seating). `SWAP` drives the SPDT's select: normally-closed throw `OUT_FILT`, normally-open throw `MARK_V`, common `BUF_IN`. All of it runs from `+5V5`. At power-on `HOLD_C` starts empty, so the marker shows for `T_hold` and then releases — intended, it masks part of the power-on transient.

- [ ] **Step 1: Write the failing tests:**

```python
def test_output_buffer_input_is_switched_between_out_filt_and_the_marker():
    # BUF_IN is the MCP6004 unit-4 +in; an SPDT (marker_switch MPN) has its common on BUF_IN
    # and its two throws on OUT_FILT and MARK_V; SWAP is on its select pin
    ...

def test_marker_level_divider_comes_from_the_reference():
    # the R pair +3V0REF->MARK_V->AGND realizes 0.125 V within 0.005 V
    ...

def test_marker_logic_is_powered_from_the_held_up_rail():
    # the comparator's and the switch's supply pins are on +5V5, not VBAT/VHOLD/PACK_F
    ...

def test_hold_timer_values_match_the_budget():
    # the R and C between PACK_OK and the hold node equal npf_budget.HOLD_R / HOLD_C,
    # and a diode bridges the same two nets
    ...
```
  And in `test_placement_generator.py`: `test_the_marker_switch_sits_next_to_the_output_buffer` (its centre within 8 mm of the MCP6004 that drives `BUF_OUT`).

- [ ] **Step 2: Run to see them fail.**

- [ ] **Step 3: Implement `_place_swap_marker(sch, refs, x, y)`** and rewire `_place_output_buffer`. Annotate the block with the normal-operation error budget: `R_on` into the MCP6004's input bias, and the switch's off-leakage into `OUT_FILT` (an op-amp output) — show both are < 1 mV. Update `CONTRACT_NETS`, `CONSUMED_NETS` and their length asserts.

- [ ] **Step 4: Place it** in `gen_shook_pcb.py` with the output buffer, as a `Cluster` if the packer separates them.

- [ ] **Step 5: Regenerate; ERC 0.** `python3 -m pytest -q -m "not committed_board"` → pass.

- [ ] **Step 6: Commit** — `feat(detector): 0.125 V swap marker on the output, held 2 s after a pack is seated`.

---

### Task 5: Simulation — the hot-swap and the marker, in ngspice

**Files:**
- Create: `hardware/spice/power_path.cir`, `hardware/spice/swap_step.cir`, `hardware/spice/models.lib`, `hardware/spice/run.py`, `hardware/spice/results.md`, `tests/test_spice.py`

**Interfaces:**
- Consumes: component values from `npf_budget` and the generators (the testbenches are **generated** by `run.py` from those values, so a value change cannot leave a stale testbench).
- Produces: `run.py: def simulate(bench: str, **scenario) -> dict[str, numpy.ndarray]` — writes the generated `.cir`, runs `ngspice -b`, returns vectors keyed by node name plus `"time"`. Scenario keywords: `pack_out_at_s`, `pack_in_at_s`, `v_out_pack`, `v_in_pack`, `bounce` (list of `(t_s, connected)`), `sw1_off_at_s`, `bank_v0`.

Behavioural models allowed (spec §8.4), each labelled in `models.lib` with what it stands for and its source: LP2951 (dropout from the headroom budget, line regulation and PSRR from its datasheet), REF3030 (line regulation/PSRR from its datasheet), ADXL354 (ratiometric 0 g output as a fraction of `+3V0REF`, source from its datasheet), LTC1966 (square → `Z_OUT` 85 kΩ into the real `C_AVE` → square root), comparators (threshold, hysteresis from the real resistors, propagation delay from the datasheet), analog switch (`R_on`, break-before-make time). Real component values everywhere else. Pack: voltage source + the chosen pack's internal resistance + a switch for presence.

- [ ] **Step 1: Write the failing tests** in `tests/test_spice.py`; skip the module if `shutil.which("ngspice") is None`.

```python
REMOVE, ABSENT = 1.0, 15.0     # pack out at 1 s, back at 16 s
V_OUT_PACK = B.v_start()       # swap from the cue
V_IN_PACK = 8.4

def test_rails_stay_in_regulation_through_a_fifteen_second_swap():
    r = simulate("power_path", pack_out_at_s=REMOVE, pack_in_at_s=REMOVE+ABSENT,
                 v_out_pack=V_OUT_PACK, v_in_pack=V_IN_PACK)
    w = window(r, REMOVE, REMOVE+ABSENT)
    assert np.ptp(w["+5V5"]) < 0.010 and np.ptp(w["+3V0REF"]) < 0.001

def test_marker_appears_within_100_ms_of_removal(): ...           # SHOOK_OUT within 0.125±0.025 by REMOVE+0.1
def test_marker_holds_for_t_hold_after_reseating(): ...           # release between 1.5 and 3.0 s after REMOVE+ABSENT
def test_marker_sits_at_an_eighth_of_a_volt(): ...                 # mean over the absent window 0.125±0.025
def test_output_returns_to_rest_within_ten_millivolts_after_the_hold(): ...  # swap_step bench, no motion
def test_override_path_leaves_normal_output_unchanged(): ...      # SHOOK_OUT with switch vs ideal wire, sine motion, <1 mV
def test_contact_bounce_gives_one_marker_timed_from_the_last_edge(): ...   # bounce 5 edges over 20 ms
def test_first_insertion_into_an_empty_bank_is_current_limited(): ...      # bank_v0=0: peak I(pack) <= npf_budget inrush bound
def test_an_overlong_swap_reads_as_dead_not_as_a_swap(): ...      # absent 60 s: SHOOK_OUT < 0.05 V before reinsertion
def test_switching_off_drops_the_output_within_one_second(): ...  # sw1_off_at_s: SHOOK_OUT < 0.05 V within 1 s
def test_plate_contacts_go_dead_once_the_pack_is_off(): ...       # V(PACK_RAW) < 0.5 V within 1 s of removal
```
  Each `...` is the assertion in its comment, using `simulate` and `window(r, t0, t1)` (a helper returning vectors sliced to `t0 ≤ time ≤ t1`).

- [ ] **Step 2: Run to see them fail.** `python3 -m pytest -q tests/test_spice.py`.

- [ ] **Step 3: Implement `models.lib`, `run.py` and the two bench templates.** `power_path` covers pack → bank → `SW1` → LDO → reference → marker → output buffer → `SHOOK_OUT` with the signal chain replaced by a fixed rest level at `OUT_FILT`; `swap_step` covers `+3V0REF`'s simulated swap waveform (taken from `power_path`) → sensor → high-pass → RMS → combiner/pedestal → low-pass → `SHOOK_OUT`, one axis representative of three.

- [ ] **Step 4: Run.** All pass. If the hold or rail test fails, fix the values in `npf_budget` (and so the schematic) — never the threshold in the test.

- [ ] **Step 5: Write `hardware/spice/results.md`**: each scenario, its numbers, a heading line "**Simulated, not measured**", the list of behavioural models with what they omit (temperature, ageing beyond `BANK_AGEING`, the real ADXL354's own supply-rejection behaviour).

- [ ] **Step 6: Commit** — `test(spice): hot-swap, swap marker and failure cases simulated in ngspice`.

---

### Task 6: Regenerate, route and fill the board

**Files:**
- Regenerate: `hardware/shook/shook.kicad_pcb`, `hardware/shook/routing.md`
- Modify: `hardware/shook/floorplan.md`, any committed-board test whose fixed expectations change, `tests/test_placement.py`

- [ ] **Step 1: Run the pipeline** (recipe above: place → route → fill → fill).

- [ ] **Step 2: DRC on the filled board.** `kicad-cli pcb drc --severity-all --format json -o /tmp/drc.json hardware/shook/shook.kicad_pcb`. Expected: **0 unconnected**; no new non-cosmetic finding categories versus `routing.md`'s accepted list. If nets fail to route, treat it as placement first (the RMSIN_Y lesson, `docs/lessons-for-future-projects.md` §12): cluster the parts that share the failing net before touching the router.

- [ ] **Step 3: Add the board-level test:** `test_holdover_bank_and_entry_chain_are_on_the_committed_board` in `tests/test_placement.py` — every ref the netlist puts on `PACK_RAW`/`PACK_F`/`VHOLD` is placed on the board, inside its courtyard rules (the existing helpers do this per part).

- [ ] **Step 4: Run the full suite.** `python3 -m pytest -q` → **all pass**, no `-m` filter. Fix committed-board expectations that encoded the old design (counts, the J2 edge, the doubler) by re-deriving them from the board, not by loosening them.

- [ ] **Step 5: Regenerate twice and compare.** Two full pipeline runs produce byte-identical boards (`cmp`). Expected: identical.

- [ ] **Step 6: Update `floorplan.md`** (power region contents; doubler corner gone) and `routing.md`'s narrative.

- [ ] **Step 7: Commit** — `feat(board): regenerate on the NP-F power design -- N/N nets, 0 unconnected`.

---

### Task 7: The enclosure

**Files:**
- Modify: `enclosure/gen_enclosure.py`, `enclosure/README.md`, `tests/test_enclosure.py`

**Interfaces:**
- Consumes: `npf_budget.PARTS["npf_plate"]` (its outline and hole pattern from its drawing), the bank cell height, `PARTS["sw1"]`'s body if it changed, the committed board.
- Produces: `build_npf_plate_mount()`; constants `PLATE_W_MM`, `PLATE_L_MM`, `PLATE_HOLES` (list of `(x, y)` in lid coordinates), `PACK_ENVELOPE_MAX_MM = (L, W, H)` for the NP-F970, `CABLE_ENTRY_D_MM`.

- [ ] **Step 1: Retire** `test_a_usb_c_plug_can_actually_reach_the_receptacle`, `test_the_usb_c_opening_is_recessed_not_a_flush_hole`, `test_the_battery_bay_accepts_a_worst_case_protected_18650`, `test_the_battery_hatch_closes_the_bay_and_seats_on_the_shell`, `_j2_board_xy`, `_seated_hatch`.

- [ ] **Step 2: Write the failing tests:**

```python
def test_shell_returns_to_the_board_footprint_in_y():   # no bay: shell Y = board Y + 2 * (wall + clearance)
def test_inner_height_is_set_by_the_tallest_remaining_part():  # INNER_H_MM == max(J3 barrel, bank cell, SW1) + the existing clearance rule
def test_npf_plate_mount_does_not_cover_any_lid_opening():     # the plate outline and the NP-F970 envelope miss every opening
def test_npf_plate_is_not_on_the_chair_mounting_face(): ...
def test_cable_entry_has_strain_relief(): ...                  # the entry passes through a boss/saddle, not a bare hole
```

- [ ] **Step 3: Run to see them fail.**

- [ ] **Step 4: Implement.** Delete `BAY_*`, `CELL_*`, `HATCH_*`, `build_battery_hatch()`, the USB-C port and the USB-CONNECTED LED opening. Re-derive `INNER_H_MM` and every quantity derived from it (the clamp-pillar chain), as Task 12d did — re-derived, not scaled. Add the plate mount on the face chosen within the spec §7 constraints (the lid top is the expected candidate; if the plate's screws pass through the lid, they must not load the clamp pillar). If `SW1` changed part, update its lid opening.

- [ ] **Step 5: Run.** `python3 -m pytest -q` → all pass. Rebuild the STL/STEP outputs the README names.

- [ ] **Step 6: Rewrite `enclosure/README.md`'s Task 12d section** as history and add an "NP-F" section: what was removed, where the plate sits and why, the new `INNER_H_MM` derivation, the plate's mass with an F970 as an open item for the owner (spec §2 non-goals).

- [ ] **Step 7: Commit** — `feat(enclosure): NP-F plate replaces the 18650 bay, hatch and USB port`.

---

### Task 8: Contract, documents and the manifest

**Files:**
- Modify: `docs/interface-note.md`, `docs/superpowers/specs/2026-08-13-wl-shook-design.md`, `docs/CHECKPOINT.md`, `README.md`, `hardware/README.md`, `hardware/shook/design-review.md`, `docs/wl-sync-bnc-warning.md` (if it mentions USB)

- [ ] **Step 1: Amend the contract** in `docs/interface-note.md`: a table row "Swap marker — 0.125 V ± 25 mV while no pack is seated and for 2 s (1.5–3.0 s) after one is"; a paragraph in "What the pedestal is for" (0 V dead, 0.125 V alive and swapping, ≥ 0.250 V live); replace the `wl-shook USB … DISCONNECTED` checklist item and its section with the swap rule ("swap between trials while one gauge bar remains; swaps appear in the record at 0.125 V"); state that real-time detection is a request to `wl-sync`, not a change made here. Remove every claim about USB, charging, or the charger interlock.

- [ ] **Step 2: Supersession notes** at the head of the original spec's §5 and the two §6 rows, pointing to the NP-F spec; the original text stays. Add to that spec's §8 acceptance test the first-built-unit bench steps (NP-F spec §8.6): a timed 15 s swap from a pack at the GAUGE1 threshold with the BNC recorded (rails, marker level and hold, return to rest), and the OFF-state pack current with the switch OFF.

- [ ] **Step 3: `design-review.md`:** add rows for the entry protection, the ideal diode, the holdover budget, the OFF drain, and the marker, each citing `npf_budget`/`results.md` and marked derived or simulated; retire the USB/charger rows with a dated note. §7 sign-off untouched.

- [ ] **Step 4: Sweep for stale claims.** `grep -rn -i "usb\|18650\|bq21040\|lm2660\|doubler\|charg" README.md docs hardware/README.md hardware/shook/*.md enclosure/README.md` — every hit is either history (dated, past tense) or fixed.

- [ ] **Step 5: `docs/CHECKPOINT.md`:** state table (nets, parts, DRC, tests), the NP-F decisions and the open items: the pack mass on the chair (owner), the `wl-sync` real-time request, recording NP-F in `wl-juicer`, retiring the `wl-works` USB checklist line, and Phase 3 Task 11 (fab outputs) now unblocked.

- [ ] **Step 6: Manifest.** No dependency or deployment changed; confirm:
  `pip install git+https://github.com/jakewesterberg/wl-manifest.git && wl-check` → passes. If `status:` in `wl.yaml` describes the power design, update it.

- [ ] **Step 7: Final run.** `python3 -m pytest -q` → all pass; ERC 0; DRC 0 unconnected.

- [ ] **Step 8: Commit** — `docs: NP-F power -- contract amendment, supersession notes, review rows`.

---

## Done when

- Spec §8 items 1–5 hold: ERC 0; filled-board DRC 0 unconnected; headroom, holdover and OFF-drain budgets closed in `npf_budget` and green in `tests/test_npf_budget.py`; `tests/test_spice.py` green and `results.md` labelled simulated; the full suite green.
- Spec §8 item 6 is written into the original spec's §8 acceptance test as bench steps for the first built unit (Task 8, Step 2).
- No USB, charger or doubler part, net or claim remains outside dated history.

## What this plan deliberately does not do

- Change `wl-sync`, `wl-juicer` or `wl-works`. Their follow-ups are recorded in `CHECKPOINT.md`.
- Generate fab outputs. That is Phase 3 Task 11, now unblocked by this work.
- Design the chair coupling for the added pack mass (owner, later).
- Read the NP-F InfoLithium terminal.
