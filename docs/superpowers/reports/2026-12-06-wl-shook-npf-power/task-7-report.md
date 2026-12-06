# Task 7 report: the wl-shook enclosure for the NP-F power design

**Status: DONE.** Everything the brief asked for is built. Two decisions deviate from the
brief, each with its reasoning:

1. The plate is on a wing of the base's +X wall, not on the lid. So `PLATE_HOLES` are given
   as (y, z) on that face, not in lid coordinates.
2. `INNER_H_MM` stays 21.5, with a relief pocket over the four bank cells, instead of the
   brief's formula value of 23.3.

I also found and fixed one defect outside the brief: the enclosure was a mirror image of the
board in Y. It is fixed in a separate commit.

## Commits (branch `phase3-4layer-board`)

| SHA | Subject |
|---|---|
| `a1b2b27` | feat(enclosure): NP-F plate replaces the 18650 bay, hatch and USB port |
| `36b94cf` | fix(enclosure): un-mirror the enclosure in Y -- bosses now meet the board's holes |

## Removed

The names are deleted, not just left unused. `test_the_18650_bay_hatch_and_usb_port_are_gone`
checks for every one of them.

- **The 18650 bay.** This takes out the `BAY_*` and `CELL_*` constants and the shell's −Y
  growth.
- **The battery hatch.** This takes out `HATCH_*` and `build_battery_hatch()`. `main()` now
  writes only the base and the lid, and I deleted the stale `out/shook-battery-hatch.*` files.
- **The recessed USB-C port.** This takes out `USB_*`, `usb_port_board_x()` and the raised
  surround.
- **The USB-CONNECTED indicator's opening** (`LED_THT:LED_D5.0mm`).
- **The fourth gauge light-pipe bore.** The stale "ONE entry with count=4" comment beside
  count 3 is fixed.

## Added

All of this is in `enclosure/gen_enclosure.py`.

**Frame and placement helpers**
- `board_to_part()` is now the single map from board to enclosure coordinates. Every feature
  goes through it.
- `_place_point()` is a copy of KiCad's own rotation transform. A test holds it equal to
  `hardware/gen/kicad_pcb.place_point`.
- `board_placements()` returns each part's (x, y, rotation). `board_xy_all()` now wraps it.
- `lid_opening_features()` returns where each lid opening's feature sits on the board.

**Lid openings**
- `LidOpening` is a NamedTuple with `feature_xy`, `bore_l`, `bore_w`, `dish_d` and `purpose`.
- `LID_OPENINGS` uses it. Every opening is now centred on the feature it serves.
- Slot cuts are made by `_obround()`.

**Heights and the bank relief**
- `PART_HEIGHTS_MM` gives a sourced height for each of the 32 footprint types on the board.
- `LID_CLEARANCE_MM` = 0.20.
- `BANK_CELL_*` and `BANK_RELIEF_*` define the relief pocket in the lid over the bank cells.

**NP-F plate**
- Constants: `PLATE_FACE = "+X"`, `PLATE_W_MM` = 89, `PLATE_L_MM` = 96, `PLATE_T_MM` = 16.
- `PLATE_ENVELOPE_MM` = 96, `PLATE_HOLE_PITCH_MM` = (66, 69), `PLATE_LEAD_L_MM` = 215.
- `PLATE_HOLES` = [(±34.5, 31.5), (±34.5, 97.5)], as (y, z) on the +X face.
- `PACK_ENVELOPE_MAX_MM` = (70.8, 39.3, 60.0).
- `PLATE_WING_T_MM` = 4. Also the screw, washer and gap constants.
- `build_npf_plate_mount()` builds the wing, and `npf_keepout()` builds the keep-clear volume.

**Cable entry**
- `PACK_CONN_FOOTPRINT` plus the JST PH and PHR-2 dimensions.
- `PACK_APERTURE_*`, and `CABLE_ENTRY_D_MM` = 6.5.
- Tie, saddle and skin constants (`TIE_*`, `PACK_SADDLE_*`).
- `pack_entry_board_xy()` and `pack_saddle_frame()`.

