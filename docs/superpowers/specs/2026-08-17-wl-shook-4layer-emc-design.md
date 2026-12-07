# wl-shook — 4-layer revision, EMC/shielding, and BOM closure

**Created 2026-08-17.** Branch `main` (named `feat/wl-shook-v1` when this was written; renamed
2026-08-18). This is a revision design, not a new project.
It amends [`2026-08-13-wl-shook-design.md`](2026-08-13-wl-shook-design.md) — read that first. Where
this document and the 2026-08-13 spec disagree, **this one is newer and wins**; where it is silent,
the original stands unchanged.

> **Superseded in part, 2026-12-06 — NP-F power.**
> [`2026-12-06-wl-shook-npf-power-design.md`](2026-12-06-wl-shook-npf-power-design.md) removed
> the USB-C port, the charger (`U1`, BQ21040), the charge interlock and the LM2660 doubler. Every
> passage below about them is history: §3.4 (`U1` sourcing), §3.6 (`C4`/`C5` doubler reservoir
> bias), §4.2 (doubler containment), §4.5 (`J2` USB-C choke and TVS), and their rows in the BOM
> tables. The 4-layer stackup, the output RF filter (§4.3) and the front-end filters (§4.4)
> stand. Designators in this document predate the NP-F regeneration. The text is kept as
> written.

**Nothing in here has been built, fabricated or measured.** As with every other figure in this
repository, every number below is derived, sourced from a datasheet, or computed from first
principles. Not one is a measurement. Several are explicitly flagged as *requiring* verification
before they can be relied on, and those flags are load-bearing — an unflagged number here is not
thereby confirmed, it is merely not yet known to be wrong.

---

## 0. What this document changes

| Spec section | Change |
|---|---|
| §5.3 / §5.4 isolation | **Unchanged in substance.** The floating architecture is preserved. §7.4's shield is promoted from an aftermarket instruction to a designed-in feature, which is the only way the float is touched at all |
| §7.4 Faraday cage | Promoted from prose mitigation to a board feature: a defined single-point shield-bond pad |
| Stackup | 2-layer → **4-layer**, `Sig / GND / GND / Sig` |
| BOM | Five procurement blockers closed; `procurement-check.md`'s empty Stock/Price columns filled |
| Signal chain | **Unchanged.** Every value in `docs/interface-note.md` survives byte-for-byte |

---

## 1. Why this revision exists

Two findings drove it, and the second invalidates the first's framing.

**The EMC analyzer scored the board 0/100** (`kicad-happy` 2.1.0, FCC Part 15 Class B, 90 findings,
27 at error severity). Most of that is structural: 41 of 90 are GP-001, which fires per-net on
reference-plane coverage, and a 2-layer board with a single `AGND` pour on `B.Cu` cannot satisfy it
by any amount of rerouting. SU-001 makes the same point directly — `F.Cu` and `B.Cu` are adjacent
signal layers with no reference plane between them.

**But FCC Class B is the wrong standard for this device, and the analyzer's own conclusion is
wrong.** It reported `risk_level: "none"` and `source_count: 0` across all four FCC bands. That is
an artifact of not modelling the LM2660 as a switcher. Spec §7.4 already names the emitter
explicitly:

> the charge-pump doubler (§5.1) becomes an unshielded 80 kHz emitter in a rig whose design
> philosophy (`wl-sync` decisions 3 and 10) is specifically about not putting carriers near
> headstages, and the high-impedance analog front end is opened to the rig's own fields.

80 kHz sits far below the 30 MHz radiated floor, so it is invisible to the standard the analyzer
scored against — while being precisely the thing that matters. **The governing requirement for this
device is not radiated compliance; it is not injecting a carrier into an electrophysiology rig
measuring µV signals in the DC–10 kHz band.** No rule in `kicad-happy` expresses that.

A naive pass at the findings would have been actively harmful. IO-001's recommendation for `J3`
reads *"Ensure J3 has proper ground connection to chassis/enclosure"* — following it would bond the
analog output's return to the rig and destroy the loop-free premise `wl-sync` §5.3 rests on.

