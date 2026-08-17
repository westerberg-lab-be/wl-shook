# wl-shook Phase 1 — BOM Closure Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Close the five procurement blockers so every line of `shook-bom.csv` names a part that is both buyable and physically correct for its footprint, and record the evidence in `procurement-check.md`.

**Architecture:** This project generates its KiCad schematic from Python. Part identity lives in `hardware/gen/gen_shook_*.py` as the `value` argument to `sch.place(...)`, and structured fields ride along in `extra_props` (already used for `"Tolerance"`). So every fix in this plan is a generator edit followed by a regeneration and a test run — never a hand-edit of a `.kicad_sch` file, which would be overwritten on the next regen.

**Tech Stack:** Python 3.10+, pytest, KiCad 10.0.5 (`kicad-cli`), DigiKey Product Information V4 API, element14 Product Search API, jlcsearch (LCSC).

**Spec:** [`docs/superpowers/specs/2026-08-17-wl-shook-4layer-emc-design.md`](../specs/2026-08-17-wl-shook-4layer-emc-design.md) — §3 is the section this plan implements. Read it and the 2026-08-13 spec it amends.

## Global Constraints

Copied verbatim from the specs. Every task's requirements implicitly include these.

- **Hand-solderable packages only.** "nothing **finer** than" the carve-out in the Global Constraints document; leadless chip-scale (LFCSP) packages are excluded outright (`part-selection.md` §283–289). A substitution that changes package family violates this before it violates anything else.
- **Nothing faces the animal.** All indicators and controls face the experimenter (`floorplan.md`).
- **Grounding: Floating.** Battery only — no supply drawn from the rig, no mains reference while running (`interface-note.md`).
- **No microcontroller, no firmware, no digital output of any kind.** All-analog signal chain (`README.md`).
- **Nothing has been fabricated, assembled or measured.** Every figure is derived or datasheet-sourced. Do not write any number in a way that implies measurement.
- **These values are a published contract to `wl-sync` and must not move:** full-scale 5.000 V; pedestal 0.250 V; output bandwidth ~10 Hz (10.07 Hz realized); high-pass 2 Hz (2.004 Hz realized); averaging τ 187 ms (165–209 ms part to part); output impedance 100 Ω series with clamp diodes at the connector.
- **These four value sets are not interchangeable:** `R32`=100 k / `R33`=140 k (combiner ratio); `R37`=11.0 k / `R38`=1.0 k (pedestal divider); `R14`–`R19`=169 k with `C15`–`C20`=0.47 µF (2 Hz high-pass, matched across axes); `R9`=1.0 Ω (LP2951 ESR zero).
- **All 93 tests must pass** at the end of every task. `python3 -m pytest -q` from the repo root.
- **Regeneration must stay deterministic.** Running the generators twice produces **no content
  differences** — every diff line is a `(uuid ...)` or an instance `(path "/...")` line, which
  change on every run by design (`kicad_sch.py` mints a fresh `uuid.uuid4()` per run). This is
  not byte-identical output and cannot be made so without removing that UUID minting; verified
  by regenerating twice and filtering the diff for exactly this on 2026-08-17. (This differs
  from `.kicad_mod` **footprints**, which genuinely do regenerate byte-identical — see
  `README.md:32` (repo root, not `hardware/README.md`) and `design-review.md:233` — because footprints carry no UUIDs.)

## File Structure

| File | Responsibility | Change |
|---|---|---|
| `tests/test_bom.py` | **NEW.** Asserts BOM buildability invariants — that no value names a through-hole part on an SMD footprint, and that every non-passive carries an MPN | Create |
| `hardware/gen/gen_shook_power.py` | Power sheet. `D1` at line 580, `FOOTPRINT_DIODE` at line 171 | Modify |
| `hardware/gen/gen_shook_detector.py` | Detector sheet. `D2`–`D4` at line 774, `FOOTPRINT_BNC` at line 521, `J3` at line 960 | Modify |
| `hardware/gen/gen_shook_indicators.py` | Indicator sheet. Gauge LEDs at line 713, charge LED at 742, `D10` at 764 | Modify |
| `hardware/procurement-check.md` | The procurement record. Stock/Price/Lead time/Checked columns | Modify |
| `hardware/shook/shook-bom.csv` | Regenerated output, not hand-edited | Regenerate |

**Reference — the `place()` signature** (`hardware/gen/kicad_sch.py:418`). Every part edit in this plan uses it:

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

`extra_props` emits hidden schematic properties, which is how `"Tolerance"` already reaches the BOM. `MPN` and `Manufacturer` use the same path.

**Regeneration and export commands** used throughout. Regeneration recipe is
`hardware/README.md:210`'s "Regenerating the root sheet silently orphans every child sheet"
section — the root generator mints a fresh UUID every run, so it must never be run alone.
Export is `hardware/README.md:318-331`, which documents why the bare `kicad-cli sch export bom`
form is defective (no Tolerance column at all; `Qty` silently empty since `QUANTITY`, not `Qty`,
is the real field name) — **not** `hardware/README.md:331` alone, which is the corrected
invocation, not the naive one:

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