**Base and lid**
- `build_base()` now has the J1 aperture, the saddle with its tie tunnel, and the wing.
- `build_lid()` now has openings centred on their features, the SW1 slot and the bank relief.

**Outputs.** Rebuilt in `enclosure/out/`, which is gitignored. Run with
`PYTHONPATH=. python3 enclosure/gen_enclosure.py`.

| Part | Bounding box | Volume |
|---|---|---|
| Base | 106.00 × 96.00 × 112.50 mm | 87515.2 mm³ |
| Lid | 102.00 × 72.00 × 17.05 mm | 20305.8 mm³ |

Each STEP file reads back as one valid solid.

## Plate face: the decision and the reasoning

The lid top, which spec §7 named "the expected candidate", is impossible:

- The plate is 89 × 96 mm and the lid is 102 × 72 mm. A plate on the lid covers every lid
  opening: J2 (the BNC, formerly J3), SW1, SW2, RV1 and the gauge.
- A pack pushed onto a lid-mounted plate pushes on the lid that carries the clamp-pillar
  preload.

The underside is the chair face, so the plate goes on a wing, a 4 mm flange of the base rising
beside a wall. The wall was chosen by the distance from its outer face to the nearest opening:

| Wall | Nearest opening | Problem |
|---|---|---|
| **+X (chosen)** | RV1's screw, 9.8 mm | None. RV1 is trimmed only at bring-up, with a screwdriver from above. Nothing else is within 40 mm. |
| −X | SW1 knob, 9.3 mm from the inner wall | The knob slides along X, toward this wall. The LEDs are 5.3 mm in. |
| Board y = 0 edge | BNC axis, 11.5 mm | The BNC is mated every session. |
| Board y = 66 edge | LEDs, 1.6 mm from the inner wall | The plate would block the line of sight. This is also J1's wall. |

How the +X wing meets the brief's other requirements:

- **No preload on the lid.** The wing stands 0.2 mm (2 × Form 4B tolerance) off the seated
  lid. Pack insertion therefore loads the base, never the lid.
- **Nuts reachable with the lid on.** The lowest hole row is at z 31.5: lid top 27.5 + washer
  radius 3.5 + 0.5. So changing the plate never re-seats the pillar.
- **Clear of the chair face.** The plate plus the largest-pack keep-clear volume spans x 55–131
  and z 16.5–112.5. Its lowest point is 16.5 mm above the chair face. The repository knows only
  that the chair bolts to the underside, so "clear of the chair hardware" can only mean
  "nothing reaches z = 0".

Sources for the plate and pack:

- **Plate.** The Adafruit 2089 page, read 2026-12-06, gives an 89 × 96 × 16 mm outline, four
  Ø4 holes on 66 × 69, a 215 mm lead and 28 g. There is no drawing and no statement of which
  dimension runs which way.
- **Conservative plate envelope.** I used a 96 × 96 square, assuming the hole pattern is
  centred. This is labelled as an assumption in the code.
- **Hole orientation.** The 66 × 69 pattern fits in four rotations, so the plate mounts
  whichever way its 66 runs.
- **Pack envelope.** The values are the maximum per axis of two sources:
  - Ansmann via Thomann: 70.8 × 38.4 × 60 mm, 290 g.
  - Nitecore: 70.7 × 39.3 × 59.7 mm, 320 g.
- **Sony.** Sony's pages returned HTTP 403, so Sony is not used as a source.
- **Standard values, not read from documents in this task.** M3 clearance hole Ø3.4 (ISO 273)
  and M3 washer OD 7.0 (ISO 7089).

**Owner open item (spec §2).** Up to 348 g (pack + plate) hangs off one side of a resin box
bolted to the primate chair. The only number given is a static one: 0.64 MPa per g vertical
and 0.53 MPa per g lateral at the wing root. I did not design the chair coupling.

## Cable entry (strain relief)

The entry is forced by J1, a JST S2B-PH-K-S side-entry header at rotation 0. Its pads are at
board y 58.75, and the board edge is at y 66. The JST ePH catalogue gives the mated length as
"(9.6)" from the pad row, so the mated PHR-2 housing ends 2.35 mm past the board edge, inside
the wall.

