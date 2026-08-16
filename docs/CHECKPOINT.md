# wl-shook — checkpoint, 2026-08-15 (session 4)

Handoff for a fresh session. Branch `feat/wl-shook-v1`.

## Where this is

Tasks 1–10, 11 (Steps 3, 3b, 4), 12, 12b, 12c and 15 of
[`superpowers/plans/2026-08-13-wl-shook.md`](superpowers/plans/2026-08-13-wl-shook.md) are complete.
Schematic done and ERC-clean across four sheets; BOM locked; enclosure modelled and dimensionally
verified; **the board is placed and FULLY routed — 82 of 82 nets, ZERO unconnected items, zero electrical DRC violations** — with
a filled `AGND` pour on `B.Cu`. **90 tests.**

**Nothing has been fabricated, assembled or measured.** Every figure in this repository is derived
or sourced from a datasheet. Not one is a measurement.

Design record (renders, decisions, rulings, open gates):
<https://claude.ai/code/artifact/9840f907-2eab-4fac-a8b8-d08067168b6a>

---

## Session 4, part 2: the enclosure

Three things closed, in this order, each unblocking the next.

**Spec §5.4's recessed USB-C port is built** — the first panel penetration this generator cuts,
and the only one that could be: every other opening is in the lid. §5.4 concedes a hazard it
cannot interlock (a plugged cable bonds ground through the VBUS return and defeats the floating
supply) and answers it with three mitigations; `D10` is one, the `wl-works` checklist is another,
and this was the third — tracked in no plan task and no generator until now. A 19 × 14 mm surround
standing 3.5 mm proud, a 14 × 9 mm pocket 5.0 mm deep, narrowing to a 9.54 × 3.76 mm aperture.
`J2`'s X is *read from the board*, never typed.

**Component heights are sourced** — 126 parts measured from their shipped STEP models, the BNC
from TE's own customer drawing (`C-1478204` Rev C) since KiCad ships no model for it. The open
item asked about *clearance*; the answer was that nothing collides and the real problem is
**reach**: every top-actuated part sat 17–21 mm below the lid.

**All nine lid penetrations are cut** — BNC, power switch, TEST button, gain trim and five
indicators — each positioned by reading the committed board, which mattered: the `J2` re-pack
had moved seven of the nine, `SW1` by 32 mm. Each is a *reach* problem solved with a **dish**
(a pocket thinning the lid's outer face) rather than a boss, which adds depth instead of
removing it. **Three are marginal and say so**: the BNC leaves ~4 mm of coupling nut proud,
the switch and button are finger-reachable but 9–11 mm recessed, and the four 1206 indicators
need light pipes that are unsourced.

**The cell is chosen and the shell is resized** — a protected 18650 in its own floor-level bay
with a separate cover plate, closing spec §12 item 9. `INNER_H_MM` 30.0 → 21.5, shell
102 × 72 × 33 → 102 × 98 × 24.5. **The clamp-pillar margin got worse, not better, and the
prediction that it would improve was mine and wrong** — see `enclosure/README.md`, "Task 12d."

---

## Session 4, part 1: the USB-C could not be plugged in

Found while preparing the enclosure's panel penetrations — the largest remaining
agent-executable item, and the thing this session set out to do.

**`J2` is a HORIZONTAL USB-C receptacle** (`USB_C_Receptacle_GCT_USB4125-xx-x_6P_TopMnt_Horizontal`,
GCT `USB4125-GF-A`): the plug arrives parallel to the board, so its mouth has to be *on* the
outline. KiCad's own footprint says so — a line on `Dwgs.User` at local Y **+3.4**, flush with the
`F.Fab` body's front face, which is the convention for marking where the PCB must stop.

It was placed at `(33.02, 47.65)`, putting that marker at board **y = 51.05** against an outline
running to **y = 66**: **14.95 mm of PCB standing in front of the mating face**, plus `WALL_MM`
3.0 mm of shell → **~17.95 mm** behind the outside of the box, against ~6.5 mm of USB-C plug
engagement. A shortfall of ~11.5 mm that **no cutout geometry recovers.** The connector faced the
right way; only the distance was wrong.

**Why every check passed.** `gen_shook_pcb.py`'s own region comment stated the assumption outright:
*"J2/J3, the two parts of this design that mate with an external cable, both sit inside their
region with normal margin too; Task 12's enclosure is what aligns a panel cutout to them, not this
generator hanging them off the bare board edge."* **True for `J3`** — a vertical BNC mates upward,
so a lid hole reaches it at any setback — and **false for `J2`**. One sentence covering two parts,
checked against the one it holds for. ERC and DRC do not model an enclosure; the enclosure
generator had not yet cut the panel openings; so the two halves that together describe the failure
never met. `procurement-check.md`'s *"top-mount horizontal — matches the footprint exactly"* passed
correctly — it confirmed the MPN against the footprint, which was never in doubt, and nothing asked
whether the footprint suited where it was *placed*.

**Fixed.** `J2` is reserved at the board edge before the Experimenter face is packed — the same
pattern the doubler cluster already used, for a stronger reason: its position is a constraint the
footprint states, not a packing preference. Its Y is **derived from the marker**
(`board_edge_local_y()`), never typed as a literal, so a future footprint swap moves it instead of
silently invalidating it — which is exactly how the `J3` change went wrong once already. Now at
`(32.37, 62.6)`, mating face on y=66 exactly. `self_check()`'s off-board test judges an
edge-declaring footprint on its courtyard **clipped at its own marker**, so the intended overhang
passes while a real off-board placement still fails.

**Tested, and the test was watched failing first.**
`tests/test_placement.py::test_a_connector_that_declares_a_board_edge_is_placed_on_one` asserts the
general form; re-run against the pre-fix placement it reports the 14.95 mm and fails. It carries a
parser guard (zero markers found is a *parser* failure, not a clean board) because this board is
known to contain one.

**What moved, and what did not.** 27 footprints re-packed, all inside the Experimenter face
(`C1`, `C37`, `D6`–`D10`, `J2`, `Q2`, `R1`, `R2`, `R46`–`R59`, `SW1`, `SW2`); nothing outside it
moved. **All 371 pad→net assignments are byte-identical to the pre-fix board** — verified by
content, so the change is purely geometric.

**Also settled, and it closes the enclosure's own open question.** Every other panel part mates or
actuates *perpendicular* to the PCB, so all of them are reached through the **lid** at any setback:
the vertical BNC, the 6 mm tactile TEST button, all five indicators, and `SW1` — whose footprint is
`SW_CK_JS202011CQN_DPDT_Straight`, the **C-suffix straight** variant, `F.Fab` body 4.0 mm deep with
no protrusion past its pads, against the A-suffix `Angled` part's 6.0 mm. (KiCad's `descr` says
"right angle" on *both* variants — a copy-paste error in the stock library; the body depths and the
`AQN`/`CQN` part numbers are what actually distinguish them.) `J2` alone needs a side wall, and the
board fixes which: it faces +Y, so it exits the `y = 66` wall. `enclosure/README.md` no longer
records this as an open decision.