---

## 2. Decisions taken

### 2.1 EMC target: both, ephys primary

The rig is the governing requirement. FCC-facing geometry is closed **where it does not conflict** —
return paths, stitching, decoupling proximity, plane referencing. Where it conflicts, the rig wins
and the rule stays open by design (§7).

### 2.2 Isolation: preserved, via a single-point shield

This was re-opened deliberately and resolved back to floating, because §7.4 already contained a
third option neither "float inviolable" nor "abandon the float" describes:

> Line the shell with copper foil tape, overlapping seams, **one soldered tab to board ground,
> bonded at the same single point as the BNC shell so no loop forms inside the box.**

A single-point-bonded shield is not the chassis bond the EMC rules assume. It provides shielding
without creating a second return path, so `wl-sync` §5.3's structural loop-freedom survives intact.
The mounting holes remain unnetted, exactly as `gen_shook_pcb.py` already enforces and for exactly
the reason its comment gives.

### 2.3 Stackup: `Sig / GND / GND / Sig`

```
F.Cu     signal (horizontal) + power traces
In1.Cu   SOLID GND   <- reference plane for F.Cu
In2.Cu   SOLID GND   <- reference plane for B.Cu
B.Cu     signal (vertical) + power traces
```

Two ground planes, **no power plane**. The rails are many (`+5V5`, `+3V0REF`, `VDBL_RAW`,
`ACC_1V8A`, `ACC_1V8D`, `VCELL`) but all low-current — a battery analog instrument draws µA–mA, so
a power plane buys nothing that a trace does not. It costs something real, though: with five-plus
rails the plane must be split into islands, and a split plane under a high-impedance analog front
end reintroduces exactly the reference-gap pathology GP-001 exists to flag. Rejected on those
grounds, not on cost.

---

## 3. Phase 1 — BOM blockers

`procurement-check.md` names a real MPN per line and leaves Stock / Price / Lead time deliberately
empty, stating that closing them is *"a human's job with a distributor open"*. Those columns are now
closable programmatically. **18 of 23 named MPNs verified Active and in stock** against the DigiKey
Product Information V4 API on 2026-08-17. Five items are not, and one of them is a fourth BOM defect
the original check did not catch.

### 3.1 `J3` — the BNC is obsolete (blocking)

`1-1478204-0` is **Obsolete, 0 stock** at DigiKey, and absent from Newark and LCSC. The entire
`1478204` family returns exactly one hit and it is the dead part.

This one stings: per `design-review.md` row 13, this part was swapped in on 2026-08-15 *specifically*
to fix a panel-mount BNC whose body hole was drilled through `U10`/`U11`. The replacement for that
defect is itself unbuyable.

The current footprint is KiCad stock `Connector_Coaxial:BNC_TEConnectivity_1478204_Vertical`, whose
land pattern is the industry-standard 4-post arrangement:

| Pad | Position (mm) | Drill | Pad ⌀ |
|---|---|---|---|
| 1 (signal) | `0, 0` | 1.27 | 3.556 |
| 2 (ground) ×4 | `±3.175, ±3.175` | 1.524 | 3.81 |

That is a 6.35 mm (0.250″) square of ground posts around a center pin — the de-facto standard for
4-leg vertical PCB BNC jacks, which is what makes a drop-in plausible.

Candidates, both Active with real stock as of 2026-08-17:

| MPN | Mfr | Stock | Price |
|---|---|---|---|
| `112404` | Amphenol RF | 14,548 | $3.72 |
| `0731000105` | Molex | 8,462 | $2.25 |

**The land pattern MUST be verified from the chosen part's datasheet before this is settled.** The
API cannot confirm it and neither can the standard's reputation. KiCad's other vertical BNC
footprint (`BNC_Amphenol_031-5539_Vertical`) is *not* compatible — two pins at 2.54 mm plus two
mounting holes at ±5.08 — which is the concrete demonstration that "vertical PCB BNC" does not imply
a shared pattern. If the chosen part differs, `gen_wl_shook_footprints.py` generates a matching
footprint; the project already generates custom footprints and this is in keeping with it.

