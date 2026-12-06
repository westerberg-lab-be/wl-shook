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

