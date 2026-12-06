# Task 8 report — contract, documents and the manifest

**Status: DONE_WITH_CONCERNS.** Commit `ae7476e` (docs: NP-F power -- contract amendment, supersession notes, review rows). Base `0822908`. Docs only; no generator, schematic, board or test changed.

## Files changed, and the claim each now makes

| File | What changed |
|---|---|
| `docs/interface-note.md` | Head: "Amended 2026-12-06" note; spec pointer now §3–§4/§9 + NP-F spec. **Contract table:** new row "Swap marker — 0.125 V nominal (≈124 mV realized) ± 25 mV while no pack is seated and for ~2 s (1.5–3.0 s worst-case window) after one is". Every other value unchanged. New note: LTC1966 coupling 1 µF→0.1 µF, pole ~0.2 Hz, simulated −0.49 % @ 2 Hz / −0.02 % @ 10 Hz, rests on typ 8 MΩ ZIN (≥ 6.2 MΩ needed), first-unit check. **"What the pedestal is for":** three levels (0 V dead — incl. overlong swap via rail-failure override, simulated 13.5 mV from 19–32 s; 0.125 V alive & swapping — onset ≤ ~60 ms derived / 33 ms simulated, < ~60 ms absences unmarked, no marker at power-on; ≥ 0.250 V live). The > ~80 s model edge (up to 131 mV) stated as open. Marker vs wl-sync comparator: cites wl-sync spec decisions row 10 (gate band 0.49–1.68 V, read in wl-sync). Real-time detection = request to wl-sync, not built. **Checklist:** `wl-shook USB … DISCONNECTED` → `wl-shook pack … SWAP AT 1 BAR, BETWEEN TRIALS`, with dated "Changed" note; USB section replaced by the swap rule; ON/green paragraph no longer mentions USB LEDs. **Status:** updated (board routed, 0 unconnected, no fab; marker row's sources stated) with a dated note on the old "routing not started" text. No USB/charge/interlock claim remains except the dated amendment notes. |
| `docs/superpowers/specs/2026-08-13-wl-shook-design.md` | Head supersession block. Dated notes at: decision 7; §3 (marker amendment, values unchanged); §4.5 (no switcher); §5 head (all of §5.1–§5.4); §6 Power switch, Charge status, USB CONNECTED rows; §7.4; §9 USB line; §12 item 6; §13 item 3. Original text kept. **New §8.2a**: (1) timed 15 s swap from GAUGE1 (6.98 V) with BNC recorded — rails, marker onset/level/hold, return to rest at both JP2 settings, no marker at power-on — each with the simulated figure; (2) OFF-state pack current ≤ 20 µA (11.8 µA derived); (3) carried items: LTC1966 ZIN ≥ 6.2 MΩ; long absence > ~80 s (record, no criterion) incl. < 50 mV from 2 s after +5V5 leaves 5.340 V; inrush 1.88 A bound (J1 2 A, no Sony data); plate rating/F970 fit (Adafruit 2089); BAT54 clamp at cold; BNC plug clearance (13.70 mm jack height); plate screw length and captive-nut retention. |
| `docs/superpowers/specs/2026-08-17-wl-shook-4layer-emc-design.md` | Head "Superseded in part" note: §3.4, §3.6, §4.2, §4.5 and USB/charger/doubler BOM rows are history. |
| `docs/superpowers/specs/2026-12-06-wl-shook-npf-power-design.md` | Status line: implemented by plan Tasks 1–8, nothing built. §9 wl-juicer bullet: dated correction — wl-juicer `main` still says 2S2P, but branch `wl-juicer-build` spec §7.3 already takes two NP-F packs (read in that repo). |
| `docs/superpowers/plans/2026-09-12-wl-shook-phase3-4layer-board.md` | Task 11: dated note that the "doubler away from the sensor corner" eyeball check is moot and Task 11 is unblocked. |
| `hardware/shook/design-review.md` | Header note (BOM now 74 lines / 152 components; §1 shows current command). **§1:** current 16-column command (byte-identical to hardware/README.md's, diffed), Task 9's kept below as record. §3 note: TLV7032 (VSSOP-8) and TS12A12511 (SOT-23-8, 0.65 mm pads confirmed in KiCad's footprint) join LTC1966 under the open MSOP reading. §4 note (31/74 lines have MPN; battery not a BOM line). **Rows:** 1 and 14 RETIRED with dated notes; 10 re-checked on NP-F board (D8–D10 at y 64.37 inside REGION_EXPFACE, by value); 13 J3→J2 note. **New rows 18–24:** entry protection, ideal diode + GATE protection, holdover budget + inrush, OFF drain, swap marker, rail-failure override, 0.1 µF coupling — each cites npf_budget/results.md/tests and is labelled derived or simulated, "NOT measured". §6 items 1 (moot), 5 (2S thresholds 6.98/7.34/7.72), 8 ("1.0uF" row gone) noted. **§7 untouched.** |
| `docs/CHECKPOINT.md` | Rewritten top: branch `phase3-4layer-board` local only, not pushed; State table from the files; NP-F decisions; Do this next (owner items, Phase 3 Task 10 pending, Task 11 unblocked, final review); Open items for the owner (one line each); bench list. Still-open section updated (rows 18–24, 2S gauge, SW1 tool switch, BNC keep-out). Traps: INNER_H_MM now bound by BNC only (bank under 1.8 mm relief); RMSIN_Y lesson moved into Traps; CM-choke trap marked as gone-but-lesson-stands. |
| `README.md` | Status: new NP-F power bullet (simulated, not measured); BOM 74/152/31 MPN; board 88/88, 0 unconnected; enclosure base+lid with plate wing; "or simulated and labelled so"; What it emits gains the marker; "placed but not routed" fixed; Further reading adds the NP-F spec. |
| `hardware/README.md` | `Connector_USB` lib entry noted as unused; BOM-block (5) note (L1/L2 gone, FB1/FB2 still use the columns); Task 9 section notes throw-pairing moot; contract table gains the marker row. |
| `hardware/shook/floorplan.md` | Line 10: origin is **top-left, +y down** (was "lower-left"), with how to read "bottom/top/south" below; NP-F section now cites the spec, not the gitignored `.superpowers/sdd` folder; dated head on the 2026-09-12 designator note (D1 = SMAJ11A now); "bottom-left" sensor corner marked [sic]. |
| `enclosure/README.md` | "Reading south" note under "Where it lands, and why south"; liner section NP-F note (doubler gone, U2 now the balancer, front-end half of §7.4 stands); light-pipe bullet note (three 1206 LEDs, no THT). |

## Stale-claim sweep (Step 4)

Command: `grep -rn -i "usb\|18650\|bq21040\|lm2660\|doubler\|charg" README.md docs hardware/README.md hardware/shook/*.md enclosure/README.md`. Dispositions:

- **README.md** — only the new NP-F bullet ("no USB port … no on-device charging"): current fact.
- **docs/interface-note.md** — 3 hits, all in the dated 2026-12-06 amendment/"Changed" notes. Fixed.
- **docs/CHECKPOINT.md** — current-state lines say what was removed; the "Discharged: Phase 3 entry criteria" section is explicitly history; the CM-choke trap now carries a dated "left the board" note; INNER_H trap fixed.
- **docs/superpowers/specs/2026-08-13** — every hit is inside a section with a dated supersession note (head, §4.5, §5, §6 rows, §7.4, §9, §12, §13); line 162 "state of charge" and 367 "capacitors charge" are not about USB/charging hardware.
- **docs/superpowers/specs/2026-08-17 (4-layer)** — head note makes §3.4/§3.6/§4.2/§4.5 history.
- **docs/superpowers/specs/2026-12-06 (NP-F)** — describes the removal; current.
- **docs/superpowers/plans/*.md** — dated plan records = history; the one live instruction (Phase 3 Task 11's doubler eyeball check) got a dated note.
- **docs/lessons-for-future-projects.md** — past-tense lessons; history.
- **hardware/README.md** — line 51 and BOM note (5) fixed with dated notes.
- **hardware/shook/design-review.md** — §3 table/§4 are Task 9 records under new dated notes; rows 1/14 retired; row 12's 2026-08-15 cell followed by its 2026-12-06 re-derivation; §6 item 1 moot; item 5 "charge remaining" is gauge reasoning, noted for 2S.
- **hardware/shook/floorplan.md** — head "NP-F power … read this first" section governs; retired sections carry "RETIRED at NP-F power" heads; added a head to the 2026-09-12 designator note; remaining hits are in dated (2026-09-12/13) sections.
- **hardware/shook/routing.md** — generated; hits are dated history (doubler) or the holdover bank's "charging current". Not edited.
- **enclosure/README.md** — Task 7 already marked bay/hatch/USB sections; this task added the liner and light-pipe notes. Lines 612/624 ("charge the interference") are false positives.
- **Also fixed (ruling):** floorplan.md:10 origin; "south" wording (README pointer under "why south"; enclosure README §NP-F already defined it).
- **Not fixed (out of scope, code):** `gen_enclosure.py` docstrings/`test_sensor_clamp_centre_is_offset_south_of_the_accelerometer` still say "south"; floorplan.md:435 and :500 cite pre-existing `.superpowers/sdd/...` reports (Phase 1/3, not this plan).

## Manifest (Step 6)

`wl.yaml` has no `status:` block, so nothing describing the power design to update. Installed into a scratch venv (`python3 -m venv …; pip install git+https://github.com/jakewesterberg/wl-manifest.git`), then `wl-check`:

```
note    C007  no `status` block
exit=0
```

Passes (a note only). Adding a `status` block needs a `describes` commit; left for the controller/owner.

## Final run (Step 7)

- `python3 -m pytest -q`: **216 passed** (0 xfail, 0 skip; ngspice present, test_spice ran) — before and after the edits, and after the commit's content was final.
- ERC: `kicad-cli sch erc --exit-code-violations …` → **0 violations**, exit 0. erc.rpt changed only in its timestamp line → reverted, not committed.
- DRC on the committed (filled) board, `--severity-all --format json` to scratchpad: **0 unconnected**; `courtyards_overlap 1, npth_inside_courtyard 1, silk_overlap 194, silk_over_copper 110` — same as routing.md.
- No schematic or board regenerated.

## Cross-repository claims (CLAUDE.md rule) — what I read

- wl-sync `docs/superpowers/specs/2026-08-13-syncbox-breakout-pcb-design.md` decisions row 10: "The accelerometer's 5–30 % gate band sits at 0.49–1.68 V" → cited in interface-note.
- wl-works `docs/superpowers/specs/2026-08-08-row-26-checklists-design.md` §2.1 (existing citation re-verified). No wl-works file mentions wl-shook on its `main` checkout, so the USB line's presence in an actual wl-works checklist is **not verified**; the docs say "the wl-works copy should be retired" as handed over by the interface note.
- wl-juicer (checkout on branch `wl-juicer-build`): spec §7.3 "Battery entry" takes two NP-F L-series 2S packs on SWIT S-7000F plates; `main` (and origin/main) still "2S2P Li-ion, ~7 Ah, ~52 Wh". §7.3 also cites wl-shook's interface note for the USB hazard and (R-L56 4) disqualifies ported packs.

## Concerns / could not verify

1. **NP-F spec §9's wl-juicer claim was stale** (true of wl-juicer `main`, false of `wl-juicer-build`); dated correction added. wl-juicer §7.3 cites the interface-note USB passage this task removed.
2. **Ported NP-F packs:** wl-juicer disqualifies NP-F packs with a USB/other port because a cable on a seated pack bonds the reference to mains; nothing in wl-shook says so. Recorded as an owner item in CHECKPOINT; the interface note's "no mains reference" grounding row is only true for unported packs (or ports left unplugged). Not designed further.
3. **Two more 0.65 mm-pitch parts** (TLV7032 VSSOP-8, TS12A12511 SOT-23-8) fall under the still-open MSOP-vs-"SOIC or TSSOP" Global Constraint reading; noted in design-review §3 and CHECKPOINT.
4. **LTC4412HV GATE ~8 V above its own GND** with pack absent and bank charged — still not checked against 4412hvfs GATE ratings (ledger's "check in final review"); recorded in row 19 and the bench list.
5. Phase 3 Task 9 review findings (board footprints lack MPN fields; TP1/TP2 exclude-from-BOM mismatch) carried into CHECKPOINT as "not re-checked since".
6. The wl-works checklist line's actual presence in wl-works was not found on its `main` checkout (see above).
7. `wl.yaml` has no `status` block (wl-check note C007).
8. BNC jack height: gen_shook_detector.py's 2026-08-17 note already reads 13.70 mm off Amphenol 112404's drawing; kept as a first-article plug-mating check rather than an open height question.

---

## Fix round 1 (commit `53b313d`)

**Verification commands and output (2026-12-06):**

```
$ cd ../wl-works && git for-each-ref --format='%(refname)' | wc -l
     220
$ git grep -i -w "wl-shook" $(git for-each-ref --format='%(refname)'); echo $?
1            # no match on any ref
$ cd ../wl-juicer && git rev-list --count origin/wl-juicer-build..wl-juicer-build
69
$ git rev-list --count wl-juicer-build..origin/wl-juicer-build
0
$ git log -1 --format='%h %ad %s' --date=short origin/wl-juicer-build
fab3534 2026-11-07 wl.yaml: checkpoint -- the NB design pass, Task 5d built, ...
$ git show origin/wl-juicer-build:docs/superpowers/specs/2026-09-12-wl-juicer-design.md | grep -n -i "np-f\|2S2P Li-ion, ~7 Ah"
1808:| Pack | **2S2P Li-ion, ~7 Ah, ~52 Wh** |      # no NP-F text
```

**Changes:**

1. **wl-works.** `docs/interface-note.md`: the "Changed 2026-12-06" note now says the USB line was handed over here but, as of 2026-12-06, was never carried into any wl-works branch (git grep over every ref finds nothing). When a pre-session checklist is written there, it should carry the swap line, not the USB line. The head amendment note was reworded to match. `docs/CHECKPOINT.md`'s wl-works owner item was rewritten the same way. The NP-F spec §9 wl-works bullet gained a dated correction note, because it made the same claim.
2. **wl-juicer.** The NP-F spec §9 correction note now says that `main` and `origin/wl-juicer-build` (fab3534, 2026-11-07) both still read 2S2P with no NP-F. Only the **local, unpushed** `wl-juicer-build`, 69 commits ahead, takes NP-F in §7.3. The open item is that branch being pushed and reaching main. CHECKPOINT's "Packs with their own USB port" and "recording NP-F" lines were qualified to match.
3. **§8.2a 4(d).** Added this row to the original spec's §8.2a step 1 table: "Normal operation through the marker switch (NP-F §8.4(d)) — with no pack event the output path runs through `U13` (TS12A12511); §8.2's pedestal and spin-test criteria are met with the switch in circuit". Simulated: 0.62 µV largest difference against a wire, with OUT_FILT swept 0.25–5.0 V at 2 Hz (results.md §8.4(d) row; U13 = TS12A12511 per shook-bom.csv).

**Tests:** no test reads these docs. The test files mention them only in comments, and `pytest -q tests/ -k "doc or checkpoint or interface"` selects 0 tests (216 deselected). Full suite: 216 passed. No other repository touched.
