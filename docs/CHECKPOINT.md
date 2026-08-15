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
