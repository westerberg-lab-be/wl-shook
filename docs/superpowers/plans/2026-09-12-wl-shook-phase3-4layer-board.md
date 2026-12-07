# wl-shook Phase 3 — The 4-Layer Board Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Regenerate `hardware/shook/shook.kicad_pcb` on a 4-layer `Sig / GND / GND / Sig` stackup, carrying the thirteen components Phase 2 added, fully re-routed and DRC-clean — and close the schematic/PCB desyncs with a test that stops them coming back.

**Architecture:** The board is **regenerated from the netlist, not migrated**. Placement comes from `gen_shook_pcb.py`, routing from `shook_router.py`. Per spec §5.1 the A* search space does not change: in a `Sig / plane / plane / Sig` stackup `F.Cu` and `B.Cu` remain the only *routed* layers and the inner two are **poured, not searched**, so `VIA_COST`, `PREFERRED_AXIS` and the cost model are untouched. This is a stackup change wearing a router change's clothes.

**Tech Stack:** Python 3.11+, pytest, KiCad 10.0.5 (`kicad-cli`), build123d (enclosure, untouched here).

**Spec:** [`docs/superpowers/specs/2026-08-17-wl-shook-4layer-emc-design.md`](../specs/2026-08-17-wl-shook-4layer-emc-design.md) — §5 is the section this plan implements, §5.3 its carried debt, §5.4 what it buys. Read also [`docs/CHECKPOINT.md`](../../CHECKPOINT.md)'s "Phase 3 entry criteria" and [`hardware/shook/floorplan.md`](../../../hardware/shook/floorplan.md)'s "Phase 3 placement constraints" — both were written by Phase 2 specifically for this plan and carry findings that are not in the spec.

## Global Constraints

Copied verbatim from the specs. Every task's requirements implicitly include these.

- **Hand-solderable packages only.** Nothing finer than the carve-out in the Global Constraints document; LFCSP excluded outright.
- **Nothing faces the animal.** All indicators and controls face the experimenter (`floorplan.md`).
- **Grounding: Floating.** Battery only — no supply drawn from the rig, no mains reference while running. **No chassis bond, no earth reference, and no netted mounting holes**, on four layers exactly as on two.
- **No microcontroller, no firmware, no digital output of any kind.** All-analog signal chain.
- **Nothing has been fabricated, assembled or measured.** Every figure is derived or datasheet-sourced. Do not write any number in a way that implies measurement.
- **These values are a published contract and must not move:** full-scale 5.000 V; pedestal 0.250 V; output bandwidth ~10 Hz (10.07 Hz realized); high-pass 2 Hz (2.004 Hz realized); averaging τ 187 ms (165–209 ms part to part); output impedance 100 Ω series with clamp diodes at the connector.
- **These four value sets are not interchangeable:** 100 k / 140 k (combiner ratio); 11.0 k / 1.0 k (pedestal divider); 169 k with 0.47 µF (2 Hz high-pass, matched across axes); 1.0 Ω (LP2951 ESR zero). **Resolve them by value and function, never by designator** — Phase 2's insertions renumbered them and `R14` is now a 1.00 kΩ RFI resistor, not a 169 kΩ filter resistor.
- **All 107 tests must pass** at the end of every task. `python3 -m pytest -q` from the repo root. Run it before starting, too: if the baseline is not 107, report that rather than proceeding.
- **`kicad-cli sch erc` must report 0 violations** at the end of every task, and **`kicad-cli pcb drc` 0 violations** from Task 9 onward.
- **The schematic is finished and must not be edited** except for the one generator change Task 1 names. Phase 2 closed it; this plan consumes it.

## Why the board is regenerated exactly once

Phase 2's discipline was "never touch the board". Phase 3's is narrower but just as load-bearing: **touch it once, in Task 9.**

Tasks 1–8 change generators and tests only. They are verified by unit-testing the functions they change against synthetic inputs, not by writing a board. Task 9 then performs the single regeneration → route → fill → stitch → fill → DRC cycle and commits the result.

The reason is the routing workflow's own fragility, recorded in `docs/CHECKPOINT.md`: **`route → fill → stitch → fill → drc`, and the order is load-bearing.** Skipping either fill makes the DRC report structurally incapable of distinguishing a good board from a bad one. Regenerating repeatedly across tasks would mean running that cycle many times and reviewing an unrouted board in between — which is both slow and exactly how a half-filled intermediate state gets committed and believed.

**Consequence to state plainly:** between Task 1 and Task 9 the committed board still has the Phase 1 placement and routing. Tests that assert board properties (`tests/test_routing.py`, `tests/test_placement.py`) go on passing against it, because it is unchanged. Nothing is in a broken intermediate state at any commit boundary.

## File Structure

| File | Responsibility | Change |
|---|---|---|
| `hardware/gen/gen_shook_power.py` | Power sheet. `l_dbl`/`c_dbl` (~line 929) are local variables never added to `refs` | Modify — expose them |
| `hardware/gen/gen_shook_pcb.py` | Placement. `role_refs` dict, the per-sheet placement lists, `assert len(footprints) == 129`, the layer/stackup call | Modify |
| `hardware/gen/kicad_pcb.py` | Board file emission. The `(layers ...)` block and `(stackup ...)` in the header template (~line 705), `Zone`/footprint layer plumbing | Modify |
| `hardware/gen/shook_router.py` | `render_ground_zone()` → plane generation; via clearance model gains anti-pads; `write_design_rules()` gains 4-layer process rules | Modify |
| `hardware/gen/stitch_ground_islands.py` | Largely obsoleted by solid planes | Modify — see Task 10 |
| `tests/test_board_agrees_with_schematic.py` | **NEW.** The test whose absence let 67 value and 15 footprint desyncs go unnoticed | Create |
| `tests/test_placement.py` | Gains the three spec §4 placement-constraint assertions | Modify |
| `tests/test_routing.py` | Gains 4-layer assertions; existing 2-layer ones updated | Modify |
| `hardware/shook/shook.kicad_pcb` | Regenerated output — **Task 9 only** | Regenerate |
| `hardware/shook/routing.md` | Regenerated report | Regenerate |
| `hardware/shook/fab/` | **NEW**, Task 11 — the fab outputs deferred since Task 11 Steps 1–2 | Create |

