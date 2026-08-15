# wl-shook pre-layout design review

Gate before Task 10 (floorplan and layout). All four schematic sheets (power, frontend,
detector, indicators) are complete, ERC-clean, and covered by 38 passing tests (11 conversion,
11 netlist contract) as of Task 8. This review is the last paper check before copper — per
`wl-sync`'s own schedule note, a respin costs 4–6 weeks, so every row below exists to catch
something on paper that would otherwise be found in an assembled board.

**This document is signed by a human, not generated as already-passed.** Every row states how it
was actually checked (a command, a test name, a netlist query, or "requires a physical part") so
the signature at the bottom means something. A row that can be ticked without doing anything is a
defect in the checklist, not a convenience — several are reworded below from the original task
brief specifically because the literal wording stopped matching the shipped circuit somewhere
along the way (noted where that happened).

Companion file: `hardware/shook/shook-bom.csv` (56 grouped lines, 129 real components — see
below for the export command and what it does and doesn't contain).

---

## 1. The BOM export

```bash
kicad-cli sch export bom \
  --fields "Reference,Value,Tolerance,Footprint,MPN,Manufacturer,QUANTITY" \
  --labels "Reference,Value,Tolerance,Footprint,MPN,Manufacturer,Qty" \
  --group-by Value \
  -o hardware/shook/shook-bom.csv hardware/shook/shook.kicad_sch
```

This differs from the task brief's literal command in two respects, both found while producing
this BOM, both load-bearing:

1. **`Tolerance` added as a real column**, backed by a structured symbol property (not just
   on-sheet text) — see §3.
2. **`QUANTITY` used in place of the literal string `Qty`.** `kicad-cli sch export bom --fields`
   only recognizes `QUANTITY` (with or without `${}`) as the generated-quantity field; the bare
   word `Qty` is not a real field name and silently produces an **empty** column on every row —
   confirmed empirically, by running the brief's exact command first (output not committed,
   session-only) and observing every `Qty` cell was blank, before diagnosing why and fixing it.
   `--labels` restores `Qty` as the *displayed* header once `QUANTITY` is the field actually being
   requested. This is a second,
   previously undocumented defect in the same command the tolerance gap was found in — not
   something Task 9 introduced, but something it would have silently shipped if not checked. A
   BOM with a real Tolerance column but a blank Qty column is barely more useful than the
   original: nobody can order 16 of something from a blank cell, and a reviewer skimming past a
   populated-looking header would not notice the values are missing.

