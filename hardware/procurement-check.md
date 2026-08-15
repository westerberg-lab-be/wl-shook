# wl-shook procurement check

**Created 2026-08-15.** The plan's Task 0 Step 4 called for this file and it was never produced;
`design-review.md` §4 named its absence as "the single largest open item this sign-off carries
forward", with **56 of 56 BOM lines** having no manufacturer part number, no stock, no price and
no lead time. This closes the part-number half of that.

**What this file does:** names a specific, orderable part for every line, with the grade, package
and tape/reel suffix, and flags the places where ordering from `shook-bom.csv` literally would buy
the wrong thing.

**What it deliberately does not do:** stock, price, lead time and lifecycle-as-of-today are a
human's job with a distributor open, exactly as `part-selection.md` says. Those columns are left
empty on purpose. **An empty cell here means nobody has checked, not that it is fine.**

---

## Read this first: three things that are wrong in the BOM as it stands

### 1. Two diodes are through-hole part numbers on surface-mount footprints

| Ref | BOM says | That part is | Footprint on the board | Order instead |
|---|---|---|---|---|
| `D1` | `1N5817` | **DO-41, axial through-hole** | `Diode_SMD:D_SOD-123` | **`B5817W-7-F`** (Diodes Inc) — 20 V, 1 A Schottky, SOD-123 |
| `D2`–`D4` | `1N4148` | **DO-35, axial through-hole** | `Diode_SMD:D_SOD-123` | **`1N4148W-7-F`** (Diodes Inc) — 100 V switching, SOD-123 |

Both are the industry-standard *generic* numbers for their function, and both name glass axial
parts. The SMD versions carry a different suffix — `W` for SOD-123 — and are different order
codes. Ordering the values in `shook-bom.csv` verbatim delivers parts that physically do not fit
the land pattern. Nothing in this project would have caught it: the footprints are correct, the
netlist is correct, and ERC/DRC never compare a value string to a package.

### 2. The two jumpers have no shunts on the BOM at all

