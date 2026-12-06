# Task 5 report: ngspice simulation of the NP-F hot-swap and swap marker

**Status: DONE_WITH_CONCERNS.** Everything is simulated, not measured.

Commit: `3ca298f test(spice): hot-swap, swap marker and failure cases simulated in ngspice`.

## Benches and models

- `hardware/spice/run.py` builds each bench on every call from:
  - the exported netlist. Every R, C, diode, ferrite, jumper and trimmer on the bench's nets goes
    in with its netlist value. ICs are found by MPN and wired by pin function, using the netlist's
    `pinfunction`. MCP6004 units are found by pin number from the datasheet pinout. Designators
    appear only in comments.
  - `npf_budget`: the bank and inrush corners, the design load, the LP2951 dropout, the back-feed
    bound.
  - a cross-check of 20 netlist values against `npf_budget`. If any differ, the run raises
    instead of simulating.

  The `.cir` files are templates. The filled benches go to `hardware/spice/out/`, which is
  git-ignored. Results are cached by a hash of the bench text plus `models.lib`, so a value
  change cannot produce a stale result. `simulate(bench, **scenario)` follows the brief's
  interface and adds these keywords: `bank`, `corner`, `out_filt_sine`, `override`,
  `motion_g`, `jp2`, `t_stop`, `tmax`.
- **power_path** covers the pack through to `SHOOK_OUT`. That includes the BSS138-gated
  `GND_SW`, the BAT54 clamp and the bleed, as the controller ruled. The chain ahead of
  `OUT_FILT` is held at its resting level, which is the pedestal ratio of `+3V0REF`.
- **swap_step** covers the full three-axis signal chain. It replays power_path's own `+5V5`,
  `+3V0REF` and `SWAP` waveforms for the same scenario. Both rails are replayed, not just
  `+3V0REF`, because the LTC1966 bias divider sits on `+5V5`, and that turned out to be the
  dominant path (Concern 3).
- **Models** (`models.lib`; each one is labelled with its source and what it omits):
  - LP2951:
    - set point from the real divider, with Vref 1.235 V;
    - line regulation 0.2 % max (SNVS764R), spread linearly;
    - ripple-rejection envelope drawn on or above Fig. 6-21;
    - dropout shaped to the datasheet's own 100 mV definition, at `npf_budget`'s dropout.
  - REF3030: 375 µV/V line regulation and the PSRR line of Fig. 6-38.
  - LTC4412HV: enable relative to its own GND, VFR / IG(SNK) / IG(SRC), reverse turn-off, gate
    clamp, IQ.
  - TLV7032: typical VHYS 10 mV, tPD 3 µs, power-on reset low below 1.6 V and for tON.
  - TS12A12511: RON max, tON/tOFF max (break-before-make), 50 nA leakage.
  - MCP6004: 1 MHz, AOL at the 88 dB minimum.
  - LTC1966: square → 85 kΩ into the real C_AVE → square root, plus the 8 MΩ input.
  - ADXL354: 0 g output ratiometric to `+3V0REF`, as the brief directs.
  - DGH cell: C, ESR and leakage per corner.
  - Discretes: fitted to datasheet points.
- **TLV7032 power-on reset**, as the controller asked: it is modelled. In the empty-bank insertion
  the device powers up with a pack seated, and `SWAP` stays at 0 V throughout (no marker).
- **Pack internal resistance: 20 mΩ**, chosen as stated. It is below any protected 2S pack, so
  it overstates inrush.
- **Corners.** The swap runs use the end-of-life bank (0.63 F and 1.6 Ω per cell). The inrush run
  puts every uncertain series term at its low end. Comparator and diode values are nominal, so
  the hold numbers are nominal; the corner analysis is still `npf_budget.t_hold_s`.

### Bugs found and fixed while building the benches

These are all bench bugs, not design bugs:

1. **ngspice treats any node named `gnd` as ground.** The LTC4412HV's GND port was silently
   shorted to 0. That made the `GND_SW` gating fictitious, and in the first inrush run it pulled
   GATE 7 V below GND. Fixed by renaming the port to `gndpin`.
