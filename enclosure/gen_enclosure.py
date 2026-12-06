"""Parametric wl-shook enclosure for the Formlabs Form 4B.

Printed in Rigid 4000, not Rigid 10K: 10K is ~2.5x stiffer but glass-filled and
brittle, and this box is unbolted and re-bolted every time the chair is cleaned,
so it will eventually be dropped. Shell stiffness is secondary anyway -- the
captive-bolt boss under the accelerometer is what keeps the load path short
(spec Sec.7.2), which is why boss placement is tested and wall thickness is not.

Heat-set inserts are an FDM technique and must NOT be used: SLA resin is a
thermoset, so it crazes rather than reflowing around a hot insert. Bosses are
sized for press-fit brass bushings bonded with epoxy. See enclosure/README.md
for the full material rationale, the copper-foil EMI liner, and -- because this
is the one place the boss/bushing choice touches a load-bearing mechanical
argument rather than a preference -- the bushing/clamp-load assessment for the
boss that sits under the ADXL354 (this file's `boss_centres()[0]`).

GEOMETRY DISCIPLINE, load-bearing not stylistic: every coordinate this module
places is IMPORTED from wl_shook.geometry, never restated. `boss_centres()`
returns `list(BOLT_XY_MM)` verbatim -- boss #0 lands under the accelerometer
only because BOLT_XY_MM[0] == ACC_XY_MM already, one module away, and is
checked there (tests/test_geometry.py). Two generators each keeping their own
copy of that one coordinate is exactly how a resin enclosure this thin (4 GPa,
not 70) quietly stops being acceptable -- see wl_shook/geometry.py's own
docstring. Do not add a local BOSS_XY_MM or similar; import boss_centres()'s
own source instead.

THE z=WALL_MM CAVITY CUT, stated because getting it wrong is silent: the
interior cavity is subtracted starting at z=WALL_MM, not z=0. Cutting from
z=0 removes the floor entirely -- the box would still "build" (the boolean
succeeds, export succeeds, nothing raises) but there would be no material left
under the bosses to stand on, and no printed floor at all. This is exactly the
kind of defect this project's own practice note warns about: a command that
exits 0 and silently produces the wrong solid. `test_base_encloses_the_board_
with_wall_clearance` checks the OUTER footprint, not the floor, so it would not
catch this either -- the floor is verified below in main() by construction
(the cavity height is INNER_H_MM, one WALL_MM short of the block's own total
height, on purpose) and by actually reading the exported solid's bounding box
and volume, not by trusting the code that produced it.

THE SENSOR-BOSS CLAMP PILLAR (Task 12b) closes the one load-path joint Task 12
left open: without it the PCB only RESTS on the sensor boss's shoulder
(gravity and the bolt shank's own snug fit in the 2.2mm hole, nothing more),
free to separate under vibration -- spec Sec.7.1 forbids exactly that anywhere
in the load path. A normal washer-and-bolt sandwich cannot close it at this
one boss: U5's own 6 x 6mm ceramic body (half-width 3.0mm, confirmed directly
against hardware/lib/wl-shook.pretty/ADXL354_LCC14.kicad_mod's F.Fab/F.SilkS
body rect, exactly (-3,-3) to (3,3) in the footprint's own frame) sits on the
board's TOP face directly over the boss, so even the smallest M2 hardware
would land on the package, not the board -- see enclosure/README.md's "boss
under the sensor" section for the full argument this generator was left with
at the end of Task 12.

build_lid() below closes that gap with a two-stage pillar landing in the
~2.75mm annulus between U5's body and the boss's own 5.75mm edge (TASK 12C
grew both the boss and this annulus -- see BOSS_D_MM's own comment), centred
on sensor_clamp_centre() -- offset from ACC_XY_MM toward -Y ("south"), not an
arbitrary axis: every real part floorplan.md places in the sensor corner was
read back from hardware/shook/shook.kicad_pcb's own placed footprints
(hardware/gen/kicad_pcb.py's footprint_courtyard()/place_point(), the same
technique that module's own docstring documents), not reasoned from U5's
symmetric footprint alone. The other three axis-aligned directions land at
2.625mm (+Y, to C15 -- the worst of the four, despite being the direction a
purely-U5-symmetric read would suggest first), 7.00mm (+X, to C16) and
7.00mm (-X, to C15) -- C15/C16 a pair of tall THT box-film filter capacitors
with no sourced standing height anywhere in this repository; -Y is the only
one with double-digit clearance (11.375mm, to C15). This direction choice
itself was set at Task 12b and re-verified, not revisited, at Task 12c.

The pillar is NECKED, not a single uniform slender post, because a uniform
post sized to the annulus buckles (Euler, fixed-free, conservative) at only a
small fraction of the stepped design's real capacity -- not obviously enough
margin over even a generously-estimated vibration retention load. Only the
bottom PILLAR_NECK_H_MM of the span shares height with U5's own package
(sourced from the ADXL354's own E-14-1 package drawing, hardware/part-
selection.md Sec.2.2: body height Max 2.25mm, plus a 0.25mm process margin)
and needs the tight annulus diameter; above that there is no more U5 package
to clear, so the pillar flares to the much stiffer PILLAR_FAT_D_MM for the
rest of its ~22mm span. This is not a marginal improvement: the fixed-free
buckling mode shape carries essentially zero bending moment at the FREE end
(the board contact, where the weak neck necessarily sits) and its maximum at
the FIXED end (the lid, where the pillar is fat), so concentrating the
tight-diameter section there costs far less capacity than a uniform post of
the same minimum diameter would. Full numbers, both bounds, and the
physically-grounded (board mass x a generous g-level, not a sourced vibration
spec) retention-force comparison are in enclosure/README.md -- not
reproduced here because they are numbers to verify against that document,
not to duplicate and risk drifting from it.

TASK 12B FIX ROUND 1 added two more numbers the brief also asked for and a
controller-ruled constant: the pillar's own LATERAL (bending) stiffness
(derived, not assumed -- and found not to govern the sensor's own load path,
for reasons specific to this joint, not just "buckling is worse"), and
PILLAR_INTERFERENCE_MM, a small provisional axial interference build_lid()
now prints the pillar long by, so it seats under real stored preload rather
than a zero-margin hard stop. See that constant's own comment and
enclosure/README.md for both -- again not reproduced here.

TASK 12C found that fix round 1's own pinned interference (0.05mm), while
safe, was NOT manufacturable at real print tolerance: an independent finite-
element buckling solver (not the Rayleigh quotient the paragraph above uses,
which turned out to read 3.7% optimistic) put the true capacity of the OLD
1.5mm neck at ~75.2N against a ~46N seating force -- and adding Form 4B's own
+-0.1mm print tolerance pushed the worst case to 0.54x margin, a failing
design. BOSS_D_MM grew from 10.0mm to 11.5mm specifically to open the neck
from 1.5mm to 2.25mm (I_neck ~ D^4, so a 5.06x stiffness gain from a 50%
diameter increase), and PILLAR_FAT_D_MM grew from 3.0mm to 6.0mm alongside it
-- both re-verified radially against the real board, not assumed. See each
constant's own comment, and enclosure/README.md's "Task 12c" section, for the
full re-derivation (finite-element eigenvalue, cross-checked against an
independent closed-form solution) and the PILLAR_INTERFERENCE_MM this
capacity supports.

TASK 12C FIX ROUND 1 found two things wrong in that first pass, both in the
numbers, not the geometry. An arbitrating review derived the same buckling
problem from scratch (the same FE method plus an independent exact
closed-form solution) and confirmed the geometry and the verdict, but caught
that every fat-stage figure above had been computed at fat_len=19.9mm -- the
bare-nominal pillar length before PILLAR_INTERFERENCE_MM is added -- while
build_lid() itself has always built fat_len=20.05mm (pillar_len minus
PILLAR_NECK_H_MM, with the interference folded into pillar_len first). The
produced SOLID was never wrong; only the hand-derived numbers describing it
were. Second, the same review confirmed PILLAR_FAT_D_MM=8.0mm -- not the
6.0mm this task first chose -- is what this task's own motivating
"~3.2x/~2.4x" margin figures actually describe, and that 8.0mm still clears
C15/C16 with comfortable room: free margin on a first-run SLA part whose
first-article measurement is still pending, worth taking. PILLAR_FAT_D_MM
grew again, 6.0mm to 8.0mm, this round; PILLAR_INTERFERENCE_MM did not move.
See each constant's own comment, and enclosure/README.md's "Task 12c" section
("Fix round 1" specifically), for the corrected derivation.

TASK 12C FIX ROUND 2 found a defect out of that round's own scope but not
willing to leave before fabrication: PILLAR_NECK_H_MM's own comment budgets
U5_BODY_MAX_HEIGHT_MM + PILLAR_CLEARANCE_MM (2.25+0.25=2.5mm) on the
assumption the fat/neck step sits that far above the board regardless of
PILLAR_INTERFERENCE_MM. build_lid() broke that assumption by folding the
interference into fat_len -- which pushed the step down by the same amount,
eating PILLAR_INTERFERENCE_MM's own length out of the U5 clearance budget and
leaving only 0.10mm of real clearance at the 0.15mm interference this project
settled on: thinner than PILLAR_CLEARANCE_MM's own 0.25mm standard, and
thinner than Form 4B's own +-0.1mm print tolerance, so roughly half of
printed units would land with the 8.0mm fat stage (which overhangs U5's
6.0mm-square package on every side) touching or bearing on the sensor's own
ceramic package -- clamp load through the accelerometer, not the board,
undetected by any test that existed before this round. Not a present
collision (re-confirmed by Boolean intersection against U5's real footprint
and Max height, both at nominal and at Form 4B's own worst case), but a
margin defect, and this project's own repeated experience is that margin
defects become collisions the first time a real tolerance stack goes the
wrong way. Fixed by charging PILLAR_INTERFERENCE_MM to the NECK instead of
the fat stage, restoring the step's height above the board to exactly
PILLAR_NECK_H_MM regardless of the interference chosen -- true nominal
clearance restored to 0.25mm, worst-case clearance to 0.15mm. Cost: a longer
neck is a longer weak segment, so buckling capacity fell from 1728.58N to
1561.18N (-9.68%) and the worst-case margin at 0.25mm from 1.89x to 1.76x --
re-derived by the same two independent methods (exact closed-form and FE)
every prior round used, still comfortably above the margin this project has
treated as a floor. See PILLAR_NECK_H_MM's and PILLAR_INTERFERENCE_MM's own
comments, and enclosure/README.md's "Task 12c" section ("Fix round 2"
specifically), for the full re-derivation and the Boolean verification.
"""