**Enclosure coupling:** `J3` is a vertical BNC that mates upward, so per `gen_shook_pcb.py`'s own
floorplan comment a lid hole reaches it at any setback. A same-pattern replacement of similar body
height should not move the enclosure. **A different body height will**, and that must be checked
against `enclosure/gen_enclosure.py`'s lid penetration before the part is accepted.

### 3.2 `D6`–`D9` — `APTL3216SGC` is real and correctly documented, and still not buyable (fourth BOM defect)

**Corrected (fix round 1, 6cdd125): an earlier version of this section said this part "does not
exist." That is false.** `APTL3216SGC` is a genuine Kingbright part with a real datasheet (Spec
No. DSAH7934/1203004620, Rev V.3B, dated 06/30/2021, retrieved from kingbrightusa.com), which
describes exactly what this project's own pre-fix docstring was already reading: "Super Bright
Green (GaP)", V_F 2.2 V typ / 2.5 V max @ 20 mA, I_V 8 mcd min / 18 mcd typ, 80° viewing angle.
None of those figures were invented or wrong.

The actual defect is narrower and more interesting: a real, correctly-documented part that
mainstream distributors simply do not stock — zero hits at DigiKey, Newark and LCSC on
2026-08-17. Neighbouring real parts do exist — `APTL3216CGCK` (86,566 @ $0.28, a different chip
technology and rejected on that basis, see `gen_shook_indicators.py:246–252`) and `APT3216SGC`
(64,760 @ $0.22, the chosen fix — a different, distributor-stocked Kingbright series confirmed
from its own datasheet, Spec No. DSAC0900/1203001968 Rev V.18B, with an identical V_F). The
defect is in stocking, not in the part number's own validity — see
`gen_shook_indicators.py:224–250` for the full correction and both datasheet citations.

This joins the three defects `procurement-check.md` already catalogs, and it is the same species as
its finding 1: a part number that reads plausible and is not orderable. **`APT` and `APTL` are
different Kingbright series; the substitution must be confirmed from the datasheet, not inferred
from the number.**

### 3.3 `D1` — package ambiguity

`B5817W-7-F` (Diodes Inc) is unstocked at DigiKey. Equivalents exist from MCC, Good-Ark, Slkormicro,
and LCSC (`C7420328`, 319,538 @ $0.018). **Choose on package:** `B5817W` is SOD-123, `B5817WS` is
typically SOD-323, and the board's footprint is `Diode_SMD:D_SOD-123`. This is finding 1 of
`procurement-check.md` recurring one level down — the suffix is the package, and pattern-matching on
the base number is how the original defect happened.

### 3.4 `U1` — sourcing only

`BQ21040DBVR`: 0 at DigiKey, **12,723 at LCSC @ $0.32**. Active everywhere. Distributor change, not
a part change.

### 3.5 `U7`–`U9` — grade decision

| Part | DigiKey | Newark | LCSC |
|---|---|---|---|
| `LTC1966CMS8#PBF` (commercial) | 3,812 @ $10.43 | — | — |
| `LTC1966IMS8#PBF` (industrial) | 0 | 29 @ $15.81 | 179 @ $22.97 |

Three are needed. Commercial is the practical choice; **this is a temperature-range decision and
belongs to whoever signs the design review**, not to availability. The device operates in a primate
lab, not a vehicle, which argues for commercial — but that argument is not made here.

### 3.6 `C4`/`C5` — DC bias

`procurement-check.md` finding 3, unchanged and still open: 47 µF/1206 is X5R at 6.3–16 V, `C5` sits
on `VDBL_RAW` at roughly 8.4 V, and a 16 V X5R 1206 at 8.4 V typically loses 50–70% of its
capacitance. Choose on the bias curve, or move to 1210 / 25 V if the footprint allows. Phase 2's
doubler work depends on this reservoir being real.

### 3.7 Cost

