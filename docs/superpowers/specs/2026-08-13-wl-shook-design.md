# wl-shook — design

**Written 2026-08-13.** A battery-powered box that bolts to a nonhuman-primate recording chair
(Crist- or Rogue-class), measures how much the chair is moving, and emits that as one analog
voltage on a BNC. It answers one question continuously: *is the animal shaking the chair?*

The device is the custom accelerometer named in the sync-box breakout PCB design
(`wl-sync/docs/superpowers/specs/2026-08-13-syncbox-breakout-pcb-design.md`). Its §3.2 analog-source
table lists one channel, *"Accelerometer motion energy"*, sourced from a **"battery-powered custom
device"**, muxed and differentially received; §6.5 runs that same signal into a comparator whose
threshold is an I²C-DAC-set behavioural parameter. That document's §12 open item 5,
**"Accelerometer output range"**, is closed by §3 below.

> **Attribution corrected 2026-08-15.** This paragraph previously quoted `wl-sync` as saying
> *"custom device, single analog out"* and rendered open item 5 as a full sentence in quotation
> marks. **Neither string occurs in that document.** The first was a fair paraphrase of the §3.2
> table row above, but it was set in quotation marks, which makes it a fabricated citation rather
> than a summary — and this specification's own §1 opens by saying interface facts restated here
> originate in that public document, so its quotations are load-bearing. The second was a
> reasonable gloss of an item whose real title is just four words. Both are now attributions to
> what the source actually says, with the paraphrasing visibly outside the quote marks. (For the
> record, `wl-sync` has since marked item 5 closed, crediting this repository's §3.)

Interface facts restated here originate in that document, which is itself public. No private
source material is reproduced.

> **Superseded in part, 2026-12-06 — NP-F power.**
> [`2026-12-06-wl-shook-npf-power-design.md`](2026-12-06-wl-shook-npf-power-design.md) replaces
> this spec's power design: §5 entire (one 18650 cell, the charge-pump doubler, USB-C charging,
> the charger interlock and its residual), decision 7, and the §6 rows for the power switch's
> second pole, *Charge status* and *USB CONNECTED*. It adds one output level to §3 (the swap
> marker) and bench steps to §8.2 for the first built unit. The signal chain (§4), the rest of
> the output contract, the mechanics (§7) and calibration (§8.1) stand. **The original text is
> kept as written**; each superseded passage carries a dated note pointing here. The live
> statement of the contract is `docs/interface-note.md`.

---

## 1. What the device is for

Two things, and the second is the one that constrains the design.

**A recorded regressor.** The analog output lands on the recording NI card as one of sixteen
analog channels. Chair motion is a nuisance variable in a neurophysiology session: it moves the
headstage, it correlates with arousal, and without a record of it there is no way to ask
afterwards whether it explains anything. `wl-sync` §9.3 budgets this channel a motion-energy
envelope at roughly 1 kHz of useful bandwidth.

**A behavioural gate.** `wl-sync` §6.5 runs the same signal into a comparator with hysteresis
whose threshold is set by an I²C DAC, and routes the digital result to Pi GPIO25 and to the task
PC, where it gates task progression. That document calls the threshold a behavioural parameter.

The second use is what makes the resting baseline a first-class requirement rather than polish:
a fixed comparator threshold sits directly on top of whatever voltage this box emits when the
chair is still, so any movement of that baseline is movement of a behavioural criterion.

---

## 2. Decisions register

| # | Decision | Rationale |
|---|---|---|
| 1 | **All-analog signal chain, no MCU, no firmware** | Owner's decision, made against the recommendation in §4.6. Removes every software failure mode and the need for a firmware release process on a device meant to last a decade. Costs baseline stability — see decision 2 |
| 2 | **Baseline drift accepted, revisit later if measured** | Follows from decision 1: the resting output is the sum of the rectifier/RMS stage offsets and moves with temperature. Explicitly accepted with the trade-off understood. §8 adds a bring-up measurement whose only purpose is to quantify it. Reversing this is an internal board respin — no change to enclosure, connectors, cable, or the `wl-sync` side |
| 3 | **BNC output, device takes no power from the rig** | Owner is amending `wl-sync` to expect a non-powered BNC at the accelerometer position, replacing the mini-XLR TB4M of that document's §9.1. Keeps this box a standalone instrument that reads correctly on any bench scope or lab DAQ |
| 4 | **True vector magnitude, approximated, not a sum of axes** | The device is specified as total motion energy *in all directions*. Summing the three per-axis RMS values is an L1 norm with a 1.73:1 direction-dependent gain sitting underneath a behavioural threshold. See §4.4 |
| 5 | **Per-axis RMS first, combine second** | Mathematically required, not a preference. Vector RMS over a window is the L2 norm *of the per-axis RMS values*. See §4.3 |
| 6 | **ADXL354C**, ceramic LCC with castellated side terminals | The only hand-solderable route to a 3-axis analog accelerometer. Preserves `wl-sync` §10.1's "nothing finer than SOIC/TSSOP, no QFN" BOM rule across the entire board with no exception to justify |
| 7 | **Charger disabled whenever the power switch is ON** *(superseded 2026-12-06: there is no charger on the device — NP-F spec §4.1)* | Makes "charging during a session" physically impossible rather than merely discouraged, protecting `wl-sync` §5.3's loop-free premise. Does not cover a cable plugged in without charging — see §5.4 |
| 8 | **No real-time liveness detection** | Owner's decision. A device never switched on emits 0 V, which the comparator reads as stillness. Mitigated by a 0.250 V pedestal that makes the NI record prove liveness post-hoc, plus a `wl-works` checklist item. See §9 |
| 9 | **No low-battery cutoff** | Considered and declined. A spare comparator channel could have forced the output to full scale below a cutoff; owner chose not to. A flat battery therefore fails the same silent way as a switched-off device |
| 10 | **3D-printed enclosure, Rigid 4000 on a Form 4B** | Owner's decision. Costs the Faraday cage a die-cast box would have provided, recovered by a copper-foil liner (§7.4) |
| 11 | **Indicators on the experimenter-facing panel only** | The box faces an animal performing visual psychophysics. A continuously lit or blinking LED is a light source in the behavioural environment |
| 12 | **Enclosure generated from a script, like the boards** | A printed part is a source artifact. Emitting STEP/STL from Python keeps it diffable and reproducible, the same argument `wl-sync` §1 makes about hand wiring |

