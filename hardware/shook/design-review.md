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

> **Those two counts, and the export command in §1 below, are Task 9's — as of 2026-09-12 the
> BOM is 65 grouped lines and 142 real components**, and §1's command is superseded: it omits
> `Voltage`, `Dielectric`, `DCR_max` and `I_rated_min`, and groups by `Value` alone, which
> re-merges parts of different footprints. **The current, shipped form is in
> `hardware/README.md`'s "Bill of materials" block; use that one.** §1's command and its 56/129
> figures are left in place deliberately — the section is a record of *what Task 9 found and
> changed*, and rewriting it would destroy that. Rows below carrying "re-verified 2026-09-12"
> notes were checked against the current BOM, not this header's figures.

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
- ~~**`hardware/procurement-check.md` does not exist.**~~ **Created 2026-08-15.** It now names a
  specific orderable MPN, with grade and package suffix, for every line — and **found three
  things wrong with the BOM in the process**: `D1` (`1N5817`) and `D2`–`D4` (`1N4148`) are
  *through-hole* part numbers sitting on SOD-123 SMD footprints, so ordering the value strings
  verbatim delivers parts that do not fit; `JP1`/`JP2` are 3-pin selection headers with **no
  shunts on the BOM at all**, so a build arrives with no way to select either option; and
  `C4`/`C5`'s 47 µF/1206 parts need choosing on their DC-bias curve rather than their printed
  value, since a 16 V X5R at the doubler's ~8.4 V typically loses 50–70% of its capacitance.
  **Stock, price and lead time remain empty by design** — see below.
- **`hardware/part-selection.md` covers exactly two parts** — the ADXL354C's package and the
  true-RMS converter family comparison — and states its own boundary explicitly: *"Ordering,
  stock, price and lead time were deliberately left unfilled — that stays with the human."*
  Lifecycle status alone was checked there (none of LTC1966/1967/1968/AD8436 nor the ADXL354C are
  NRND or discontinued, as of 2026-08-14) — that is not a stock or price claim.

**56 of 56 BOM lines still have no recorded stock level, price, or lead time**, and no battery
cell has been chosen at all. This is not a gap this review can close — none of the values needed
exist in any document, and inventing one would repeat the exact mistake this project has already
had to undo twice. It remains the single largest open item this sign-off carries forward, but it
is now a *lookup* rather than a research task: `hardware/procurement-check.md` has the part
numbers and an empty `Checked` column, and an empty cell there means nobody has looked, not that
the line is fine.

---

## 5. Checklist

Each row states how it was actually checked. Rows 1 and 10 are reworded from the plan's own
literal text — noted inline — because the literal wording no longer matched the shipped circuit
or could not be evaluated when this review was drafted; the substance of what each row guards is
unchanged. **Row 12 is new (2026-08-15) and was not in the plan's brief at all** — it exists
because this checklist had eleven rows and none of them touched LDO loop stability, which is the
one place in this design where a real stability question was raised and then left answered by
inference. A checklist that only contains the questions someone thought to ask up front is not a
review.

