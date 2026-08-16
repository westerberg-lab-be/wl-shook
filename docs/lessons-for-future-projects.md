# Lessons for future hardware projects

**Written 2026-08-15, from `wl-shook`** — a battery-powered 3-axis accelerometer box: analog
signal chain, no MCU, custom LCC footprint, 129 components, 96×66 mm two-layer board,
generated-from-Python KiCad sources, printed enclosure.

Written for an agent starting a comparable job: design a custom device, take it from spec to
schematic to board. Every claim here was paid for. Where a lesson is specific to this board's
shape, that is marked — **the failure mode of a lessons document is over-generalising, so each
section says where it stops applying.**

---

## 0. The one habit, if you read nothing else

**A check that cannot fail is not a check, and they are the default rather than the exception.**

This project accumulated **sixteen** distinct instances of a check reporting success while
measuring nothing or measuring the wrong thing. Not sloppiness — every one looked correct, exited
zero, and was written by someone trying to be careful:

| what it looked like | what it was doing |
|---|---|
| a netlist regex, clean run | matching **0 nets** in a file containing 89 |
| a test suite, exit 0 | skipping every test |
| a BOM with a `Qty` column | `Qty` is not a real field name; every cell blank |
| a footprint with a reference | silkscreening `REF**` onto the board |
| eight tests passing | on stale data, from a memoised *failure* |
| an interference dimension | doing nothing in half the printed units |
| a CAD boolean | unable to see a zero-thickness gap |
| a placement collision check | comparing courtyards for a part whose courtyard is not its extent |
| a router reporting 78/82 nets routed | emitting **zero** segments |
| a clearance halo owned by one net | which its neighbour was free to route into |
| a DRC run | checking KiCad's defaults, not the rules in the report's own header |
| a via-clearance unit test | passing identically before and after the bug it claimed to catch |
| a board-edge margin | blocking cell centres, ignoring track half-width |
| a segment regex | reading 0 tracks from a fully routed board after another tool re-saved it |
| a router reporting **"0 of 82 unrouted"** | on a board with 54 missing connections |
| a smoke test that passed | testing `import` while the product runs as a script |

**Three of those are the same bug** — a regex over a generated file, broken silently when another
tool rewrote the format. It recurred *after* being written up as a lesson, in the same session.

Practices that actually caught things:

- **Break the check on purpose and watch it fail.** Nothing else establishes that it works. Two
  of the above were caught only this way. Commit the negative control if the logic is non-trivial.
- **Open the output and read it.** Never infer success from an exit code. The zero-segment router
  was caught by one number in a summary line.
- **When a parser finds nothing, that is a parser failure until proven otherwise.** Assert it:
  `assert out or "(segment" not in text`. "Zero results" and "no such thing in the file" are
  different answers and must not share a code path.
- **Test the invocation path you ship.** `import module` and `python module.py` execute
  differently. A twenty-minute run died on a `NameError` a passing smoke test could not see.

*Generalises completely.* Nothing here is about hardware.

---

## 1. Rank on the independent checker, never on the tool's own report

The most expensive single error in this project.

The router announced **"0 of 82 nets unrouted."** DRC found **54 missing connections**, 28 of them
ground. Cause: ground pads were connected by a separate code path whose failures were recorded in
a *different field* from the one the summary read. An entire category of failure was invisible to
the thing reporting success.

Worse: a benchmark had been built *specifically* because DRC is the arbiter, its table had both
columns side by side, and the wrong one was read anyway. Two conclusions reversed on correction.

**Rules:**

- Decide the arbiter **before** you have results, and write down why. Here: `kicad-cli pcb drc`.
- The tool's self-report is a *hypothesis*. The arbiter is the *measurement*.
- When they disagree, the disagreement is the finding — do not reconcile it away.
- Beware conclusions that reduce your own work. "This needs a human" is a conclusion that
  deserves the same scrutiny as any other, and got less.

*Generalises completely,* and hardest to follow when the self-report agrees with what you hoped.

---

## 2. Sourcing: go to the vendor's own fabrication output, not their drawings

The blocking question here was pin-1 handedness on a ceramic LCC: two figures in the *same*
datasheet disagreed about which corner is pin 1. Getting it wrong mirrors the footprint, every
terminal lands on the wrong pad, and **ERC, DRC and every test are structurally blind to it**
because the pad pattern is symmetric — the board is internally consistent either way.

An earlier plan gated this on buying a physical sample, which put routing, fab and assembly behind
a purchase order. That was wrong, and the correction is the transferable part:

**A mainstream part from a major manufacturer is exhaustively documented, and the vendor publishes
their own resolution of their own ambiguity.** Specifically:

1. **Evaluation-board design files.** Inside the Gerber package is usually an **IPC-D-356A
   netlist** — machine-readable *pin number → XY coordinate*, exported from the vendor's own CAD.
   No figure to interpret, no drawing convention to misread. It settled in minutes what two
   sessions of reasoning about figures had not.
2. **A second, independent board** using the same package (here, the sibling part's eval board)
   — identical to the last digit.
3. **The datasheet figure that states its own viewpoint** ("TOP VIEW (Not to Scale)").

The dissenting figure was then *explained* rather than outvoted: its pin-1 marker came from the
package outline's **bottom view**, pasted into a top-view land pattern without being mirrored.

**Takeaways:**

- **When a vendor publishes fab outputs, read the IPC netlist first.** It is the one artifact in a
  design-file set that states pin-to-coordinate mapping unambiguously and in text.
- **Top-view vs bottom-view is the classic package-drawing trap.** When two figures disagree about
  handedness, check the viewpoint before anything else.
- **Prefer explaining a contradiction to outvoting it.** "Three sources beat one" is weak;
  "here is the mechanism that produced the wrong one" is durable.
- **Do not gate design work on a purchase when the answer is published.** Reserve "verify against
  a physical sample" for dimensions genuinely unsourceable from any primary document.
- **Check quotations against the source.** Two strings attributed to a sibling project's spec did
  not occur in it. Both were fair paraphrases — set in quotation marks, which makes them
  fabricated citations.

*Generalises to any part from a vendor with an eval board.* For a small vendor, a house part, or a
part with no eval hardware, you are back to figures and a sample — and then the physical-sample
gate is correct rather than lazy.

---

## 3. Footprints: a courtyard is not an extent, and that assumption is load-bearing

**The single worst defect found.** The BNC's footprint has two pads, as expected. Pad 2 is a
**15.24 mm ring around a 9.65 mm drill** — the hole the connector body passes through — at
**(−12.7, 0)**, half an inch from the signal pin and **entirely outside its own courtyard**.

Placed at the sensible position, that hole landed on two quad op-amps: **seven pins inside the
drill**, 30 pads overlapping the ring. A fabricated board would have had a 9.65 mm hole where its
output stage should be.

Nothing caught it. The placement check compared *courtyards*, and this footprint's courtyard is
not its extent, so it compared the wrong rectangle and passed. ERC never reads placement. DRC had
never run because the board was unrouted. No test read pad geometry. The floorplan recorded the
part at its reference position, which was correct and looked fine — **the damage was 12.7 mm away,
in a region the floorplan attributes to other parts.**

It surfaced only because an autorouter could not connect **two adjacent pins on one package**.

**Assert these on every board, from the start:**

```python
def test_every_footprints_courtyard_encloses_its_own_pads(): ...   # the root cause
def test_no_two_components_have_overlapping_pads(): ...
def test_nothing_is_placed_inside_another_parts_hole(): ...
```

The first is the important one: it is the *precondition* every courtyard-based check silently
depends on. A stock footprint whose courtyard understates its extent is not necessarily wrong for
its own purposes — a bulkhead connector's body hole is arguably not "courtyard" — but it is wrong
as an **input to a courtyard-based check**, and that is what to assert.

**Related, found in the same family:** the BOM named `1N4148` and `1N5817` — **through-hole part
numbers** — on SOD-123 SMD footprints. Ordering the value strings verbatim delivers parts that do
not fit. The footprints were right, the netlist was right, and nothing compares a value string to
a package. Check the package implied by every part number against the footprint actually placed.

*Generalises to every PCB project.* Weight scales with how many footprints come from stock
libraries you did not draw — which is most of them, and stock libraries are exactly where this
kind of surprise lives.

---

## 4. Numbers: the generator is usually right and the documents are usually stale

Four numbers in this project were **correct inside the code that computed them and wrong in every
document facing outward** — and the top-level README named those documents authoritative for every
electrical fact.

| stated | actual | why it drifted |
|---|---|---|
| 4.663 V trim target | **4.670 V** | two nearly-equal quantities conflated; the code even stated the rule that they "are one derived pair" and then did not apply it to itself |
| ~85 kHz carrier | **80 kHz** | reconciled when the part was chosen, never propagated |
| 200 ms averaging | **187 ms** | the *name of a component position*, not what the parts realize |
| 0.1 µF bypass | **0.33 µF** across six caps, on two sheets | 70% belonged to a sheet written later, by a task with no way to know the constraint existed |

**Patterns worth carrying:**

- **Nominal labels are not realized values.** "The 200 ms position" realized 187 ms. Say both.
- **Check whether part-to-part spread dwarfs your correction.** The 200 ms → 187 ms fix is 13 ms;
  the component's own spec spread makes it **165–209 ms unit to unit**. Correcting the label
  while omitting the spread would have been the smaller truth. *Ask "what is the honest error
  bar" before "what is the exact value".*
- **Cross-sheet seams are where numbers rot.** The bypass total was a *seam*, not an oversight
  inside one sheet: no file outside the sheet that defined the constraint even mentioned it. When
  a constraint lives in one module and the things that violate it live in others, write the
  constraint where the violators are.
- **Assert absolute values in tests, not just topology.** Every netlist test here checked *which
  pin reaches which net* — genuinely the harder half, and it caught real defects. But you could
  edit any resistor, regenerate, and all tests still passed, on a project whose stated failure
  mode is wrong numbers. Assert the values, and **recompute derived quantities from them** so a
  pair cannot drift apart.

*Generalises to any project with generated artifacts and prose documentation* — which is any
project where the reasoning lives somewhere other than the code.

---

## 5. Routing: what was measured, and what it means elsewhere

Eight strategies, identical placement, one attempt each, scored by DRC. Full study in
[`routing-strategy-findings.md`](routing-strategy-findings.md).

| method | DRC unconnected | electrical | sec |
|---|---|---|---|
| **greedy + preferred directions + rip-up** | **38** | 0 | 43 |
| greedy + preferred directions | 39 | 0 | 52 |
| greedy + rip-up | 80 | 0 | 400 |
| greedy (baseline) | 83 | 0 | 85 |
| greedy + fanout | 96 | 0 | 77 |
| PathFinder (3 variants) | 108–111 | 262–635 | 651–1397 |

**Preferred layer directions dominates everything** — one layer horizontal, one vertical, as a
*cost* not a ban. 83 → 39 unconnected, ~10 lines, and it runs *faster* than the baseline because
the search stops thrashing through congested same-layer copper. Crossings become vias by
construction instead of collisions to negotiate.

**When this transfers:** any board where routing layers are shared between signals — most
two-layer boards, and four-layer boards with only two signal layers. **When it does not:** boards
with dedicated plane layers and abundant routing space, where congestion is not the binding
constraint; and any board where a specific net needs a deliberate non-Manhattan path.

**Rip-up and reroute: cheap after preferred directions, poor value before it** (400 s to go
83 → 80). Value scales with congestion — on a sparse board it will do nothing, on a dense one it
is the difference between finishing and not.

**Fanout, as implemented here, made the board worse** (83 → 96): the stubs laid escape copper the
later net route did not reliably join, manufacturing orphan copper. The technique is standard and
correct; the ten-line version was not. **It matters in proportion to how much fine-pitch you
have** — with BGA or 0.4 mm QFN it is essential, and on an all-0805 board it is pointless.

**Best-of-N net orderings: worthless.** Attempt 1 won every run. If reordering changes your
outcome, the outcome is a property of the permutation, not the board — that is a signal to change
the algorithm, not to run more permutations.

**PathFinder (negotiated congestion) could not be made to converge here**, and that is a statement
about the implementation, not the algorithm — it is what real routers use. One genuine bug was
found and fixed: on a 0.125 mm grid **no integer conflict radius can express a 0.35 mm spacing
rule** (one cell too loose, two cells 43% too strict), so it was hunting a solution its own
conflict test forbade. Re-gridding halved the conflicts and it still plateaued. The likely shape
of the rest: PathFinder wants a **resource** model — one cell = one routing slot — applied at a
*global* level, with detailed geometry routed inside the global assignment. Applying it directly
to a fine geometric grid with continuous clearance is a category error.

**If you are writing a router: do preferred directions first, then measure before adding anything
else.** The techniques that felt most sophisticated were the worst value.

---

## 6. Diagnosis: separate "the geometry forbids this" from "my search lost"

Eight routing passes were spent tuning parameters against a constraint that had nothing to do with
routing. The diagnostic that finally broke it open takes seconds:

> **Can this pad reach open space on a completely empty board?**

It found **ten pads that could not escape at all** — every one an inner pin of the three
finest-pitch packages. No amount of rip-up could ever have helped, because nothing was in the way.
The cause was **half a grid cell of over-conservatism** in the clearance model, added earlier to
chase violations that turned out to have a different cause entirely. Real geometry left 0.200 mm
of clearance for those escapes; the model left 0.0125 mm, which any off-grid placement erases.

**Transferable shape:** when an optimiser plateaus, ask whether the objective is *achievable*
before improving the search. Run the problem with all soft constraints removed. If it still fails,
the constraint is structural and no search improvement will help.

**A plateau at a constant number is a signal, not a limit.** Three parameter variations landing on
*exactly* the same value meant the algorithm was the constraint. It was read as a property of the
board, and remaining work was handed to a human on that basis. It was not a property of the board.

**And beware conservatism you added for a reason you have since fixed.** The half-cell margin was
compensation for a bug that was later fixed properly elsewhere. It stayed, silently consuming the
margin the tightest part on the board needed. *When you fix a root cause, go back and remove the
mitigations you added for the symptom.*

*Generalises to any constrained-search problem.*

---

## 7. Tooling gotchas (KiCad-specific, but the shapes are general)

- **Design rules do not live in the board file.** A `(rules ...)` block inside `.kicad_pcb` makes
  KiCad refuse to load it. They live in the `.kicad_pro`. And there, `min_clearance` is a *floor
  the checker enforces*, **not** the clearance applied between nets — that comes from the **net
  class**. Setting only the former leaves DRC silently checking its own defaults while your report
  claims otherwise.
- **`kicad-cli pcb drc` does not fill zones.** On a board where a plane carries a net, an unfilled
  pour makes DRC report every connection to it as missing — a report structurally incapable of
  distinguishing a good board from a bad one in the net that matters most. `pcbnew` is importable;
  use its own `ZONE_FILLER` rather than hand-rolling a polygon boolean.
- **Regenerating a root schematic can orphan its children.** Root UUID changes; children embed it
  in every symbol instance path. ERC, netlist export, board generation and the whole test suite
  passed with two of four sheets pointing at a root that no longer existed. Regenerate all, or none.
- **Another tool re-saving your file changes its format.** `pcbnew` drops the numeric net table
  and refers to nets by name. Three separate parsers broke on this, each returning *zero* rather
  than raising.
- **The CLI cannot do everything the GUI can** (no Specctra DSN export, so no freerouting
  round-trip from a script). Check what the CLI actually offers before designing a pipeline around
  a step that only exists in the GUI.

*The specifics are KiCad's. The shapes — "config lives somewhere non-obvious", "the checker needs
a preparation step", "another tool rewrites your format", "the CLI is a subset" — are universal.*

---

## 8. Judgment

- **Do not sign the human's sign-off.** This project's design review says it is signed by a human
  rather than generated as already-passed. An agent ticking its own boxes destroys the instrument.
  Clear the rows, present the evidence, leave the signature blank, and say plainly when work
  proceeded past an unsigned gate.
- **Record process irregularities rather than smoothing them.** Placement ran before its own
  review gate was signed. That is in the review, stated, rather than quietly reordered.
- **Distinguish "flagged and reasoned" from "silently resolved".** Where a source was ambiguous,
  the durable move was writing down the ambiguity, the choice, and what would settle it.
- **An unproven idea does not stay in because it sounds right.** Fanout is textbook. The measured
  version made the board worse and was removed on the evidence, with the reasoning recorded so
  nobody re-adds it from first principles.
- **Say what you did not do.** The gauge thresholds here were left provisional because no citable
  discharge curve exists; guessing one would have been the mistake the project kept undoing.
  Delivering the *reason it cannot be closed*, plus the machinery to close it later, is worth more
  than a plausible number.

---

## 9. Suggested order of operations for a new board

Ordered so the expensive-to-reverse checks come before the work that depends on them.

1. **Spec and decisions register first**, with rationale per decision. Half the later arguments
   are already settled there.
2. **Part selection with primary sources.** For anything custom-footprinted, resolve pin-1 and
   package handedness *now*, from vendor fab outputs. It is invisible to every downstream check.
3. **Footprint sanity before placement.** Courtyard-encloses-pads, package-implied-by-part-number
   matches footprint. Cheap, and both classes of failure survive to fabrication.
4. **Schematic, ERC, netlist contract tests** — topology *and* absolute values.
5. **Placement, then geometry tests**: pad overlap, holes, courtyards. **Do not wait for routing
   to find placement errors** — that is how a 9.65 mm hole through two op-amps survived to a
   routing attempt.
6. **Routing: preferred layer directions from the first attempt.** Measure against DRC. Add
   nothing else until you have measured.
7. **Fill the planes, then DRC.** Then generate the report *from the board*, never from the
   router's own tallies.
8. **Procurement check with real part numbers** — it will find BOM defects nothing else can, such
   as through-hole part numbers on SMD footprints, or a jumper with no shunt on the BOM.
9. **Bring-up checks that name what has never been measured**, and be explicit that analysis is
   not measurement.

---

## 10. What this project still does not know

Included because a lessons document that only lists wins is itself a check that cannot fail.

- **Nothing has been fabricated, assembled or measured.** Every figure is derived or from a
  datasheet. Not one is a measurement.
- **PathFinder was not made to work** — right algorithm, unresolved implementation.
- **39 DRC unconnected items remain** on the routed board, and my fanout implementation is a known
  net negative.
- **No battery cell has been chosen**, which keeps the gauge thresholds provisional and the runtime
  estimate unanchored.
- **One supply-stability question passes on analysis only.** Nothing has measured the loop.
- **Two documented gates remain unsigned**, deliberately.