---

## 3. Output contract

This section is what `wl-sync` needs and the whole of what this repository owes it.

| Property | Value |
|---|---|
| Connector | BNC, single-ended, shield is signal return |
| Full-scale output | **5.000 V** |
| Resting output (pedestal) | **0.250 V** |
| Transfer function | `Vout = 0.250 V + 4.750 V × (a_rms / FS)`, saturating at 5.000 V |
| Full-scale acceleration `FS` | **1.0 g** vector RMS default; 0.25 g by internal jumper |
| Averaging time constant | **187 ms** typical, **165–209 ms** part-to-part (see note); 47.6 ms / 1.02 s by internal solder-selectable bank |
| High-pass corner | **2 Hz**, 2nd order, solder-selectable |
| Output bandwidth | ~10 Hz, 2-pole |
| Output impedance | 100 Ω series, protected (§4.5) |
| Polarity | Non-inverted: more motion is more volts |
| Grounding | Floating. Battery only, no mains reference, no supply drawn from the rig |
| Absent-device output | 0 V — distinguishable from the 0.250 V pedestal, but see §9 |

> **Amended 2026-12-06 (NP-F spec §6).** The table gains one level: a **swap marker** of
> 0.125 V nominal (≈124 mV realized) ± 25 mV while no pack is seated and for ~2 s (1.5–3.0 s
> worst case) after one is. It sits between "dead" (0 V) and the pedestal, so the NI record
> distinguishes all three. Every value in the table above is unchanged. The amended contract,
> with the marker's timing, is in `docs/interface-note.md`.

**The pedestal is load-bearing.** 0 V and "perfectly still" would otherwise be the same
reading. With it, any recorded sample below the pedestal means the device was off, unplugged,
flat, or broken, and the NI record proves liveness sample by sample.

**This closes `wl-sync` §12 open item 5.** The front end scales a 0–5.000 V single-ended source,
which is inside that board's own ±5 V convention (§6.1), so the input stage is a unity buffer
with nothing to derive.

> **The averaging time constant, corrected 2026-08-15.** This row used to read "200 ms", which
> is the *name* of the bank position, not what the shipped parts realize. τ = Z<sub>OUT</sub> ×
> C<sub>AVE</sub>, and the LTC1966's Z<sub>OUT</sub> is 85 kΩ typ, so the stuffed 2.2 µF gives
> **187 ms** — 6.5% below the label, and the worst-deviating of the three positions (0.56 µF is
> 47.6 ms against a "50 ms" label; 12 µF is 1.02 s against "1 s"). `gen_shook_detector.py` had
> derived and printed 187 ms from the start; only the outward-facing documents rounded it.
>
> **The wider point matters more than the 13 ms.** Z<sub>OUT</sub> is specified 75/85/95 kΩ
> min/typ/max, so the default position is **165–209 ms part to part** whatever capacitor is
> fitted. This design correctly requires C<sub>AVE</sub> to match across all three axes — a
> per-axis mismatch is a channel *gain* error, not just a timing one — but **matching the
> capacitors cannot match Z<sub>OUT</sub>**, and that spread is three times larger than the
> label error being corrected here. Any consumer of this contract that needs the time constant
> to better than ±12% must measure it per unit, not read it from this table.

---

## 4. Signal chain

```
ADXL354C  (supply = precision 3.000 V reference, so sensitivity is ratiometrically stable)
  │
  ├── X ─┐
  ├── Y ─┼── 2nd-order high-pass, 2 Hz ── true-RMS-to-DC, 187 ms averaging ──┐
  └── Z ─┘                                                                    │
                                                                              ▼
                                                        isotropic combiner: 0.544·max + 0.385·Σ
                                                                              │
                                                     gain + 0.250 V pedestal ─┤
                                                                              │
                                            2-pole ~10 Hz ── buffer ── 100 Ω ─┴─▶ BNC
```

### 4.1 Sensor

**ADXL354C.** Analog-output 3-axis accelerometer, ±2 g / ±8 g jumper-selectable, 400 mV/g at
±2 g, 2.25 V–3.6 V supply, 1.5 kHz frequency response, 14-terminal ceramic LCC.

