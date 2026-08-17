# wl-shook procurement check

**Created 2026-08-15.** The plan's Task 0 Step 4 called for this file and it was never produced;
`design-review.md` §4 named its absence as "the single largest open item this sign-off carries
forward", with **56 of 56 BOM lines** having no manufacturer part number, no stock, no price and
no lead time. This closes the part-number half of that.

**What this file does:** names a specific, orderable part for every line, with the grade, package
and tape/reel suffix, and flags the places where ordering from `shook-bom.csv` literally would buy
the wrong thing.

**What it deliberately does not do:** lead time and the battery/cell choice are still a human's
job with a distributor and a datasheet open, exactly as `part-selection.md` says, and those cells
stay empty on purpose.

**Updated 2026-08-17.** Stock, price and lifecycle for all 23 named MPNs below were closed against
the DigiKey Product Information V4 API — a distributor being open programmatically closes those
three columns, but it is not the same act as a person confirming a part is right for the circuit.
The `Checked` column says so directly: rows closed this way read `2026-08-17 (API)`, never a
person's initials, so the two kinds of verification stay visually distinct. **An empty cell here
still means nobody has checked, not that it is fine — it is now a smaller set of cells: lead time,
the cell/battery choice, and the two open decisions flagged near the end of this file.**

---

## Read this first: four things that are wrong in the BOM as it stands

### 1. Two diodes are through-hole part numbers on surface-mount footprints

| Ref | BOM says | That part is | Footprint on the board | Order instead |
|---|---|---|---|---|
| `D1` | `1N5817` | **DO-41, axial through-hole** | `Diode_SMD:D_SOD-123` | **`B5817W`** (Good-Ark Semiconductor) — 20 V, 1 A Schottky, SOD-123 |
| `D2`–`D4` | `1N4148` | **DO-35, axial through-hole** | `Diode_SMD:D_SOD-123` | **`1N4148W-7-F`** (Diodes Inc) — 100 V switching, SOD-123 |

Both are the industry-standard *generic* numbers for their function, and both name glass axial
parts. The SMD versions carry a different suffix — `W` for SOD-123 — and are different order
codes. Ordering the values in `shook-bom.csv` verbatim delivers parts that physically do not fit
the land pattern. Nothing in this project would have caught it: the footprints are correct, the
netlist is correct, and ERC/DRC never compare a value string to a package.

**`D1` carries a second layer of history worth stating plainly, not just correcting silently.**
`B5817W-7-F` (Diodes Inc) — named above until this correction — was this file's own original
recommendation for fixing the through-hole/SMD mismatch: right on package, wrong on availability.
It was later found to return zero results at DigiKey, genuinely unstocked, not a live-count
fluctuation. The part actually verified and committed to the schematic and `shook-bom.csv` is a
*different manufacturer's* SOD-123 Schottky at the same 20 V/1 A rating: **`B5817W`, Good-Ark
Semiconductor** — no `-7-F` suffix, not a shortened form of the Diodes Inc code but a genuinely
different order code from a different maker. The table above and the Semiconductors table below
both now name the Good-Ark part; a reader going by an older revision of this file, or by memory of
the first recommendation, would reach for the wrong one.

### 2. The two jumpers have no shunts on the BOM at all — CLOSED 2026-08-17

`JP1` (RANGE) and `JP2` (FS gain) are 3-pin headers whose whole purpose is a *movable link*.
`shook-bom.csv` lists the headers and **not the shunts**, so a build ordered from it arrives with
no way to select either option — and both default positions depend on a link being fitted
(`gen_shook_detector.py` documents JP2's default as "pins 1-2 bridged"). Order **2 minimum**, and
realistically a strip: 2.54 mm open shunt, e.g. Würth **`60900213421`** or Harwin **`M7566-05`**.

**Closed 2026-08-17.** A shunt is not a placed symbol and never appears in the netlist, so it
cannot be fixed the way findings 1 and 4 are — there is no schematic part for `sch.place` to
touch, which is exactly why this survived a locked BOM and a passing `test_bom.py`. It is now
tracked as a non-BOM item in `hardware/shook/non-bom-items.csv`, seeded with Würth `60900213421`,
verified **Active, 144,168 in stock, $0.30 at DigiKey on 2026-08-17 (API)** — quantity 2 minimum
per board, realistically a strip. That file also carries `J1`'s mating cell lead (`PHR-2` housing
plus `SPH-002T-P0.5S` crimps — named in this file since it was first written, ordered by nothing
until now) and a stencil. **`shook-bom.csv` itself is unchanged and still structurally cannot
carry an accessory like this** — closing this finding means the omission now has a tracked home
that a person doing procurement will actually see, not that the BOM grew a way to represent it.

