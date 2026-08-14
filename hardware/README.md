# wl-shook hardware

KiCad sources and generators for the wl-shook board: a battery-powered, chair-mounted box that
measures total motion energy and emits it as one analog voltage on a BNC.

Full design rationale — the signal chain, the combiner mathematics, the power and isolation
scheme, and the calibration procedure — lives in
[`docs/superpowers/specs/2026-08-13-wl-shook-design.md`](../docs/superpowers/specs/2026-08-13-wl-shook-design.md).
The implementation plan (task breakdown, net naming convention, file layout) is at
[`docs/superpowers/plans/2026-08-13-wl-shook.md`](../docs/superpowers/plans/2026-08-13-wl-shook.md).
This document states electrical facts and tooling instructions only, and links to the spec
rather than restating its reasoning.

## Layout

- **`hardware/gen/`** — Python generators emitting `.kicad_sch`/`.kicad_pcb` files. As of this
  commit it holds only the vendored framework (`kicad_sch.py`, `kicad_pcb.py`); the wl-shook-
  specific generators (`gen_wl_shook_lib.py`, `gen_shook.py`, `gen_shook_<sheet>.py`,
  `gen_shook_pcb.py` — see the plan) don't exist yet.
- **`hardware/lib/`** — this project's own symbols and footprints for parts KiCad doesn't ship
  (`wl-shook.kicad_sym`, `wl-shook.pretty/`). Neither exists yet; Task 3 creates both.
- **`hardware/shook/`** — the KiCad project. As of this commit it holds only `sym-lib-table` and
  `fp-lib-table`; `shook.kicad_pro`, `shook.kicad_sch`, `sheets/*.kicad_sch`, `shook.kicad_pcb`
  and `fab/` don't exist yet — Task 3 onward creates them.

Nothing under `hardware/shook/` is a schematic or a board as of this commit — this task only
sets up the toolchain and the library paths every later hardware task builds on.

## Toolchain

- **KiCad 10.0.5 or later.** `kicad-cli version` prints the installed version.
- **`kicad-cli` on `PATH`.** On macOS this is a symlink to
  `/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli`.
- **`hardware/sym-lib-table`** — a project-scoped symbol library table registering the stock
  KiCad libraries this design draws parts from: `Device`, `Amplifier_Operational`, `Connector`,
  `Connector_Generic`, `Sensor_Motion`, `Diode`, `Switch`, `Regulator_Linear`, `power`. Extend
  it, don't replace it, if a later sheet needs a stock library not yet listed.
- **`hardware/shook/sym-lib-table`** — the same nine libraries, plus a `wl-shook` entry (`uri`
  relative to `${KIPRJMOD}`, pointing back up to `hardware/lib/wl-shook.kicad_sym`) for this
  project's own custom symbols once Task 3 draws them.