Three properties earned it the position over the cheaper, more common ADXL335:

- **Castellated side terminals.** The terminals run up the side of the ceramic body, so a
  soldering iron reaches every one. This is not an LFCSP with pads hidden underneath. It is the
  reason this design has no BOM exception to justify.
- **Low 0 g offset drift and low noise density.** The high-pass in §4.2 already removes the
  sensor's static offset, so what this buys is a lower noise floor and fewer slow offset
  excursions that would otherwise look like real motion.
- **An on-chip temperature output.** Brought to an internal test point. Because decision 2
  defers the baseline-drift question rather than solving it, this test point is what lets
  someone characterise drift against temperature later without redesigning anything.

Powered from the precision 3.000 V reference rather than the rail, so sensitivity — which is
ratiometric to supply — does not move with battery state of charge.

### 4.2 High-pass, per axis

2nd-order, 2 Hz corner. Two jobs:

- **Gravity.** A series capacitor is infinite rejection at DC, so the 1 g static component is
  removed exactly rather than approximately, and mounting orientation becomes irrelevant.
- **Postural drift.** An animal shifting weight moves the chair slowly. 2nd order puts roughly
  30 dB between that and the band of interest, where 1st order would leave ~16 dB.

The corner is a guess about where "postural" ends and "shaking" begins and is made
solder-selectable for that reason (§12 item 8).

### 4.3 Per-axis true RMS, and why the order is not negotiable

Each high-passed axis feeds its own true-RMS-to-DC converter. The averaging capacitor sets the
time constant, and is a solder-selectable bank whose three positions are named 50 ms / 200 ms /
1 s and realize 47.6 ms / 187 ms / 1.02 s at Z<sub>OUT</sub> typ (§3).

**Averaging happens per axis, before combining, because that is what the mathematics requires.**
Vector RMS over a window is

```
a_rms = √( ⟨x²⟩ + ⟨y²⟩ + ⟨z²⟩ )
```

which is exactly the **L2 norm of the three per-axis RMS values**. RMS first, combine second.
Combining first and averaging second computes something else.

The converter part is not yet locked — see §12 item 1. The architecture requires single-supply
operation at ≤5.5 V, sub-milliamp supply current, an external averaging-capacitor pin, and
adequate accuracy at crest factors typical of impulsive motion.

### 4.4 The isotropic combiner

The device is specified as total motion energy **in all directions**, so the combiner has to
approximate an L2 norm. Two cheaper things were considered and both are wrong:

**Summing the three RMS values is an L1 norm, and it is direction-dependent by 1.73:1.**
Single-axis shaking reads 1.00; the same total energy spread isotropically across three axes
reads √3. That is a 4.8 dB gain that depends on which way the animal happens to push, sitting
directly underneath a behavioural threshold.

**Summing the three AC signals and taking one RMS is worse, and it is a trap.** It equals the
vector RMS only if the axes are uncorrelated. Real chair shaking is a single rigid-body motion
projecting onto all three axes with fixed ratios and locked phase — strongly correlated — so the
cross terms do not vanish. There exist shake directions where `x+y+z` partially cancels and the
device reads near zero while the chair is visibly moving.

**What is built instead.** Writing `Rx`, `Ry`, `Rz` for the three per-axis RMS values arriving
from §4.3:

```
f = a · max(Rx, Ry, Rz) + b · (Rx + Ry + Rz)          a = 0.544,  b = 0.385
```

A precision max of three DC values is one quad op-amp with diodes in the feedback loops; the
weighted sum is the same summing amplifier that already applies gain and the pedestal. By this
stage the three values are DC, not AC, which is what makes the circuit cheap.

**Accuracy: ±7.4%**, i.e. a 1.16:1 spread against L1's 1.73:1. The worst case is *not* at a
corner of the octant — it is an interior direction proportional to `(A, B, B)`, where with
`A = a + b` and `B = b` the approximation peaks at `√(A² + 2B²)` while the one-, two- and
three-axis corners sit at `A`, `(A+B)/√2` and `(A+2B)/√3`. Sampling only those corners
understates the error, and is how an early draft of this design arrived at a wrong ±4%.

The coefficients above are normalised to minimise worst-case error, which places the two-axis
corner at the **bottom** of the error band at 0.929 — a fact §8.1 needs, since the spin test
lands on exactly that corner.

A three-term form using `max`, `mid` and `min` was evaluated and reaches only 1.13:1 for a
second quad op-amp and three more diodes. Not worth it; the two-term form is the design.

### 4.5 Output stage

Gain and pedestal are applied by one summing amplifier: full scale trims to 5.000 V, pedestal to
0.250 V from the precision reference. A 2-pole ~10 Hz low-pass follows. That corner is
transparent to a 200 ms envelope and simultaneously scrubs any charge-pump residue off the rail
(§5.1), which is why the switcher in §5.1 is benign. *(2026-12-06: there is no switcher any more —
NP-F spec §4.4; the filter is unchanged.)*

A rail-to-rail buffer drives the BNC through 100 Ω. **Clamp diodes to the rails at the
connector**: the BNC is exposed on a chair and a person will touch it, and without protection one
static discharge takes out the buffer. This mirrors the treatment `wl-sync` §8 gives every panel
input on its side.