### 3. `C4`/`C5` — 47 µF/1206 for the charge pump needs a DC-bias check, not just a value

47 µF in 1206 is only available as X5R at 6.3–16 V (e.g. Yageo `CC1206MKX5R7BB476`, 16 V). `C5`
sits on `VDBL_RAW`, which the doubler drives to roughly **8.4 V** from a full cell. A 16 V X5R
1206 at 8.4 V typically loses **50–70 % of its capacitance to DC bias** — so a nominal 47 µF
reservoir may behave as 15–25 µF, directly raising pump ripple into the LDO.

This is not a reason to change the design; it is a reason to **choose the part on its bias curve
rather than its printed value**, and to consider a 1210 or 25 V part if the footprint allows.
`gen_shook_power.py` sized these as 47 µF; nothing in this project models bias derating.

### 4. `D6`–`D9` — `APTL3216SGC` is real and correctly documented, and still not buyable

| Ref | BOM says | That part is | Order instead |
|---|---|---|---|
| `D6`–`D9` | `APTL3216SGC` | A genuine Kingbright part with a real datasheet — zero stock at every distributor checked | **`APT3216SGC`** (Kingbright) |

Findings 1–3 were found by reading — the schematic, a footprint, a datasheet. This one was found
by querying the DigiKey Product Information V4 API on 2026-08-17 and getting zero hits for
`APTL3216SGC`, corroborated at LCSC and Newark/element14 (not independently re-queried for this
file — hedge accordingly).

By every check short of placing an order, `APTL3216SGC` looks right, and that is what makes it
worth recording carefully rather than just fixing quietly. Kingbright's own datasheet for it
exists (Spec No. DSAH7934/1203004620, Rev V.3B, dated 06/30/2021) and describes exactly the part
this project's own pre-fix docstring was already reading: "Super Bright Green (GaP)", Water Clear,
V_F 2.2 V typ / 2.5 V max @ 20 mA, I_V 8 mcd min / 18 mcd typ, 80° viewing angle. None of those
figures were invented and none were wrong — the original design was reading a real datasheet and
sizing the gauge-LED series resistors against it correctly.

**The actual defect is narrower than "this part doesn't exist," and more interesting:** a real,
correctly-documented part that mainstream distributors simply do not stock. Ordering `APTL3216SGC`
from this BOM would not fail because the part is fictitious — it would fail because nobody sells
it. The fix, **`APT3216SGC`** (no `L`), is a different, distributor-stocked Kingbright series,
chosen because its own datasheet (Spec No. DSAC0900/1203001968, Rev V.18B, dated 12/14/2024) gives
an identical V_F — 2.2 V typ / 2.5 V max — not because `APTL3216SGC` was ever fictitious. See
`hardware/gen/gen_shook_indicators.py` (around lines 219–252) for the full correction and both
datasheet citations; `shook-bom.csv` and the schematic already carry `APT3216SGC`, and the row
below records it too.

Same species as finding 1: a part number that reads as plausible and is not orderable. Unlike
finding 1, this one is not even wrong on paper — reading the schematic, the datasheet, or the
netlist would not have caught it. Only asking a distributor would.

---

## Semiconductors and ICs