**Aperture.** It runs through the wall, centred at board x 42.45. It is 5.9 + 2 × 0.3 = 6.5 mm
wide (`CABLE_ENTRY_D_MM`) and 4.8 + 0.3 mm high, measured from the board's top face.

**Saddle.** Outside the wall there is a saddle 5.9 mm deep:
- a 6.5 mm channel, flush with the aperture floor;
- 2 mm cheeks either side;
- a tie tunnel across it, sized for a HellermannTyton T18R (2.5 × 1.1 mm, 80 N; data sheet
  read) with 0.2 mm clearance;
- 1.5 mm skins above and below the tunnel.

`pack_entry_board_xy()` asserts J1's rotation and its overhang past the board edge, so a
regeneration that moves J1 stops the build.

**Lead length.** The lead routes square around the wing edge: 184.6 mm outside, plus 15.8 mm
inside, is 200.3 mm against the 215 mm lead. That leaves 14.7 mm. This is a necessary check
only, and the real fit is a first-article check.

## INNER_H derivation (every candidate, with its source)

The board top sits 7.6 mm above the floor (BOSS_H 6.0 + board 1.6).

| Candidate | Height above board | Top | Source |
|---|---|---|---|
| C2–C5 DGH105Q2R7 (8×14 mm, radial, standing on 3.5 mm-pitch leads) | **15.50** | 23.10 | CDE DGH catalogue L 14 + α 1.5 = L1 (`npf_budget.PARTS["bank_cell"]`). Lead length below the board does not enter. The stock model's 8.0 mm is wrong and is overridden. |
| J2 BNC (formerly J3) | 13.70 | **21.30** | TE C-1478204 Rev C (18.2 − 4.5). No KiCad model exists. |
| C28/C32/C36/C43 WIMA MKS 2, 2.2 µF, 13 mm film | 13.00 | 20.60 | WIMA MKS 2 General Data, 63 VDC row (W 7.2 × H 13 × L 7.2). The stock 9.0 mm is wrong. |
| RV1 3296W | 11.05 | 18.65 | KiCad 10.0.5 stock model, bounding box |
| 0.47 µF film (C18–C25) | 9.00 | 16.60 | stock model |
| JP1/JP2 headers | 8.54 | 16.14 | stock model |
| SW1 EG1218 | 7.40 | 15.00 | E-Switch P040040 Rev C: 5.40 body + 2.00 actuator |
| R5 PNP300 | 5.10 | 12.70 | YAGEO PNP spec, φD 4.6 ± 0.5, lying flat |
| J1 JST PH | 4.80 | 12.40 | JST ePH "(4.8)" |
| All other parts | ≤ 4.3 | — | stock models / package drawings (`PART_HEIGHTS_MM`) |

There were two options:

- **(a) The brief's formula.** 7.6 + 15.5 + 0.2 = **23.3**. This puts the BNC barrel tip 2.0 mm
  below the lid's underside, which is 3.0 mm below its dish floor instead of 1.2 mm. The BNC is
  already the marginal mating problem, and Task 12d's README forbids raising this constant at
  the BNC's expense.
- **(b) Built.** `INNER_H_MM` stays **21.50** = 7.6 + 13.70 (BNC) + `LID_CLEARANCE_MM` 0.20.
  The bank cells get a lid relief pocket instead:
  - a slot around the four cans, radius 4.25 + 0.5;
  - depth `BANK_RELIEF_DEPTH_MM` = 7.6 + 15.5 + 0.2 − 21.5 = **1.8 mm**;
  - 1.2 mm of lid left over the pocket, which is ≥ `LID_DISH_FLOOR_MM` 1.0.

Two tests hold this:

- `test_inner_height_is_set_by_the_tallest_remaining_part` checks the arithmetic.
- `test_every_part_clears_the_seated_lid` checks the produced solid for every placed footprint.

Spec §7 predicted "J3 likely becomes the only bound". That holds for the flat lid.

