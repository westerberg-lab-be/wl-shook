# Task 2 report: D1 -- replace the through-hole Schottky

**Status:** DONE

**Chosen part:** `B5817W`, manufactured by **Good-Ark Semiconductor**.

**Commits:**
- `476a078` -- `fix(bom): D1 names a real SOD-123 Schottky, not the axial generic`
- `b36a02b` -- `chore: untrack hardware/shook/analysis/ -- out of scope for this task` (corrective; see Concerns)

## Step 1: verifying the replacement from its datasheet

All three DigiKey API calls used `source ~/.zshrc`, the client-credentials OAuth2
flow, and `POST /products/v4/search/keyword` exactly as documented. Confirmed
first: `B5817W-7-F` (the `procurement-check.md` recommendation) returns
`"ProductsCount":0` at DigiKey -- genuinely unstocked, matching the brief.

### Candidate 1 -- `B5817WS-TP` (MCC) -- REJECTED

DigiKey's own parametric fields already said `Package / Case: SC-76, SOD-323`
and `Description: DIODE SCHOTTKY 20V 1A SOD323`. Not trusting a field alone, I
downloaded the manufacturer datasheet DigiKey returned
(`DatasheetUrl`: `https://www.mccsemi.com/pdf/Products/B5817WS-B5819WS(SOD-323).pdf`)
and read it directly. Page 1, "Mechanical Data": **"Package: SOD-323"**, and
the package photo is captioned "SOD-323". This is exactly the trap the brief
named -- `B5817WS` (base number one character off from the wanted part) is the
smaller SOD-323 body and would not fit `Diode_SMD:D_SOD-123`. Rejected on the
datasheet, not inferred from the part number.

### Candidate 2 -- `B5817W`, Good-Ark Semiconductor -- CHOSEN

DigiKey record (`4786-B5817WCT-ND` / `4786-B5817WTR-ND`): Manufacturer
"Good-Ark Semiconductor", `ProductStatus.Status: "Active"`,
`QuantityAvailable: 4544`, `DatasheetUrl:
https://goodarksemi.com/docs/datasheets/schottky_rectifiers/B581xW.pdf`.
Parametric fields: `Package / Case: SOD-123`, `Supplier Device Package:
SOD-123`, `Technology: Schottky`, `Voltage - DC Reverse (Vr) (Max): 20 V`,
`Current - Average Rectified (Io): 1A`.

I downloaded and read the actual datasheet PDF (3 pages) rather than trusting
the parametric field:

- **Page 1**, "Mechanical Data": **"Package: SOD-123"**. Electrical table for
  `B5817W` specifically: `VRRM` (max repetitive peak reverse voltage) = 20 V,
  `IFM` (max average forward rectified current) = 1.0 A, `VF` max @ 1.0 A =
  0.450 V, `CJ` = 120 pF -- a real Schottky, meeting "Schottky, V_R >= 20 V,
  I_F >= 1 A" exactly at both boundaries.
- **Page 3**, "Package Outline Dimensions (SOD-123)" -- the section header
  itself names the package, and gives the full dimension table (mm):
  `A` (body height) 1.050-1.250, `A2` 1.050-1.150, `D` 1.500-1.700, `E`
  2.600-2.800, `E1` (overall length incl. leads) 3.550-3.850, `b` (lead width)
  0.450-0.650, `L1` 0.250-0.450, lead angle `theta` 0-8 deg. `E1` = 3.55-3.85 mm
  is the SOD-123 hallmark -- SOD-323's overall leaded length is roughly
  2.5-2.7 mm, a package about a third smaller, so this dimension alone rules
  out any SOD-323 mix-up. The recommended-pad-layout drawing on the same page
  (3.24 mm outer pad span, 1.0 x 0.8 mm pads) is consistent with
  `Diode_SMD:D_SOD-123`'s land pattern, not SOD-323's. Page 3 also has the
  order table: `B5817W | SOD-123 | Marking GSJ | Tape & Reel, 3,000 pcs/reel`.
- I am reporting these as dimensions *read from the manufacturer's own PDF*,
  not as anything measured on a physical part -- no fabricated or implied
  measurement.

