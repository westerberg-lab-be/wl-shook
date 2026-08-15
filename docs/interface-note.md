# wl-shook → wl-sync interface note

**Written 2026-08-15.** `wl-sync`'s own breakout-board design has carried an open question since
it was written: §12 open item 5, blocked — per that project's own implementation plan
(`docs/superpowers/plans/2026-08-13-breakout-pcb.md`, §12.5) — on "ask whoever is building the
custom device." `wl-shook` is that device. **This note is the answer**, and together with a
BNC–BNC coax it is the whole of what this project owes `wl-sync`.

Every figure below is checked directly against this project's own schematic generators
(`hardware/gen/gen_shook_power.py`, `gen_shook_frontend.py`, `gen_shook_detector.py`) and the
`wl_shook.convert.Calibration` defaults (`wl_shook/convert.py`), not read off the design spec and
trusted on its word — see "Status," at the foot of this note, for what that checking does and
does not mean given that no physical unit exists yet. Full derivation — the signal chain, the
combiner mathematics, the power and isolation scheme — lives in
[`docs/superpowers/specs/2026-08-13-wl-shook-design.md`](superpowers/specs/2026-08-13-wl-shook-design.md)
§3–§6, §9; this note restates the settled contract only.

---

## The contract

| Property | Value |
|---|---|
| Connector | BNC, single-ended. **Shield is signal return** — a direct bond, not through a series resistor |
| Full-scale output | **5.000 V** |
| Resting output (pedestal) | **0.250 V** — see "What the pedestal is for," below |
| Transfer function | `Vout = 0.250 V + 4.750 V × (a_rms / FS)`, saturating at 5.000 V |
| Full-scale acceleration `FS` | **1.0 g** vector RMS by default; **0.25 g** by internal jumper |
| Output bandwidth | **~10 Hz**, 2-pole low-pass (10.07 Hz as realized) |
| Averaging time constant | **187 ms** typical, **165–209 ms** part to part — see note below |
| High-pass corner | **2 Hz**, 2nd order (2.004 Hz as realized) |
| Output impedance | **100 Ω series**, with clamp diodes to the rails at the connector |
| Polarity | **Non-inverted** — more motion is more volts |
| Grounding | **Floating.** Battery only — no supply drawn from the rig, and no mains reference while the device is running |

`wl-sync`'s own breakout board already expects a 0–5 V single-ended source on its own ±5 V
convention (`wl-sync` design spec §6.1), so the input stage on that side is a unity buffer with
nothing left to derive from these numbers — there is no scaling network to design against this
note.

> **The averaging time constant was added to this table on 2026-08-15, and it belongs here.**
> This note opens by calling itself "the whole of what this project owes `wl-sync`", and it was
> not: the time constant is part of the output contract in the design spec §3, and it is the
> number that sets how fast this device's envelope responds. `wl-sync` §6.5 runs this signal
> into a comparator whose threshold is a *behavioural parameter* — so how long the envelope
> takes to cross that threshold is a behavioural property of the task, not an internal detail
> of this box.
>
> Two things about it that a scaling-free interface does not make harmless:
>
> - It is **187 ms**, not the 200 ms the bank position is named after
>   (τ = Z<sub>OUT</sub> × C<sub>AVE</sub> = 85 kΩ × 2.2 µF).
> - **It varies 165–209 ms unit to unit** — the LTC1966's Z<sub>OUT</sub> is specified
>   75/85/95 kΩ, and no capacitor tolerance addresses that. Anything on the `wl-sync` side
>   that needs the envelope timing to better than ±12% must measure it per unit rather than
>   read it here.

## What the pedestal is for

This is the one number above whose purpose is not obvious, so it is stated plainly rather than
left implicit. **Without it, 0 V and "the chair is perfectly still" would be the same reading**,
and there would be no way to tell a working, motionless device apart from one that is off,
unplugged, out of battery, or broken. With a 0.250 V floor under every live reading, any recorded
sample *below* the pedestal means the device was not alive when that sample was taken — so the NI
record proves liveness sample by sample, after the fact, from the same channel that already
records motion.

**This is a post-hoc proof, not a real-time one.** Nothing in this design detects a dead or
absent device while a session is running — a deliberate choice, not an oversight, and it covers
two distinct failures the same way: a device that was simply never switched on, and a battery
that goes flat mid-session (this design has no low-battery cutoff). Neither trips anything in
real time. The only defence that operates *before* a session starts, rather than being discovered
afterward in the data, is the `wl-works` checklist item below.

## Setting the comparator threshold is not a bench activity