---

### Task 1: BOM invariant tests (the gate everything else is measured against)

Encodes the defect *class* `procurement-check.md` found by hand, so a future regression is caught by CI rather than by a person re-reading a markdown table.

**Files:**
- Create: `tests/test_bom.py`

**Interfaces:**
- Consumes: nothing — reads `hardware/shook/shook.kicad_sch` and its sub-sheets directly
- Produces: `parse_placed_parts() -> list[dict]` with keys `ref`, `value`, `footprint`, `mpn`, `manufacturer`. Tasks 2–6 rely on this helper.

- [ ] **Step 1: Write the failing tests**

```python
"""BOM buildability invariants.

procurement-check.md found three defects by reading a table. These assert the
defect CLASSES so a regression is caught mechanically:

  1. a value naming a through-hole part on an SMD footprint
  2. a non-passive with no MPN, i.e. nothing orderable

Passives are exempt from the MPN rule on purpose: procurement-check.md's own
"Passives -- choose a series, not 101 individual parts" section is the reason,
and 96 of 129 components fall under it.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCH_DIR = ROOT / "hardware" / "shook"

#: Values that name an axial/radial through-hole part. Any of these on an SMD
#: footprint is procurement-check.md finding 1 recurring.
THT_ONLY_VALUES = {
    "1N5817": "DO-41 axial",
    "1N4148": "DO-35 axial",
    "1N4001": "DO-41 axial",
    "1N4007": "DO-41 axial",
}

#: Reference prefixes exempt from the MPN requirement (see module docstring).
PASSIVE_PREFIXES = ("R", "C", "L", "TP", "RV")


def parse_placed_parts():
    """Return every placed symbol across the root sheet and its sub-sheets."""
    parts = []
    files = [SCH_DIR / "shook.kicad_sch"] + sorted((SCH_DIR / "sheets").glob("*.kicad_sch"))
    for f in files:
        text = f.read_text()
        for block in re.findall(r"\(symbol\s+\(lib_id.*?\n\t\)", text, re.S):
            def prop(name):
                m = re.search(r'\(property "%s" "([^"]*)"' % re.escape(name), block)
                return m.group(1) if m else ""
            ref = prop("Reference")
            if not ref or ref.startswith("#"):
                continue
            parts.append({
                "ref": ref,
                "value": prop("Value"),
                "footprint": prop("Footprint"),
                "mpn": prop("MPN"),
                "manufacturer": prop("Manufacturer"),
                "sheet": f.name,
            })
    return parts


def test_no_through_hole_part_number_on_an_smd_footprint():
    """procurement-check.md finding 1: ordering the BOM verbatim buys parts that
    do not fit the land pattern. ERC and DRC are both structurally blind to it --
    the footprint is correct, the netlist is correct, and nothing compares a
    value string to a package."""
    offenders = []
    for p in parse_placed_parts():
        pkg = THT_ONLY_VALUES.get(p["value"].strip())
        if pkg and "_SMD:" in p["footprint"]:
            offenders.append(f'{p["ref"]} value={p["value"]!r} ({pkg}) on {p["footprint"]}')
    assert not offenders, (
        "through-hole part numbers on SMD footprints:\n  " + "\n  ".join(offenders)
    )


def test_every_non_passive_names_an_orderable_part():
    """Every IC, diode, transistor, connector and switch carries an MPN, so the
    BOM names something a distributor can actually match."""
    missing = []
    for p in parse_placed_parts():
        if p["ref"].rstrip("0123456789").upper().startswith(PASSIVE_PREFIXES):
            continue
        if not p["mpn"].strip():
            missing.append(f'{p["ref"]} ({p["value"]})')
    assert not missing, "non-passives with no MPN property:\n  " + "\n  ".join(missing)


def test_parser_actually_sees_the_board():
    """Guards the two tests above against silently passing on an empty parse."""
    parts = parse_placed_parts()
    assert len(parts) >= 120, f"expected ~129 placed components, parsed {len(parts)}"
    assert any(p["ref"] == "U5" for p in parts), "U5 (ADXL354) not found -- parser is wrong"
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `python3 -m pytest tests/test_bom.py -v`

Expected: `test_parser_actually_sees_the_board` PASSES (the parser works). The other two FAIL — `D1`/`D2`–`D4` are through-hole numbers on SOD-123, and every non-passive lacks an MPN (coverage is currently 0/31 -- 128 was the total component count from the kicad-happy sourcing audit; the number that belongs here is non-passives only).

If `test_parser_actually_sees_the_board` fails, the regex is wrong for this schematic's formatting. Fix the parser before going further — a broken parser makes the other two tests pass vacuously, which is worse than failing.

- [ ] **Step 3: Commit the failing gate**

```bash
git add tests/test_bom.py
git commit -m "test(bom): assert BOM buildability invariants