Stock/price/lifecycle (DigiKey, live at query time 2026-08-17): **Active**,
**4,544 units** on the cut-tape variation, **$0.23** at qty 1 (cut tape /
Digi-Reel), breaking to $0.139 (10), $0.099 (50), $0.0859 (100), $0.06276
(500); the tape-and-reel variation breaks to $0.04565 at its 3,000-unit MOQ.
Matches the brief's candidate-table row for this part exactly (stock 4,544,
price $0.23).

### Candidate 3 -- `B5817W`, LCSC `C7420328` -- considered, not chosen

Queried `https://jlcsearch.tscircuit.com/api/search?q=C7420328&limit=5&full=true`
with a `User-Agent` header (avoids the documented 403). Result: `package:
"SOD-123"`, stock 181,074 (live count; brief recorded 319,538 earlier the same
day -- consistent with a moving stock figure, not a discrepancy), price
~$0.0164. However the API's `mfr` field just echoes the string `"B5817W"`
(the MPN, not an actual manufacturer name) and returns no datasheet URL, so
there is no independently traceable manufacturer or PDF behind this listing
via the tools available. Good-Ark's DigiKey listing gives a named
manufacturer, an official-domain datasheet (`goodarksemi.com`), and full
parametric/pricing/lifecycle data -- strictly more verifiable for the same
electrical/mechanical part -- so it was chosen over the LCSC listing.

### element14/Newark cross-check -- no result, not a blocker

`GET https://api.element14.com/catalog/products` (with
`resultsSettings.responseGroup=medium`, required for the endpoint to accept
the request at all -- the recipe in my task context 400'd until I added it;
verified the corrected recipe works against `LM358` first) returned zero
results for both `B5817W` and `B5817WS-TP` on `storeInfo.id=www.newark.com`.
Newark simply doesn't stock this part family; not unusual for small
Asian-manufactured discretes and not a reason to doubt the DigiKey-sourced
data, which was independently corroborated by the datasheet PDF itself.

## Step 2: the fix

`hardware/gen/gen_shook_power.py`:

- Line ~171, `FOOTPRINT_DIODE` comment rewritten to name the real part and
  cite the datasheet:
  ```python
  FOOTPRINT_DIODE = "Diode_SMD:D_SOD-123"   # B5817W (Good-Ark Semiconductor) -- SOD-123. The BOM
  # used to read "1N5817", which is the DO-41 AXIAL generic and does not fit this
  # land pattern (procurement-check.md finding 1). Verified against the part's own
  # datasheet package drawing on 2026-08-17: https://goodarksemi.com/docs/datasheets/schottky_rectifiers/B581xW.pdf
  # SOD-123 is comfortably rated for the small bootstrap current D1 actually carries (charging
  # a 47uF cap at start-up), well under B5817W's own 1.0A IFM rating.
  ```
- Line ~582, the `place()` call for D1:
  ```python
  d1_pins = sch.place(
      "Diode", "1N5817", d1_ref, "B5817W", X_D1, Y_D1,
      footprint=FOOTPRINT_DIODE,
      extra_props={"MPN": "B5817W", "Manufacturer": "Good-Ark Semiconductor"},
  )
  ```
  Symbol (`"1N5817"`, first two args to `place()`) is untouched, per the
  brief -- it is the correct generic Schottky symbol. Only `value` (now
  `"B5817W"`) and the two new hidden properties changed.

## Step 3/4: regeneration and tests

**Regeneration used the full documented recipe, not just the brief's one-line
command.** The brief's Step 3 says `python3 hardware/gen/gen_shook.py`, but
`hardware/README.md:210-231` documents that `gen_shook.py` mints a **fresh
UUID** for the root sheet on every run, which orphans all four child sheets'
`(path "/<root-uuid>/...")` instance references unless they are regenerated
too -- described there as previously causing a silent break that ERC, netlist
export, and the full test suite all missed. I had already run the brief's
literal command before finding this, so I followed the documented safe
recipe in full:
```
python3 hardware/gen/gen_shook.py
python3 hardware/gen/gen_shook_power.py
python3 hardware/gen/gen_shook_frontend.py
python3 hardware/gen/gen_shook_detector.py
python3 hardware/gen/gen_shook_indicators.py
kicad-cli sch export netlist --format kicadsexpr -o hardware/shook/shook.net hardware/shook/shook.kicad_sch
```