2. **The DC operating point would not converge** because the ideal-diode gate loop and the LDO
   interact. Runs now start from `.ic` values taken from the end of a 3 s settle pre-run, so
   t = 0 is settled to well under a microvolt. This matters to (c): the first, unsettled attempt
   carried a 1 mV `+5V5` start-up step into the "before" rest, through the LTC1966's 8 s input
   recovery.
3. **Model fixes:**
   - The LTC4412 gate sink was given ground compliance (the datasheet says it "stops when GATE
     reaches ground").
   - The source currents were moved to the supplying pin. Before this, 2.5 µA was being drawn out
     of `PACK_F`, which hid part of the back-feed.
   - The smooth-min was rewritten so it cannot overflow.

## Scenario numbers (simulated)

Reproduce with `python3 hardware/spice/run.py --results`.

| Scenario | Criterion | Simulated |
|---|---|---|
| (a) rails, 15 s swap from 6.98 V, end-of-life bank | +5V5 ptp < 10 mV, +3V0REF ptp < 1 mV | 2.9 mV (5.5293–5.5322 V), 0.46 mV; VBAT 6.910 → 5.866 V (V_min_LDO 5.726 V) |
| (b) marker latency | ≤ 100 ms | 33 ms |
| (b) marker level | 0.125 ± 0.025 V | 124.0 mV, flat |
| (b) hold after reseat | 1.5–3.0 s | 2.044 s (`npf_budget` nominal: 2.040 s); one SWAP edge |
| (c) rest after hold, JP2 default | ±10 mV | +6.5 mV max (+6.1 mV at end of run) |
| (c) JP2 alt (0.25 g) | — (not a test) | +26.0 mV (Concern 3) |
| (d) override vs wire, 0.25–5 V sine | < 1 mV | 0.62 µV |
| Bounce, 5 edges in 20 ms | one marker, timed from the last edge | 1 edge; release 2.02 s after the last edge |
| Empty-bank insertion | ≤ 1.881 A | 1.709 A from 2 µs; +5V5 regulated at 1.58 s; no marker |
| Same insertion, first µs | — | 420 A for ~0.7 µs (entry C; Concern 2) |
| Overlong 60 s | SHOOK_OUT < 50 mV | 124.0 mV (nom), 114.8 mV (eol): xfail (Concern 1) |
| SW1 OFF | < 50 mV within 1 s | 1.4 ms |
| Plate contacts | < 0.5 V within 1 s | 0.5 V at 399 ms; settles at 0.391 V |
| LTC4412 GATE − GND | ≥ −0.3 V (abs max) | inrush −0.11 V; steady OFF −0.04 V; switch-off −0.40 V for ~0.5 ms (Concern 4) |

Timestep check: rerunning the swap at `tmax` 0.1 ms instead of 1 ms changes latency by
0.6 ms and release by 0.5 ms. The rail ptp values are identical.

## Design values changed

None, and the schematic is untouched, so no ERC or regeneration was needed. Every failure found
is either a topology question (Concern 1) or outside the tests the brief specifies (Concerns 2–4).
Those are reported rather than redesigned.

## Concerns

1. **The overlong swap is a design miss that needs a topology change.**
   - **Evidence:** 60 s after removal the bank is still at 4.43 V (nominal) or 2.94 V
     (end-of-life), `+3V0REF` still regulates, and the marker is on: 124 mV and 115 mV.
   - **Timeline:**

     | Event | End-of-life bank | Nominal bank |
     |---|---|---|
     | +5V5 leaves regulation | 21 s | 35 s |
     | +3V0REF < 2.994 V | 57 s | 91 s |
     | SHOOK_OUT < 50 mV | 99 s | 158 s |

     These are at the 10 mA design load. The real load is lower, so the times would be longer.
   - **Why no value fix:** a bank that empties in 60 s (~0.1 F at 10 mA) cannot also hold for
     15 s at end of life.
   - **What a fix needs:** an exhaustion detector. One candidate is the LP2951 ERROR pin, which is
     unconnected, gating the output.
   - **Test status:** `xfail(strict=True)` with this reason. The threshold is unchanged. **The
     controller decides.**
2. **Entry-capacitor charging spike on every insertion.**
   - `PACK_F` collapses when the pack leaves. When a pack is seated again, the 1 µF entry cap
     charges straight from the pack.
   - In this model, which has no lead inductance, that is 420 A for under 1 µs (8.4 µC).
   - The inrush test measures pack current from 2 µs after contact. This is documented in the
     test's docstring and in `results.md`. Measured that way it compares the bank inrush, which
     is what the 4.7 Ω and `npf_budget` bound, against the bound.
   - If the controller wants the spike itself held to the 2 A contact rating, the test as
     literally briefed fails. A fix would need series impedance ahead of the entry C, or a
     ruling that sub-µs capacitor charging is outside J1's continuous rating.
   - Lead ringing could also overshoot PACK_RAW; the SMAJ11A clamps it. That was not simulated.
3. **§8.4(c) fails at the JP2 0.25 g position: 26 mV.** It passes at the default position
   (6.5 mV).
   - **Mechanism:**
     1. Reseating raises VBAT.
     2. LP2951 line regulation moves +5V5 by about 1 mV.
     3. The LTC1966 IN2 divider on +5V5 follows at once.
     4. IN1 lags, because it settles through 1 µF into the 8 MΩ input (τ = 8 s).
     5. The LTC1966 reads the 0.3 mV difference as RMS, and the gain stage multiplies it (×11
        default, ×44 alternative).
   - **Candidate value fix (not applied):** C25, C29 and C33 at 0.1 µF give 1.7 mV and 6.9 mV in
     a what-if run. It changes the detector sheet's documented 0.02 Hz coupling corner to 0.2 Hz.
   - **Sensitivity:** the result scales with the LP2951 line regulation used, which is the 0.2 %
     maximum. The typical 0.03 % would shrink it about 7×.
4. **LTC4412HV GATE sits about 0.4 V below its GND for about 0.5 ms at switch-off.**
   - **Why:** GND_SW rises through the 100 k bleed faster than the gate discharges through 1.5 M.
     The current is bleed-limited to about 20 µA. The BAT54 clamp holds the steady state at
     −0.04 V.
   - **How the model shows it:** through an **assumed** GND-to-GATE junction. The −0.3 V
     absolute maximum implies one, but the datasheet does not draw it. Without that junction the
     model would show −2.3 V, which is unphysical.
   - The earlier review rounds covered only the steady state. **Whether this transient matters is
     a question for ADI data.**
5. **Other modelling limits:**
   - The marker and hold runs are nominal, not worst-case.
   - The ADXL354 has no supply rejection, which overstates the swap's effect.
   - There is no sensor noise. With zero motion, the RMS of any DC residual is the whole
     residual. With real noise, the two add in quadrature, which is smaller.
   - Temperature is not modelled.
   - The receiver load (1 MΩ) is assumed.

## TDD evidence

- **RED:** `python3 -m pytest -q tests/test_spice.py` →
  `E ModuleNotFoundError: No module named 'hardware.spice.run'`,
  `1 error during collection`.
- **Intermediate (real failures, then investigated):**
  - Run 1: `3 failed, 8 passed`.
    - Rest: ngspice failed because of a `v(0)` save bug and non-increasing PWL times.
    - Inrush: 419.97 A, the entry C (Concern 2).
    - Overlong: 0.124 V.
  - After the `gnd` port fix, inrush became 1.709 A from 2 µs.
- **GREEN:**
  - `python3 -m pytest -q tests/test_spice.py` → `10 passed, 1 xfailed` (cold cache 25.4 s,
    including the kicad-cli export; warm 1.5 s).
  - `python3 -m pytest -q -m "not committed_board"` → `149 passed, 33 deselected, 1 xfailed in
    13.90s` (baseline 139 + 10).
  - `wl-check` → only the pre-existing note `C007 no status block`.
- **Runtime:** the whole spice module takes about 25 s cold and 1.5 s warm. `--results`, which
  adds two 300 s overlong runs, takes about 10 s cold.

## Files

New:
- `hardware/spice/run.py`
- `hardware/spice/models.lib`
- `hardware/spice/power_path.cir` (template)
- `hardware/spice/swap_step.cir` (template)
- `hardware/spice/results.md`
- `hardware/spice/.gitignore` (`out/`)
- `tests/test_spice.py`

Modified:
- `wl.yaml`: adds ngspice to third_party, with a why.
- `pyproject.toml`: adds numpy to the dev extra.

## Concern fixes (controller rulings C1, C3, C4; C2 accepted as reported)

Everything below is **simulated, not measured** (ngspice-47 on generated benches; numbers from
`python3 hardware/spice/run.py --results`).

### C1: an exhausted holdover now reads dead

**Mechanism.** A TLV7041DBVR comparator (open drain, TI SLVSE13J, single-channel member of the
TLV7032's datasheet), placed on the detector sheet:
- Supplied from `+5V5`/`AGND`.
- IN+ (pin 3) is `VBAT_UV`, which is `VBAT` through a 909k / 1.05M divider at 0.1 %. Both are E96
  values; neither is used elsewhere, so the 0.1 % parts get their own BOM lines.
- IN− (pin 4) is `+3V0REF`.
- OUT (pin 1, Table 4-1 SOT-23) is `MARK_V`.
- Bypass is 0.1 µF.

When `VBAT` falls below the trip, the output sinks `MARK_V`, the marker level, to `AGND`, so the
switched output reads about 13.5 mV. That figure uses the 23.2k/1.00k divider against a 117 Ω
sink, derived from VOL 350 mV **max** at 3 mA, 5 V (§5.8).

**Constraints.**
- Nothing new draws upstream of SW1. The divider hangs on `VBAT`, about 4.3 µA while ON, and
  takes no part in the OFF drain. The OFF-drain netlist test still passes unchanged.
- Normal-operation error is about 0. `MARK_V` reaches the output only through the SPDT's NO
  throw, which is open in normal operation. The off-state leakage is 100 pA typ into roughly
  1 kΩ, about 0.1 µV. The §8.4(d) switch-vs-wire difference is still 0.62 µV.
- The part has no oscillator or charge pump: the §6.2 block diagram shows none. It is added to
  `npf_budget.NON_SWITCHING` with that citation and to `PARTS["rail_fail_comparator"]`.
- Supply current is 335 / 900 nA typ / max (§5.8) and is in `LOAD_MA`.

**Low-VIN behaviour.** The POR keeps the open drain high-impedance below VS 1.6 V (§6.4). The
override therefore releases only once `+5V5` itself has collapsed.

**Trip window** (`npf_budget.rail_fail_trip_v`), with these assumptions:
- REF3030 at 0.2 % initial plus 50 ppm/°C over 0–70 °C. The LTC1966C is the board's
  narrowest-rated part.
- Resistors at 0.1 % and 25 ppm/°C.
- VIO ±8 mV and VHYS up to 25 mV.

| Point | VBAT |
|---|---|
| Trip, worst-case low | 5.517 V |
| Trip, nominal | 5.597 V |
| Trip, worst-case high | 5.654 V |
| Floor: +5V5 leaves regulation (5.340 + dropout + SW1) | 5.457 V |
| Ceiling: V_min_LDO, the 15 s swap cue | 5.726 V |

The worst-case trip range 5.517–5.654 V sits inside the 5.457–5.726 V window, so the override
cannot fire during a 15 s swap.

**ERROR pin rejected.** SLVS582L §5.5, note 4 puts the ERROR threshold 75 mV typ / 95 mV max
(25 °C) and 140 mV max (over temperature) below Vref. That is 6 % typ / 7.7 % max below nominal,
or `+5V5` ≈ 5.20 V / 4.91 V. Reaching it takes a further ≥ 0.14 V of droop below 5.340 V: 2.2 s
on the end-of-life bank (63 mV/s at 10 mA) and 3.5 s on the nominal bank (40 mV/s). Both miss the
2 s criterion. ERROR VOL is also specified only at VIN ≥ 2 V (250 mV at 400 µA, 25 °C).

**Simulated** (60 s absence, swap from the cue):

| Bank | Override trips | `+5V5` leaves regulation | Max `SHOOK_OUT`, t_leave + 2 s to 60 s |
|---|---|---|---|
| Nominal | 31.7 s | 34.9 s | 13.5 mV |
| End-of-life | 19.2 s | 21.3 s | 13.5 mV |

The override trips 3.3 s (nominal) and 2.1 s (end-of-life) before `+5V5` leaves regulation.

**Tests.**
- `test_an_overlong_swap_reads_as_dead_not_as_a_swap[nom|eol]` is now a strict pass with no
  xfail. It requires that `+5V5` actually leaves regulation (more than 2 s before re-seat), then
  max `SHOOK_OUT` over [t_leave + 2 s, t_in] < 50 mV.
- Guard: `test_without_the_override_an_overlong_swap_still_reads_as_a_swap` runs with
  `rail_fail=False` and sees about 124 mV.
- Netlist: `test_rail_failure_override_reads_vbat_against_the_reference_and_sinks_the_marker`
  pins it by function. It checks the MPN, OUT pin 1 on `MARK_V`, `-` on `+3V0REF`, `+` on the
  divider tap, the divider values matching the budget at 0.1 %, V+/V− on `+5V5`/`AGND`, and the
  netlist trip falling inside the window.
- Budget: the trip sits inside the window and the part is in NON_SWITCHING.

**Open, beyond the ruling's 60 s scenario.** In a longer absence `+5V5` eventually falls below
about 1.6 V: at 79 s on the end-of-life bank, 126 s on the nominal one. Both comparators' PORs
then release, `SWAP` drops, and the bench's ideal `OUT_FILT` source gives up to 131 mV until
99 s / 158 s. Every MCP6004 is then below its 1.8 V minimum supply, so this reflects the models,
not the part. Recorded in results.md, Finding 1.

### C3: LTC1966 coupling caps changed from 1 µF to 0.1 µF (applied; the < 1 % condition holds)

**In-band gain.** With ZIN 8 MΩ, which is **typical only** (no minimum is specified):
- The corner moves to 0.199 Hz.
- Analytic |H| is 0.99509 at 2 Hz and 0.99980 at 10 Hz.
- Simulated with `swap_step`, 0.25 g on all axes, measuring output above rest, 0.1 µF against
  1 µF:

| Frequency | 0.1 µF | 1 µF | Change |
|---|---|---|---|
| 2 Hz | 636.70 mV | 639.80 mV | −0.485 % |
| 10 Hz | 1146.24 mV | 1146.51 mV | −0.023 % |

The 2 Hz change stays under 1 % while Cc × ZIN ≥ 0.56 s, i.e. ZIN ≥ 6.2 MΩ (22 % below typical)
with Cc at −10 %.

**§8.4(c) step after re-seating.**

| JP2 setting | 1 µF | 0.1 µF |
|---|---|---|
| Default (1.0 g FS) | 6.47 mV | 1.73 mV |
| Alternative (0.25 g FS) | 25.99 mV | 6.93 mV |

**Tests.**
- The rest-return test is parametrized over jp2 = default and alt.
- New SPICE test: `test_the_0p1uf_coupling_caps_move_in_band_gain_by_under_one_percent[2|10 Hz]`,
  run through the `cc_f` comparison switch.
- New netlist test: `test_ltc1966_coupling_caps_are_0p1uf_and_keep_in_band_gain_within_one_percent`.
  It finds the one C on each LTC1966's IN1 and checks it is 0.1 µF with < 1 % change at nominal
  and −10 %.
- The existing 2 Hz high-pass, 10 Hz low-pass and axis-chain tests are unchanged and green.
- No placement test assumes the cap's value. The caps stay in the LTC1966 support cluster, and
  the placement tests are green.

### C4: GATE below GND at switch-off

**Datasheet.** 4412hvfs gives GATE −0.3 V minimum, referenced to GND. The block diagram draws a
"LINEAR GATE DRIVER AND VOLTAGE CLAMP" and **no GND–GATE junction**, and the text describes none.
The junction stays an assumption. `models.lib` now offers `LTC4412HV` (with the junction) and
`LTC4412HV_NOJ` (without it) so a bench can report both.

The excursion is real either way:

| Model | Without snubber | With snubber |
|---|---|---|
| With junction | −0.405 V for 0.47 ms | −0.038 V |
| Without junction | −2.311 V for 6.7 ms | −0.043 V |

With the snubber, the minimum is just the BAT54 clamp's steady state.

**Fix.** 100 Ω + 1 µF (GRM21BR71H105KA12L, 50 V X7R, the entry capacitor's part) from `GND_SW`
through `GND_SW_RC` to `PACK_ID`, placed on the power sheet:
- It makes `GND_SW` rise at the bleed's ~84 µA into 1 µF (~84 V/s), about 30 times slower than
  the gate's τ of ~3 ms.
- It returns to `PACK_ID`, so there is ~0 V across it while OFF and no OFF drain.
- It adds at most 8.4 mV to `GND_SW`.
- The BSS138 discharge when SW1 closes is 8.4 V / 100 Ω = 84 mA, within the 0.22 A continuous
  rating. This is computed in `npf_budget`, not simulated, because no bench closes SW1 with a pack
  seated.
- The inrush GATE−GND stays at −0.107 V.

**Tests.**
- `test_switching_off_keeps_the_ltc4412_gate_inside_its_absolute_maximum[junction|no-junction]`.
- Guard: `test_without_the_snubber_switching_off_breaks_the_gate_absolute_maximum`.
- Netlist: `test_gnd_sw_is_snubbed_to_pack_id_with_the_budgeted_values`.
- `_gated_controller_return` now accepts exactly this snubber: an R to a private net whose only
  other member is one C to `PACK_ID`. Any other part on `GND_SW` still fails.

### C2

Accepted as reported: inrush is measured from 2 µs after contact.

### Evidence

**RED.**
- Before the fixes, the overlong test was a strict xfail (124 mV).
- The rest-return test at alt JP2 measured 26.0 mV, a fail.
- Switch-off measured −0.405 V.
- Each of these is now reproduced by its guard test or its comparison switch (`rail_fail=False`,
  `snubber=False`, `cc_f=1e-6`).
- Netlist mutations, checked by hand: coupling caps reverted to 1.0 µF fails with "C30 is 1.0uF,
  not 0.1uF"; TLV7041 OUT moved off pin 1 fails too.
- Before the snubber rule was written, the `_gated_controller_return` and OFF-drain tests failed
  on the new 100 Ω.

**GREEN.**
- `python3 -m pytest -q -m "not committed_board"` → `164 passed, 33 deselected`, with no xfail
  anywhere in `test_spice`.
- ERC: 0 violations.
- ruff is clean on every changed file.

### Board

**Parts.** The count goes from 146 to 152 placed parts:
- TLV7041, 909k, 1.05M and a 0.1 µF on the detector sheet. They are placed last, so no existing
  designator moves.
- 100 Ω and 1 µF on the power sheet, also placed last.

**Placement.** `REGION_DETECTOR` and `REGION_POWER` measured full: the power shelf could no
longer place the pack-entry cluster once the override was added there. The override's cluster
therefore packs in `REGION_MARKER`, whose y1 grew from 15.0 to 24.0. Its x0 is unchanged at 34.0,
so the clamp-pillar and boss clearance argument still holds, and y1 stays above
`SENSOR_SHELF_Y0_MM` = 25. `test_the_marker_region_stays_clear_of_the_sensor_clamp` passes.

**Untouched.** `shook.kicad_pcb` was not touched. `shook.kicad_pro` was restored after every
regeneration. `wl.yaml` needs no change: no software dependency changed.

### Files

- `hardware/gen/npf_budget.py`
- `hardware/gen/gen_shook_power.py`
- `hardware/gen/gen_shook_detector.py`
- `hardware/gen/gen_shook_pcb.py`
- The regenerated sheets, `erc.rpt` and `shook-bom.csv`
- `hardware/spice/run.py`
- `hardware/spice/models.lib`
- `hardware/spice/swap_step.cir`
- `hardware/spice/results.md`
- `tests/test_netlist.py`
- `tests/test_npf_budget.py`
- `tests/test_spice.py`
- `tests/test_bom.py`
- `tests/test_placement_generator.py`