| Ref | Value on BOM | MPN | Mfr | Notes | Stock | Price | Lead time | Checked |
|---|---|---|---|---|---|---|---|---|
| `U1` | BQ21040DBVR | **`BQ21040DBVR`** | TI | SOT-23-6, tape & reel. **Confirm the charge-voltage option** — the BQ2104x family is suffixed by regulation voltage; this design assumes a standard 4.2 V Li-ion cell. **DigiKey itself shows 0 units in stock on 2026-08-17 — LCSC carries 12,723; recheck DigiKey before ordering, or source from LCSC** | 0 @ DigiKey; 12,723 @ LCSC | $0.99 (DigiKey) / $0.32 (LCSC) | | 2026-08-17 (API) |
| `U2` | LM2660 | **`LM2660M/NOPB`** | TI | SOIC-8. `LM2660MX/NOPB` is the same part on tape & reel | 1,222 | $2.24 | | 2026-08-17 (API) |
| `U3` | LP2951ACM/NOPB | **`LP2951ACM/NOPB`** | TI | SOIC-8. Already a real order code. **The Legacy-vs-New die question is not resolvable from this number** — see `gen_shook_power.py`'s `R_esr` comment; the ESR resistor is fitted unconditionally because of it | 3,967 | $1.60 | | 2026-08-17 (API) |
| `U4` | REF3030EAIDBZR | **`REF3030AIDBZR`** *or* the REF30E equivalent — **reconcile before ordering, do not order this line as-is** | TI | SOT-23-3, 3.000 V. TI ships **two families**: `REF30` (`REF3030AIDBZR`, confirmed orderable) and the newer `REF30E`. The BOM's `REF3030EAIDBZR` reads as the REF30E part. Both are 3.0 V SOT-23-3 and either would work; they are *different order codes* and the BOM should name one. **See "Open decisions" near the end of this file** | 5,586 (`REF3030AIDBZR` only — `REF3030EAIDBZR` not queried) | $1.29 (`REF3030AIDBZR`) | | 2026-08-17 (API) |
| `U5` | ADXL354C | **`ADXL354CEZ`** | Analog Devices | 14-terminal LCC (E-14-1), ±2 g/±8 g. From the datasheet's own ordering guide, read directly. `-RL`/`-RL7` are reel options. **`ADXL354BEZ` is the ±2 g/±4 g part — not this design** | 127 | $64.40 | | 2026-08-17 (API) |
| `U6`,`U10`,`U11` | MCP6004-I/SL | **`MCP6004-I/SL`** | Microchip | SOIC-14, industrial (−40…+85 °C). `-E/SL` is the extended-temp grade | 4,834 | $0.44 | | 2026-08-17 (API) |
| `U7`–`U9` | LTC1966 | **`LTC1966CMS8#PBF`** (comm.) or **`LTC1966IMS8#PBF`** (ind.) | Analog Devices (Linear) | **`MS8` is the MSOP-8 suffix — this is the package `design-review.md` §3 flags as not literally "SOIC or TSSOP".** Signing that review is confirming this package is acceptable. Do not substitute a leadless variant. **Grade is an open decision — see "Open decisions" near the end of this file** | 3,812 (`LTC1966CMS8#PBF` only) | $10.43 | | 2026-08-17 (API) |
| `U12` | LM339DR | **`LM339DR`** | TI | SOIC-14, tape & reel. `LM339N` is DIP — wrong package | 32,349 | $0.29 | | 2026-08-17 (API) |
| `Q1` | AO3401A | **`AO3401A`** | Alpha & Omega | SOT-23 P-channel. The charge-inhibit interlock FET | 207,072 | $0.52 | | 2026-08-17 (API) |
| `Q2` | MMBT3904-7-F | **`MMBT3904-7-F`** | Diodes Inc | SOT-23 NPN | 329,862 | $0.16 | | 2026-08-17 (API) |
| `D1` | 1N5817 | **`B5817W`** | Good-Ark Semiconductor | **SOD-123 — see finding 1 above. `B5817W-7-F` (Diodes Inc) was finding 1's original recommendation and was itself later found unstocked; `B5817W` (no `-7-F`, a different manufacturer) is the part actually verified and committed** | 4,544 | $0.23 | | 2026-08-17 (API) |
| `D2`–`D4` | 1N4148 | **`1N4148W-7-F`** | Diodes Inc | **SOD-123 — see finding 1 above** | 1,672,040 | $0.18 | | 2026-08-17 (API) |
| `D5` | BAT54S-7-F | **`BAT54S-7-F`** | Diodes Inc | SOT-23 dual series Schottky — the output clamp pair | 92,092 | $0.24 | | 2026-08-17 (API) |
| `D6`–`D9` | APTL3216SGC | **`APT3216SGC`** | Kingbright | **`APTL3216SGC` (with the `L`) is a real, correctly-documented part with zero stock at every distributor checked — see finding 4 above. `APT3216SGC` (no `L`) is a different, distributor-stocked Kingbright series with an identical V_F, 2.2 V typ / 2.5 V max** | 64,760 | $0.22 | | 2026-08-17 (API) |
| `D10` | WP7113ID | **`WP7113ID`** | Kingbright | 5 mm red THT, the USB-CONNECTED indicator. Already a real order code | 156,750 | $0.21 | | 2026-08-17 (API) |

