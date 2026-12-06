**Simulated, not measured**

# NP-F hot-swap and swap marker: ngspice results (spec §8.4)

Every number here comes from ngspice-47 running benches that `hardware/spice/run.py` generates
from the exported netlist (`hardware/shook/shook.net`) and `hardware/gen/npf_budget.py`, using the
behavioural models in `hardware/spice/models.lib`. Nothing on this page was measured on hardware.
Bench verification of §8.4(a)–(d) and of the OFF drain is still owed on the first built unit
(spec §8 item 6).

Reproduce: `python3 hardware/spice/run.py --results` prints every number below. The acceptance
assertions are `tests/test_spice.py`.

## How the benches are built

- **Values come from the netlist, not from this directory.** Every resistor, capacitor, diode,
  ferrite, jumper and trimmer on a bench's nets is emitted with its netlist value; every IC is
  found by MPN and wired by pin function. `run.py` also checks that the netlist still carries the
  values `npf_budget` was closed on (dividers, hold timer, marker, inrush R, entry C, bank) and
  refuses to simulate if they differ.
- **`power_path`**: pack (EMF, internal resistance, presence switch) → J1 → SMAJ11A → ferrite +
  1 µF (`PACK_F`) → LTC4412HV + AO4407A, with the BSS138-gated `GND_SW` and its BAT54 clamp → 4.7 Ω
  → 4 × DGH105Q2R7 → SW1 → `VBAT` → LP2951 → `+5V5` → REF3030 → `+3V0REF` → pack-present comparator,
  hold timer, marker divider → TS12A12511 → MCP6004 buffer → 100 Ω → ferrite → `SHOOK_OUT`
  (BAT54S clamps, 1 nF, receiver). The signal chain ahead of `OUT_FILT` is its resting level (the
  pedestal ratio of `+3V0REF`). The rest of the 10 mA design load is one sink on `+5V5`.
- **`swap_step`**: the whole signal chain, three axes, with `+5V5`, `+3V0REF` and `SWAP` replayed
  from `power_path`'s own waveforms for the same scenario.
- Runs start settled: a 3 s pre-run with the pack seated supplies the initial conditions, so the
  "before" half of a before/after comparison has no start-up transient in it.
- Corners: the swap runs use the **end-of-life bank** (1.0 F −10 % −30 % = 0.63 F per cell, ESR
  4 × 0.4 Ω per cell). The inrush run uses the low end of every uncertain series term (bank
  +30 % C and zero ESR, inrush R −5 %, ferrite DCR 0, pack 20 mΩ). Comparators are at typical
  hysteresis (10 mV) and zero offset; the 1N4148W at its common SPICE parameters. **The marker
  and hold numbers are therefore nominal**; `npf_budget.t_hold_s('min'|'max')` is the corner
  analysis for the hold.

## Results

Swap scenario: pack at the swap cue (`npf_budget.v_start()` = 6.98 V) removed at 1 s, an 8.4 V
pack seated at 16 s (a 15 s absence).

| Spec item / test | Criterion | Simulated |
|---|---|---|
| §8.4(a) rails through a 15 s swap | `+5V5` ptp < 10 mV and inside 5.340–5.609 V; `+3V0REF` ptp < 1 mV | `+5V5` 5.5293–5.5322 V, ptp **2.9 mV**; `+3V0REF` ptp **0.46 mV**; `VBAT` 6.910 V at removal, **5.866 V** lowest (V_min_LDO 5.726 V) |
| §8.4(b) marker appears | at 0.125 ± 0.025 V within 100 ms of removal | **33 ms** (pack-present output rises at 33 ms; `npf_budget` worst case for that detection is 59.9 ms) |
| §8.4(b) marker level | mean 0.125 ± 0.025 V over the absence | **124.0 mV**, flat (124.006 mV min and max) |
| §8.4(b) hold after re-seating | release 1.5–3.0 s after the pack returns | **2.04 s** (`npf_budget.t_hold_s('nom')` 2.040 s); one marker, one `SWAP` rising edge |
| §8.4(c) back to rest after the hold, no motion, JP2 default (1.0 g FS) | within ±10 mV of the pre-swap rest | rest 249.84 mV; largest deviation after release **+6.5 mV**, +6.1 mV at the end of the run |
| §8.4(c), JP2 alternative (0.25 g FS) — not a test | same | **+26.0 mV — would fail** (Concern 3) |
| §8.4(d) override path in normal operation | `SHOOK_OUT` with the switch vs a wire, < 1 mV, OUT_FILT swept 0.25–5.0 V at 2 Hz | **0.62 µV** largest difference |
| Contact bounce on seating | one marker; release 1.5–3.0 s after the last of 5 edges in 20 ms | one `SWAP` edge; release **2.02 s** after the last edge |
| First insertion into an empty bank | pack current ≤ `npf_budget.inrush_peak_a()` 1.881 A | **1.709 A** from 2 µs after contact (body diode, LTC4412HV unpowered); normal power-on, `+5V5` in regulation 1.58 s after contact, no marker (`SWAP` stays 0 V) |
| — the same insertion, first microsecond — not a test | — | **420 A** peak for ~0.7 µs: the 1 µF entry capacitor charging through 20 mΩ (Concern 2) |
| Overlong swap (60 s) | `SHOOK_OUT` < 50 mV before re-seating | **fails — `xfail(strict=True)`**: 124.0 mV at 60 s (nominal bank), 114.8 mV (end-of-life) (Concern 1) |
| Switch OFF with a pack seated | `SHOOK_OUT` < 50 mV within 1 s | **1.4 ms**; no marker on the way down |
| Plate contacts after removal | `PACK_RAW` < 0.5 V within 1 s | below 0.5 V at **399 ms**; settles at **0.391 V**, held up by the 4 µA back-feed bound (`npf_budget.PACK_F_BACKFEED_A`) through the 100 k bleed |
| LTC4412HV GATE − GND (abs. max −0.3 V) | — | inrush: −0.11 V lowest; steady OFF: −0.04 V; **at switch-off −0.40 V for ~0.5 ms** (Concern 4) |

