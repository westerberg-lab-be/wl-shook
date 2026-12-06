# Final-review fix wave — report (2026-12-06)

Branch `phase3-4layer-board`, from 53b313d. Commits (not pushed):

- `394b89f` test(budget): pin the knock-out hold edge and the worst-case swap cue
- `61299a7` docs: final-review fixes -- ported packs, SW1-OFF contacts, plate retention, GATE closed

No board, schematic, symbol, footprint or enclosure geometry/output was regenerated or edited.
`hardware/shook/shook.kicad_pro` was not touched by the test run (git status clean before commit).
No output contract value moved. design-review §7 was not touched. Every figure is derived or
datasheet-cited; none is written as measured.

## Per finding

### I1 — grounding with ported NP-F packs
- `docs/interface-note.md:42` grounding row qualified: port-less packs only, never a cable in a
  seated pack's port, pending the owner's ruling for wl-shook.
- `docs/interface-note.md:67` new blockquote "Grounding with an NP-F pack" restating the hazard
  (pack − is `AGND`, `J1` pin 2, verified from `hardware/shook/shook.net`/board) — the passage
  wl-juicer §7.3 cites.
- `docs/interface-note.md:206` swap rule: "Port-less packs only, and no cable in a seated pack's port".
- `docs/superpowers/specs/2026-12-06-wl-shook-npf-power-design.md:54` dated qualification under §2 Goals (also qualifies §4.4).
- `hardware/shook/design-review.md:341` §6 open item 9 (pending owner ruling).
- `docs/CHECKPOINT.md:109` owner item rewritten; the wl-juicer owner item now says the note states the hazard again.

### I2 — plate contacts with SW1 OFF
- `hardware/spice/results.md:62-63` row scoped to SW1 ON; new SW1-OFF row: not simulated, open, derived ~0.4 V to several volts, µA-limited.
- `hardware/shook/design-review.md:263` (row 19) back-feed sentence scoped to SW1 ON; new open item (4).
- `docs/superpowers/specs/2026-08-13-wl-shook-design.md:548` §8.2a bench item "Plate contacts with SW1 OFF".
- `docs/superpowers/plans/2026-12-06-wl-shook-npf-power.md:42` dated scope note under Review Focus #5 ("never back-fed").
- `docs/superpowers/specs/2026-12-06-wl-shook-npf-power-design.md:146` dated scope note under §4.2 item 3.
- `hardware/gen/npf_budget.py:72` comment scoping "blocks back-feed".
- Topology verified from the netlist: R3 100k PACK_F–GND_SW; R1 on PACK_F (3.01 M) then R2 1.00 M; U1 VIN=PACK_F, SENSE=PACK_ID, GND/CTL=GND_SW; Q2 drain GND_SW. No circuit change.

### I3 — pack retention on the vertical wing
- `enclosure/gen_enclosure.py:964` comment (no geometry change): slide must be downward; upward never; horizontal only with a latch; Adafruit 2089 latch UNVERIFIED; assumes chair face down (z up), as the wing's static check does.
- `enclosure/README.md:1453` pitch-orientation bullet extended to the same rule.
- `docs/superpowers/specs/2026-08-13-wl-shook-design.md:556` §8.2a first-article item; `docs/CHECKPOINT.md:69` and bench list.

### M1 — LTC4412HV GATE open item closed (on paper)
- Read 4412hvfs myself (local copy of the RS mirror): p. 2 Absolute Maximum Ratings — GATE −0.3 V
  to the higher of VIN + 0.3 V or SENSE + 0.3 V; VIN −14 to 40 V; SENSE −14 to 40 V; "All voltages
  are referenced to GND". p. 3 — VG(OFF) 0.13 typ / 0.25 max (VSENSE − VGATE).