Encodes procurement-check.md findings 1 and its MPN gap as tests. Both fail
today; tasks 2-6 of the phase 1 plan make them pass."
```

---

### Task 2: `D1` — replace the through-hole Schottky

**Files:**
- Modify: `hardware/gen/gen_shook_power.py:171` (`FOOTPRINT_DIODE` comment), `:580` (the `place` call)
- Test: `tests/test_bom.py`

**Interfaces:**
- Consumes: `parse_placed_parts()` from Task 1
- Produces: `D1` carrying `MPN` and `Manufacturer` properties

- [ ] **Step 1: Verify the replacement part from its datasheet**

`B5817W-7-F` (Diodes Inc) is `procurement-check.md`'s recommendation but is **unstocked at DigiKey**. Candidates, all Active as of 2026-08-17:

| MPN | Mfr | Stock | Price | Package — **must confirm** |
|---|---|---|---|---|
| `B5817WS-TP` | MCC | 153,268 | $0.28 | verify |
| `B5817W` | Good-Ark | 4,544 | $0.23 | verify |
| `B5817W` (LCSC `C7420328`) | — | 319,538 | $0.018 | verify |

**Acceptance criteria — all three must hold:**
1. Package is **SOD-123**, matching `Diode_SMD:D_SOD-123`. Note `B5817W` is typically SOD-123 and `B5817WS` is typically **SOD-323** — a smaller body that will not fit. This is finding 1 recurring one level down; decide on the datasheet, not the base number.
2. Schottky, V_R ≥ 20 V, I_F ≥ 1 A.
3. Active lifecycle with real stock.

Fetch the datasheet URL from the DigiKey API response (`DatasheetUrl` field) and read the package drawing. Record the chosen MPN, manufacturer and the datasheet URL — Step 2 needs all three.

- [ ] **Step 2: Apply the fix**

At `hardware/gen/gen_shook_power.py:580`, replace the `place` call. Substitute `<MPN>` and `<MFR>` with the values verified in Step 1:

```python
    d1_pins = sch.place(
        "Diode", "1N5817", d1_ref, "<MPN>", X_D1, Y_D1,
        footprint=FOOTPRINT_DIODE,
        extra_props={"MPN": "<MPN>", "Manufacturer": "<MFR>"},
    )
```

The **symbol** stays `"1N5817"` — that is the generic Schottky symbol in the library and is correct. Only the **value** changes, because the value is what a distributor sees.

Update the comment at `:171` so it no longer claims the footprint is the "SMD equivalent of 1N5817" without naming the real part:

```python
FOOTPRINT_DIODE = "Diode_SMD:D_SOD-123"   # <MPN> (<MFR>) -- SOD-123. The BOM
# used to read "1N5817", which is the DO-41 AXIAL generic and does not fit this
# land pattern (procurement-check.md finding 1). Verified against the part's own
# datasheet package drawing on <DATE>: <DATASHEET URL>
```

- [ ] **Step 3: Regenerate and run the tests**

> [!CAUTION]
> **Do not run `gen_shook.py` alone.** It mints a fresh root UUID every run, which orphans all
> four child sheets invisibly (`hardware/README.md:210`). Regenerate all four, re-export the
> netlist, and restore `shook.kicad_pro` (every generator truncates it):

```bash
python3 hardware/gen/gen_shook.py
for s in power frontend detector indicators; do python3 hardware/gen/gen_shook_$s.py; done
kicad-cli sch export netlist --format kicadsexpr \
    -o hardware/shook/shook.net hardware/shook/shook.kicad_sch
git checkout -- hardware/shook/shook.kicad_pro   # every generator truncates it
python3 -m pytest tests/test_bom.py -v
```

Expected: `test_no_through_hole_part_number_on_an_smd_footprint` still FAILS (D2–D4 remain), but `D1` no longer appears in its output. `test_every_non_passive_names_an_orderable_part` still fails with `D1` removed from its list.

- [ ] **Step 4: Confirm nothing else moved**

```bash
python3 -m pytest -q
```

Expected: 93 tests, same pass/fail as before this task apart from `test_bom.py`. If `test_netlist.py` changed, the edit touched the netlist and must be reverted — this task changes a value string, not connectivity.

- [ ] **Step 5: Commit**

```bash
git add hardware/gen/gen_shook_power.py hardware/shook/
git commit -m "fix(bom): D1 names a real SOD-123 Schottky, not the axial generic