import re
from pathlib import Path

from build123d import (
    Align,
    BuildPart,
    Box,
    Cylinder,
    Locations,
    Mode,
    export_step,
    export_stl,
)

from wl_shook.geometry import (
    ACC_XY_MM,
    BOARD_OUTLINE_MM,
    BOARD_THICKNESS_MM,
    BOLT_XY_MM,
    WALL_MM,
)

#: Boss outer diameter, millimetres. Deliberately larger than the ADXL354's own
#: 8.4 x 8.4mm courtyard (radius to the boss edge is 5.75mm; the courtyard's
#: nearest edge is 4.2mm out, its far corner 5.94mm out) -- this is fine, not a
#: defect, because the boss lands on the board's BOTTOM (bare, single-sided
#: assembly -- every one of this board's 133 footprints, U5 included, is on
#: F.Cu; nothing is ever placed on B.Cu, confirmed against the committed
#: hardware/shook/shook.kicad_pcb) while the sensor sits on the TOP. A boss
#: slightly larger than the part it supports gives the solder joints directly
#: above it MORE direct support, not less -- see README.md's clamp-load section.
#:
#: TASK 12C: grown from 10.0mm to 11.5mm -- a buckling-capacity fix, not styling.
#: BOSS_D_MM is what pins PILLAR_NECK_D_MM (below), and the neck was too thin at
#: 1.5mm: an independent finite-element buckling solver put its true capacity at
#: ~75.2N against a ~46N seating force at the (then) pinned 0.05mm interference --
#: only 1.6x margin -- and added to Form 4B's own +-0.1mm print tolerance, the
#: worst case fell to 0.54x margin (fails). Growing the boss by 1.5mm buys +0.75mm
#: on the neck's own radius (2.25mm diameter, up from 1.5mm); since I_neck ~ D^4,
#: that is a 5.06x stiffer neck, not a 50% one. Re-verified radially against the
#: real, committed board, not carried over from a prior round's note: the boss's
#: new 5.75mm reach still clears every real neighbour (nearest is C15, 7.00mm from
#: ACC_XY_MM along +Y -- 1.25mm to spare) and hardware/gen/gen_shook_pcb.py's own
#: SENSOR_SHELF_Y0_MM still starts packing the sensor-sheet parts at y=25.0, now
#: 1.25mm clear of the boss's own y=23.75 reach (25.0 - 23.75) -- tightened from the
#: old 2.0mm margin, but still clear, not a collision. TASK 12C FIX ROUND 1: this
#: margin had been enforced only by a comment in each file (BOSS_D_MM here,
#: SENSOR_SHELF_Y0_MM there) -- both had already gone stale once (see
#: enclosure/README.md's "Also fixed: the stale footnote"). It is now also a real,
#: automated check: tests/test_enclosure.py::
#: test_sensor_shelf_start_still_clears_the_grown_boss imports BOTH constants and
#: fails the moment they drift into each other, without either one moving from
#: where it already lives (see "Should BOSS_D_MM move to wl_shook.geometry?"
#: below -- this is a coupling check between two existing constants, not a
#: relocation of either). See enclosure/README.md, "Task 12c," for the full
#: neighbour survey and the buckling re-derivation (a real finite-element
#: eigenvalue solve, cross-checked against an independent closed-form solution)
#: this size was chosen against.
#:
#: NOT moved to wl_shook.geometry despite sizing a feature that now reaches close
#: to real board neighbours -- reviewed, not skipped. Unlike BOARD_THICKNESS_MM (a
#: literal physical property of the real board that this generator needs to find a
#: real surface the pillar must touch, independently checked against the committed
#: board by its own test), BOSS_D_MM is a property of the ENCLOSURE -- a mechanical
#: sizing choice, not a fact about the board. Its one point of contact with PCB
#: layout (gen_shook_pcb.py's own shelf_fill() start position, above) is a fact
#: about an ALREADY-COMMITTED board that will not be regenerated in response to
#: enclosure changes; it is re-checked here, by reading the real board back, not by
#: a second generator importing this constant. A future task that needs
#: gen_shook_pcb.py to assert this relationship in code, not prose, is the point to
#: revisit this call -- see wl_shook/geometry.py's own note on this same review.
BOSS_D_MM = 11.5

#: Boss height above the cavity floor, millimetres.
BOSS_H_MM = 6.0

#: Bushing bore diameter, millimetres -- the location hole in the resin that takes
#: the brass insert. SOURCED 2026-09-12 against the manufacturer's own table; the
#: insert's internal thread is M2 and its internal bore is not a parameter here.
#:
#: PART: Tappex 002M2, Multisert(R) unheaded, brass, M2. Its own catalogue table
#: (KVT/Tappex "Thread inserts" catalogue, Multisert section, and the identical
#: table in TME's KVT-001M2.5-EN datasheet) specifies, for the M2 size:
#:
#:     l  (insert length)      3.10 mm  (0 / -0.25)
#:     D  (LOCATION HOLE)      3.00 - 3.30 mm     <- this constant
#:     W  (min wall)           1.35 mm
#:     D1 (min boss diameter)  6.0 mm
#:     T  (min hole depth)     3.2 mm
#:
#: This boss clears every one of those with margin: wall (11.5-3.30)/2 = 4.10mm
#: against 1.35 needed, BOSS_D_MM 11.5 against 6.0, BOSS_H_MM 6.0 against 3.2.
#:
#: WAS 4.2, WHICH MATCHED NO M2-CLASS INSERT AT ALL. The old value was flagged in
#: README.md as "a plausible size ... not sourced against a specific catalogue
#: part", and it was: Tappex's location holes go 3.00-3.30 for M2, 3.70-4.00 for
#: M2.5 AND M3, and 4.60-5.00 for M3.5 -- 4.2 falls in the gap between M3 and M3.5
#: and is not the hole for any of them. Note the direction of the correction: the
#: bore SHRINKS, so the boss gains material. README.md's clamp-pillar buckling
#: analysis treats the boss as an annulus of BOSS_D_MM OD and BUSHING_D_MM bore,
#: so its section properties move the favourable way and its margins only improve
#: -- but the numbers printed there were computed at 4.2 and are now conservative
#: rather than current.
#:
#: THERMOSET CAVEAT, and why the TOP of the range is specified. Tappex position
#: the unheaded Multisert for thermoplastics, and 3.00-3.30 is a PRESS-IN range:
#: the insert OD sits above it and the interference is taken up by the plastic
#: yielding. Spec Sec.7.3 is explicit that this shell is a thermoset -- "it does
#: not reflow around an insert, it crazes" -- which is why that same sentence
#: specifies bushings "bonded with epoxy". Using 3.30, the loosest fit Tappex
#: sanction, keeps their spec while minimising the interference a thermoset has to
#: absorb, and lets the epoxy carry the joint. FIRST-ARTICLE CHECK: inspect the
#: four bosses for crazing after insertion. If they craze, spec Sec.7.3's own
#: second option -- a printed hex pocket capturing a standard M2 nut (4.0mm across
#: flats, 1.6mm thick, leaving ~3.4mm of boss wall) -- removes the interference
#: question entirely.
BUSHING_D_MM = 3.30

#: Radius, millimetres, of the annulus around each bolt boss that the copper-foil
#: liner must NOT cover. The liner is tied to AGND at one point (spec Sec.4.1); the
#: bushing inside each boss is bolted to the chair (spec Sec.7.2). Foil bridging the
#: two bonds AGND to the chair and destroys the float, which is the same failure
#: gen_shook_pcb.py:134-139 leaves the mounting holes unnetted to prevent -- that
#: comment reasons about the PAD and is silent about the FOIL, and its premise
#: ("the enclosure is 3D-printed resin (non-conductive)") stops being true the
#: moment the liner exists. BOSS_D_MM/2 + 2.0mm: clears the boss with a margin a
#: person applying foil tape by hand can actually hold to.
LINER_KEEPOUT_R_MM = BOSS_D_MM / 2 + 2.0

#: Interior cavity height, millimetres, measured up from the floor's top face.
#:
#: 30.0 until 2026-08-15, when the cell was chosen and this stopped being a placeholder.
#: 30.0 was sized -- never explicitly, but the arithmetic is exact -- for a cell lying ON
#: TOP of the board: 7.6 (board top) + 11.6 (D11, the tallest part) + ~10 (a pouch) = 29.2.
#: That arrangement is what stranded every top-actuated control 17-21mm below the lid, and
#: it was forced by the cavity being exactly the board's own 96 x 66 footprint, leaving a
#: cell nowhere else to go.
#:
#: Moving the cell into its own floor-level bay (BAY_* below) removes that constraint, and
#: the height is now set by the three things that actually live in the cavity:
#:
#:   protected 18650 lying on the floor   18.50  + 3.00 clearance
#:   D11, the tallest board component      19.20  (7.6 board top + 11.60) + 2.30
#:   J3's BNC, tip of the barrel           21.30  (7.6 + 13.70) -- 0.20 BELOW the lid
#:
#: 21.5 clears all three. The BNC is the binding one and it only just fits: at 21.5 its tip
#: sits 0.20mm under the lid's own underside. That is deliberate -- it must NOT be lifted
#: to clear the BNC, because a plug still cannot reach a barrel that ends flush with a lid
#: (see README.md, "What the BNC still needs"). Raising this constant does not fix that and
#: does cost battery and board clearance.
#:
#: The clamp pillar's whole buckling chain derives from this constant. Shortening it is the
#: SAFE direction (P_cr ~ 1/L^2) but every published figure changes -- all of them were
#: re-derived, not scaled; see README.md, "Task 12d."
INNER_H_MM = 21.5

