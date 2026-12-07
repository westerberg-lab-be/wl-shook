# wl-shook — NP-F battery power, hot-swappable, with an automatic swap marker

**Date:** 2026-12-06. **Status:** design, approaches chosen by the owner, not yet planned.
*(Status 2026-12-06, end of the plan: implemented in schematic, board, simulation and enclosure
by `docs/superpowers/plans/2026-12-06-wl-shook-npf-power.md` Tasks 1–8; nothing built or
measured. Current state: `docs/CHECKPOINT.md`.)*
**Supersedes:** `2026-08-13-wl-shook-design.md` §5.1 (rails), §5.2 (charging), §5.3 (isolation
interlock), §5.4 (the USB residual), and the §6 rows for *Charge status* and *USB CONNECTED*.
**Amends** that spec's §3 output contract and `docs/interface-note.md` with one new output level
(§6 below). Everything else in the original spec stands, including the signal chain (§4).

Nothing in this document is a measurement. Every figure is derived from a datasheet or from the
repository's own existing derivations, and is labelled where it is an estimate. Decisions marked
**[builder's call, made at design time]** were settled while writing this document rather than
by the owner; they are open to the owner's correction.

---

## 1. Why

The owner's words: run wl-shook from **Sony NP-F packs**, the battery wl-juicer will use, for two
reasons at once —

1. **One battery and one charger across the lab.** The lab will stock "any and all" NP-F sizes.
2. **Swap packs at the chair**, **mid-session but between trials**, ideally **hot-swapped**:
   something on the board holds power for **10–15 s** while the pack is out.

Charging moves **off the device**, into a commodity NP-F charger.

The owner also wants `wl-sync` to know when a swap happens — **but only if that can be
automated**. It can: the device marks the swap on its existing analog output (§6), and the NI
recording that already captures that channel captures every swap with no action from anyone.

The owner asked whether this adds electrical noise. On balance it removes the box's only switcher
and its only path to mains earth (§4.4), and adds three new paths that this design closes (§4.2).

## 2. Goals, non-goals, anti-goals

**Goals**

- Accept **every NP-F size** (NP-F550/570 through F970 and equivalents) — they share one rail and
  contact interface, so this is one mechanical interface, not several.
- **Hot-swap:** with the device ON, removing a pack and seating another within **15 s** does **not
  reset** the signal chain — the high-pass filters and RMS averaging keep their state, so there is
  no multi-second power-on settling transient (original spec §6) after the swap.
- **The swap is marked automatically** on the BNC output (§6): a distinct level for as long as no
  pack is seated and for a short hold after one is, so (a) every swap is in the NI record and
  (b) the mechanical jolt of seating a pack cannot reach `wl-sync`'s motion comparator as motion.
- **No switching regulator anywhere in the box** once the charge-pump doubler is removed.
- Keep the floating, battery-only grounding (`docs/interface-note.md`) and every existing output
  contract value unchanged; the swap marker is an addition below the pedestal, not a change to
  the transfer function.

  > **Qualification, 2026-12-06 (final review).** The grounding stays floating only with a
  > **port-less** NP-F pack, and never with a cable in a seated pack's port. Pack − is `AGND`
  > (`J1` pin 2), so a cable in a pack's own USB or other port bonds the analog ground to
  > whatever is at its other end — possibly mains earth — and a pack charging through that port
  > puts its charger, a switcher, on the supply. §4.4's "the one path that bonded … is gone" is
  > true of the box, not of every pack. `wl-juicer` excludes ported packs for this reason (its
  > local, unpushed `wl-juicer-build`, design spec §7.3, owner ruling R-L56 4). For `wl-shook`
  > the owner ruled the same on 2026-12-06 — **port-less packs only** — and `docs/interface-note.md`
  > carries it. The
  > original bullet is left as written.

**Non-goals**

- On-device charging of any kind. No USB port, no charger IC, no charge-status indicator.
- Reading the NP-F pack's InfoLithium data terminal. The third contact is left unconnected.
- A low-battery cutoff. Decision 9 of the original spec ("no low-battery cutoff") stands; the
  gauge is the warning.
- Changing `wl-sync`. Recording the marker needs nothing there. Acting on it **in real time**
  would need a level detector on `wl-sync`'s side; this design records that as a request (§9) and
  builds nothing outside this repository.
- Mechanical coupling of the added pack mass to the chair (spec §7.1). The owner has said this is
  not a concern for now and will be fixed separately (§9).

**Anti-goals — these would make it a failure even if it technically works**

- Bringing a switcher back in by the side door: an ideal-diode, inrush, comparator or analog-switch
  part with an internal charge pump or oscillator.
- A holdover that only works when the outgoing pack is nearly full. Packs are swapped when they
  are **low**; the holdover is sized for that case (§5.3).
- A swap marker that perturbs the normal output: in normal operation the override path must not
  change the transfer function beyond the contract's existing tolerances.
- Exposed battery contacts that are live from the board side while no pack is seated.
- A seated pack quietly drained while the box is switched OFF (§4.2).

## 3. Approaches considered

**Power and hot-swap**

| | Approach | Trade-off | |
|---|---|---|---|
| **A** | One external NP-F slide plate + on-board holdover capacitor | Accepts every size, minimal hardware; a large pack hangs outside the box | **Chosen** |
| B | Two external plates, diode-ORed | No holdover limit and nothing to size; double plate mass and size | Fallback if holdover proves impractical (§5.3) |
| C | Internal bay for NP-F550/570 only + holdover capacitor | Compact and sealed; rejects most of a mixed-size pool — works against "any and all" | Rejected |

**Telling `wl-sync` about a swap**

| | Approach | Trade-off | |
|---|---|---|---|
| **1** | Marker level on the existing BNC, below the pedestal | Automatic, no new cable, masks the seating jolt; output carries the marker instead of motion during a swap (fine between trials); contract amendment | **Chosen** |
| 2 | Separate marker line (second BNC or logic signal) | Real-time from the start, motion output untouched; new connector and cable, new `wl-sync` input, no longer "one analog output" | Rejected |
| 3 | Manual logging | Free; not automated | Rejected — the owner wanted it only if automated |

## 4. What changes electrically

### 4.1 Removed

The whole USB/charging chain and the doubler leave the power sheet (`hardware/gen/gen_shook_power.py`)
and the indicators sheet (`gen_shook_indicators.py`):

- **USB input:** `J2` (USB-C), the two 5.1 kΩ CC resistors, the VBUS input cap, the USB TVS and
  the common-mode choke Phase 2 added.
- **Charge path:** `Q1` (AO3401A interlock P-FET) and its pull-up, `U1` (BQ21040) with its TS,
  ISET, VCELL, STAT pull-up and VIN parts, the `VBUS_DET` divider.
- **Indicators that only existed for USB:** the charge-status LED and its resistor, and the
  **USB-CONNECTED LED** (currently `D11`, the THT `WP7113ID`) and its drive.
- **Doubler:** `U2` (LM2660), the bootstrap Schottky, the pump and reservoir caps, and Phase 2's
  100 µH / 10 µF LC.
- **Contract nets** `VBUS`, `SW_CHG_INH`, `CHG_STAT`, `VBUS_DET` cease to exist.
  `CONTRACT_NETS` shrinks to `VBAT`, `+5V5`, `+3V0REF`, `AGND` plus whatever the swap marker
  needs across sheets (§6), and every test that asserts the old list changes with it.

Designators will cascade (the generators number by order). The board/schematic agreement test
derives its comparison from both files, so it needs no designator list; any prose that names a
designator must be re-checked, as Phase 3 learned.

### 4.2 Added (power path)

In order from the pack inward:

1. **Pack connector.** Two-wire lead from the external NP-F plate to a board connector (the
   existing `J1` position may be reused). NP-F `+` and `−` only.
2. **Entry protection** — the treatment the USB input had, moved to the new external entry:
   - a **TVS** across the input, standoff above 8.4 V (2S full charge) and clamp well below the
     LP2951's 30 V absolute maximum;
   - a **ferrite + capacitor** low-pass before anything else, to keep RF picked up on the external
     pack and leads out of the supply.
3. **Reverse-current block — an ideal diode with no internal charge pump.** It stops the holdover
   capacitor back-feeding the plate's exposed contacts while no pack is seated (anti-goal), and
   it makes the pack side of the chain collapse when the pack leaves — which is what the swap
   marker senses (§6). Its forward drop comes straight out of the holdover window (§5.3), so a
   plain Schottky (~0.3 V) is a fallback, not the default. A P-channel-FET-based controller is the
   expected class; the builder selects the part.

   > **Scope, 2026-12-06 (final review).** Shown for `SW1` **ON** only: with the pack out the
   > plate contacts fall below 0.5 V in 399 ms and settle at 0.39 V (simulated,
   > `hardware/spice/results.md`). With `SW1` **OFF** and the pack out, the FET still blocks, but
   > the LTC4412HV stays powered from the charged bank (`SENSE`) and its ground current, with the
   > BSS138 off, can return only through the 100 k bleed into `PACK_F` and the 4.01 MΩ sense
   > divider. `PACK_RAW` may then sit at a µA-limited voltage, anywhere from ~0.4 V to several
   > volts — **derived, not simulated** (the controller model enables only above 2.5 V). That
   > case is open and is a bench item (original spec §8.2a). No circuit change. The original
   > text is left as written.
4. **Inrush limiting.** Seating a fresh pack against a discharged holdover bank must not trip the
   pack's protection or arc at the contacts. Requirement, not mechanism: inrush bounded (the
   builder sets the number from the chosen pack-protection and contact data) and **steady-state
   series drop at the design load ≤ 50 mV**, because every millivolt there is holdover window.