Semiconductors and connectors total **≈ $111/board ($110.64) at qty-1**, including `J1`–`J3`
and excluding all passives, the `JP1`/`JP2` headers, `RV1`, `SW1`/`SW2` and the jumper shunt
(see `procurement-check.md`'s own cost breakdown, which this figure matches). Excluding `J3`'s
$3.72 gives $106.92 — stated here so the two figures cannot be mistaken for each other.
`U5` (`ADXL354CEZ`, $64.40) and the three LTC1966s ($31.29) are 86% of it.

---

## 4. Phase 2 — EMC and shielding

Every item preserves the float. **No chassis bond, no earth reference, no netted mounting holes.**

### 4.1 Shield bond pad (§7.4, promoted)

Add a single, defined shield-bond pad to the board, **co-located with the BNC shell bond**, so the
copper-foil liner has exactly one tie point and no loop can form inside the box. §7.4 already
specifies this topology; what it lacked was a place to solder to. Today the instruction is "one
soldered tab to board ground" with no designated pad, which invites an installer to pick a spot —
and any second tie point silently recreates the loop.

This is the primary ephys-facing improvement in the revision.

### 4.2 Doubler containment (the named emitter)

- LC filter on `VDBL_RAW` — corner chosen well below 80 kHz, values TBD by analysis
- Minimize the `PUMP_P`/`PUMP_N` loop area; these already carry DP-003 findings for changing layers
- The `C4`/`C5` bias fix from §3.6 is a prerequisite, not a nicety — a 47 µF reservoir behaving as
  15–25 µF raises pump ripple directly

### 4.3 `J3` output — RF ingress

Already provisioned: `interface-note.md` specifies *"100 Ω series, with clamp diodes to the rails at
the connector"* (`D5`, BAT54S). **IO-001's "no ESD protection within 25 mm" is a false positive** —
the analyzer does not recognize a dual Schottky pair as an ESD provision.

> **Designator status, as of 2026-09-12 (Phase 2 complete).** The BAT54S output clamp pair this
> section names as `D5` is now **`D6`** (`BAT54S-7-F`); schematic `D5` is one of the three
> `1N4148W-7-F` per-axis clamps. Phase 2 §4.5 inserted a USB-input TVS ahead of it in generation
> order, which took `D1` and shifted every `D` behind it — see §6's designator note and
> `procurement-check.md` finding 5. **The provision, the part and the IO-001 false-positive
> ruling are unchanged;** only the number naming it moved. The same substitution applies to §7's
> IO-001 row below.

Add a series ferrite and a shunt capacitor to `AGND` at the connector. With the existing 100 Ω
series element, 1 nF places the corner at

> f = 1 / (2π · 100 Ω · 1 nF) ≈ **1.59 MHz**

which is five decades above the 10 Hz output bandwidth — invisible to the signal, effective against
RF ingress on the cable. The shunt returns to `AGND`, which is floating; it creates no path to the
rig.

### 4.4 Front-end susceptibility

§7.4's second clause — "the high-impedance analog front end is opened to the rig's own fields" — is
unaddressed in the current design. The 169 kΩ / 0.47 µF high-pass network is high-impedance by
construction. Add series R plus small C at the exposed op-amp inputs, sized to sit decades above
2 Hz.

### 4.5 `J2` USB-C

Conventional CM choke plus TVS, referenced to `AGND`. This is safe here specifically because §5.3's
interlock makes charging-while-measuring physically impossible — the device is not measuring when
this connector is energized. §5.4's residual (plugging the cable in bonds ground through the VBUS
return whether or not current flows) is **unchanged and remains an accepted, documented risk**; none
of this closes it.

---

## 5. Phase 3 — the 4-layer board

### 5.1 Why the router barely changes

`shook_router.py` is a 1764-line A* grid router with a Manhattan HV discipline (`PREFERRED_AXIS =
{0: "x", 1: "y"}` — `F.Cu` horizontal, `B.Cu` vertical) and a `VIA_COST = 10` that carries a scar in
its own comments: a wrong value once left *"40 of 82 nets unroutable"*.

**In a `Sig / plane / plane / Sig` stackup, `F.Cu` and `B.Cu` remain the only routed layers.** The
inner layers are poured, not searched. The A* cost model, the preferred-axis bias and that hard-won
`VIA_COST` are therefore untouched, and the search space is identical to today's. This is a stackup
change wearing a router change's clothes.