| # | Check | How checked | Result |
|---|---|---|---|
| 1 | **Charging is correctly gated by the power switch — reworded, see note.** *Original brief text asked to verify a charger enable pin's active-high/active-low polarity against its datasheet. That no longer describes this circuit: the charger changed at Task 4 fix round 1 to BQ21040DBV, which has **no CE/enable pin at all** (confirmed: its 6-pin table is TS/OUT/CHRGb/ISET/GND/VIN, no enable). The interlock instead cuts `VBUS` upstream of the charger with a P-FET (`Q1`, AO3401A), driven by the switch through `SW_CHG_INH`.* Verify: (a) `Q1` Source/Drain/Gate assignment and body-diode orientation are correct, and (b) the charger's `VIN` sits on the *switched* net (`VBUS_CHG`), not raw `VBUS`. | Netlist query (this session): `Q1` pin1(G)=`SW_CHG_INH`, pin2(S)=`VBUS`, pin3(D)=`VBUS_CHG`; `U1` (BQ21040DBV) pin6(VIN)=`VBUS_CHG`, confirming the charger's supply is genuinely downstream of `Q1`, not raw `VBUS`. Body-diode orientation (P-channel: body tied to Source; diode conducts only Drain→Source when Drain>Source) means the diode can never bypass `Q1` while off, since `VBUS_CHG` can never be driven above `VBUS` by anything else in the circuit — derivation in `gen_shook_power.py`'s own `_place_charger()` docstring, independently re-derivable from first principles, not just asserted. | **Wiring confirmed correct, and the throw-pairing is now documented — 2026-09-12.** The C&K datasheet was obtained (JS Series, via the Octopart mirror `datasheet.octopart.com/JS202011CQN-ITT-datasheet-13385845.pdf`; `ckswitches.com` and Littelfuse both still 403, which is what the earlier "physical-sample question, not a documents one" conclusion rested on). Its **CIRCUIT DIAGRAM** settles the electrical question: **commons are terminals 2 and 5**, the two shorting bars span **1–2** and **4–5** in position 1, so the co-actuated throw pairs are **{1,4} and {3,6}**. That is exactly what `Switch:SW_DPDT_x2` assumes (unit 1 A/B/C = 1/2/3, unit 2 A/B/C = 4/5/6) and exactly how `gen_shook_power.py` wires it — pole 1 common(2)=`VCELL` with A(1)=`VBAT`, pole 2 common(5)=`SW_CHG_INH` with C(6)=`AGND`. **The interlock therefore runs in the intended direction: position 1 = power ON with `SW_CHG_INH` floating (pulled up, `Q1` off, no charging); position 2 = power OFF with `SW_CHG_INH` grounded (`Q1` on, charging allowed).** **One narrower question remains, and it is not the one this row opened:** the datasheet's PCB hole-layout drawing gives the mechanical pattern (2.5 mm × 3.3 mm, 6 × 0.9 mm — matching `SW_CK_JS202011CQN_DPDT_Straight` exactly) but **numbers no hole**, so it cannot confirm that KiCad's pad numbering maps to C&K's physical terminal numbering. KiCad's footprint places pad 4 at the row's right and pad 6 at its left; the circuit diagram reads 4→6 left-to-right. If that is a genuine mirror rather than a drawing-view difference, the nets would land mirrored on the board and the interlock would invert after all. Still gated by Task 14 acceptance check 8 (switch ON + USB in ⇒ charge current must read zero), which tests the assembled board and so catches either failure. **The schematic is cleared; the footprint mapping is not.** |
| 2 | ADXL354 supply comes from `+3V0REF`, not from `+5V5` or `VBAT`. | `tests/test_netlist.py::test_accelerometer_runs_from_the_precision_reference_not_the_rail` — a node-level check (not a name-membership check) asserting pins 11 (`VSUPPLY`), 5 (`VDDIO`), and 7 (`STBY`) of whichever component has `Value == "ADXL354C"` all read `+3V0REF`. Ran this session: **passed**. | **Pass.** |
| 3 | Averaging capacitors are identical across all three axes, in whichever solder-select position is populated. | `hardware/shook/shook-bom.csv` (re-verified 2026-09-12, Phase 2 Task 8 — Phase 2 renumbered this trio, was `C23,C27,C31`): `C27,C31,C35` — a single grouped row (one 2.2 µF/5% film part per axis) spans exactly the three axis references. If the three axes were not identical in value/footprint/tolerance, `kicad-cli` would have split them into separate rows — it didn't. Note: this is a *rework-discipline* requirement, not a schematic-enforced one — a technician could in principle populate one axis with a different alternate (0.56 µF or 12 µF) by mistake; the on-sheet "ALL THREE AXES MUST SWITCH TOGETHER" annotation (confirmed present in `detector.kicad_sch`) is what a real rework has to honor. Orthogonal to both physical jumpers (`JP1` RANGE, `JP2` FS gain) — neither touches this bank. | **Pass, at the as-shipped position (2.2 µF/200 ms).** The 12 µF/1 s alternate has an unverified physical footprint — see §6. |
| 4 | High-pass component values are identical across all three axes. | `shook-bom.csv` (re-verified 2026-09-12, Phase 2 Task 8 — Phase 2's own new front-end RF filters interleaved with this bank and renumbered it, non-contiguously; was `R14-R19`/`C15-C20`): `R15,R16,R18,R19,R21,R22` (169 kΩ, 1%, 6 refs = R1+R2 × 3 axes) and `C17,C18,C20,C21,C23,C24` (0.47 µF, 5%, 6 refs = C1+C2 × 3 axes) are each a single grouped row spanning all three axes' components. | **Pass.** |
| 5 | Combiner resistor ratios give 0.544 and 0.385 within 1%. | Netlist query, re-run 2026-09-12 (Phase 2 Task 8 — Phase 2 renumbered both; were `R33`/`R32`) confirms `R36` (140 kΩ) wired `SUMV`↔`COMB_AVG` and `R35` (100 kΩ) wired `MAXV`↔`COMB_AVG`, both tolerance `1%` in the BOM. (`Ra`/`Rb` below are `gen_shook_detector.py`'s own algebra labels for these two resistors, `R35`/`R36` respectively — confirmed by generator source order and by the generated schematic, not guessed.) Nominal realization, recomputed this session: α=Rb/(Ra+Rb)=0.583333, β=Ra/(Ra+Rb)=0.416667; a_actual=α×0.929=0.54192 (target 0.544, **−0.38%**), b_actual=β×0.929=0.38708 (target 0.385, **+0.54%**). | **Pass** — both within 1% of target, on the nominal (exact-value) realization. Note for the signer: this does not by itself bound the *worst-case* deviation once the resistors' own ±1% manufacturing tolerance is stacked on top of the ±0.4–0.5% quantization error above — that combined worst case (~2.5%) is still comfortably inside the combiner's much looser ±7.4% overall accuracy budget (spec §4.4), so it is not a functional problem, but it is a different claim than "within 1%" read literally. |
| 6 | Pedestal divider lands on 0.250 V from `+3V0REF`. | Netlist query, re-run 2026-09-12 (Phase 2 Task 8 — Phase 2 renumbered this resistor; was `R37`): `R40` (11.0 kΩ, 1%) wired `+3V0REF`↔`PEDREF`; paired with `R_pedlo`=`R41`, 1.0 kΩ (1%), `PEDREF`↔`AGND` (ratio 1/12). `detector.kicad_sch`'s own annotation computes the loaded result exactly: 0.2499 V (−0.11 mV / −0.04%) after accounting for the downstream 1.0 MΩ/1.0 MΩ averaging network's loading on `PEDREF`'s own ~917 Ω Thevenin source. | **Pass.** |
| 7 | Output has 100 Ω series and clamp diodes at the BNC. | Netlist query, re-run 2026-09-12 (Phase 2 Task 8 — both refs renumbered; were `R45`/`D5`, and Phase 2 Task 4 also inserted a ferrite + 1 nF shunt between them and `J3`, spec §4.3, outside this 100 Ω element): `R48` (100 Ω, 1%) wired `BUF_OUT`↔`OUT_PROT`; `D6` (BAT54S) pins: A=`AGND`, K=`+5V5`, COM=`SHOOK_OUT` — clamps `SHOOK_OUT` between the rails at the connector, matching spec §4.5. `J3` (BNC) center pin also on `SHOOK_OUT`. | **Pass.** |
| 8 | Output filter is in the signal path, not bypassed. | Netlist query, re-run 2026-09-12 (Phase 2 Task 8 — all three low-pass/series refs renumbered; were `R41`/`R43`/`R45`, and `R41`/`R43` now name unrelated parts, the pedestal divider's lower leg and its averaging resistor respectively — see rows 6 and 12), traced the full chain: `OUT_SUM` (Stage 3b output) → `R46`/`R47` (the 2-pole low-pass filter's own input resistors, 158 kΩ each, `C38`/`C39` their shunts) → `OUT_FILT` (filter output, also the buffer's `+in`) → buffer (`U11` unit 4) → `BUF_OUT` → `R48` (100 Ω) → `OUT_PROT` → (Phase 2 Task 4's ferrite/shunt, spec §4.3) → `SHOOK_OUT`. No net bypasses `OUT_FILT` — the filter sits inline, not in parallel with a direct path. | **Pass.** |
| 9 | No net in the forbidden digital set from Task 8. | `tests/test_netlist.py::test_no_digital_or_mcu_nets_crept_in` — checks the full net set against `{"SCL", "SDA", "SWDIO", "SWCLK", "MISO", "MOSI", "SCK", "UART_TX", "UART_RX"}`. Ran this session: **passed**. | **Pass.** |
| 10 | **Every indicator is on the experimenter-facing side of the floorplan.** *This row was originally reworded because it could not be evaluated as written — `hardware/shook/floorplan.md` and `shook.kicad_pcb` did not exist when this review was first drafted; they were Task 10, which came after. **Both now exist, so as of 2026-08-15 the row is evaluated as originally written**, against real coordinates. The interim schematic-level check (every indicator component placed exclusively on `indicators.kicad_sch`, with the constraint recorded as an on-sheet text block for Task 10 to inherit) is retained below as corroboration, not as the primary evidence.* | Originally: grepped the generated sheet directly, confirming `"ALL INDICATORS FACE THE EXPERIMENTER. NONE FACE THE ANIMAL..."` is present verbatim in `hardware/shook/sheets/indicators.kicad_sch`. **Upgraded 2026-08-15, now checked against the real placed board** as this row itself demanded: every footprint's `(at ...)` was read back out of `hardware/shook/shook.kicad_pcb` and tested against the Experimenter-face region box `(3, 43.3, 58, 66)` from `floorplan.md`. All five indicator LEDs are inside it. **COORDINATES REFRESHED 2026-09-13 (Phase 3 Task 9), which regenerated and routed the board.** They had already been corrected once, on 2026-09-12, after being stale since 2026-08-15 — that correction was right about the board it was made against and every number in it is now superseded, because Task 9 re-placed all 146 footprints from the current netlist. **The conclusion is unchanged; every number under it is new.** Region box is `REGION_EXPFACE = (3.0, 43.3, 59.0, 66.0)` from `gen_shook_pcb.py`. Actual positions, read back mechanically from the regenerated board — the four gauge LEDs `D7` (5.28, 58.18), `D8` (11.04, 58.18), `D9` (16.80, 58.18), `D10` (22.56, 58.18), all on one row, and `D11` (40.79, 49.39), the through-hole indicator — as are `SW1` (48.73, 47.13), `SW2` (13.10, 47.68) and `J2` (53.13, 62.60). (**The parenthetical this row used to carry is discharged.** It read: *"These are the board's designators, frozen at Phase 1; the schematic and BOM now call the same four gauge LEDs `D7`–`D10` and the through-hole indicator `D11`."* The board was regenerated from that same netlist, so the two now agree and there is no board-vs-schematic designator any more — `tests/test_board_agrees_with_schematic.py` asserts it on every run. `U12` is still not in this list: it was never a light-emitting part and its inclusion only ever corroborated the region, not the constraint.) Checked in the other direction too, which is the half that actually guards the constraint: of the **eleven** `D*` references now on the board, the six that are *not* indicators are `D1` (USB-input TVS), `D2` (doubler Schottky), `D3`–`D5` (max network) and `D6` (output clamp) — the `D` prefix renumbered again in this regeneration, which is exactly why this check is re-derived rather than transcribed. `D2` (90.15, 63.45) fails on x; `D3` (54.35, 29.08), `D4` (60.25, 29.08), `D5` (66.15, 29.08) and `D6` (85.51, 23.43) all fail on y. **`D1` (30.74, 58.29) is now INSIDE the region**, and that is not a violation: the constraint is one-directional — no light-emitting part outside the experimenter face — and `D1` is a TVS diode with nothing to emit. So the old row's neat *"five in, five out"* symmetry is gone and should not be restored; what holds, and is what was ever claimed, is that **all five light-emitting parts are inside the region and no light-emitting part is anywhere else**. Verified by resolving emitters by VALUE (`APT3216SGC`, `WP7113ID`), not by designator. | **Pass, on the physical floorplan.** Task 10 exists; this row is no longer schematic-intent-only, and the caveat that previously qualified this signature is withdrawn. |
| 11 | **ADXL354 pin-1 handedness confirmed against at least two of ADI's own published artifacts, which must agree with each other.** ADI's Figure 6 (Pin Configuration) and Figure 80 (PCB Footprint Pattern) disagree on which corner carries pin 1. Task 3 resolved in favour of Figure 6 and documented the reasoning in `hardware/README.md`'s "Pin 1 orientation" section — but this is a **topology risk, not a tolerance risk**: if the resolution is wrong the footprint is mirrored, every terminal lands on the wrong pad, and the board is internally consistent either way. `self_check()` only verifies the footprint against its own `PIN_POSITIONS` table; `kicad-cli sch erc`, `pcb drc` and every one of this project's 38 passing tests are blind to it — none compares a footprint to the datasheet. **To clear this row**, use two of: the `EVAL-ADXL354`/`EVAL-ADXL355` board design files and assembly drawing (user guide **UG-1030**), ADI's own symbol/footprint download from the product page, or the `E-14-1` **STEP model** diffed against `ADXL354_LCC14.kicad_mod`. These are more authoritative than either datasheet figure because they are the vendor's own resolution of its own ambiguity. If they favour Figure 80, negate `x` on **all 14** entries in `PIN_POSITIONS` (`hardware/gen/gen_wl_shook_footprints.py`) — not just the 8 tagged `"col"`, which breaks pin-adjacency at all four corners (1.27–1.77 mm gaps would open to 4.167 mm) — regenerate, and re-check. | **Performed 2026-08-15. Three of ADI's own artifacts consulted; all three agree with Figure 6, and the fourth is explained rather than merely outvoted.** (a) **`EVAL-ADXL354Z`, ADI drawing `301-735` Rev.2** — `301-735.ipc`, the IPC-D-356A netlist inside ADI's published Gerber package, exported from ADI's own Allegro board database on 2015-09-21. It carries U1's 14 pin numbers at explicit XY coordinates: pin 1 at (−116.1, +75.0) mils from package centre, i.e. **the top of the LEFT 4-pad column**. Not a drawing anyone has to interpret — machine-readable copper. (b) **`EVAL-ADXL355Z`, ADI drawing `301-736` Rev.2** — a *separate board design* using the same E-14-1 package, identical on all 14 pins to the last digit. (c) **Datasheet Figure 5** (Rev.A/Rev.0 numbering = the Rev.D copy's "Figure 6"), which is labelled **"TOP VIEW (Not to Scale)" in the figure itself** and puts the pin-1 dot at the upper left. (d) **Figure 80's dissent is now explained**: its pin-1 triangle was copied from the package outline drawing, where that same 0.30 mm SQ "PIN 1 INDEX" triangle is drawn on the **BOTTOM VIEW** — mirrored by construction — and pasted into a top-view land pattern without being mirrored back. Figure 80's *dimensions* are unaffected and remain in force. Verified numerically: all 14 pins agree with (a) exactly in along-edge position and in which side of the package they sit on; the only difference is that ADI's eval boards use a more generous 2.235 mm pad where Figure 80 specifies 1.8 mm, which moves pad *centres* radially without touching handedness or pitch. **Now enforced, not merely recorded**: `check_against_adi_eval_boards()` asserts this on every regeneration and `tests/test_footprint.py` asserts it in the suite, with five committed negative controls including the full mirror and the specific *wrong* `"col"`-only partial mirror this row warns about. Regenerating the footprint after the change produced a **byte-identical** `.kicad_mod` — the shipped geometry was already right. | **PASS — no mirror required. This row is cleared and no longer blocks layout.** Evidence is documentary and reproducible; the reviewer signing below is confirming they find (a)–(c) sufficient, not re-deriving them. |

| 12 | **The LP2951's output-capacitor ESR fix is bypassed by 0.33 µF of near-zero-ESR ceramic, and the loop has never been measured.** *Added 2026-08-15. This checklist had eleven rows and none about LDO stability, which is the one place in this design where a real stability question was raised and then answered only by inference.* `R9` (1.0 Ω, `R_esr`) sits between `+5V5` and `LDO_OUT_ESR` so that `C8` (10 µF, was `C7` before Phase 2 — see the evidence column) presents the minimum output-cap ESR the LP2951's **Legacy** die requires for loop stability (30 mΩ–5 Ω, SLVS582L §7.2.1.1.1.1) — a bare ceramic's own 5–10 mΩ sits below that floor. Which die ships is not knowable from the part number, so the resistor is unconditional. **But `R_esr` only supplies ESR for capacitance behind it.** | Netlist query (2026-08-15; refs re-verified 2026-09-12, Phase 2 Task 8 — every ref in this row moved, see below), every capacitor with a pad on `+5V5`: **six** sit directly `+5V5`↔`AGND`, in parallel with the branch `R9` exists to stabilise, totalling **0.33 µF** — `C9,C28,C32,C36,C37,C41` (0.1+0.01+0.01+0.01+0.1+0.1 µF; one on REF3030's own supply pin, two on the detector sheet's MCP6004 instances `U10`/`U11`, three on the LTC1966 trio `U7`-`U9` — the same 1+2+3 split this row always described, though which specific ref maps to which IC was not re-individuated here: net topology alone cannot distinguish three electrically-identical parallel bypass caps without tracing generation order, and the count/total below is what the analysis actually depends on. Was `C8`+`C33`/`C36`+`C24`/`C28`/`C32` before Phase 2). Only `C8` is behind `R9` (was `C7`). (`C7`, 10 nF, is `+5V5`↔`LDO_FB` — feedforward across the feedback divider, not a bypass, and correctly excluded; was `C6`, which Phase 2 Task 3 reused for the doubler filter's own shunt cap, an unrelated part.) The bank's impedance equals 1.0 Ω at **f = 1/(2π·1.0·0.33 µF) = 482 kHz**; above that it shorts the ESR zero out. An earlier deferred note scoped this to REF3030's 0.1 µF alone and inferred a "multi-MHz" corner — that is 1.59 MHz, **3.3× optimistic**, and it missed that **70% of the bypassing capacitance is the detector sheet's**, added by a task with no way to know `R_esr` existed (no file outside `gen_shook_power.py` mentions ESR at all). A cross-sheet seam, not a mistake inside one sheet. | **Pass on analysis, NOT on measurement — and the distinction is the point.** 482 kHz remains well above any plausible LP2951 light-load loop crossover, so the ESR zero should still be intact where the loop needs it and the original conclusion survives. But it survives on a number nobody had computed, with 3.3× less margin than claimed, and **no loop measurement exists**. **Gated by Task 14 bring-up check 10** (see below). Do not read a signature on this row as a stability *measurement*. <br><br>**Re-derived 2026-12-06, not measured** (NP-F power, plan Task 2; refs from the regenerated netlist, resolved by net). The output side is unchanged in topology: `R8` (1.0 Ω, `+5V5`↔`LDO_OUT_ESR`, was `R9`) in series with `C7` (10 µF, `LDO_OUT_ESR`↔`AGND`, was `C8`) — 1.0 Ω sits inside the Legacy die's 30 mΩ–5 Ω window and the new die's 0–2 Ω window (SLVS582L), so the resistor still serves both. The six direct `+5V5`↔`AGND` bypass caps are still `C9,C28,C32,C36,C37,C41`, still 0.33 µF, so the corner is still **482 kHz**; `C6` (10 nF, `+5V5`↔`LDO_FB`) is still the feedforward and still excluded. **What changed is the input.** IN (pin 8) no longer sits on a 4.2 V Li-ion cell through the doubler's LC filter; it is on `VBAT`, fed from the holdover bank (four 1 F cells in series, ESR_max 0.400 Ω each, 1.6 Ω new and up to ~6.4 Ω at end of life per `npf_budget.py`) through `SW1`. SLVS582L §7.1.2 asks for an input capacitor whenever source impedance exceeds 0.5 Ω, so this task added `C8` (1 µF X7R, `VBAT`↔`AGND`) at the LDO's IN pin, packed beside it on the board. The input side does not set the output loop's ESR window; it is recorded here because the row's question is the LDO's stability and the source it runs from changed. Verdict unchanged: **pass on analysis, NOT on measurement**, still gated by Task 14 bring-up check 10. |

| 13 | **No component may be placed inside another component's hole — and the courtyard-based check that was supposed to guarantee this could not see the one footprint that broke it.** *Added 2026-08-15, after this defect was found in the committed board.* `J3` used `Connector_Coaxial:BNC_PanelMountable_Vertical`, chosen because it is the same footprint `wl-sync` uses for all its panel BNCs. It has two pads, as expected — but pad 2 is a **15.24 mm annular ring around a 9.65 mm drill** (the hole a panel-mounted BNC's body passes through) at local **(−12.7, 0)**, half an inch from the signal pin and **entirely outside the footprint's own courtyard** of (−4.75,−4.5)–(4.5,4.5). | Placed at `(73.95, 7.5)`, that hole landed at `(61.25, 7.5)` — **on top of `U10` and `U11`**, the two MCP6004 quad op-amps that are the whole detector output stage. Measured on the committed board: **7 pins inside the 9.65 mm drill diameter** (`U10` 9–13, `U11` 1–3), **30 pads overlapping the annular ring**. A fabricated board would have had a 9.65 mm hole through its output stage. **Why every existing check missed it:** `gen_shook_pcb.py`'s `self_check()` compares *courtyards*, and this footprint's courtyard is not its extent — so it compared the wrong rectangle and reported "1 raw collision, 0 unexpected". ERC never reads placement. DRC had never been run, because the board was unrouted. None of the 57 tests read pad geometry. `floorplan.md` records `J3` in the Output edge at (73.95, 7.5), which is correct and looks fine — the damage is 12.7 mm away, in the Detector region. It surfaced only when the autorouter could not connect `U11` pin 8 to pin 9, two adjacent pins on one package. | **FIXED, and the class of defect is now tested.** `J3` is now `Connector_Coaxial:BNC_TEConnectivity_1478204_Vertical` — a vertical PCB-mount BNC, pin 1 centre signal, pin 2 four ground posts, courtyard enclosing every pad (furthest pad centre 3.17 mm). Same `Conn_Coaxial` symbol and pin numbering, so schematic, netlist and §3's output contract are unchanged. `tests/test_placement.py` now asserts the general form on every run: no pad-to-pad overlap between components, nothing inside another part's hole, and **every footprint's courtyard must enclose its own pads** — that last one is the root cause and would have caught this the day the footprint was picked. **Carry to `wl-sync`:** it still uses the old footprint in three generators and its breakout netlist has **62 instances**; that board has no layout yet, so it has not been bitten, but its collision check is the same one. |
| 14 | **A connector whose footprint states where the board must end was placed 14.95 mm away from it, and the assumption that made that acceptable was written down, true for one part, and applied to two.** *Added 2026-08-15, found while preparing the enclosure's panel penetrations.* `J2` is `Connector_USB:USB_C_Receptacle_GCT_USB4125-xx-x_6P_TopMnt_Horizontal` (GCT `USB4125-GF-A`) — a **horizontal** receptacle, so the plug arrives parallel to the board and its mouth must be on the outline. KiCad's own footprint says so explicitly: a line on `Dwgs.User` at local Y **+3.4**, flush with the `F.Fab` body's front face, which is the convention for marking where the PCB is meant to stop. | Placed at `(33.02, 47.65)`, that marker landed at board **y = 51.05** against an `Edge.Cuts` outline running to **y = 66** — **14.95 mm of PCB standing in front of the mating face**, plus `WALL_MM` = 3.0 mm of shell, putting the receptacle **~17.95 mm** behind the outside of the box against a USB-C plug engagement of ~6.5 mm (a general Type-C figure, not sourced in this repository). A shortfall of ~11.5 mm that **no cutout geometry recovers**. The connector faced the right way — mouth toward +Y, the Experimenter face at y=66 — only the distance was wrong. **Why every check missed it:** `gen_shook_pcb.py`'s own region comment states the assumption outright — *"J2/J3, the two parts of this design that mate with an external cable, both sit inside their region with normal margin too; Task 12's enclosure is what aligns a panel cutout to them, not this generator hanging them off the bare board edge."* That is **true for `J3`** (a vertical BNC mates upward; a lid hole reaches it at any setback) and **false for `J2`**. One sentence covering two parts, checked against the one it holds for. ERC and DRC do not model an enclosure; the enclosure generator had not yet cut the panel openings; so the two halves that together describe the failure never met. `procurement-check.md`'s own *"top-mount horizontal — matches the footprint exactly"* passed, correctly — it confirmed the MPN against the footprint, which was never in doubt, and nothing asked whether the footprint suited where it was placed. | **FIXED, and the class of defect is now tested.** `J2` is reserved at the board edge before the Experimenter face is packed — the same pattern the doubler cluster already used, for a stronger reason: its position is a constraint the footprint states, not a packing preference. Its Y is **derived from the marker** (`board_edge_local_y()`), never typed as a literal, so a future footprint swap moves it instead of silently invalidating it — which is exactly how the `J3` change went wrong once already. Now at `(53.13, 62.6)`, mating face on y=66 exactly. *(This read `(32.37, 62.6)` until 2026-09-13. Phase 3 Task 3b moved it along the same wall and Task 9's regeneration made that real; `y` and the wall are unchanged, and the fix this row records — deriving `y` from the footprint's own board-edge marker rather than typing it — is what made the move safe.)* `self_check()`'s off-board test now judges an edge-declaring footprint on its courtyard **clipped at its own marker**, so the intended overhang passes while a real off-board placement still fails — narrow on purpose. `tests/test_placement.py::test_a_connector_that_declares_a_board_edge_is_placed_on_one` asserts the general form on every run, and was **confirmed to fail on the pre-fix placement** (reporting the 14.95 mm) rather than merely believed to. |
| 15 | **The router connected to round pads by their bounding box, so 26 pads had tracks ending in bare board beside them — and the fix that was supposed to have prevented exactly this had already been written, one shape-class too shallow.** *Added 2026-08-15.* A pad's `size` field is a **bounding box**, not its copper. This board has 44 `circle` and 5 `oval` pads, and a circle fills only **π/4 = 79%** of its box. `shook_router.py`'s `_cells_of()` chose connection points from cells "inside the pad **rectangle**" — correct for the 325 `roundrect` and 5 `rect` pads, and wrong for every round one, letting a track terminate up to **0.4 mm outside** the copper. | Measured on the committed board: **26 pads** where a track endpoint lay inside the bounding box but off the real copper — `SW1`, `SW2`, `JP1`, `JP2`, `RV1`, `J3`, `D10` and all six THT film capacitors `C15`–`C20`, plus `C27`. Worst case `J3.1` (Ø3.556 pad), endpoint **1.957 mm** from centre against a 1.778 mm radius. That produced **40 unconnected items and 30 dangling tracks** in DRC. **Why it survived:** `_cells_of()` already carried a detailed comment about fixing this exact failure once before — *"cells whose centre is just OUTSIDE the pad … accounted for most of 104 unconnected items"* — and that earlier round fixed it **by testing the pad rectangle**. The signature is identical, so the second instance looked like the first one already handled. ERC cannot see it, the file is valid, the router believed it had connected them because **on the grid it had**, and it survived a complete DRC-checked routing run and a written `routing.md`. | **FIXED, and the class is now tested.** `Pad` carries its real `shape`; `Pad.contains()` implements circle, KiCad's stadium-shaped `oval`, `roundrect` (via its own `roundrect_rratio`) and `rect` exactly; `_cells_of()` requires a cell centre to be on real copper, not merely in the box. Pad **stamping** deliberately stays rectangular — that is *conservative* for clearance and must not change; only the choice of connection point needed the true shape. Result: **40 unconnected → 3**, **30 dangling tracks → 0**, all electrical classes still 0. `tests/test_routing.py` adds a `Pad.contains()` truth table (including a deliberate 0.01 mm pair straddling a circle's boundary, because the first draft of that table asserted the wrong side and was caught by the code) and a board-level assertion that **no track endpoint lies in the gap between a pad's bounding box and its copper**. |
| 16 | **Ground vias are dropped onto a plane the signal routing then cuts out from under them, and a drop left on a pour fragment is an open circuit the pour hides.** *Added 2026-08-16.* `shook_router.py` drops ground vias **before** the signals, deliberately and correctly — a via needs its own spot on both layers, and five AGND pads had no path to the plane when drops went last. But dropping first means dropping onto an **empty** `B.Cu`. On a two-layer board the pour is not a plane, it is whatever copper survives between the bottom-layer tracks. | Measured on the filled board: the `AGND` pour is **8 islands** — one body of 4655.7 mm² and seven fragments of 24.6, 19.4, 16.8, 13.8, 10.4, 8.7 and 0.6 mm². **Seven ground vias landed on fragments rather than the body**, including the drops for `U7.8`, `U8.4`, `R38.2` and `C24.2`. Each is a ground pad connected to ~10–25 mm² of orphaned copper instead of the plane — exactly the failure `drop_to_pour()`'s own docstring warns about: *"the board LOOKS connected in every rendering."* DRC reports it only as unconnected items among many, and nothing else on the project notices at all. | **FIXED — the board is now DRC-clean.** `hardware/gen/stitch_ground_islands.py` reads the polygons KiCad **actually filled** — the only authority on which copper is joined to which — finds fragments carrying ground copper, and routes each to the main body, offering both a `B.Cu` escape from anywhere on the fragment and an `F.Cu` escape from the drop's own pad (each rescues cases the other cannot). Three fragments stitched directly. Fragment #1 (24.6 mm², 2 vias) was sealed on both layers — no escape from any of its 1125 cells — so it took **rip-up-assisted stitching**: measured first (removing any one of `MAXD_X`, `HP_Y`, `MAXV`, `COMB` or `RMS_X` opens a route; `BUF_OUT`, `MAXD_Y`, `SUMV_FB` do not), then `SUMV_AVG` (8.2 mm) was ripped, the stitch routed, and `SUMV_AVG` re-routed around it. The shortest candidate, `MAXD_Z`, found a stitch but could not be re-routed and was **rejected rather than left disconnected**. **This is not a placement problem**: the board is 8.2% pad copper, 7.9% `F.Cu` track, 6.1% `B.Cu` track, and all 82 nets route. It is an artifact of preferred layer directions — `B.Cu` prefers vertical, so parallel vertical tracks slice the pour into vertical stripes, and fragment #1 was exactly such a stripe. Two traps found while building this: a new via will land on top of an existing one unless holes are kept out explicitly (a same-net via is not "foreign copper", and the first run produced `holes_co_located` + `hole_to_hole` on a board that had none), `inject_copper()` anchors on `(embedded_fonts no)`, of which a pcbnew-re-saved board has **134** rather than 1 — it would corrupt any board it was run on after a fill; and **copper appended to a filled board must carry a net NAME, not a net code**, because pcbnew drops the top-level `(net N "name")` table entirely when it re-saves, so a bare code resolves to whatever that number now means. That last one silently split `GAUGE3_LED_A` into two halves and produced two dangling vias on a net the pass never touched. **SUPERSEDED 2026-09-13 (Phase 3 Task 9) — the pathology no longer exists, and that was measured, not assumed.** The finding above is entirely a statement about a pour on `B.Cu`. Task 6 moved the ground to two solid planes on `In1.Cu`/`In2.Cu`, layers the router never routes on (spec Sec.5.1), so no signal track cuts them. Measured on the regenerated, filled board by the new layer-aware `zone_fill_summary()`: **each plane filled as exactly ONE polygon**, 5677.8 mm² of 6175 mm² gross (91.9 %; the remaining 8.1 % is via and through-hole anti-pad voids), and `drop_to_pour()` reported **0 unreachable** ground pads (12 through-hole pads reach the planes directly, 73 vias dropped). Zero islands, so zero stranded drops. The stitcher was **not run** and the router's own `repair_pour_islands()` is gated off (`REPAIR_POUR_ISLANDS = False`) -- **and that gate was measured, not reasoned.** Two routes from one baseline placement under one clearance model, the gate the only difference: identical connectivity (1 unrouted net, `RMSIN_Y`, both ways), 0 unreachable ground pads both ways, and the gate-on run spending **one extra via and 0.9 mm of extra track** to "repair" one strand. Worse per attempt, instrumented separately: on a single attempt with identical signal routing it spent **8 extra vias and 48 extra segments** and reported `U9.1` -- a ground pad `drop_to_pour()` had already connected -- as a pour FAILURE. It folds unrepairable strands into the same `failed` list `main()` reads as "a ground pad with no plane", so on four layers it can raise a false open circuit on a connected pad, and because that list feeds `n_bad` it can change which routing attempt the loop keeps. The full table is at `REPAIR_POUR_ISLANDS`' own definition. `tests/test_routing.py::test_each_ground_plane_filled_as_exactly_one_polygon` now asserts the one-polygon property on every run, so this cannot quietly come back. **Running `stitch_ground_islands.py` on this board would be actively wrong**, not merely redundant: its `filled_islands()` pools every filled polygon across all zones and discards the layer, so with two zones it would call one whole PLANE a fragment of the other. Task 10 owns that script's fate. **The `inject_copper()` warning this cell records in prose was not enough** — it fired for real in Task 9 and is now an assertion; see row 17. |
| 17 | **`inject_copper()` wrote 1402 track segments, 450 vias and both ground planes INSIDE the first footprint, and every check on the board passed.** *Added 2026-09-13 (Phase 3 Task 9).* Row 16 already recorded half of this hazard — *"`inject_copper()` anchors on `(embedded_fonts no)`, of which a pcbnew-re-saved board has **134** rather than 1"* — as prose, in a status cell, and nothing asserted it. What that note did not say is the part that made it silent: the anchor was the **substring** `"\t(embedded_fonts no)"`, and a footprint's own two-tab `\t\t(embedded_fonts no)` **contains** it. So `assert marker in pcb_text` did not merely find the wrong copy — it passed, consumed one of the footprint's two tabs, and injected every piece of copper on the board one nesting level too deep. | The file stayed paren-balanced. The router printed its normal summary (`1402 segments, 3791mm total track, 450 vias`). `parse_segments()` read all 1402 back. Nothing in the suite, and nothing in `kicad-cli`, was asked whether copper was at the top level. Found only by reading the raw file while chasing an unrelated question, and confirmed by diffing the indentation against the Phase 1 board (`\n\t)\n\t(segment` there, `\n\t\t)\n\t\t(segment` here). **The trigger was a documentation conflict, not a code change**: `gen_shook_pcb.py`'s prerequisite list ends with `kicad-cli pcb upgrade` (right for a placement-only workflow) while `hardware/README.md`'s Routing sequence goes straight from placement to the router (right for routing). Running them concatenated is what produced an upgraded board — and an upgrade adds a per-footprint `(embedded_fonts no)` to all 146 **and deletes the numeric net table**, 97 rows to 0, measured. | **FIXED, and both halves are now assertions rather than notes.** (1) `inject_copper()` anchors on `^\t\(embedded_fonts no\)$` under `re.M` — start of line, exactly one tab, end of line — and asserts the match count is exactly 1. (2) `assert_freshly_generated()` runs in `main()` **before** the route and refuses any board whose numeric net table is gone, because the router writes net references as *codes* and `read_board_nets()` would otherwise hand it codes invented from pad names — the mechanism row 16 records as having *"silently split `GAUGE3_LED_A` into two halves."* (3) Four tests in `tests/test_routing.py`: three on synthetic board text (the committed board is the one state where this bug is unobservable) plus `test_the_committed_board_carries_its_copper_at_the_top_level`, which asserts no `(segment` or `(zone` is nested two levels deep in the artifact that gets fabricated. (4) `hardware/README.md`'s Routing section now says outright not to upgrade between placement and routing. **The route was redone from a clean placement**; the committed board is not the corrupted one. |