# ---------------------------------------------------------------------------
# The battery bay (spec Sec.5, spec Sec.12 item 9)
# ---------------------------------------------------------------------------
# Spec Sec.5 asks for "one protected lithium cell, ~2000 mAh" and the board carries J1 to
# connect it, but no cell was ever chosen and spec Sec.12 item 9 ("exact enclosure
# dimensions, pending cell and board outline") stayed open because of it. Chosen
# 2026-08-15: a PROTECTED 18650, removable, charged off the device in any commodity
# multi-bay charger.
#
# Why this form factor and not a pouch, which is thinner and would have fitted more
# easily: it is Ruling 13's argument again. That ruling rejected the DIO5508 because a
# single-source part from a small manufacturer is the wrong bet for a design aiming at
# decade-scale reproducibility. "103450" is a size code, not a part number, and pouch
# vendors churn; 18650 is an industry-standard form factor with many manufacturers, a
# replacement path well past 2036, and chargers sold everywhere. The cell also becomes
# swappable between this and other lab instruments, which was the reason for choosing it.
#
# At 6-10mA this device runs 200+ hours on one cell (~6 weeks of sessions at the
# checkpoint's own ~320mAh/week), so swapping is NOT an ergonomic win here and was not
# claimed as one. The wins are a shared cell across projects and a standard that outlives
# any one vendor.

#: Protected-18650 envelope, millimetres. Deliberately the MAXIMUM across vendors, not a
#: nominal: a protected cell carries a PCB under its wrap and measures 68.9-70.0mm long
#: against a bare cell's 65.0, and vendors differ by more than a millimetre. Sized to the
#: worst case so the bay accepts any of them rather than one specific part -- which is the
#: entire point of choosing a standard form factor.
CELL_D_MM = 18.5
CELL_L_MM = 70.5

#: Clearance around the cell inside the bay, millimetres (per side).
CELL_CLEARANCE_MM = 0.5

#: Extra length in the bay beyond CELL_L_MM, millimetres, for a sprung contact to take up
#: the vendor-to-vendor length spread above. The contacts themselves are hardware
#: selection, not geometry this generator can source -- like BUSHING_D_MM, the space they
#: need is defined here and the part is not. UNSOURCED: confirm against a real contact
#: before printing a bay nobody can fit a spring into.
CELL_SPRING_ALLOWANCE_MM = 3.0

#: Bay interior, millimetres -- derived, never typed, so a different cell moves the shell.
BAY_W_MM = CELL_L_MM + CELL_SPRING_ALLOWANCE_MM      # along the board's X
BAY_D_MM = CELL_D_MM + 2 * CELL_CLEARANCE_MM         # into -Y, away from the board

#: Battery-hatch geometry, millimetres: how far the cover plate laps onto the shell's top
#: face all round, and how deep its locating lip drops into the bay opening.
HATCH_LAP_MM = 2.0
HATCH_LIP_MM = 2.0

# ---------------------------------------------------------------------------
# Lid panel penetrations
# ---------------------------------------------------------------------------
# Every one of these is a REACH problem, not a clearance problem: nothing collides with the
# lid, but with the cavity 21.5mm deep and the board's top face 7.6mm up, each part's
# working surface sits well below the lid's own underside. Measured heights (README.md,
# "Component heights"), as distance below the lid's UNDERSIDE at INNER_H_MM = 21.5:
#
#   J3  BNC barrel tip   0.20      RV1 trim screw      2.85      D11 LED tip     2.30
#   SW1 slide actuator   8.40      SW2 button cap      9.60      D7-D10 (1206) ~12.80
#
# Two devices handle that, and only two -- a boss does NOT help and was the first thing
# tried: extending material downward adds depth you have to reach THROUGH, it does not
# bring the surface closer.
#
#   DISH   a pocket in the lid's OUTER face, thinning it locally from WALL_MM to
#          LID_DISH_FLOOR_MM. Buys back (WALL_MM - LID_DISH_FLOOR_MM) of reach for free
#          and costs only local stiffness.
#   BORE   the opening itself, through whatever material the dish leaves.
#
# Diameters are bounded by REAL neighbours, surveyed against the live board rather than
# assumed (see README.md, "Sizing the lid openings"). The binding ones: RV1 (11.1mm tall)
# sits 9.6mm from J3's centre, and D11 (11.6mm) sits 8.3mm from SW1's.

#: Material left under a dish, millimetres. 1.0mm of Rigid 4000 over a ~20mm span is thin
#: but not structural -- the lid's stiffness job is carrying the clamp pillar, which is
#: nowhere near any of these.
LID_DISH_FLOOR_MM = 1.0

#: `(footprint lib id, instance count, bore diameter, dish diameter, what it is for)`,
#: millimetres. Positions come from `board_xy_all()` at build time, resolved by FOOTPRINT
#: identity, not by designator and not by value -- `board_xy_all()`'s own docstring carries
#: the full argument (TASK 8B: `D6`-`D10` stopped naming these parts the moment Phase 2
#: renumbered the whole `D` prefix upstream, and the value string itself changes in this
#: same regeneration -- `APTL3216SGC` on the committed board, `APT3216SGC` in the current
#: netlist -- so neither is a stable key for PRODUCTION geometry to hang off, only something
#: a test may `xfail(strict=True)` against). Nothing here is a coordinate.
LID_OPENINGS = (
    # J3: sized for a BNC coupling nut (~14.5mm OD) to pass, NOT for fingers -- fingers
    # would need ~Ø26 and the gain trim is 9.6mm away. See README.md: mating is MARGINAL and
    # is a first-article check, not a solved problem.
    ("Connector_Coaxial:BNC_TEConnectivity_1478204_Vertical", 1,
     16.0, 24.0, "BNC -- coupling-nut clearance"),
    # The power switch. A finger reaches a slide switch through this; it does not need a
    # full grip. NP-F power (2026-12-06, plan Task 2) changed the part -- C&K JS202011CQN
    # (rated 6 VDC) to E-Switch EG1218 (0.2 A @ 30 VDC) -- and this entry follows it only so
    # the table still resolves against the current netlist; the bore is the old switch's,
    # unchanged. Re-deriving it for the EG1218's 2.0 mm actuator and 2.5 mm travel is plan
    # Task 7's ("If SW1 changed part, update its lid opening").
    ("wl-shook:SW_Slide_SPDT_E-Switch_EG1218", 1,
     12.0, 16.0, "power switch -- finger access to the slide actuator"),
    ("Button_Switch_THT:SW_PUSH_6mm", 1,
     10.0, 14.0, "TEST button -- finger access"),
    # The gain trim Task 14's spin calibration turns. It falls INSIDE the BNC's own dish, so
    # its bore starts from that dish floor rather than the full lid face.
    ("Potentiometer_THT:Potentiometer_Bourns_3296W_Vertical", 1,
     4.0, 0.0, "gain trim -- screwdriver access at bring-up"),
    # The USB-CONNECTED indicator's opening (LED_THT:LED_D5.0mm) left with the indicator
    # itself at NP-F power (2026-12-06, plan Task 2): there is no USB port to warn about.
    # The 1206 SMD indicator LEDs share this one footprint and sit ~12.8mm below the lid.
    # THREE since NP-F power (2026-12-06, plan Task 2): they were the battery gauge x3 plus
    # the charge-status LED, which left with the charger. The rest of this note predates
    # that: a bare hole that deep is a bad indicator
    # either way. Ø3.0 is a press fit for a standard 3mm light pipe -- UNSOURCED, like the
    # cell contacts and the boss counterbores. The hole is defined; the pipe is not. ONE
    # entry with count=4, not four separate ones, because nothing about the FOOTPRINT
    # distinguishes gauge from status -- the lid could not make that distinction before this
    # task either (it read it off a designator that Phase 2 has since made unreliable), so
    # say it in the purpose string instead of silently losing it.
    ("LED_SMD:LED_1206_3216Metric", 3,
     3.0, 0.0, "battery gauge (x3) -- light pipe"),
)

#: Which side the bay is on is NOT free. +Y is the Experimenter face, and J2's recessed
#: USB-C port exits that wall -- growing the shell there would bury the port inside it.
#: The cell is 70.5mm long against the board's 66mm Y, so it cannot lie along Y either.
#: That leaves the cell lying along X in a bay on -Y, which is also the side furthest from
#: the sensor corner at (24, 18).

# ---------------------------------------------------------------------------
# The USB-C charge port (spec Sec.5.4)
# ---------------------------------------------------------------------------
# Sec.5.4 concedes a hazard it cannot interlock: plugging the cable in bonds ground
# through the VBUS return whether or not current flows, defeating the floating-supply
# premise, and Sec.5.3's charge-inhibit switch stops CHARGING but not that galvanic
# path. Its three stated mitigations are a recessed connector with a sealing plug, an
# unmissable USB-CONNECTED indicator, and a wl-works checklist line. The indicator is
# built (D11); the checklist is wl-works's; the recess and its plug are THIS, and were
# tracked in no plan task and no generator until 2026-08-15.
#
# So the pocket below is not styling. It is one third of the mitigation for the one
# hazard Sec.5.4 exists to concede is otherwise uncaught, which is also why the recess
# is cut into ADDED wall material rather than into the 3.0mm wall itself: a pocket deep
# enough to swallow a plug's grip does not fit in WALL_MM, and Sec.5.4's own build-status
# note calls this "a geometric requirement on wall thickness," not a finish detail.

