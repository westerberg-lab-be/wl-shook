# wl-shook fab prep — short design

*2026-12-06. Approved in conversation by the owner on the same day; this records what was agreed.*

## Intent

Make the NP-F board ready to quote and order, the way `wl-sync`'s breakout board was
(`../wl-sync/hardware/breakout/fab/README.md`, merged at `wl-sync` 2a2df15). This finishes Phase 3
(plan `2026-09-12-wl-shook-phase3-4layer-board.md`, Tasks 10 and 11). Nothing is uploaded, quoted or
ordered here: those steps belong to the owner.

## The owner's decisions (2026-12-06)

| Item | Decision |
|---|---|
| Fab houses | **JLCPCB and PCBWay**: files and quote notes for both, then compare the quotes |
| Quantity | **JLCPCB: 2 assembled; PCBWay: 5 assembled** (the owner, 2026-12-06, revising an earlier 5 at both): the cheapest order at each fab, accepting that the two prices do not compare like for like. PCBWay's assembly page states a 5-piece minimum ("Our minimum is as low as 5 pieces", pcbway.com/assembly-capabilities.html, read 2026-12-06). JLCPCB's assembly table lists "Order Volume 2 - 80000 pcs" for Standard PCBA (jlcpcb.com/capabilities/pcb-assembly-capabilities, read 2026-12-06). Neither page says whether more bare boards than assembled boards may be ordered. |
| Build | 1.6 mm, 1 oz copper on all four layers, ENIG, the same build as `wl-sync`. My call, stated to the owner and not objected to. |
| Solder mask | **Black**, white silkscreen |
| Fabricator's mark | None. The back carries the lab's branding instead. |
| Branding | **wl-style's one-colour avatar** (`w` + italic `l` in the ring), about 25 mm square, with "Westerberg Lab", "westerberglab.be" and "wl-shook" in KiCad stroke text beside it, on `B.SilkS`. The domain lockup was ruled out because its hairlines (~0.95 art units) need ≥ 0.158 mm/unit to print at the 0.15 mm silk minimum, which makes it ≥ 106 mm wide on a 96 mm board. |

## Approaches

1. **Port `wl-sync`'s fab pipeline** (chosen). This brings over `export_fab.py`, a hand-kept parts map, both fabs' BOM and CPL files, a DFM table against the published capabilities, `silk_art.py` for the branding, and a one-look `fab-look.md`. It is proven on a larger 4-layer board in the same lab, and its outputs are deterministic and tested.
2. Use the kicad-happy `jlcpcb`/`pcbway`/`bom` skills ad hoc. This was rejected because it produces outputs once, with no generator, no determinism test and no drift check, where this repository regenerates everything.
3. Gerbers only, assembly by hand. This was rejected because the ADXL354 is an LCC, and several parts have 0.65 mm pitch.

## Scope

- **Phase 3 Task 10.** Retire the island stitcher formally. The workflow already skips it; record the measured island count and settle the script's fate.
- **Correct a stale bench item.** The BNC jack height (13.70 mm) is already sourced from Amphenol's own 112404 drawing (`gen_shook_detector.py`, 2026-08-17 note: 18.20 mm overall less 4.50 mm pin protrusion). The NP-F docs list it as unverified; correct them. Mating a real plug stays a first-article check.
- **Stack-up.** Set the board's stack-up to JLCPCB's `JLC041611-7628`, citing `wl-sync`'s fetched record. Add finish and mask, and add a JLCPCB DFM rule file.
- **DRC: zero violations** (Phase 3's done criterion). Clear the silkscreen findings in the generator. The deliberate `U5`/`H1` captive-bolt pair is either fixed or carried as an explicit, tested exception.
- **Branding on the back**, as decided above.
- **Parts map.** Give every BOM line a maker part and, where JLCPCB stocks it, an LCSC number, and say who places each part. No MPN is ever invented; anything unmatched stays flagged.
- **Fab outputs and quote notes.** `export_fab.py` and `hardware/shook/fab/` hold Gerbers, drill files, position files, both fabs' BOM and CPL, and a sourcing CSV, plus `fab/README.md` with both quote forms and the DFM table. Phase 3 Task 11's visual checks are re-run on the final board. A `fab-look.md` lists what the owner should look at once.

## Non-goals and anti-goals

- No uploading, quoting or ordering. No sign-off: design-review §7 belongs to the owner.
- No circuit change.
- Nothing measured: every figure is derived, read from a cited page or datasheet, or labelled simulated.
- `wl-sync` is read-only. Code ported from it is vendored with a drift note, the way `kicad_sch.py` is.

## Left to the builder

- The silkscreen strategy: text placement, height and stroke within the fabs' published minimums.
- Where the avatar sits, provided it is clear of pads, holes and keep-outs.
- The parts-map format.
- The exact DFM table rows.
