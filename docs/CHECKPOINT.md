# wl-shook — handoff, 2026-08-16

**Read this first, then `hardware/README.md` for how to run things.** Branch `main` (renamed from
`feat/wl-shook-v1` on 2026-08-18 — older commit messages and notes still use the old name).

This is a handoff, not a history. How each defect was found lives in
`hardware/shook/design-review.md` (rows 1–16); the transferable version in
[`lessons-for-future-projects.md`](lessons-for-future-projects.md); the blow-by-blow in `git log`.
What follows is only what a fresh session needs in order to act.

---

## State

| | |
|---|---|
| Schematic | 4 sheets, ERC **0/0** |
| BOM | locked — 56 lines, 129 components, tolerance column populated |
| Board | placed and **fully routed: 82 of 82 nets, 0 unconnected items, DRC-clean** |
| | 1360 segments, 464 vias, filled `AGND` pour on `B.Cu` |
| Enclosure | base + lid + battery hatch; all penetrations cut |
| Tests | **90 passing** |

Plan tasks 1–10, 11 (Steps 3, 3b, 4), 12, 12b, 12c and 15 are complete. The 2026-08-15/16
enclosure work — cell choice, shell resize, all penetrations — is **not** a plan task; it is
written up as "Task 12d" inside `enclosure/README.md` for continuity with 12b/12c, but do not go
looking for it in the plan.

**Nothing has been fabricated, assembled or measured.** Every figure in this repository is derived
or sourced from a datasheet. Not one is a measurement. Preserve that distinction in anything you
write — several rows below exist only because it was once blurred.

Design record (renders, decisions, rulings, open gates):
<https://claude.ai/code/artifact/9840f907-2eab-4fac-a8b8-d08067168b6a>

---

## Do this next

**Task 11 Steps 1–2 — fab outputs. Never started, and now unblocked.** `hardware/shook/fab/` does
not exist. Steps 3, 3b and 4 of that task *were* done (pin-1 handedness, routing), so the task
reads as complete in older notes — the part that produces what a fab house needs was skipped.

```bash
kicad-cli pcb export gerbers -o hardware/shook/fab/ hardware/shook/shook.kicad_pcb
kicad-cli pcb export drill   -o hardware/shook/fab/ hardware/shook/shook.kicad_pcb
kicad-cli pcb export pos --format csv --units mm \
  -o hardware/shook/fab/shook-pos.csv hardware/shook/shook.kicad_pcb
kicad-cli pcb render --side top    -o /tmp/shook-top.png hardware/shook/shook.kicad_pcb
kicad-cli pcb render --side bottom -o /tmp/shook-bot.png hardware/shook/shook.kicad_pcb
```

Step 2 asks you to **look at the renders** and confirm three things by eye: the ADXL354 sits over a
mounting hole; its pads extend past the package outline so the castellations are reachable with an
iron; the doubler is not near the sensor corner. That is a real check — a clean DRC does not cover
any of it.

**Then, in rough order of value:**

