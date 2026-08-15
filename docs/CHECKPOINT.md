# wl-shook — checkpoint, 2026-08-15

Handoff for a fresh session. Branch `feat/wl-shook-v1`, 46 commits, working tree clean.

## Where this is

Tasks 1–10 (Steps 1–3), 12, 12b, 12c and 15 of
[`superpowers/plans/2026-08-13-wl-shook.md`](superpowers/plans/2026-08-13-wl-shook.md) are complete
and reviewed. Schematic is done and ERC-clean across four sheets; 38 tests assert the netlist
contract; the BOM is locked with real tolerances; the board is **placed but not routed**; the
enclosure is modelled and dimensionally verified.

**Nothing has been fabricated, assembled or measured.** Every figure in this repository is derived
or sourced from a datasheet. Not one is a measurement.

Design record (all renders, decisions, rulings, open gates):
<https://claude.ai/code/artifact/9840f907-2eab-4fac-a8b8-d08067168b6a>

## Start here next session

### 1. Resolve pin-1 handedness from ADI's own documents — this unblocks everything

**This was previously gated on buying a sample. That gate was wrong and has been removed** (see
plan Task 11 Step 3, and the correction note there). ADI's Figure 6 and Figure 80 disagree about
which corner of the ADXL354C carries pin 1; the footprint currently follows Figure 6.

Settle it from artifacts that are more authoritative than either figure, because they are ADI's own
resolution of its own ambiguity:

- **`EVAL-ADXL354` / `EVAL-ADXL355` design files** — schematic, layout, Gerbers, assembly drawing.
  User guide **UG-1030**. This is ADI laying out their own part.
- **ADI's symbol/footprint download** from the product page; also Ultra Librarian / SnapEDA
  vendor-verified libraries built from it.
- **The `E-14-1` STEP model**, which carries terminal geometry explicitly and can be diffed against
  `hardware/lib/wl-shook.pretty/ADXL354_LCC14.kicad_mod`.

Require **two to agree**. If they favour Figure 80, mirror the footprint by negating `x` on **all
14** entries in `PIN_POSITIONS` (`hardware/gen/gen_wl_shook_footprints.py`) — not just the eight
tagged `"col"`, which strands the six `"row"` pads and breaks corner adjacency to 4.167 mm.

Why it matters: if the resolution is wrong the footprint is mirrored, every terminal lands on the
wrong pad, and **ERC, DRC and all 38 tests are structurally blind to it** — the board is internally
consistent either way.

### 2. Fix the board renders

Three separate causes, only one of which is routing:

| Cause | Fix |
|---|---|
| **`U5` has no 3D model** — the accelerometer is invisible in the render | Download ADI's `E-14-1` STEP and attach it via the footprint generator so it survives regeneration. Doubles as an independent pin-1 check. |
| **No traces** — 0 segments, 0 vias | Route (below) |
| **No ground pour** — 0 zones | Comes with routing; single `AGND` pour, no second domain |

Six of 133 footprints lack 3D models. Four are mounting holes and one is a test point, which
legitimately have no body. `U5` is the real gap.

### 3. Sign the design review, then route

`hardware/shook/design-review.md` — ten rows are answered and evidenced; row 11 is the pin-1 check
above, now clearable on documents. The sign-off block is deliberately blank.

Two layers is sufficient at this part count. Keep the charge-pump doubler's switching node small
and away from the sensor corner — it is the only switcher and the printed shell provides no Faraday
cage.

### 4. Then fab outputs, build, bring up

Task 11 (gerbers, drill, pick-and-place), Task 13 (order and assemble), Task 14 (bring-up).

## What genuinely still needs hardware

The correction above removed most of the "buy it first" gates. What remains is **measuring the
built device**, not characterising its parts:

- **Spin calibration** — mount near the rotation axis, spin about a *horizontal* axis at ~5 rev/s.
  Gravity then presents exactly 1.000 g vector RMS, traceable and independent of motor speed.
  **Trim to 4.663 V, not 5.000 V** — that geometry lands on the combiner's two-axis corner at 0.929,
  the bottom of the ±7.4% band. Trimming to full scale there folds the approximation error into the
  gain constant and biases every other direction 7% high.
- **Tap test** — first mechanical resonance above ~500 Hz.
- **Temperature sweep** against the `ACC_TEMP` test point — this is the measurement that decides
  whether the baseline drift deliberately accepted at the start was worth accepting.