1N5817 is DO-41 axial; the footprint is SOD-123. Ordering the BOM verbatim
delivered a part that does not fit. procurement-check.md finding 1."
```

---

### Task 3: `D2`–`D4` — replace the through-hole switching diodes

**Files:**
- Modify: `hardware/gen/gen_shook_detector.py:774`
- Test: `tests/test_bom.py`

**Interfaces:**
- Consumes: `parse_placed_parts()` from Task 1
- Produces: `D2`–`D4` carrying `MPN` and `Manufacturer`

- [ ] **Step 1: Confirm the replacement**

`1N4148W-7-F` (Diodes Inc) — **verified Active, 1,672,040 in stock, $0.18 at DigiKey on 2026-08-17.** Unlike `D1` this one is directly available, so no substitution search is needed.

Confirm from the datasheet that the package is **SOD-123** matching `Diode_SMD:D_SOD-123`, and that it is a 100 V switching diode. The `W` suffix is the SOD-123 indicator; `1N4148` alone is DO-35 axial.

- [ ] **Step 2: Apply the fix**

At `hardware/gen/gen_shook_detector.py:774`:

```python
        d_pins = sch.place(
            "Diode", "1N4148", d_ref, "1N4148W-7-F", x + SAT_DX, yrow,
            footprint="Diode_SMD:D_SOD-123",
            extra_props={"MPN": "1N4148W-7-F", "Manufacturer": "Diodes Incorporated"},
        )
```

- [ ] **Step 3: Regenerate and run the tests**

> [!CAUTION]
> **Do not run `gen_shook.py` alone.** It mints a fresh root UUID every run, which orphans all
> four child sheets invisibly (`hardware/README.md:210`). Regenerate all four, re-export the
> netlist, and restore `shook.kicad_pro` (every generator truncates it):

```bash
python3 hardware/gen/gen_shook.py
for s in power frontend detector indicators; do python3 hardware/gen/gen_shook_$s.py; done
kicad-cli sch export netlist --format kicadsexpr \
    -o hardware/shook/shook.net hardware/shook/shook.kicad_sch
git checkout -- hardware/shook/shook.kicad_pro   # every generator truncates it
python3 -m pytest tests/test_bom.py::test_no_through_hole_part_number_on_an_smd_footprint -v
```

Expected: **PASS.** With `D1` (Task 2) and `D2`–`D4` both fixed, no through-hole value remains on an SMD footprint.

- [ ] **Step 4: Full suite**

```bash
python3 -m pytest -q
```

Expected: 93 tests; `test_netlist.py` unchanged.

- [ ] **Step 5: Commit**

```bash
git add hardware/gen/gen_shook_detector.py hardware/shook/
git commit -m "fix(bom): D2-D4 name the SOD-123 switching diode

1N4148 is DO-35 axial. procurement-check.md finding 1; closes the second half."
```

---

### Task 4: `D6`–`D9` — the fourth BOM defect

**Files:**
- Modify: `hardware/gen/gen_shook_indicators.py:551` (footprint comment), `:713` (gauge LEDs), `:742` (charge LED)
- Test: `tests/test_bom.py`

**Interfaces:**
- Consumes: `parse_placed_parts()` from Task 1
- Produces: `D6`–`D9` carrying `MPN` and `Manufacturer`

- [ ] **Step 1: Verify the part actually exists**

**`APTL3216SGC` returned zero hits at DigiKey, element14/Newark and LCSC on 2026-08-17.** This is a defect `procurement-check.md` did not catch — it treated the value as "already a real order code."

Neighbouring parts that *are* real:

| MPN | Mfr | Stock | Price |
|---|---|---|---|
| `APT3216SGC` | Kingbright | 64,760 | $0.22 |
| `APTL3216CGCK` | Kingbright | 86,566 | $0.28 |

**`APT` and `APTL` are different Kingbright series. Do not infer the substitution from the part number** — that inference is what produced the defect. Confirm from Kingbright's datasheet:

1. Package is **1206 (3.2 × 1.6 mm)** matching `LED_SMD:LED_1206_3216Metric`.
2. Colour is green, consistent with the gauge's design intent (`gen_shook_indicators.py:219` calls for "Super Bright Green").
3. V_F at the design current is compatible with the existing series resistors — **check this explicitly.** A different LED series can have a different V_F, and the gauge resistors were sized for the original. If V_F differs materially, the resistor values are a design change and belong in Phase 2, not here. Flag it rather than silently changing a resistor.

- [ ] **Step 2: Apply the fix**

At `hardware/gen/gen_shook_indicators.py:713` (gauge) and `:742` (charge status), substituting the part verified in Step 1:

```python
        led(sch, "gauge_led", refs, "<MPN>", X_GLED, y + SAT_DY, gauge_net, led_a_net, FOOTPRINT_LED_1206)
```

```python
    led(sch, "chg_led", refs, "<MPN>", X_CHG, Y_CHG + SAT_DY, "CHG_STAT", "CHG_LED_A", FOOTPRINT_LED_1206)