#: Height of the USB-C receptacle's port centre above the board's top face, millimetres.
#: MEASURED off the stock footprint's own 3D model
#: (Connector_USB.3dshapes/USB_C_Receptacle_GCT_USB4125-xx-x_6P_TopMnt_Horizontal.step)
#: by sampling its front-face cross-section: the port cavity spans z=0.50..2.90 above the
#: board, so its centre is 1.70mm up. Only the port's POSITION is taken from that model --
#: its aperture WIDTH is not, because the model is a simplified representation and reads
#: 6.5mm across where a real USB-C receptacle is 8.34mm (see USB_C_PLUG_W_MM below).
USB_PORT_CENTRE_Z_MM = 1.70

#: USB Type-C plug shell, millimetres -- the cross-section that must pass through the
#: wall. STANDARD FIGURES, not sourced from any document in this repository: the Type-C
#: plug shell is 8.34 x 2.56mm. Flagged as unsourced deliberately, the same way the
#: ~6.5mm plug engagement depth is flagged in design-review row 14, because an opening
#: sized from a number nobody can check here is exactly how J2 got 14.95mm from the edge.
#: Confirm against a real plug at first article (Task 14).
USB_C_PLUG_W_MM = 8.34
USB_C_PLUG_H_MM = 2.56

#: Clearance added around the plug shell to get the through-aperture, millimetres --
#: covers Form 4B's own +-0.1mm plus real plug-to-plug variation and a little insertion
#: slop. Applied per side.
USB_APERTURE_CLEARANCE_MM = 0.6

#: The pocket that makes the connector RECESSED, millimetres. Sized to swallow the front
#: of a USB-C plug's overmoulded grip rather than merely clear it: a typical grip is
#: ~12.5 x 6.5mm in section, so the pocket is that plus clearance, and deep enough that
#: the grip sits inside the wall instead of proud of it. The sealing plug Sec.5.4 requires
#: is the part that fills THIS pocket; its material and retention are hardware selection,
#: not geometry this generator can source, so it is not modelled -- but the pocket it has
#: to fill is defined here rather than left to whoever cuts it later.
USB_RECESS_W_MM = 14.0
USB_RECESS_H_MM = 9.0
USB_RECESS_DEPTH_MM = 5.0

#: Wall left between the bottom of the recess pocket and the cavity, millimetres -- the
#: material the through-aperture is actually cut in. The plug's shell crosses it easily
#: (engagement is several millimetres), so this is a structural minimum, not a fit
#: dimension.
USB_APERTURE_WALL_MM = 1.5

#: How far the port's surround stands proud of the outer wall face, millimetres. DERIVED,
#: not chosen: the recess plus the aperture wall is how much material the pocket needs,
#: and WALL_MM is how much there already is. A pocket deep enough to swallow a plug's grip
#: simply does not fit in a 3.0mm wall -- so either the wall grows here or "recessed"
#: quietly becomes "flush", which is the failure Sec.5.4's own build-status note was
#: written to prevent. Kept as an expression rather than a literal so the three dimensions
#: it depends on cannot drift out from under it.
USB_BOSS_PROJ_MM = USB_RECESS_DEPTH_MM + USB_APERTURE_WALL_MM - WALL_MM

#: Material left around the pocket on the raised surround, millimetres (per side).
USB_BOSS_SURROUND_MM = 2.5

#: U5's own body half-width, millimetres -- the PACKAGE, not the 4.2mm-half-width
#: courtyard BOSS_D_MM's own comment cites above. Confirmed directly against the library
#: footprint (hardware/lib/wl-shook.pretty/ADXL354_LCC14.kicad_mod): its F.Fab/F.SilkS
#: body rectangle is exactly (-3,-3) to (3,3) in the footprint's own local frame -- an
#: exact match to the datasheet package drawing's 6.00mm SQ Typ body dimension
#: (hardware/part-selection.md Sec.2.2), not the datasheet's own looser front-page
#: rounding ("6 x 5.6 x 2.2mm").
U5_BODY_HALFWIDTH_MM = 3.0

#: U5's own body height, millimetres -- the E-14-1 package drawing's own Max column
#: (hardware/part-selection.md Sec.2.2: Max 2.25, Typ 2.05, Min 1.85mm), the conservative
#: figure to clear, not the Typ or the datasheet's own looser front-page rounding
#: ("2.2mm"). PILLAR_NECK_H_MM (below) is sized directly against this -- see that
#: constant's own comment, including TASK 12C FIX ROUND 2's note on why this needed to
#: become a named constant rather than stay folded into a bare literal.
U5_BODY_MAX_HEIGHT_MM = 2.25

#: Radial clearance the sensor-boss clamp pillar (below) keeps from both U5's body edge
#: and the boss's own outer edge, millimetres -- an SLA/assembly tolerance allowance
#: (Form 4B dimensional accuracy plus SMT placement accuracy for U5 itself), not a sourced
#: spec figure.
PILLAR_CLEARANCE_MM = 0.25

#: Formlabs Form 4B's own worst-case per-feature dimensional-accuracy figure, millimetres
#: -- used throughout this module as the worst-case print-tolerance envelope on a single
#: printed dimension (Task 12b fix round 1's own controller ruling introduced this "+-0.1mm"
#: figure in prose; TASK 12C FIX ROUND 2 is the first time it is used in more than one
#: place, hence named here rather than restated). NOT independently sourced against a
#: Formlabs document anywhere in this repository -- same status as the looser +-0.1-0.3mm
#: estimate it replaced -- carried as a worst-case-envelope input for margin checks, not a
#: citation.
FORM4B_PRINT_TOLERANCE_MM = 0.1

#: Sensor-boss clamp pillar's neck diameter, millimetres -- whatever is left of the
#: ~2.75mm annulus between U5's body and the boss edge once PILLAR_CLEARANCE_MM is taken
#: off both sides. This is the ONLY part of the pillar sized against that annulus -- see
#: PILLAR_FAT_D_MM below. TASK 12C: 2.25mm now (was 1.5mm), tracking BOSS_D_MM's own
#: growth -- this formula did not change, only the BOSS_D_MM it depends on did; see that
#: constant's own comment for why.
PILLAR_NECK_D_MM = (BOSS_D_MM / 2 - U5_BODY_HALFWIDTH_MM) - 2 * PILLAR_CLEARANCE_MM

#: Radius from ACC_XY_MM at which the clamp pillar's own axis sits, millimetres -- the
#: midpoint of the clear annulus.
PILLAR_CENTRE_R_MM = U5_BODY_HALFWIDTH_MM + PILLAR_CLEARANCE_MM + PILLAR_NECK_D_MM / 2

#: Sensor-boss clamp pillar's neck height, millimetres -- must clear U5's own package
#: height along the neck's ENTIRE span, since the neck's diameter is only that tight
#: because U5's body occupies that space. U5_BODY_MAX_HEIGHT_MM (above, the E-14-1
#: package drawing's own conservative Max column, hardware/part-selection.md Sec.2.2)
#: plus PILLAR_CLEARANCE_MM's own standard process margin -- the SAME clearance standard
#: this design applies everywhere else, not a one-off number. Above this height there is
#: no more U5 package to clear, so the pillar is free to flare out to PILLAR_FAT_D_MM for
#: the remainder of its span -- see build_lid().
#:
#: TASK 12C FIX ROUND 2: this constant's own VALUE is unchanged (2.25+0.25=2.5mm, same as
#: every prior round), but it stopped being what the BUILT solid actually delivered the
#: moment PILLAR_INTERFERENCE_MM became nonzero (Task 12b fix round 1): build_lid() folded
#: the interference entirely into fat_len, which pushed the fat/neck STEP itself down by
#: the same amount -- silently eating PILLAR_INTERFERENCE_MM's own length out of this
#: constant's 0.25mm process margin. At the 0.15mm interference this project settled on,
#: that left only 2.5-0.15=2.35mm of real step height above the board, i.e. only
#: 2.35-2.25=0.10mm of real clearance to U5's own Max height: thinner than
#: PILLAR_CLEARANCE_MM's own standard, and thinner than FORM4B_PRINT_TOLERANCE_MM itself
#: -- so roughly half of real printed units would have landed with the fat stage touching
#: or bearing on U5's ceramic package. The fat stage is 8.0mm diameter over a 6.0mm-square
#: package, so it overhangs U5 on every side; if it lands there, clamp load transfers
#: through the accelerometer instead of the board, defeating this pillar's entire reason
#: to exist -- and nothing previously bounded this axially (the neck-vs-U5/boss test below
#: only ever bounded the RADIAL clearance). Not a present collision -- re-confirmed by a
#: real Boolean intersection against a box standing in for U5's real footprint and Max
#: height, both at nominal and at FORM4B_PRINT_TOLERANCE_MM's own worst case (see
#: tests/test_enclosure.py::test_fat_neck_step_clears_u5s_real_package_height) -- but a
#: margin defect, not a rounding nicety.
#:
#: FIXED in build_lid(): the interference is now absorbed by lengthening the NECK, not the
#: fat stage (`neck_len = PILLAR_NECK_H_MM + PILLAR_INTERFERENCE_MM`; `fat_len = pillar_len
#: - neck_len`, which cancels PILLAR_INTERFERENCE_MM out of fat_len exactly -- see
#: build_lid()'s own comment). The step's height above the board is therefore THIS
#: constant's own value, always, regardless of whatever PILLAR_INTERFERENCE_MM is chosen --
#: restoring the true nominal clearance to exactly PILLAR_CLEARANCE_MM (0.25mm = 2.5-2.25,
#: by construction, not a coincidence) and FORM4B_PRINT_TOLERANCE_MM's own worst case to
#: 0.15mm (2.5-0.1-2.25) -- both real margin, not razor-thin. The pillar's total reach
#: (pillar_len) is UNCHANGED by this fix -- only which segment the interference's own
#: length is charged to -- so the produced lid's overall Z-height and board-contact tip
#: position are both unchanged; only the internal fat/neck SPLIT moved, and only toward the
#: neck. See PILLAR_INTERFERENCE_MM's own comment, "TASK 12C FIX ROUND 2," for the
#: buckling-capacity cost this incurs (a longer neck is a longer weak segment -- quantified
#: there, not assumed negligible) and the re-derived margins.
PILLAR_NECK_H_MM = U5_BODY_MAX_HEIGHT_MM + PILLAR_CLEARANCE_MM