- **`hardware/shook/fp-lib-table`** — the footprint-side equivalent: `Resistor_SMD`,
  `Capacitor_SMD`, `Diode_SMD`, `Package_SO` (SOIC/TSSOP, the finest pitch the BOM allows),
  `Package_TO_SOT_SMD` (regulators and the precision reference), `Connector_Coaxial` (the BNC
  output), `Connector_USB` (the USB-C charge port), plus a `wl-shook` entry for this project's
  own footprints (the ADXL354C's castellated LCC, at minimum). Extend it the same way, as later
  sheets place parts in package families not yet listed here.
- **`hardware/lib/wl-shook.kicad_sym`** and **`hardware/lib/wl-shook.pretty/`** — this project's
  own symbols and footprints for parts KiCad doesn't ship. Neither exists yet; Task 3 owns both,
  starting from nothing rather than a stub.
- **`hardware/gen/kicad_sch.py`** and **`kicad_pcb.py`** — a reusable Python framework for
  generating KiCad files programmatically, vendored from `wl-sync` (see "Gotchas" below).
  `kicad_sch.py` exposes `Sch` and `extract_symbol()`: pull a symbol's definition out of a stock
  KiCad library, place instances on a grid, and attach a global label at each pin's connection
  point so connectivity is by label name rather than wire geometry. `kicad_pcb.py` exposes
  `Board` and `extract_footprint()`, the same idea applied to layout: pull a footprint out of a
  stock `.pretty` library, place instances at floorplan coordinates, and assign each pad's net
  from an exported netlist. Neither file has a `__main__` entry point — they are a library later
  generators import, not something that emits a file on its own. Every later schematic-capture
  and layout task imports one or both directly rather than re-deriving the technique.

## Gotchas found the hard way

These cost real debugging time to find (here, or in `wl-sync`, where a fix is one `cd` away from
mattering here too). Recorded so later tasks don't rediscover them.

- **The vendored generators are copied, not imported, and that's a deliberate trade — it costs
  drift.** `wl-sync`'s generators (`hardware/gen/kicad_sch.py`, `kicad_pcb.py`) live under its
  own `hardware/gen/`, not inside its installable `wl_sync` package, so there is nothing to
  depend on without restructuring that repo. Vendored from `wl-sync @ 5d9c16a` instead (header
  comment at the top of both files, above the module docstring) — copying is the cheaper trade,
  but it means a fix made in one copy does not reach the other on its own. The mitigation is
  recording the source commit and diffing on purpose:
  ```bash
  diff hardware/gen/kicad_sch.py ../wl-sync/hardware/gen/kicad_sch.py
  diff hardware/gen/kicad_pcb.py ../wl-sync/hardware/gen/kicad_pcb.py
  ```
  A fix found in either copy belongs upstream in `wl-sync` first, back-ported here second — not
  the other way around, or the two copies diverge on which one is correct.
- **A project's `sym-lib-table` (and `fp-lib-table`) must sit next to its `.kicad_pro`, not just
  anywhere upstream.** KiCad does not search parent directories for either table. `wl-sync`
  confirmed this empirically (identical schematic, identical stock symbol, ERC clean one
  directory level and not the next — see its own README) after losing real time to it; applied
  here pre-emptively rather than rediscovered. `hardware/sym-lib-table` alone would satisfy a
  project whose `.kicad_pro` lived directly in `hardware/`, but `hardware/shook/shook.kicad_pro`
  (Task 3) needs its own copy in `hardware/shook/` — hence `hardware/shook/sym-lib-table` and
  `hardware/shook/fp-lib-table` both exist already, ready for that file to land beside them,
  rather than being added after an ERC run comes back with every stock symbol unresolved.

## Electrical facts (output contract)

The settled interface every later hardware task designs to. Derivation, the combiner
mathematics, and the calibration procedure are in spec §3, §4 and §8 — not restated here.

| Property | Value |
|---|---|
| Connector | BNC, single-ended, shield is signal return |
| Full-scale output | 5.000 V |
| Resting output (pedestal) | 0.250 V |
| Full-scale acceleration `FS` | 1.0 g vector RMS default; 0.25 g by internal jumper |
| Averaging time constant | 200 ms default; 50 ms / 1 s by internal solder-selectable bank |
| High-pass corner | 2 Hz, 2nd order, solder-selectable |
| Output bandwidth | ~10 Hz, 2-pole |
| Output impedance | 100 Ω series, protected |
| Polarity | Non-inverted |
| Grounding | Floating — battery only, no supply drawn from the rig |

## Regenerating

No wl-shook-specific generator exists yet. `hardware/gen/kicad_sch.py` and `kicad_pcb.py` are
the vendored framework every later generator imports; neither writes a file by itself. Once a
schematic and a board exist, the standard `kicad-cli` invocations are:

```bash
# Electrical rules check
kicad-cli sch erc --exit-code-violations -o hardware/shook/erc.rpt hardware/shook/shook.kicad_sch

# Design rules check
kicad-cli pcb drc --exit-code-violations -o hardware/shook/drc.rpt hardware/shook/shook.kicad_pcb

# Gerbers and drill files
kicad-cli pcb export gerbers -o hardware/shook/fab/ hardware/shook/shook.kicad_pcb
kicad-cli pcb export drill -o hardware/shook/fab/ hardware/shook/shook.kicad_pcb

# Bill of materials
kicad-cli sch export bom -o hardware/shook/shook-bom.csv hardware/shook/shook.kicad_sch
```

All of these are deterministic from the checked-in source files once they exist, and fab
outputs (`fab/`, the BOM CSV) are committed alongside them so a board can be re-ordered without
re-running layout. `hardware/.gitignore` excludes only KiCad's own transient files — backups,
lock files, the footprint-info cache — not fab outputs.