---

### Task 1: `role_refs` — the prerequisite that blocks everything else

**Files:**
- Modify: `hardware/gen/gen_shook_power.py` (~line 929, the doubler LC)
- Modify: `hardware/gen/gen_shook_pcb.py` (`role_refs` consumption, the per-sheet placement lists, `assert len(footprints) == 129`)
- Test: `tests/test_placement.py`

**Interfaces:**
- Consumes: nothing.
- Produces: every one of Phase 2's thirteen parts reachable from `role_refs`, so `lay()` is called on it. Later tasks assume the regenerated board contains all 142 components.

`floorplan.md`'s "Phase 3 placement constraints" section documents this gap in full and it is the authority; read it before starting. In short: `gen_shook_pcb.py` does not know Phase 2's parts exist, and **the gap is not uniform**.

- Six parts are already exposed by their sheet generators and the gap is purely in `gen_shook_pcb.py`'s consumption: `refs["rfi_r"]`/`refs["rfi_c"]` (frontend, §4.4 axis RF filters), `refs["fb_out"]`/`refs["c_out_rf"]` (detector, §4.3 output ferrite and shunt), `refs["cmc"]`/`refs["tvs"]` (power, §4.5 CM choke and TVS).
- `TP2` (§4.1 shield pad) likewise.
- **The doubler LC is the exception.** `l_dbl` and `c_dbl` in `gen_shook_power.py` are local variables never added to `refs` at all, so this task needs a *generator* edit there, not only a `gen_shook_pcb.py` one.

`assert len(footprints) == 129` is the sharpest symptom — it fires before placement starts, against a real count of 142 — but **changing that number alone is not the fix**: a part absent from its sheet's placement list is silently never laid down, despite existing in the netlist.

- [ ] **Step 1: Write the failing test**

Add to `tests/test_placement.py`:

```python
def test_every_netlist_component_is_placed_on_the_board():
    """The board must contain every component the schematic declares.

    Phase 2 added thirteen parts that gen_shook_pcb.py's own role_refs lists did not
    know about. A part missing from a placement list is never passed to lay(), so it
    is silently absent from the board while present in the netlist -- and no DRC,
    ERC or routing check can see the absence, because every net that part sits on is
    still routed through its other pads.
    """
    from hardware.gen.check_shook_netlist import parse_netlist
    placed = {ref for ref, _ in _board_footprints()}       # helper already in this file
    declared = set(parse_netlist(NETLIST_PATH).keys())
    missing = sorted(declared - placed)
    assert not missing, f"in the netlist but not on the board: {missing}"
```

Use this file's existing board-reading helper rather than writing a second one; if it is named differently, adapt the call and keep the assertion identical.

- [ ] **Step 2: Run it and confirm it fails for the right reason**

Run: `python3 -m pytest tests/test_placement.py::test_every_netlist_component_is_placed_on_the_board -v`
Expected: FAIL listing the thirteen Phase 2 refs. **If it fails with an import or helper error instead, fix that first** — a test that errors is not a test that found the defect.

- [ ] **Step 3: Expose the doubler LC in the power sheet generator**

In `gen_shook_power.py`, where `l_dbl` and `c_dbl` are created (~line 929), add them to the returned dict exactly as the sibling parts are:

```python
    refs["l_dbl"] = l_dbl
    refs["c_dbl"] = c_dbl
```

- [ ] **Step 4: Consume all thirteen in `gen_shook_pcb.py`**

Add each new ref to the placement list for its own region, following the existing `sensor_rest` / `detector_items` / `power_rest` pattern in that file. Place them per `floorplan.md`'s region table: the axis RF filters with the frontend, the ferrite/shunt/shield-pad on the Output edge, the CM choke and TVS on the Experimenter face, the doubler LC in the Power corner.

**Do not add a part to a region the floorplan does not assign it to.** The region table is the authority and it was re-verified against the regenerated BOM on 2026-09-12.

- [ ] **Step 5: Derive the count instead of hard-coding it**

Replace `assert len(footprints) == 129` with an assertion against the netlist rather than a literal, so it cannot go stale again:

```python
    expected = len(parse_netlist(DEFAULT_NET_PATH))
    assert len(footprints) == expected, (
        f"{len(footprints)} footprints placed against {expected} components in the "
        "netlist -- a part is in a sheet generator but not in this file's placement list"
    )
```

- [ ] **Step 6: Run the test and the full suite**

Run: `python3 -m pytest -q`
Expected: 108 passed (107 + the new one).

- [ ] **Step 7: Commit**

```bash
git add hardware/gen/gen_shook_power.py hardware/gen/gen_shook_pcb.py tests/test_placement.py
git commit -m "fix(pcb): role_refs did not know Phase 2's thirteen parts exist

A part absent from a placement list is never passed to lay(), so it is
silently missing from the board while present in the netlist -- invisible
to DRC, ERC and every routing check, because the nets it sits on are still
routed through its other pads.

The doubler LC needed a generator edit too: l_dbl and c_dbl were locals in
gen_shook_power.py, never added to refs at all.

The count assertion is now derived from the netlist rather than written as
129, so it cannot go stale the same way twice."
```