#: Sensor-boss clamp pillar's diameter above the neck, millimetres. NOT constrained by
#: U5's courtyard at all (see PILLAR_NECK_H_MM's own comment) -- sized instead against the
#: real placed neighbours in hardware/shook/shook.kicad_pcb: the nearest of them on the -Y
#: side the pillar is offset toward (sensor_clamp_centre()) is C15, a THT box-film filter
#: capacitor, 11.375mm clear of ACC_XY_MM (re-verified this round against the real,
#: committed board, not carried over from a prior round's figure -- it moved from 11.0mm
#: because PILLAR_CENTRE_R_MM itself grew along with BOSS_D_MM, below).
#:
#: TASK 12C grew this from 3.0mm to 6.0mm alongside the boss/neck growth above: widening
#: this segment raises its bending stiffness fast (I_fat ~ D^4) while only mildly raising
#: the axial stiffness that converts a given interference into seating force (k_fat ~
#: D^2) -- a real net win (at the OLD, tighter 1.5mm neck this same trade saturated near
#: breakeven -- see enclosure/README.md's "Task 12c" section for why the neck, not the fat
#: stage, was always the binding constraint there).
#:
#: TASK 12C FIX ROUND 1 grew it again, 6.0mm to 8.0mm. An arbitrating review, re-deriving
#: the buckling problem from scratch, confirmed fat=8.0mm -- not 6.0mm -- is what this
#: task's own motivating "~3.2x/~2.4x" margin figures actually describe (Task 12c's own
#: 6.0mm derivation gave 2.44x/1.83x and flagged the gap rather than force a match, which
#: was the right call: forcing it would have hidden the fat_len basis error
#: PILLAR_INTERFERENCE_MM's own comment describes). 8.0mm (4.0mm radius) leaves 7.375mm
#: clear of C15 and 7.442mm clear of C16 at this pillar's own south position -- down from
#: 8.375mm/8.442mm at 6.0mm, but nowhere near either courtyard, and free margin on a
#: first-run SLA part is worth taking. Re-verified the same way the radial position
#: itself was (hardware/gen/kicad_pcb.py's footprint_courtyard() + place_point() against
#: the real board), and bounded going forward by
#: tests/test_enclosure.py::test_fat_stage_clears_the_real_neighbours_c15_and_c16, which
#: the neck-vs-U5/boss test above does NOT cover (it only ever checked the neck) and which
#: needed no code change to cover the new diameter (it reads PILLAR_FAT_D_MM directly).
PILLAR_FAT_D_MM = 8.0

#: Nominal axial interference the pillar is printed long by, millimetres -- PROVISIONAL,
#: pending first-article measurement (Task 12b fix round 1, controller ruling). At zero
#: interference the pillar's neck meets the board's own top face as a hard, non-compliant
#: bearing surface with no stored preload; real print and board tolerances put the
#: as-built gap in a band straddling zero, so roughly half of realistic builds would land
#: on the clearance side -- silently reopening a smaller version of the exact defect this
#: task exists to close, while every test and document reports it shut. Printing the
#: pillar this much longer than nominal (absorbed entirely by lengthening the NECK stage in
#: build_lid() -- see PILLAR_NECK_H_MM's own comment, "TASK 12C FIX ROUND 2," for why the
#: neck rather than the fat stage, and what went wrong when an earlier version of this
#: comment said the opposite) moves the whole tolerance band onto the interference side.
#:
#: TASK 12C: raised from 0.05mm to 0.15mm -- now squarely inside the controller ruling's
#: own original band (0.1-0.2mm), which the OLD (1.5mm neck, 3.0mm fat) geometry could not
#: safely reach (round 1 had to retreat below it). The grown neck (above) changes the
#: arithmetic enough to reopen that band with real margin. This value itself did NOT move
#: again at fix round 1 below -- only PILLAR_FAT_D_MM did -- so the reasoning for 0.15mm
#: specifically (why not 0.10 or 0.20) is unchanged; only the capacity it is checked
#: against was corrected, then improved further.
#:
#: TASK 12C FIX ROUND 1 found the numbers below (not the geometry) had a basis error: every
#: fat-stage figure Task 12c published was computed at fat_len=19.9mm -- the BARE-NOMINAL
#: pillar length before this constant is added -- while build_lid() has always actually
#: built fat_len=20.05mm (pillar_len - PILLAR_NECK_H_MM, with PILLAR_INTERFERENCE_MM folded
#: into pillar_len first: 30.0-6.0-1.6+0.15-2.5=20.05). An arbitrating review derived the
#: buckling problem from scratch (the same two independent methods below) and caught the
#: mismatch: at the correct fat_len=20.05mm, the published numbers do not reproduce. The
#: produced SOLID was never wrong (it was always built at 20.05mm, confirmed by the Z-slice
#: table in README.md); only the hand-derived numbers describing it were. The same review
#: also confirmed PILLAR_FAT_D_MM=8.0mm -- not the 6.0mm Task 12c first chose -- is what
#: this task's own motivating "~3.2x/~2.4x" figures actually describe (see
#: PILLAR_FAT_D_MM's own comment). Both fixed below; this constant is untouched.
#:
#:   I_neck=1.2581mm^4 (unchanged), I_fat=201.0619mm^4 (at the new 8.0mm; was 63.6173mm^4 at
#:   6.0mm). Buckling capacity of the stepped column, fat_len=20.05mm (the CORRECT basis): a
#:   real finite-element eigenvalue solve (Euler-Bernoulli beam-column elements, consistent
#:   geometric stiffness matrix, solving K.phi = lambda.Kg.phi) gives P_cr = 1728.58N,
#:   cross-checked against an independently-derived EXACT closed-form solution (direct
#:   solution of EI w'''' + P w'' = 0 in each segment, matched at the step) to 5+ sig figs
#:   (1728.5839N FE vs 1728.5844N exact). Both methods, re-run at fat=6.0mm with ONLY the
#:   fat_len basis corrected (20.05mm, not 19.9mm), give P_cr=1034.70N -- not the
#:   previously-published 1044.18N, which both methods reproduce exactly when deliberately
#:   run at the wrong 19.9mm basis, confirming that basis, not a methodology error, was the
#:   whole discrepancy. A Rayleigh quotient was deliberately NOT used as the reported
#:   figure, same reasoning as Task 12c: Task 12b fix round 1's own Rayleigh estimate for
#:   the OLD geometry read 78.04N against a true (FE) capacity of ~75.2N, 3.7% optimistic --
#:   exactly the kind of gap this task exists to close.
#:
#:   Axial stiffnesses (E=4000MPa, fat_len=20.05mm throughout): neck k=6361.7N/mm
#:   (unchanged), fat k=10,028.0N/mm (at 8.0mm; correct-basis 6.0mm value is 5640.8N/mm --
#:   previously published as 5683.3N/mm, the 19.9mm-basis answer), series
#:   k_pillar=3892.4N/mm; boss (11.5mm OD, 4.2mm bore, 6.0mm tall, unchanged by this fix)
#:   k_boss=60,009.7N/mm; series k_total (pillar+boss, the SEATING-force question -- a
#:   fixed relative displacement across two stacked springs, not the parallel combination
#:   the DYNAMIC-stiffness question below uses) = 3655.3N/mm.
#:
#:   F = k_total x delta:  0.05mm->182.8N (9.46x)  0.10mm->365.5N (4.73x)
#:                         0.15mm->548.3N (3.15x)  0.20mm->731.1N (2.36x)
#:                         0.25mm->913.8N (1.89x, this value + Form 4B's own +-0.1mm print
#:                         tolerance, worst case -- up from 1.45x at 6.0mm/correct-basis)
#:
#:   0.15mm still keeps real margin (3.15x nominal) at BOTH ends of that +-0.1mm tolerance
#:   band: worst-case-high (0.25mm) now clears capacity at 1.89x, and worst-case-low
#:   (0.05mm) leaves 9.46x margin rather than drifting back to the zero-interference defect
#:   the way a 0.10mm nominal would (0.10-0.10=0.00mm exactly). That two-sided safety, not
#:   just hitting the ruling's midpoint, remains why 0.15mm and not 0.10 or 0.20.
#:
#: RECONCILED at fix round 1: this task's own brief quoted "~3.2x margin at 0.15mm, ~2.4x
#: at 0.20mm." Task 12c's first pass (fat=6.0mm) could not reproduce this and flagged the
#: gap rather than force a match -- the right call, since forcing it would have hidden the
#: fat_len basis error above. Task 12c's own discrepancy note speculated the brief's
#: figures assumed "boss growth alone" (fat left at 3.0mm) -- TESTED and found FALSE: at
#: fat=3.0mm with the NEW 2.25mm neck, P_cr~=76.8N (barely above the OLD geometry, because
#: the unwidened fat stage becomes the new bottleneck), giving 0.45x/0.34x margin at
#: 0.15mm/0.20mm -- a clear failure, not "~3.2x/~2.4x." fat=8.0mm is what actually
#: reproduces the brief's figures (3.15x/2.36x) -- one step past the 3.0-6.0mm range Task
#: 12c searched. CORRECTED at fix round 2: this comment previously said the agreement was
#: "within ~2.4%" -- arithmetic error, not a re-derivation. The real gap, computed both
#: ways (against the quoted ~3.2x/~2.4x, and against the full-precision derived
#: 3.1526x/2.3645x, not the numbers as rounded for display) is ~1.5%; using the rounded
#: display figures (3.15x, 2.36x) as the numerator instead widens it slightly to
#: ~1.6-1.7%. Every interpretation lands well inside "~1.5-1.7%", nowhere near "~2.4%" --
#: the agreement was, and is, better than previously claimed.
#:
#: TASK 12C FIX ROUND 2: the margins immediately above (3.15x/2.36x/1.89x at
#: 0.15/0.20/0.25mm) described this task's OWN interference-allocation bug -- fat_len
#: carrying PILLAR_INTERFERENCE_MM, which is what silently ate into PILLAR_NECK_H_MM's own
#: U5-clearance margin (see that constant's own comment for the defect and
#: enclosure/README.md's "Task 12c fix round 2" section for the Boolean-verified fix).
#: Moving the interference to the neck instead makes the neck a longer weak segment, which
#: costs real buckling capacity -- quantified, not assumed small:
#:
#:   New split at nominal interference (0.15mm): fat_len=19.9mm (CONSTANT now, independent
#:   of PILLAR_INTERFERENCE_MM -- was 20.05mm, varying with it), neck_len=2.65mm (was
#:   2.5mm, fixed). I_fat, I_neck unchanged (cross-sections did not move, only lengths).
#:   P_cr: exact closed-form 1561.1831N, FE 1561.1831N (agree to 7 sig figs) -- DOWN from
#:   1728.5844N, a 9.68% capacity loss, entirely from re-lengthening the weak segment by
#:   0.15mm at the strong segment's expense.
#:
#:   Axial stiffnesses at the new split: neck k=6001.6N/mm (was 6361.7N/mm, now divided by
#:   2.65mm not 2.5mm), fat k=10,103.6N/mm (was 10,028.0N/mm, now divided by the constant
#:   19.9mm not a delta-dependent 20.05mm), series k_pillar=3765.1N/mm (was 3892.4N/mm);
#:   k_boss=60,009.7N/mm unchanged (the boss itself was not touched); series
#:   k_total=3542.8N/mm (was 3655.3N/mm).
#:
#:   F = k_total x delta, P_cr held at the design-nominal (0.15mm) value, same convention
#:   as the table above:  0.05mm->177.1N (8.81x)  0.10mm->354.3N (4.41x)
#:                         0.15mm->531.4N (2.94x)  0.20mm->708.6N (2.20x)
#:                         0.25mm->885.7N (1.76x, worst case -- down from 1.89x, but still
#:                         comfortably above the ~1.5x floor this margin was checked
#:                         against before accepting the fix)
#:
#: The clearance restored is worth more than the margin spent: the alternative (leaving
#: the bug in place) has ~half of real printed units bearing directly on U5's ceramic
#: package under full clamp preload, an undetected load path onto a precision MEMS part;
#: the buckling margin after the fix (1.76x worst case) is still real, verified two
#: independent ways, and nowhere near the failing designs this whole chain has already
#: rejected (0.54x, 0.45x/0.34x). Not a silent trade -- both numbers are here because the
#: brief for this fix asked for both, explicitly, rather than one absorbed into the other.
#:
#: Justified against two figures, one sourced in this repository, one not. Rigid 4000's
#: own E~4000 MPa (this project's own consistently-used figure, per PILLAR_NECK_H_MM's own
#: comment and README.md) gives the elastic "give" over this distance -- the resin's own
#: compliance under forced compression -- that is the mechanism turning a rigid
#: interference into stored, working preload rather than a crack or a lid that will not
#: seat. Form 4B's +-0.1mm print-tolerance figure used above (this task's own brief) is
#: NOT independently sourced against a Formlabs document anywhere in this repository
#: either (same status as the older +-0.1-0.3mm figure it replaces) -- carried forward as
#: context for the worst-case check, not as a citation.
#:
#: Still PROVISIONAL pending first-article measurement, same as round 1: confirm
#: contact/preload is actually achieved AND inspect the neck for any visible bow or set --
#: not just one.
PILLAR_INTERFERENCE_MM = 0.15

