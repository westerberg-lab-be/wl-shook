# wl-shook Phase 2 — EMC and Shielding Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give the copper-foil liner a defined single tie point, contain the 80 kHz doubler at its source, and filter RF ingress at the two cable entries and the high-impedance front end — without moving one number in `docs/interface-note.md` and without a second ground reference anywhere.

**Architecture:** Every change in this plan is a **schematic-generator edit**, not a board edit. Part identity and connectivity live in `hardware/gen/gen_shook_*.py` as `sch.place(...)` / `two_pin(...)` calls; the netlist and BOM are exported from the regenerated schematic. The board is deliberately **not** regenerated here — see "Why Phase 2 does not touch the board" below. Each task is a generator edit, a regeneration, a netlist assertion, and a commit.

**Tech Stack:** Python 3.11+, pytest, KiCad 10.0.5 (`kicad-cli`), DigiKey Product Information V4 API, element14 Product Search API, jlcsearch (LCSC).

**Spec:** [`docs/superpowers/specs/2026-08-17-wl-shook-4layer-emc-design.md`](../specs/2026-08-17-wl-shook-4layer-emc-design.md) — §4 is the section this plan implements, §6 is the contract it must not break, §9 risk 3 is the gap it closes. Read it and the [2026-08-13 spec](../specs/2026-08-13-wl-shook-design.md) it amends, especially §7.4.

## Global Constraints

Copied verbatim from the specs. Every task's requirements implicitly include these.

- **Hand-solderable packages only.** "nothing **finer** than" the carve-out in the Global Constraints document; leadless chip-scale (LFCSP) packages are excluded outright (`part-selection.md` §283–289). A substitution that changes package family violates this before it violates anything else. **Every part this plan adds is 0805 or larger.**
- **Nothing faces the animal.** All indicators and controls face the experimenter (`floorplan.md`).
- **Grounding: Floating.** Battery only — no supply drawn from the rig, no mains reference while running (`interface-note.md`). **Phase 2 adds no chassis bond, no earth reference, and no netted mounting holes** (spec §4 preamble).
- **No microcontroller, no firmware, no digital output of any kind.** All-analog signal chain (`README.md`).
- **Nothing has been fabricated, assembled or measured.** Every figure is derived or datasheet-sourced. Do not write any number in a way that implies measurement.
- **These values are a published contract to `wl-sync` and must not move:** full-scale 5.000 V; pedestal 0.250 V; output bandwidth ~10 Hz (10.07 Hz realized); high-pass 2 Hz (2.004 Hz realized); averaging τ 187 ms (165–209 ms part to part); output impedance 100 Ω series with clamp diodes at the connector.
- **These four value sets are not interchangeable:** `R32`=100 k / `R33`=140 k (combiner ratio); `R37`=11.0 k / `R38`=1.0 k (pedestal divider); `R14`–`R19`=169 k with `C15`–`C20`=0.47 µF (2 Hz high-pass, matched across axes); `R9`=1.0 Ω (LP2951 ESR zero).
- **All 94 tests must pass** at the end of every task. `python3 -m pytest -q` from the repo root. (The spec and the Phase 1 plan both say 93; the suite is at **94** as of 2026-09-12, verified by running it. Use the real number.)
- **Regeneration must stay deterministic.** Running the generators twice produces **no content differences** — every diff line is a `(uuid ...)` or an instance `(path "/...")` line, which change on every run by design (`kicad_sch.py` mints a fresh `uuid.uuid4()` per run). This is not byte-identical output and cannot be made so. (Unrelated to `.kicad_mod` **footprints**, which genuinely do regenerate byte-identical — they carry no UUIDs.)
- **The regeneration recipe is load-bearing.** Regenerating the root sheet alone silently orphans every child sheet — `gen_shook.py` mints a new root UUID each run and the children embed it. **Always regenerate all four children after the root**, and always `git checkout -- hardware/shook/shook.kicad_pro` afterwards (every generator truncates it).

## Why Phase 2 does not touch the board

Spec §10 gives the sequencing reason — "Phase 2 adds components, which changes the netlist and the BOM, and Phase 3 routes whatever the netlist finally says." This plan makes that concrete and binding:

**Do not run `gen_shook_pcb.py`, `shook_router.py`, `fill_zones.py` or `stitch_ground_islands.py` in any task of this plan.** The committed board is fully routed (82/82 nets, DRC-clean) and regenerating it discards that routing. Phase 3 regenerates and re-routes it wholesale for the 4-layer stackup, and it will pick up every part this plan adds from the netlist automatically, exactly as it picks up values from `sch.values[ref]`.

The consequence, stated so nobody discovers it by surprise: **between the end of this plan and the end of Phase 3, `hardware/shook/shook.kicad_pcb` does not contain the parts the schematic says exist.** That is intended, it is the same deferral §5.3 already applies to the value desync, and it is safe for exactly the same reason — `hardware/shook/fab/` does not exist, so no fabrication artifact has ever been generated from either. Task 8 records both facts as Phase 3 entry criteria so the gap closes deliberately rather than silently.

Items in spec §4 that are placement constraints rather than connectivity — the shield pad's co-location with the BNC shell bond (§4.1) and the `PUMP_P`/`PUMP_N` loop area (§4.2) — are written into `floorplan.md` by Task 8 as constraints Phase 3 must honour, with the tests that enforce them named there.

## File Structure

| File | Responsibility | Change |
|---|---|---|
| `hardware/gen/gen_shook_detector.py` | Detector sheet. Output stage at line 1020 (`r_series`, `D5`, `J3`); sheet net list at line 486 | Modify |
| `hardware/gen/gen_shook_power.py` | Power sheet. Doubler at line 576–604; `C4`/`C5` at 603–604; USB-C `J2` at `X_J2, Y_J2`; headroom annotation at line 868 | Modify |
| `hardware/gen/gen_shook_frontend.py` | Front-end sheet. `_place_axis_filter()` at line 444; axis calls at 595–597; sheet net list at line 151 | Modify |
| `hardware/gen/gen_shook_pcb.py` | **Comment only** (line 134–139). Its stated premise is what Task 1 invalidates. Do not run this generator | Modify |
| `enclosure/gen_enclosure.py` | Gains `LINER_KEEPOUT_R_MM` — the liner keep-out radius at each bolt boss | Modify |
| `enclosure/README.md` | "The copper-foil liner is not optional trim" section gains the keep-out | Modify |
| `tests/test_netlist.py` | Netlist contract assertions for every net this plan adds | Modify |
| `tests/test_enclosure.py` | Asserts the liner keep-out clears the boss | Modify |
| `hardware/procurement-check.md` | One row per part added, with the same evidence columns Phase 1 established | Modify |
| `hardware/shook/shook-bom.csv` | Regenerated output, not hand-edited | Regenerate |
| `hardware/shook/floorplan.md` | Phase 3 placement constraints | Modify |

**Reference — the two helpers every part edit uses.**

`sch.place()` (`hardware/gen/kicad_sch.py:418`):

```python
def place(
    self,
    libname: str,
    symname: str,
    ref: str,
    value: str,
    x: float,
    y: float,
    unit: int = 1,
    footprint: str = "",
    extra_props: dict[str, str] | None = None,
) -> dict[str, Pin]:
```

`two_pin()` (a local copy in each sheet generator, e.g. `gen_shook_frontend.py:242`) places a 2-pin part between two labeled nets and returns its ref. Note its behaviour: **a `Device:R` placed through it gets `Tolerance: "1%"` automatically**; a `Device:C` does not, so capacitor tolerance must be passed explicitly via `extra_props`.

```python
def two_pin(sch, libname, symname, ref_prefix, value, x, y, net1, net2, footprint="", extra_props=None):
```

**Do not hard-code new reference designators.** `sch.next_ref(prefix)` assigns them in placement order; hard-coding one desynchronises the sheet. Every test in this plan therefore asserts on **nets and values**, never on a specific `R60`/`C38`. For orientation only, the current highest refs are `C37`, `D10`, `J3`, `JP2`, `Q2`, `R59`, `RV1`, `SW2`, `TP1`, `U12`.

**Regeneration and export commands** used at the end of every task:

```bash
python3 hardware/gen/gen_shook.py
for s in power frontend detector indicators; do python3 hardware/gen/gen_shook_$s.py; done
kicad-cli sch export netlist --format kicadsexpr \
    -o hardware/shook/shook.net hardware/shook/shook.kicad_sch
git checkout -- hardware/shook/shook.kicad_pro   # every generator truncates it
kicad-cli sch export bom \
  --fields "Reference,Value,Tolerance,Footprint,MPN,Manufacturer,QUANTITY" \
  --labels "Reference,Value,Tolerance,Footprint,MPN,Manufacturer,Qty" \
  --group-by Value \
  -o hardware/shook/shook-bom.csv hardware/shook/shook.kicad_sch
```

The bare `kicad-cli sch export bom` form is defective — no Tolerance column, and `Qty` silently empty because the real field name is `QUANTITY`, not `Qty` (`hardware/README.md:318-331`). Use the form above.

---

### Task 1: The shield bond pad, and the keep-out that makes it safe

**Files:**
- Modify: `hardware/gen/gen_shook_detector.py` (output stage, near the `J3` placement at line 1037)
- Modify: `hardware/gen/gen_shook_pcb.py:134-139` (comment only — its premise, not its code)
- Modify: `enclosure/gen_enclosure.py` (new constant, near `BUSHING_D_MM` at line 243)
- Modify: `enclosure/README.md` ("The copper-foil liner is not optional trim", line ~1300)
- Test: `tests/test_netlist.py`, `tests/test_enclosure.py`

**Interfaces:**
- Consumes: nothing from earlier tasks; this is first.
- Produces: net `AGND` gains one additional pad — the shield tie point. Constant `LINER_KEEPOUT_R_MM: float` in `enclosure/gen_enclosure.py`, consumed by Task 8's floorplan note.

**Why this task also changes an enclosure file and a comment.** Spec §4.1 asks for a pad. Reading §7.4, `enclosure/README.md` and `gen_shook_pcb.py` together turns up a premise that the pad invalidates, and it is worth stating in full because nothing in the repository currently records it:

> `gen_shook_pcb.py:134-139` justifies leaving all four mounting holes unnetted with: *"the enclosure is 3D-printed resin (non-conductive) … **there is nothing conductive for a grounded mounting hole to bond to**, and bonding one to AGND would reintroduce exactly the ground path this design is floating to avoid."*
>
> `enclosure/README.md` specifies the liner as *"Copper foil tape lining the inside of both the base and the lid, **covering every interior face**."*
>
> The four bolt bosses are interior faces. Each one carries a brass bushing bonded into it, and spec §7.2 states the load path as *"chair → bolt → bonded bushing → a few mm of resin in compression → PCB → sensor."* So a liner applied to the letter of its own instruction puts `AGND`-referenced copper in contact with the one part of the enclosure that is deliberately bolted to the chair.

The unnetted mounting hole is still correct — it protects the *pad*. Nothing protects the *foil*. This is the same shape as the defect `lessons-for-future-projects.md` §0 names: a correct check with a narrow scope reads exactly like a broad one. The fix is a named keep-out radius at each boss, in the generator rather than in prose, so it is a source artifact that a test can hold.

- [ ] **Step 1: Write the failing netlist test**

Add to `tests/test_netlist.py`, after `test_charger_interlock_net_exists()`:

```python
def test_shield_bond_pad_exists_and_is_the_only_one():
    # Spec Sec.4.1: the copper-foil liner gets ONE defined tie point, co-located with
    # the BNC shell bond. Two tie points recreate the loop inside the box that the
    # single-point bond exists to prevent (spec Sec.7.4, Sec.2.2).
    pads = parse_netlist(NETLIST)
    tie_points = [ref for ref, m in pads.items()
                  if ref.startswith("TP") and "AGND" in m.values()]
    assert len(tie_points) == 1, (
        f"expected exactly one AGND shield tie point, found {tie_points}. "
        "A second one is a ground loop, not a redundancy."
    )
```

- [ ] **Step 2: Run it to verify it fails**

Run: `python3 -m pytest tests/test_netlist.py::test_shield_bond_pad_exists_and_is_the_only_one -v`
Expected: FAIL — `expected exactly one AGND shield tie point, found []`. (`TP1` is the `ACC_TEMP` test point and is not on `AGND`, so it must not be counted; if this assertion passes before the pad is added, the filter is wrong and must be fixed before proceeding.)

- [ ] **Step 3: Place the pad in the detector generator**

In `gen_shook_detector.py`, immediately after the `J3` placement block (after the `sch.label("AGND", ex, ey)` line at ~1045):

```python
    # SHIELD BOND PAD (spec Sec.4.1, promoting Sec.7.4 from prose to a board feature).
    # The copper-foil liner's ONE soldered tab lands here. Placed in this generator,
    # beside J3, because Sec.4.1 requires it co-located with the BNC shell bond: the
    # BNC shell is already the other conductor tied to AGND, and a tie point anywhere
    # else makes the liner a SECOND ground reference instead of an extension of the
    # first. Phase 3 honours the co-location at placement (floorplan.md).
    tp_ref = sch.next_ref("TP")
    tp_pins = sch.place(
        "Connector", "TestPoint", tp_ref, "SHIELD tie (foil liner)",
        x + 3 * SAT_DX, y_upper + SAT_DY,
        footprint="TestPoint:TestPoint_Pad_D2.5mm",
    )
    sx, sy = pin_pos(x + 3 * SAT_DX, y_upper + SAT_DY, tp_pins["1"])
    sch.label("AGND", sx, sy)
```

- [ ] **Step 4: Regenerate and run the test**

```bash
python3 hardware/gen/gen_shook.py
for s in power frontend detector indicators; do python3 hardware/gen/gen_shook_$s.py; done
kicad-cli sch export netlist --format kicadsexpr \
    -o hardware/shook/shook.net hardware/shook/shook.kicad_sch
git checkout -- hardware/shook/shook.kicad_pro
python3 -m pytest tests/test_netlist.py -v
```
Expected: PASS, and every other test in the file still passing.

- [ ] **Step 5: Write the failing enclosure keep-out test**

Add to `tests/test_enclosure.py`:

```python
def test_liner_keepout_clears_the_bolt_boss():
    # The copper-foil liner is tied to AGND (spec Sec.4.1). Each bolt boss carries a
    # brass bushing that is bolted to the chair (spec Sec.7.2's load path). Foil
    # touching a bushing bonds AGND to the chair and destroys the float -- the exact
    # ground path gen_shook_pcb.py:134-139 leaves the mounting holes unnetted to avoid.
    # That comment's premise ("nothing conductive for a grounded hole to bond to")
    # holds only while the shell is bare. This keep-out is what keeps it true.
    from enclosure.gen_enclosure import BOSS_D_MM, LINER_KEEPOUT_R_MM
    assert LINER_KEEPOUT_R_MM > BOSS_D_MM / 2, (
        "the liner keep-out must be larger than the boss it clears, or the foil "
        "can still reach the bushing"
    )
```

- [ ] **Step 6: Run it to verify it fails**

Run: `python3 -m pytest tests/test_enclosure.py::test_liner_keepout_clears_the_bolt_boss -v`
Expected: FAIL with `ImportError: cannot import name 'LINER_KEEPOUT_R_MM'`.

- [ ] **Step 7: Add the constant**

In `enclosure/gen_enclosure.py`, directly below `BUSHING_D_MM = 4.2`:

```python
#: Radius, millimetres, of the annulus around each bolt boss that the copper-foil
#: liner must NOT cover. The liner is tied to AGND at one point (spec Sec.4.1); the
#: bushing inside each boss is bolted to the chair (spec Sec.7.2). Foil bridging the
#: two bonds AGND to the chair and destroys the float, which is the same failure
#: gen_shook_pcb.py:134-139 leaves the mounting holes unnetted to prevent -- that
#: comment reasons about the PAD and is silent about the FOIL, and its premise
#: ("the enclosure is 3D-printed resin (non-conductive)") stops being true the
#: moment the liner exists. BOSS_D_MM/2 + 2.0mm: clears the boss with a margin a
#: person applying foil tape by hand can actually hold to.
LINER_KEEPOUT_R_MM = BOSS_D_MM / 2 + 2.0
```

- [ ] **Step 8: Run the test to verify it passes**

Run: `python3 -m pytest tests/test_enclosure.py -v`
Expected: PASS, whole file still green.

- [ ] **Step 9: Correct the two prose sources whose premise moved**

In `enclosure/README.md`, in "The copper-foil liner is not optional trim", change the first bullet and add a fourth:

```markdown
- **Copper foil tape lining the inside of both the base and the lid**, covering every
  interior face **except a `LINER_KEEPOUT_R_MM` annulus around each of the four bolt
  bosses** (see the next bullet).
```

```markdown
- **Keep the foil off the bolt bosses.** Each boss carries a brass bushing that the
  chair bolt threads into, so the bushing is electrically part of the chair (spec §7.2's
  load path: chair → bolt → bonded bushing → resin → PCB → sensor). The liner is tied to
  `AGND`. Foil bridging the two bonds `AGND` to the chair, which destroys the float and
  creates precisely the loop the single-point bond exists to prevent — a worse version of
  the second-tie-point failure above, because the second point is the rig. The keep-out
  radius is `LINER_KEEPOUT_R_MM` in `gen_enclosure.py`, a source constant rather than a
  number in this paragraph, so a test can hold it.
```

In `hardware/gen/gen_shook_pcb.py:134-139`, replace the comment body (leave `MOUNTING_HOLE_FP` itself alone):

```python
MOUNTING_HOLE_FP = ("MountingHole", "MountingHole_2.2mm_M2")  # no pad/net -- this
# design is deliberately floating (single AGND pour, no chassis bond -- spec Sec.5.3,
# floorplan.md), and bonding a mounting hole to AGND would reintroduce exactly the
# ground path it floats to avoid.
#
# CORRECTED 2026-09-12 (Phase 2 Task 1). This comment used to add "the enclosure is
# 3D-printed resin (non-conductive) -- there is nothing conductive for a grounded
# mounting hole to bond to". That was true of a BARE shell and is FALSE once spec
# Sec.4.1's copper-foil liner exists: the interior is then conductive and held at
# AGND, and each boss carries a chair-bolted brass bushing (spec Sec.7.2). The
# CONCLUSION is unchanged and now matters more, but it rests on the float, not on the
# shell's material. The foil, which this comment never reasoned about, is kept off the
# bosses by LINER_KEEPOUT_R_MM in enclosure/gen_enclosure.py.
```

- [ ] **Step 10: Run the full suite**

Run: `python3 -m pytest -q`
Expected: 96 passed (94 + the two added here).

- [ ] **Step 11: Commit**

```bash
git add hardware/gen/gen_shook_detector.py hardware/gen/gen_shook_pcb.py \
        enclosure/gen_enclosure.py enclosure/README.md \
        tests/test_netlist.py tests/test_enclosure.py \
        hardware/shook/shook.kicad_sch hardware/shook/sheets
git commit -m "feat(emc): the foil liner gets one tie point, and a keep-out at the bosses

Spec Sec.4.1 promotes Sec.7.4's copper-foil liner from an aftermarket
instruction to a board feature: one defined AGND pad beside J3, co-located
with the BNC shell bond so no loop forms inside the box.

Adding it invalidates a premise nothing had revisited. gen_shook_pcb.py
justified the unnetted mounting holes with \"the enclosure is 3D-printed
resin (non-conductive) -- there is nothing conductive for a grounded
mounting hole to bond to\". The liner makes the interior conductive and
holds it at AGND, and enclosure/README.md told an installer to cover
\"every interior face\" -- including the four bosses whose brass bushings
are bolted to the chair. The unnetted hole protects the pad; nothing
protected the foil.

LINER_KEEPOUT_R_MM is the fix, as a generator constant rather than a
sentence, so tests/test_enclosure.py can hold it."
```

---

### Task 2: `C4`/`C5` — the reservoir that is not 47 µF

**Files:**
- Modify: `hardware/gen/gen_shook_power.py:603-604`
- Test: `tests/test_bom.py`

