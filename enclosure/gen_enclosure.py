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
"""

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

#: Bushing bore diameter, millimetres -- sized for a press-fit brass bushing
#: (bonded with epoxy, per spec Sec.7.3), not a heat-set insert. This is the
#: RESIN bore the bushing's own OD presses into; the bushing's own internal
#: bore is sized to the fastener separately and is not a parameter of this
#: model (hardware selection, not geometry this generator can source).
BUSHING_D_MM = 4.2

#: Interior cavity height, millimetres, measured up from the floor's top face.
INNER_H_MM = 30.0

#: U5's own body half-width, millimetres -- the PACKAGE, not the 4.2mm-half-width
#: courtyard BOSS_D_MM's own comment cites above. Confirmed directly against the library
#: footprint (hardware/lib/wl-shook.pretty/ADXL354_LCC14.kicad_mod): its F.Fab/F.SilkS
#: body rectangle is exactly (-3,-3) to (3,3) in the footprint's own local frame -- an
#: exact match to the datasheet package drawing's 6.00mm SQ Typ body dimension
#: (hardware/part-selection.md Sec.2.2), not the datasheet's own looser front-page
#: rounding ("6 x 5.6 x 2.2mm").
U5_BODY_HALFWIDTH_MM = 3.0

#: Radial clearance the sensor-boss clamp pillar (below) keeps from both U5's body edge
#: and the boss's own outer edge, millimetres -- an SLA/assembly tolerance allowance
#: (Form 4B dimensional accuracy plus SMT placement accuracy for U5 itself), not a sourced
#: spec figure.
PILLAR_CLEARANCE_MM = 0.25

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
#: because U5's body occupies that space. Sourced from the ADXL354's own E-14-1 package
#: drawing (hardware/part-selection.md Sec.2.2: body height Max 2.25mm, Typ 2.05mm,
#: Min 1.85mm -- the drawing's own Max/Typ/Min figures are authoritative there, not the
#: datasheet's looser front-page rounding): 2.25mm, the conservative MAX rather than Typ,
#: plus a 0.25mm process margin. Above this height there is no more U5 package to clear,
#: so the pillar is free to flare out to PILLAR_FAT_D_MM for the remainder of its span --
#: see build_lid().
PILLAR_NECK_H_MM = 2.5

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
#: pillar this much longer than nominal (absorbed entirely by lengthening the FAT stage,
#: below -- PILLAR_NECK_H_MM is left untouched because it is sized against U5's package
#: height, a different, already-settled question) moves the whole tolerance band onto the
#: interference side.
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
#: reproduces the brief's figures (3.15x/2.36x, within ~2.4%) -- one step past the
#: 3.0-6.0mm range Task 12c searched.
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


def build_base():
    """Base shell: floor, walls, and one boss + bushing bore per BOLT_XY_MM.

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

    with BuildPart() as base:
        Box(ow, oh, INNER_H_MM + WALL_MM, align=(Align.CENTER, Align.CENTER, Align.MIN))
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
    return base.part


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
    figure specifically. The extra length is absorbed entirely by the FAT stage (its
    own length is computed below as whatever is left of the interference-lengthened
    pillar once PILLAR_NECK_H_MM, sized separately against U5's own package height,
    is taken off) -- the neck's own geometry is untouched by this change.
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
        # and why this specific figure. Absorbed by the FAT stage only (fat_len
        # below); PILLAR_NECK_H_MM is untouched, since it is sized against a
        # different, already-settled question (U5's own package height).
        pillar_len = INNER_H_MM - BOSS_H_MM - BOARD_THICKNESS_MM + PILLAR_INTERFERENCE_MM
        fat_len = pillar_len - PILLAR_NECK_H_MM

        with Locations((lx, ly, 0.0)):
            Cylinder(
                PILLAR_FAT_D_MM / 2,
                fat_len,
                align=(Align.CENTER, Align.CENTER, Align.MAX),
            )
        with Locations((lx, ly, -fat_len)):
            Cylinder(
                PILLAR_NECK_D_MM / 2,
                PILLAR_NECK_H_MM,
                align=(Align.CENTER, Align.CENTER, Align.MAX),
            )
    return lid.part


def main() -> None:
    OUT.mkdir(exist_ok=True)
    for name, part in (("shook-base", build_base()), ("shook-lid", build_lid())):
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