1. **Close the unsourced hardware.** It accumulated across the enclosure work and now blocks the
   last uncut geometry: the **bushing** (`BUSHING_D_MM` is flagged "unsourced until a real bushing
   is selected"), **captive panel screws** (what blocks the boss counterbores), **cell spring
   contacts**, **hatch retention**, **light pipes for `D6`–`D9`**, and the **USB-C sealing plug**
   — without which spec §5.4's mitigation is only two-thirds present. All catalogue work.
2. **Design-review row 1 — the CK JS202011CQN switch throw-pairing.** Open since Task 9, still
   unverified against any document. KiCad's own footprint cites the datasheet
   (`ckswitches.com/media/1422/js.pdf`). A real electrical question: which pole pairs with which
   throw decides whether the charge-inhibit interlock works in the direction everyone assumes.
   Currently deferred to Task 14 check 8.
3. **Regroup the gauge LEDs — but only *before* any hand-routing.** `D6` is at x=53.32 while
   `D7`/`D8`/`D9` sit at 5.28/11.04/16.80, so a three-segment battery gauge has one segment 37 mm
   from the other two with charge-status between them. Nothing is electrically wrong; it is a
   usability defect against `floorplan.md`'s own "one panel cutout, one purpose" reasoning. It
   needs a re-place and re-route, so doing it *after* someone hand-finishes the board wastes that.
4. **Procurement columns** — stock, price, lead time, lifecycle on all 56 lines. Left until near
   ordering on purpose; the data is volatile.

---

## Still open, and why

- **`design-review.md` §7 is unsigned, deliberately.** Every row is evaluated, including the four
  added during layout (13–16). The signature is a person's; an agent ticking its own boxes would
  defeat the instrument. Routing proceeded past this gate on the owner's explicit instruction.
- **Row 12, `+5V5` loop stability** — passes on analysis; no measurement exists. Task 14 check 10.
- **Procurement half closed.** `procurement-check.md` has a real orderable MPN per line and found
  three BOM defects in the writing: through-hole diode part numbers on SMD footprints; `JP1`/`JP2`
  with no shunts on the BOM at all; `C4`/`C5` needing a DC-bias check (a 16 V X5R at the doubler's
  ~8.4 V typically loses 50–70% of its capacitance).
- **Gauge thresholds still provisional.** No citable low-rate discharge curve exists for any
  candidate cell. `gauge-thresholds.md` establishes the thresholds are being read off the *wrong
  kind* of curve — this device draws C/200 (~1 mV IR sag) against published 0.2C curves (~48 mV) —
  and the error runs the unfavourable way, so the only warning this design has fires later than
  intended. **Free fix: Task 14 check 7's runtime test *is* the experiment that produces the real
  curve. Log `VBAT` during it.**
- **The BNC is marginal, and it is a first-article check.** `J3`'s barrel is 11 mm of a 13.7 mm
  connector; a coupling nut needs ~5 mm proud of whatever it descends against. The lid's Ø24 dish
  and Ø16 bore leave roughly 4 mm of knurl exposed — grippable, not comfortable, and the best a
  flat lid can do at this cavity depth. **Try a real plug.** If it fails: a right-angle BNC (board
  change) or a panel-mount BNC on a pigtail (BOM change).
- **`SW1`/`SW2` are finger-reachable but 9–11 mm recessed.** Workable. A printed slider cap and a
  captive plunger are the improvements; both need a fastener nobody has picked.
- **What genuinely needs hardware** is all *measuring the built device*: spin calibration (**trim
  to 4.670 V** — not 5.000, and no longer 4.663), tap test, temperature sweep against `ACC_TEMP`,
  and the first-article print check — measure the clamp pillar for **neck bow as well as contact**.

---

## Traps that will bite you specifically

**The routing workflow is five steps and the order is load-bearing** — `route → fill → stitch →
fill → drc`, commands in `hardware/README.md`. Skipping either fill makes the DRC report
structurally incapable of telling a good board from a bad one, because `AGND` is carried by a pour
rather than by tracks.

**A pour is not a plane.** Bottom-layer tracks cut it — here into 8 islands. A ground via left on a
10 mm² island is an **open circuit that every rendering hides**. That is what
`stitch_ground_islands.py` exists for, and it reads the polygons KiCad *actually filled* rather
than predicting them, which is why it has to run after a fill and be followed by another.

**Appending copper to a filled board must use net NAMES, not codes.** `render_segments()` writes
`(net 66)`; pcbnew writes `(net "SUMV_AVG")`, and a pcbnew-re-saved board has **zero** top-level
`(net N "name")` declarations. A bare code resolves to whatever that number now means — it silently
split an unrelated net in half and produced dangling vias. Same file, same class: `inject_copper()`
anchors on `(embedded_fonts no)`, of which a re-saved board has **134** rather than 1, and it
*strips* existing copper — so it is wrong for any additive pass.

**Regenerating the root schematic sheet silently orphans every child sheet.** `gen_shook.py` mints
a new UUID each run and the children embed it. ERC, netlist export, PCB generation and the whole
test suite once all passed with two of four sheets pointing at a root UUID that no longer existed.
Regenerate all four children after the root.

**Design rules do not live in the `.kicad_pcb`.** A `(rules ...)` block there makes KiCad refuse to
load the board; they belong in `shook.kicad_pro`. And `min_clearance` there is a *floor*, not the
clearance DRC applies between nets — that comes from the net class.

**`INNER_H_MM` = 21.5 is not a free number.** Three things bound it at once: the 18650 in its floor
bay (18.5 + clearance), `D10` (19.20 above the cavity floor), and `J3`'s barrel tip (21.30, i.e.
0.20 below the lid). Raising it "to give the BNC room" does not work — a plug cannot reach a barrel
that ends flush with a lid at *any* cavity height — and it costs battery and board clearance. The
clamp pillar's entire buckling chain derives from it (`enclosure/README.md`, "Task 12d"), and note
that shortening it made the margin **worse**, not better: only the fat segment shortened, so
capacity rose 6.8% while axial stiffness rose 17.6%.

---

## The habit worth carrying forward

**Nineteen** times in this project a check reported success while checking nothing, or while
checking the wrong thing. Full table in `lessons-for-future-projects.md` §0. Two items from it that
a fresh session should actually hold onto:

**A correct check with a narrow scope reads exactly like a broad one.** The procurement audit's
*"top-mount horizontal — matches the footprint exactly"* was true, and did confirm the MPN against
the footprint. Nothing asked whether the footprint suited where the part was *placed* — and the
USB-C sat 14.95 mm behind the board edge, unmatable by any plug. **Write down what a check did not
look at.**

**A plateau at a constant number is a signal, not a limit.** Twice here a bug was mistaken for an
algorithmic ceiling: "20 unrouted is this router's ceiling" (it was the clearance model) and "38–39
is where the strategies land" (it was the pad-shape model — the real answer is **0**). Both times
the tell was identical: several different configurations landing on suspiciously similar numbers.
Both times the conclusion *reduced the work left to do*, which is exactly the kind that deserves
more scrutiny rather than less.