### 4.6 The architecture that was recommended and not chosen

An MCU reading a digital IMU and driving a DAC was recommended and declined (decision 1). The
argument for it was not convenience: in that architecture the resting output is bit-exact and the
only thing that moves is the voltage reference at single-digit ppm/°C, whereas here the resting
output is the sum of three RMS-converter input offsets and drifts with chair temperature. It
would also have made the two rigs' boxes numerically identical rather than
identical-within-tolerance, and made the time constant a settable parameter rather than a
capacitor.

Recorded here so that if §8's temperature measurement shows the drift matters, the alternative
does not have to be rediscovered.

---

## 5. Power, charging, isolation

> **Superseded 2026-12-06** by
> [`2026-12-06-wl-shook-npf-power-design.md`](2026-12-06-wl-shook-npf-power-design.md) §4–§5,
> for every subsection below (§5.1 rails, §5.2 charging, §5.3 the interlock, §5.4 the USB
> residual). The device now runs from a Sony NP-F 2S pack on an external plate, through entry
> protection, an ideal diode, an inrush resistor and a supercapacitor holdover bank, then `SW1`,
> into the same LP2951 and REF3030. There is no switcher, no USB port, no charger and no
> interlock; packs are charged off the device. The text below is kept as written, as the record
> of the design it replaced.

### 5.1 Rails

One protected lithium cell, ~2000 mAh. A charge-pump doubler feeds a 5.5 V LDO — the only rail
that must exist above the cell, because the output buffer needs headroom to actually reach
5.000 V. A precision 3.000 V reference supplies the accelerometer and generates the pedestal.

Estimated draw is 6–10 mA, dominated by indicators rather than signal circuitry, giving roughly
200–300 h. That is well past the ~60 h target, and with the power switch fitted, calendar life
is set by self-discharge rather than by use.

**The doubler is the only switcher in the box** and deserves the scrutiny `wl-sync` decision 10
applies to switchers near headstages. It is benign here for a specific, checkable reason: the
carrier is **80 kHz**, the output carries a 2-pole ~10 Hz filter, and that is at least 80 dB of
attenuation before the LDO's own PSRR is counted. What it is *not* protected by any more is a
metal enclosure — see §7.4.

> **Corrected 2026-08-15: the carrier is 80 kHz, not the ~85 kHz this spec used to estimate.**
> The shipped part is an LM2660 with `FC` tied high, which the datasheet gives as
> f<sub>OSC</sub> = 80 kHz typ (the alternative, `FC` low, is 10 kHz — far worse here, and not
> selected). `gen_shook_power.py` had already found and reconciled this when the part was
> chosen; the number was simply never propagated back out to this spec, the plan, or
> `enclosure/README.md`, and `README.md` names this spec as authoritative for every electrical
> fact. The 6% shift changes nothing downstream — it is 1.05 dB of filter rejection.
>
> **Separately, the "80 dB" figure is a conservative floor, not the filter's arithmetic.** A
> 2-pole corner at the realized 10.07 Hz gives 40·log₁₀(80000/10.07) ≈ **156 dB** at the carrier
> if the poles held ideally. They will not — real stopband is limited by the MCP6004's own
> gain-bandwidth, by board-level coupling that bypasses the filter entirely, and by capacitor
> ESL — so quoting ~80 dB is defensible engineering conservatism. It is flagged here only
> because the sentence reads as though 80 dB *follows from* the filter, and it does not; the
> figure is a floor someone chose, and no source in this repository derives it. If the emissions
> check at Task 14 ever matters quantitatively, this is the number to pin down properly.

### 5.2 Charging

USB-C sink, 5.1 kΩ on both CC pins, no PD negotiation, ~500 mA charge giving a 4–5 h refill. The
cell sits directly on the charger and the power switch is downstream, so charging works normally
with the box switched off.

### 5.3 The isolation interlock

`wl-sync` §5.3 rests on every analog sensor being *structurally* loop-free — none has a ground of
its own, so the board defines the reference and no second path exists. A battery box satisfies
that premise exactly, until a USB cable bonds it to mains earth.

**A spare pole on the power switch disables the charger whenever the switch is ON.** Charging
during a session is therefore physically impossible rather than a rule someone has to remember.

### 5.4 The residual, stated rather than buried

**Plugging the cable in bonds ground through the VBUS return whether or not current flows.** The
interlock in §5.3 stops charging; it does not stop the galvanic path. No interlock in this box
catches that, by the same reasoning applied to liveness in decision 8.

What it gets instead: a recessed connector with a sealing plug, an unmissable USB-CONNECTED
indicator, and a `wl-works` checklist line beside the ON/green one.

