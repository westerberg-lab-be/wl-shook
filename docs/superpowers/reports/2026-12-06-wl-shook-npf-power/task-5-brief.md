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

