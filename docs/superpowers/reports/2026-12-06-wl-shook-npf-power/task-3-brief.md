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