> **Build status of these three, as of 2026-08-15.** The indicator is built (`D10`, USB-CONNECTED,
> on the experimenter face). The checklist line is `wl-works`'s to carry. **The recessed connector
> is now built too** — `enclosure/gen_enclosure.py`'s `build_base()` cuts a 14.0 × 9.0 mm pocket
> 5.0 mm deep into a surround standing 3.5 mm proud of the `y = 66` wall, narrowing to a
> 9.54 × 3.76 mm aperture for the plug's shell; see `enclosure/README.md`, "The recessed USB-C
> charge port." **The sealing plug that fills that pocket is still not specified** — its material
> and retention are hardware selection, so the geometry it must fill is defined and the part is
> not. Until a plug exists, this mitigation is two-thirds present.
>
> *Earlier status, kept because it is the reason this note exists: the recessed connector and its
> sealing plug were tracked nowhere in this repository — no plan task, no generator, and not in
> `enclosure/README.md`'s own list of things it had not built, which did name the uncut USB-C
> opening itself. It was flagged rather than quietly fixed because it is a geometric requirement
> on wall thickness and on the `J2` cutout's surround, not a finish detail, and because it is one
> third of the mitigation for the one hazard this section exists to concede is otherwise
> uncaught.*

---

## 6. Indicators and controls

**All indicators are on the experimenter-facing panel. None face the animal.** This box mounts on
a chair holding an animal performing visual psychophysics; a continuously lit LED is a light
source in the behavioural environment and a blinking one is worse.

| Control / indicator | Behaviour |
|---|---|
| Power switch | Latching, DPDT. One pole switches the rails; the spare pole inhibits the charger (§5.3) *(superseded 2026-12-06: `SW1` is now an E-Switch EG1218 slide switch gating the rails only — no charger to inhibit; NP-F spec §4.2)* |
| Battery gauge, 3 LEDs | **Momentary — lit only while a TEST button is held.** Removes most of the current budget and all of the light pollution |
| Charge status | Charging / full / fault, from the charger's own status pin. Only meaningful with a cable in, which is by definition not during a session *(superseded 2026-12-06: removed with the charger — NP-F spec §4.1)* |
| USB CONNECTED | Bright, unmissable. The only defence against §5.4 *(superseded 2026-12-06: removed with the USB port — NP-F spec §4.1)* |

No configuration is exposed on the outside. Time constant, high-pass corner, sensor range and
full-scale gain are all internal solder-selectable or jumper settings — a front-panel control on a
chair-mounted box is something to be knocked, not something to be used.

**Power-on transient.** At switch-on the high-pass capacitors charge and the RMS converters
settle, so the output is meaningless for a second or two and the comparator will read it as
motion. Harmless, but it makes *switch on before the session, not during* an operational rule
rather than a preference, and it belongs on the same checklist line as ON/green.

---

## 7. Mechanical

### 7.1 Rigid coupling is the requirement that can silently invalidate the device

An accelerometer reports the motion of whatever it is bolted to. On a compliant mount — rubber,
foam tape, velcro, a long cantilevered bracket — the measurement is the box's own resonance being
excited by the chair. The response peaks at the mount frequency and rolls off above it, so the
same shake reads differently depending on how tight the bracket happened to be that week.

**No compliant material anywhere in the load path**, and the first mount resonance must sit well
above the measured band.

### 7.2 What makes that work with a 4 GPa shell instead of a 70 GPa one

**A captive-bolt boss sits directly under the ADXL354.** The load path becomes chair → bolt →
bonded bushing → a few mm of resin in compression → PCB → sensor: short and stiff regardless of
what the rest of the enclosure is doing. The shell's own bending modes stop mattering because the
sensor sits on a hard mount point rather than out on an unsupported span.

Bring-up includes a tap test confirming the first resonance lands above ~500 Hz. If it does not,
the staged fallback is a small aluminium plate embedded under that boss — not a redesign.

### 7.3 Material, fasteners, and a resin-specific gotcha

**Rigid 4000 on the Form 4B.** Rigid 10K is roughly 2.5× stiffer but is glass-filled and brittle,
and since the chair is cleaned with the device removed, this box is unbolted and re-bolted
routinely and will eventually be dropped. §7.2 is what makes shell stiffness a secondary concern,
so the impact-tolerant choice wins.

**Captive panel screws** retained in counterbored bosses, so nothing can be dropped inside a
chair. Attachment points on the chair are provided by the owner.

**Heat-set inserts are an FDM technique and must not be used here.** SLA resin is a thermoset; it
does not reflow around an insert, it crazes. Use press-fit brass bushings bonded with epoxy, or
printed hex pockets capturing standard nuts.

### 7.4 The Faraday cage that a printed enclosure does not provide

A die-cast box would have done two jobs — stiffness and shielding. Resin does neither, and the
shielding loss cuts both ways: the charge-pump doubler (§5.1) becomes an unshielded 80 kHz
emitter in a rig whose design philosophy (`wl-sync` decisions 3 and 10) is specifically about not
putting carriers near headstages, and the high-impedance analog front end is opened to the rig's
own fields.

**Line the shell with copper foil tape**, overlapping seams, one soldered tab to board ground,
bonded at the same single point as the BNC shell so no loop forms inside the box. Conductive
nickel spray is the tidier alternative for a production run of five.

> **Amended 2026-12-06 (NP-F power).** The charge-pump doubler named above is gone; there is no
> switcher in the box (NP-F spec §4.4). The emitter half of this argument therefore no longer
> applies. The other half — the high-impedance front end opened to the rig's own fields — is
> unchanged, and the liner's build instructions above stand as written.

### 7.5 No alignment procedure, by construction

The output is a vector magnitude, so mounting orientation is irrelevant. The clamp does not index
rotation and nobody records which way the box faced. Stated explicitly because it is otherwise
the kind of thing someone invents a calibration ritual for.