**Not on this BOM, but record it here so a substitution cannot go wrong:** if bring-up shows real
crest factors above 4 and the AD8436 fallback is taken (`part-selection.md` §3.2), only
**`AD8436ARQZ`** (QSOP-20) is hand-solderable. **`AD8436ACPZ` is LFCSP and violates this
project's Global Constraint outright.** Never pattern-match on the base number.

---

## Connectors, switches, mechanical

| Ref | Value on BOM | MPN | Mfr | Notes | Stock | Price | Lead time | Checked |
|---|---|---|---|---|---|---|---|---|
| `J1` | Battery cell (JST-PH) | **`S2B-PH-K-S(LF)(SN)`** | JST | 2-pin, 2.00 mm, side entry. The mating cell lead needs a `PHR-2` housing + `SPH-002T-P0.5S` crimps — **now tracked in `hardware/shook/non-bom-items.csv`, still unpriced there** | 666,500 | $0.11 | | 2026-08-17 (API) |
| `J2` | USB-C (power only) | **`USB4125-GF-A`** | GCT | 6-pin power-only receptacle, top-mount horizontal — matches the footprint exactly | 18,060 | $0.61 | | 2026-08-17 (API) |
| `J3` | SHOOK_OUT (BNC) | **`112404`** | Amphenol RF | Vertical PCB-mount BNC. **Changed 2026-08-15** from a panel-mount part whose body hole was drilled through `U10`/`U11` — see `design-review.md` row 13. The part named at that time, TE **`1-1478204-0`**, has since **gone Obsolete with 0 stock** (absent from Newark and LCSC too) and was replaced 2026-08-17 with **`112404`**, land-pattern verified pad-for-pad against the footprint's exact geometry | 14,548 | $3.72 | | 2026-08-17 (API) |
| `JP1`,`JP2` | pin headers | **`61300311121`** (Würth) | Würth | 1×03, 2.54 mm vertical. **Plus shunts — see finding 2, closed** | 189,007 | $0.13 | | 2026-08-17 (API) |
| — | *(missing from `shook-bom.csv`, and always will be — see finding 2)* | **`60900213421`** | Würth | 2.54 mm shunt, **quantity 2 minimum**, realistically a strip. **Recorded in full in `hardware/shook/non-bom-items.csv`, not just here** | 144,168 | $0.30 | | 2026-08-17 (API) |
| `RV1` | 5.00k | **`3296W-1-502LF`** | Bourns | 25-turn top-adjust trimmer, 5 kΩ. **No tolerance is specified and that is deliberate** — it is trimmed to a measured target at Task 14 | 2,523 | $2.34 | | 2026-08-17 (API) |
| `SW1` | Power (DPDT) | **`JS202011CQN`** | C&K | **This is the part whose throw-to-pole pairing `design-review.md` row 1 could not verify against any document** (its datasheet 403s on every automated fetch). Gated by Task 14 acceptance check 8. Order it, but do not assume the interlock polarity until that bench measurement exists | 63,344 | $0.84 | | 2026-08-17 (API) |
| `SW2` | TEST (momentary) | **`PTS645SM43-2 LFS`** | C&K | 6 mm through-hole tact switch, any 6 mm 4-leg tact on a 4.5×6.5 mm grid fits. **This row previously named `PTS645SM43SMTR92 LFS` — a surface-mount part (DigiKey: Mounting Type Surface Mount, Termination Gull Wing) sitting on this through-hole footprint, procurement-check.md finding 1 in mirror image, introduced by this project's own BOM-closure phase.** Confirmed through-hole directly from C&K/Littelfuse's own PTS645 Series datasheet, not from the suffix or a distributor attribute page alone: the "Ordering Number" key (p.8) defines Insertion Type "`2`" as Thru hole against "`SMTR92`" as surface mount, for an otherwise identical Straight/160 gf/4.3 mm prefix — same body, same actuator height and force as the rejected part, differing only in mounting. PCB layout (p.2) is a 4× 1 mm hole pattern on a 6.5×4.5 mm grid, matching `SW_PUSH_6mm` exactly | 5,301 | $0.27 | | 2026-08-17 (API) |
| `TP1` | ACC_TEMP | *(no part)* | — | A bare plated pad. Nothing to order | | | | |