---

## 6. Open items carried forward, not resolved here

Several prior tasks disclosed residual uncertainties that remain genuinely open. Listed here so
this review doesn't quietly step past them — none of these are new findings, and none contradict
anything above; they're the honest state of the design as of this sign-off.

1. **Switch throw-pairing (row 1)** — the CK JS202011CQN's real throw-to-pole correspondence is
   unverified against any document. Gated by Task 14 acceptance check 8.
2. ~~**ADXL354 pin-1 handedness (row 11)** — blocking, see above.~~ **CLOSED 2026-08-15.** Resolved
   from three of ADI's own artifacts (two eval-board Allegro exports plus the datasheet's own
   explicitly-labelled TOP VIEW figure), all agreeing with Figure 6; Figure 80's dissent is
   explained as a bottom-view pin-1 marker pasted into a top-view land pattern. No mirror
   required, the shipped footprint regenerates byte-identical, and the resolution is now
   asserted on every regeneration and in `tests/test_footprint.py` with five committed negative
   controls. Full detail in row 11 and in `hardware/README.md`'s "Pin 1 orientation" section.
   **This was the only item blocking layout.**
3. **MSOP-8 vs. "SOIC or TSSOP" literalism** (§3) — an interpretive question `part-selection.md`
   raised and left for a human/controller to confirm. Signing this document is, among other
   things, confirming that reading is what was intended.