---

## 8. Calibration and acceptance

### 8.1 Span calibration needs no shaker, because gravity is already the reference

Spin the device at a constant rate about a **horizontal** axis. Gravity then appears as a
sinusoid on the two axes perpendicular to the spin axis, 90° apart, so each sees exactly `g/√2`
RMS and the vector RMS is exactly **1.000 g** — traceable to gravity and independent of the
motor's speed accuracy.

Spin at ~5 rev/s: comfortably flat past the 2 Hz high-pass (−0.1 dB), while the centripetal term
stays a constant DC offset that the same high-pass discards — *provided the sensor sits near the
rotation axis rather than out on a radius*, or that offset will exceed the sensor's ±2 g range
before the high-pass ever sees it.

Repeating about each of the three body axes gives three readings that must agree, verifying
channel gain matching — the error that actually bites in practice.

**Target value, and why it is not 5.000 V.** Spinning about one body axis puts the per-axis RMS
vector at `(g/√2, g/√2, 0)` — the combiner's two-axis corner. So at the 1.0 g full-scale setting,
an exact 1.000 g vector RMS reads

```
0.250 V + 4.750 V × 0.9306 = 4.670 V
```

Trim span to that, not to full scale. Calibrating to 5.000 V here would fold the combiner's
approximation error into the gain constant and bias every other direction high by 7%.

> **Corrected 2026-08-15: this figure was 4.663 V, computed from 0.929.** The correction is
> small — +7.65 mV, +0.16%, about 2% of the ±7.4% budget — but it is worth stating exactly
> because the mistake was a conflation, not a rounding. **0.929 is the SINGLE-axis corner**: it
> is `a + b`, the sum of the combiner coefficients, which the gain trim holds fixed by
> construction and which §4.4 correctly gives as the bottom of the error band. The **two-axis**
> corner — the one the spin test actually lands on — equals it only for the *ideal* 0.544/0.385
> pair, where the two differ by 0.015% and the distinction is invisible. The shipped design
> realizes those coefficients with E96 resistors `Ra` = 100 kΩ, `Rb` = 140 kΩ, giving
> a = 0.541917 and b = 0.387083; that pair separates the two corners by 0.17%, putting the
> two-axis corner at **0.930611**. `gen_shook_detector.py` had already computed and recorded that
> 0.17% separation, and states the rule that the corner and the target voltage "are one derived
> pair, not two independent numbers" — but then kept the old target. This is that rule applied to
> itself. `tests/test_netlist.py` now asserts `Ra`/`Rb` and recomputes the target from them, so
> the pair cannot drift apart again silently.

**What this does not cover:** it exercises the combiner's two-axis case only. Confirming isotropy
across every direction needs single-axis linear excitation, i.e. a shaker, and that is a one-time
characterisation rather than a per-unit step. The ±7.4% in §4.4 is the approximation's
mathematics, not a measurement.

### 8.2 Acceptance test

| Check | Criterion |
|---|---|
| Pedestal at rest | 0.250 V, within tolerance |
| Spin test, three axes | 4.670 V at 1.0 g FS (§8.1), all three in agreement |
| Tap test | First mechanical resonance above ~500 Hz (§7.2) |
| Noise floor at rest | Recorded as equivalent milli-g |
| Runtime | Measured current converted to hours |
| Emissions | Neural noise floor compared with the box switched on and off (§7.4) |

### 8.2a First built unit: the NP-F power checks (added 2026-12-06)

NP-F spec §8 item 6 moves its simulated acceptance (§8.4 (a)–(d) there) and the OFF-state drain
onto the bench. **None of these has been run; there is no unit.** The simulated figure each one
is compared with is in `hardware/spice/results.md` (labelled simulated) or derived in
`hardware/gen/npf_budget.py`.

**1. A timed 15 s swap from the swap cue, with the BNC recorded.** Draw a pack down until `TEST`
lights exactly one gauge bar (GAUGE1, 6.98 V realized at `VBAT`). Device ON, no motion. Record
`SHOOK_OUT` at the BNC, and probe `+5V5`, `+3V0REF` and `VBAT`. Remove the pack, wait 15 s by
the clock, seat a fully charged pack. Run it twice: once at each `JP2` setting (1.0 g and
0.25 g full scale).

| Check | Criterion | Simulated |
|---|---|---|
| Rails through the absence | `+5V5` inside 5.340–5.609 V throughout; `+3V0REF` peak-to-peak < 1 mV | 2.9 mV / 0.46 mV ptp |
| Marker onset | at 0.125 ± 0.025 V within 100 ms of removal | 33 ms |
| Marker level | 0.125 ± 0.025 V for the whole absence | 124.0 mV |
| Marker hold | releases 1.5–3.0 s after the pack is seated; one marker, not several | 2.04 s |
| Return to rest | after the hold releases, within ±10 mV of the pre-swap resting value, at **both** `JP2` settings | +1.7 mV (1.0 g), +6.9 mV (0.25 g) |
| Normal operation through the marker switch (NP-F §8.4(d)) | with no pack event, the output path runs through `U13` (TS12A12511): §8.2's pedestal and spin-test criteria met with the switch in circuit | 0.62 µV largest difference against a wire, `OUT_FILT` swept 0.25–5.0 V at 2 Hz |
| No marker at power-on | switch ON with a pack already seated: no 0.125 V step | none |