---

## Passives — choose a series, not 101 individual parts

96 of the 129 components are generic R/C, and `part-selection.md` deliberately never chose part
numbers for them. They do not need individual research; they need one series decision each, plus
attention to the four places where the value is doing real work.

| Class | Qty | Series | Requirement | Stock | Price | Lead time | Checked |
|---|---|---|---|---|---|---|---|
| Resistors, 0603, **1 %** | 59 | Yageo **`RC0603FR-07<value>L`** or Panasonic **`ERJ-3EK<value>V`** | **1 % everywhere** — the project applies a single tolerance across the board (`design-review.md` §2). All values are E96/E24 | | | | |
| Ceramics, 0603 | 24 | Murata **`GRM188`** X7R, ≥16 V | Bypass/decoupling. Tolerance is genuinely not critical here — the review says so explicitly rather than inventing a number | | | | |
| Ceramics, 1206 | 4 | see below | **`C2`/`C7` 10 µF** ≥16 V X7R; **`C4`/`C5` 47 µF — read finding 3 above** | | | | |
| Film, box, **5 %** | 9 | WIMA **`MKS2`** (or FKS2/MKP2 — the footprint takes the family) | **`C15`–`C20` 0.47 µF** (high-pass) and **`C23`,`C27`,`C31` 2.2 µF** (averaging). **5 %, and from the same reel across all three axes** — a per-axis mismatch is a channel *gain* error that only shows up as three disagreeing spin-test readings | | | | |

**The four values that are not interchangeable:**

- **`R32` = 100 k and `R33` = 140 k** — the combiner ratio. These set the 4.670 V trim target;
  `tests/test_netlist.py` asserts both and recomputes the target from them.
- **`R37` = 11.0 k / `R38` = 1.0 k** — the 1/12 pedestal divider that puts the resting output at
  0.250 V, which is the whole liveness mechanism (spec §9).
- **`R14`–`R19` = 169 k with `C15`–`C20` = 0.47 µF** — the 2 Hz high-pass, which must match
  across all three axes.
- **`R9` = 1.0 Ω** — not a decoration. It is the LP2951's output-capacitor ESR fix
  (`design-review.md` row 12). A 0 Ω link here would remove the loop's ESR zero.

---

## What is still open

| | |
|---|---|
| **Stock** | Checked 2026-08-17 for all 23 named MPNs, against the DigiKey Product Information V4 API |
| **Price** | Checked 2026-08-17, qty-1, same API pass as Stock |
| **Lead time** | **Still open.** Not returned by these queries — a different API call (or a person) would be needed, and nobody has made it |
| **Lifecycle as of today** | Checked 2026-08-17 for all 23 named MPNs. One was not Active: `J3`'s originally-named part, TE `1-1478204-0`, is Obsolete with 0 stock and has been replaced with Amphenol RF `112404` (see the connectors table above) — every other named MPN, including the previously-unchecked LM2660 and LM339, came back Active |
| **Cell** | **Still open, unchanged. No battery has been chosen.** This blocks more than procurement: the three gauge thresholds (3.90 / 3.70 / 3.50 V) are explicitly provisional until a real discharge curve exists (`design-review.md` §6 item 5), and the runtime estimate of 200–300 h assumes a capacity nobody has picked |