**Interfaces:**
- Consumes: nothing from Task 1.
- Produces: `C4`/`C5` carry a voltage rating in `extra_props`, which Task 3's filter analysis assumes is real.

Spec §3.6, carried into Phase 2 as a prerequisite: *"47 µF/1206 is X5R at 6.3–16 V, `C5` sits on `VDBL_RAW` at roughly 8.4 V, and a 16 V X5R 1206 at 8.4 V typically loses 50–70% of its capacitance."* §4.2 states the consequence plainly — *"a 47 µF reservoir behaving as 15–25 µF raises pump ripple directly."* Task 3 filters what is left after this; filtering a reservoir that is silently a third of its marked value is measuring the wrong thing.

The fix is package and rating, not value: **1210 / 25 V**, which keeps the 47 µF marking honest at 8.4 V bias. `Capacitor_SMD:C_1210_3225Metric` is hand-solderable and one size up from the current 1206.

- [ ] **Step 1: Write the failing test**

Add to `tests/test_bom.py`:

```python
def test_doubler_reservoir_caps_carry_a_voltage_rating():
    # Spec Sec.3.6: a 16V X5R 1206 at VDBL_RAW's ~8.4V loses 50-70% of its marked
    # capacitance. A 47uF part that behaves as 15-25uF is not a reservoir, and
    # Sec.4.2's LC filter is sized against the real one. The rating is what makes
    # the marked value mean something, so it must be on the BOM, not in a comment.
    placed = {p["ref"]: p for p in parse_placed_parts()}
    for ref in ("C4", "C5"):
        assert ref in placed, f"{ref} vanished from the schematic"
        part = placed[ref]
        assert part["voltage"], (
            f"{ref} sits on VDBL_RAW at ~8.4V and carries no voltage rating"
        )
        assert "1210" in part["footprint"], (
            f"{ref} must be 1210/25V per spec Sec.3.6, not {part['footprint']}"
        )
```

**`parse_placed_parts()` cannot see this property yet, and that is Step 1b.** It returns a
*list of dicts* — keys `ref`, `value`, `footprint`, `mpn`, `manufacturer`, `sheet`
(`tests/test_bom.py:69-87`) — and it extracts exactly those six. Any `extra_props` key the
generators emit is invisible to it, so an assertion about `Voltage` or `DCR_max` written
against today's parser passes or fails for the wrong reason. Extend the parser first.

- [ ] **Step 1b: Teach `parse_placed_parts()` the properties this plan adds**

In `tests/test_bom.py`, inside `parse_placed_parts()`, extend the `seen[ref]` dict — leave
the existing six keys exactly as they are, since other tests index them:

```python
            seen[ref] = {
                "ref": ref,
                "value": prop("Value"),
                "footprint": prop("Footprint"),
                "mpn": prop("MPN"),
                "manufacturer": prop("Manufacturer"),
                "sheet": f.name,
                # Phase 2. Parts whose correctness lives in a property that is not
                # their value: the doubler reservoir's bias rating (spec Sec.3.6) and
                # the two series elements chosen on DC resistance (Sec.4.2, Sec.4.3).
                # Absent on every part that does not declare them, which is why every
                # assertion below tests the parts it names rather than sweeping.
                "voltage": prop("Voltage"),
                "dcr_max": prop("DCR_max"),
                "dielectric": prop("Dielectric"),
            }
```

- [ ] **Step 2: Run it to verify it fails**

Run: `python3 -m pytest tests/test_bom.py::test_doubler_reservoir_caps_carry_a_voltage_rating -v`
Expected: FAIL — `voltage` is empty and footprint is `C_1206_3216Metric`. (If it fails with
`KeyError: 'voltage'` instead, Step 1b was skipped.)

- [ ] **Step 3: Change the footprint constant and the two placements**

In `gen_shook_power.py`, near the other footprint constants:

```python
#: Doubler reservoir/pump caps. 1210/25V, NOT 1206/16V: spec Sec.3.6 -- a 16V X5R
#: 1206 at VDBL_RAW's ~8.4V bias loses 50-70% of its marked capacitance, so the 47uF
#: reservoir Sec.4.2's LC filter is sized against would really be 15-25uF. Derated
#: on the bias curve, not on the marking. One package size up, still hand-solderable.
FOOTPRINT_C_BULK_HV = "Capacitor_SMD:C_1210_3225Metric"
```

Then at lines 603–604:

```python
    c_pump = two_pin(sch, "Device", "C", "C", "47uF", X_U_DBL - SAT_DX, Y_U_DBL, "PUMP_P", "PUMP_N",
                     footprint=FOOTPRINT_C_BULK_HV,
                     extra_props={"Voltage": "25V", "Tolerance": "20%", "Dielectric": "X5R"})
    c_out = two_pin(sch, "Device", "C", "C", "47uF", X_U_DBL, Y_U_DBL + SAT_DY, "VDBL_RAW", "AGND",
                    footprint=FOOTPRINT_C_BULK_HV,
                    extra_props={"Voltage": "25V", "Tolerance": "20%", "Dielectric": "X5R"})
```

- [ ] **Step 4: Regenerate and run the test**

```bash
python3 hardware/gen/gen_shook.py
for s in power frontend detector indicators; do python3 hardware/gen/gen_shook_$s.py; done
kicad-cli sch export netlist --format kicadsexpr \
    -o hardware/shook/shook.net hardware/shook/shook.kicad_sch
git checkout -- hardware/shook/shook.kicad_pro
python3 -m pytest tests/test_bom.py -v
```
Expected: PASS.

- [ ] **Step 5: Run the full suite**

Run: `python3 -m pytest -q`
Expected: 97 passed.

- [ ] **Step 6: Commit**

```bash
git add hardware/gen/gen_shook_power.py tests/test_bom.py \
        hardware/shook/shook.kicad_sch hardware/shook/sheets
git commit -m "fix(power): C4/C5 were a 47uF marking on a 15-25uF reservoir

Spec Sec.3.6, open since procurement-check.md finding 3. A 16V X5R 1206
at VDBL_RAW's ~8.4V bias loses 50-70% of its capacitance, so the doubler
reservoir was never 47uF in circuit. 1210/25V keeps the marking honest.

Sec.4.2 makes this a prerequisite rather than a nicety: the LC filter in
the next task is sized against this reservoir, and a reservoir that is
silently a third of its value raises the pump ripple the filter exists
to remove."
```

---

### Task 3: The `VDBL_RAW` LC filter — spec §4.2's "values TBD by analysis"

**Files:**
- Modify: `hardware/gen/gen_shook_power.py` (doubler block ~576–630, headroom annotation ~868)
- Test: `tests/test_netlist.py`

**Interfaces:**
- Consumes: Task 2's real 47 µF reservoir.
- Produces: new net **`VDBL_FILT`** — the filtered doubler rail. `U3` (LP2951) pin 8 moves from `VDBL_RAW` to `VDBL_FILT`. `VDBL_RAW` keeps its name and stays the node at the LM2660's `V+` pin and `D1`'s cathode, so no existing assertion on `VDBL_RAW` breaks.

**The analysis spec §9 risk 3 says is missing.** Every number below is derived from datasheet values already in this repository. None is a measurement.

*Why the foil liner does not cover this, and the LC is not belt-and-braces.* Two independent reasons, both derived, neither measured:

1. **The shield surrounds the emitter and the victim together.** The doubler and the high-impedance front end are both inside the box. A liner acts on coupling between the box and the rig — in both directions, which is what §7.4 wants — and does nothing whatsoever about `U2` coupling into the front end six centimetres away on the same board. Only source-side containment and loop area reach that path.
2. **Copper foil at 80 kHz is an electric-field shield, not a magnetic one.** Skin depth in copper is `δ = √(ρ / π f µ)`; at 80 kHz with `ρ` = 1.68 × 10⁻⁸ Ω·m that is **0.231 mm**. Foil tape is 0.035–0.07 mm, i.e. **0.15–0.30 skin depths**, giving absorption loss `A = 8.686 · (t/δ)` of only **1.3–2.6 dB**. Reflection loss makes it an excellent barrier to E-fields — which is exactly what §4.4's 169 kΩ node needs, and why the liner is the right fix for §7.4's *second* clause — and a poor one against a low-frequency magnetic near field. The pump loop is a magnetic near-field source. **Loop area and source filtering are the only real controls on it**, which is why §4.2 names both and why the loop-area constraint is carried to Phase 3 in Task 8 rather than dropped.

*Topology.* `LM2660 V+` → `VDBL_RAW` (with `C5`, 47 µF, the pump's own reservoir — it must stay at the pin) → **L** → `VDBL_FILT` (with **C**, the filter's shunt) → `U3` pin 8. The reservoir is the source, not the filter's capacitor; the filter is L against the new C.

*Values:* **L = 100 µH, C = 10 µF.**

| Quantity | Derivation | Value |
|---|---|---|
| Corner | `1 / (2π√(LC))` = `1 / (2π√(100 µH × 10 µF))` | **5.03 kHz** |
| 80 kHz above corner | `80 kHz / 5.03 kHz` | **15.9×** |
| Ideal 2nd-order attenuation at 80 kHz | `40 × log₁₀(15.9)` | **≈ 48 dB** |
| Characteristic impedance `Z₀` | `√(L/C)` = `√(100 µH / 10 µF)` | **3.16 Ω** |

*Stability (Middlebrook).* An LC filter feeding a regulator can oscillate when the filter's output impedance approaches the regulator's negative input resistance. At the budget's worst case — 10 mA on a 5.90 V `VDBL_RAW` — that negative resistance is `V/I = 5.90 V / 10 mA` = **590 Ω**, against `Z₀` = 3.16 Ω. Two and a half decades of margin; the criterion is satisfied without a damping network.

*Headroom — the constraint that sets the inductor's DCR.* `gen_shook_power.py:868` closes the `+5V5` budget on paper, and inserting a series element into `VDBL_RAW` spends from it:

```
worst case VBAT = 3.0 V, 10 mA total load
doubler sag   V(VDBL_RAW) = 2 × 3.0 V − 10 mA × 10 Ω = 5.90 V
LDO worst-case-high target                            = 5.609 V
headroom                                              =  291 mV
LP2951 dropout, R·I-interpolated worst case @10 mA     =  117 mV
margin before this task                                =  174 mV
```

