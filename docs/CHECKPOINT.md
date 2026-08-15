# wl-shook — checkpoint, 2026-08-15 (session 2)

Handoff for a fresh session. Branch `feat/wl-shook-v1`.

## Where this is

Tasks 1–10, 11 (Steps 3, 3b, 4), 12, 12b, 12c and 15 of
[`superpowers/plans/2026-08-13-wl-shook.md`](superpowers/plans/2026-08-13-wl-shook.md) are complete.
Schematic done and ERC-clean across four sheets; BOM locked; enclosure modelled and dimensionally
verified; **the board is routed to 62 of 82 nets**, with a filled `AGND` pour on `B.Cu`. 73 tests.

**Nothing has been fabricated, assembled or measured.** Every figure in this repository is derived
or sourced from a datasheet. Not one is a measurement.

Design record (renders, decisions, rulings, open gates):
<https://claude.ai/code/artifact/9840f907-2eab-4fac-a8b8-d08067168b6a>

---

## The one thing to read if you read nothing else

**A 9.65 mm hole was being drilled through both detector op-amps, and every check in this project
said the board was fine.**

`J3` used `Connector_Coaxial:BNC_PanelMountable_Vertical`. It has two pads, as expected — but pad 2
is a **15.24 mm annular ring around a 9.65 mm drill** (the clearance hole a panel-mounted BNC's body
passes through) at local **(−12.7, 0)**, half an inch from the signal pin and **entirely outside the
footprint's own courtyard**. Placed at `(73.95, 7.5)`, that hole landed at `(61.25, 7.5)`: on top of
`U10` and `U11`, the two MCP6004 quad op-amps that are the whole detector output stage. **Seven pins
inside the drill diameter, 30 pads overlapping the ring.**

Why nothing saw it:

- `gen_shook_pcb.py`'s placement `self_check()` compares **courtyards** — and this footprint's
  courtyard is not its extent, so the check compared the wrong rectangle and passed.
- ERC never reads placement. DRC had never been run, because the board was unrouted.
- No test read pad geometry.
- `floorplan.md` records `J3` in the Output edge at (73.95, 7.5), which is true and looks entirely
  reasonable. The damage is 12.7 mm away, in the Detector region.
- The renders were already known to be wrong for an unrelated reason (`U5` had no 3D body), so a
  hole through two ICs did not stand out.

It surfaced only because routing was attempted and the router could not connect `U11` pin 8 to pin
9 — two adjacent pins on one package.

**Fixed**: `J3` is now `Connector_Coaxial:BNC_TEConnectivity_1478204_Vertical`, a vertical PCB-mount
BNC whose pads all lie within ±3.17 mm of its origin. Same `Conn_Coaxial` symbol and pin numbering,
so schematic, netlist and the §3 output contract are unchanged. **`tests/test_placement.py` now
asserts the general form**: no pad-to-pad overlap between components, nothing inside another part's
hole, and every footprint's courtyard must enclose its own pads — the last of which is the root
cause and would have caught this the day the footprint was picked. Full account in
`design-review.md` row 13.

**This propagates to `wl-sync`, and the hand-over note is written**:
[`wl-sync-bnc-warning.md`](wl-sync-bnc-warning.md), self-contained, nothing in that repo changed.
Exposure is larger than first reported — **five** generators, not three, and
`check_taskpc_digital_netlist.py:806` *asserts the old footprint by name*, so a fix fails that
test rather than being protected by it. `FOOTPRINT_BNC` was inherited from there, and it is still that
footprint in `gen_breakout_mux_intan.py`, `gen_breakout_opto_intan.py` and
`gen_breakout_taskpc_digital.py`. Its breakout netlist has **62 instances**. That board has no
`.kicad_pcb` yet, so it has not been bitten — but it will be, 62 times, and its collision check is
the same courtyard-based one. **Tell whoever lays out that board before they lay it out.**

---

## Closed this session

### Pin-1 handedness — resolved, no mirror

The blocking design-review row. Settled from **ADI's own artifacts**, not from a purchased sample
and not by re-weighing the two conflicting figures:

1. **`EVAL-ADXL354Z`** (ADI drawing `301-735` Rev.2) — `301-735.ipc`, the IPC-D-356A netlist inside
   ADI's published Gerber package, exported from their own Allegro board database. Machine-readable
   pin coordinates: pin 1 at (−116.1, +75.0) mils, **top of the LEFT 4-pad column**.
2. **`EVAL-ADXL355Z`** (`301-736` Rev.2) — a separate board design, same package, identical on all
   14 pins to the last digit.