The `Checked` column now holds two different kinds of entry, and they are deliberately not
written the same way. A date with a person's initials means a person looked at the part and
judged it right for the circuit. A date marked `(API)` means a distributor's stock system was
queried programmatically on that date — real evidence, but evidence of a narrower fact (something
can currently be bought) than a person's sign-off (this is the correct part to buy). Every
`Checked` cell in this file today is the `(API)` kind. **An empty `Checked` cell still means
nobody has checked, not that it is fine** — now true of lead time, the cell/battery choice, and
any row this file is silent about, rather than of all 56 lines at once.

### Cost, at qty-1

Summing every named semiconductor (`U`, `Q`, `D` prefixes) and the three board connectors
(`J1`–`J3`) — excluding `JP1`/`JP2`'s headers, `RV1`, `SW1`/`SW2`, the jumper shunt, and every
passive — comes to **≈ $111/board ($110.64) at qty-1**, all 2026-08-17 DigiKey qty-1 prices
(`U1` priced at its DigiKey figure, not LCSC's lower one, despite DigiKey's own 0-stock line
above). `U5` (`ADXL354CEZ`, $64.40) and the three `LTC1966CMS8#PBF` parts (3 × $10.43 = $31.29)
together are **$95.69 of that — about 86 %** — concentrated in two lines' worth of parts out of
eighteen. This is a qty-1 API price, not a quote, and it excludes passives, mechanical items, the
shunt, assembly and shipping entirely; it is useful for sizing the problem, not for budgeting an
order.

## Open decisions for the design-review signatory

Both of these are recorded as **questions with data attached, not as recommendations.** Neither
should be silently resolved by whoever next touches this file or the schematic.

### `U4` — do not order this line as the BOM currently stands

The semiconductors table above already flags it: `Value` reads `REF3030EAIDBZR` (TI's newer
REF30E family); `MPN` reads `REF3030AIDBZR` (TI's REF30 family, confirmed orderable — 5,586 in
stock, $1.29, 2026-08-17 API). **Both are real TI order codes. They are not the same part.** This
is categorically different from every other Value/MPN pair on this board that still disagrees on
paper — `J1`'s `Value` is a role description ("Battery cell (JST-PH)"), `RV1`'s is an electrical
value ("5.00k") — neither of those could be mistaken for an order code. `U4`'s `Value` *is* one: a
syntactically valid, real, sibling-family TI part number sitting right next to the one actually
confirmed orderable. A reader of `shook-bom.csv` alone sees only the raw discrepancy, with no
signal that it is a deliberate, unresolved flag rather than a typo.

**Do not order `U4` from this BOM as it stands.**

When this is resolved, `Value` should converge to match whichever MPN is actually ordered — the
convention this board already established for `U1`, `U12`, `Q2` and `D5`, all of which had `Value`
become the confirmed order code once one was chosen. Do not leave a permanent mismatch standing.

If `REF30`/`REF3030AIDBZR` (the "A" grade) is the one chosen, there is a second thing to close at
the same time, not after: `gen_shook_power.py`'s `_place_reference` docstring (line 768) states
the REF30E grade's own accuracy and drift figures — ±0.1 % initial accuracy, 15–20 ppm/°C drift —
and those numbers have never been re-verified against the "A" grade's own datasheet. A stale
accuracy claim attached to a part that is not the one shipping is a subtler, longer-lived hazard
than the Value/MPN mismatch itself, because the mismatch is visible on sight and the stale claim is
not — and **nothing in this project's test suite currently checks it.**

### `U7`–`U9` — commercial vs. industrial grade, three needed

| MPN | Grade | Stock | Price (qty-1) |
|---|---|---|---|
| `LTC1966CMS8#PBF` | Commercial | 3,812 @ DigiKey | $10.43 |
| `LTC1966IMS8#PBF` | Industrial | 0 @ DigiKey; 29 @ Newark; 179 @ LCSC | $15.81 (Newark) / $22.97 (LCSC) |

All figures 2026-08-17. The commercial grade is what `MPN` currently records. This is **a
temperature-range call for the design-review signatory, not an availability one** — the industrial
grade is real and buyable, just from a different distributor at a materially higher qty-1 price,
and three are needed per board either way. Recorded here as an open question with the data
attached; no recommendation is made.