So **the inductor's DCR must satisfy `10 mA × DCR ≪ 174 mV`**. Specify **DCR ≤ 2.0 Ω**, which costs 20 mV and leaves **154 mV**. A DCR of 17.4 Ω would close the budget to zero; this is not a free insertion and the requirement must reach the BOM, which is why Task 7 selects the part against DCR and not against inductance alone.

- [ ] **Step 1: Write the failing test**

Add to `tests/test_netlist.py`:

```python
def test_doubler_output_is_filtered_before_it_reaches_the_ldo():
    # Spec Sec.4.2: the LM2660 is the only switcher in the box and the printed shell
    # is no Faraday cage (Sec.7.4). An LC on its output is containment at the source,
    # which the foil liner cannot provide -- a shield around BOTH the emitter and the
    # victim does nothing for the coupling between them.
    pads = parse_netlist(NETLIST)
    values = parse_component_values(SHOOK_SCH)
    present = nets()
    assert "VDBL_FILT" in present, "the filtered doubler rail must exist as its own net"

    ref, henries = _part_between(pads, values, "VDBL_RAW", "VDBL_FILT", "L")
    assert henries == pytest.approx(100e-6, rel=0.01), f"{ref} must be 100uH, got {henries}"

    shunt_refs = _refs_on_net(pads, "VDBL_FILT", "C")
    assert shunt_refs, "VDBL_FILT needs a shunt capacitor or the L is a series resistor"

    # The reservoir stays at the pump's own pin -- it is the filter's SOURCE, not its
    # shunt, and moving it behind the inductor would starve the LM2660.
    assert _refs_on_net(pads, "VDBL_RAW", "C"), "C5 must stay on VDBL_RAW"
```

- [ ] **Step 1b: Teach `_si_value()` to read henries**

`_si_value()` (`tests/test_netlist.py:548`) strips a trailing `F`, `R` or `Ohm` and nothing
else, so `"100uH"` fails its `re.fullmatch` and it raises `unparseable component value
'100uH'`. That strictness is deliberate — its docstring says a silently-zero value would
make every assertion pass vacuously — so extend it rather than working around it:

```python
    s = text.strip().removesuffix("F").removesuffix("H").removesuffix("R").removesuffix("Ohm").strip()
```

`H` must come before `R` and `Ohm` in the chain for the same reason `F` already does: these
are sequential `removesuffix` calls, not alternatives.

Then add the new unit to `test_si_value_parser_rejects_what_it_cannot_read()` — it is the
test that proves this parser still refuses what it cannot read, so a new accepted format
belongs in it:

```python
    assert _si_value("100uH") == pytest.approx(100e-6)
    assert _si_value("10nF") == pytest.approx(10e-9)
    with pytest.raises(AssertionError):
        _si_value("600R@100MHz")   # the ferrite's value is not a scalar and must not parse
```

That last line is the point of the exercise: the Task 4 ferrite is marked `600R@100MHz`,
which this parser must keep rejecting. Nothing asserts a numeric value for it — the tests
reach it through `_refs_on_net()` instead.

- [ ] **Step 2: Run it to verify it fails**

Run: `python3 -m pytest tests/test_netlist.py::test_doubler_output_is_filtered_before_it_reaches_the_ldo -v`
Expected: FAIL — `VDBL_FILT` is not in the netlist. (If it fails with `unparseable component
value '100uH'` instead, Step 1b was skipped.)

- [ ] **Step 3: Add `VDBL_FILT` to the sheet's net list and place the filter**

In `gen_shook_power.py`, add `"VDBL_FILT"` to the sheet net list at line 157. Then, after the `c_out` placement:

```python
    # DOUBLER CONTAINMENT (spec Sec.4.2). L-C between the pump's reservoir and the
    # LDO input. Corner 1/(2*pi*sqrt(100uH*10uF)) = 5.03kHz, so the 80kHz carrier
    # (fOSC typ, FC tied high) sits 15.9x above it -- about 48dB of ideal 2nd-order
    # attenuation. Z0 = sqrt(L/C) = 3.16ohm against the LDO's negative input
    # resistance V/I = 5.90V/10mA = 590ohm at the headroom budget's own worst case,
    # so Middlebrook is satisfied by two and a half decades and no damping network
    # is needed.
    #
    # DCR IS A BUDGET ITEM, NOT A DETAIL. This inductor sits in series with a rail
    # whose headroom is closed on paper at 174mV (see the +5V5 HEADROOM BUDGET
    # annotation below, which this task re-derived). At 10mA, DCR <= 2.0ohm costs
    # 20mV and leaves 154mV; DCR = 17.4ohm would close the budget to zero. The BOM
    # carries the limit so a substitution cannot quietly spend it.
    l_dbl = two_pin(sch, "Device", "L", "L", "100uH", X_U_DBL + SAT_DX, Y_U_DBL + SAT_DY,
                    "VDBL_RAW", "VDBL_FILT", footprint=FOOTPRINT_L,
                    extra_props={"DCR_max": "2.0ohm", "Tolerance": "20%"})
    c_dbl = two_pin(sch, "Device", "C", "C", "10uF", X_U_DBL + 2 * SAT_DX, Y_U_DBL + SAT_DY,
                    "VDBL_FILT", "AGND", footprint=FOOTPRINT_C_BULK_HV,
                    extra_props={"Voltage": "25V", "Tolerance": "20%", "Dielectric": "X7R"})
```

Add the footprint constant beside the others:

```python
#: Filter inductor, 1210. Hand-solderable, and large enough to carry a 100uH part
#: with the DCR the headroom budget allows (spec Sec.4.2; see the doubler block).
FOOTPRINT_L = "Inductor_SMD:L_1210_3225Metric"
```

- [ ] **Step 4: Move the LDO input to the filtered rail**

At line 628, change `U3`'s pin 8 mapping from `"VDBL_RAW"` to `"VDBL_FILT"`:

```python
        "8": "VDBL_FILT",  # IN -- behind the Sec.4.2 LC, not on the raw pump output
```

- [ ] **Step 5: Re-derive the headroom annotation so it describes the circuit that now exists**

The annotation at `gen_shook_power.py:868` still reads as though nothing sits between the doubler and the LDO. Insert after the existing dropout line:

```python
        "PHASE 2 (Sec.4.2) inserts a 100uH LC between VDBL_RAW and the LDO input",
        "(VDBL_FILT). Its DCR is specified <= 2.0ohm, costing 10mA*2.0ohm = 20mV of",
        "the 174mV margin above and leaving 154mV. This line exists because the",
        "budget was closed on paper BEFORE the filter existed: a series element in a",
        "closed budget is a change to the budget, not an addition beside it.",
```

- [ ] **Step 6: Regenerate and run the test**

```bash
python3 hardware/gen/gen_shook.py
for s in power frontend detector indicators; do python3 hardware/gen/gen_shook_$s.py; done
kicad-cli sch export netlist --format kicadsexpr \
    -o hardware/shook/shook.net hardware/shook/shook.kicad_sch
git checkout -- hardware/shook/shook.kicad_pro
python3 -m pytest tests/test_netlist.py -v
```
Expected: PASS. If `test_every_contract_net_exists()` now fails, add `VDBL_FILT` to `CONTRACT_NETS` — it is a contract net by the same standard as `VDBL_RAW`.

- [ ] **Step 7: Run the full suite**

Run: `python3 -m pytest -q`
Expected: 98 passed.

- [ ] **Step 8: Commit**

```bash
git add hardware/gen/gen_shook_power.py tests/test_netlist.py \
        hardware/shook/shook.kicad_sch hardware/shook/sheets
git commit -m "feat(emc): contain the doubler at its source, not just inside the shield

Spec Sec.4.2 left the values 'TBD by analysis' and Sec.9 risk 3 names the
gap. 100uH + 10uF puts the corner at 5.03kHz, 15.9x below the 80kHz
carrier -- about 48dB of ideal second-order attenuation.

The foil liner cannot do this job. It surrounds the emitter and the victim
together, so it acts on coupling between the box and the rig, not on
coupling from the pump to the front end inside the box. Only source-side
containment and loop area reach that.

DCR is the constraint that sizes the part: the +5V5 headroom budget was
closed on paper at 174mV before any series element existed, so the
annotation is re-derived here rather than left describing the old circuit."
```

---

### Task 4: `J3` output — the ferrite and the shunt spec §4.3 specifies

**Files:**
- Modify: `hardware/gen/gen_shook_detector.py:1020-1045`
- Test: `tests/test_netlist.py`

**Interfaces:**
- Consumes: Task 1's `TP` pad sits in this same output block; do not disturb it.
- Produces: new net **`OUT_PROT`** between the 100 Ω series resistor and the ferrite. **`SHOOK_OUT` keeps its identity as the net at `J3` pin 1** — it is a contract net and the name must not move.

*Order, and why it is this order.* From the buffer outward:

```
BUF_OUT ──[R 100Ω]── OUT_PROT ──[FB]── SHOOK_OUT ──► J3 pin 1
                                          │
                                          ├── D5 (BAT54S clamp, existing)
                                          └── C 1 nF ── AGND
```

The clamp and the shunt stay at the connector, which is where `interface-note.md` puts the clamps and where an ingress filter has to be. The 100 Ω stays between the op-amp and everything capacitive, which is what keeps the buffer stable into the new 1 nF — a series resistor isolating a capacitive load is the standard provision and it is already present, so no compensation changes.

*Values.* 1 nF, per spec §4.3's own worked figure: `f = 1/(2π · 100 Ω · 1 nF)` ≈ **1.59 MHz**, five decades above the 10 Hz output bandwidth.

*The contract constraint on the ferrite.* `interface-note.md` publishes **output impedance = 100 Ω series**. A ferrite in that path adds its DC resistance to the published number. Require **DCR ≤ 0.5 Ω**: the 100 Ω resistor is itself 1% (±1 Ω), so a 0.5 Ω addition stays inside the tolerance band the contract already carries. State it on the BOM; do not leave it to a substitution.

- [ ] **Step 1: Write the failing test**

Add to `tests/test_netlist.py`:

```python
def test_output_has_rf_ingress_filtering_at_the_connector():
    # Spec Sec.4.3. The BNC is the one cable that leaves the box, so it is the one
    # path for rig RF to arrive. Sec.6's contract fixes output impedance at 100ohm
    # series with clamps at the connector, so the filter must sit OUTSIDE the 100ohm
    # and the clamps must stay at J3.
    pads = parse_netlist(NETLIST)
    values = parse_component_values(SHOOK_SCH)
    present = nets()
    assert "OUT_PROT" in present, "the node between the 100ohm and the ferrite must exist"

    _ref, ohms = _part_between(pads, values, "BUF_OUT", "OUT_PROT", "R")
    assert ohms == pytest.approx(100.0, rel=0.01), (
        "the published 100ohm output impedance must stay between the buffer and "
        "everything capacitive -- it is also what keeps the buffer stable into the shunt"
    )

    shunt = _refs_on_net(pads, "SHOOK_OUT", "C")
    assert shunt, "SHOOK_OUT needs a shunt capacitor at the connector"

    # D5's clamp stays at the connector, not behind the ferrite.
    assert "D5" in _refs_on_net(pads, "SHOOK_OUT", "D"), "D5 must stay on SHOOK_OUT"
```

- [ ] **Step 2: Run it to verify it fails**

Run: `python3 -m pytest tests/test_netlist.py::test_output_has_rf_ingress_filtering_at_the_connector -v`
Expected: FAIL — `OUT_PROT` is not in the netlist.

- [ ] **Step 3: Add `OUT_PROT` to the sheet net list and rewire the output stage**

Add `"OUT_PROT"` to the detector sheet's net list at line 486. Then change line 1020 and insert the two new parts after it:

```python
    r_series = two_pin(sch, "Device", "R", "R", "100", x + SAT_DX, y_upper, "BUF_OUT", "OUT_PROT", footprint=FOOTPRINT_R)

    # RF INGRESS AT THE OUTPUT (spec Sec.4.3). The ferrite and the 1nF sit OUTSIDE
    # the 100ohm, so the published output impedance (interface-note.md: "100 ohm
    # series, with clamp diodes to the rails at the connector") is unchanged and the
    # buffer still sees a resistor between itself and every capacitance -- which is
    # what keeps it stable into the new shunt without touching compensation.
    #
    # 1nF against the existing 100ohm puts the corner at
    #     f = 1 / (2*pi * 100ohm * 1nF) = 1.59MHz
    # five decades above the ~10Hz output bandwidth: invisible to the signal,
    # effective against RF arriving on the cable. The shunt returns to AGND, which
    # is floating, so it creates no path to the rig.
    #
    # The ferrite's DCR lands on the published 100ohm. <= 0.5ohm keeps it inside the
    # +-1ohm the resistor's own 1% tolerance already carries.
    fb_out = two_pin(sch, "Device", "FerriteBead", "FB", "600R@100MHz",
                     x + SAT_DX, y_upper + SAT_DY, "OUT_PROT", "SHOOK_OUT",
                     footprint=FOOTPRINT_FB, extra_props={"DCR_max": "0.5ohm"})
    c_out_rf = two_pin(sch, "Device", "C", "C", "1nF",
                       x + 2 * SAT_DX, y_upper + SAT_DY, "SHOOK_OUT", "AGND",
                       footprint=FOOTPRINT_C_SMALL, extra_props={"Voltage": "50V", "Tolerance": "5%",
                                                                 "Dielectric": "C0G"})
```

Add the footprint constant beside the others in this file:

```python
#: Ferrite bead, 0805 -- hand-solderable, and the common size for a signal-line bead.
FOOTPRINT_FB = "Inductor_SMD:L_0805_2012Metric"
```

**C0G is not optional here.** This capacitor sits directly on the analog output. An X7R's voltage coefficient and piezoelectric behaviour both land in the signal path of a device whose entire purpose is measuring vibration — a class-II dielectric on the output of an accelerometer is a microphone. C0G at 1 nF is a standard, cheap part.

- [ ] **Step 4: Regenerate and run the test**

```bash
python3 hardware/gen/gen_shook.py
for s in power frontend detector indicators; do python3 hardware/gen/gen_shook_$s.py; done
kicad-cli sch export netlist --format kicadsexpr \
    -o hardware/shook/shook.net hardware/shook/shook.kicad_sch
git checkout -- hardware/shook/shook.kicad_pro
python3 -m pytest tests/test_netlist.py -v
```
Expected: PASS, including `test_output_chain_is_filtered_before_it_leaves()` — `SHOOK_OUT` still exists and is still the net at `J3`.

- [ ] **Step 5: Run the full suite**

Run: `python3 -m pytest -q`
Expected: 99 passed.

- [ ] **Step 6: Commit**

```bash
git add hardware/gen/gen_shook_detector.py tests/test_netlist.py \
        hardware/shook/shook.kicad_sch hardware/shook/sheets
git commit -m "feat(emc): filter RF ingress at the BNC without moving the contract

Spec Sec.4.3. A ferrite and a 1nF shunt at the connector, both OUTSIDE the
100ohm series element so interface-note.md's published output impedance is
unchanged and the buffer still sees a resistor between itself and every
capacitance.

1nF against 100ohm gives 1.59MHz, five decades above the ~10Hz output
bandwidth. The ferrite's DCR is specified <= 0.5ohm so it stays inside the
+-1ohm the 100ohm resistor's own 1% tolerance already carries -- a ferrite
chosen on impedance alone would put the published number out of spec.

The shunt is C0G. A class-II dielectric on the analog output of a
vibration instrument is a microphone."
```

---

### Task 5: Front-end susceptibility — the clause §7.4 left unaddressed

**Files:**
- Modify: `hardware/gen/gen_shook_frontend.py:444-465` (`_place_axis_filter`), line 151 (net list)
- Test: `tests/test_netlist.py`

**Interfaces:**
- Consumes: nothing from Tasks 1–4.
- Produces: three new nets **`ACC_X_F`, `ACC_Y_F`, `ACC_Z_F`** between the series resistor and the Sallen-Key input. `ACC_X`/`ACC_Y`/`ACC_Z` keep their identity as the nets at `U5` pins 12/13/14 — they are contract nets.

Spec §4.4: *"§7.4's second clause — 'the high-impedance analog front end is opened to the rig's own fields' — is unaddressed in the current design. The 169 kΩ / 0.47 µF high-pass network is high-impedance by construction. Add series R plus small C at the exposed op-amp inputs, sized to sit decades above 2 Hz."*

*Values.* **R = 1.00 kΩ (E96, 1%), C = 10 nF C0G**, per axis.

| Check | Derivation | Result |
|---|---|---|
| Filter corner | `1 / (2π · 1.00 kΩ · 10 nF)` | **15.92 kHz** |
| Above the 2.004 Hz high-pass | `15 915 / 2.004` | **7 942×** — "decades above 2 Hz" satisfied |
| Above the ADXL354's own 1.5 kHz response | `15 915 / 1 500` | **10.6×** — outside the sensor's band, so it removes nothing the sensor can report |
| Perturbation of the 2 Hz corner | `1.00 kΩ / 169 kΩ` | **0.59%** — inside the 1% the filter resistors already carry, so the 2.004 Hz corner and `Q` = 0.5 are unchanged |

That last row is the one that matters for §6: the added resistor is smaller than the tolerance of the resistor it sits beside, so it cannot move a published number.

**Matching applies to these parts too.** `gen_shook_frontend.py` already requires `C15`–`C20` matched across axes because a per-axis mismatch is a channel *gain* error, not a timing one. The same argument applies verbatim to these three RC pairs: order all three resistors and all three capacitors as one line each.

- [ ] **Step 1: Write the failing test**

Add to `tests/test_netlist.py`:

```python
@pytest.mark.parametrize("axis", ["X", "Y", "Z"])
def test_axis_input_has_an_rf_filter_that_does_not_touch_the_band(axis):
    # Spec Sec.4.4 / Sec.7.4's second clause: the 169k/0.47uF high-pass is
    # high-impedance by construction, so the rig's fields reach it. Series R plus a
    # small shunt C, sized decades above 2 Hz AND above the ADXL354's own 1.5kHz
    # response, so it removes nothing the sensor can actually report.
    pads = parse_netlist(NETLIST)
    values = parse_component_values(SHOOK_SCH)
    raw, filt = f"ACC_{axis}", f"ACC_{axis}_F"
    assert filt in nets(), f"{filt} must exist"

    _ref, ohms = _part_between(pads, values, raw, filt, "R")
    assert ohms == pytest.approx(1000.0, rel=0.01), f"{raw} series R must be 1.00k"
    # 1.00k against the 169k filter resistor is 0.59% -- inside the 1% those
    # resistors already carry, so the 2.004 Hz corner cannot move.
    assert ohms / 169_000 < 0.01

    assert _refs_on_net(pads, filt, "C"), f"{filt} needs a shunt capacitor"


def test_axis_input_filters_are_matched_across_all_three_axes():
    # A per-axis mismatch here is a channel GAIN error, not a timing one -- the same
    # reason gen_shook_frontend.py already requires C15-C20 matched.
    pads = parse_netlist(NETLIST)
    values = parse_component_values(SHOOK_SCH)
    series = [_part_between(pads, values, f"ACC_{a}", f"ACC_{a}_F", "R")[1]
              for a in ("X", "Y", "Z")]
    assert len(set(series)) == 1, f"axis series resistors must match, got {series}"
```

- [ ] **Step 2: Run them to verify they fail**

Run: `python3 -m pytest tests/test_netlist.py -k axis_input -v`
Expected: FAIL on all four — `ACC_X_F` is not in the netlist.

- [ ] **Step 3: Add the nets and place the filter inside `_place_axis_filter`**

Add `"ACC_X_F"`, `"ACC_Y_F"`, `"ACC_Z_F"` to the sheet net list at line 151. Then, at the top of `_place_axis_filter()`, before `c1` is placed at line 462, insert:

```python
    # FRONT-END RF SUSCEPTIBILITY (spec Sec.4.4, closing Sec.7.4's second clause:
    # "the high-impedance analog front end is opened to the rig's own fields").
    # 1.00k + 10nF puts the corner at 1/(2*pi*1k*10nF) = 15.92kHz. That is 7942x
    # above this filter's own 2.004Hz corner and 10.6x above the ADXL354's 1.5kHz
    # response, so it sits outside the band the sensor can report in either
    # direction -- it removes nothing real and admits nothing above it.
    #
    # It cannot move the published 2 Hz corner: 1.00k / 169k = 0.59%, smaller than
    # the 1% tolerance the 169k resistors already carry. Sec.6 is a gate on this.
    #
    # MATCHED ACROSS AXES for the same reason C15-C20 are: a per-axis mismatch is a
    # channel gain error, not a timing one. Order all three R and all three C as one
    # line each, from one reel.
    filt_net = f"{in_net}_F"
    r_in = two_pin(sch, "Device", "R", "R", "1.00k", x - 2 * SAT_DX, y - SAT_DY,
                   in_net, filt_net, footprint=FOOTPRINT_R)
    c_in = two_pin(sch, "Device", "C", "C", "10nF", x - 2 * SAT_DX, y,
                   filt_net, "AGND", footprint=FOOTPRINT_C_SMALL,
                   extra_props={"Voltage": "50V", "Tolerance": "5%", "Dielectric": "C0G"})
```

Then change line 462 so the Sallen-Key's first capacitor is driven from the filtered node instead of the raw one:

```python
    c1 = two_pin(sch, "Device", "C", "C", "0.47uF", x - SAT_DX, y - SAT_DY, filt_net, fa, footprint=FOOTPRINT_C_FILM, extra_props=FILM_DIELECTRIC)
```

C0G again, and for the same reason as Task 4: a class-II dielectric at the input of an accelerometer's front end is a vibration sensor in its own right.

- [ ] **Step 4: Regenerate and run the tests**

```bash
python3 hardware/gen/gen_shook.py
for s in power frontend detector indicators; do python3 hardware/gen/gen_shook_$s.py; done
kicad-cli sch export netlist --format kicadsexpr \
    -o hardware/shook/shook.net hardware/shook/shook.kicad_sch
git checkout -- hardware/shook/shook.kicad_pro
python3 -m pytest tests/test_netlist.py -v
```
Expected: PASS.

- [ ] **Step 5: Repair `test_axis_chains_are_disjoint_and_complete()` if it breaks — and read it before you touch it**

`_walk_axis_chain()` traces each axis from the ADXL354 pin through to `HP_*`. This task inserts two parts into that path, so the walk may stop at the new resistor or report the axes as incomplete.

**This test is the one that catches two axes silently sharing a source and a third never being measured.** Repair it by teaching the walk to traverse the new series element; **do not** relax what it asserts, and do not delete it. `test_axis_chain_duplication_is_caught()` exists to prove the walk still detects a duplicated chain — run it and confirm it still fails a deliberately duplicated netlist before accepting any edit to the walker.

- [ ] **Step 6: Run the full suite**

Run: `python3 -m pytest -q`
Expected: 103 passed (99 + 3 parametrized + 1 matching test).

- [ ] **Step 7: Commit**

```bash
git add hardware/gen/gen_shook_frontend.py tests/test_netlist.py \
        hardware/shook/shook.kicad_sch hardware/shook/sheets
git commit -m "feat(emc): close Sec.7.4's second clause at the front end

The 169k/0.47uF high-pass is high-impedance by construction, so the rig's
fields reach it and nothing in the design said otherwise. 1.00k + 10nF per
axis puts the corner at 15.92kHz -- 7942x above the 2.004Hz high-pass and
10.6x above the ADXL354's own 1.5kHz response, so it sits outside the band
the sensor can report in either direction.

It cannot move the published corner: 1.00k is 0.59% of 169k, smaller than
the tolerance those resistors already carry.

Matched across axes for the reason C15-C20 are -- a per-axis mismatch here
is a channel gain error, not a timing one."
```

---

### Task 6: `J2` USB-C — CM choke and TVS

**Files:**
- Modify: `hardware/gen/gen_shook_power.py` (the `J2` / `X_J2, Y_J2` block, line ~217)
- Test: `tests/test_netlist.py`

**Interfaces:**
- Consumes: nothing from Tasks 1–5.
- Produces: new net **`VBUS_F`** — the filtered `VBUS`, feeding `Q1`'s source. `VBUS` keeps its identity as the net at `J2`'s VBUS pins.

Spec §4.5: *"Conventional CM choke plus TVS, referenced to `AGND`. This is safe here specifically because §5.3's interlock makes charging-while-measuring physically impossible — the device is not measuring when this connector is energized."*

**What this does not do, stated up front so nobody records it as closed:** §5.4's residual — plugging the cable in bonds ground through the VBUS return whether or not current flows — is **unchanged and remains an accepted, documented risk**. Nothing in this task touches it. Do not write a commit message or a document line implying otherwise.

- [ ] **Step 1: Write the failing test**

Add to `tests/test_netlist.py`:

```python
def test_usb_input_is_filtered_and_clamped():
    # Spec Sec.4.5. Safe here only because Sec.5.3's interlock makes
    # charging-while-measuring physically impossible -- this filtering does NOT close
    # Sec.5.4's residual (the cable bonds ground through the VBUS return whether or
    # not current flows), which stays open and accepted.
    pads = parse_netlist(NETLIST)
    present = nets()
    assert "VBUS_F" in present, "the filtered VBUS rail must exist as its own net"
    assert _refs_on_net(pads, "VBUS", "D") or _refs_on_net(pads, "VBUS_F", "D"), (
        "VBUS needs a TVS clamp"
    )
    assert _refs_on_net(pads, "VBUS_F", "L") or _refs_on_net(pads, "VBUS", "L"), (
        "VBUS needs a common-mode choke"
    )
```

- [ ] **Step 2: Run it to verify it fails**

Run: `python3 -m pytest tests/test_netlist.py::test_usb_input_is_filtered_and_clamped -v`
Expected: FAIL — `VBUS_F` is not in the netlist.

- [ ] **Step 3: Read `U1`'s absolute-maximum input voltage before choosing the TVS**

Open the BQ21040 datasheet (`U1`, `BQ21040DBVR`, Texas Instruments) and read the Absolute Maximum Ratings table for the `IN` pin. Write the figure and its source — document number and revision, as `gen_shook_power.py` already does for SLVS582L Rev L — into `TVS_CLAMP_MAX_V` in Step 4.

**Do not guess this number and do not carry one over from another part.** The TVS has to satisfy both ends of a window: stand off above the USB-C 5 V rail's own tolerance so it does not conduct in normal charging, and clamp below `U1`'s absolute maximum so it protects anything. A part chosen on one end is decoration. If the datasheet is not to hand this step blocks the task; it does not get an assumed value.

- [ ] **Step 4: Add the nets and place the parts**

Add `"VBUS_F"` to the sheet net list at line 157. The symbols and footprints below are verified present in KiCad 10.0.5's own libraries — a 4-pin coupled inductor against a 4-pad common-mode footprint, and a 2-pin TVS:

```python
#: USB-line common-mode choke, 2-line. Device:L_Coupled is 4 pins against this
#: footprint's 4 pads. NOTE the library spelling: "L_CommonMode_", not
#: "L_CommonModeChoke_" -- both prefixes exist in Inductor_SMD and only the
#: WE-SL5 parts use the longer one.
FOOTPRINT_CMC = "Inductor_SMD:L_CommonMode_Wuerth_WE-SL2"
#: TVS, SMA -- larger than the signal diodes on purpose; this one takes the surge.
#: The symbol is Device:D_TVS. There is no D_TVS in the Diode library.
FOOTPRINT_TVS = "Diode_SMD:D_SMA"

#: TVS standoff and clamp window. STANDOFF must sit above the USB-C rail's own
#: tolerance so the part never conducts while charging; CLAMP_MAX must sit below
#: U1's (BQ21040DBVR) absolute-maximum IN voltage, read from its datasheet in
#: Step 3 -- fill both in with the document and revision they came from, the way
#: the +5V5 headroom annotation cites SLVS582L Rev L. A part chosen on one end of
#: this window only looks like protection.
TVS_STANDOFF_V = None   # >= 5.5V (USB-C VBUS + tolerance); set from Step 3
TVS_CLAMP_MAX_V = None  # < U1 V(abs max) on IN; set from Step 3, with the citation
```

```python
    # USB-C INPUT FILTERING (spec Sec.4.5). Safe here specifically because Sec.5.3's
    # interlock makes charging-while-measuring physically impossible -- the device is
    # not measuring when this connector is energized.
    #
    # This does NOT close Sec.5.4's residual: plugging the cable in bonds ground
    # through the VBUS return whether or not current flows. That stays open and
    # accepted. Do not let a later reader mistake this block for the fix.
    assert TVS_STANDOFF_V and TVS_CLAMP_MAX_V, "Step 3 was skipped -- see FOOTPRINT_TVS"
    cmc = sch.place(
        "Device", "L_Coupled", sch.next_ref("L"), "CM choke (USB)",
        X_J2 + SAT_DX, Y_J2, footprint=FOOTPRINT_CMC,
    )
    # pins 1/2 = line in/out, 3/4 = return in/out -- confirm against the symbol's own
    # pin numbering before wiring; L_Coupled's dot convention decides which pair is
    # which, and a CM choke wired as two series inductors filters differential noise
    # instead of common-mode and is worse than no part at all.
    d_tvs = two_pin(sch, "Device", "D_TVS", "D", f"TVS {TVS_STANDOFF_V}V",
                    X_J2 + 2 * SAT_DX, Y_J2, "VBUS", "AGND",
                    footprint=FOOTPRINT_TVS)
```

Then route `Q1`'s source from `VBUS_F` rather than `VBUS`, leaving the `SW_CHG_INH` pull-up referenced where it already is — **`Q1`'s gate is referenced to its own source, not to `AGND`** (`gen_shook_power.py:296`), so moving the source net without moving the pull-up's reference inverts the interlock: the charger would be enabled exactly when the power switch says it must not be. Re-read that block before wiring, and confirm afterwards that `test_charger_interlock_net_exists()` still passes.

- [ ] **Step 5: Regenerate and run the tests**