`JP1` (RANGE) and `JP2` (FS gain) are 3-pin headers whose whole purpose is a *movable link*.
`shook-bom.csv` lists the headers and **not the shunts**, so a build ordered from it arrives with
no way to select either option — and both default positions depend on a link being fitted
(`gen_shook_detector.py` documents JP2's default as "pins 1-2 bridged"). Order **2 minimum**, and
realistically a strip: 2.54 mm open shunt, e.g. Würth **`60900213421`** or Harwin **`M7566-05`**.

### 3. `C4`/`C5` — 47 µF/1206 for the charge pump needs a DC-bias check, not just a value

47 µF in 1206 is only available as X5R at 6.3–16 V (e.g. Yageo `CC1206MKX5R7BB476`, 16 V). `C5`
sits on `VDBL_RAW`, which the doubler drives to roughly **8.4 V** from a full cell. A 16 V X5R
1206 at 8.4 V typically loses **50–70 % of its capacitance to DC bias** — so a nominal 47 µF
reservoir may behave as 15–25 µF, directly raising pump ripple into the LDO.

This is not a reason to change the design; it is a reason to **choose the part on its bias curve
rather than its printed value**, and to consider a 1210 or 25 V part if the footprint allows.
`gen_shook_power.py` sized these as 47 µF; nothing in this project models bias derating.

---

## Semiconductors and ICs

| Ref | Value on BOM | MPN | Mfr | Notes | Stock | Price | Lead time | Checked |
|---|---|---|---|---|---|---|---|---|
| `U1` | BQ21040DBV | **`BQ21040DBVR`** | TI | SOT-23-6, tape & reel. **Confirm the charge-voltage option** — the BQ2104x family is suffixed by regulation voltage; this design assumes a standard 4.2 V Li-ion cell | | | | |
| `U2` | LM2660 | **`LM2660M/NOPB`** | TI | SOIC-8. `LM2660MX/NOPB` is the same part on tape & reel | | | | |
| `U3` | LP2951ACM/NOPB | **`LP2951ACM/NOPB`** | TI | SOIC-8. Already a real order code. **The Legacy-vs-New die question is not resolvable from this number** — see `gen_shook_power.py`'s `R_esr` comment; the ESR resistor is fitted unconditionally because of it | | | | |
| `U4` | REF3030EAIDBZR | **`REF3030AIDBZR`** *or* the REF30E equivalent — **reconcile before ordering** | TI | SOT-23-3, 3.000 V. TI ships **two families**: `REF30` (`REF3030AIDBZR`, confirmed orderable) and the newer `REF30E`. The BOM's `REF3030EAIDBZR` reads as the REF30E part. Both are 3.0 V SOT-23-3 and either would work; they are *different order codes* and the BOM should name one | | | | |
| `U5` | ADXL354C | **`ADXL354CEZ`** | Analog Devices | 14-terminal LCC (E-14-1), ±2 g/±8 g. From the datasheet's own ordering guide, read directly. `-RL`/`-RL7` are reel options. **`ADXL354BEZ` is the ±2 g/±4 g part — not this design** | | | | |
| `U6`,`U10`,`U11` | MCP6004 | **`MCP6004-I/SL`** | Microchip | SOIC-14, industrial (−40…+85 °C). `-E/SL` is the extended-temp grade | | | | |
| `U7`–`U9` | LTC1966 | **`LTC1966CMS8#PBF`** (comm.) or **`LTC1966IMS8#PBF`** (ind.) | Analog Devices (Linear) | **`MS8` is the MSOP-8 suffix — this is the package `design-review.md` §3 flags as not literally "SOIC or TSSOP".** Signing that review is confirming this package is acceptable. Do not substitute a leadless variant | | | | |
| `U12` | LM339 | **`LM339DR`** | TI | SOIC-14, tape & reel. `LM339N` is DIP — wrong package | | | | |
| `Q1` | AO3401A | **`AO3401A`** | Alpha & Omega | SOT-23 P-channel. The charge-inhibit interlock FET | | | | |
| `Q2` | MMBT3904 | **`MMBT3904-7-F`** | Diodes Inc | SOT-23 NPN | | | | |
| `D1` | 1N5817 | **`B5817W-7-F`** | Diodes Inc | **SOD-123 — see finding 1 above** | | | | |
| `D2`–`D4` | 1N4148 | **`1N4148W-7-F`** | Diodes Inc | **SOD-123 — see finding 1 above** | | | | |
| `D5` | BAT54S | **`BAT54S-7-F`** | Diodes Inc | SOT-23 dual series Schottky — the output clamp pair | | | | |
| `D6`–`D9` | APTL3216SGC | **`APTL3216SGC`** | Kingbright | 1206 green. Already a real order code | | | | |
| `D10` | WP7113ID | **`WP7113ID`** | Kingbright | 5 mm red THT, the USB-CONNECTED indicator. Already a real order code | | | | |

**Not on this BOM, but record it here so a substitution cannot go wrong:** if bring-up shows real
crest factors above 4 and the AD8436 fallback is taken (`part-selection.md` §3.2), only
**`AD8436ARQZ`** (QSOP-20) is hand-solderable. **`AD8436ACPZ` is LFCSP and violates this
project's Global Constraint outright.** Never pattern-match on the base number.

---

## Connectors, switches, mechanical

| Ref | Value on BOM | MPN | Mfr | Notes | Stock | Price | Lead time | Checked |
|---|---|---|---|---|---|---|---|---|
| `J1` | Battery cell (JST-PH) | **`S2B-PH-K-S(LF)(SN)`** | JST | 2-pin, 2.00 mm, side entry. The mating cell lead needs a `PHR-2` housing + `SPH-002T-P0.5S` crimps | | | | |
| `J2` | USB-C (power only) | **`USB4125-GF-A`** | GCT | 6-pin power-only receptacle, top-mount horizontal — matches the footprint exactly | | | | |
| `J3` | SHOOK_OUT (BNC) | **`1-1478204-0`** | TE Connectivity | Vertical PCB-mount BNC. **Changed 2026-08-15** from a panel-mount part whose body hole was drilled through `U10`/`U11` — see `design-review.md` row 13 | | | | |
| `JP1`,`JP2` | pin headers | **`61300311121`** (Würth) | Würth | 1×03, 2.54 mm vertical. **Plus shunts — see finding 2** | | | | |
| — | *(missing)* | **`60900213421`** | Würth | 2.54 mm shunt, **quantity 2 minimum** | | | | |
| `RV1` | 5.00k | **`3296W-1-502LF`** | Bourns | 25-turn top-adjust trimmer, 5 kΩ. **No tolerance is specified and that is deliberate** — it is trimmed to a measured target at Task 14 | | | | |
| `SW1` | Power (DPDT) | **`JS202011CQN`** | C&K | **This is the part whose throw-to-pole pairing `design-review.md` row 1 could not verify against any document** (its datasheet 403s on every automated fetch). Gated by Task 14 acceptance check 8. Order it, but do not assume the interlock polarity until that bench measurement exists | | | | |
| `SW2` | TEST (momentary) | **`PTS645SM43SMTR92 LFS`** | C&K | 6 mm through-hole tact switch. Any 6 mm 4-leg tact on a 4.5×6.5 mm grid fits | | | | |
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

## What is still open, and it is the part only a person can close

| | |
|---|---|
| **Stock** | 0 of 56 lines checked |
| **Price** | 0 of 56 lines checked |
| **Lead time** | 0 of 56 lines checked |
| **Lifecycle as of today** | Only checked once, 2026-08-14, for the LTC1966 family and the ADXL354C (`part-selection.md`) — neither NRND nor discontinued then. **Everything else is unchecked**, including the LM2660 and LM339, which are old parts |
| **Cell** | **No battery has been chosen at all.** This blocks more than procurement: the three gauge thresholds (3.90 / 3.70 / 3.50 V) are explicitly provisional until a real discharge curve exists (`design-review.md` §6 item 5), and the runtime estimate of 200–300 h assumes a capacity nobody has picked |

The `Checked` column is for a date and a pair of initials. A row with an MPN and an empty
`Checked` cell means *this part was identified, not verified as buyable* — which is the honest
state of every row in this file today.