```

If `led()` does not forward `extra_props`, add that parameter to its definition in the same file rather than duplicating `sch.place` at the call sites.

Update the comment at `:551` and the four narrative references at lines 219, 308, 318 and 856 so the docstrings do not keep naming a part no distributor stocks. (`APTL3216SGC` **is** a real Kingbright part — Spec DSAH7934/1203004620 Rev V.3B — whose published figures are the ones this design was sized against. It is simply not carried by mainstream distributors. An earlier revision of this plan wrongly called it nonexistent.)

- [ ] **Step 3: Regenerate and verify**

> [!CAUTION]
> **Do not run `gen_shook.py` alone.** It mints a fresh root UUID every run, which orphans all
> four child sheets invisibly (`hardware/README.md:210`). Regenerate all four, re-export the
> netlist, and restore `shook.kicad_pro` (every generator truncates it):

```bash
python3 hardware/gen/gen_shook.py
for s in power frontend detector indicators; do python3 hardware/gen/gen_shook_$s.py; done
kicad-cli sch export netlist --format kicadsexpr \
    -o hardware/shook/shook.net hardware/shook/shook.kicad_sch
git checkout -- hardware/shook/shook.kicad_pro   # every generator truncates it
python3 -m pytest tests/test_bom.py -v
python3 -m pytest -q
```

Expected: 93 tests pass except `test_every_non_passive_names_an_orderable_part`, which still lists the parts not yet given MPNs (Task 6).

- [ ] **Step 4: Commit**

```bash
git add hardware/gen/gen_shook_indicators.py hardware/shook/
git commit -m "fix(bom): D6-D9 named a Kingbright part no distributor stocks

APTL3216SGC returns zero hits at DigiKey, Newark and LCSC. A fourth BOM defect
beyond the three procurement-check.md catalogs. Substitution confirmed from the
datasheet, not from part-number similarity."
```

---

### Task 5: `J3` — the obsolete BNC (the blocking item)

**Files:**
- Modify: `hardware/gen/gen_shook_detector.py:521` (`FOOTPRINT_BNC`), `:960` (the `place` call)
- Possibly modify: `hardware/gen/gen_wl_shook_footprints.py` (only if no stock footprint matches)
- Test: `tests/test_bom.py`, `tests/test_footprint.py`, `tests/test_placement.py`

**Interfaces:**
- Consumes: `parse_placed_parts()` from Task 1
- Produces: `J3` carrying `MPN` and `Manufacturer`, on a footprint whose land pattern is verified

- [ ] **Step 1: Verify a replacement against the exact land pattern**

`1-1478204-0` is **Obsolete with 0 stock** at DigiKey and absent from Newark and LCSC. The whole `1478204` family returns one hit and it is the dead part.

The current footprint is KiCad stock `Connector_Coaxial:BNC_TEConnectivity_1478204_Vertical`. **A replacement must match this land pattern exactly:**

| Pad | Position (mm) | Drill (mm) | Pad ⌀ (mm) |
|---|---|---|---|
| 1 — signal | `0, 0` | 1.27 | 3.556 |
| 2 — ground ×4 | `±3.175, ±3.175` | 1.524 | 3.81 |

Candidates, both Active with real stock as of 2026-08-17:

| MPN | Mfr | Stock | Price |
|---|---|---|---|
| `112404` | Amphenol RF | 14,548 | $3.72 |
| `0731000105` | Molex | 8,462 | $2.25 |

**Do not assume compatibility from the phrase "vertical PCB BNC."** KiCad's other vertical BNC footprint, `BNC_Amphenol_031-5539_Vertical`, is two pins at 2.54 mm plus two mounting holes at ±5.08 — a completely different pattern. That is the concrete proof the category does not imply a shared land pattern.

**Also check body height** against the lid penetration in `enclosure/gen_enclosure.py`. `J3` is a vertical BNC that mates upward, so per `gen_shook_pcb.py`'s floorplan comment a lid hole reaches it at any setback — but a materially different body height still moves the enclosure, and the enclosure's penetrations are already cut.

- [ ] **Step 2: If the pattern matches, swap the part only**

Keep `FOOTPRINT_BNC` as-is and edit `hardware/gen/gen_shook_detector.py:960`:

```python
    j_pins = sch.place(
        "Connector", "Conn_Coaxial", j_ref, "SHOOK_OUT (BNC)",
        x + 3 * SAT_DX, y_upper,
        footprint=FOOTPRINT_BNC,
        extra_props={"MPN": "<MPN>", "Manufacturer": "<MFR>"},
    )