OUT = Path(__file__).parent / "out"

#: The committed board, read by usb_port_board_x() so J2's position is never retyped here.
BOARD_PATH = Path(__file__).parents[1] / "hardware/shook/shook.kicad_pcb"


def boss_centres() -> list[tuple[float, float]]:
    """Boss positions, straight from the board's bolt positions. Never a local copy.

    This is the entire coupling: wl_shook/geometry.py fixes BOLT_XY_MM[0] ==
    ACC_XY_MM once, tests/test_geometry.py checks it there, and every consumer
    -- this one included -- inherits the invariant by importing rather than
    retyping it. `tests/test_enclosure.py::test_boss_centres_track_the_board_
    bolts` asserts this function returns exactly `list(BOLT_XY_MM)`, not
    something merely equal-by-value today.
    """
    return list(BOLT_XY_MM)


def sensor_clamp_centre() -> tuple[float, float]:
    """Board (x, y) of the sensor-boss clamp pillar's own axis (build_lid()).

    Offset PILLAR_CENTRE_R_MM from ACC_XY_MM -- imported, never restated, the same
    discipline boss_centres() holds for BOLT_XY_MM -- toward -Y ("south" of the sensor).
    That direction is load-bearing, not arbitrary: every real neighbour floorplan.md
    places in the sensor corner was read back from hardware/shook/shook.kicad_pcb's own
    placed footprints (hardware/gen/kicad_pcb.py's footprint_courtyard() + place_point()),
    not reasoned from U5's own symmetric footprint alone. +Y lands 2.625mm from C15 (the
    worst of the four), +X lands 7.00mm from C16, and -X lands 7.00mm from C15 (tall THT
    box-film filter capacitors, no sourced standing height anywhere in this repository);
    -Y is the only axis-aligned direction with double-digit clearance (11.375mm, to C15).

    TASK 12C: these four figures were re-measured from the real board after
    PILLAR_CENTRE_R_MM grew from 4.0mm to 4.375mm (tracking BOSS_D_MM's own growth) --
    +Y tightened (3.00mm -> 2.625mm, reinforcing it as the worst direction, not just
    unchanged), -Y improved (11.00mm -> 11.375mm), +X/-X are unchanged (C16/C15 sit
    squarely in line with either candidate centre along the axis that does not move).
    The DIRECTION choice itself (south) was not revisited -- it was already correct and
    remains so, by a wider margin than before. See enclosure/README.md for the full
    neighbour survey, including the fat stage's own (larger) clearance to the same
    neighbours, which this function's own radius does not by itself bound -- see
    PILLAR_FAT_D_MM.
    """
    x, y = ACC_XY_MM
    return (x, y - PILLAR_CENTRE_R_MM)


def board_xy(ref: str) -> tuple[float, float]:
    """Any placed footprint's `(x, y)` in board millimetres, from the committed `.kicad_pcb`.

    Every panel feature in this generator USED TO BE positioned through this function, never
    from a coordinate typed here. That was not caution for its own sake -- this project has
    been bitten twice. `J3`'s coordinate sat in `enclosure/README.md` at its pre-swap position
    long enough to be quoted as an input to the panel work, and the 2026-08-15 re-pack that
    pulled `J2` to the board edge moved SEVEN of the parts this lid cuts openings for: `SW1`
    (5.25, 54.61) -> (37.53, 44.25), `SW2` -> (13.10, 44.80), and all four of `D6`-`D9`. A lid
    drawn from the old numbers would have cut its switch opening 32mm away from the switch.

    TASK 8B: no production code calls this anymore -- every panel feature is now positioned
    through `board_xy_all()`, keyed by footprint identity rather than a designator (see that
    function's own docstring for why a THIRD incident, worse than the two above, made a
    reference designator untenable as this generator's resolution key). Kept, and not
    deleted, as a by-REFERENCE probe for tests and one-off diagnostics -- callers for whom
    "which designator" is the actual question being asked, not something to route around.
    """
    text = BOARD_PATH.read_text()
    i = text.find(f'"{ref}"')
    assert i != -1, f"no {ref} in {BOARD_PATH} -- cannot place a panel feature for it"
    block = text[text.rfind("(footprint", 0, i):]
    m = re.search(r"\(at ([-\d.]+) ([-\d.]+)", block)
    assert m, f"{ref} in {BOARD_PATH} has no (at ...) -- PARSER failure, not an unplaced part"
    return float(m.group(1)), float(m.group(2))