- **First-article print check** — measure the clamp pillar. Check for **neck bow as well as
  contact**; both failure modes, not just the obvious one.

## From the final whole-branch review

Two of its blocking findings are **already fixed** (commit `8061ddb`): the pin-1 gate had been
corrected in the plan only, leaving four other documents — including the sign-off instrument itself
— still demanding a purchased sample; and `floorplan.md` claimed the LM2660 "makes the negative
supply rail", when there is no negative rail and it is wired as a positive doubler. That second one
was sticky because the LM2660's *default* datasheet circuit **is** an inverter, and it sat in the
one file written for whoever routes the board.

What it found that is still open:

### The `+5V5` stability question is ~3× larger than logged — and it is a seam, not an oversight

The deferred note scoped it to REF3030's single 0.1 µF. From the netlist the near-zero-ESR ceramic
sitting on `+5V5`→`AGND` and bypassing `R_esr` entirely is **0.33 µF across six capacitors on two
sheets**: `C8` (REF3030), `C33`/`C36` (MCP6004 ×2), and `C24`/`C28`/`C32` (LTC1966 ×3). Only `C7`
sits behind `R_esr`.

**70% of it is the detector sheet's**, and no file outside `gen_shook_power.py` mentions ESR at all
— Task 6 added that capacitance with no way to know `R_esr` existed. The corner where the bank
shorts out the 1 Ω is **≈482 kHz**, not the "multi-MHz" the deferred note inferred from 0.1 µF.
Still above an LP2951 light-load loop bandwidth, so the conclusion probably survives — but with far
less margin, via a number nobody had computed. Add a row to `design-review.md` (it has eleven and
none about LDO stability), record the real total in `gen_shook_power.py`, and name a bring-up check.

### The trim target should be 4.670 V, not 4.663 V

`gen_shook_detector.py:958-962` states the rule itself — *"if the resistor ratios ever move, 0.929
moves with them and 4.663 V must be recomputed and re-targeted together; they are one derived pair,
not two independent numbers"* — and at `:952` correctly computes that the realized `Ra`=100k /
`Rb`=140k put the two-axis corner 0.17% above the ideal. Then it keeps 4.663 V.

Realized coefficients 0.541917 / 0.387083 give a two-axis corner of **0.930611**, so the target is
0.250 + 4.750 × 0.930611 = **4.670 V**. Delta +7.4 mV (+0.16%), negligible against ±7.4% — but it
is the project's own stated rule not applied to itself, in the number bring-up trims against, and
4.663 V now appears in **six places** (spec ×2, plan ×5, the sheet annotation, `test_convert.py:31`,
and above in this file).

### Smaller, all recorded with locations in the review

- **~85 kHz vs 80 kHz.** Spec §5.1/§7.4, plan, and `enclosure/README.md` all say ~85 kHz; the built
  LM2660 with FC tied high is 80 kHz typ. Reconciled inside the generators, never propagated —
  and `README.md` calls the spec authoritative for every electrical fact.
- **200 ms is realized as 187 ms.** `gen_shook_detector.py:113` derives τ = 85k × 2.2 µF and says so
  plainly; the spec, plan, `hardware/README.md` and the **on-sheet annotation** all say 200 ms. The
  sheet gives exact values for the other two bank positions and rounds only the default — which is
  the worst-deviating of the three. (LTC1966 `Z_OUT` is 75/85/95 kΩ, so τ is 165–209 ms part-to-part
  regardless; capacitor matching cannot match `Z_OUT`.)
- **Spec §5.4's "recessed connector with a sealing plug" is tracked nowhere** — not in any plan task,
  no generator, and not even in `enclosure/README.md`'s otherwise scrupulous "Not yet in this
  generator" list, which *does* name the missing USB-C cutout. Whoever cuts panel openings will not
  be told it needs to be recessed and take a plug.
- **`design-review.md` §7 is unsigned though Task 10 already ran**, and its row 10 still says "must
  be re-checked against the real placed board once Task 10 exists." Both now exist, and the review
  confirmed the floorplan *does* satisfy it — nobody upgraded the row.
- **A paraphrase presented as a quotation** — `"custom device, single analog out"` does not occur in
  `wl-sync`'s spec; the nearest source is one table row. It is in this project's spec as well as its
  README.