## Clamp-pillar chain, re-derived (old → new)

INNER_H did not change, so the pillar geometry did not change:

| Quantity | Value (unchanged) |
|---|---|
| pillar_len | 14.05 mm |
| neck_len | 2.65 mm |
| fat_len | 11.40 mm |
| P_cr | **1667.8781 N** |

P_cr is confirmed two ways that agree to 7 significant figures: the closed-form
`cos(k1L1)cos(k2L2) = (k1/k2)sin(k1L1)sin(k2L2)`, and a 400-element Euler-Bernoulli finite-element
solve. I used E = 4000 MPa. The solver first reproduced Task 12d's own figures: 1667.8781 N,
k_boss 60009.7 N/mm, 1.60×.

One input has changed since Task 12d: the bushing bore went from 4.2 to 3.30 mm (sourced
2026-09-12).

| Quantity | Task 12d (bore 4.2) | Now (bore 3.30) |
|---|---|---|
| k_neck / k_fat / k_pillar | 6001.6 / 17637.0 / 4477.9 | unchanged |
| k_boss | 60009.7 | **63543.9** |
| k_total | 4166.9 | **4183.1** N/mm |
| F, margin at 0.05 mm | 208.3 N, 8.01× | 209.2 N, 7.97× |
| F, margin at 0.10 mm | 416.7 N, 4.00× | 418.3 N, 3.99× |
| F, margin at 0.15 mm (chosen) | 625.0 N, 2.67× | **627.5 N, 2.66×** |
| F, margin at 0.20 mm | 833.4 N, 2.00× | 836.6 N, 1.99× |
| F, margin at 0.25 mm (worst case) | 1041.7 N, 1.60× | **1045.8 N, 1.59×** |

The README had claimed the smaller bore made the margins "conservative rather than current".
That was backwards: a stiffer boss means more force for the same interference. The README is
corrected.

For comparison, option (a) at 23.3 would have given: fat_len 13.20, P_cr 1649.0632 N,
k_total 4032.1 N/mm, 604.8 N at 2.73× (0.15 mm) and 1008.0 N at 1.64× (0.25 mm).

The fat-stage neighbours on the regenerated board: the nearest courtyard other than U5 and H1
is R50 at 10.00 mm from the pillar axis, so the clearance is 6.0 mm. The C15/C16 figures in the
code comments describe the Phase 3 board and are annotated as such.

## Lid openings

**A pre-existing defect: every opening was centred on its footprint origin.** For three parts
that origin is pad 1, not the feature:

| Part | Offset from its feature |
|---|---|
| SW2 bore | 3.94 mm off its plunger (Ø10 bore, so the plunger was half under the lid) |
| RV1 | 1.49 mm off its screw |
| SW1 | 2.50 mm off its knob |

The fix: each opening now carries its feature offset, and each offset is verified against the
footprint's own F.Fab drawing.

**SW1 (EG1218, E-Switch P040040 Rev C, read 2026-12-06).** The drawing gives a 2.00 × 2.00 mm
actuator and 2.5 mm of travel (note 7). The new opening is an obround slot along the travel,
10.1 × 5.6 mm, centred on the body:

- **Length.** 2.0 + 2.5 + the slot width.
- **Width.** Bounded by the gauge light-pipe bores, 5.33 mm away, with a web of
  ≥ 1.0 mm: 2 × (5.33 − 1.5 − 1.0) = 5.66 maximum. 5.6 was used.
- **No dish.**

The old Ø12 bore overlapped D8's light-pipe bore. The knob is now 9.5 mm below the outer face,
so the switch is operated with a tool or a fingernail.

## Fate of the six `xfail(strict=True, reason="Task 7: enclosure rework")` tests