```bash
python3 hardware/gen/gen_shook.py
for s in power frontend detector indicators; do python3 hardware/gen/gen_shook_$s.py; done
kicad-cli sch export netlist --format kicadsexpr \
    -o hardware/shook/shook.net hardware/shook/shook.kicad_sch
git checkout -- hardware/shook/shook.kicad_pro
python3 -m pytest tests/test_netlist.py -v
```
Expected: PASS, `test_charger_interlock_net_exists()` included.

- [ ] **Step 6: Run the full suite**

Run: `python3 -m pytest -q`
Expected: 104 passed.

- [ ] **Step 7: Commit**

```bash
git add hardware/gen/gen_shook_power.py tests/test_netlist.py \
        hardware/shook/shook.kicad_sch hardware/shook/sheets
git commit -m "feat(emc): CM choke and TVS at the USB-C input

Spec Sec.4.5. Safe here specifically because Sec.5.3's interlock makes
charging-while-measuring physically impossible -- the device is not
measuring when this connector is energized.

The TVS window is taken from U1's own absolute-maximum table, not from a
generic 5V part: it must clamp below the charger's maximum and stand off
above the USB rail's tolerance, and a part chosen on one end of that
window is decoration.

This does NOT close Sec.5.4's residual. Plugging the cable in still bonds
ground through the VBUS return whether or not current flows. That stays
open and accepted, exactly as written."
```

---

### Task 7: MPNs, the BOM, and the procurement record

**Files:**
- Modify: `hardware/gen/gen_shook_power.py`, `gen_shook_detector.py`, `gen_shook_frontend.py` (add `MPN`/`Manufacturer` to the parts added in Tasks 1–6)
- Modify: `hardware/procurement-check.md`
- Regenerate: `hardware/shook/shook-bom.csv`
- Test: `tests/test_bom.py`

**Interfaces:**
- Consumes: every part placed by Tasks 1–6.
- Produces: a BOM in which every non-passive added by this plan names a verified orderable MPN, and `procurement-check.md` rows carrying the evidence.

Phase 1 established the standard and `tests/test_bom.py` already enforces it — every non-passive carries an MPN, and no value names a through-hole part on an SMD footprint. This task extends that to the new parts. It exists as its own task because part *selection* is where Phase 1 found four of its five defects, and because three of this plan's parts are chosen on a parameter that is not their headline value:

| Part | Chosen on | Not on |
|---|---|---|
| `VDBL_RAW` inductor (Task 3) | **DCR ≤ 2.0 Ω** at 100 µH | inductance alone |
| `J3` ferrite (Task 4) | **DCR ≤ 0.5 Ω** | impedance at 100 MHz alone |
| `VBUS` TVS (Task 6) | standoff above the USB rail **and** clamp below `U1` V(abs max) | "5 V TVS" |

A substitution made on the headline value alone breaks the headroom budget, the published output impedance, or the charger — silently, in all three cases.

- [ ] **Step 1: Verify each new part against a distributor and a datasheet**

For every part added in Tasks 1–6, use the `kicad-happy:digikey` skill (or `mouser` / `element14` / `lcsc`) to find an orderable part, then **open its datasheet and read the parameter in the table above** — not the search-result summary field. Record stock, price, lead time and lifecycle, the same columns Phase 1 closed.

Follow `CLAUDE.md`'s rule here: read the passage you are relying on. Phase 1 found `D6`–`D9` naming a Kingbright part that does not exist and `D1` naming a rejected part with fresh stock and price attached to it — both survived a check that looked authoritative.

- [ ] **Step 2: Write the failing test**

Add to `tests/test_bom.py`:

```python
def test_parts_chosen_on_a_hidden_parameter_carry_it_to_the_bom():
    # Three Phase 2 parts are selected on a parameter that is not their headline
    # value. A substitution on the headline alone breaks, respectively, the +5V5
    # headroom budget, interface-note.md's published 100ohm output impedance, and
    # the charger. The limit therefore has to be ON the BOM, not in a comment.
    constrained = [p for p in parse_placed_parts()
                   if p["ref"].rstrip("0123456789") in ("L", "FB")
                   and "CommonMode" not in p["footprint"]]
    assert len(constrained) >= 2, (
        f"expected the Sec.4.2 inductor and the Sec.4.3 ferrite, found {constrained}"
    )
    for part in constrained:
        assert part["dcr_max"], (
            f"{part['ref']} is chosen on DCR, not on its headline value -- the limit "
            "must reach the BOM or a substitution will spend a closed budget silently"
        )
```

- [ ] **Step 3: Run it to verify it fails, then add the MPNs**

Run: `python3 -m pytest tests/test_bom.py::test_parts_chosen_on_a_hidden_parameter_carry_it_to_the_bom -v`
Expected: FAIL if any `DCR_max` is missing. Then add `"MPN"` and `"Manufacturer"` to each new part's `extra_props`, alongside the `DCR_max` / `Voltage` / `Dielectric` keys already there.

- [ ] **Step 4: Regenerate the schematic and re-export the BOM**

```bash
python3 hardware/gen/gen_shook.py
for s in power frontend detector indicators; do python3 hardware/gen/gen_shook_$s.py; done
kicad-cli sch export netlist --format kicadsexpr \
    -o hardware/shook/shook.net hardware/shook/shook.kicad_sch
git checkout -- hardware/shook/shook.kicad_pro
kicad-cli sch export bom \
  --fields "Reference,Value,Tolerance,Footprint,MPN,Manufacturer,QUANTITY" \
  --labels "Reference,Value,Tolerance,Footprint,MPN,Manufacturer,Qty" \
  --group-by Value \
  -o hardware/shook/shook-bom.csv hardware/shook/shook.kicad_sch
```

- [ ] **Step 5: Add the `procurement-check.md` rows**

One row per added part, in the existing table format, carrying the evidence and — per Phase 1's own lesson — **what the check did not look at**.

- [ ] **Step 6: Run the full suite**

Run: `python3 -m pytest -q`
Expected: 105 passed.

- [ ] **Step 7: Commit**

```bash
git add hardware/gen/gen_shook_*.py hardware/procurement-check.md \
        hardware/shook/shook-bom.csv tests/test_bom.py \
        hardware/shook/shook.kicad_sch hardware/shook/sheets
git commit -m "feat(bom): every Phase 2 part names a verified orderable MPN

Extends Phase 1's standard to the parts Sec.4 adds. Three of them are
chosen on a parameter that is not their headline value -- the doubler
inductor on DCR, the output ferrite on DCR, the TVS on a window bounded by
U1's own absolute maximum -- so those limits are carried as BOM fields and
asserted, not left in comments where a substitution would not meet them."
```

---

### Task 8: Record what Phase 3 must not rediscover

**Files:**
- Modify: `hardware/shook/floorplan.md`
- Modify: `docs/CHECKPOINT.md`
- Test: none — this task produces documents, and the things it records are asserted by tests written in Phase 3

**Interfaces:**
- Consumes: every net and constraint from Tasks 1–7.
- Produces: the Phase 3 entry-criteria list.

Spec §4 contains two requirements that are placement, not connectivity, and one that this plan creates. None can be tested until Phase 3 regenerates the board, so all three are recorded now with the test that will hold them named.

- [ ] **Step 1: Add the placement constraints to `floorplan.md`**

```markdown
## Phase 3 placement constraints (added 2026-09-12, Phase 2 Task 8)

These are requirements of the 2026-08-17 spec §4 that live in placement rather than
connectivity. Phase 2 could not implement them — it does not regenerate the board —
so they are recorded here as constraints the Phase 3 re-place must honour, each with
the assertion that should be written alongside it.

| Constraint | Source | Test to write in Phase 3 |
|---|---|---|
| The shield-bond pad is placed adjacent to `J3`'s shell bond — one tie point, co-located | spec §4.1 | assert the pad's distance to `J3` is under a stated limit |
| `PUMP_P`/`PUMP_N` enclose minimum loop area; the pump cap sits hard against `U2` | spec §4.2 | assert the pump capacitor's centre is within a stated radius of `U2` |
| The §4.2 LC sits between `U2` and `U3`, not routed across the board and back | spec §4.2 | assert `L`, its shunt `C` and `U3` are mutually within a stated radius |

**Why the loop-area one cannot be delegated to the router.** `shook_router.py` minimizes a
cost function over its own grid; it has no term for radiated emission, and a route that is
cheap by `VIA_COST` can enclose a large loop. This is a placement constraint, enforced by
placement, and a clean DRC will not report its violation — the same class of gap as the
three checks `docs/CHECKPOINT.md` already lists under "Traps".
```

- [ ] **Step 2: Add the Phase 3 entry criteria to `docs/CHECKPOINT.md`**

Replace the "Do this next" section's opening — it currently sends a fresh session to generate fab outputs, which predates the 4-layer spec by one day and would produce artifacts for a board Phase 3 re-routes. Record instead:

```markdown
## Do this next

**Phase 2 is complete; Phase 3 is the 4-layer board.** Read
`docs/superpowers/specs/2026-08-17-wl-shook-4layer-emc-design.md` §5 and the Phase 2 plan's
"Why Phase 2 does not touch the board".

**Task 11 Steps 1–2 (fab outputs) is superseded, not skipped.** Step 2's three eyeball checks
were run on 2026-09-12 and all three pass — two of them numerically rather than by eye:

| Check | Result |
|---|---|
| ADXL354 sits over a mounting hole | `U5` and `H1` are both at (24.00, 18.00) — concentric, not merely near |
| Pads extend past the package outline | pad envelope ±3.70 mm against a 6.00 mm body (±3.00) — **0.70 mm** of toe on every side, and `gen_wl_shook_footprints.py` asserts that figure |
| Doubler not near the sensor corner | `U2` at (70.80, 62.30), **64.44 mm** from `U5` — diagonally opposite |

Gerbers were deliberately **not** generated. `hardware/shook/fab/` still does not exist, and
that is now load-bearing: it is what makes both deferrals below safe.

**Phase 3 entry criteria — three things must close before any fab output is generated:**

1. **The board does not contain the Phase 2 parts.** The schematic and BOM do; the `.kicad_pcb`
   does not, because Phase 2 is schematic-only by design. Phase 3's regeneration picks them up
   from the netlist.
2. **The schematic/PCB value desync** — 15 references, enumerated in spec §5.3. Same deferral,
   same reason.
3. **No test covers either.** `tests/test_bom.py`'s `parse_placed_parts()` reads only
   `.kicad_sch`, so nothing can see a `.kicad_pcb` that disagrees with the schematic. Phase 3
   must add that test, and it is the reason both items above went unnoticed rather than a
   detail of them.
```