5. **Holdover capacitor bank** (§5.3), with cell balancing appropriate to series supercapacitors.
6. **Power switch `SW1`.** Pole 1 still gates the rails; **pole 2 is now unused** (the charger
   interlock it served is gone). **[builder's call, made at design time]** `SW1` must be rated
   for ≥ 8.4 V DC and for closing onto the holdover bank. The repository does not record
   `JS202011CQN`'s DC rating; check the C&K datasheet. If it is not rated, **replace the switch**
   and accept the new footprint and lid opening — running a switch past its rating is not an
   option.

**Order matters: holdover bank *upstream* of `SW1`.** Switching OFF then removes power instantly
rather than leaving the box running down the capacitor, and a swap is done with the switch left
ON. Chain: `pack → TVS → ferrite/C → ideal diode + inrush → holdover bank → SW1 → VBAT`.

**OFF-state drain. [builder's call, made at design time]** Because the bank and the parts ahead
of it stay connected to a seated pack when `SW1` is OFF, their combined standing current (bank
leakage, balancing, ideal-diode quiescent, TVS leakage, any pack-present sense bleed) must be
**≤ 20 µA total**, so a pack left on the box survives months, not days. This rules out simple
resistor balancing across the supercapacitors (typically 0.1–1 mA); use low-leakage balancing
parts or a cell arrangement that needs none.

### 4.3 Changed

- **+5V5 now comes straight from `VBAT`** through the existing **LP2951** — no doubler. Its input
  is now 2S pack voltage (~6.0–8.4 V nominal; confirm the low end from the chosen packs'
  protection data). The LDO, its 34.8 k/10.0 k divider, the 1 Ω ESR resistor and the output cap
  stay. **Design-review row 12 (`+5V5` loop stability) must be re-evaluated**: its analysis
  assumed the doubler/LC source, which no longer exists.
- **Headroom.** The existing budget (generator lines ~1288–1312) puts the worst-case-high `+5V5`
  target at 5.609 V and the LP2951 worst-case dropout at ~117 mV at 10 mA, so the LDO needs
  **≈ 5.73 V at its input** plus the new series drops (ideal diode, ferrite DCR, inrush element).
  This number, **V_min_LDO**, is the floor of the holdover window and is re-derived as one
  budget, not assumed.

  > **Correction, 2026-12-06 (Task 1 review).** The sentence above over-counts. During holdover
  > the pack is gone and the bank feeds `VBAT` through `SW1` alone: the ideal diode, the ferrite
  > and the inrush element sit between the pack and the bank, out of the discharge path. So
  > V_min_LDO adds **only `SW1`'s contact drop** to the ≈ 5.73 V, which is what
  > `hardware/gen/npf_budget.py`'s `v_min_ldo()` implements (5.7262 V). The original sentence is
  > left as written.
- **Battery gauge.** `gen_shook_indicators.py`'s `GAUGE_CHANNELS` targets **3.50 / 3.70 / 3.90 V**
  per cell (set by the 2026-08-15 ruling to follow the Li discharge curve). **[builder's call,
  made at design time]** Halve the `VBAT_SENSE` divider ratio and leave the threshold ladder
  unchanged, so the same per-cell ruling carries over to 2S: the gauge reads **7.0 / 7.4 / 7.8 V**.
  The gauge LEDs' series resistors and the LM339's supply (`TEST_BTN`, switched from `VBAT`) see
  roughly double the voltage and **must be re-sized**. The gauge stays **momentary** (TEST
  button), per §6 of the original spec — no continuously lit LED.
- **"Swap soon."** The lowest bar (GAUGE1, **7.0 V**) is the swap cue: **swap, between trials,
  while at least one bar lights.** The holdover is sized to start from that threshold (§5.3).

  > **Note, 2026-12-06 (final review).** 6.98 V is GAUGE1's *nominal* realized threshold. At its
  > worst-case low — 1 % dividers, REF3030 0.55 % over 0–70 °C, and the LM339's offset voltage
  > and input currents over 0–70 °C (TI SLCS006Z §6.10, p. 10) — the cue can fire at **6.516 V**
  > (6.654 V leaving out the input currents; 6.709 V at 25 °C without them). From there an
  > end-of-life bank carries the 10 mA design floor for **11.4 s**, and the 5.94 mA datasheet-
  > maximum load for **≥ 19.9 s** (`npf_budget.gauge1_cue_min_v()`, `holdover_eol_s()`; derived,
  > not measured). So **15 s at end of life relies on the 10 mA floor being pessimistic**; the
  > nominal sizing (§5.3) is unchanged. **The owner accepted this on 2026-12-06** rather than
  > raise GAUGE1; the first unit's timed 15 s swap is the check.

### 4.4 Noise, stated

- **Better:** the 80 kHz LM2660 is gone — no switcher remains. The USB port, the one path that
  bonded the floating analog ground to mains earth (§5.4 of the original spec), is gone.
- **New paths, closed by §4.2:** exposed contacts touched at every swap (ESD → TVS); external pack
  and leads as an antenna (RF → ferrite/C at the entry); ideal diode, comparator and analog switch
  (must not switch internally — anti-goal).
- **The swap-in step.** Seating a fresh pack can raise the bank voltage by ~1.5 V in
  milliseconds. It reaches the signal chain through LP2951 line regulation, then REF3030's supply
  rejection, then the ADXL354, whose output is ratiometric to the 3.0 V reference — so a residual
  step looks like motion to the 2 Hz high-pass. **Estimated** at microvolts at the sensor. It also
  lands inside the marker's hold (§6), so it cannot reach `wl-sync` as motion either way; the
  acceptance criterion (§8) checks the output after the hold releases.

## 5. Hot-swap holdover

### 5.1 What has to stay up

Everything downstream of `SW1`: `+5V5`, `+3V0REF`, the sensor, the full signal chain, and the
swap-marker circuit (§6), for the whole swap. The gauge is momentary and is not expected to be
pressed during a swap.

### 5.2 The load

The original spec estimates **6–10 mA**, "dominated by indicators". With the charge-status and
USB-CONNECTED LEDs removed and the gauge momentary, the continuous load is the signal chain, LDO,
reference and marker circuit. **The builder derives the worst-case continuous draw from datasheet
maxima** (three LTC1966, three MCP6004, ADXL354, REF3030, LP2951 quiescent, the marker's
comparator and switch, LM339 off) and uses the larger of that and **10 mA** — the spec's upper
bound stays a floor on the design load until it is measured.

### 5.3 Sizing rule

`C ≥ I_load × t_hold / (V_start − V_min_LDO)`, with

- `t_hold` = **15 s** (the owner's upper figure);
- `V_start` = the GAUGE1 threshold (**7.0 V**) minus the inrush element's drop;
- `V_min_LDO` from §4.3 (≈ 5.73 V plus series drops).

> **Correction, 2026-12-06 (Task 1 review).** The two bullets above over-count. During holdover
> the pack and its series parts (ideal diode, inrush element, ferrite) are out of the discharge
> path, so **`V_start` is GAUGE1's realized threshold measured at `VBAT`** — which is the bank —
> **with no inrush-drop subtraction**, and `V_min_LDO` adds only `SW1`'s contact drop (see the
> §4.3 note). `hardware/gen/npf_budget.py` implements it this way (`v_start()`,
> `v_min_ldo()`). The original bullets are left as written.

At 10 mA and a ~1.2 V window this gives **≈ 0.125 F**. Derate for supercapacitor capacitance
tolerance (commonly −20 %), ageing over the design life, and ESR drop at the load current: the
expected result is **~0.2 F at ≥ 10 V rated** (e.g. four 2.7 V cells in series). Indicative only;
the builder sizes it from the chosen part's datasheet.

If the derived load makes the bank impractical on this board (area, height, cost, or the 20 µA
OFF-drain limit), stop and bring it back to the owner: approach B (two plates) is the fallback,
not a bigger compromise.

## 6. The swap marker

### 6.1 Behaviour

| Condition | Output |
|---|---|
| Normal operation | Unchanged: `0.250 V + 4.750 V × (a_rms / FS)` |
| **No pack seated** (device ON, running on holdover) | **Swap marker, 0.125 V** |
| **Pack just seated** | Marker held for **T_hold = 2 s** after the pack-present edge, then normal output resumes |
| Holdover exhausted before a pack returns | Output collapses toward 0 V — "not alive", exactly as the existing contract already reads a dead device |
| Device OFF | 0 V, as today |

0.125 V sits between "dead" (0 V) and the pedestal (0.250 V), so the NI record distinguishes all
three. **[builder's call, made at design time]** the 0.125 V level and its tolerance (derive it
from `+3V0REF`, as the pedestal is; tolerance tight enough that it can never be confused with
either neighbour across the output's own error budget), and `T_hold` = 2 s — enough for the
seating jolt and the fresh pack's supply step to pass at the default 187 ms averaging. At the
1.02 s averaging-bank position a jolt's tail can outlast 2 s; the builder may make `T_hold`
follow the averaging bank or document the limit.

> **Ruling, 2026-12-06 (plan Task 1, recorded here at the final review).** The 1.5–3.0 s hold
> window must hold for any pack absence of 1 s or more (a deliberate swap). A shorter, accidental
> knock-out may hold less, but at least **1.0 s**. **Detection-edge exception:** an absence that
> only just outlasts detection (the `PACK_F` fall, ≤ 59.9 ms worst case) leaves the hold timer
> barely set, so its worst-case hold runs up from 0 s at that edge. It reaches 1.0 s at a
> 65.6 ms absence and 1.5 s at 68.5 ms (`npf_budget.knockout_hold_edge_s()`); from 70 ms up it
> is ≥ 1.60 s. So the ≥ 1.0 s floor holds for absences of ~70 ms or more, not for those between
> ~60 and ~70 ms (`tests/test_npf_budget.py`). Derived, not measured.

### 6.2 Mechanism (requirements, not a circuit)

- **Pack-present sense** on the pack side of the ideal diode, which collapses when the pack is
  removed because the ideal diode blocks back-feed. Threshold with hysteresis, clear of both a
  low pack (≥ 6.0 V) and of contact bounce. Any bleed needed to make that node fall promptly
  counts against the 20 µA OFF-drain budget.
- **Hold timer** for `T_hold` after the pack-present edge.
- **Output override** that selects the marker level instead of the normal output, placed so the
  marker reaches the BNC through the existing output buffer and its 100 Ω series resistor and
  clamps. In normal operation the override must not alter the transfer function beyond the
  contract's existing tolerances, and its leakage and on-resistance are part of that budget.
- **Powered from the held-up rail** (downstream of `SW1`), so it works throughout a swap and is
  simply off when the device is off.
- No part with an internal oscillator or charge pump (anti-goal). The LM339's spare fourth channel
  is available, but it is powered only while TEST is held (`TEST_BTN` is its V+); using it means
  re-gating that supply, which is the builder's call against the gauge's own current budget.

### 6.3 Contract amendment

`docs/interface-note.md` gains a row for the marker and its timing, and its "What the pedestal is
for" section gains a paragraph: a sample at 0.125 V means *alive, pack being swapped*. The
`wl-works` checklist items that note hands over change (§9).

## 7. Enclosure

- **Remove** the 18650 floor bay (`BAY_*`, `CELL_*`), the battery hatch (`build_battery_hatch()`),
  the recessed USB-C port and its surround, and the lid opening for the USB-CONNECTED LED. The
  shell returns toward the board's own footprint in Y (the bay was the only reason it grew to
  98 mm).
- **Add** a mount for a **commercial NP-F battery plate** — a bought holder with its own spring
  contacts and slide rails, fastened to the enclosure and wired in. Contacts are not printed.
- **Placement face — builder's call, with constraints:** not the chair-mounting face; must not
  cover or block `J3` (BNC), `SW1`, `SW2`, `RV1` access or any indicator; the largest pack (F970)
  must clear the chair hardware the box mounts to as far as the repository knows it; the lid's
  clamp-pillar preload must not be disturbed by pack insertion. The lid top is the expected
  candidate.
- `INNER_H_MM` is bound by three parts today (the 18650, the THT LED, `J3`'s barrel). Two of the
  three leave; **re-derive it** — `J3` likely becomes the only bound. Every quantity derived from
  it (the clamp-pillar chain) is re-derived, not scaled, exactly as Task 12d did. If `SW1` changes
  part (§4.2), its lid opening changes with it.
- Entry wiring passes through the shell with strain relief; the plate's lead is the box's only
  external conductor besides the BNC.

## 8. Acceptance

Before fab outputs (Phase 3 Task 11) are generated from the revised board:

1. ERC 0; DRC on the **filled** board: 0 unconnected, no new non-cosmetic findings.
2. `+5V5` headroom budget re-closed on paper from VBAT's new range, as one budget (§4.3).
3. Holdover sizing derived and recorded (§5), with the load derivation and the OFF-drain total.
4. **Simulation (ngspice).** Behavioural models are acceptable where no vendor model runs in
   ngspice — the ADXL354 as a driven source, the LTC1966 as a square / average-through-its-real-
   averaging-cap / square-root block — each labelled as such. Results are labelled *simulated*,
   never measured. The simulation must show, at `SHOOK_OUT`:
   - (a) the rails stay in regulation through a 15 s pack-absent interval starting at `V_start`;
   - (b) the marker appears within a stated time of pack removal, holds for `T_hold` after
     re-seating, and sits at 0.125 V within its tolerance;
   - (c) **[builder's call, made at design time]** after the hold releases, with no motion
     applied, the output is within **±10 mV** (0.2 % of full scale) of its pre-swap resting value;
   - (d) in normal operation, the override path changes the output by less than the contract's
     existing tolerance.
5. Test suite green, with the removed nets/parts' tests replaced by tests for the new chain:
   contract nets, entry protection present, ideal-diode orientation, holdover bank upstream of
   `SW1`, marker circuit present and powered from the held-up rail.
6. Bench verification of 4(a)–(d) and the OFF-drain current is added to the original spec's §8
   acceptance test, to be run on the first built unit.

## 9. Left open, and to whom

- **Builder:** every part selection (TVS, ferrite, ideal-diode controller + FET, inrush element,
  supercapacitors and balancing, marker comparator / timer / analog switch, NP-F plate, board
  connector, `SW1` if it must change), the plate's face and fastening, all placement and routing.
- **Owner, later:** the mechanical coupling of the added pack mass (§2 non-goals).
- **Other repositories — recorded here, not changed by this work:**
  - `wl-sync`: to act on a swap **in real time**, a level detector for the 0.125 V marker on its
    side. Recording needs nothing. To be raised in that repository, not built here.
  - `wl-juicer`'s documents describe its pack as "2S2P Li-ion, protected/BMS" on a JST-VH
    connector and do not mention NP-F. If NP-F is the lab decision, it belongs there too.

    > **Correction, 2026-12-06 (plan Task 8), read in that repository.** This is still true of
    > everything `wl-juicer` has published: its `main`, and its `origin/wl-juicer-build`
    > (`fab3534`, 2026-11-07), both give the pack as "2S2P Li-ion, ~7 Ah, ~52 Wh" and say
    > nothing of NP-F. It is not true of the **local, unpushed** `wl-juicer-build` on the
    > owner's machine, 69 commits ahead of `origin/wl-juicer-build` as of 2026-12-06, where the
    > same spec's §7.3 ("Battery entry", changed at its Step 9e) takes two NP-F L-series 2S packs
    > on two SWIT S-7000F plates, charged off the box. The open item is therefore that branch
    > being pushed and reaching `main`, not a change still to be proposed. The original bullet
    > is left as written.
  - `docs/interface-note.md` hands `wl-works` a checklist line, *"wl-shook USB … DISCONNECTED"*.
    It becomes obsolete. The note is updated in this repo; the `wl-works` line should be retired
    and replaced with the swap rule (*swap between trials when one gauge bar remains*) and a note
    that swaps appear in the record at 0.125 V.

    > **Correction, 2026-12-06 (plan Task 8), read in that repository.** There is no `wl-works`
    > line to retire: `git grep -i -w wl-shook` over every local and remote ref of `wl-works`
    > finds nothing. The USB line was handed over in this repository's interface note and never
    > carried into any `wl-works` branch. The item is instead: when a pre-session checklist is
    > written there, it carries the swap line, not the USB line. The original bullet is left as
    > written.
- **`wl.yaml`:** no change expected — no software dependency, deployment target or developer tool
  changes. Re-check at the end per the repository's CLAUDE.md.

## 10. Relation to work in flight

Phase 3 (4-layer board) has Task 10 (retire the island stitcher) and Task 11 (fab outputs) left.
*(2026-12-07: both are done. Task 10 closed in fab-prep Task 1 on 2026-12-06, which deleted
`stitch_ground_islands.py`; Task 11's outputs are in `hardware/shook/fab/`, fab-prep Tasks 6–7.)*
Task 10 is independent of this design and can proceed. **Task 11 must wait for this work**, or its
fab outputs would bake in the single-cell, USB-charged power design. Phase 3's placement tests for
the doubler (`test_the_pump_capacitor_sits_hard_against_the_doubler`,
`test_the_doubler_lc_sits_between_the_doubler_and_the_ldo`) and the floorplan's doubler-corner
reservation retire with the doubler.