Verified: `sum(Qty)` across all 56 rows is exactly 129, matching the schematic's real component
count (`sch.ref_counters` after regeneration: `R:59, C:37, D:10, J:3, JP:2, Q:2, RV:1, SW:2,
TP:1, U:12` → 129) and every prior task report's own stated total. Every reference range in the
`Reference` column was cross-checked against this sum per prefix (e.g. the 16-line `100k`
group's reference list sums to exactly 16), not just trusted from `kicad-cli`'s own count.

---

## 2. Structured tolerance — what changed, and why

Before this task, `169k (1%)`, `0.47uF (film, 5%)`, and every other tolerance figure on this
board lived only in on-sheet annotation text and generator docstrings. A default
`kicad-cli sch export bom` run — confirmed by actually running it — emits **no Tolerance column
at all**, and the naive command in the task brief's own Step 1 (`--fields
"Reference,Value,Footprint,MPN,Manufacturer,Qty"`) has no way to know a 1% part was required.
Ordering from that BOM would silently buy 5% resistors and 10%/20% ceramic-grade caps wherever
1%/5% was the actual requirement.

**What was added** (`hardware/gen/gen_shook_power.py`, `gen_shook_frontend.py`,
`gen_shook_detector.py`, `gen_shook_indicators.py` — each file's own local `two_pin()` helper):

| Component class | Tolerance | Basis |
|---|---|---|
| Every fixed resistor (`Device:R`), all four sheets | **1%** | This project's own resistor discipline uses the E96 series everywhere a value is chosen — stated explicitly and repeatedly in the generator docstrings (`"R = 169k (E96, 1%)"`, `"R1=34.8k/R2=10.0k (E96)"`, `"(E96)"` tagged on nearly every resistor in the detector sheet) and in task-5-brief.md's own literal text: *"Use 1% resistors and 5% film capacitors from the same reel across all three axes."* Applied uniformly (not split into "precision" vs. "doesn't matter" grades) — a single project-wide resistor tolerance is a defensible, low-risk BOM-simplification choice, and 1% is a superset of every looser requirement any individual resistor might have had. |
| Film capacitors (`FOOTPRINT_C_FILM`), frontend sheet (C1/C2, all 3 axes) | **5%** | task-5-brief.md, verbatim: *"5% film capacitors... from the same reel across all three axes."* |
| Film capacitors (`FOOTPRINT_C_FILM`), detector sheet (averaging bank `CAVE`, all 3 axes) | **5%** | **Not independently re-stated by task-6-brief.md**, which is silent on the percentage. Carried over by analogy to the frontend ruling above — same physical part class (WIMA MKS2-class film), same "must match across all three axes" role this design repeatedly flags for the averaging bank specifically. Flagged here, not presented as equally sourced: if a different percentage is intended, it is a one-line change in `gen_shook_detector.py`'s `FILM_DIELECTRIC` dict. |
| Trim pot (`RV1`, `Device:R_Potentiometer_Trim`) | **Deliberately none** | RV1 is trimmed empirically at Task 14 Step 2 to hit a measured target; its factory resistance tolerance has no bearing on the finished circuit. Placed directly via `sch.place()`, not the `two_pin()` helper that injects the resistor default, specifically so it is excluded rather than accidentally toleranced. |
| Every ceramic/bulk capacitor (bypass, decoupling, pump, reservoir) | **None** | Bypass/decoupling/bulk-storage roles have no functional dependence on capacitance tolerance at the ±10–20% level any commodity ceramic offers. Adding a number here would be inventing a spec no source states, not promoting one that already exists — the same discipline this project applies everywhere else ("say it's unsourced rather than guess"). |
| Every IC, diode, transistor, LED, connector, switch | **None** | "Tolerance" is a passive-component BOM field; it has no meaning for these part classes. |

**Verified in the exported file, not just in the generator source** — `hardware/shook/shook-bom.csv`
lines 23–45 (every resistor row) read `1%`; lines 7 and 9 (`0.47uF` and `2.2uF`, the two film-cap
groups) read `5%`; every other row's Tolerance cell is empty, matching the table above exactly.
Confirmed by running the brief's own *un*-amended command first and observing the column is
completely absent (not just empty) — the fix is real, not cosmetic.

**No effect on ERC or the netlist contract**, checked, not assumed: the added property is a
hidden symbol field (`(property "Tolerance" "..." ... (hide yes))`), carrying no pin, no net, no
graphic connection. After regenerating all four sheets: `kicad-cli sch erc
--exit-code-violations --severity-all` → 0 errors, 0 warnings (unchanged from Task 8's own
result); `python -m pytest tests/` → 22 passed (unchanged); every sheet's `ref_counters` after
regeneration matches the last-committed counters exactly (`R:59, C:37, D:10, J:3, JP:2, Q:2,
RV:1, SW:2, TP:1, U:12`) — no part was added, removed, or renumbered.

---

## 3. Global Constraints — package check

No package finer than SOIC/TSSOP pitch, no BGA or QFN, no passive below 0603. Every one of the 21
distinct footprints on this BOM, by family:

| Footprint family | Qty | Verdict |
|---|---|---|
| `Resistor_SMD:R_0603_1608Metric` | 59 | 0603 — the stated floor, compliant |
| `Capacitor_SMD:C_0603_1608Metric` | 24 | 0603, compliant |
| `Capacitor_SMD:C_1206_3216Metric` | 4 | 1206, coarser than the floor |
| `Capacitor_THT:C_Rect_...FKS2_FKP2_MKS2_MKP2` (film) | 9 | THT box film, not pitch-constrained |
| `Diode_SMD:D_SOD-123` | 4 | SOD-123, gull-wing, coarser than TSSOP |
| `LED_SMD:LED_1206_3216Metric` | 4 | 1206, 2-terminal, no fine-pitch concern |
| `LED_THT:LED_D5.0mm` | 1 | THT |
| `Package_TO_SOT_SMD:SOT-23` | 4 | Gull-wing, 3-lead, coarser than TSSOP (BAT54S, AO3401A, MMBT3904, REF3030) |
| `Package_TO_SOT_SMD:SOT-23-6` | 1 | Gull-wing, 6-lead (BQ21040DBV), coarser than TSSOP |
| `Package_SO:SOIC-8_3.9x4.9mm_P1.27mm` | 2 | SOIC-8, 1.27 mm pitch (LM2660, LP2951ACM/NOPB) |
| `Package_SO:SOIC-14_3.9x8.7mm_P1.27mm` | 4 | SOIC-14, 1.27 mm pitch (MCP6004 ×3, LM339) |
| `Package_SO:MSOP-8_3x3mm_P0.65mm` | 3 | See note below — LTC1966 |
| `wl-shook:ADXL354_LCC14` | 1 | See note below — the one part needing the argument |
| Connectors (JST, USB-C, BNC, pin headers), switches, pot, test point | 12 | THT, hand-solderable, not pitch-constrained |

**No BGA, no QFN, nothing below 0603 anywhere on this BOM.**

**The ADXL354C (`wl-shook:ADXL354_LCC14`), the one part that needs an argument, has one.**
`hardware/part-selection.md` §1 confirms — directly against ADI's own dimensioned `E-14-1`
package drawing, not a summary or distributor listing — that this LCC has **castellated
side-wall terminals**, not bottom-only pads: two independent views in the primary drawing (top
view's 14 scalloped notches, side view's visible per-terminal notches) each show this on their
own, corroborated by the datasheet's own notched land-pattern figure. Confidence stated there as
High. This is what makes the LCC hand-solderable and what the Global Constraint's own carve-out
("qualifies because its terminals are castellated up the side") depends on.

**LTC1966's MSOP-8 (0.65 mm pitch) is not literally named "SOIC or TSSOP," and this is a
carried-forward, still-open interpretive question, not silently resolved here.**
`hardware/part-selection.md` §3.2 raised this explicitly when the part was selected: *"none of
the four candidates is literally packaged in SOIC or TSSOP by exact family name... Both MSOP
(≈0.65 mm pitch) and QSOP (0.635 mm pitch) are gull-wing, hand-solderable package families in the
same pitch neighborhood as TSSOP... Flagged rather than silently resolved either way; a human or
the controller should confirm this reading is what was intended before it's treated as settled."*
This review carries that flag forward rather than treating it as closed by precedent. **Signing
off on this document is, among other things, confirming that reading.**

**The AD8436 fallback does not appear on this BOM, and should not** — the shipped design uses
LTC1966 (`U7-U9`, confirmed above). Recorded here only because a future substitution decision
needs it: `hardware/part-selection.md` §3.2 found that **only the `AD8436xRQZ` (QSOP-20) suffix
is hand-solderable; `AD8436xCPZ` (LFCSP) is leadless and would violate this Global Constraint
outright.** If bring-up ever shows real crest factors exceeding 4 and this fallback is taken, the
BOM/order must specify the `RQ` suffix explicitly — never pattern-match on the base part number
alone.

---

## 4. Procurement status — everything on this BOM is open

Per the task's own instruction: **stock, price and lead time are explicitly a human's job, and
none of it exists yet anywhere in this repository.** Stated plainly rather than left to be
discovered by an empty column:

- **`MPN` and `Manufacturer` are empty on all 56 lines.** No symbol in this design defines either
  property (checked by grep before this task started, and confirmed again by the empty columns
  above) — for the specialty ICs, the `Value` field already carries a real, datasheet-verified
  part identifier (e.g. `REF3030EAIDBZR`, `LP2951ACM/NOPB`, `ADXL354C`), but that is not a
  complete, distributor-orderable code with the correct tape/reel and grade suffix, and for every
  generic resistor and capacitor (96 of the 129 components — every `R` and `C` reference) no
  manufacturer part number was ever chosen at all — by design, per `hardware/part-selection.md`'s
  own explicit scope boundary.
- **`hardware/procurement-check.md` does not exist.** The plan's own Task 0 Step 4 calls for
  exactly this file (one row per part: MPN, distributor, stock, lead time, lifecycle status, date
  checked) and it was never created.
- **`hardware/part-selection.md` covers exactly two parts** — the ADXL354C's package and the
  true-RMS converter family comparison — and states its own boundary explicitly: *"Ordering,
  stock, price and lead time were deliberately left unfilled — that stays with the human."*
  Lifecycle status alone was checked there (none of LTC1966/1967/1968/AD8436 nor the ADXL354C are
  NRND or discontinued, as of 2026-08-14) — that is not a stock or price claim.

**56 of 56 BOM lines have no recorded stock level, price, or lead time.** This is not a gap this
review can close — none of the values needed exist in any document, and inventing one would
repeat the exact mistake this project has already had to undo twice. It is the single largest
open item this sign-off carries forward.

---

## 5. Checklist

Each row states how it was actually checked. Rows 1 and 10 are reworded from the plan's own
literal text — noted inline — because the literal wording no longer matches the shipped circuit
or cannot be evaluated at this stage; the substance of what each row guards is unchanged.

| # | Check | How checked | Result |
|---|---|---|---|
| 1 | **Charging is correctly gated by the power switch — reworded, see note.** *Original brief text asked to verify a charger enable pin's active-high/active-low polarity against its datasheet. That no longer describes this circuit: the charger changed at Task 4 fix round 1 to BQ21040DBV, which has **no CE/enable pin at all** (confirmed: its 6-pin table is TS/OUT/CHRGb/ISET/GND/VIN, no enable). The interlock instead cuts `VBUS` upstream of the charger with a P-FET (`Q1`, AO3401A), driven by the switch through `SW_CHG_INH`.* Verify: (a) `Q1` Source/Drain/Gate assignment and body-diode orientation are correct, and (b) the charger's `VIN` sits on the *switched* net (`VBUS_CHG`), not raw `VBUS`. | Netlist query (this session): `Q1` pin1(G)=`SW_CHG_INH`, pin2(S)=`VBUS`, pin3(D)=`VBUS_CHG`; `U1` (BQ21040DBV) pin6(VIN)=`VBUS_CHG`, confirming the charger's supply is genuinely downstream of `Q1`, not raw `VBUS`. Body-diode orientation (P-channel: body tied to Source; diode conducts only Drain→Source when Drain>Source) means the diode can never bypass `Q1` while off, since `VBUS_CHG` can never be driven above `VBUS` by anything else in the circuit — derivation in `gen_shook_power.py`'s own `_place_charger()` docstring, independently re-derivable from first principles, not just asserted. | **Wiring confirmed correct.** **Cannot be fully cleared yet**: the CK JS202011CQN switch's real throw-to-pole pairing is unverified against any document (datasheet 403s on every automated fetch attempted) — a wrong pairing would silently invert the interlock. Gated by Task 14 acceptance check 8 (switch ON + USB in ⇒ charge current must read zero). Do not treat this row as closed until that bench measurement exists. |
| 2 | ADXL354 supply comes from `+3V0REF`, not from `+5V5` or `VBAT`. | `tests/test_netlist.py::test_accelerometer_runs_from_the_precision_reference_not_the_rail` — a node-level check (not a name-membership check) asserting pins 11 (`VSUPPLY`), 5 (`VDDIO`), and 7 (`STBY`) of whichever component has `Value == "ADXL354C"` all read `+3V0REF`. Ran this session: **passed**. | **Pass.** |
| 3 | Averaging capacitors are identical across all three axes, in whichever solder-select position is populated. | `hardware/shook/shook-bom.csv` line 9: `C23,C27,C31` — a single grouped row (one 2.2 µF/5% film part per axis) spans exactly the three axis references. If the three axes were not identical in value/footprint/tolerance, `kicad-cli` would have split them into separate rows — it didn't. Note: this is a *rework-discipline* requirement, not a schematic-enforced one — a technician could in principle populate one axis with a different alternate (0.56 µF or 12 µF) by mistake; the on-sheet "ALL THREE AXES MUST SWITCH TOGETHER" annotation (confirmed present in `detector.kicad_sch`) is what a real rework has to honor. Orthogonal to both physical jumpers (`JP1` RANGE, `JP2` FS gain) — neither touches this bank. | **Pass, at the as-shipped position (2.2 µF/200 ms).** The 12 µF/1 s alternate has an unverified physical footprint — see §6. |
| 4 | High-pass component values are identical across all three axes. | `shook-bom.csv` lines 29 and 7: `R14-R19` (169 kΩ, 1%, 6 refs = R1+R2 × 3 axes) and `C15-C20` (0.47 µF, 5%, 6 refs = C1+C2 × 3 axes) are each a single grouped row spanning all three axes' components. | **Pass.** |
| 5 | Combiner resistor ratios give 0.544 and 0.385 within 1%. | Netlist query (this session) confirms `R33` (140 kΩ) wired `SUMV`↔`COMB_AVG` and `R32` (100 kΩ) wired `MAXV`↔`COMB_AVG`, both tolerance `1%` in the BOM. (`Ra`/`Rb` below are `gen_shook_detector.py`'s own algebra labels for these two resistors, `R32`/`R33` respectively — confirmed by generator source order and by the generated schematic, not guessed.) Nominal realization, recomputed this session: α=Rb/(Ra+Rb)=0.583333, β=Ra/(Ra+Rb)=0.416667; a_actual=α×0.929=0.54192 (target 0.544, **−0.38%**), b_actual=β×0.929=0.38708 (target 0.385, **+0.54%**). | **Pass** — both within 1% of target, on the nominal (exact-value) realization. Note for the signer: this does not by itself bound the *worst-case* deviation once the resistors' own ±1% manufacturing tolerance is stacked on top of the ±0.4–0.5% quantization error above — that combined worst case (~2.5%) is still comfortably inside the combiner's much looser ±7.4% overall accuracy budget (spec §4.4), so it is not a functional problem, but it is a different claim than "within 1%" read literally. |
| 6 | Pedestal divider lands on 0.250 V from `+3V0REF`. | Netlist query (this session): `R37` (11.0 kΩ, 1%) wired `+3V0REF`↔`PEDREF`; paired with `R_pedlo`=1.0 kΩ (1%) `PEDREF`↔`AGND` (ratio 1/12). `detector.kicad_sch`'s own annotation computes the loaded result exactly: 0.2499 V (−0.11 mV / −0.04%) after accounting for the downstream 1.0 MΩ/1.0 MΩ averaging network's loading on `PEDREF`'s own ~917 Ω Thevenin source. | **Pass.** |
| 7 | Output has 100 Ω series and clamp diodes at the BNC. | Netlist query (this session): `R45` (100 Ω, 1%) wired `BUF_OUT`↔`SHOOK_OUT`; `D5` (BAT54S) pins: A=`AGND`, K=`+5V5`, COM=`SHOOK_OUT` — clamps `SHOOK_OUT` between the rails at the connector, matching spec §4.5. `J3` (BNC) center pin also on `SHOOK_OUT`. | **Pass.** |
| 8 | Output filter is in the signal path, not bypassed. | Netlist query (this session), traced the full chain: `OUT_SUM` (Stage 3b output) → `R41`/`R43` (the 2-pole low-pass filter's own input resistors) → `OUT_FILT` (filter output, also the buffer's `+in`) → buffer (`U11` unit 4) → `BUF_OUT` → `R45` (100 Ω) → `SHOOK_OUT`. No net bypasses `OUT_FILT` — the filter sits inline, not in parallel with a direct path. | **Pass.** |
| 9 | No net in the forbidden digital set from Task 8. | `tests/test_netlist.py::test_no_digital_or_mcu_nets_crept_in` — checks the full net set against `{"SCL", "SDA", "SWDIO", "SWCLK", "MISO", "MOSI", "SCK", "UART_TX", "UART_RX"}`. Ran this session: **passed**. | **Pass.** |
| 10 | **Every indicator is on the experimenter-facing side of the floorplan — reworded, see note.** *Cannot be evaluated as written: `hardware/shook/floorplan.md` and `shook.kicad_pcb` don't exist yet — that's Task 10, which comes after this one.* What **can** be checked now: every indicator component (3 gauge LEDs, charge-status LED, USB-connected LED, TEST button) is placed exclusively on `indicators.kicad_sch`, and the constraint itself is recorded as an explicit, grep-confirmed on-sheet text block for Task 10 to inherit. | Grepped the generated sheet directly (this session): `"ALL INDICATORS FACE THE EXPERIMENTER. NONE FACE THE ANIMAL..."` is present, verbatim, in `hardware/shook/sheets/indicators.kicad_sch`. | **Pass at the schematic-intent level only.** This row must be re-checked against the real placed board once Task 10 exists — do not read this signature as confirmation of a physical floorplan, because none exists yet. |
| 11 | **ADXL354 pin-1 handedness confirmed against at least two of ADI's own published artifacts, which must agree with each other.** ADI's Figure 6 (Pin Configuration) and Figure 80 (PCB Footprint Pattern) disagree on which corner carries pin 1. Task 3 resolved in favour of Figure 6 and documented the reasoning in `hardware/README.md`'s "Pin 1 orientation" section — but this is a **topology risk, not a tolerance risk**: if the resolution is wrong the footprint is mirrored, every terminal lands on the wrong pad, and the board is internally consistent either way. `self_check()` only verifies the footprint against its own `PIN_POSITIONS` table; `kicad-cli sch erc`, `pcb drc` and every one of this project's 38 passing tests are blind to it — none compares a footprint to the datasheet. **To clear this row**, use two of: the `EVAL-ADXL354`/`EVAL-ADXL355` board design files and assembly drawing (user guide **UG-1030**), ADI's own symbol/footprint download from the product page, or the `E-14-1` **STEP model** diffed against `ADXL354_LCC14.kicad_mod`. These are more authoritative than either datasheet figure because they are the vendor's own resolution of its own ambiguity. If they favour Figure 80, negate `x` on **all 14** entries in `PIN_POSITIONS` (`hardware/gen/gen_wl_shook_footprints.py`) — not just the 8 tagged `"col"`, which breaks pin-adjacency at all four corners (1.27–1.77 mm gaps would open to 4.167 mm) — regenerate, and re-check. | **Corrected 2026-08-15: this no longer requires a purchased sample.** An earlier revision made a physical part the only thing that could clear it, which put routing, fab and assembly behind a purchase order for no good reason. A mainstream part from a major manufacturer is exhaustively documented. Still unsigned until the two artifacts are actually consulted. | **BLOCKING for layout** — but clearable today, from documents. |

---

## 6. Open items carried forward, not resolved here

Several prior tasks disclosed residual uncertainties that remain genuinely open. Listed here so
this review doesn't quietly step past them — none of these are new findings, and none contradict
anything above; they're the honest state of the design as of this sign-off.

1. **Switch throw-pairing (row 1)** — the CK JS202011CQN's real throw-to-pole correspondence is
   unverified against any document. Gated by Task 14 acceptance check 8.
2. **ADXL354 pin-1 handedness (row 11)** — blocking, see above.
3. **MSOP-8 vs. "SOIC or TSSOP" literalism** (§3) — an interpretive question `part-selection.md`
   raised and left for a human/controller to confirm. Signing this document is, among other
   things, confirming that reading is what was intended.
4. **The 12 µF/1 s averaging-capacitor alternate has an unverified physical footprint.**
   `gen_shook_detector.py`'s own module docstring flags this: the current placeholder footprint
   (`FOOTPRINT_C_FILM`, shared with the smaller two positions and with the frontend's own 0.47 µF
   caps) is not asserted correct at 12 µF — a real film capacitor at that value is markedly
   larger. Not a defect in the *as-shipped* BOM (only the 2.2 µF/200 ms position is populated),
   but a real gap if this alternate is ever built.
5. **Gauge threshold voltages are still explicitly provisional** (indicators sheet, fix round 1).
   The three thresholds (3.90 V / 3.70 V / 3.50 V targets) follow a reasoned discharge-curve
   rationale rather than an even quartering, but no cell part number has been ordered yet, so
   there is still no real discharge curve to fit against. Recomputing against a real cell's own
   datasheet curve is booked as a Task 13 procurement follow-up — the on-sheet annotation
   (`"STILL PROVISIONAL until a cell is actually chosen"`, confirmed present) says so explicitly.
6. **MCP6004's electrical specs (Microchip DS20001733L) are search-corroborated, not
   independently read from a primary PDF this project.** High confidence (five independent
   sources agree, and the part's pin *structure* — the thing that actually matters for wiring —
   was read directly from the installed KiCad library, not from any datasheet). Named because it
   is a lower confidence class than the ADXL354's or LTC1966's own primary-sourced numbers.
7. **`hardware/procurement-check.md` does not exist** (§4) — the plan's own Task 0 Step 4
   deliverable was never produced. Every stock/price/lead-time cell on this BOM is open because
   of this, not because of anything Task 9 failed to do.
8. **Minor, non-blocking, found and deliberately not fixed**: two BOM lines represent the same
   real 1 µF ceramic capacitor split across two rows (`"1uF"` — frontend/power sheets — vs.
   `"1.0uF"` — detector sheet's input coupling cap) purely because of inconsistent value-string
   formatting between generators, not because they're different parts. Harmless for procurement
   (a human combining the two counts still orders the right total), out of this task's scope to
   normalize (it would mean editing already-locked schematic Value text across three files for a
   cosmetic gain), and named here rather than silently left for a future reader to puzzle over.

---

## 7. Sign-off

**Do not proceed to Task 10 (layout) without this section completed by a person**, per the plan's
own explicit instruction. Row 11 (ADXL354 pin-1 handedness) is blocking regardless of every other
row's status — a "pass" below does not override it.

| Field | Value |
|---|---|
| Reviewer name | _____________________________ |
| Date | _____________________________ |
| Rows 1–10: reviewed and understood | ☐ Yes ☐ No — see notes |
| Row 11: pin-1 handedness confirmed against two of ADI's own published artifacts (UG-1030 eval-board files / ADI footprint download / E-14-1 STEP), which agree | ☐ Yes, matches Figure 6 as implemented ☐ No, mirror required (see row 11) ☐ Not yet performed |
| §3's MSOP-8-vs-TSSOP reading confirmed as intended | ☐ Yes ☐ No |
| §2's detector averaging-bank film-capacitor tolerance (5%, inferred by analogy, not independently sourced from `task-6-brief.md`) confirmed as intended — this value sets the averaging bank's 200 ms time constant, which must match across all three axes; if the inference is wrong, it will surface at Task 14 only as three disagreeing spin-test readings (the kind of symptom a reviewer would reasonably chase as a calibration problem, not a procurement one), and costs the same 4–6 week respin as any other undetected Global Constraint miss | ☐ Yes ☐ No |
| Cleared to proceed to Task 10 | ☐ Yes ☐ No — blocked on: _____________________________ |
| Notes | |