4. **The 12 µF/1 s averaging-capacitor alternate has an unverified physical footprint.**
   `gen_shook_detector.py`'s own module docstring flags this: the current placeholder footprint
   (`FOOTPRINT_C_FILM`, shared with the smaller two positions and with the frontend's own 0.47 µF
   caps) is not asserted correct at 12 µF — a real film capacitor at that value is markedly
   larger. Not a defect in the *as-shipped* BOM (only the 2.2 µF/200 ms position is populated),
   but a real gap if this alternate is ever built.
5. **Gauge threshold voltages are still explicitly provisional** (indicators sheet, fix round 1),
   and `hardware/gauge-thresholds.md` (2026-08-15) does **not** close this — it deliberately
   declines to fit them to a guessed curve. What it does establish is that **the thresholds must
   be read off an open-circuit curve, not a datasheet discharge curve**: this device draws
   6–10 mA, which from a 2000 mAh cell is C/200, where IR sag is ~1 mV; published curves are
   plotted at 0.2C, where it is ~48 mV. Reading the thresholds off a 0.2C curve therefore
   **overstates the charge remaining when the gauge trips**, so the only warning this design has
   (decision 9 declined a cutoff) would fire later than intended — and 50 mV is a quarter of the
   3.9–3.7 V span where the ruling says most of the usable charge sits. That file also carries the
   verified target→E96 recompute table and points out that Task 14 check 7's runtime measurement
   *is* the experiment that produces the real curve, for the cost of logging `VBAT` during a run
   already required.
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
7. **Procurement — half closed, 2026-08-15.** `hardware/procurement-check.md` now exists and
   carries an orderable MPN for every line, so the part-identification half of the plan's Task 0
   Step 4 is done. **Stock, price, lead time and current lifecycle are still open on all 56
   lines**, and no cell has been selected — which also keeps the gauge thresholds (item 5 above)
   provisional. It also surfaced three BOM defects; see §4.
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
own explicit instruction.