`tests/test_bom.py -v`:
```
tests/test_bom.py::test_no_through_hole_part_number_on_an_smd_footprint FAILED [ 33%]
tests/test_bom.py::test_every_non_passive_names_an_orderable_part FAILED [ 66%]
tests/test_bom.py::test_parser_actually_sees_the_board PASSED            [100%]

E       AssertionError: through-hole part numbers on SMD footprints:
E           D2 value='1N4148' (DO-35 axial) on Diode_SMD:D_SOD-123
E           D3 value='1N4148' (DO-35 axial) on Diode_SMD:D_SOD-123
E           D4 value='1N4148' (DO-35 axial) on Diode_SMD:D_SOD-123

E       AssertionError: non-passives with no MPN property:
E           U7 (LTC1966)  U8 (LTC1966)  U9 (LTC1966)  U10 (MCP6004)
E           D2 (1N4148)  D3 (1N4148)  D4 (1N4148)  U11 (MCP6004)
E           RV1 (5.00k)  JP2 (...)  D5 (BAT54S)  J3 (SHOOK_OUT (BNC))
E           U5 (ADXL354C)  JP1 (...)  U6 (MCP6004)  SW2 (...)
E           U12 (LM339)  D6..D9 (APTL3216SGC)  Q2 (MMBT3904)
E           D10 (WP7113ID)  J1 (...)  SW1 (Power (DPDT))  J2 (...)
E           Q1 (AO3401A)  U1 (BQ21040DBV)  U2 (LM2660 (doubler))
E           U3 (LP2951ACM/NOPB)  U4 (REF3030EAIDBZR)
2 failed, 1 passed in 0.02s
```
`D1` is absent from both offender lists, exactly as required: THT list drops
from 4 to 3 (D2-D4 remain, D2-D4 are Task 3's scope); MPN list drops from 32
to 31 (the same 31 Task 1 documented as its own baseline, minus D1).

Full suite (`python3 -m pytest -q`): **2 failed, 91 passed in 5.34s** --
identical counts to Task 1's own recorded baseline (`a2f44d3`: "2 failed, 91
passed in 5.25s"). No regression.

`tests/test_netlist.py -v` run explicitly (the brief's own gate: "If
test_netlist.py changed, ... this task changes a value string, not
connectivity"): **17 passed**, all of them, including
`test_axis_chains_are_disjoint_and_complete` and every contract-net check.

**Diff verification that nothing but the intended content changed:**
`git diff` on `power.kicad_sch` shows exactly `Value "1N5817"` ->
`"B5817W"`, plus two new hidden `MPN`/`Manufacturer` properties, on D1's
block only -- `Reference`, position, footprint, and both pins/labels
(`VBAT`, `VDBL_RAW`) are untouched. `frontend.kicad_sch`, `detector.kicad_sch`,
`indicators.kicad_sch`, and the root `shook.kicad_sch` each changed *only* in
UUID-shaped tokens (verified line-by-line with a regex filter -- zero
non-UUID differing lines in any of the three untouched sheets or the root),
confirming they were regenerated solely to stay in sync with the root's new
UUID, not because anything in their own generators changed.

## Determinism

`kicad_sch.py`'s `uid()` is `str(uuid.uuid4())` -- genuinely random on every
call, by design, for every symbol/pin/sheet instance. Raw `.kicad_sch` text
therefore can never be literally byte-identical between two runs, and
`hardware/README.md`'s own fix-round writeup defines "safe"/deterministic
regeneration at the semantic level instead: "a netlist whose reference ->
value map and whose every reference/pad -> net mapping are identical...
Only UUIDs move." I verified determinism at exactly that level, two ways:

1. **Isolated to this change** -- ran `gen_shook_power.py` twice back to back
   (root UUID held fixed). 548 lines differed; every single one carried a
   UUID-shaped token (checked by regex exclusion, zero lines left over).
   File size was identical both times (112,368 bytes).
2. **Full pipeline** -- ran the complete 6-step recipe above twice in a row.
   For every one of `shook.kicad_sch` and all four `sheets/*.kicad_sch`
   files, 100% of differing lines were UUID-shaped (0 non-UUID differences).
   The exported `shook.net` had 542 differing lines; 540 were UUIDs/tstamp
   paths, and the remaining 2 were a single `(date "...")` field
   `kicad-cli` stamps at export time (one second apart between the two
   exports) -- not generator output at all.

Regeneration is deterministic in every way this project defines and tests
for.

## Rejected parts, restated concisely

| MPN | Mfr | Why rejected |
|---|---|---|
| `B5817W-7-F` | Diodes Inc | `procurement-check.md`'s own pick; DigiKey returns 0 products for it -- not actually stocked |
| `B5817WS-TP` | MCC | Datasheet's own Mechanical Data says **SOD-323**, not SOD-123 -- would not fit the land pattern. Confirmed by reading the PDF, not inferred from the part number. |
| `B5817W` | LCSC C7420328 | Package field says SOD-123 and the price is lowest, but no verifiable manufacturer identity or datasheet URL was retrievable through the available API -- less traceable than the Good-Ark listing for an otherwise-equivalent part |

## Concerns

1. **The brief's literal Step 3 command is incomplete and, if followed alone,
   silently breaks the board.** `python3 hardware/gen/gen_shook.py` by itself
   mints a new root UUID and orphans all four child sheets (documented,
   previously-discovered failure mode in `hardware/README.md:210-231`,
   "What that looks like when it happens: nothing" -- ERC, netlist export,
   and the full test suite all stayed green while pointing at a UUID that no
   longer existed). I ran the brief's literal command first, then caught this
   in `hardware/README.md` before it could matter and re-ran the full
   documented recipe (all four children + netlist export). Final state is
   correct and verified, but future tasks that copy this brief's Step 3
   verbatim without reading `hardware/README.md` first will hit the same
   landmine. Worth fixing in the brief/plan for later tasks.
2. **[Corrected at fix round 1 -- see that section below. Original text
   under-scoped this to "running `gen_shook.py`"; it is all five generators,
   independently.]** `write_project_stub()` (`hardware/gen/kicad_sch.py:702-703`)
   has no existence check of any kind:
   ```python
   def write_project_stub(path: Path) -> None:
       path.write_text('{"board":{},"schematic":{}}\n')
   ```
   and is called, unconditionally, from **all five** schematic generators --
   any one of them run alone reproduces the identical loss:
   - `hardware/gen/gen_shook.py:48`
   - `hardware/gen/gen_shook_power.py:959`
   - `hardware/gen/gen_shook_frontend.py:609`
   - `hardware/gen/gen_shook_detector.py:1221`
   - `hardware/gen/gen_shook_indicators.py:991`

   Four of those five call sites (`gen_shook_power.py`, `gen_shook_frontend.py`,
   `gen_shook_detector.py`, `gen_shook_indicators.py` -- every one except
   `gen_shook.py:48` itself, which carries no trailing comment at all) append
   `# no-op if already written`. **That comment is false at all four sites
   where it appears** -- the function has no conditionality to make it a
   no-op under any circumstance; it truncates `shook.kicad_pro` to the
   30-byte stub every single call, whether or not a fuller file is already
   there. Confirmed by a repo-wide `grep -rn "write_project_stub"
   --include="*.py" .`: exactly these five call sites, one definition, no
   others anywhere in the tree.

   This stomps the 327-line, presumably KiCad-GUI-authored project file
   (design_settings, etc.) currently committed at HEAD. No test or generator
   reads `kicad_pro`'s content (confirmed by grep), so this is inert for
   everything this repo currently checks -- but it is a real, silent loss of
   accumulated settings every time **any** generator in this family runs,
   unrelated to D1. I restored it to HEAD's committed version
   (`git checkout HEAD -- hardware/shook/shook.kicad_pro`) before staging, so
   my commit carries no incidental diff to a file this task has no business
   touching. Flagging for whoever owns the PCB/GUI workflow: the fix belongs
   in `write_project_stub()` itself (e.g. skip the write if the file already
   exists), not in any one call site, since all five are independently
   capable of triggering it and a fix at only one call site leaves the other
   four live.
3. **Self-correction, already fixed in a second commit.** The brief's own
   Step 5 `git add hardware/gen/gen_shook_power.py hardware/shook/` swept in
   two files from `hardware/shook/analysis/` (`.gitignore`, `manifest.json`)
   -- a pre-existing, untracked EMC/schematic-analysis-cache directory
   Task 1's report already flagged as present before that task started and
   deliberately left alone. That directory's own `.gitignore` un-ignores
   itself and `manifest.json` (so git tracked them correctly, by that file's
   own design), but they have nothing to do with D1. Caught this by
   inspecting the first commit's `--stat` output rather than trusting
   `git status --short`'s collapsed one-line summary for the untracked
   directory. Fixed with a second, small commit (`b36a02b`) that untracks
   both files (`git rm --cached`, not deleted from disk) rather than
   amending, per this session's git-safety instructions. Net diff across
   both commits (`git diff a2f44d3 HEAD --stat`) touches only
   `gen_shook_power.py`, the root sheet, and the four child sheets -- nothing
   else.
4. **`B5817W`'s `VRRM` (20 V) and `IFM` (1.0 A) meet the brief's `>= 20 V` /
   `>= 1 A` criteria exactly at the boundary, not with margin.** This is the
   same rating the brief's own rejected-as-unstocked `B5817W-7-F` and every
   other candidate in the table share (20 V / 1 A is this whole part
   family's spec, not a weaker substitute I chose) -- D1 only ever sees a
   small bootstrap-charge current into a 47uF cap, well under 1.0 A, per the
   existing design comment. Noting the exactness rather than letting it pass
   silently.

---

## Fix round 1/5 -- Concern #2 under-scoped the `write_project_stub()` hazard

**Status:** DONE. Documentation only -- no code changed, no generator or test
re-run this round.

Review came back Spec Approved / Quality Approved for the delivered diff (the
package verification was independently re-validated against primary sources).
One Important finding, against this report's Concern #2, not against the
code: I had written the hazard as "running `gen_shook.py`" stomps
`shook.kicad_pro`. That is true but incomplete -- `write_project_stub()`
itself carries no guard, and it is called unconditionally from **all five**
schematic generators, not just the root one. Four of those five call sites
carry a `# no-op if already written` comment that is false at every site it
appears on -- the function has no conditional path that could make it a
no-op.

I verified this independently before amending, rather than transcribing the
finding as given:

- Re-read `hardware/gen/kicad_sch.py:702-703` directly: the complete function
  body is two lines, `def write_project_stub(path): path.write_text(...)`,
  no docstring, no `if`, no existence check.
- Ran `grep -rn "write_project_stub" --include="*.py" .` across the whole
  repo (not just the four sheet generators + root already in scope) to make
  sure the five-site list is the *complete* set and nothing else in the tree
  -- `gen_shook_pcb.py`, `gen_wl_shook_lib.py`, `gen_wl_shook_footprints.py`,
  the router scripts -- also calls it. It doesn't; exactly five calls, one
  definition, confirmed.
- Read each of the five call sites' exact text via the same grep output
  (verbatim, not paraphrased): `gen_shook.py:48` has no trailing comment;
  `gen_shook_power.py:959`, `gen_shook_frontend.py:609`,
  `gen_shook_detector.py:1221`, and `gen_shook_indicators.py:991` each end
  `# no-op if already written`.

**Fix applied:** Concern #2 above rewritten in place to name all five call
sites explicitly, quote the unguarded function body, state plainly that the
`# no-op` comment is false at all four sites carrying it, and redirect the
recommended fix location from "the stub-writer" (ambiguous -- could be read
as "wherever it's called from") to `write_project_stub()` itself specifically,
noting that a fix at any single call site would leave the other four live.

**Not done, per explicit scope instruction:** no code changed --
`write_project_stub()` and all five call sites are byte-for-byte what they
were before this round. Not attempting to fix the missing guard; ruled out of
scope for phase 1 by the coordinator as a generator defect unrelated to
procurement, to be surfaced to the project owner separately. Did not re-run
any generator this round (doing so would trigger the very hazard being
documented, and `shook.kicad_pro` is already correctly restored to HEAD from
the prior round -- re-running any generator now would just stomp it again for
no reason this round needs).

**Test run:** none. Not applicable to a documentation-only change to a
markdown report, and the task instructions for this round explicitly said
not to fabricate one. `git status` confirms no file under `hardware/` changed
this round -- only `task-2-report.md`.
