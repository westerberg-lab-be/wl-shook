### Task 6: Regenerate, route and fill the board

**Files:**
- Regenerate: `hardware/shook/shook.kicad_pcb`, `hardware/shook/routing.md`
- Modify: `hardware/shook/floorplan.md`, any committed-board test whose fixed expectations change, `tests/test_placement.py`

- [ ] **Step 1: Run the pipeline** (recipe above: place → route → fill → fill).

- [ ] **Step 2: DRC on the filled board.** `kicad-cli pcb drc --severity-all --format json -o /tmp/drc.json hardware/shook/shook.kicad_pcb`. Expected: **0 unconnected**; no new non-cosmetic finding categories versus `routing.md`'s accepted list. If nets fail to route, treat it as placement first (the RMSIN_Y lesson, `docs/lessons-for-future-projects.md` §12): cluster the parts that share the failing net before touching the router.

- [ ] **Step 3: Add the board-level test:** `test_holdover_bank_and_entry_chain_are_on_the_committed_board` in `tests/test_placement.py` — every ref the netlist puts on `PACK_RAW`/`PACK_F`/`VHOLD` is placed on the board, inside its courtyard rules (the existing helpers do this per part).

- [ ] **Step 4: Run the full suite.** `python3 -m pytest -q` → **all pass**, no `-m` filter. Fix committed-board expectations that encoded the old design (counts, the J2 edge, the doubler) by re-deriving them from the board, not by loosening them.

- [ ] **Step 5: Regenerate twice and compare.** Two full pipeline runs produce byte-identical boards (`cmp`). Expected: identical.

- [ ] **Step 6: Update `floorplan.md`** (power region contents; doubler corner gone) and `routing.md`'s narrative.

- [ ] **Step 7: Commit** — `feat(board): regenerate on the NP-F power design -- N/N nets, 0 unconnected`.

---