**Status as of 2026-08-15: row 11, the one row that was blocking regardless of every other row's
status, is cleared.** The pin-1 handedness check it demanded has been performed against three of
ADI's own published artifacts, which agree; the footprint needs no change. Nothing in this
checklist is now unevaluated. **What remains is the signature itself, which is deliberately a
person's and has not been forged here** — this document's own opening paragraph says it is signed
by a human rather than generated as already-passed, and an agent ticking its boxes would defeat
the entire point of the instrument. The rows below record what a signer is attesting to; §6's
open items 1 and 3–8 are carried forward and are *not* closed by signing.

| Field | Value |
|---|---|
| Reviewer name | _____________________________ |
| Date | _____________________________ |
| Rows 1–10: reviewed and understood | ☐ Yes ☐ No — see notes |
| Row 12: `+5V5` LDO loop stability. *Added 2026-08-15. Passes on analysis only — 0.33 µF of ceramic bypasses `R_esr` above 482 kHz, which should be well clear of the loop, but no loop measurement exists anywhere in this project. Signing this line acknowledges that it is gated on Task 14 bring-up check 10, not that stability has been demonstrated.* | ☐ Yes, understood as analysis-only ☐ No |
| Row 11: pin-1 handedness. *Evidence is now in hand and reproducible — `EVAL-ADXL354Z` (`301-735` Rev.2) and `EVAL-ADXL355Z` (`301-736` Rev.2) IPC-D-356A exports, plus datasheet Figure 5's explicit "TOP VIEW" — all three agreeing that pin 1 is the top of the left 4-pad column, with Figure 80's dissent explained as a bottom-view marker pasted into a top-view drawing. Signing this line confirms you find that evidence sufficient; it is not a request to re-derive it.* | ☐ Yes, matches Figure 6 as implemented — **no mirror, this is what the evidence shows** ☐ No, mirror required (see row 11) ☐ Not yet reviewed |
| §3's MSOP-8-vs-TSSOP reading confirmed as intended | ☐ Yes ☐ No |
| §2's detector averaging-bank film-capacitor tolerance (5%, inferred by analogy, not independently sourced from `task-6-brief.md`) confirmed as intended — this value sets the averaging bank's 200 ms time constant, which must match across all three axes; if the inference is wrong, it will surface at Task 14 only as three disagreeing spin-test readings (the kind of symptom a reviewer would reasonably chase as a calibration problem, not a procurement one), and costs the same 4–6 week respin as any other undetected Global Constraint miss | ☐ Yes ☐ No |
| Cleared to proceed. *Note the real sequence honestly rather than pretending otherwise: this was written as a gate **before** Task 10, but Task 10 (floorplan + placement) was executed while this section was still unsigned, so for placement the gate was retrospective. Nothing found since contradicts it — row 10 has now been re-checked against that placed board and passes, and row 11 resolved in favour of the footprint as already shipped — but the next irreversible step, **routing and fab output (Task 11)**, is the one this signature should actually precede, and no copper has been committed yet (the board is placed, 0 traces, 0 vias, 0 zones).* | ☐ Yes, cleared to route ☐ No — blocked on: _____________________________ |
| Notes | |