---

### Task 2: The comparison helper whose absence hid 67 desyncs

**Files:**
- Create: `tests/test_board_agrees_with_schematic.py`
- Test: itself

**Interfaces:**
- Consumes: nothing.
- Produces: `compare_board_to_schematic(board_text, sch_values, sch_footprints) -> list[Disagreement]`, consumed by Task 9's assertion.

`docs/CHECKPOINT.md` records why this matters: `tests/test_bom.py`'s `parse_placed_parts()` reads only `.kicad_sch`, **so nothing can see a `.kicad_pcb` that disagrees with the schematic** — on value, on footprint, or on which physical part a designator names. That blindness is why 67 value and 15 footprint disagreements accumulated unnoticed, and why spec §5.3's own enumeration (15 references, values only) was both undercounted and wrong on content.

**This task writes the helper and unit-tests it on synthetic input. It does NOT assert the real board is clean** — the real board is not clean until Task 9, and a test that cannot pass yet does not belong in a green suite. Task 9 adds that assertion.

- [ ] **Step 1: Write the failing test**

Create `tests/test_board_agrees_with_schematic.py`:

```python
"""The board and the schematic must name the same part at every designator.

This file exists because nothing else could see a disagreement. tests/test_bom.py
parses only .kicad_sch, so a .kicad_pcb carrying a stale Value or Footprint was
invisible to every gate -- which is how 67 value and 15 footprint disagreements
accumulated, and how spec Sec.5.3 came to enumerate 15 of them, values only.

Compares BOTH properties. Value alone is not enough: Phase 2 moved C4/C5 from
1206 to 1210 in the schematic while the board kept 1206, and a value-only diff
reconciles every value and still leaves a 1206 land pattern under a 1210 part.
"""
import pytest
from hardware.gen.board_schematic_diff import compare, Disagreement  # noqa: E402


def test_reports_a_value_disagreement():
    board = {"C4": ("47uF", "Capacitor_SMD:C_1206_3216Metric")}
    sch   = {"C4": ("100uF", "Capacitor_SMD:C_1206_3216Metric")}
    assert compare(board, sch) == [Disagreement("C4", "value", "47uF", "100uF")]


def test_reports_a_footprint_disagreement_even_when_the_value_matches():
    board = {"C4": ("47uF", "Capacitor_SMD:C_1206_3216Metric")}
    sch   = {"C4": ("47uF", "Capacitor_SMD:C_1210_3225Metric")}
    assert compare(board, sch) == [
        Disagreement("C4", "footprint",
                     "Capacitor_SMD:C_1206_3216Metric",
                     "Capacitor_SMD:C_1210_3225Metric")
    ]


def test_reports_both_when_both_differ():
    board = {"D1": ("1N5817", "Diode_SMD:D_SOD-123")}
    sch   = {"D1": ("TVS 5.5V", "Diode_SMD:D_SMA")}
    assert len(compare(board, sch)) == 2


def test_silence_when_they_agree():
    same = {"R9": ("1.0", "Resistor_SMD:R_0603_1608Metric")}
    assert compare(same, same) == []


def test_a_designator_on_only_one_side_is_reported_not_skipped():
    """The failure mode this guards: a part in the netlist that never reached the
    board is exactly Task 1's defect, and a diff that quietly ignores one-sided
    designators would report the board clean while a component is missing."""
    board = {}
    sch   = {"TP2": ("SHIELD tie (foil liner)", "TestPoint:TestPoint_Pad_D2.5mm")}
    assert compare(board, sch) == [Disagreement("TP2", "missing-from-board", None,
                                                "SHIELD tie (foil liner)")]
```

- [ ] **Step 2: Run it and confirm it fails**

Run: `python3 -m pytest tests/test_board_agrees_with_schematic.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'hardware.gen.board_schematic_diff'`. Note the import path: this repository's tests reach generator modules as `from hardware.gen.<module> import ...` after inserting `REPO_ROOT` on `sys.path` (see `tests/test_bom.py:67`). Follow that, not a bare module name.

- [ ] **Step 3: Write the helper**

Create `hardware/gen/board_schematic_diff.py` (beside the other generator-side helpers, so both the test and any future tooling can import it):

```python
"""Compare what the board says a designator is against what the schematic says.

Deliberately dumb: it takes two {ref: (value, footprint)} maps and reports
differences. Reading those maps out of the real files is the caller's job, so this
logic can be unit-tested without a board on disk.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Disagreement:
    ref: str
    field: str          # "value" | "footprint" | "missing-from-board" | "missing-from-schematic"
    board: str | None
    schematic: str | None


def compare(board: dict, schematic: dict) -> list[Disagreement]:
    out: list[Disagreement] = []
    for ref in sorted(set(board) | set(schematic)):
        if ref not in board:
            out.append(Disagreement(ref, "missing-from-board", None, schematic[ref][0]))
            continue
        if ref not in schematic:
            out.append(Disagreement(ref, "missing-from-schematic", board[ref][0], None))
            continue
        bv, bf = board[ref]
        sv, sf = schematic[ref]
        if bv != sv:
            out.append(Disagreement(ref, "value", bv, sv))
        if bf != sf:
            out.append(Disagreement(ref, "footprint", bf, sf))
    return out
```

- [ ] **Step 4: Run the tests**