- **`floorplan.md:21`** says the detector places 54 refs with a 50/4 split; the real split is 51/3.
- **Upstream `wl-sync` has moved on.** Its `kicad_sch.py` gained `dnp` support in `Sch.place()` and a
  `merge_max_refs()` helper. The first partially undercuts Ruling 16's stated justification for
  rejecting a DNP bank; the second was independently reimplemented here, twice. The vendored files
  themselves are confirmed **byte-identical apart from their headers** — the constraint held.

### Where the test suite does not reach

Worth knowing because the suite's strengths invite over-trust. It has genuinely excellent parts —
the axis-chain walk with a committed negative control, the auto-export that refuses to skip when
`kicad-cli` is present, the bolt-under-sensor assertion. But:

**No test asserts any absolute electrical value.** Nothing checks that `Ra`/`Rb` realize
0.544/0.385, that the pedestal divider is 1/12, that fc = 10.07 Hz, or that the trim target is
right. Edit a resistor in any generator and all 38 tests still pass. The netlist tests assert
**topology**; nothing asserts **values** — on a project whose own stated failure mode is wrong
numbers. `parse_component_values()` already exists and is already imported by `test_netlist.py`, so
a handful of assertions (`R32`, `R33`, `R37`/`R38`, `R43`/`R44`, `R45`) would be the highest-value
tests to add. Promoting the combiner arithmetic out of the plan's shell heredoc into `tests/` is
exactly what would have caught the 4.663/4.670 drift.

## Two things to fix before merge

Triaged from the deferred-minor list across all task reviews:

1. **`wl_shook/convert.py` — the asymmetric clamp is untested through the public function.** No test
   calls `volts_to_g()` in `[pedestal − margin, pedestal)`. The one test in that band calls
   `device_live()`, a separate comparison. One assertion fixes it: `volts_to_g(0.235) == 0.0`.
2. **`gen_shook_power.py` — REF3030's 0.1 µF bypass sits on `+5V5` unshielded by `R_esr`**, a second
   near-zero-ESR ceramic in parallel with the branch that resistor exists to stabilise. Capacitance
   ratio puts it ESR-dominant only in the multi-MHz range, well above the loop bandwidth, so it very
   likely does not bite — but it is **the one place in this project where a real stability question
   was raised and never answered.**

## Cross-repo findings, in `wl-sync`, not fixed here

Both found incidentally while verifying work in this repo.

1. `wl-sync/tests/hardware/test_netlist.py` carries a netlist regex with literal spaces. KiCad 10.x
   pretty-prints net blocks across multiple lines, so **it parses zero nets** — a suite reporting
   success while checking nothing. Fix: `\s+` between tokens, plus an assertion that parsing zero
   nets is itself a failure.
2. `wl-sync/hardware/gen/gen_wl_sync_footprints.py` still emits legacy `(fp_text reference …)`
   rather than a modern `(property …)` record. `kicad_pcb.py`'s `_DROP_TAGS` does not filter it, so
   `kicad-cli pcb upgrade` **silently overwrites references with `REF**`** — on that board, the
   MDR68, the mini-XLRs and the mini-DIN, whose panel is machined to match them.

## Where the reasoning lives

- **Spec** — [`superpowers/specs/2026-08-13-wl-shook-design.md`](superpowers/specs/2026-08-13-wl-shook-design.md). Decisions register, output contract, open items.
- **Plan** — [`superpowers/plans/2026-08-13-wl-shook.md`](superpowers/plans/2026-08-13-wl-shook.md). Every correction is dated and explains what was wrong, not just what changed.
- **Ledger** — `.superpowers/sdd/2026-08-13-wl-shook/progress.md` (gitignored). Every ruling with its cost-if-wrong.
- **Task reports** — same directory, `task-*-report.md`. Derivations, verification transcripts, disagreements.
- **Interface note** — [`interface-note.md`](interface-note.md). What `wl-sync` needs; closes its §12 open item 5.

## The habit worth carrying forward

Seven times in this project a check reported success while checking nothing: a regex matching 0 nets
in a file of 89; a test suite skipping everything and exiting 0; a BOM field name that is not real,
exporting a blank column; a footprint silkscreening `REF**`; a memoized failure letting eight tests
pass on stale data; an interference dimension that does nothing in half the units built; and a
Boolean intersection that cannot see a zero-thickness gap.

Every one looked correct and exited cleanly. **Open the output and read it — never infer success
from the command.** Two were caught only by deliberately breaking the code to confirm the test could
fail at all.