3. **Datasheet Figure 5** (Rev.A/0 numbering = Rev.D's "Figure 6"), labelled **"TOP VIEW" in the
   figure itself**, pin-1 dot upper left.
4. **Figure 80's dissent is explained, not outvoted**: its pin-1 triangle is the package outline
   drawing's marker, which is drawn on the **BOTTOM VIEW** and was pasted into a top-view land
   pattern without being mirrored back. Its *dimensions* are unaffected and still in force.

The footprint regenerates **byte-identical** — Task 3 was right. The result is now enforced by
`check_against_adi_eval_boards()` on every regeneration and by `tests/test_footprint.py` with five
committed negative controls, including the specific *wrong* `"col"`-only partial mirror the docs
used to describe. Before this, a mirrored footprint would have passed ERC and all 38 tests, and DRC too — DRC had never been run at all, because the board was unrouted.

*When a vendor publishes fab outputs, read the IPC netlist first — it is the one artifact in a
design-file set that states pin-to-coordinate mapping unambiguously and in text.*

### Numbers corrected, and why each was wrong

| Was | Now | The actual mistake |
|---|---|---|
| Trim target **4.663 V** | **4.670 V** | 0.929 is `a + b`, the **single-axis** corner. The spin test lands on the **two-axis** corner, which equals it only for the *ideal* coefficients. Realized `Ra`=100k/`Rb`=140k put it at **0.930611**. Delta +7.65 mV (+0.164%) — negligible, but it was the sheet's own stated rule ("one derived pair, not two independent numbers") not applied to itself. |
| Carrier **~85 kHz** | **80 kHz** | LM2660 with `FC` tied high is 80 kHz typ. The generators had reconciled this when the part was chosen; it was never propagated to spec, plan or `enclosure/README.md`, and `README.md` names the spec authoritative for every electrical fact. |
| Averaging **200 ms** | **187 ms** typ | τ = Z<sub>OUT</sub>×C<sub>AVE</sub> = 85k × 2.2 µF. 200 ms is the bank position's *name*. **And the bigger point**: Z<sub>OUT</sub> is 75/85/95 kΩ min/typ/max, so it is really **165–209 ms part to part** — matching capacitors across axes cannot match Z<sub>OUT</sub>, and that spread is 3× the label error. |
| `+5V5` ESR bypass **0.1 µF** | **0.33 µF**, corner **482 kHz** | The deferred note scoped it to REF3030's single cap and inferred "multi-MHz". Six capacitors on two sheets bypass `R_esr`, and **70% of them are the detector sheet's** — added by a task with no way to know `R_esr` existed. A cross-sheet seam, not a mistake inside one sheet. Now design-review **row 12** with **Task 14 bring-up check 10**. Still passes on analysis only; nothing has measured the loop. |
| floorplan **50/4** split | **51/3** | The Output edge is `R45`, `D5`, `J3` — three parts. |

Also: spec §5.4's **recessed, plug-sealed USB-C opening** was tracked in no task, no generator, and
not even in `enclosure/README.md`'s own list of things it has not built — now in both. And two
**fabricated quotations** attributed to `wl-sync` (`"custom device, single analog out"` and a
sentence for §12 open item 5) are replaced with what that document actually says; neither string
occurs in it.

### Tests: 38 → 73

- **`tests/test_footprint.py`** — pin-1 handedness against ADI's board data, five negative controls,
  and the U5 3D body.
- **`tests/test_placement.py`** — the BNC defect class, above.
- **Absolute electrical values** in `test_netlist.py` — `Ra`/`Rb` and the trim target *recomputed
  from them*, the 1/12 pedestal divider, the 10.07 Hz output filter, the 2.004 Hz high-pass
  identical on all three axes, the 100 Ω output resistor, plus a negative control for the value
  parser itself. Before this you could edit any resistor in any generator and every test still
  passed.
- **`volts_to_g(0.235) == 0.0`** — the asymmetric clamp band, previously untested through the public
  function.

### `U5` has a 3D body

`hardware/gen/gen_wl_shook_3dmodels.py` builds the E-14-1 solid from Figure 77's dimensioned
outline, every constant marked VERBATIM / DERIVED / APPROXIMATED. **Generated rather than
downloaded** because analog.com blocks unauthenticated fetches and the vendor STEP mirrors are
login- or paywall-gated — a downloaded blob would have been the only object here nobody could check.
Board footprints without a 3D body: 6 → 5, the remainder being four mounting holes and `TP1`.

It models the pin-1 index on the **bottom** face, where ADI's outline drawing puts it — the very
mechanism behind the Figure 6/80 disagreement. It is **not** the independent pin-1 check Step 3b
advertised: it derives terminal positions from `PIN_POSITIONS`, so it can corroborate but never
confirm. That claim is retracted in the plan.

### `wl-sync` findings — verified, not fixed

As asked. Read-only.

1. **The netlist regex — already fixed upstream.** `tests/hardware/test_netlist.py` has one regex
   and it is unrelated to nets; it reads a JSON contract. The two net-parsing regexes that do exist
   (`check_mule_netlist._NET_RE`, `gen_breakout_netlist_contract._NET_BLOCK_RE`) use `\s*`/`\s+` and
   parse **119** and **703** nets respectively against the real files. The literal-space variant
   would parse 0, so the defect was real when reported — the code has moved on.
2. **The legacy `fp_text` — still live, and latent in a specific way.** `gen_wl_sync_footprints.py`
   still emits `(fp_text reference "REF**")` (built in memory to confirm, not inferred from source),
   and `kicad_pcb.py`'s `_DROP_TAGS` still has no `fp_text` entry. But the **committed** `.kicad_mod`
   files carry the modern `(property ...)` form. So the footprints and their generator have diverged:
   nothing is broken today, and re-running the generator would regress them.
3. **Vendoring constraint held.** `kicad_pcb.py` differs from wl-sync's copy on 6 lines, all
   comments. `kicad_sch.py` differs on 41 substantive lines, but they are **upstream additions**
   (`dnp` support, `merge_max_refs()`), not local edits. The checkpoint's "byte-identical apart from
   headers" was imprecise for `kicad_sch.py`; the claim that matters — nobody edited the vendored
   copies here — is true.

---

## Routing — 62 of 82 nets, and the copper that exists is correct

3673 segments, 3808 mm of track, 250 vias, one filled pour (4344 mm² on `B.Cu`). **58% of track is on `B.Cu`** — see the ground-plane caveat below.
`hardware/shook/routing.md` is generated from the board and a real DRC report; read it rather
than this summary.

**DRC, with the pour filled and against the rules in `shook.kicad_pro`:** clearance **0**,
shorts **0**, dangling vias **0**, hole clearance **0**, edge clearance **0**, hole-to-hole
**0**. What remains is 28 dangling stubs and 83 unconnected items — all of them the 20 nets the
router could not finish — plus 38 cosmetic silkscreen findings and the deliberate `H1`-under-`U5`
courtyard overlap.

**The 20 unfinished nets are real work, not a tidy-up**: an hour or two in the PCB editor,
concentrated in the detector region. KiCad's interactive router or a GUI DSN export to
freerouting will finish them far faster than this script would. They are named in `routing.md`.

**20 is this router's ceiling, and it is algorithmic, not a tuning problem.** Three distinct
strategies — shared ground vias, baseline, and raising `VIA_COST` from 4 to 10 — all converge on
exactly 20. A greedy router that reorders whole nets between attempts but never un-routes one
connection to make room for another cannot do better here; that needs rip-up-and-reroute, which is
a different program. Don't spend more passes on it.

**This trade was made deliberately.** An early version routed *all 82 nets* — by violating
clearance 499 times and shorting 51 net pairs. Six router bugs were found, every one by running
DRC and reading it rather than by inspecting code: a router reporting 78/82 nets routed while
emitting zero segments; per-net clearance halos two nets could each route into; vias dangling
into an unfilled pour; a stub workaround that outlived its problem and became 65 dangling
tracks; paths starting on cells a pad only *touches*, so tracks sat beside their pads; and — the
big one — layer changes checked against the 0.2 mm *track* mask, so 0.6 mm vias were dropped
into gaps only wide enough for a trace. Every fix made the board harder to route and more
correct.

**Two caveats `routing.md` records that DRC cannot see.** Routing on both layers slots the
ground plane — keeping `B.Cu` solid under `U5` and its bias network is the single
highest-value hand revision available. And a full route takes 30–45 minutes.

## Still open

- **`design-review.md` §7 is still unsigned, deliberately.** Every row is now evaluated, including
  row 11 (pin-1, cleared on documents) and rows 12/13 (new). The signature is a person's; an agent
  ticking its own boxes would defeat the instrument. **Routing proceeded past this gate on the
  owner's explicit instruction**, with the gate unsigned — recorded here rather than smoothed over.
- **Row 12, `+5V5` loop stability** — passes on analysis, no measurement exists. Task 14 check 10.
- **Row 1, the CK JS202011CQN switch throw-pairing** — unverified against any document. Task 14
  check 8.
- **Procurement — half closed.** `hardware/procurement-check.md` now exists with a real orderable
  MPN for every line. Writing it found **three BOM defects**: `D1`/`D2`–`D4` name *through-hole*
  diodes (`1N5817` DO-41, `1N4148` DO-35) on SOD-123 SMD footprints, so ordering the values
  verbatim buys parts that do not fit; `JP1`/`JP2` are selection headers with **no shunts on the
  BOM at all**; and `C4`/`C5`'s 47 µF/1206 must be chosen on their DC-bias curve, since a 16 V X5R
  at the doubler's ~8.4 V typically loses 50–70% of its capacitance. **Stock, price, lead time and
  current lifecycle are still open on all 56 lines**, and no cell has been chosen.
- **Gauge thresholds** are still provisional — `hardware/gauge-thresholds.md` deliberately does
  not close it, because no citable low-rate curve exists for any candidate cell and guessing one
  is the mistake this project keeps undoing. It does establish that **the thresholds are being
  read off the wrong kind of curve**: this device draws C/200 (~1 mV IR sag) while every published
  curve is 0.2C (~48 mV), and the error runs the unfavourable way — it overstates the charge left
  at the trip point, so the only warning this design has (decision 9 declined a cutoff) fires later
  than intended. The free fix: **Task 14 check 7's runtime test *is* the experiment that produces
  the real curve** — log `VBAT` during it.
- **The enclosure has no panel cutouts**, and now also owes spec §5.4's recessed/plugged USB-C
  opening. The BNC change matters here: the replacement is a *PCB*-mount connector standing on the
  board, not a panel-mount one the board slots past, so the lid cutout must clear a body rising from
  the board.
- **What genuinely needs hardware** is unchanged and is all *measuring the built device*: spin
  calibration (**trim to 4.670 V**, not 5.000 V and no longer 4.663 V), tap test, temperature sweep
  against `ACC_TEMP`, and the first-article print check (measure the clamp pillar — check **neck bow
  as well as contact**).

---

## Gotchas added this session

- **Regenerating the root sheet silently orphans every child sheet.** `gen_shook.py` mints a new
  UUID each run, and children embed it in every symbol instance path. ERC, netlist export, PCB
  generation and the whole test suite all passed with two of four sheets pointing at a root UUID
  that no longer existed. Found by reading a `git diff` and asking why `power.kicad_sch` had changed
  when only comments in its generator had. Regenerate all four children after the root; verified
  that doing so leaves the netlist's reference→value and reference/pad→net maps **identical**.
  Recorded in `hardware/README.md`.
- **KiCad design rules do not live in the `.kicad_pcb`.** A `(rules ...)` block in `(setup)` makes
  KiCad refuse to load the board outright. They belong in `shook.kicad_pro`. And `min_clearance`
  there is a *floor*, not the clearance DRC applies — that comes from the **net class**. Setting
  only the former left DRC checking 0.2 mm while the router had designed to 0.15 mm.

## The habit worth carrying forward

Now **fifteen** times in this project a check has reported success while checking nothing: a regex
matching 0 nets in a file of 89; a suite skipping everything and exiting 0; a BOM field name that is
not real; a footprint silkscreening `REF**`; a memoized failure letting eight tests pass on stale
data; an interference dimension that does nothing in half the units built; a Boolean intersection
that cannot see a zero-thickness gap; **a placement collision check comparing courtyards for a
footprint whose courtyard is not its extent**; **a router reporting 78 of 82 nets routed while
emitting zero segments**; **a clearance halo owned by one net that its neighbour was free to route
into**; **a DRC run checking KiCad's default rules while the report claimed otherwise**; **a router
dropping 0.6 mm vias into gaps cleared for 0.2 mm tracks, because layer changes were tested
against the wrong mask**; **a via-clearance unit test whose docstring claimed it would have
caught the halo bug, which it would not — both models pass it**; **a board-edge margin that
blocked cell centres and ignored track half-width**; and **a segment regex that parsed zero
tracks from a fully routed board after pcbnew rewrote `(net 5)` as `(net "ACC_X")` — the exact
wl-sync defect this file already catalogued, reproduced here from scratch**.

Every one looked correct and exited cleanly. **Open the output and read it — never infer success
from the command.** The zero-segment router was caught by one number in a summary line; the BNC
hole was caught only because something else failed for an unrelated reason; and the via-clearance
bug was caught only by noticing that almost every DRC violation had a via on one side of it.

The newest entry is the sharpest, because it is this project repeating a defect it had already
written down: a regex that stopped matching when the file format changed underneath it, reported
zero, and would have been read as "no copper". `_segments()` now asserts that parsing nothing out
of a file containing `(segment` is a **parser** failure. Consider doing that everywhere a regex
reads a generated file — the pattern is always the same, and it is always silent.