Other numbers from the same runs: re-seating the 8.4 V pack onto the drained end-of-life bank
draws 0.23 A (4.7 Ω plus 6.4 Ω end-of-life ESR). On the overlong runs, `+5V5` leaves its
5.340 V floor 21 s (end-of-life bank) / 35 s (nominal) after removal, `+3V0REF` falls below
2.994 V at 57 s / 91 s, and `SHOOK_OUT` falls below 50 mV only at **99 s / 158 s**.

## Findings

1. **An overlong swap reads as "swapping", not "dead" (design miss, needs topology).** Nothing
   in the design turns the marker off when the holdover runs out: the marker is a ratio of
   `+3V0REF`, which stays regulated until `VBAT` is near 3.2 V. Between `+5V5` leaving regulation
   (21–35 s) and the output finally collapsing (99–158 s at the 10 mA design load; longer at the
   real, lower load) the record says *alive, pack being swapped* while the rails are out of their
   window. No value change fixes this without breaking the 15 s holdover: the bank would have to
   be ~0.1 F at 10 mA to empty in 60 s. A detector is needed (for example the LP2951's `ERROR`
   output, unconnected today, gating the output) — the controller's call. The test is marked
   `xfail(strict=True)` so it fails loudly once the design meets it.
2. **Entry-capacitor charging spike.** Seating a pack into a discharged `PACK_F` (every
   insertion, including a hot swap, since `PACK_F` collapses when the pack leaves) charges the
   1 µF entry capacitor from the pack through only its internal resistance and the contacts:
   420 A for under a microsecond in this model (no lead inductance; with the plate's ~215 mm lead
   it would be a lower, ringing peak, and ringing can overshoot `PACK_RAW` toward 2× the pack
   voltage, which the SMAJ11A clamps). The bank inrush the 4.7 Ω bounds is separate and is within
   its bound. Whether the plate contacts and the pack's protection care about a sub-microsecond,
   8.4 µC event is not answered by any datasheet the design cites.
3. **§8.4(c) at the 0.25 g full-scale jumper position.** The mechanism is the LTC1966 input:
   `IN2` sits on a 100 k/100 k divider of `+5V5`, while `IN1` reaches its DC level only through
   the 1 µF coupling capacitor into the LTC1966's 8 MΩ input impedance (τ = 8 s). Re-seating
   raises `VBAT` by up to 2.5 V over a few seconds, the LP2951's line regulation moves `+5V5` by ~1 mV, `IN2` follows
   by ~0.5 mV at once and `IN1` follows over 8 s; the converter reads the 0.3 mV difference as
   RMS, and the gain stage multiplies it (×11 default, ×44 alternative). Default: 6.5 mV (passes).
   Alternative: 26 mV (fails). A what-if run with the three coupling capacitors at 0.1 µF
   (τ = 0.8 s; corner 0.2 Hz, still a decade below the 2 Hz high-pass) gives 1.7 mV / 6.9 mV.
   Not applied: it changes the detector sheet's documented design; reported for the controller.
   The LP2951 line regulation used is the datasheet's 0.2 % maximum spread linearly over its
   input range — typical is 0.03 %, which would shrink both numbers about sevenfold.