**Stale coordinate found alongside:** `enclosure/README.md` recorded `J3` at `(73.95, 7.5)` — the
*pre-swap* position. It moved to `(57.5, 8.5)` when the footprint changed and the doc did not
follow, so the one coordinate the panel work would have consumed was 16 mm wrong. Corrected from
the committed board.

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

## Routing — 80 of 82 nets, zero electrical violations

**Re-routed from scratch at session 4**, after the `J2` placement fix above moved 27 parts. The
figures below are that run; the pre-fix run is kept in the table further down only as the record of
what moved the number.

1320 segments, 3797 mm of track, 461 vias, one filled pour (4713 mm² on `B.Cu`).
`hardware/shook/routing.md` is generated from the board and a real DRC report; read that rather
than this summary.

**DRC, pour filled, against the rules in `shook.kicad_pro`:** clearance **0**, shorts **0**,
dangling vias **0**, hole clearance **0**, edge clearance **0**, hole-to-hole **0**. Remaining:
**40 unconnected items**, 30 dangling stubs, 47 cosmetic silkscreen findings, 2 starved thermals
(`C31`, `JP2` — solderability advisories, both pads *are* connected), and the deliberate
`H1`-under-`U5` overlap, which DRC states twice (`courtyards_overlap` and `npth_inside_courtyard`
are the same intended pair seen from either side).

**Two nets incomplete, not one:** `RMSIN_Y` as before, and now `CHG_STAT`. The re-route cost one
net and one unconnected item (39 → 40) and saved 23 vias and 147 mm of track. That is noise from a
re-pack, not a regression in method — the strategy settings are unchanged and still the measured
ones. Both remaining nets are minutes of interactive routing.

**How it got here, and the number to distrust.** An earlier handoff said "20 unrouted, and that is
this router's ceiling" — three parameter variations landing on exactly 20. That was a statement
about the algorithm, not the board, and it was wrong to hand the remainder to a human on it. What
actually moved it:

| | unconnected |
|---|---|
| where it was handed over | 83 |
| removing half a cell of over-conservatism in the clearance model | — |
| **+ preferred layer directions** | **39** |
| + rip-up and reroute | 38 |

The over-conservatism was compensation for a bug fixed properly elsewhere, and it was consuming
exactly the margin the finest-pitch package needed: **ten pads could not escape on an empty
board**, every one an inner pin of the three LTC1966 MSOP-8s. No amount of rip-up could have
helped — nothing was in the way.

**The strategy comparison is measured, not assumed** — eight methods, identical placement, scored
by DRC: [`routing-strategy-findings.md`](routing-strategy-findings.md). Preferred layer directions
is the whole game (83 → 39, ten lines, *faster* than baseline). Fanout as implemented made it
worse and is **off**. Best-of-N orderings are worthless. PathFinder was never made to converge.

