# Task 3 report: gauge rescaled to 2S

## What changed
- `hardware/gen/gen_shook_indicators.py`: VBAT_SENSE divider 301k/100k -> 698k/100k (npf_budget.VBAT_SENSE_R_HI/LO; import-time assert ties the literals to npf_budget). Gauge LED series R 392 -> 1.33k. Ladder (243k/226k/210k over 100k) and GAUGE_CHANNELS unchanged. Docstring gains "2S RESCALE" and "GAUGE-LED SERIES RESISTOR (2S)" sections (old 1S derivation kept, labelled 1S basis); on-sheet annotation text updated.
- `tests/test_netlist.py`: two new tests (parts found by net/value, no designators).
- Regenerated sheets, root, netlist, BOM, erc.rpt. The generators assign fresh uuids each run, so all sheet files show uuid churn; only R46 (698k) and R50/R53/R56 (1.33k) change in the BOM.

## Realized thresholds (npf_budget.gauge_thresholds_v())
GAUGE1 6.98 V (swap cue), GAUGE2 7.34 V, GAUGE3 7.72 V. Netlist test matches within 0.5 %.

## LED resistor
Single-cell design: (4.2 - 2.2 Vf typ - 0.25 Vsat typ)/392 = 4.46 mA (APT3216SGC VF 2.2 typ/2.5 max @ 20 mA, Kingbright DSAC0900; LM339 VOL 0.25 typ @ 4 mA, TI SNOSBJ3E, both already cited in the generator).
Ideal at 8.4 V = 1333 ohm -> E96 1.33k.
- 8.4 V: 5.95/1330 = 4.47 mA (+0.2 %); resistor dissipates 26.6 mW.
- GAUGE1 at its own 6.98 V threshold: 3.41 mA typ (3.07 mA at VF max 2.5 / Vsat max 0.4).
- GAUGE2 at 7.34 V: 3.68 mA; GAUGE3 at 7.72 V: 3.96 mA.
LM339 common-mode ceiling at VBAT 6.98 V: 5.5 V vs signals 0.75-1.05 V.

## ERC
`Found 0 violations`.

## TDD
RED (before generator change):
`python3 -m pytest -q tests/test_netlist.py -k "gauge_reads or gauge_led_current"` -> 2 failed (e.g. `GAUGE1_LED_A: 15.18 mA at 8.4 V exceeds the single-cell design's 4.46 mA`).
GREEN: `python3 -m pytest -q -m "not committed_board"` -> 132 passed, 33 deselected (baseline 130 + 2 new).

## Files changed
hardware/gen/gen_shook_indicators.py, tests/test_netlist.py, hardware/shook/{shook.kicad_sch, sheets/*.kicad_sch, shook-bom.csv, erc.rpt}. shook.kicad_pro restored, not committed; shook.kicad_pcb untouched.

## Concerns
- Regeneration is not deterministic (random uuids), so the diff for unrelated sheets is large uuid churn only.
- The LED-current test's 1 % upper allowance exists because E96 1.33k gives 0.2 % over the 1S figure.
- Nothing measured; all values derived/datasheet-cited.