Run: `python3 -m pytest tests/test_board_agrees_with_schematic.py -v`
Expected: PASS, 5 tests.

- [ ] **Step 5: Run the full suite and commit**

Run: `python3 -m pytest -q` — expected 113 passed.

```bash
git add hardware/gen/board_schematic_diff.py tests/test_board_agrees_with_schematic.py
git commit -m "test: the board/schematic comparison nothing could do before

tests/test_bom.py parses only .kicad_sch, so a .kicad_pcb carrying a stale
Value or Footprint was invisible to every gate. That blindness is how 67
value and 15 footprint disagreements accumulated unnoticed.

Compares BOTH properties, because value alone is not enough: C4/C5 moved
1206 -> 1210 in the schematic while the board kept 1206, and a value-only
diff reconciles every value and still leaves a 1206 land pattern under a
1210 part. One-sided designators are reported rather than skipped.

Unit-tested on synthetic maps; the assertion against the real board lands
in the task that regenerates it."
```

---

### Task 3: Regroup the gauge LEDs

**Files:**
- Modify: `hardware/gen/gen_shook_pcb.py` (Experimenter-face placement)
- Modify: `hardware/shook/floorplan.md`
- Test: `tests/test_placement.py`

**Interfaces:**
- Consumes: Task 1's `role_refs` fix.
- Produces: the four gauge LEDs contiguous. Task 9's regeneration realises it on the board.

`docs/CHECKPOINT.md` carries this as an open usability defect and says explicitly it must happen **before** anyone hand-finishes the board — "it needs a re-place and re-route, so doing it after someone hand-finishes the board wastes that." Phase 3 is that re-place.

On the current board the four gauge LEDs sit at x = 53.32 and 5.28 / 11.04 / 16.80 — **one segment 37 mm from the other three, with the charge-status indicator between them.** Nothing is electrically wrong; it is a usability defect against `floorplan.md`'s own "one panel cutout, one purpose" reasoning, and it also forces the enclosure's light pipes into two separate groups.

**Designators: resolve by function, not by number.** Phase 2's insertions renumbered these. In the current schematic and BOM the four gauge LEDs are `D7`–`D10` (`APT3216SGC`) and the through-hole USB indicator is `D11` (`WP7113ID`); on the frozen board they are `D6`–`D9` and `D10`. Read `hardware/shook/shook-bom.csv` rather than trusting any number written in prose.

- [ ] **Step 1: Write the failing test**

Add to `tests/test_placement.py`:

```python
def test_the_four_gauge_leds_are_contiguous():
    """floorplan.md's own "one panel cutout, one purpose" reasoning. Resolved by
    VALUE, not designator: Phase 2's insertions renumbered the D-prefix and the
    board and schematic disagree about which number these are."""
    leds = [(ref, x, y) for ref, x, y, value in _board_footprints_with_values()
            if value == "APT3216SGC"]
    assert len(leds) == 4, f"expected four gauge LEDs, found {[r for r, _, _ in leds]}"
    xs = sorted(x for _, x, _ in leds)
    span = xs[-1] - xs[0]
    assert span < 25.0, (
        f"gauge LEDs span {span:.2f}mm in x -- they are meant to read as one bar "
        f"behind one cutout, not as separate indicators"
    )
```

Adapt the helper name to this file's existing convention; if no value-carrying helper exists, extend the one that reads footprints rather than adding a second reader.

- [ ] **Step 2: Run it and confirm it fails**

Run: `python3 -m pytest tests/test_placement.py::test_the_four_gauge_leds_are_contiguous -v`
Expected: FAIL with a span of roughly 48 mm.

- [ ] **Step 3: Place the four together**

In `gen_shook_pcb.py`'s Experimenter-face section, place the four gauge LEDs as one contiguous run at a common y, in ascending designator order, and keep the charge-status and USB indicators out of the middle of that run. Follow the existing shelf-packing idiom rather than hard-coding coordinates.

- [ ] **Step 4: Record it in the floorplan**

`floorplan.md` describes regions in prose; add one sentence to the Experimenter-face row noting that the four gauge LEDs are a contiguous bar by constraint, with the test's name.

- [ ] **Step 5: Run the suite and commit**

Run: `python3 -m pytest -q` — expected 114 passed.

```bash
git add hardware/gen/gen_shook_pcb.py hardware/shook/floorplan.md tests/test_placement.py
git commit -m "fix(pcb): the gauge LEDs read as three indicators and a stray

One segment sat 37mm from the other three with charge-status between them.
Nothing electrically wrong; a usability defect against floorplan.md's own
'one panel cutout, one purpose' reasoning, and it forces the enclosure's
light pipes into two groups.

CHECKPOINT.md says to do this before any hand-routing, because it needs a
re-place and a re-route. This is that re-place.

Asserted by VALUE, not designator: Phase 2's insertions renumbered the
D-prefix and the board and schematic disagree about which number these are."
```

---

### Task 4: The three spec §4 placement constraints

**Files:**
- Modify: `tests/test_placement.py`
- Modify: `hardware/gen/gen_shook_pcb.py` if any constraint does not already hold

**Interfaces:**
- Consumes: Tasks 1 and 3.
- Produces: three assertions Task 9's regenerated board must satisfy.

`floorplan.md`'s "Phase 3 placement constraints" table is the authority and names each test. These are requirements of spec §4 that live in placement rather than connectivity, so Phase 2 could not implement them.

**Why these cannot be delegated to the router**, in that section's own words: `shook_router.py` minimizes a cost function over its grid and **has no term for radiated emission** — a route that is cheap by `VIA_COST` can enclose a large loop. A clean DRC will not report the violation.