> **Updated 2026-12-08: the return-to-rest figures are now +2.1 mV (1.0 g) and +8.5 mV (0.25 g),
> simulated.** The original figures above are left as they were. Rf_a went 100 k → 121 k (owner-approved,
> `hardware/shook/design-review.md` row 27), raising the post-RMS gain 1.2×, and the bench's RV1
> moved to the new nominal. At the highest 0.25 g gain (RV1 = 0, G′ 56.21) the derived worst
> case is about +8.9 mV, still inside ±10 mV.

**2. OFF-state pack current.** `SW1` OFF, pack seated, ammeter in series with the pack:
**≤ 20 µA** (NP-F spec §4.2). Derived budget 11.8 µA (`npf_budget.off_drain_ua()`).

**3. Items the design could only carry, not close.** Each was found in the NP-F work and rests
on an assumption no published document settles.

- **LTC1966 input impedance.** The 0.1 µF input-coupling capacitors keep the in-band change
  under 1 % only while the LTC1966's differential input impedance is ≥ 6.2 MΩ (8 MΩ typical,
  no minimum published). Confirm the in-band output change at 2 Hz is under 1 % (simulated
  −0.49 %).
- **A long absence.** Hold the pack out with the device ON and the BNC recorded. From about
  2 s after `+5V5` leaves 5.340 V the output must read below 50 mV (simulated 13.5 mV). Keep
  recording past ~80 s, until `+5V5` is below 1.6 V: the model reads up to 131 mV there, below
  every op-amp's minimum supply, so the part decides, not the model. Record what it does; no
  criterion is set.
- **Inrush.** First insertion of a full pack into an empty bank: peak pack current within the
  1.88 A bound (simulated 1.709 A), and the pack's own protection does not trip. The bound comes
  from `J1`'s 2 A rating, because Sony publishes no pack-protection data.
- **The NP-F plate.** Adafruit 2089 publishes no current rating and does not name the F970.
  Fit an F970, and confirm the plate's contacts carry the inrush above.
- **LTC4412HV GATE clamp at cold.** At switch-off, GATE − GND must stay ≥ −0.3 V (simulated
  −0.038 V at 25 °C). The BAT54 clamp's margin is a 25 °C figure; its datasheet gives no cold
  maximum. Check at the coldest temperature the box will see.
- **BNC plug clearance.** Mate a real BNC plug. The board's keep-out for the plug's coupling
  nut derives from a 13.70 mm jack height (sourced from the BOM part's own Amphenol `112404`
  drawing, 18.20 mm overall less 4.50 mm pin protrusion, per `gen_shook_detector.py`'s
  2026-08-17 note; the original TE `C-1478204` gave the same figure) and the
  nut's reach from MIL-STD-348B dimension S.
- **Plate fasteners.** The plate's thickness at its holes is unpublished, so the screw length is
  chosen at first article. Check the captive nuts in the base's wing stay put with the plate
  off.
- **Plate contacts with `SW1` OFF (added 2026-12-06, final review).** Charge the bank (pack
  seated, `SW1` ON), switch `SW1` OFF, remove the pack, and meter `PACK_RAW` (the plate's +
  contact) to `AGND` with a ≥ 10 MΩ meter, at once and after a minute. The "contacts dead"
  result (< 0.5 V within 1 s, simulated) is for `SW1` ON only. With `SW1` OFF the LTC4412HV
  stays powered from the bank and its ground current can return only through the 100 k bleed
  and the 4.01 MΩ sense divider, so `PACK_RAW` may sit anywhere from ~0.4 V to several volts,
  µA-limited — derived, not simulated. Record the voltage; no criterion is set (NP-F spec §4.2
  item 3, scope note).
- **Plate orientation and pack retention (added 2026-12-06, final review).** Mount the plate so
  the pack slides in downward and gravity seats it (`enclosure/README.md`, "The pitch
  orientation, and which way the pack slides"). Confirm whether Adafruit 2089 has a latch
  (unverified); with the box mounted as on the chair, shake it by hand and check the pack
  neither walks out nor loses contact (no marker on the BNC). A horizontal slide is acceptable
  only with a latch that passes this.

### 8.3 The test that exists because of decision 2

**Warm the box across a realistic room-temperature range and record baseline against the
ADXL354's temperature test point.** This is the only measurement that tells anyone later whether
the accepted drift is a non-issue or the thing that sends this design to the §4.6 architecture.
Taken at bring-up it costs an afternoon; inferred later from confusing behavioural data it costs
considerably more.

### 8.4 Setting the wl-sync threshold is not a bench activity

Record the analog channel across real sessions, compare quiet-animal and shaking distributions,
and set the `MCP4728` channel from that. `wl-sync` §6.5 already treats that threshold as a
behavioural parameter belonging in the session record.

---

## 9. The failure this device does not detect

Stated plainly because decision 8 chose it deliberately.

**A device that was never switched on emits 0 V. The comparator reads that as stillness, and the
task runs ungated for the whole session without complaining.** A flat battery fails the same way
(decision 9). Neither is detectable in real time.

Two things mitigate it, and neither is real-time:

- **The 0.250 V pedestal** makes it provable after the fact. Any session whose accelerometer
  channel sits at 0 V rather than the pedestal had no working motion gate, and that is visible in
  the NI record sample by sample.
- **A `wl-works` checklist item** — `wl-shook … ON, green` and `USB … DISCONNECTED` — catches it
  at 9 am rather than at 9:05. *(2026-12-06: the USB line is obsolete with the USB port; its
  replacement is the swap rule, `docs/interface-note.md`.)*

The hardware alternative, priced and declined: `wl-sync` §6.5 leaves the fourth comparator of its
quad unpopulated, the `MCP4728` has a fourth channel free, and the GPIO map leaves 26/27 spare —
precisely one dead-man's switch, already paid for, needing only a `wl-sync` amendment.

---

## 10. Fabrication

**Build of 5**: two production units, one to shake out, two spares — matching `wl-sync` §10.1.

The BOM stays inside `wl-sync` §10.1's constraint (nothing finer than SOIC/TSSOP, no BGA or QFN,
nothing below 0603) with **no exception**, which is what decision 6 bought. The ADXL354C's ceramic
LCC has castellated side terminals reachable with an iron.