```

Add a comment at `:521` recording that the footprint is retained deliberately because the new part shares the pattern, with the datasheet URL as evidence.

- [ ] **Step 3: If the pattern does NOT match, generate a footprint**

Add a generator function to `hardware/gen/gen_wl_shook_footprints.py` following that file's existing pattern, and point `FOOTPRINT_BNC` at the new library footprint. **Then re-check placement** — a different pad pattern can change the courtyard, and `J3`'s position was itself the fix for `design-review.md` row 13, where a panel-mount BNC's body hole was drilled through `U10`/`U11`.

- [ ] **Step 4: Regenerate, re-verify placement, run everything**

> [!CAUTION]
> **DO NOT RUN `gen_shook_pcb.py`.** This step originally listed it, and that was a defect —
> caught 2026-08-17 by the Task 5 implementer, who refused to execute it. That generator builds a
> **brand-new** `Board(...)` (`gen_shook_pcb.py:461`) and overwrites the file wholesale
> (`:647`, `PCB_PATH.write_text(...)`). It does not load-and-merge, and its own docstring says
> *"this generator places. It does not route."* Running it against the current board silently
> discards the entire routed result — 1360 segments, 464 vias, 82 of 82 nets (commits `004eb25`,
> `3588b96`) — regressing the board to unrouted with no error and no failing test.
>
> Nothing in Phase 1 needs the PCB regenerated. The schematic/PCB desync is deferred to Phase 3
> by design (spec §5.3), which regenerates and re-routes the board wholesale anyway.

```bash
python3 hardware/gen/gen_wl_shook_footprints.py   # ONLY if the footprint actually changed
python3 hardware/gen/gen_shook.py
for s in power frontend detector indicators; do python3 hardware/gen/gen_shook_$s.py; done
kicad-cli sch export netlist --format kicadsexpr \
    -o hardware/shook/shook.net hardware/shook/shook.kicad_sch
git checkout -- hardware/shook/shook.kicad_pro    # every generator truncates it
python3 -m pytest -q
```

Expected: 93 tests pass. **`test_placement.py` and `test_footprint.py` are the ones that matter here** — if the footprint changed, they are the gate that catches a courtyard collision with `U10`/`U11`.

- [ ] **Step 5: Re-run DRC**

```bash
kicad-cli pcb drc --severity-error -o /tmp/shook-drc.json --format json hardware/shook/shook.kicad_pcb
```

Expected: 0 violations, 0 unconnected. If the footprint changed, the board needs re-routing — that is Phase 3's job, and this task should stop and report rather than route.

- [ ] **Step 6: Commit**

```bash
git add hardware/gen/ hardware/shook/
git commit -m "fix(bom): J3 replaces an obsolete BNC

TE 1-1478204-0 is Obsolete with 0 stock and absent from Newark and LCSC. It was
itself the 2026-08-15 fix for design-review.md row 13, so the fix had become
unbuyable. Land pattern verified against the datasheet."
```

---

### Task 6: MPNs for the remaining verified parts

Every part below was **verified Active with real stock at DigiKey on 2026-08-17**. This task records them in the schematic so the BOM names orderable parts end to end.

**Files:**
- Modify: `hardware/gen/gen_shook_power.py`, `gen_shook_detector.py`, `gen_shook_frontend.py`, `gen_shook_indicators.py`
- Test: `tests/test_bom.py`

**Interfaces:**
- Consumes: `parse_placed_parts()` from Task 1
- Produces: every non-passive carrying `MPN` and `Manufacturer`

- [ ] **Step 1: Add `extra_props` to each remaining non-passive**

| Ref | Value today | MPN | Manufacturer | Stock | $ea |
|---|---|---|---|---|---|
| `U1` | BQ21040DBV | `BQ21040DBVR` | Texas Instruments | **0 at DK; 12,723 at LCSC** | 0.99 / 0.32 |
| `U2` | LM2660 | `LM2660M/NOPB` | Texas Instruments | 1,222 | 2.24 |
| `U3` | LP2951ACM/NOPB | `LP2951ACM/NOPB` | Texas Instruments | 3,967 | 1.60 |
| `U4` | REF3030EAIDBZR | `REF3030AIDBZR` | Texas Instruments | 5,586 | 1.29 |
| `U5` | ADXL354C | `ADXL354CEZ` | Analog Devices | 127 | 64.40 |
| `U6`,`U10`,`U11` | MCP6004 | `MCP6004-I/SL` | Microchip | 4,834 | 0.44 |
| `U7`–`U9` | LTC1966 | `LTC1966CMS8#PBF` | Analog Devices | 3,812 | 10.43 |
| `U12` | LM339 | `LM339DR` | Texas Instruments | 32,349 | 0.29 |
| `Q1` | AO3401A | `AO3401A` | Alpha & Omega | 207,072 | 0.52 |
| `Q2` | MMBT3904 | `MMBT3904-7-F` | Diodes Incorporated | 329,862 | 0.16 |
| `D5` | BAT54S | `BAT54S-7-F` | Diodes Incorporated | 92,092 | 0.24 |
| `D10` | WP7113ID | `WP7113ID` | Kingbright | 156,750 | 0.21 |
| `J1` | Battery cell (JST-PH) | `S2B-PH-K-S(LF)(SN)` | JST | 666,500 | 0.11 |
| `J2` | USB-C (power only) | `USB4125-GF-A` | GCT | 18,060 | 0.61 |
| `JP1`,`JP2` | pin headers | `61300311121` | Würth | 189,007 | 0.13 |
| `RV1` | 5.00k | `3296W-1-502LF` | Bourns | 2,523 | 2.34 |
| `SW1` | Power (DPDT) | `JS202011CQN` | C&K | 63,344 | 0.84 |
| `SW2` | TEST (momentary) | `PTS645SM43-2 LFS` | C&K | 5,301 | 0.27 |

