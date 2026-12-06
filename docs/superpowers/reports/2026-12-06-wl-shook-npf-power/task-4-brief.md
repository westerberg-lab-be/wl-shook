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

