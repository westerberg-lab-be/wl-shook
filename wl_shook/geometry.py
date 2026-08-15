"""Coordinates the board and the enclosure must agree on.

Single source of truth. The enclosure's captive-bolt boss has to land under the
accelerometer -- that is what keeps the mechanical load path short and stiff despite a
4 GPa resin shell instead of a 70 GPa die-cast one (spec Sec.7.2): chair -> bolt ->
bushing -> a few mm of resin in compression -> PCB -> sensor. Short and stiff regardless
of what the rest of the shell does -- but only as long as the boss and the sensor share
the same (X, Y). Two scripts each holding their own copy of that coordinate is exactly
how they drift apart without either one noticing; importing this module instead of
retyping the numbers is what Task 10's PCB generator (hardware/gen/gen_shook_pcb.py) and
Task 12's enclosure generator both do.

tests/test_geometry.py is this module's own contract test -- in particular
`test_a_bolt_lands_directly_under_the_accelerometer` asserts `ACC_XY_MM in BOLT_XY_MM`.
If that test ever goes red, the rigid-coupling argument in
docs/superpowers/specs/2026-08-13-wl-shook-design.md Sec.7.2 no longer holds for whatever
board/enclosure pair was just generated, and nothing else -- no ERC, no DRC, no visual
render -- would say so on its own. Fix the coordinate that moved, not the test.
"""

#: Board outline, millimetres, origin at the lower-left corner.
BOARD_OUTLINE_MM = (96.0, 66.0)

#: ADXL354 package centre, millimetres, in board coordinates.
ACC_XY_MM = (24.0, 18.0)

#: Captive-bolt centres, millimetres, in board coordinates. The first MUST coincide
#: with ACC_XY_MM -- see the module docstring above.
BOLT_XY_MM = ((24.0, 18.0), (24.0, 52.0), (78.0, 18.0), (78.0, 52.0))

#: Internal wall thickness of the printed shell, millimetres.
WALL_MM = 3.0

#: Board thickness, millimetres -- hardware/shook/shook.kicad_pcb's own
#: `(general (thickness 1.6))`, cross-checked against that committed file (not trusted as
#: a bare literal) by tests/test_enclosure.py::test_board_thickness_matches_the_real_pcb.
#: Lives here, not as a local literal in enclosure/gen_enclosure.py, for the same reason
#: every other constant in this module does: it is a physical property of the real board
#: that a second generator (today, the enclosure's clamp pillar, which needs it to find
#: the board's own TOP face) must not hold its own copy of. See this module's own
#: docstring above.
BOARD_THICKNESS_MM = 1.6