- `hardware/gen/npf_budget.py:556` comment beside `LTC4412_GATE_MIN_V` with the four states.
- `hardware/shook/design-review.md:263` row 19: How-checked gains the four-state derivation; open item (3) struck and closed on paper.
- `docs/CHECKPOINT.md:132` bench list: the "~8 V above GND" item marked closed on paper.
- Recomputed: state B −0.245 V at 116 µA (`gnd_clamp_vf_max_v()`), matches. State C: findings
  said GATE ≈ 6.6–8.4 V; I wrote "up to ~8.2 V above GND but always below SENSE" (8.4 − 0.13…0.25;
  the bank can be lower than 6.6 V during holdover, so I did not state a floor). State D −8.6 V, matches.

### M2 — worst-case GAUGE1 cue
- New pure functions `npf_budget.gauge1_cue_min_v()` (`:402`) and `holdover_eol_s()` (`:424`);
  constants `GAUGE_R_TOL`, `LM339_VIO_MAX_V`, `LM339_IIB_MAX_A`, `LM339_IIO_MAX_A`. No existing value changes.
- LM339 figures from **TI SLCS006Z (May 2025), §6.10, p. 10, LM339 column** — the datasheet the
  board's MPN `LM339DR` is in (its orderable table lists LM339DR): VIO 5 mV max 25 °C / 9 mV full
  range (0–70 °C, note 2); IIB −250 / −400 nA (out of the pins); IIO 50 / 150 nA. The repo's
  older citation (SNOSBJ3E, LM339-N, §6.6 p. 7) gives the same figures.
- Test `tests/test_npf_budget.py:82`.
- Docs: NP-F spec `:207`; design-review row 20 (`:264`) item (a); interface-note `:204-206`; CHECKPOINT budgets row and hot-swap bullet.
- **Recomputed numbers differ from the findings file.** Findings: ~6.65–6.69 V → 13.6–14.1 s at 10 mA, ≥ 23.6 s at 5.94 mA. That range leaves out the LM339's input bias/offset currents. Mine:

  | Case | Cue (V) | EOL @ 10 mA | EOL @ 5.94 mA (v_min_ldo at 10 mA, conservative) |
  |---|---|---|---|
  | 25 °C, no input currents | 6.709 | 14.5 s | 25.1 s |
  | 0–70 °C, no input currents | 6.654 | 13.6 s | 23.6 s |
  | 25 °C, with input currents | 6.647 | 13.5 s | 23.4 s |
  | **0–70 °C, with input currents (stated)** | **6.516** | **11.4 s** | **19.9 s** |

  The input currents matter because VBAT_SENSE's Thevenin (87.5 k) exceeds GAUGE1 tap's (70.8 k):
  −17.3 mV at the comparator over 0–70 °C, ×7.98 = −138 mV at VBAT. Resistor TCR is not included.
  The conclusion holds and is stronger: 15 s at end of life relies on the 10 mA floor being pessimistic;
  at the datasheet-maximum load the worst case is still ≥ 19.9 s.