| Test | Fate |
|---|---|
| `test_a_usb_c_plug_can_actually_reach_the_receptacle` | Retired. The port no longer exists. |
| `test_the_usb_c_opening_is_recessed_not_a_flush_hole` | Retired. The port no longer exists. |
| `test_the_battery_bay_accepts_a_worst_case_protected_18650` | Retired. The bay no longer exists. |
| `test_the_battery_hatch_closes_the_bay_and_seats_on_the_shell` | Retired. The hatch no longer exists. |
| `test_base_encloses_the_board_with_wall_clearance` | Replaced by `test_shell_returns_to_the_board_footprint_in_y`, which passes. |
| `test_lid_openings_clear_the_tall_parts_next_to_them` | Re-pointed and passing. It now checks three things: a bore-to-bore web ≥ 1.0 mm, no bore over another opening's courtyard, and no dish reaching another opening's bore. |

The helpers `_j2_board_xy` and `_seated_hatch` were removed with the retired tests. One more
test was re-pointed though it was never an xfail: `test_fat_stage_clears_the_real_neighbours_c15_and_c16`
is now `test_fat_stage_clears_every_real_neighbour`, and it checks every courtyard.

No xfail markers remain anywhere in `tests/`.

## TDD evidence

### RED (feature)

After writing the tests and before implementing:

```
$ python3 -m pytest -q tests/test_enclosure.py
FAILED ...::test_the_18650_bay_hatch_and_usb_port_are_gone
FAILED ...::test_shell_returns_to_the_board_footprint_in_y
FAILED ...::test_part_heights_cover_every_footprint_on_the_board
FAILED ...::test_inner_height_is_set_by_the_tallest_remaining_part
FAILED ...::test_every_part_clears_the_seated_lid
FAILED ...::test_npf_plate_mount_does_not_cover_any_lid_opening
FAILED ...::test_npf_plate_is_not_on_the_chair_mounting_face
FAILED ...::test_the_pack_envelope_is_the_largest_published_np_f970
FAILED ...::test_the_plate_holes_are_on_the_published_pattern_and_reachable
FAILED ...::test_pack_insertion_loads_the_base_not_the_lid
FAILED ...::test_cable_entry_has_strain_relief
FAILED ...::test_the_plate_lead_reaches_the_cable_entry
FAILED ...::test_every_lid_opening_is_cut_through_at_its_own_part
FAILED ...::test_lid_openings_sit_over_the_part_feature_they_serve
FAILED ...::test_board_to_part_handles_footprint_rotation_like_kicad
FAILED ...::test_lid_openings_clear_the_tall_parts_next_to_them
FAILED ...::test_lid_openings_resolve_correctly_against_the_current_netlist
17 failed, 14 passed in 6.14s
```

The failure reasons were:

- ImportError for each name not yet implemented: `PACK_SADDLE_L_MM`, `board_to_part`,
  `_place_point`, `PLATE_FACE`, `PART_HEIGHTS_MM`, `PACK_ENVELOPE_MAX_MM`, `CABLE_ENTRY_D_MM`,
  `build_npf_plate_mount`, `BANK_CELL_*` and others.
- `AttributeError: 'tuple' object has no attribute 'footprint_id'`, because `LidOpening` did
  not exist yet.
- `AssertionError: removed features still defined: ['BAY_D_MM', ..., 'build_battery_hatch', 'usb_port_board_x']`.

### GREEN (feature)

```
$ python3 -m pytest -q tests/test_enclosure.py
31 passed in 7.46s
$ python3 -m pytest -q
211 passed in 15.82s
```

Getting there took two fixes to the tests themselves, not to the design:

- `Shape.intersect` returns a ShapeList, so the lid-clearance test now intersects the whole lid,
  clipped to z ≥ 0.
- The wing-gap probe height was moved to the base top.

### Mutation checks

Each new test was confirmed to fail when its design rule is broken:

| Mutation | Tests that failed |
|---|---|
| `BANK_RELIEF_DEPTH_MM = 1.0` | inner-height, every-part-clears |
| `LID_SIDE_GAP_MM = 0` | pack-insertion |
| `PLATE_NUT_CLEARANCE_MM = -4` | plate-holes |
| `PACK_SADDLE_SKIN_MM = 0` | cable-entry |

### RED (mirror fix)