def board_xy_all(footprint_id: str, expect: int) -> list[tuple[float, float]]:
    """Every placed instance of one footprint, as `(x, y)` in board millimetres.

    THE THIRD INCIDENT `board_xy()`'s own docstring did not yet know about when it called
    itself "bitten twice": `LID_OPENINGS` named `D6`-`D10`, and Phase 2 inserted parts
    upstream of the indicator LEDs and renumbered the whole `D` prefix. `board_xy()` only
    ever asserted that a reference *exists* -- `D6` always does -- not that it still names
    the same part, so nothing caught it. Checked against the regenerated netlist (this
    task's own report carries the full table): the `D6` Ø3.0 light-pipe bore would land on
    the `BAT54S-7-F` output clamp diode on the far side of the board; the `D10` Ø5.4 x 9.0
    bore, sized for a 5mm THT LED, would land on a flat 1206 SMD LED in the middle of the
    gauge bar; and the real USB-CONNECTED indicator would get no opening at all. Three wrong
    holes in a printed part. See `hardware/shook/floorplan.md`'s "same warning one level
    worse" note for the incident as it was actually found.

    THE KEY IS THE FOOTPRINT, DELIBERATELY NOT THE VALUE -- the obvious alternative, and the
    one `floorplan.md` used to recommend, is "resolve by value, the way `tests/
    test_placement.py` already does for this same group of LEDs." That fails here for a
    reason specific to this file: the VALUE is not stable across this very regeneration --
    the frozen board spells the gauge LED `APTL3216SGC`, the current netlist spells it
    `APT3216SGC` (Phase 2's BOM-closure correction, `gen_shook_indicators.py`'s own module
    docstring) -- so a value key that matches nothing on the committed board would take this
    whole production module down until Task 9 lands, which a `xfail(strict=True)` test can
    absorb and a function twenty other tests call cannot. The footprint has no such gap (the
    counts below are identical on both sides of the regeneration, which is what lets this
    land before Task 9 rather than after it breaks), and it is the stronger argument anyway:
    a lid bore's diameter is a function of the PACKAGE, not the part number. Re-sourcing to a
    different green 1206 LED changes the value and must not change the hole; moving 1206 to
    0805 changes the footprint and must.

    Verified instance counts, board vs. current netlist (both read directly, both identical):
    `Connector_Coaxial:BNC_TEConnectivity_1478204_Vertical` 1/1,
    `Button_Switch_THT:SW_CK_JS202011CQN_DPDT_Straight` 1/1, `Button_Switch_THT:SW_PUSH_6mm`
    1/1, `Potentiometer_THT:Potentiometer_Bourns_3296W_Vertical` 1/1, `LED_THT:LED_D5.0mm`
    1/1, `LED_SMD:LED_1206_3216Metric` 4/4,
    `Connector_USB:USB_C_Receptacle_GCT_USB4125-xx-x_6P_TopMnt_Horizontal` 1/1.

    PARSING follows `board_xy()`'s own shape -- a plain `str.find` for the block-opening
    marker and a regex for its first `(at ...)`, not the balanced-paren scanner
    `hardware/gen/kicad_pcb.py` uses for the same job elsewhere in this project. That is
    correct here because a footprint's own placement `(at ...)` always appears before any of
    its PADS' own `(at ...)` entries (confirmed against this board: `(layer ...)`, `(uuid
    ...)`, `(at ...)`, then `(descr ...)`/`(tags ...)`/`(property ...)`, and only much later
    the pads) -- so the first `(at ...)` after a `(footprint "<footprint_id>"` marker is
    always that instance's own placement, never a pad's.

    `expect` is asserted, not trusted: a future renumbering, or a sixth indicator inserted
    upstream, must fail loudly with the diagnosis in the message -- which designators were
    actually found -- rather than silently drill n-1 holes, the same failure mode `board_xy()`'s
    bare existence check let through here.
    """
    text = BOARD_PATH.read_text()
    marker = f'(footprint "{footprint_id}"'
    found: list[tuple[float, float, str]] = []
    i = 0
    while True:
        i = text.find(marker, i)
        if i == -1:
            break
        j = text.find("(footprint", i + 1)
        block = text[i:j if j != -1 else len(text)]
        m_at = re.search(r"\(at ([-\d.]+) ([-\d.]+)", block)
        assert m_at, (
            f"{footprint_id} instance in {BOARD_PATH} has no (at ...) -- PARSER failure, "
            f"not an unplaced part"
        )
        m_ref = re.search(r'\(property "Reference" "([^"]*)"', block)
        found.append((float(m_at.group(1)), float(m_at.group(2)), m_ref.group(1) if m_ref else "?"))
        i = j if j != -1 else len(text)
    assert len(found) == expect, (
        f"{footprint_id}: expected {expect} placed instance(s) in {BOARD_PATH}, found "
        f"{len(found)} ({', '.join(ref for _x, _y, ref in found) or 'none'})"
    )
    return sorted((x, y) for x, y, _ref in found)


def usb_port_board_x() -> float:
    """`J2`'s placed X in board millimetres, resolved through its own footprint id.

    Same defect class `board_xy_all()` exists to close, applied here too, for two lines'
    worth of fix: `J2` happens to be the correct designator for this footprint on both the
    committed board and the current netlist today (see `board_xy_all()`'s own verified-count
    list), but "happens to be correct today" is exactly the state `LID_OPENINGS` was in for
    `D6`-`D10` right up until Phase 2 renumbered the `D` prefix out from under it. This
    function's own docstring used to claim an invariant -- no panel feature is positioned
    from anything a renumbering can move -- that was never actually true of this function.
    It is now.

    Read, not typed, for the reason `boss_centres()` returns `BOLT_XY_MM` verbatim rather
    than restating it: a second copy of a coordinate the board owns is exactly how the two
    drift apart with nothing saying so. This is not hypothetical here. `J3`'s coordinate
    sat in `enclosure/README.md` at its PRE-swap position for long enough to be quoted as
    an input to this very task, and `J2` itself moved on 2026-08-15 when design-review row
    14 pulled it out to the board edge. Either would have silently aimed the port pocket
    at bare wall.

    `J2`'s footprint origin is the port's own centreline in X (its pads and shell are
    symmetric about it -- local X -4.47..+4.47), so no offset is applied.
    """
    [(x, _y)] = board_xy_all(
        "Connector_USB:USB_C_Receptacle_GCT_USB4125-xx-x_6P_TopMnt_Horizontal", 1
    )
    return x


def build_base():
    """Base shell: floor, walls, one boss + bushing bore per BOLT_XY_MM, and the
    recessed USB-C charge port of spec Sec.5.4.

    Open-topped -- the lid (build_lid()) closes over it rather than this
    function drawing a ceiling, so INNER_H_MM (the cavity) plus WALL_MM (the
    floor) equals the block's own full height.
    """
    w, h = BOARD_OUTLINE_MM
    ow, oh = w + 2 * WALL_MM, h + 2 * WALL_MM
    # Board-coordinate (0,0) is the board's own lower-left corner; the cavity
    # below is centred at this part's origin and sized exactly w x h, so it
    # holds the board flush with no additional offset. Converting a board
    # coordinate to this part's centred frame is just (x - w/2, y - h/2) --
    # written here as (x + WALL_MM - ow/2) because ow/2 == w/2 + WALL_MM, so
    # the two WALL_MM terms cancel. Left in this form (rather than simplified)
    # because it is how the derivation was checked: the wall thickness added
    # on one side of the board and removed again by centring the wider outer
    # box is the same WALL_MM, so it had better cancel exactly, not approximately.
    offsets = [(x + WALL_MM - ow / 2, y + WALL_MM - oh / 2) for x, y in boss_centres()]

    # The shell is no longer symmetric about the board: the battery bay hangs off -Y, so
    # the outer block is built from explicit extents rather than a centred Box. Everything
    # else in this function keeps the board-centred origin it already used.
    #
    # The bay is on -Y, and that is forced rather than chosen. +Y is the Experimenter face
    # and J2's recessed port exits that wall -- extending the shell there would bury the
    # port inside it. The cell is 70.5mm against the board's 66mm Y, so it cannot lie along
    # Y at all. -Y with the cell along X is the only arrangement that leaves the USB-C wall
    # exterior, and it puts the cell's mass furthest from the sensor corner at (24, 18).
    bay_y1 = -oh / 2                       # bay's top: the board cavity's own outer wall
    bay_y0 = bay_y1 - BAY_D_MM             # bay's floor-plan far side
    shell_y0 = bay_y0 - WALL_MM
    shell_y1 = oh / 2

    with BuildPart() as base:
        with Locations((0.0, (shell_y0 + shell_y1) / 2, 0.0)):
            Box(
                ow,
                shell_y1 - shell_y0,
                INNER_H_MM + WALL_MM,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
            )
        # Cavity starts at z=WALL_MM, not z=0 -- otherwise it cuts straight through
        # and the box has no floor for the bosses to stand on.
        with Locations((0.0, 0.0, WALL_MM)):
            Box(
                w,
                h,
                INNER_H_MM,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )
        # The battery bay, separated from the board cavity by a full WALL_MM divider so a
        # loose cell cannot reach the electronics.
        with Locations((0.0, (bay_y0 + bay_y1) / 2, WALL_MM)):
            Box(
                BAY_W_MM,
                BAY_D_MM,
                INNER_H_MM,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )
        with Locations(*[(x, y, WALL_MM) for x, y in offsets]):
            Cylinder(
                BOSS_D_MM / 2,
                BOSS_H_MM,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
            )
        with Locations(*[(x, y, 0.0) for x, y in offsets]):
            Cylinder(
                BUSHING_D_MM / 2,
                WALL_MM + BOSS_H_MM,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )

        # --- The USB-C charge port (spec Sec.5.4) -----------------------------------
        # Three features in order: a raised surround (there is not enough wall to recess
        # into), the recess pocket itself, and the through-aperture the plug's shell
        # crosses. See the USB_* constants above for what each is sized against.
        #
        # J2's X is READ FROM THE BOARD, never typed here. This generator already carried
        # a stale J3 coordinate for a while with nothing noticing, and J2's own position
        # moved on 2026-08-15 (design-review row 14) -- a local copy would have silently
        # aimed this pocket at where the connector used to be.
        port_x = usb_port_board_x() - w / 2
        port_z = WALL_MM + BOSS_H_MM + BOARD_THICKNESS_MM + USB_PORT_CENTRE_Z_MM
        wall_outer_y = oh / 2

        # Raised surround, standing USB_BOSS_PROJ_MM proud of the +Y wall.
        with Locations((port_x, wall_outer_y, port_z)):
            Box(
                USB_RECESS_W_MM + 2 * USB_BOSS_SURROUND_MM,
                USB_BOSS_PROJ_MM,
                USB_RECESS_H_MM + 2 * USB_BOSS_SURROUND_MM,
                align=(Align.CENTER, Align.MIN, Align.CENTER),
            )
        # The recess pocket, cut inward from the surround's own outer face. This is what
        # makes the connector "recessed" and what Sec.5.4's sealing plug fills.
        with Locations((port_x, wall_outer_y + USB_BOSS_PROJ_MM, port_z)):
            Box(
                USB_RECESS_W_MM,
                USB_RECESS_DEPTH_MM,
                USB_RECESS_H_MM,
                align=(Align.CENTER, Align.MAX, Align.CENTER),
                mode=Mode.SUBTRACT,
            )
        # The through-aperture: from the pocket floor into the cavity, sized to the plug's
        # SHELL rather than the pocket, so the pocket has a floor for a plug to seat
        # against instead of being a flush hole of pocket size straight through.
        with Locations((port_x, wall_outer_y - WALL_MM, port_z)):
            Box(
                USB_C_PLUG_W_MM + 2 * USB_APERTURE_CLEARANCE_MM,
                USB_APERTURE_WALL_MM + 0.2,  # +0.2 so the cut breaks cleanly into the cavity
                USB_C_PLUG_H_MM + 2 * USB_APERTURE_CLEARANCE_MM,
                align=(Align.CENTER, Align.MIN, Align.CENTER),
                mode=Mode.SUBTRACT,
            )
    return base.part