Two carry decisions that are **not** this task's to make — record the MPN shown and raise the question in Task 7:

- **`U4`** — `procurement-check.md` flags that `REF3030EAIDBZR` (the BOM's value) reads as the newer REF30E family while `REF3030AIDBZR` is the confirmed-orderable REF30 part. Both are 3.0 V SOT-23-3; they are different order codes and the BOM must name one.
- **`U7`–`U9`** — commercial `LTC1966CMS8#PBF` (3,812 @ $10.43) vs industrial `LTC1966IMS8#PBF` (0 at DK, 29 at Newark @ $15.81, 179 at LCSC @ $22.97). **Three are needed.** This is a temperature-range decision for whoever signs the design review, not an availability one.

The pattern for each edit, using `U12` as the worked example:

```python
    u12_pins = sch.place(
        "Comparator", "LM339", u12_ref, "LM339DR", X_U12, Y_U12,
        footprint=FOOTPRINT_SOIC14,
        extra_props={"MPN": "LM339DR", "Manufacturer": "Texas Instruments"},
    )
```

- [ ] **Step 2: Regenerate and confirm the gate goes green**

> [!CAUTION]
> **Do not run `gen_shook.py` alone.** It mints a fresh root UUID every run, which orphans all
> four child sheets invisibly (`hardware/README.md:210`). Regenerate all four, re-export the
> netlist, and restore `shook.kicad_pro` (every generator truncates it):

```bash
python3 hardware/gen/gen_shook.py
for s in power frontend detector indicators; do python3 hardware/gen/gen_shook_$s.py; done
kicad-cli sch export netlist --format kicadsexpr \
    -o hardware/shook/shook.net hardware/shook/shook.kicad_sch
git checkout -- hardware/shook/shook.kicad_pro   # every generator truncates it
python3 -m pytest tests/test_bom.py -v
```

Expected: **all three tests PASS.** This is the point at which the BOM names an orderable part on every non-passive line.

- [ ] **Step 3: Regenerate the BOM CSV**

> [!CAUTION]
> **Do not use the bare `kicad-cli sch export bom -o ... shook.kicad_sch` form.** This step
> originally did, and that was a defect — caught 2026-08-17 by the Task 6 implementer, who used
> the project's documented invocation instead. `hardware/README.md:318-331` records why the naive
> form is wrong, and both failures are silent: (1) it emits **no Tolerance column at all**, so
> ordering from it "would silently accept 5% parts wherever 1%/5% is required" on a board where
> every fixed resistor and film capacitor carries a structured Tolerance property; (2) `Qty` is
> not a real kicad-cli field — only `QUANTITY` is — so a BOM asking for `Qty` gets a silently
> **empty** quantity column rather than an error.

```bash
kicad-cli sch export bom \
  --fields "Reference,Value,Tolerance,Footprint,MPN,Manufacturer,QUANTITY" \
  --labels "Reference,Value,Tolerance,Footprint,MPN,Manufacturer,Qty" \
  --group-by Value \
  -o hardware/shook/shook-bom.csv hardware/shook/shook.kicad_sch
python3 -m pytest -q
```

Expected: 93 tests pass. `shook-bom.csv` now carries MPN and Manufacturer columns.

- [ ] **Step 4: Commit**

```bash
git add hardware/gen/ hardware/shook/
git commit -m "feat(bom): every non-passive names a verified orderable MPN

All parts verified Active with stock against the DigiKey Product Information V4
API on 2026-08-17. Closes the MPN half of design-review.md section 4's open item."
```

---

### Task 7: Record the evidence in `procurement-check.md`

That file states its empty columns mean *"nobody has checked, not that it is fine"*, and that closing them is *"a human's job with a distributor open."* The distributor is now open programmatically. This task closes them **and preserves the distinction** the file is careful about.

**Files:**
- Modify: `hardware/procurement-check.md`

- [ ] **Step 1: Fill the Stock / Price / Checked columns**

Use the figures in Task 6's table and Tasks 2–5's findings. For the `Checked` column write `2026-08-17 (API)` — **not** a person's initials. The file's own convention reserves initials for human verification, and an API stock query is not the same act as a person confirming a part is right for the circuit.

- [ ] **Step 2: Add a fourth entry to "three things that are wrong in the BOM as it stands"**

Retitle the section to four and add `D6`–`D9` / `APTL3216SGC` as finding 4, with the same structure as findings 1–3: what the BOM says, why it is wrong, what to order instead. Note explicitly that it was found by API lookup rather than by reading, and that it is the same species as finding 1 — a part number that reads plausible and is not orderable.

- [ ] **Step 3: Update the "What is still open" table**

| Row | New state |
|---|---|
| Stock | checked 2026-08-17 for all 23 named MPNs |
| Price | checked 2026-08-17, qty-1 |
| Lead time | **still open** — not returned by these queries |
| Lifecycle | checked 2026-08-17; `J3` Obsolete, all others Active |
| Cell | **still open, unchanged.** No battery has been chosen |

Record the semiconductor + connector subtotal: **≈ $111/board at qty-1** ($110.64), semiconductors and connectors including `J3`, excluding all passives, with `U5` ($64.40) and the three LTC1966s ($31.29) making up 86%. Excluding `J3` gives $106.92.

- [ ] **Step 4: Close finding 2 — the jumper shunts are still not on the BOM**

`procurement-check.md` finding 2 says `JP1` (RANGE) and `JP2` (FS gain) are 3-pin headers whose whole purpose is a movable link, and that `shook-bom.csv` lists the headers **and not the shunts** — so a build ordered from it arrives with no way to select either option, while both defaults depend on a link being fitted (`gen_shook_detector.py` documents JP2's default as "pins 1-2 bridged").

Task 6 gave `JP1`/`JP2` their header MPN. **The shunts remain absent**, and they cannot be fixed the same way: a shunt is not a placed symbol and never appears in the netlist, so `sch.place` has no part to play. It is an accessory.

Record it as a non-BOM item. `60900213421` (Würth, 2.54 mm open shunt) was **verified Active, 144,168 in stock, $0.30 at DigiKey on 2026-08-17**. Order **2 minimum per board**, realistically a strip.

Create `hardware/shook/non-bom-items.csv` with `Reference` = `--`, following the convention in the `bom` skill's "Non-BOM Items" guidance, and seed it with the shunts. Note in the file that this list is not generated and will not be caught by any test — which is precisely why finding 2 survived a locked BOM and a passing contract suite.

While the file exists, consider what else belongs in it: `J1`'s mating cell lead needs a `PHR-2` housing plus `SPH-002T-P0.5S` crimps (`procurement-check.md` names them and nothing orders them), and a stencil is conventionally ordered with the boards.

- [ ] **Step 5: Record the two open decisions**

`U4` REF30 vs REF30E, and `U7`–`U9` commercial vs industrial. Both are decisions for the design-review signatory. State them as open questions with the data attached, not as recommendations.

- [ ] **Step 6: Commit**

```bash
git add hardware/procurement-check.md hardware/shook/non-bom-items.csv
git commit -m "docs(procurement): close the stock/price/lifecycle columns

Checked 2026-08-17 against DigiKey, element14 and LCSC APIs. Adds finding 4
(APTL3216SGC is real but unstocked) and closes finding 2 by recording the jumper
shunts as non-BOM items. Lead time and cell choice remain open."
```

---

### Task 8: Housekeeping — ignore regenerable analysis output

**Files:**
- Modify: `.gitignore`

- [ ] **Step 1: Add the analyzer output directory**

`hardware/shook/analysis/` holds `schematic.json`, `pcb.json` and `emc.json` from the kicad-happy analyzers. It is regenerable and should not be tracked.

```gitignore
# kicad-happy analyzer output -- regenerable, see hardware/README.md
hardware/shook/analysis/
```

- [ ] **Step 2: Commit**

```bash
git add .gitignore
git commit -m "chore: ignore regenerable kicad-happy analyzer output"
```

---

## Done when

- [ ] `python3 -m pytest -q` → **94 passed** (90 pre-existing + 4 in `test_bom.py`)
- [ ] `kicad-cli pcb drc` → 4 violations, 0 unconnected -- the accepted residuals from commit
      `3588b96` (2 starved thermals, 1 courtyards_overlap, 1 npth_inside_courtyard), documented
      in `hardware/shook/routing.md`. Not 0: this board has carried these four, deliberately
      accepted, since before this phase began
- [ ] Every non-passive line in `shook-bom.csv` carries an MPN and a Manufacturer
- [ ] `procurement-check.md` Stock/Price/Lifecycle columns filled and dated; lead time and cell choice still explicitly open
- [ ] `hardware/shook/non-bom-items.csv` exists and carries the jumper shunts (finding 2 closed)
- [ ] Regenerating twice produces no content differences — every diff line is a UUID or an
      instance path (not byte-identical: `kicad_sch.py` mints a fresh UUID per run)
- [ ] The two open decisions (`U4` family, `U7`–`U9` grade) are recorded as questions, not silently resolved

## What this plan deliberately does not do

- **Does not choose the battery.** Still open, and it gates the gauge thresholds (3.90/3.70/3.50 V) and the 200–300 h runtime estimate.
- **Does not add MPNs for the 96 passives.** `procurement-check.md`'s "choose a series, not 101 individual parts" stands; `test_bom.py` exempts them by reference prefix.
- **Does not fix `C4`/`C5` DC bias.** Spec §3.6 — it is a value/rating change coupled to Phase 2's doubler work, and belongs there.
- **Does not touch the board, the stackup or any filter.** Phases 2 and 3.