```
FAILED ...::test_board_to_part_keeps_the_board_right_way_up    (Obtained 18.0, Expected -18.0)
FAILED ...::test_bosses_land_on_the_holes_in_kicads_own_3d_board
    AssertionError: boss for board (24.0, 18.0) lands on solid board in KiCad's own 3-D export
2 failed, 211 passed in 16.37s
```

### GREEN (mirror fix)

```
$ python3 -m pytest -q
213 passed in 16.56s   (no xfail, no skip)
```

## Files changed

| File | Change |
|---|---|
| `enclosure/gen_enclosure.py` | All of the above |
| `tests/test_enclosure.py` | 4 tests retired; 17 new, replaced or re-pointed |
| `enclosure/README.md` | See the list below |
| `wl_shook/geometry.py` | Comment only: the board frame is y-down, not "origin at lower-left" |

README changes:

- A current-state note in the intro.
- Task 12d recast as history, with banners on the bay, the lid-openings and the
  component-heights sections.
- The bushing-margin claim corrected.
- USB, hatch, cell-contact and sealing-plug items marked obsolete.
- A new "NP-F power" section covering what was removed, the plate face and its reasoning, the
  cable entry, the INNER_H derivation, the re-derived pillar chain, the lid openings, the F970
  mass as an owner item, and the concerns.

`wl.yaml` is unchanged. No dependency, deployment or lifecycle change.

## Concerns

1. **The BNC coupling nut versus C28/C32 needs a board ruling.** These 13 mm film caps stand
   6.7 mm and 7.1 mm from J2's axis, measured to their courtyards. A coupling nut of about
   14.5 mm OD (unsourced) has a 7.25 mm radius, so it will probably hit them when it descends
   to mate. This is a placement issue and I did not touch the board.
2. **The Y-mirror existed from Task 12 until commit `36b94cf`.** Any earlier STL that was
   printed or reviewed is mirrored. `hardware/shook/floorplan.md` still says "origin at the
   lower-left corner". I left it for the board owner.
   - The Task 12b/12c prose calls the pillar offset "south". In KiCad that is toward board
     y = 0, which is now the part's +Y.
3. **The plate outline is an assumption.** It is a 96 × 96 centred envelope because no drawing
   exists. The lead-length margin is thin (14.7 mm), and the lead's jacket diameter is not
   published. All three are first-article checks.
4. **The F970 mass (348 g) on a resin wing is the owner's open item.** I gave a static stress
   only.
5. **SW1 now needs a tool or fingernail.** Its knob is 9.5 mm below the lid surface. A printed
   slider cap would fix this, but its retention is unspecified.
6. **The base is 112.5 mm tall with an overhanging wing and saddle.** It needs supports. The
   Form 4B build volume (20.0 × 12.5 × 21.0 cm) comes from a search summary; the Formlabs page
   itself did not render the figure.
7. **The generator must be run with `PYTHONPATH=.` or after `pip install -e .`.** It imports
   `wl_shook`. This is a pre-existing issue and is noted in the README.
8. **A minor discrepancy, with no effect on the enclosure.** The repo's EG1218 3D model gives
   the actuator width as 1.00 mm (`EG1218_ACT_W`); drawing P040040 shows 2.00 mm. The
   enclosure uses the drawing.

---

# Fix round 1: the plate's nuts trapped the lid

Commit **`f0f834e`**: fix(enclosure): capture the plate's nuts in the wing so the lid lifts off.

## The finding

This was the Important finding from review. The lower plate nuts sat on the wing's inner face,
with washers 0.5 mm above the lid top. Together with the screw tails they stood over the lid's
+X rim. The lid could not slide or tilt out, because of the pillar and the 0.2 mm gap. So every
lid removal would have needed the plate's lower nuts removed first.

## What changed (`enclosure/gen_enclosure.py`)

### Nothing on the wing's inner face

- Each M3 nut is captive in a slot inside the wing's thickness. Nut size: ISO 4032, 5.5 across
  flats × 2.4 high (standard values, not read from a document in this task).
- The slot is 5.9 wide and 2.6 deep, which is the nut plus 2 × Form 4B tolerance.
- The nut slides in from the wing's own ±Y edge with its flats facing up and down, so it cannot
  turn. The slot extends e/2 + 0.2 past the hole centre so the nut can sit centred on the hole.