def build_battery_hatch():
    """Cover plate for the battery bay -- a THIRD printed part, on purpose.

    The bay is covered separately from the main lid so swapping a cell does not expose the
    electronics, and so a cell can be changed without disturbing the sensor clamp pillar,
    which is a preloaded structural member that has to be re-seated every time the lid comes
    off (see PILLAR_INTERFERENCE_MM). Making the battery share the lid would mean paying
    that seating force -- hundreds of newtons -- for a routine cell change.

    A locating lip drops into the bay opening and locates the plate; the plate itself laps
    onto the shell's own top face all round. **Retention is NOT modelled**: screws, a printed
    latch or a captive-screw pocket are all reasonable and all need a fastener nobody has
    selected, the same reason the boss counterbores are still uncut. The geometry a retention
    feature has to attach to is here; the feature is not.
    """
    lip_clear = 0.2  # per side, so the lip locates rather than jams at print tolerance
    with BuildPart() as hatch:
        Box(
            BAY_W_MM + 2 * HATCH_LAP_MM,
            BAY_D_MM + 2 * HATCH_LAP_MM,
            WALL_MM,
            align=(Align.CENTER, Align.CENTER, Align.MIN),
        )
        with Locations((0.0, 0.0, 0.0)):
            Box(
                BAY_W_MM - 2 * lip_clear,
                BAY_D_MM - 2 * lip_clear,
                HATCH_LIP_MM,
                align=(Align.CENTER, Align.CENTER, Align.MAX),
            )
    return hatch.part


def build_lid():
    """Lid blank, matching the base's outer footprint, plus a two-stage clamp pillar
    over the sensor boss.

    Deliberately minimal otherwise: no panel cutouts for the BNC, USB-C, switch, TEST
    button or indicators. Their board-side coordinates exist only inside the
    committed, unrouted hardware/shook/shook.kicad_pcb (J3 at (73.95, 7.5)
    board mm, vertical mount; J2 at (33.02, 47.65), horizontal top mount; SW1
    at (5.25, 54.61)) -- not in wl_shook/geometry.py, so this generator has no
    shared, tested source for them and does not invent one. See README.md,
    "Not yet in this generator," before treating the lid as finished.

    THE CLAMP PILLAR closes the one load-path gap Task 12 found and left open: without
    it the PCB only RESTS on the sensor boss's shoulder, free to separate under
    vibration -- see the module docstring's own "THE SENSOR-BOSS CLAMP PILLAR"
    paragraph and enclosure/README.md for the full mechanical argument, the
    real-neighbour survey behind sensor_clamp_centre()'s -Y offset, and the
    bending/buckling numbers behind this NECK/FAT two-stage shape. Built as two
    coaxial cylinders sharing one flat annular step at the height U5's own package
    ends: PILLAR_FAT_D_MM diameter from the lid's own underside (this part's local
    z=0) down to that step, then PILLAR_NECK_D_MM the rest of the way to the board's
    own top face (z=-pillar_len, computed from INNER_H_MM, BOSS_H_MM and
    BOARD_THICKNESS_MM -- not a separate literal, so it cannot silently drift from
    the geometry that actually determines it), PLUS PILLAR_INTERFERENCE_MM: the pillar
    is printed that much longer than the bare nominal gap, on purpose (Task 12b fix
    round 1, controller ruling) -- see PILLAR_INTERFERENCE_MM's own comment above for
    why zero designed interference is not safe at real print tolerances, and why this
    figure specifically. TASK 12C FIX ROUND 2: the extra length is absorbed entirely by
    the NECK stage (neck_len below), not the fat stage -- charging it to the fat stage
    (an earlier version of this generator did exactly that) moves the fat/neck step
    itself closer to the board by the same amount, silently eating into the U5-package
    clearance PILLAR_NECK_H_MM's own comment budgets; charging it to the neck instead
    cancels PILLAR_INTERFERENCE_MM out of fat_len exactly, so the step's height above the
    board -- and so the clearance to U5's real package -- is always PILLAR_NECK_H_MM,
    independent of whatever interference is chosen. Only the pillar's own TIP moves.
    """
    w, h = BOARD_OUTLINE_MM
    ow, oh = w + 2 * WALL_MM, h + 2 * WALL_MM
    with BuildPart() as lid:
        Box(ow, oh, WALL_MM, align=(Align.CENTER, Align.CENTER, Align.MIN))

        # Same board -> part-local conversion build_base() uses for boss_centres()
        # (see that function's own comment): (x - w/2, y - h/2), written as
        # (x + WALL_MM - ow/2) because ow/2 == w/2 + WALL_MM, so the two WALL_MM
        # terms cancel.
        cx, cy = sensor_clamp_centre()
        lx, ly = cx + WALL_MM - ow / 2, cy + WALL_MM - oh / 2

        # Lid underside (z=0 here) down to the board's own TOP face -- BOSS_H_MM
        # alone only reaches the board's BOTTOM face; BOARD_THICKNESS_MM is what
        # gets from there to the top the pillar actually has to touch. Then
        # PILLAR_INTERFERENCE_MM on top of that nominal gap, on purpose: printed
        # this much longer than the bare nominal distance so the pillar meets the
        # board under a real, non-zero stored preload rather than a hard contact
        # that real print/board tolerances could just as easily open into a gap
        # -- see PILLAR_INTERFERENCE_MM's own comment for the full justification
        # and why this specific figure.
        #
        # TASK 12C FIX ROUND 2: absorbed by the NECK, not the fat stage -- neck_len
        # grows by PILLAR_INTERFERENCE_MM instead of fat_len (the opposite of every
        # prior round). Charging it to the fat stage moved the fat/neck STEP itself
        # closer to the board by the same amount, silently eating PILLAR_NECK_H_MM's
        # own U5-clearance margin -- see that constant's own comment for the defect
        # this caused and the fix. Charging it to the neck instead cancels
        # PILLAR_INTERFERENCE_MM out of fat_len exactly:
        #   fat_len = pillar_len - neck_len
        #           = (nominal_gap + PILLAR_INTERFERENCE_MM) - (PILLAR_NECK_H_MM + PILLAR_INTERFERENCE_MM)
        #           = nominal_gap - PILLAR_NECK_H_MM   -- independent of PILLAR_INTERFERENCE_MM
        # so the step's height above the board is always PILLAR_NECK_H_MM. Only the
        # pillar's own TIP (neck_len's far end) moves with the interference.
        pillar_len = INNER_H_MM - BOSS_H_MM - BOARD_THICKNESS_MM + PILLAR_INTERFERENCE_MM
        neck_len = PILLAR_NECK_H_MM + PILLAR_INTERFERENCE_MM
        fat_len = pillar_len - neck_len

        with Locations((lx, ly, 0.0)):
            Cylinder(
                PILLAR_FAT_D_MM / 2,
                fat_len,
                align=(Align.CENTER, Align.CENTER, Align.MAX),
            )
        with Locations((lx, ly, -fat_len)):
            Cylinder(
                PILLAR_NECK_D_MM / 2,
                neck_len,
                align=(Align.CENTER, Align.CENTER, Align.MAX),
            )

        # --- Panel penetrations ------------------------------------------------------
        # Dish first, then bore, so a bore inside another feature's dish (the gain trim's
        # sits inside the BNC's) is cut through whatever material is actually left rather
        # than through a nominal WALL_MM this function assumed -- true per INSTANCE too, not
        # just per entry: LID_OPENINGS is iterated in table order and, within an entry,
        # board_xy_all()'s own sorted order, so the BNC's dish is fully cut (both loops of
        # its own single instance) before the gain trim's entry is reached at all, exactly
        # as before this task, and a multi-instance entry (the four gauge/status LEDs) still
        # gets its own dish-then-bore per instance rather than every dish across every
        # instance first. Positions come from board_xy_all() -- the committed board,
        # resolved by FOOTPRINT rather than by designator (TASK 8B: D6-D10 do not name the
        # same parts once Task 9 regenerates the board; the footprint does -- see
        # board_xy_all()'s own docstring and hardware/shook/floorplan.md's "same warning one
        # level worse" note) -- never from a coordinate typed here; the 2026-08-15 re-pack
        # moved SW1 by 32mm and a lid drawn from the old numbers would have missed it.
        for footprint_id, count, bore_d, dish_d, _purpose in LID_OPENINGS:
            for bx, by in board_xy_all(footprint_id, count):
                px, py = bx - w / 2, by - h / 2
                if dish_d > 0.0:
                    # A pocket in the OUTER face (this part's local +Z), thinning the lid
                    # locally so the part below is that much less far down.
                    with Locations((px, py, WALL_MM)):
                        Cylinder(
                            dish_d / 2,
                            WALL_MM - LID_DISH_FLOOR_MM,
                            align=(Align.CENTER, Align.CENTER, Align.MAX),
                            mode=Mode.SUBTRACT,
                        )
                with Locations((px, py, -1.0)):
                    Cylinder(
                        bore_d / 2,
                        WALL_MM + 2.0,
                        align=(Align.CENTER, Align.CENTER, Align.MIN),
                        mode=Mode.SUBTRACT,
                    )
    return lid.part


def main() -> None:
    OUT.mkdir(exist_ok=True)
    for name, part in (("shook-base", build_base()), ("shook-lid", build_lid()),
                       ("shook-battery-hatch", build_battery_hatch())):
        export_step(part, str(OUT / f"{name}.step"))
        export_stl(part, str(OUT / f"{name}.stl"))
        # Read the produced solid back rather than trusting the export call
        # exited 0 -- this project's own recurring lesson (see module
        # docstring and enclosure/README.md) is that a command can look right
        # and silently produce the wrong artifact.
        bb = part.bounding_box()
        print(
            f"wrote {name}.step and {name}.stl "
            f"(bbox {bb.size.X:.2f} x {bb.size.Y:.2f} x {bb.size.Z:.2f} mm, "
            f"volume {part.volume:.1f} mm^3)"
        )


if __name__ == "__main__":
    main()