| Constraint | Source |
|---|---|
| The shield-bond pad (`TP2`) sits adjacent to `J3`'s shell bond — one tie point, co-located | §4.1 |
| `PUMP_P`/`PUMP_N` enclose minimum loop area; the pump cap sits hard against `U2` | §4.2 |
| The §4.2 LC sits between `U2` and `U3`, not routed across the board and back | §4.2 |

- [ ] **Step 1: Write the three failing tests**

```python
def test_the_shield_pad_is_co_located_with_the_bnc_shell_bond():
    """Spec Sec.4.1: the foil liner gets ONE tie point and it shares the BNC's
    single-point bond. A pad placed far from J3 is a second ground reference in
    all but name -- the loop this design exists to avoid."""
    tp = _pos_of_value("SHIELD tie (foil liner)")
    j3 = _pos_of_value("SHOOK_OUT (BNC)")
    d = math.dist(tp, j3)
    assert d < 15.0, f"shield pad is {d:.1f}mm from J3 -- co-located means beside it"


def test_the_pump_capacitor_sits_hard_against_the_doubler():
    """Spec Sec.4.2: PUMP_P/PUMP_N enclose the switching loop. Loop area is set by
    placement; the router has no term for it."""
    u2 = _pos_of_value("LM2660 (doubler)")
    cap = _nearest_value_to("47uF", u2)
    d = math.dist(cap, u2)
    assert d < 8.0, f"pump cap is {d:.1f}mm from U2 -- that is the loop area"


def test_the_doubler_lc_sits_between_the_pump_and_the_ldo():
    """Spec Sec.4.2: the LC belongs between U2 and U3, not routed across the board
    and back. A filter reached by a long trace filters the trace too."""
    u2 = _pos_of_value("LM2660 (doubler)")
    u3 = _pos_of_value("LP2951ACM/NOPB")
    ind = _pos_of_value("100uH")
    assert math.dist(ind, u2) < 20.0 and math.dist(ind, u3) < 20.0, (
        "the Sec.4.2 inductor is not between the doubler and the LDO"
    )
```

Write `_pos_of_value()` and `_nearest_value_to()` once, beside this file's existing board reader. **Resolve every part by value, never by designator** — the four frozen value sets were renumbered by Phase 2 and `floorplan.md` says outright not to trust a designator in prose without checking the BOM.

- [ ] **Step 2: Run them and record which already hold**

Run: `python3 -m pytest tests/test_placement.py -k "shield_pad or pump_capacitor or doubler_lc" -v`

These run against the **frozen Phase 1 board**, which contains none of these parts, so expect failures that say the value was not found. That is the correct RED here — the parts arrive in Task 9. Note in your report which of the three, if any, pass for the wrong reason.

- [ ] **Step 3: Mark them as awaiting the regeneration**

Because Task 9 is what makes these satisfiable, and the suite must be green at every commit boundary, mark the three `@pytest.mark.xfail(reason="placement lands in Phase 3 Task 9", strict=True)`. **`strict=True` matters**: it makes the suite fail if they start passing without the xfail being removed, so they cannot be silently forgotten.

- [ ] **Step 4: Run the suite and commit**

Run: `python3 -m pytest -q` — expected 114 passed, 3 xfailed.

```bash
git add tests/test_placement.py
git commit -m "test: the three spec Sec.4 placement constraints, xfail until Task 9

Requirements of spec Sec.4 that live in placement rather than connectivity,
so Phase 2 could not implement them and floorplan.md carried them here.

They cannot be delegated to the router: shook_router.py minimizes a cost
function with no term for radiated emission, so a route that is cheap by
VIA_COST can still enclose a large loop, and a clean DRC will not say so.

xfail(strict=True) rather than omitted, so the suite fails if they start
passing while still marked -- they cannot be silently forgotten."
```

---

### Task 5: The 4-layer stackup

**Files:**
- Modify: `hardware/gen/kicad_pcb.py` (~line 705, the header template)
- Modify: `docs/superpowers/specs/2026-08-17-wl-shook-4layer-emc-design.md` §5.2 (dated note — it names the wrong file)
- Test: `tests/test_routing.py`

**Interfaces:**
- Consumes: nothing.
- Produces: a board header declaring four copper layers. Tasks 6–8 assume `In1.Cu` and `In2.Cu` exist and are named exactly as emitted here.

Spec §2.3 fixes the stackup and its reasoning:

```
F.Cu     signal (horizontal) + power traces
In1.Cu   SOLID GND   <- reference plane for F.Cu
In2.Cu   SOLID GND   <- reference plane for B.Cu
B.Cu     signal (vertical) + power traces
```

**Two ground planes, no power plane** — and §2.3 says that is a rejection on technical grounds, not cost: with five-plus low-current rails a power plane must be split into islands, and *"a split plane under a high-impedance analog front end reintroduces exactly the reference-gap pathology GP-001 exists to flag."*

**Before you start — spec §5.2 names the wrong file for this change.** Its table says
*"`gen_shook_pcb.py` | Layer list, stackup definition, board thickness"*. It is not there: the
`(layers ...)` block and the `(stackup ...)` are both in **`hardware/gen/kicad_pcb.py`**'s board
header template (~line 705), which `gen_shook_pcb.py` calls into. An implementer following the
spec's table would edit a file that does not contain the thing being changed. Correct the spec's
row with a dated in-place note as part of this task — the same treatment Phase 2 applied to §6's
stale designators — and do not rewrite its reasoning.

