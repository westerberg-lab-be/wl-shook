### Task 8: Contract, documents and the manifest

**Files:**
- Modify: `docs/interface-note.md`, `docs/superpowers/specs/2026-08-13-wl-shook-design.md`, `docs/CHECKPOINT.md`, `README.md`, `hardware/README.md`, `hardware/shook/design-review.md`, `docs/wl-sync-bnc-warning.md` (if it mentions USB)

- [ ] **Step 1: Amend the contract** in `docs/interface-note.md`: a table row "Swap marker — 0.125 V ± 25 mV while no pack is seated and for 2 s (1.5–3.0 s) after one is"; a paragraph in "What the pedestal is for" (0 V dead, 0.125 V alive and swapping, ≥ 0.250 V live); replace the `wl-shook USB … DISCONNECTED` checklist item and its section with the swap rule ("swap between trials while one gauge bar remains; swaps appear in the record at 0.125 V"); state that real-time detection is a request to `wl-sync`, not a change made here. Remove every claim about USB, charging, or the charger interlock.

- [ ] **Step 2: Supersession notes** at the head of the original spec's §5 and the two §6 rows, pointing to the NP-F spec; the original text stays. Add to that spec's §8 acceptance test the first-built-unit bench steps (NP-F spec §8.6): a timed 15 s swap from a pack at the GAUGE1 threshold with the BNC recorded (rails, marker level and hold, return to rest), and the OFF-state pack current with the switch OFF.

- [ ] **Step 3: `design-review.md`:** add rows for the entry protection, the ideal diode, the holdover budget, the OFF drain, and the marker, each citing `npf_budget`/`results.md` and marked derived or simulated; retire the USB/charger rows with a dated note. §7 sign-off untouched.

- [ ] **Step 4: Sweep for stale claims.** `grep -rn -i "usb\|18650\|bq21040\|lm2660\|doubler\|charg" README.md docs hardware/README.md hardware/shook/*.md enclosure/README.md` — every hit is either history (dated, past tense) or fixed.

- [ ] **Step 5: `docs/CHECKPOINT.md`:** state table (nets, parts, DRC, tests), the NP-F decisions and the open items: the pack mass on the chair (owner), the `wl-sync` real-time request, recording NP-F in `wl-juicer`, retiring the `wl-works` USB checklist line, and Phase 3 Task 11 (fab outputs) now unblocked.

- [ ] **Step 6: Manifest.** No dependency or deployment changed; confirm:
  `pip install git+https://github.com/jakewesterberg/wl-manifest.git && wl-check` → passes. If `status:` in `wl.yaml` describes the power design, update it.

- [ ] **Step 7: Final run.** `python3 -m pytest -q` → all pass; ERC 0; DRC 0 unconnected.

- [ ] **Step 8: Commit** — `docs: NP-F power -- contract amendment, supersession notes, review rows`.

---

## Done when

- Spec §8 items 1–5 hold: ERC 0; filled-board DRC 0 unconnected; headroom, holdover and OFF-drain budgets closed in `npf_budget` and green in `tests/test_npf_budget.py`; `tests/test_spice.py` green and `results.md` labelled simulated; the full suite green.
- Spec §8 item 6 is written into the original spec's §8 acceptance test as bench steps for the first built unit (Task 8, Step 2).
- No USB, charger or doubler part, net or claim remains outside dated history.

## What this plan deliberately does not do

- Change `wl-sync`, `wl-juicer` or `wl-works`. Their follow-ups are recorded in `CHECKPOINT.md`.
- Generate fab outputs. That is Phase 3 Task 11, now unblocked by this work.
- Design the chair coupling for the added pack mass (owner, later).
- Read the NP-F InfoLithium terminal.