### 5.2 What actually changes

| File | Change |
|---|---|
| `gen_shook_pcb.py` | Layer list, stackup definition, board thickness |
| `shook_router.py` | `render_ground_zone()` → plane generation on `In1.Cu`/`In2.Cu` |
| `shook_router.py` | Via clearance model gains plane anti-pads |
| `stitch_ground_islands.py` | Largely obsoleted — solid planes have no islands to stitch |
| `write_design_rules()` | 4-layer process rules |

> **File-reference correction, 2026-09-13 (Phase 3 Task 5).** The `gen_shook_pcb.py` row above
> names the wrong file. The `(layers ...)` block and the `(stackup ...)` (layer list, stackup
> definition, and board thickness) are all in **`hardware/gen/kicad_pcb.py`**'s board header
> template (`Board.render()`), not in `gen_shook_pcb.py` — `gen_shook_pcb.py` calls into that
> template (via `Board(...)`) but does not itself define any layer, stackup or thickness content.
> An implementer following this table as written would open a file that contains none of the
> three things the row says changed. The row's substance is otherwise correct and unchanged —
> layer list, stackup definition and board thickness do all change together, in that one file.

Routing regenerates deterministically (`_strip_existing_copper` → `inject_copper`), so there is no
migration of existing tracks to manage.

### 5.3 Carried into Phase 3: the schematic/PCB value desync

**Found 2026-08-17 during Phase 1 review, and it is a defect in the Phase 1 plan, not in its
execution.** Phase 1 closes part identity in the *schematic* generators. It does not reach two
downstream artifacts:

| Artifact | State after Phase 1 |
|---|---|
| `shook.kicad_pcb` | Footprint `(property "Value" ...)` fields still carry pre-fix values on **15 references**, not 8 — see count below |
| `shook-bom.csv` | Re-exported by Phase 1 Task 6, so this one closes |