### M3 — knock-out hold edge
- TDD: wrote `tests/test_npf_budget.py:66` (`test_the_knock_out_hold_is_at_least_a_second_from_seventy_milliseconds_up`) and `:82` first; ran — 2 failed (AttributeError: no `knockout_hold_edge_s` / `gauge1_cue_min_v`), 17 passed. Then implemented `npf_budget.knockout_hold_edge_s()` (`:755`, bisection); 19 passed.
- Computed edges: detection 59.9 ms; worst-case hold reaches 1.0 s at **65.6 ms**, 1.5 s at **68.5 ms**; 1.60 s at 70 ms; 0.847 s at 65 ms, 0 at 62 ms (findings' 0.85 s / 0 agree). Test asserts edge in (59.9 ms, 70 ms) and ≥ 1.5 s for every absence 70 ms…15 s.
- Ruling recorded in the NP-F spec at `:291` (§6.1; the ruling had lived only in the git-ignored progress log) with the detection-edge exception; interface-note `:43` and `:115`, `:230`; design-review row 22; CHECKPOINT.

### M4 — lead polarity
- `enclosure/README.md:1523` three-step meter check before crimping and mating. J1 pin 1 = PACK_RAW (+), pin 2 = AGND, verified in `shook.net` and the board.
- **Correction to the findings file:** reversed, the SMAJ11A (`D1`) is forward-biased directly across `J1` (it sits on PACK_RAW ahead of the ferrite `FB1`), not "through the 0603 ferrite". I wrote it that way.

### M5 — bank live after OFF
- `enclosure/README.md:1442` service sub-bullet; design-review row 20 item (b).
- Recomputed: ½·0.25 F·8.4² = **8.8 J** nominal, **11.5 J** at +30 % capacitance (findings "~9–12 J"). Short-circuit ~5 A through 4 × 0.4 Ω DC ESR. Discharge time through the load not derived below 5.73 V, so the note says meter `VHOLD`–`AGND`, do not rely on waiting.

### M6 — `.superpowers` citations
- Replaced with inline provenance: `npf_budget.py:15` (hosts listed), plus two bare `task-1-report`/"see report" mentions in npf_budget; `gen_shook_frontend.py:2`, `gen_shook_detector.py:2`, `gen_shook_indicators.py:2` and `:249` (now cites the Phase 1 plan's Task 4); `gen_shook_pcb.py:2`; `kicad_pcb.py:772`; `floorplan.md:435` and `:500` (method and ruled-out alternatives inlined from the Phase 3 task-4 report).
- `hardware/gen/kicad_sch.py:37` left verbatim: it is wl-sync's own path inside the vendored body, and changing it breaks the byte-identical drift check; a header note (`:30`) says so and points at the inline provenance.
- Residual, not done: ~66 bare `task-N-report.md`/`task-N-brief.md` mentions (no `.superpowers` path) remain across generators, tests, design-review, README and one committed schematic (`indicators.kicad_sch`, untouchable).

### M7 — floorplan hold
- `hardware/shook/floorplan.md:91` and `hardware/gen/gen_shook_pcb.py:258` (comment): 1.27 s was R × C (576 k × 2.2 µF); hold is 2.04 s nominal, 1.61–2.68 s worst case (verified: `t_hold_s` nom 2.040, min 1.608 at 0.1 s, max 2.681).

## Cross-repo passage read
- **wl-juicer**, local unpushed branch `wl-juicer-build` @ `f27b281` (2026-12-06; 69 commits ahead of `origin/wl-juicer-build`), `docs/superpowers/specs/2026-09-12-wl-juicer-design.md` §7.3 "Battery entry" (lines ~2400–2447 of that ref; last touched by `d001abe`): "The packs must have no USB or other port besides the NP-F terminals (owner, R-L56 4). A ported pack does not qualify … The reason is `wl-shook`'s failure, which its interface note records precisely …". Read with `git show`; not modified.
- wl-sync: only `diff` of `hardware/gen/kicad_sch.py` against `git -C ../wl-sync show 4638ba8:...` to confirm the vendored body; nothing claimed about it.
- wl-works: not read; no new claim made about it.

## Datasheets read this session
- TI SLCS006Z (LM339 family, May 2025), p. 10 §6.10 — fetched from ti.com.
- TI SNOSBJ3E (LM339-N), p. 7 §6.6 — fetched from ti.com (cross-check).
- ADI/LT 4412hvfs, p. 2 (Absolute Maximum Ratings) and p. 3 (VG(OFF)) — earlier local copy of the RS mirror.

## Tests
- `python3 -m pytest -q tests/test_npf_budget.py` before implementation: `2 failed, 17 passed` (AttributeError).
- After: `19 passed`.
- Full: `python3 -m pytest -q` → `218 passed in 24.98s` (0 failed, 0 xfail, 0 skipped; ngspice present). CHECKPOINT updated to 218.
- `wl.yaml` unchanged (no dependency, deployment or tool change).

## Concerns
1. M2's worst case (11.4 s at 10 mA, end of life) is well short of 15 s, worse than the findings' figure; the owner may want it weighed, not just stated.
2. I1 rule is written into the contract note as "pending the owner's ruling".
3. Bare task-report citations (M6 residual) remain.
4. The SW1-OFF `PACK_RAW` voltage is a µA-limited, derived range; the 4.01 MΩ divider means a 10 MΩ meter will load it. The bench item asks for a reading with no criterion set.