- [ ] **Step 1: Determine KiCad 10's copper-layer numbering — do not guess it**

The current template emits `(0 "F.Cu" signal)` and `(2 "B.Cu" signal)` for two layers. **The ordinals for a four-layer board are not derivable from that, and no 4-layer example ships with KiCad 10.0.5** (checked: `stm32f100-discovery-shield` and `EuroCard160mmX100mm` are both 2-layer).

Establish the real numbering from KiCad itself before writing any: create a throwaway 4-layer board in the GUI or via `kicad-cli`, save it, and read its `(layers ...)` block. Record where you got it.

**Why this is a step rather than a number in this plan:** `write_design_rules()`'s own docstring records what happened last time something was put in the wrong place in a board file — KiCad refused to load it outright, and that docstring calls that *"the GOOD case"* because it was loud and immediate. A wrong layer ordinal is the quiet case: KiCad may load the file and assign copper to a layer nobody intended.

- [ ] **Step 2: Write the failing test**

Add to `tests/test_routing.py`:

```python
def test_the_board_declares_four_copper_layers(board):
    """Spec Sec.2.3: Sig / GND / GND / Sig. Two ground planes, no power plane --
    a split power plane under the high-impedance front end would reintroduce the
    reference-gap pathology the 4-layer move exists to clear."""
    copper = re.findall(r'\((\d+) "((?:F|In\d+|B)\.Cu)" (\w+)\)', board)
    names = [n for _, n, _ in copper]
    assert names == ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu"], names
```

- [ ] **Step 3: Run it and confirm it fails**

Expected: FAIL — the committed board still declares two.

- [ ] **Step 4: Emit four copper layers and a 4-layer stackup**

Update the `(layers ...)` block and the `(stackup ...)` in `kicad_pcb.py`'s header template. The stackup needs two copper layers and the dielectrics between them; keep total board thickness at 1.6 mm unless the fab's stock stackup says otherwise, and say in a comment which you used and why.

- [ ] **Step 5: Run the suite and commit**

The board is not regenerated, so this test reads the old board and still fails. **Mark it `xfail(strict=True)` with reason "board regenerates in Task 9"**, exactly as Task 4 did, and note that Task 9 removes the marker.

Run `python3 -m pytest -q` — expected 115 passed, 4 xfailed.

```bash
git add hardware/gen/kicad_pcb.py tests/test_routing.py
git commit -m "feat(pcb): emit a 4-layer Sig/GND/GND/Sig stackup

Spec Sec.2.3. Two ground planes and no power plane, which that section
rejects on technical grounds rather than cost: with five-plus low-current
rails a power plane must be split into islands, and a split plane under a
high-impedance analog front end reintroduces the reference-gap pathology
the 4-layer move exists to clear.

Layer ordinals read from a KiCad-generated 4-layer file rather than
inferred from the 2-layer ones -- a wrong ordinal is the quiet failure,
where KiCad loads the board and puts copper on a layer nobody intended."
```

---

### Task 6: Ground planes on the inner layers

**Files:**
- Modify: `hardware/gen/shook_router.py` (`render_ground_zone`, ~line 914)
- Test: `tests/test_routing.py`

**Interfaces:**
- Consumes: Task 5's layer names.
- Produces: `render_ground_planes(width, height, net_codes, net="AGND") -> str` emitting two zones. Task 9 calls it in place of `render_ground_zone()`.

The existing function emits **one** `AGND` pour on `B.Cu`, deliberately **unfilled** — its docstring explains that KiCad computes fill polygons on open and that a hand-rolled polygon boolean *"is exactly the kind of thing that silently produces slightly-wrong copper"*. **Keep that decision.** Emit the planes unfilled for the same reason, and keep the docstring's argument for why that is safe: every net including `AGND` is routed with real tracks, so connectivity never depends on the pour.

> **Correction, 2026-12-06 (Task 9 review):** the argument quoted in the previous sentence is false and was false when this plan was written. `AGND` is in `POUR_NETS` and is *not* routed with tracks — its SMD pads get a stub and a via to the planes — so on this board the filled planes **are** `AGND`'s connectivity. Emitting the zones unfilled is still right (for the hand-rolled-polygon reason), but only because `fill_zones.py` fills them before DRC and before any fab output. The commit message quoted below repeats the same false claim; it is left as written because it is history.

- [ ] **Step 1: Write the failing test**

```python
def test_both_inner_layers_carry_a_ground_plane(board):
    """Spec Sec.2.3: In1.Cu references F.Cu and In2.Cu references B.Cu. One plane
    would leave one signal layer without a reference, which is SU-001 -- the finding
    the 4-layer move exists to clear."""
    zones = re.findall(r'\(zone\b.*?\(layers? "([^"]+)"', board, re.S)
    assert "In1.Cu" in zones and "In2.Cu" in zones, zones
```

- [ ] **Step 2: Run it, confirm it fails, mark xfail(strict=True)** with reason "board regenerates in Task 9".

- [ ] **Step 3: Generalise the function**

Rename `render_ground_zone()` to `render_ground_planes()` and emit one zone per inner layer, keeping every fill parameter the existing function sets (`hatch`, `connect_pads` clearance, `min_thickness`, `thermal_gap`, `thermal_bridge_width`) so the planes match the pour the board was verified against. Keep the `EDGE_MARGIN` inset.

Leave the existing single-pour function in place only if something still calls it; otherwise remove it rather than leaving two ways to pour ground.

- [ ] **Step 4: Unit-test the emitted text directly**

The board is not regenerated yet, so test the function's output, not the file:

```python
def test_render_ground_planes_emits_one_zone_per_inner_layer():
    txt = render_ground_planes(96.0, 66.0, {"AGND": 13})
    assert txt.count("(zone") == 2
    assert '"In1.Cu"' in txt and '"In2.Cu"' in txt
    assert '"B.Cu"' not in txt, "B.Cu is a routed signal layer now, not a pour"
```

- [ ] **Step 5: Run the suite and commit**

```bash
git add hardware/gen/shook_router.py tests/test_routing.py
git commit -m "feat(router): ground planes on In1.Cu and In2.Cu, not a pour on B.Cu

Spec Sec.2.3: In1 references F.Cu, In2 references B.Cu. One plane would
leave a signal layer unreferenced, which is SU-001 itself.

Emitted UNFILLED, keeping the original function's reasoning verbatim:
KiCad computes fill polygons on open, and a hand-rolled polygon boolean is
exactly the kind of thing that silently produces slightly-wrong copper.
Safe for the same stated reason -- every net including AGND is routed with
real tracks, so connectivity never depends on the pour."
```

---

### Task 7: Via anti-pads in the clearance model

**Files:**
- Modify: `hardware/gen/shook_router.py` (the clearance/grid model)
- Test: `tests/test_routing.py`

**Interfaces:**
- Consumes: Task 6.
- Produces: a via clearance model that accounts for the plane anti-pad. Task 9 routes with it.

Spec §5.2 lists this as one of the two router changes. On two layers a via passed through nothing; on four it passes through both ground planes, and each plane needs an **anti-pad** — a clearance void around the barrel — or the via shorts to ground.

This is where a wrong number is dangerous in the quiet direction: an anti-pad too small shorts signal vias to the plane, and because the planes are emitted unfilled, **a DRC run on the unfilled board will not see it.** Size it from `VIA_PAD` (0.6 mm) plus `CLEARANCE` (0.15 mm), state the arithmetic in a comment, and write the test against the number rather than the intent.

- [ ] **Step 1: Write the failing test**

```python
def test_a_via_gets_an_antipad_in_both_ground_planes():
    """On four layers a via passes through both planes. Without an anti-pad it
    shorts to ground -- and because the planes are emitted unfilled, DRC on the
    unfilled board cannot see it. The clearance model is the only gate."""
    assert ANTIPAD_D >= VIA_PAD + 2 * CLEARANCE
```

- [ ] **Step 2: Run it, confirm it fails on the missing constant.**

- [ ] **Step 3: Add the anti-pad and wire it into the model**

Define `ANTIPAD_D` with its arithmetic in a comment, and make the grid's via-placement check reserve that diameter on the plane layers.

- [ ] **Step 4: Confirm the router still routes**

The existing `test_a_via_needs_more_room_than_a_track()` and `test_the_router_refuses_a_via_where_only_a_track_fits()` already cover the via clearance model. Run them: `python3 -m pytest tests/test_routing.py -k via -v`. If either changes behaviour, that is a real result — report it rather than adjusting the test to match.

- [ ] **Step 5: Run the suite and commit**

---

### Task 8: 4-layer design rules

**Files:**
- Modify: `hardware/gen/shook_router.py` (`write_design_rules`, ~line 1209)
- Test: `tests/test_routing.py`

`write_design_rules()` writes into `shook.kicad_pro`, **not** the board — its docstring records that a `(rules ...)` block in the `.kicad_pcb` made KiCad refuse the file. Keep that. Its second recorded lesson also still applies: `min_clearance` is a **floor** the rule checker enforces, not the clearance DRC applies between nets — that comes from the **net class**, and both must be set.

- [ ] **Step 1: Write the failing test** asserting the project file declares a 4-layer copper count and that the net class clearance is still `CLEARANCE`.
- [ ] **Step 2: Run it and confirm it fails.**
- [ ] **Step 3: Add the 4-layer process rules**, keeping every existing rule value unless the stackup genuinely changes it, and say in a comment which changed and why.
- [ ] **Step 4: Run the suite and commit.**

---

### Task 9: Regenerate, route, fill, DRC — the single board-touching task

**Files:**
- Regenerate: `hardware/shook/shook.kicad_pcb`, `hardware/shook/routing.md`
- Modify: `tests/test_routing.py`, `tests/test_placement.py` (remove the xfail markers)
- Modify: `tests/test_board_agrees_with_schematic.py` (add the real-board assertion)

**Interfaces:**
- Consumes: Tasks 1–8, all of them.
- Produces: the 4-layer routed board.

**The workflow order is load-bearing and is `route → fill → stitch → fill → drc`.** `docs/CHECKPOINT.md`: skipping either fill *"makes the DRC report structurally incapable of telling a good board from a bad one"*. Commands are in `hardware/README.md`.

**Do not hand-edit the board.** Two traps recorded in `CHECKPOINT.md` bite here: appending copper to a filled board must use net **names**, not codes (a bare code resolves to whatever that number now means, and once silently split an unrelated net); and `inject_copper()` anchors on `(embedded_fonts no)`, of which a pcbnew-re-saved board has 134 rather than 1, and it *strips* existing copper — so it is wrong for any additive pass.