- The screw enters from the plate side and ends in a **blind** Ø3.4 bore.

### The wing is thicker

Through the wing, outside to inside (`PLATE_WING_T_MM` is now derived from these):

| Layer | Thickness (mm) |
|---|---|
| clamped outer web | 2.0 |
| nut slot | 2.6 |
| room for the screw's tail | 2.0 |
| resin floor | 1.0 |
| lid gap | 0.2 |
| **total** (was 4.0) | **7.8** |

The 2 mm tail allowance makes the screw-length window 2.2 mm wide. That covers the 2 mm step in
standard M3 screw lengths above 6 mm (ISO 4762 / ISO 7380, a standard value).

### Screw-length rule

Length under the head = the plate's thickness at its hole (unpublished, so measure it) +
4.4 to 6.6 mm. That is `PLATE_SCREW_GRIP_MIN_MM` to `PLATE_SCREW_GRIP_MAX_MM`. A longer screw
bottoms in the blind bore.

### Hole height

The lowest hole row moved from z 31.5 to **30.95**: lid top + slot half-height + 0.5. The lid no
longer bounds this height. It is kept just above the lid plane so the pack's keep-clear volume
stays about 16 mm off the chair face.

### Other changes

- `PLATE_WASHER_OD_MM` is removed.
- `plate_fastener_hardware()` is new. It builds the nuts and the screws at their maximum
  allowed length, for the tests.

### Knock-on numbers (all wing-related tests re-run)

| Quantity | Before | After |
|---|---|---|
| Base bounding box | 106 × 96 × 112.5 mm | **109.8 × 96 × 111.95 mm** |
| Keep-clear volume | — | x 58.8–134.8, z 15.95–111.95 |
| Lead length | — | **203.6 of 215 mm** (11.4 mm margin) |
| Wing-root static stress, vertical | 0.64 MPa per g | 0.18 MPa per g |
| Wing-root static stress, normal to the wing | 0.53 MPa per g | 0.14 MPa per g |

## Tests (`tests/test_enclosure.py`)

**New: `test_the_lid_lifts_off_with_the_plate_bolted_on`.**
- It sweeps the seated lid's full plan footprint (±51 × ±36) upward from the base top to
  z = 1000.
- It requires that column to miss all 8 pieces of hardware: 4 nuts and 4 screws at maximum
  length.
- It also requires each piece to fit the wing without overlapping it.

**Changed:**
- `test_the_plate_holes_are_on_the_published_pattern_and_reachable` is now
  `test_the_plate_holes_are_on_the_published_pattern_and_blind`. It checks the bore is open to
  the end of its tail, the resin floor is present, and the nut slot is open from the hole to the
  wing's edge.

**Mutation check:** setting `PLATE_INNER_FLOOR_MM = -1.5` makes the longest allowed screw come
out of the inner face. Both tests above fail.

## Commands and output

```
$ python3 -m pytest -q tests/test_enclosure.py
34 passed in 5.85s
$ python3 -m pytest -q
214 passed in 10.72s
$ PYTHONPATH=. python3 enclosure/gen_enclosure.py
wrote shook-base.step and shook-base.stl (bbox 109.80 x 96.00 x 111.95 mm, volume 127111.2 mm^3)
wrote shook-lid.step and shook-lid.stl (bbox 102.00 x 72.00 x 17.05 mm, volume 20305.8 mm^3)
```

## README

- The plate section has the captive-nut stack, the screw-length rule and the tests.
- New **service order**:
  - The lid lifts straight off with the plate and pack still on.
  - The plate comes off with the lid on, from the plate side.
  - Neither job disturbs the other.
- The keep-clear, base-size, lead-length and stress figures are updated.

## New concerns

- The plate's own thickness at its mounting holes is unpublished, so the screw length can
  only be chosen at first article.
- An unthreaded nut can fall out of its side slot when the plate is off. A dab of
  thread-locker or a light press fit would stop that. Neither is specified.