**Confirm the true-RMS converter's stock and lifecycle before layout.** `wl-sync` §10.2's lesson
is that procurement is the widest error bar on a schedule, and this design has two specialty
parts — that converter and the ADXL354C — against a board otherwise made of commodities.

---

## 11. Repository layout

Mirrors `wl-sync`, so both are navigable by the same habits.

| Path | Contents |
|---|---|
| `hardware/gen/` | Python generators emitting KiCad schematic and board files |
| `hardware/` | KiCad project, fab outputs committed so a board can be reordered without rerunning layout |
| `hardware/README.md` | Toolchain, regeneration recipe, and a gotchas section |
| `enclosure/` | Python (CadQuery or build123d) emitting STEP and STL for the Form 4B part |
| `wl_shook/` | Volts → g RMS conversion from per-unit calibration constants, so `wl-preproc` carries the channel in physical units |
| `docs/superpowers/specs/`, `plans/` | This document and the implementation plan |
| `tests/` | Netlist contract checks and conversion tests |

**Deliverables beyond the box:** a BNC–BNC coax, and a short interface note stating the 0–5.000 V
range, the 0.250 V pedestal, and the ~10 Hz output bandwidth. That note is what actually closes
`wl-sync` §12 open item 5.

---

## 12. Open items

| # | Item | Blocking |
|---|---|---|
| 1 | **True-RMS converter part selection.** Architecture is fixed (§4.3); the part is not. Needs single-supply ≤5.5 V, sub-mA, external averaging-cap pin, good crest-factor behaviour, and current stock | Schematic — **first thing to confirm** |
| 2 | **ADXL354C stock and lifecycle.** Single-source ADI in a specialty ceramic package | Schematic |
| 3 | **Full-scale acceleration is an estimate.** Nobody has measured what a shaken chair produces; 1.0 g RMS is a guess. Covered by two jumpers (±2/±8 g sensor, 1.0/0.25 g gain), but the first real session is likely to move the default | Post-bring-up |
| 4 | Baseline drift versus temperature — magnitude unknown until §8.3 runs | Post-bring-up; gates any revisit of decision 1 |
| 5 | Mount resonance with a resin shell; fallback is an embedded aluminium plate (§7.2) | Bring-up |
| 6 | Charge-pump emissions with only a copper liner containing them (§7.4) *(moot 2026-12-06: no charge pump — NP-F spec §4.4)* | Bring-up |
| 7 | Whether the isotropy claim needs shaker verification, or whether §8.1's three-axis agreement suffices in practice | Deferred |
| 8 | 2 Hz high-pass corner — a guess at where postural ends and shaking begins. Solder-selectable for that reason | Post-bring-up |
| 9 | Exact enclosure dimensions, pending cell and board outline | Layout |

---

## 13. Amendments to wl-sync

Changes this design makes to decisions recorded in
`wl-sync/docs/superpowers/specs/2026-08-13-syncbox-breakout-pcb-design.md`. Stated rather than
made silently. **The `wl-sync` side of item 1 is the owner's, already in progress.**

| # | Was | Now | Why |
|---|---|---|---|
| 1 | Accelerometer arrives on mini-XLR TB4M, one of four powered sensor-head positions (§9.1) | **BNC, non-powered** | The device is battery-powered and floating, so it needs no supply from the board and only two conductors. BNC keeps it a standalone instrument readable on any scope or DAQ |
| 2 | Accelerometer output range unknown, front-end scaling underived (§12 item 5) | **0–5.000 V, 0.250 V pedestal, ~10 Hz bandwidth** | Inside the board's own ±5 V convention (§6.1), so the input stage is a unity buffer |
| 3 | — | **New `wl-works` checklist items**: `wl-shook … ON, green` and `USB … DISCONNECTED` *(2026-12-06: the USB line is obsolete; it becomes `wl-shook pack … SWAP AT 1 BAR, BETWEEN TRIALS` — `docs/interface-note.md`)* | The only mitigations for §9 and §5.4 respectively, both of which are operational rather than electrical by decision |
