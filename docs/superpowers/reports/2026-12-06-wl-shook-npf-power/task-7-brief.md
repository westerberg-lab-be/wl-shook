### Task 7: The enclosure

**Files:**
- Modify: `enclosure/gen_enclosure.py`, `enclosure/README.md`, `tests/test_enclosure.py`

**Interfaces:**
- Consumes: `npf_budget.PARTS["npf_plate"]` (its outline and hole pattern from its drawing), the bank cell height, `PARTS["sw1"]`'s body if it changed, the committed board.
- Produces: `build_npf_plate_mount()`; constants `PLATE_W_MM`, `PLATE_L_MM`, `PLATE_HOLES` (list of `(x, y)` in lid coordinates), `PACK_ENVELOPE_MAX_MM = (L, W, H)` for the NP-F970, `CABLE_ENTRY_D_MM`.

- [ ] **Step 1: Retire** `test_a_usb_c_plug_can_actually_reach_the_receptacle`, `test_the_usb_c_opening_is_recessed_not_a_flush_hole`, `test_the_battery_bay_accepts_a_worst_case_protected_18650`, `test_the_battery_hatch_closes_the_bay_and_seats_on_the_shell`, `_j2_board_xy`, `_seated_hatch`.

- [ ] **Step 2: Write the failing tests:**

```python
def test_shell_returns_to_the_board_footprint_in_y():   # no bay: shell Y = board Y + 2 * (wall + clearance)
def test_inner_height_is_set_by_the_tallest_remaining_part():  # INNER_H_MM == max(J3 barrel, bank cell, SW1) + the existing clearance rule
def test_npf_plate_mount_does_not_cover_any_lid_opening():     # the plate outline and the NP-F970 envelope miss every opening
def test_npf_plate_is_not_on_the_chair_mounting_face(): ...
def test_cable_entry_has_strain_relief(): ...                  # the entry passes through a boss/saddle, not a bare hole
```

- [ ] **Step 3: Run to see them fail.**

- [ ] **Step 4: Implement.** Delete `BAY_*`, `CELL_*`, `HATCH_*`, `build_battery_hatch()`, the USB-C port and the USB-CONNECTED LED opening. Re-derive `INNER_H_MM` and every quantity derived from it (the clamp-pillar chain), as Task 12d did — re-derived, not scaled. Add the plate mount on the face chosen within the spec §7 constraints (the lid top is the expected candidate; if the plate's screws pass through the lid, they must not load the clamp pillar). If `SW1` changed part, update its lid opening.

- [ ] **Step 5: Run.** `python3 -m pytest -q` → all pass. Rebuild the STL/STEP outputs the README names.

- [ ] **Step 6: Rewrite `enclosure/README.md`'s Task 12d section** as history and add an "NP-F" section: what was removed, where the plate sits and why, the new `INNER_H_MM` derivation, the plate's mass with an F970 as an open item for the owner (spec §2 non-goals).

- [ ] **Step 7: Commit** — `feat(enclosure): NP-F plate replaces the 18650 bay, hatch and USB port`.

---