**Corrected count (final whole-branch review, independently re-derived by diffing every
footprint `Value` in `shook.kicad_pcb` against its schematic symbol's `Value`): 15 references,
not 8.** An earlier version of this section counted only `APTL3216SGC` ×4, `1N4148` ×3 and
`1N5817` ×1 — the three value changes Tasks 2–4 made. It missed seven more: Task 6 gave `D5`,
`Q2`, `U1`, `U6`, `U10`, `U11` and `U12` verified MPNs whose *value* also changed (e.g. `LM339`
→ `LM339DR`), and those landed on the schematic after this section was first written, without
ever reaching the PCB either.

| Stale PCB value | Refs | Count | Current schematic value |
|---|---|---|---|
| `APTL3216SGC` | `D6`–`D9` | 4 | `APT3216SGC` |
| `1N4148` | `D2`–`D4` | 3 | `1N4148W-7-F` |
| `MCP6004` | `U6`, `U10`, `U11` | 3 | `MCP6004-I/SL` |
| `1N5817` | `D1` | 1 | `B5817W` |
| `BAT54S` | `D5` | 1 | `BAT54S-7-F` |
| `MMBT3904` | `Q2` | 1 | `MMBT3904-7-F` |
| `BQ21040DBV` | `U1` | 1 | `BQ21040DBVR` |
| `LM339` | `U12` | 1 | `LM339DR` |
| **Total** | | **15** | |

Phase 3 will otherwise look for 8 stale references and find 15. The deferral ruling itself is
unchanged — the PCB stays untouched until Phase 3 regenerates and re-routes it wholesale; only
the enumeration was wrong.

`tests/test_bom.py`'s `parse_placed_parts()` reads only `.kicad_sch` files, so **no test catches
the PCB desync.** It is invisible to the gate that was built to catch exactly this class of
problem — which is the same shape as the original defect: a check that cannot see the artifact
that matters.

**Ruling: deferred to Phase 3 rather than fixed in Phase 1.** `gen_shook_pcb.py` populates values
from `sch.values[ref]`, so regenerating the board picks them up — but regenerating the board means
re-routing it, and Phase 3 regenerates it wholesale for the 4-layer stackup anyway. Doing it twice
buys nothing. This is safe *only* because `hardware/shook/fab/` does not exist yet (2026-08-13 spec,
"Task 11 Steps 1–2 — fab outputs. Never started"), so no fabrication artifact has ever been
generated from the stale values.

> **2026-12-07 (fab-prep Task 7):** `hardware/shook/fab/` now exists, so this safety argument no
> longer holds by absence; `docs/CHECKPOINT.md` ("Discharged: the Phase 3 entry criteria", the
> note under "`fab/` still does not exist") gives the two tests that replace it.

**Phase 3 entry criterion:** after the board is regenerated, every footprint's `Value` property
must match its schematic symbol's `Value`, and a test asserting that agreement must exist — the
absence of one is why this went unnoticed. **If fab outputs are generated before Phase 3 for any
reason, this must be closed first.**

### 5.4 What it buys

GP-001 (×41) and SU-001 clear **structurally** — every signal on either outer layer references an
unbroken plane at a known distance. This is the only way that class of finding can be cleared, and
it is the substantive reason for the 4-layer move.

---

## 6. Contracts that must survive

`docs/interface-note.md` is a published contract to `wl-sync`. **Phase 2's filters must not move any
of these**, and the values in §4 are chosen to sit decades away from the signal band precisely so
they do not:

| Parameter | Value |
|---|---|
| Full-scale output | 5.000 V |
| Resting pedestal | 0.250 V |
| Transfer function | `Vout = 0.250 V + 4.750 V × (a_rms / FS)` |
| Output bandwidth | ~10 Hz, 2-pole (10.07 Hz as realized) |
| High-pass corner | 2 Hz, 2nd order (2.004 Hz as realized) |
| Averaging τ | 187 ms typical, 165–209 ms part to part |
| Output impedance | 100 Ω series, clamp diodes at connector |
| Grounding | **Floating** |

Also preserved: the four non-interchangeable value sets `procurement-check.md` calls out — `R32`/`R33`
(combiner ratio), `R37`/`R38` (pedestal divider), `R14`–`R19` with `C15`–`C20` (2 Hz high-pass,
matched across axes), and `R9` = 1.0 Ω (the LP2951 ESR zero, not a decoration).

> **Designator status of those four value sets, as of 2026-09-12 (Phase 2 complete).** Phase 2
> §4 added thirteen components, and `kicad_sch.py` assigns references through `next_ref()`, so
> every same-prefix designator downstream of an insertion moved. **Three of the four sets above
> are now named by designators that point at unrelated parts** — a reader protecting `R32`/`R33`
> today protects the wrong resistors. Re-derived by NET TOPOLOGY against the regenerated
> `shook.net` and `shook-bom.csv`, not by matching values:
>
> | Named above | What it actually is | Designators now |
> |---|---|---|
> | `R32`/`R33` | the combiner ratio `Ra`/`Rb` (`MAXV`→`COMB_AVG` / `SUMV`→`COMB_AVG`), 100 kΩ / 140 kΩ | **`R35`/`R36`**. `R32`/`R33` now name unrelated 200 kΩ / 20.0 kΩ parts |
> | `R37`/`R38` | the 1/12 pedestal divider (`+3V0REF`→`PEDREF`→`AGND`), 11.0 kΩ / 1.0 kΩ | **`R40`/`R41`**. `R37`/`R38` now name an unrelated 100 kΩ and an 8.06 kΩ |
> | `R14`–`R19` with `C15`–`C20` | the six 169 kΩ / 0.47 µF pairs forming the 2 Hz high-pass | **`R15,R16,R18,R19,R21,R22`** with **`C17,C18,C20,C21,C23,C24`** — non-contiguous now. `R14` is the *new* 1.00 kΩ front-end RFI resistor (§4.4), not a high-pass part |
> | `R9` = 1.0 Ω | the LP2951 ESR zero | **unchanged — still `R9`** |
>
> **Nothing about this section's ruling changes.** The four sets are still non-interchangeable,
> still must not move, and still have not moved: the values and the functions are identical and
> only the numbers naming them shifted. `tests/test_netlist.py` resolves all four pairs by net
> topology and never by designator, which is why the protection itself never lapsed while the
> prose naming it went stale. Fuller record, including the one designator that changed *value*
> as well as number, in `hardware/procurement-check.md` finding 5.

**Tests.** All 93 must pass. `test_routing.py` and `test_placement.py` will require updating for the
new stackup; `test_netlist.py` asserts values this revision must not change and is therefore a
regression gate on §6, not a casualty of it. Regeneration continues to produce no content
differences — every diff line is a UUID or an instance path, which change on every run by
design and are not, and cannot be made, byte-identical (`kicad_sch.py` mints a fresh
`uuid.uuid4()` per run). This is unrelated to the genuinely byte-identical `.kicad_mod`
footprint regeneration described in `README.md:32` (repo root, not `hardware/README.md`) and `design-review.md:233`, which
carry no UUIDs to churn.

---

## 7. Open by design

These stay open permanently and are documented as accepted, not fixed. **An open rule here means a
deliberate engineering choice, not an unaddressed defect** — the distinction matters because a future
reader running the analyzer will see them again.

| Rule | Why it stays open |
|---|---|
| **IO-001** (chassis bond at connectors) | Requires bonding to a chassis this device deliberately does not have. Following it destroys `wl-sync` §5.3's loop-free premise |
| **BE-001** (board-edge ground ring) | Premised on a chassis bond; same reasoning |
| **IO-001 on `J3` specifically** | False positive — `D5` (BAT54S) is the ESD provision, unrecognized by the rule |

> **Designator status, as of 2026-09-12 (Phase 2 complete).** `D5` in the row above is now
> **`D6`** (`BAT54S-7-F`) — see §4.3's note for why it moved. The row's ruling is unchanged.

---

## 8. Verification

| Gate | Method |
|---|---|
| Land pattern, `J3` | Datasheet comparison against the 5-pad table in §3.1 |
| Part substitutions, `D1`/`D6`–`D9` | Datasheet, on package and series — **not** on part-number similarity |
| Signal chain unchanged | `test_netlist.py`, plus recomputed corner frequencies |
| Board correctness | `kicad-cli pcb drc`, 0 unconnected, 0 violations |
| EMC delta | Re-run `analyze_emc.py`; expect GP-001/SU-001 cleared, §7 rules still open |
| Regeneration | No content differences from the generators — every diff line is a UUID or an instance path, not byte-identical (`kicad_sch.py` mints a fresh UUID per run) |

The EMC re-run is a **measurement of the change, not a target**. Per §1, the score is not the
objective and a better number is not evidence the rig-facing goal was met.

---

## 9. Risks and unknowns

1. **The land pattern may not match.** §3.1's candidates are plausible on a widely-shared standard,
   and that is not confirmation. If neither matches, a generated footprint follows, and if body
   height differs the enclosure lid penetration moves with it.
2. **`APT` vs `APTL` is unresolved.** §3.2 identifies the defect; it does not choose the
   replacement.
3. **Filter values in §4 are stated as requirements, not parts.** The 1 nF / 1.59 MHz figure is
   worked; the ferrite, the `VDBL_RAW` LC, and the front-end networks are not yet sized.
4. **No measurement exists for any of this.** The 80 kHz emission is sourced from §7.4's own
   assertion, not from a near-field probe. Whether the shield and doubler containment achieve
   anything at the rig is unknown until someone measures it, and this revision cannot establish it.
5. **`PILLAR_INTERFERENCE_MM` remains provisional** (2026-08-13 spec), unaffected by this work but
   still gating first-article enclosure fit.
6. **The design review is still unsigned.** This revision adds to what a signature would cover; it
   does not reduce it.

---

## 10. Sequencing

Phase 1 → Phase 2 → Phase 3, in that order and for a structural reason: Phase 2 adds components,
which changes the netlist and the BOM, and Phase 3 routes whatever the netlist finally says. Running
them out of order means routing a board twice.