4. **LTC4412HV GATE briefly below GND at switch-off.** When SW1 opens, `VBAT` falls in ~1 ms,
   the BSS138 turns off and `GND_SW` rises (through the 100 k bleed) faster than the FET's gate
   discharges through 1.5 MΩ, so GATE sits ~0.4 V below GND for ~0.5 ms, at most ~20 µA (bleed-
   limited). The BAT54 clamp keeps the steady state inside the rating (−0.04 V). The model gives
   the controller an assumed GND-to-GATE junction (the −0.3 V absolute maximum implies one; the
   datasheet does not draw it); without it the model would show −2.3 V, which no real part could
   sustain. Whether a 0.5 ms, µA-level excursion past −0.3 V matters is a question for ADI's
   data, not answered here.

## Behavioural models: what each stands for, its source, what it omits

| Model | Stands for (source) | Omits |
|---|---|---|
| LP2951 | Set point from the netlist's own feedback divider and Vref 1.235 V; line regulation 0.2 % max over (VONOM + 1 V)…30 V spread linearly; ripple rejection as an envelope on or above SNVS764R Figure 6-21 (22 dB floor above 5 kHz); dropout from `npf_budget.lp2951_dropout_v()` at the design load, shaped so the output is 100 mV low at that dropout (the datasheet's definition); source-only pass element; ground current from `npf_budget.LOAD_MA` (SNVS764R §6.6) | loop dynamics and output impedance, noise, the ERROR output, temperature |
| REF3030 | 3.000 V, line regulation 375 µV/V max, PSRR rising 20 dB/dec to 0 dB at 100 kHz (SBVS032K §6.6, Figure 6-38), dropout 50 mV, IQ 59 µA | load regulation, noise, drift, turn-on settling |
| LTC4412HV | Supply from the higher of VIN/SENSE, enabled 2.5 V above its own GND; VFR 20 mV regulation with IG(SNK) 50 µA / IG(SRC) 2.5 µA; reverse turn-off pull-up (tG(OFF) ~13 µs); 7 V gate clamp; IQ 32 µA; ILEAK with the FET's IDSS as the 4 µA back-feed bound (4412hvfs EC table and Operation) | STAT, CTL, reverse-threshold hysteresis, temperature; the GND-to-GATE junction is **assumed** |
| TLV7032 (each channel) | Internal hysteresis centred on VIO (typ 10 mV, 0 mV used), tPD 3 µs, push-pull output through 75 Ω (VOH/VOL typ at 3 mA), POR holding the output low below 1.6 V and for tON 200 µs (SLVSE13J §5.9, §5.10, §6.4) | input bias, supply current (inside the load sink), output current limit, temperature |
| TS12A12511 | RON 12.5 Ω max, NC on IN low / NO on IN high at a 1.6 V threshold, tON 178 ns / tOFF 95 ns max (break-before-make), 50 nA OFF leakage into COM (SCDS248E §6.7) | charge injection, capacitances, RON flatness, supply current |
| MCP6004 | GBW 1 MHz, AOL 88 dB (datasheet minimum), rail-clamped output (DS20001733L) | VOS (±4.5 mV: constant, cancels in before/after comparisons), slew, the 25 mV swing limit, noise |
| LTC1966 | Square → Z_OUT 85 kΩ into the netlist's C_AVE → square root; 8 MΩ differential input impedance (LTC1966 EC table p.3) | converter offset and dead zone at mV inputs, its output impedance into the 200 k combiner, its own supply rejection, ripple |
| ADXL354 (per axis) | 0 g output as 0.30 of `+3V0REF` (0.9 V / 3.0 V; datasheet: V1P8ANA/2) behind the on-chip 32 kΩ; 400 mV/g (Rev. B Table 1) | **the real part's own supply rejection** (its internal 1.8 V LDO would attenuate `+3V0REF` changes; the model passes them all), noise, 0 g offset and drift, the internal anti-alias filter |
| DGH105Q2R7 cell | C and DC ESR per corner, 8 µA leakage as a resistor (CDE DGH catalog) | **ageing beyond `BANK_AGEING`** (−30 % C, 4× ESR is the end of the rated life), charge redistribution, self-discharge dynamics, the ALD810025 balancing array |
| Discretes | AO4407A (level 1, VGS(th) −2.3 V, RDS(on) 14 mΩ at −6 V, body diode fitted to VSD 0.7 V typ at 1 A), BSS138 (level 1), BAT54 (fitted to the two VF maxima), 1N4148W (common SPICE set), SMAJ11A (breakdown at 12.2 V, no standby leakage) | sub-threshold conduction, leakage beyond IS, temperature |

Everything omits **temperature**: all figures are at 25 °C or at the datasheet's stated
condition, never swept.

Bench assumptions not in the netlist: pack internal resistance 20 mΩ (no Sony figure found;
deliberately low, which overstates inrush); receiver load 1 MΩ on the BNC (not specified in this
repository); RV1 set for Rg_a = 10.0 kΩ (the 1.0 g design nominal, G' = 11); JP2 bridged 1–2
unless stated; no lead or contact inductance.