**Two caveats `routing.md` records that DRC cannot see.** Routing on both layers slots the ground
plane — keeping `B.Cu` solid under `U5` is the highest-value hand revision available. And the two
remaining nets (`RMSIN_Y`, `CHG_STAT`) plus the 40 unconnected items are minutes of interactive
routing.

## Still open

- **`design-review.md` §7 is still unsigned, deliberately.** Every row is now evaluated, including
  row 11 (pin-1, cleared on documents) and rows 12/13 (new). The signature is a person's; an agent
  ticking its own boxes would defeat the instrument. **Routing proceeded past this gate on the
  owner's explicit instruction**, with the gate unsigned — recorded here rather than smoothed over.
- **Row 12, `+5V5` loop stability** — passes on analysis, no measurement exists. Task 14 check 10.
- **Row 1, the CK JS202011CQN switch throw-pairing** — still unverified against any document.
  Task 14 check 8. *Session 4 settled a neighbouring question but not this one:* the footprint is
  the **C-suffix straight** variant (`F.Fab` body 4.0 mm deep, no protrusion past its pads, against
  the A-suffix `Angled` part's 6.0 mm), so the actuator is on top and the switch is reached through
  the **lid**. That is the mechanical axis, established from the two footprints' own geometry
  because KiCad's `descr` says "right angle" on *both* variants and cannot be trusted here. **Which
  pole pairs with which throw remains open and still needs the C&K datasheet** — it is an
  electrical question, and nothing above touches it.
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
- **The lid still has no panel cutouts** — the base's are done. Session 4 cut spec §5.4's
  recessed, plug-sealed USB-C port (the one mitigation of three never built) and sized the shell
  around a chosen cell; the lid is what remains. What is now settled: **which wall each penetration
  exits** (all through the lid except `J2`, which exits the `y = 66` wall — see session 4 above),
  and **every coordinate they need**, re-extracted from the committed board and corrected in
  `enclosure/README.md` (`J3` was recorded 16 mm off). It still owes spec §5.4's
  **recessed/plugged USB-C opening**, which is a real geometric requirement on `WALL_MM` and on
  `J2`'s surround, not a finish detail — one of only three mitigations for the mains-galvanic-path
  residual, and the only one of the three not yet built. Two inputs remain genuinely missing and
  are closed: every component height is now sourced, and the cell is chosen. **What the lid needs
  next is a local well over the BNC** — its barrel is 11 mm of a 13.7 mm connector and a coupling
  nut needs ~5 mm of it proud of whatever it descends against, which no flat lid at any cavity
  height provides. `enclosure/README.md`, "What the BNC still needs," has the geometry (a Ø12.5
  bore in a Ø20 well whose floor sits ≈5.2 mm below the lid underside; Ø24 would foul `C23`).
  The boss counterbores stay uncut deliberately — a counterbore is sized to a specific screw head
  and neither the fastener nor the bushing is selected.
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

Now **sixteen** times in this project a check has reported success while checking nothing: a regex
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
wl-sync defect this file already catalogued, reproduced here from scratch**; and **a procurement
check reading "top-mount horizontal — matches the footprint exactly" that was true, passed, and
confirmed the MPN against the footprint while nothing anywhere asked whether the footprint suited
where the part was placed**.

The newest is the mildest-looking and worth dwelling on for that reason: **nothing was wrong with
it.** The MPN did match. The check did what it said. It is on the list because a reader who saw
"matches the footprint exactly" in a procurement audit would reasonably conclude the connector had
been checked, and the one question that mattered — *is 14.95 mm of board in front of its mouth* —
was not in that column's scope and was in nobody else's either. A correct check with a narrow scope
reads exactly like a broad one unless it says what it did not look at.

**And the `(net 5)` → `(net "ACC_X")` defect caught a third victim this session: me.** A scratch
script written to prove the `J2` move changed nothing electrical reported **367 of 371 pads had
changed net** — because its regex required a numeric net code and the committed, pcbnew-rewritten
board no longer carries one, so every pad in the *old* file parsed as `None`. It was caught in one
step only because the script asserted its own parse was non-empty before comparing. Written without
that assert it would have produced a terrifying and completely false diff. The real answer, once
the regex accepted both forms, is **0 of 371 changed**. Third occurrence, same file format, same
silence — put the guard in the throwaway scripts too, not just the committed ones.

Every one looked correct and exited cleanly. **Open the output and read it — never infer success
from the command.** The zero-segment router was caught by one number in a summary line; the BNC
hole was caught only because something else failed for an unrelated reason; and the via-clearance
bug was caught only by noticing that almost every DRC violation had a via on one side of it.

The newest entry is the sharpest, because it is this project repeating a defect it had already
written down: a regex that stopped matching when the file format changed underneath it, reported
zero, and would have been read as "no copper". `_segments()` now asserts that parsing nothing out
of a file containing `(segment` is a **parser** failure. Consider doing that everywhere a regex
reads a generated file — the pattern is always the same, and it is always silent.