- [ ] **Step 1: Regenerate the board from the netlist.**
- [ ] **Step 2: Route it.** Expect the A* search space to be unchanged from Phase 1 (spec §5.1) — if the unrouted count lands far from zero, **do not assume it is the ceiling.** `CHECKPOINT.md` records two occasions where a plateau at a constant number was read as an algorithmic limit and was a bug both times, and notes the tell: several different configurations landing on suspiciously similar numbers.
- [ ] **Step 3: Fill, stitch, fill** in that order.
- [ ] **Step 4: Run DRC.** Require 0 violations and 0 unconnected.
- [ ] **Step 5: Add the real-board assertion** to `tests/test_board_agrees_with_schematic.py`, reading values and footprints out of the regenerated board and the schematic and asserting `compare(...) == []`.
- [ ] **Step 6: Remove every `xfail` marker** added in Tasks 4, 5 and 6. Because they are `strict=True`, a forgotten one fails the suite.
- [ ] **Step 7: Run the full suite and ERC and DRC**, and commit the board with its routing report.

---

### Task 10: Retire the island stitcher

**Files:**
- Modify: `hardware/gen/stitch_ground_islands.py`
- Modify: `hardware/README.md`, `docs/CHECKPOINT.md`

Spec §5.2: *"Largely obsoleted — solid planes have no islands to stitch."* `stitch_ground_islands.py` exists because a bottom-layer pour cut by tracks fragmented into 8 islands, and a ground via on a 10 mm² island is *"an open circuit that every rendering hides"*.

**Do not delete it on the strength of that sentence.** Run it against the regenerated board first and record what it finds. If it finds zero islands, say so with the number; if it finds any, the planes are not solid and that is a Task 9 defect, not a Task 10 one.

Update `hardware/README.md`'s routing workflow to match whatever is true afterwards — the five-step order exists because of the stitcher, and if the stitcher is a no-op the documented order changes.

- [x] **Done 2026-12-06 (fab-prep Task 1).** Run against the regenerated board, each ground plane
  filled as exactly one polygon (`zone_fill_summary()`; asserted every run by
  `test_each_ground_plane_filled_as_exactly_one_polygon`), so there was nothing to stitch.
  `stitch_ground_islands.py` is deleted (nothing imported it); the routing workflow in
  `hardware/README.md` is four steps. `repair_pour_islands()` stays in the router, gated off.
  *(Ticked 2026-12-07, fab-prep Task 7.)*

---

### Task 11: Fab outputs — deferred since Task 11 Steps 1–2

**Files:**
- Create: `hardware/shook/fab/`

`docs/CHECKPOINT.md` records that Task 11 Steps 1–2 were never started, and that this absence has been load-bearing: it is what made every board-side deferral safe, because no fabrication artifact was ever generated from a board that disagreed with the schematic. **That condition is now satisfied** — Task 9's assertion proves the board and schematic agree.

Step 2's three eyeball checks were already run on 2026-09-12 and all three pass (`CHECKPOINT.md` has the table). **Re-run them against the regenerated board**, because the re-place may have moved things: the ADXL354 over a mounting hole, its pads reaching past the package outline, and the doubler away from the sensor corner.

> **2026-12-06 (NP-F power).** The third check is moot: there is no doubler on the board any more,
> and no switcher of any kind. This task waited for the NP-F power plan
> (`docs/superpowers/plans/2026-12-06-wl-shook-npf-power.md`) and is now unblocked; the board it
> runs against is the NP-F board (88/88 nets, 0 unconnected on the filled board).

- [x] Generate gerbers, drill and position files into `hardware/shook/fab/`. *Done 2026-12-07
  (fab-prep Task 6): `python3 hardware/gen/export_fab.py`, PCBWay's settings, from the
  lower-left place origin, with PCBWay's BOM, centroid and assembly drawing;
  `tests/test_export_fab.py` holds them current.*
- [x] Render top and bottom and re-run the three visual checks. *Done 2026-12-07 (fab-prep
  Task 7), on the final board: `U5` and `H1` concentric at (24.00, 18.00), by design; `U5`'s
  pads 0.70 mm past its 6.00 mm body on every side, by design; the doubler check moot.
  `hardware/shook/fab-look.md` §4.*
- [x] Update `docs/CHECKPOINT.md`: the entry criteria are closed, and `fab/` now exists — which means the safety argument that rested on its absence no longer applies and the board/schematic agreement test is what replaces it. *Done 2026-12-07 (fab-prep Task 7): replaced by
  `tests/test_board_agrees_with_schematic.py` and `tests/test_export_fab.py`'s staleness test.*

---

## Done when

- [ ] The board declares four copper layers, `F.Cu / In1.Cu / In2.Cu / B.Cu`, with ground planes on both inner layers
- [ ] Every one of the 142 netlist components is placed; the count assertion is derived, not written
- [ ] `compare(board, schematic) == []` — no value or footprint disagreement at any designator
- [ ] The four gauge LEDs are contiguous
- [ ] All three spec §4 placement constraints assert and pass, with no `xfail` markers left anywhere
- [ ] DRC: 0 violations, 0 unconnected. ERC: 0 violations
- [ ] `python3 -m pytest -q` green
- [x] `hardware/shook/fab/` exists and its three visual checks are recorded against the **regenerated** board *(2026-12-07, fab-prep Tasks 6–7)*
- [ ] Regeneration is still deterministic — every diff line a UUID or an instance path

## What this plan deliberately does not do

- **It does not re-open the signal chain.** Every value in `docs/interface-note.md` survives untouched; §6 is a regression gate on this work, not a subject of it.
- **It does not chase the EMC score.** Spec §8: the analyzer re-run is *"a measurement of the change, not a target"*, and §7's three rules stay open by design because following them would destroy the float. Re-run it, record the delta, do not tune to it.
- **It does not touch the enclosure.** The light pipes become sourceable once Task 3 lands, but selecting them is enclosure work, not board work.
- **It does not sign `design-review.md` §7.** That signature is a person's.