- [ ] **Step 3: Update the checkpoint's State table**

The table says 90 tests; the suite is at 105 after this plan. It also says "BOM locked — 56 lines"; Phase 2 adds lines. Correct both against the real output of `python3 -m pytest -q` and `wc -l hardware/shook/shook-bom.csv` rather than by arithmetic on this document.

- [ ] **Step 4: Run the full suite one last time**

Run: `python3 -m pytest -q`
Expected: 105 passed.

- [ ] **Step 5: Commit**

```bash
git add hardware/shook/floorplan.md docs/CHECKPOINT.md
git commit -m "docs: record what Phase 3 must not rediscover

Three of spec Sec.4's requirements are placement, not connectivity, and
Phase 2 does not regenerate the board -- so they are recorded in
floorplan.md with the assertions Phase 3 should write, rather than left to
be re-derived from the spec.

The checkpoint's 'do this next' predated the 4-layer spec by one day and
sent a fresh session to generate gerbers for a board Phase 3 re-routes.
Task 11 Step 2's three eyeball checks are run and recorded instead; two of
them close numerically rather than by eye.

Both board-side deferrals are safe for the same reason and it is now
written down: hardware/shook/fab/ does not exist, and no test can see a
.kicad_pcb that disagrees with the schematic -- which is why neither was
noticed rather than a detail of either."
```

---

## Done when

- [ ] Every spec §4 item is implemented: §4.1 shield pad, §4.2 LC + `C4`/`C5`, §4.3 ferrite + shunt, §4.4 front-end RC ×3, §4.5 CM choke + TVS
- [ ] `python3 -m pytest -q` reports **105 passed**
- [ ] Regenerating twice produces no content differences — every diff line a UUID or an instance path
- [ ] `shook-bom.csv` re-exported with the full field list; every non-passive added here names a verified orderable MPN
- [ ] Every value in `docs/interface-note.md` is unchanged, and `test_netlist.py` proves it
- [ ] `hardware/shook/shook.kicad_pcb` is **untouched** — `git diff --stat` shows no change to it across the whole plan
- [ ] `hardware/shook/fab/` still does not exist
- [ ] Spec §9 risk 3 ("the ferrite, the `VDBL_RAW` LC, and the front-end networks are not yet sized") is closed, with each figure derived in a comment beside the part

## What this plan deliberately does not do

- **It does not regenerate, re-place or re-route the board.** Phase 3 does that, for the reason spec §10 gives. Doing it here means routing twice.
- **It does not close spec §5.4's residual.** Plugging in the USB-C cable still bonds ground through the VBUS return. Task 6 filters that connector; it does not isolate it, and no document produced by this plan may imply otherwise.
- **It does not fix the 15-reference value desync.** §5.3's deferral ruling is unchanged; Task 8 records it as a Phase 3 entry criterion.
- **It does not measure anything.** Every figure here is derived or datasheet-sourced. Whether the shield and the doubler containment achieve anything at the rig is unknown until someone puts a probe near the box, and spec §9 risk 4 says so.
- **It does not sign `design-review.md` §7.** That signature is a person's, and this plan adds to what it would cover.
- **It does not resolve design-review row 1** (the CK `JS202011CQN` throw pairing). Still open, still deferred to Task 14 check 8.

## As-built deviations (added 2026-09-12, Phase 2 Task 8)

This plan is a record of what was planned. Execution proved five of its own instructions wrong;
none were rewritten in place, so this section records where and why the built result differs.

- **Task 3 Step 1's test snippet, and this document's own "Reference — the two helpers" block,
  read component values with `parse_component_values(SHOOK_SCH)`.** `.kicad_sch` is not
  exported-netlist syntax, so that call returns `{}` and every assertion built on it would pass
  or fail vacuously. Execution used `parse_component_values(NETLIST)` in Tasks 3, 4 and 5 instead,
  matching the file's nine pre-existing call sites.
- **Task 3 Step 6 instructs adding the new net `VDBL_FILT` to `CONTRACT_NETS` if its existence
  test fails.** `CONTRACT_NETS` documents only nets *other sheets* re-emit; `VDBL_FILT` never
  leaves the power sheet, so execution correctly left it out, and `assert len(CONTRACT_NETS) ==
  8` stayed true. The same held for three more sheet-local nets this plan later added — `OUT_PROT`
  (Task 4), `ACC_X_F`/`ACC_Y_F`/`ACC_Z_F` (Task 5) and `VBUS_F` (Task 6) — none of which this
  document ever claims are contract nets either; none of the four went into any `CONTRACT_NETS`
  list.
- **The "Regeneration and export commands" block and Task 7 Step 4's BOM export command omit
  `Voltage`/`Dielectric` from `--fields` and group by `Value` alone.** Run verbatim, it merges
  parts with different ratings that happen to share a `Value` string (e.g. `C6`, 1210/25V/X7R)
  into one row with a blank or wrong rating cell — silently discarding exactly the ratings Task 2
  and Task 4 exist to put on the BOM. Task 7's fix round added `Voltage,Dielectric` to
  `--fields`/`--labels` and changed `--group-by` to `Value,Footprint`.
- **Task 3 Step 3 defines `FOOTPRINT_L = "Inductor_SMD:L_1210_3225Metric"`** for the doubler
  filter inductor, with a comment calling it "large enough to carry a 100µH part with the DCR the
  headroom budget allows." That string is the small 3.2×2.5mm chip-inductor "1210" case, not a
  power-inductor case — no 100µH part in it meets the ≤2.0 Ω DCR ceiling (best case found, 1.85Ω,
  still over budget). Task 7 corrected the constant to `Inductor_SMD:L_Bourns_SRR1210A`
  (12×12×10mm) and selected `SRR1210A-101M` (0.135Ω) against it.
- **This document's own Global Constraints name `R14`–`R19`=169 kΩ with `C15`–`C20`=0.47 µF** as
  one of four non-interchangeable value sets. Task 5's own work — three new per-axis RC pairs
  inserted into the same run — renumbered that exact bank, non-contiguously, to
  `R15,R16,R18,R19,R21,R22`/`C17,C18,C20,C21,C23,C24`. The plan's reference to its own frozen set
  went stale during the task that used it, not from any later task.
- **"Done when" and Steps at lines 1119/1217 expect `105 passed`; the suite finishes at 107.**
  Two more tests than the plan predicted, both from fix rounds inside tasks it scoped rather than
  from any scope expansion: this plan counted the tests it named, and two of the named additions
  landed as parametrized or split cases. Nothing was removed. The correct gate is **107 passed**.

### Added by the final whole-branch review, 2026-09-12

Five further plan defects, found after all eight tasks had passed their own reviews. Each was
implemented faithfully; the instruction was wrong.

- **Task 5's RFI-filter table derives the front-end corner as `1/(2π · 1.00 kΩ · 10 nF)` =
  15.92 kHz.** That omits the ADXL354's own on-chip **32 kΩ** series output resistance, which its
  datasheet names as the resistor an external capacitor is meant to work against (Theory of
  Operation, "Analog Output"). The realized corner as built was `1/(2π · 33.0 kΩ · 10 nF)` =
  **482 Hz** — below the sensor's 1.5 kHz anti-alias cutoff, and below the **≥1 kHz input
  bandwidth `part-selection.md` §3.1 makes mandatory** and the LTC1966 selection rests on. Fixed
  by re-sizing the shunt to **300 pF** (realized 16.08 kHz), not by accepting the narrower band.
  The durable half of the fix is that `part-selection.md` §2.8's ADXL354 electricals table now
  carries an output-impedance row; its absence there is why this plan could omit the term and why
  five task reviews could not catch it.
- **The "Regeneration and export commands" block and Task 7 Step 4's BOM command reach
  `hardware/README.md` untouched.** The `Voltage`/`Dielectric`/`--group-by Value,Footprint` fix
  recorded above landed in this document but not in the repo file a future session actually
  follows, so `hardware/README.md` still documented the defective seven-field form. Fixed there,
  and extended with `DCR_max`/`I_rated_min` (next item).
- **`DCR_max` is asserted on the schematic and never exported.** Task 7's own test justifies
  itself with "the limit therefore has to be ON the BOM" while reading `.kicad_sch`; the field was
  absent from the export, so `shook-bom.csv` carried no DCR limit for either constrained part.
  The same test's filter also excluded `L1` — the third of the three parts its own comment names —
  and `L1` carried no current-rating property at all despite being selected on DC current rating.
  Fixed: `I_rated_min` added to `L1`, both fields added to the export, the test extended to all
  three.
- **Task 3's Middlebrook check compares the wrong impedance.** It sets `Z₀ = √(L/C)` = 3.16 Ω
  against the LDO's 590 Ω negative input resistance and calls it "two and a half decades". An LC
  filter's output impedance **peaks at resonance to `Q·Z₀`**, and with the selected
  `SRR1210A-101M` (DCR 0.135 Ω) `Q ≈ 23`, so peak |Z_out| ≈ 74 Ω — a real margin of **8×, ~18 dB**,
  not 45 dB. (590/3.16 is also 2.27 decades, not 2.5.) The conclusion — no damping network — still
  holds at 18 dB. Worth recording: the worst-case 2.0 Ω DCR would be the *well-damped* part and
  the 0.135 Ω part chosen is the high-Q one, so DCR pulls opposite ways on the headroom budget and
  on Middlebrook.
- **Task 2 asserts 1210/25 V "keeps the 47 µF marking honest at 8.4 V bias".** It does not; a
  25 V X5R in 1210 still derates materially at 8.4 V. `procurement-check.md` finding 3 asks for
  the part to be chosen *on its bias curve*, and the closure adopted only its parenthetical
  suggestion. That finding is now marked **partially addressed** rather than closed.