The electrical facts above are everything `wl-sync` needs to build its own front end, but they
are not enough on their own to set the comparator threshold that gates task progression
(`wl-sync` design spec §6.5) — that number cannot be derived from this note, or from a bench
measurement, or from anything in this repository.

Set it empirically, from behaviour: record this analog channel across real sessions, compare the
distribution of readings during quiet periods against the distribution during genuine shaking,
and set the `MCP4728` channel that drives that comparator from where those two distributions
actually separate for the animal in question. `wl-sync` §6.5 already treats this threshold as a
behavioural parameter, not a hardware constant — recording it, and re-recording it whenever it
moves, belongs in the session record for the same reason any other task-gating parameter does: one
that is not recorded is a reproducibility hazard.

This also follows directly from this project's own accepted trade-off (design spec decision 2,
§8.3): the resting baseline drifts with temperature, because this all-analog design accepts that
rather than closing it with a microcontroller and a fixed digital reference. A threshold set once,
on one bench, on one day, is not guaranteed correct on a different day at a different room
temperature — one more reason the threshold belongs in the session record rather than in firmware
or in this note.

---

## For `wl-works`: two checklist items

`wl-works`' own checklist design
(`docs/superpowers/specs/2026-08-08-row-26-checklists-design.md` §2.1) uses challenge-response
items — an item and its expected state, e.g. `Ignition Switch … OFF` — deliberately in place of
full sentences, because that form is what stays readable "at three in the morning with an animal
in the chair." These two lines are written in that same form, ready to carry into whichever
`wl-works` checklist covers pre-session rig preparation. Both are mitigations this design chose
*deliberately, in place of hardware* that could have closed them electrically — see decisions 8
and 9 and §5.3–§5.4 of the design spec.

```
wl-shook … ON, green
wl-shook USB … DISCONNECTED
```

**`wl-shook … ON, green`.** A device that was never switched on emits 0 V, and the downstream
comparator reads 0 V as perfect stillness — the task then runs ungated for the entire session,
with nothing else complaining (design spec §9, decision 8). A flat battery fails exactly the same
silent way, since this design has no low-battery cutoff (decision 9) — which is why one checklist
line covers both failures with one action. Checked by pressing the `TEST` button and confirming at
least the lowest-threshold gauge LED lights green: this design has no continuously-lit "power on"
indicator at all — every panel LED is either momentary (the gauge) or driven directly from the USB
port rather than the battery (charge status, USB-CONNECTED), deliberately, so that nothing on the
panel is a light source in front of an animal performing visual psychophysics (design spec §6,
decision 11) — so the momentary gauge is the only way to check "on" that exists. No green light
means stop, whether the cause is the switch or the charge; this line is not asking the checker to
tell those two failures apart. This same line also covers the power-on transient: switch
`wl-shook` on **before** the session, never during — the high-pass capacitors and the RMS
converters take a second or two to settle at power-up, and the comparator reads that settling as
motion (design spec §6).

**`wl-shook USB … DISCONNECTED`.** A USB cable left plugged in bonds the analog reference to
mains earth through the VBUS return the instant it mates, whether or not current is actually
flowing — **even with charging inhibited by the power switch**, because that interlock cuts charge
current, not the physical connection (design spec §5.4). That breaks `wl-sync` §5.3's own
loop-free premise for every analog sensor on its board, not only this channel. This design's own
bright, continuously-lit USB-CONNECTED LED is the only other defence against it; there is no
electrical interlock standing behind that LED.

**Neither check runs during a session.** Both are pre-session checks for exactly that reason — see
"What the pedestal is for," above, for what a session run with the device silently dead or
silently grounded actually looks like afterward in the recorded data, since nothing catches either
failure in real time once the session has started.

---

## Status

Every figure in "The contract," above, is checked directly against this project's own schematic
generators and the `wl_shook.convert.Calibration` defaults, not merely read off the design spec —
verified while writing this note. They agree exactly; there is no open disagreement between what
this project designed and what it has actually generated.

**No physical unit exists.** The schematic is complete and ERC-clean and the board is placed, but
routing has not started — it is deliberately held behind a pre-layout design-review sign-off that
cannot be completed until pin-1 handedness is confirmed against two of ADI's own published artifacts
against the footprint (see `hardware/README.md`, "Pin 1 orientation," and
`hardware/shook/design-review.md` row 11). Nothing has been fabricated, assembled, or
bench-measured. Every number above is derived or sourced, none of it measured — read this note as
the designed contract, not as a calibration certificate.
