"""Generator for hardware/shook/sheets/power.kicad_sch -- Task 4 of
docs/superpowers/plans/2026-08-13-wl-shook.md (.superpowers/sdd/2026-08-13-wl-shook/
task-4-brief.md): the wl-shook power sheet. Every other sheet consumes the eight contract
nets this file must produce (CONTRACT_NETS below) -- net names are a contract, checked
character-for-character by Task 8's future netlist assertions, so a renamed net here makes
a correct schematic look wrong three sheets later.

Modelled directly on ../wl-sync/hardware/gen/gen_breakout_power.py, which does the
identical job (first child sheet of its own project, cell + charger interlock + isolated
supply) for wl-sync's own breakout board: same label-per-pin technique (kicad_sch.py's
Sch.place()/label()/no_connect()/power_flag()), same instance_path_prefix wiring (this
file is a CHILD sheet of the already-committed hardware/shook/shook.kicad_sch, not a
hierarchy root -- see build() below and hardware/gen/kicad_sch.py's own class docstring
for why a child sheet's placed components must NOT default to a self-referential
`(instances (path ...))`).

THIS FILE ALSO REQUIRED BACKPORTING hardware/gen/kicad_sch.py from wl-sync @ 5d9c16a (what
Task 1 vendored) to wl-sync's current @ 4638ba8 -- see that file's own header comment for
the full backport note (its citation, not its vendored content, was corrected at fix round
1 below: the file was already byte-identical to wl-sync @ 4638ba8, the comment just named
the wrong commit).

--------------------------------------------------------------------------------------
FIX ROUND 2 (2026-08-14) -- a controller ruling closed the +5V5 headroom budget by
replacing the LDO, rather than re-arguing the arithmetic around the one fix round 1 kept.
Full reasoning, both primary datasheets, and the complete derivation are in
task-4-report.md's own "Fix round 2" section. Summary:

AP1117-ADJ -> LP2951ACM/NOPB (TI). Fix round 1 honestly reported the worst-case margin as
resting on AP1117-ADJ's own light-load dropout -- a number that had to be read off a
DIFFERENT MANUFACTURER's graph (Anachip, not Diodes Inc, whose own PDF 403'd from every
host across two rounds), because a 1A-class part run at ~1% of its rating has a
BJT-Darlington-style dropout floor that does not shrink toward zero at light load and is
not tabulated there -- that is *why* it had to be read off a curve. LP2951 is a 100mA-class,
MOSFET-pass part whose datasheet TABULATES dropout at both a light-load (100uA) and a
full-rated (100mA) condition -- no graph reading required. See _place_doubler() below for
the wiring (LP2951's own Fig.40 "Adjustable Regulator" application circuit: SHUTDOWN tied to
AGND, SENSE/VTAP left open per the datasheet's own instruction, FEEDBACK to an external
R1/R2 divider exactly as AP1117-ADJ's ADJ pin was) and the output-capacitor ESR fix required
alongside it (R_esr -- see below for why).

TI's CURRENT datasheet for this part (SLVS582L Rev L, revised June 2026) also disclosed
something no search of the classic literature would surface: the plain ordering code used
here can ship with either of two different internal die revisions ("Legacy chip" or "New
chip"), distinguishable only by a reel-label code, not by part number. This sheet's
worst-case margin is computed across BOTH possible dice (Legacy chip's dropout is always the
worse/binding case; each die's own reference-voltage tolerance is used on its own worse side)
rather than assuming either one -- see task-4-report.md for why a newer "-ADJ" ordering
suffix that pins down a single die was considered and not used (a real second-source/
stocking concern for a brand-new ordering code, versus the decades-established plain part).

Everything else on this sheet (Step 1's cell/switch, Step 2's charger interlock, Step 4's
precision reference, the VBUS_DET divider) is UNCHANGED from fix round 1 and was
independently reviewed and confirmed correct there -- not redone here.
--------------------------------------------------------------------------------------
FIX ROUND 1 (2026-08-14) -- a controller ruling changed this sheet's Step 2, not a defect
found in review. Full reasoning, datasheet evidence and the headroom arithmetic are in
task-4-report.md's own "Fix round 1" section, appended after the original implementer's
report rather than replacing it. Summary of what changed and why:

1. CHARGER INTERLOCK. Was "wire SW_CHG_INH to the charger's CE pin" (DIO5508, the one real
   part fix round 0 found with both a leaded package AND a genuine external CE pin).
   Requiring a CE pin at all disqualified both mainstream hand-solderable candidates (TI
   BQ21040 SOT-23-6, Microchip MCP73833/4 MSOP-10) solely for lacking one, forcing a
   single-source part from a small manufacturer -- the wrong trade for a mechanism choice to
   force in a project whose stated goal is decade-scale reproducibility.

   NOW: a P-FET (Q1, AO3401A -- stock `Transistor_FET:AO3401A`, `(extends "TP0610T")`,
   SOT-23) sits in series with VBUS, upstream of the charger, gated by SW_CHG_INH through a
   100k pull-up to VBUS. No power reaches the charger at all when the switch is ON (a
   physically stronger guarantee than trusting one chip's CE decode), any charger becomes
   usable (the charger itself is now BQ21040DBV -- TI, stock
   `Battery_Management:BQ21040DBV`, no custom symbol needed, no CE pin to wire at all), and
   the active-high/active-low polarity trap fix round 0 had to research its way around
   disappears entirely. See _place_charger() below for the full wiring, the body-diode-
   orientation check, and the BQ21040-specific TS/ISET/status wiring.

2. +5V5 HEADROOM BUDGET. Deferred to bring-up at fix round 0; closed on paper here against
   real datasheet numbers (LM2660's own R_OUT spec, AP1117-ADJ's own Vref tolerance and
   dropout behaviour) rather than the LDO's pessimistic 1A-rated dropout, per the brief's
   own instruction. See the on-sheet annotation (_place_annotations()) and
   task-4-report.md for the full arithmetic. Reported honestly rather than massaged: this
   did NOT close with the comfortable margin fix round 0's reviewer expected once AP1117-
   ADJ's own light-load dropout is accounted for, not just the doubler's own sag -- that gap
   is stated on the sheet and in the report, with a concrete bring-up check named to settle
   it, rather than papered over with a false "confirmed" annotation.

Everything else on this sheet (cell/switch Step 1's VBAT gating, doubler/LDO Step 3,
precision reference Step 4, the VBUS_DET divider) is UNCHANGED from fix round 0 and was
independently reviewed and confirmed correct there -- not redone here. Fix round 0's own
part-selection reasoning for those pieces is kept below, unedited.
--------------------------------------------------------------------------------------
PART SELECTION (fix round 0, still current for the doubler and reference) -- one real part
has no stock KiCad symbol and needed one added to hardware/lib/wl-shook.kicad_sym via
hardware/gen/gen_wl_shook_lib.py (LM2660; ADXL354 was Task 3's; DIO5508 was fix round 0's,
REMOVED at fix round 1 -- see above). Full survey and datasheet evidence live in
task-4-report.md; summary of the two decisions still standing:

1. DOUBLER FREQUENCY -- LM2660 (TI SNVS135E), SOIC-8, configured as a POSITIVE VOLTAGE
   DOUBLER (Sec 9.2.2) with FC tied high for the fOSC=80kHz (typ) setting -- the closest
   real, verified number to the design spec's own "~85kHz" carrier estimate found among
   every doubler surveyed (LM2665 160kHz, MAX1682/1683 12/35kHz, TPS60403 250kHz, LM2660's
   OWN low-FC setting 10kHz). 80kHz vs the spec's ~85kHz estimate is a ~6% difference that
   does not move the "~80dB before the LDO's own PSRR counts" argument in any way that
   matters (a 2-pole ~10Hz filter's rejection at 80kHz vs 85kHz differs by a fraction of a
   dB against a ~80dB total). Doubler mode is NOT the datasheet's own default-drawn circuit
   -- it repurposes three pins away from their inverter-application silkscreen names (pin 3
   "GND" becomes the input, pin 5 "OUT" becomes the ground reference, pin 8 "V+" becomes
   the output) -- see gen_wl_shook_lib.py's own LM2660 comment block and _place_doubler()
   below for the full wiring and the bootstrap diode (D1, 1N5817 per the datasheet's own
   recommendation) this mode needs at start-up. Its own R_OUT spec (Table 6.5: TYP 6.5ohm,
   MAX 10ohm @ V+=5V, IL=100mA -- Fig. 3/4 show ~7-8ohm typ at V+=3V, the relevant condition
   here) is what fix round 1's headroom-budget annotation derives against.

2. PRECISION REFERENCE SOURCING -- +3V0REF (REF3030, TI, SOT-23-3) is fed from +5V5, NOT
   directly from VBAT. VBAT sags to 3.0V at the low end of the spec's own stated range; a
   reference regulating to 3.000V needs real headroom above that, which a raw 3.0-4.2V
   battery rail cannot reliably supply at its own low end. +5V5 is always comfortably above
   3.000V + dropout regardless of battery state, so sourcing the reference from there
   (rather than from VBAT) is what keeps the ADXL354's ratiometric sensitivity actually
   stable across the whole discharge curve -- the entire reason this reference rail exists
   in the first place (see design spec Sec 4.1: sensitivity is ratiometric to supply,
   so powering the accelerometer from a sagging rail would make sensitivity track state of
   charge, defeating decision 2's whole premise).

The pedestal divider itself is NOT built here: the net-name contract below has no "PEDESTAL"
or "0V250" entry, and the plan's own Task 6 Step 3 ("the 0.250V pedestal comes from
+3V0REF through a divider into the summing node") assigns building it to the detector
sheet, not this one. This sheet's job re: the pedestal is only to size +3V0REF (REF30E
grade, +-10mA max output) with margin over the ADXL354's own 150uA (part-selection.md
Sec 2.8) plus whatever modest current Task 6's future divider draws -- comfortably true at
more than 10x headroom against any plausible divider.

Run directly: `python3 hardware/gen/gen_shook_power.py` (writes
hardware/shook/sheets/power.kicad_sch). Requires hardware/shook/shook.kicad_sch to already
exist (Task 3's committed output) -- build() reads it to compute this file's real
root+sheet-symbol ancestor path, the same way gen_breakout_power.py does.
"""
from pathlib import Path

from kicad_sch import Sch, find_root_uuid, find_sheet_instance_path, pin_pos, write_project_stub

OUT = Path(__file__).resolve().parent.parent / "shook" / "sheets"
SHOOK_ROOT_SCH = OUT.parent / "shook.kicad_sch"
POWER_SHEETFILE = "sheets/power.kicad_sch"  # exactly as shook.kicad_sch's own (sheet ...)
# block spells its Sheetfile property (gen_shook.py's SHEET_NAMES / f"sheets/{name}.kicad_sch")
# -- find_sheet_instance_path() matches on this literal string.

# ---------------------------------------------------------------------------
# Contract nets (task-4-brief.md, "Interfaces: Produces"). Tasks 5-7 consume these by
# re-emitting the same global-label text; get one of these names wrong and it is exactly
# the "plausible but wrong" failure kicad_sch.py's own module docstring warns about, at the
# sheet-boundary level instead of the pin-resolution level. UNCHANGED at fix round 1 --
# the P-FET interlock rework changes how SW_CHG_INH is driven, not its name or presence.
# ---------------------------------------------------------------------------
CONTRACT_NETS = [
    "VBAT", "+5V5", "+3V0REF", "VBUS", "AGND", "SW_CHG_INH", "CHG_STAT", "VBUS_DET",
]
assert len(CONTRACT_NETS) == 8

# ---------------------------------------------------------------------------
# Footprints -- picked from the part actually being placed, same discipline
# gen_breakout_power.py's own footprint-assignment comment documents.
# ---------------------------------------------------------------------------
FOOTPRINT_R = "Resistor_SMD:R_0603_1608Metric"
FOOTPRINT_C_SMALL = "Capacitor_SMD:C_0603_1608Metric"      # <=100nF class
FOOTPRINT_C_BULK = "Capacitor_SMD:C_1206_3216Metric"        # 10uF class -- one size up
# from wl-sync's own 0805 bulk-cap choice, more comfortably realised in ceramic at 1206
# than 0805 at this project's stated dielectric/voltage margins. STALE REFERENCE REMOVED
# (Task 7): this comment used to justify the size by citing "the doubler's pump/output
# caps" at 47uF, but Phase 2 Task 2 moved those two caps (c_pump, c_out) to
# FOOTPRINT_C_BULK_HV (1210, see below) once their real bias-derated footprint was
# sourced -- this footprint's remaining 47uF-class use no longer exists. What still uses
# FOOTPRINT_C_BULK is the 10uF class only: c_vcell (charger OUT bypass) and c_ldo_out
# (the LDO's own output cap, R9's ESR-zero partner).
#: Doubler reservoir/pump caps. 1210/25V, NOT 1206/16V: spec Sec.3.6 -- a 16V X5R
#: 1206 at VDBL_RAW's ~8.4V bias loses 50-70% of its marked capacitance, so the 47uF
#: reservoir Sec.4.2's LC filter is sized against would really be 15-25uF. Derated
#: on the bias curve, not on the marking. One package size up, still hand-solderable.
FOOTPRINT_C_BULK_HV = "Capacitor_SMD:C_1210_3225Metric"
#: Filter inductor. NOT the small chip-style "1210" (3225Metric, 3.2x2.5mm) originally
#: named here -- Task 7's own MPN search found that every 100uH part in that tiny
#: package measures 3.2-3.5ohm DCR (Murata 82104C 3.5ohm, Coilcraft LPS3015-104MRC
#: 3.4ohm, Murata LQH32PN101MN0L 3.24ohm, all read from DigiKey's parametric data,
#: 2026-09-12), well over the Sec.4.2 budget's 2.0ohm ceiling -- the footprint this
#: constant named could not have hosted any part meeting the DCR this sheet's own
#: comment two lines below requires. THAT finding was correct.
#:
#: What Task 7 did next was not. Having ruled out the small chip package, it jumped
#: straight to L_Bourns_SRR1210A (the GENUINE "1210" power-inductor size, 12x12x10mm,
#: sharing the "1210" digits with the small chip code by coincidence) and picked
#: SRR1210A-101M at 0.135ohm DCR -- 14x more headroom than the 2.0ohm ceiling asked
#: for, paid for in board area: a 12x12mm part is a substantial fraction of the
#: entire Power-corner region (REGION_POWER, gen_shook_pcb.py), and Phase 3 Task 1
#: found empirically that it does not fit there alongside this sheet's own existing
#: content without growing that region by roughly 12mm -- a floorplan-level cost
#: nobody had priced in, because nobody had checked the part against the region it
#: had to fit in. Task 7 skipped the entire middle ground between "3.2-3.5ohm, too
#: high" and "0.135ohm, far more margin than the budget asked for."
#:
#: Re-selected, Phase 3 Task 1 (2026-09-12): Bourns SRN6045TA-101M, DCR 0.456ohm max
#: -- still comfortably inside the 2.0ohm ceiling (costs 4.56mV at 10mA, not 20mV;
#: see the +5V5 HEADROOM BUDGET annotation this sheet already carries) -- in a
#: 6.0 x 6.0 x 4.5mm package, a quarter the footprint area of the SRR1210A and under
#: half its height. Irms 920mA (Isat 1.33A), still ~92x this ~10mA rail's own need.
#: Verified directly, not assumed: against the installed KiCad 10.0.5 library for the
#: footprint (Inductor_SMD.pretty contains L_Bourns_SRN6045TA.kicad_mod, whose own
#: descr field cites Bourns's own SRN6045TA datasheet URL directly) and against
#: DigiKey's own listing for the electrical/lifecycle data (2026-09-12: DCR 456mOhm,
#: Irms 920mA, Isat 1.33A, 6.00x6.00x4.50mm, Active, 39,634 in stock -- not taken
#: from a search-result summary). See _place_doubler()'s own MIDDLEBROOK comment,
#: below, for the damping consequence of this change -- favourable, and not the
#: reason it was made.
FOOTPRINT_L = "Inductor_SMD:L_Bourns_SRN6045TA"
FOOTPRINT_DIODE = "Diode_SMD:D_SOD-123"   # B5817W (Good-Ark Semiconductor) -- SOD-123. The BOM
# used to read "1N5817", which is the DO-41 AXIAL generic and does not fit this
# land pattern (procurement-check.md finding 1). Verified against the part's own
# datasheet package drawing on 2026-08-17: https://goodarksemi.com/docs/datasheets/schottky_rectifiers/B581xW.pdf
# SOD-123 is comfortably rated for the small bootstrap current D1 actually carries (charging
# a 47uF cap at start-up), well under B5817W's own 1.0A IFM rating.
FOOTPRINT_CONN2 = "Connector_JST:JST_PH_S2B-PH-K_1x02_P2.00mm_Horizontal"
FOOTPRINT_USB_C = "Connector_USB:USB_C_Receptacle_GCT_USB4125-xx-x_6P_TopMnt_Horizontal"
FOOTPRINT_SW_DPDT = "Button_Switch_THT:SW_CK_JS202011CQN_DPDT_Straight"
FOOTPRINT_SOIC8 = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"                    # LM2660, and as
# of fix round 2, LP2951ACM/NOPB too -- both real 8-pin SOIC parts sharing one land pattern.
# KiCad's own stock LP2951-5.0_SOIC symbol's Footprint property already names exactly this
# lib id (confirmed by inspection of Regulator_Linear.kicad_sym), so no new footprint constant
# was needed for the swap (AP1117-ADJ's own FOOTPRINT_SOT223 is retired below -- nothing else
# on this sheet used it).
FOOTPRINT_SOT23_3 = "Package_TO_SOT_SMD:SOT-23"                            # REF3030 and,
# as of fix round 1, Q1 (AO3401A) -- two unrelated parts sharing one 3-pin SOT-23 land
# pattern. KiCad's own stock AO3401A symbol's Footprint property already names exactly
# this lib id (confirmed by inspection of Transistor_FET.kicad_sym), not assumed.
FOOTPRINT_SOT23_6 = "Package_TO_SOT_SMD:SOT-23-6"                          # BQ21040DBV,
# fix round 1 -- KiCad's own stock BQ21040DBV symbol's Footprint property already names
# exactly this lib id too. Both this and FOOTPRINT_SOT23_3 already live in the registered
# Package_TO_SOT_SMD library (hardware/shook/fp-lib-table), so fix round 1 needed no
# fp-lib-table edit at all -- only two new sym-lib-table entries (Battery_Management,
# Transistor_FET), since neither BQ21040DBV nor AO3401A needed a hand-authored symbol.

#: USB-line common-mode choke, 2-line. Device:L_Coupled is 4 pins against this
#: footprint's 4 pads. NOTE the library spelling: "L_CommonMode_", not
#: "L_CommonModeChoke_" -- both prefixes exist in Inductor_SMD and only the
#: WE-SL5 parts use the longer one. Confirmed directly against the installed KiCad
#: 10.0.5 libraries (Task 6): Inductor_SMD.pretty contains L_CommonMode_Wuerth_WE-SL2
#: (this footprint) but no L_CommonModeChoke_Wuerth_WE-SL2 at all.
FOOTPRINT_CMC = "Inductor_SMD:L_CommonMode_Wuerth_WE-SL2"
#: TVS, SMA -- larger than the signal diodes on purpose; this one takes the surge.
#: The symbol is Device:D_TVS. There is no D_TVS in the Diode library (confirmed
#: directly against Diode.kicad_sym, Task 6) -- it lives in Device.kicad_sym instead,
#: alongside L_Coupled above.
FOOTPRINT_TVS = "Diode_SMD:D_SMA"

#: TVS standoff and clamp window (Task 6, spec Sec.4.5). STANDOFF must sit above the
#: USB-C rail's own tolerance so the part never conducts while charging; CLAMP_MAX must
#: sit below U1's (BQ21040DBVR) absolute-maximum IN voltage. A part chosen on one end of
#: this window only looks like protection -- Task 7 picks the real TVS MPN and confirms
#: its own datasheet clamp figure actually falls inside this window.
#:
#: STANDOFF: USB Power Delivery Specification (USB-IF) Table 7.4.3 defines "vSafe5V" --
#: the default, non-negotiated USB VBUS condition this board actually uses (J2's own
#: CC1/CC2 are 5.1k-to-AGND, i.e. a plain 5V sink advertisement, no PD negotiation --
#: see _place_charger() below) -- as 4.75-5.5V. 5.5V is therefore the real upper bound
#: VBUS can sit at without the TVS conducting, not a rounded guess.
#: CLAMP_MAX: TI SLUSCE2D (bq21040 datasheet, "APRIL 2016 - REVISED JANUARY 2019", the
#: same document and revision already cited in gen_shook_indicators.py:302 for this same
#: part), Sec.7.1 "Absolute Maximum Ratings", row "Input voltage / IN (with respect to
#: VSS)": MIN -0.3V, MAX 30V. Retrieved via DigiKey's datasheet API this session and read
#: in full. 20V leaves ~33% margin under that 30V figure for the eventually-chosen TVS
#: part's own clamping-voltage tolerance and any additional rise under peak surge current
#: (dynamic resistance) -- comfortably above what any real >=5.5V-standoff SMA-class TVS
#: actually clamps at (commodity 5.0-6.0V-standoff parts in this class clamp in the
#: 9-13V range), so the window is real, not a hairline fit against 30V.
TVS_STANDOFF_V = 5.5    # V -- USB-PD vSafe5V upper bound (USB-IF spec Table 7.4.3)
TVS_CLAMP_MAX_V = 20.0  # V -- margin below U1's 30V abs-max IN (TI SLUSCE2D, Sec.7.1)

# ---------------------------------------------------------------------------
# Layout grid -- every coordinate an exact multiple of 1.27mm (KiCad's schematic
# connection grid), same GRID() helper and reasoning as gen_breakout_power.py's own.
# ---------------------------------------------------------------------------
G = 1.27


def GRID(v: float) -> float:
    return round(round(v / G) * G, 2)


SAT_DX = GRID(38.1)   # satellite horizontal offset from its own stage anchor
SAT_DY = GRID(20.32)  # satellite vertical offset (row spacing for stacked satellites)

# Stage anchor coordinates -- one (X, Y) per placed connector/switch/IC; every satellite
# passive is placed at a fixed offset from its own stage's anchor by the helper functions
# below, matching gen_breakout_power.py's own anchor-coordinate convention.
X_J1, Y_J1 = GRID(20), GRID(20)            # JST-PH cell connector
X_SW1, Y_SW1 = GRID(20), GRID(90)          # DPDT power switch (both poles, same ref)

X_J2, Y_J2 = GRID(110), GRID(20)           # USB-C receptacle
X_CC, Y_CC = GRID(110), GRID(70)           # CC1/CC2 5.1k resistors (stacked)
X_CMC, Y_CMC = X_J2, Y_CC + 2 * SAT_DY     # Task 6: CM choke, own row below the CC/
# bypass-cap column -- NOT at X_J2+SAT_DX (the brief's own illustrative coordinate),
# which lands within 1.27mm of X_Q1 at the same Y and would overlap it. This row (Y_CC
# + 2*SAT_DY) sits clear of c_vbus_in (Y_CC+SAT_DY) above and VBUS_DET (Y=130) below --
# confirmed by rendering this sheet to SVG and inspecting it (Task 6 self-review), same
# discipline Task 4's own satellite-collision fixes used.
X_TVS, Y_TVS = X_CMC + SAT_DX, Y_CMC       # Task 6: TVS, one column right of the choke
X_Q1, Y_Q1 = GRID(150), GRID(20)           # Q1 (AO3401A) -- the VBUS interlock P-FET,
# fix round 1, sitting between the USB-C connector and the charger to match the real
# current path: connector -> Q1 -> charger, not connector -> charger with Q1 off to one side.
X_U_CHG, Y_U_CHG = GRID(220), GRID(60)     # BQ21040DBV charger -- X=220, not 180, so its
# own left-satellite column (X_U_CHG - SAT_DX = 181.9) clears Q1's own satellite column
# (X_Q1 = 150) by a full SAT_DX-scale gap; found necessary by rendering this sheet to SVG
# and inspecting it (fix round 1 self-review): at X_U_CHG=180 the TS-bias resistor (R4,
# a satellite of U_CHG) and the gate pull-up resistor (R3, a satellite of Q1) landed on
# top of each other, since 180-38.1=141.9 sits almost exactly on top of Q1's own X=150.

X_U_DBL, Y_U_DBL = GRID(280), GRID(20)     # LM2660 doubler
X_D1, Y_D1 = GRID(280), GRID(90)           # bootstrap Schottky
X_U_LDO, Y_U_LDO = GRID(360), GRID(20)     # LP2951ACM/NOPB (fix round 2 -- was AP1117-ADJ)

X_U_REF, Y_U_REF = GRID(440), GRID(20)     # REF3030

X_VBUSDET, Y_VBUSDET = GRID(180), GRID(130)  # VBUS_DET divider

# Text notes -- Sch.text() has no justify option (kicad_sch.py's own default is centred,
# unlike label()'s explicit "justify left"), so X_NOTE below is a CENTRE point, not a left
# edge. Placed well right of X=0 so that even this file's longest line (~80 characters,
# roughly 150-160mm wide at 1.27mm font) stays fully on-page in both directions --
# confirmed by rendering and re-checking (see task-4-report.md self-review) after an
# earlier draft centred on X=20 ran the first ~40% of every line off the left edge of the
# page.
X_NOTE, Y_NOTE0 = GRID(180), GRID(150)
NOTE_DY = GRID(3.81)

X_PWRFLAG0, Y_PWRFLAG = GRID(20), GRID(320)  # well clear of the note block above
PWRFLAG_DX = GRID(25.4)


def two_pin(sch, libname, symname, ref_prefix, value, x, y, net1, net2, footprint="", extra_props=None):
    """Place a 2-pin part between two labeled nets -- local copy of the same helper
    gen_mule.py/gen_breakout_power.py each carry (kicad_sch.py is this project's shared
    machinery, not gen_breakout_power.py itself; see hardware/README.md).

    TASK 9 (BOM lock): every Device:R placed through this helper gets a structured
    "Tolerance" property of "1%" by default -- this sheet's own resistor choices (the
    LDO feedback divider R1/R2, the VBUS_DET divider, TS_BIAS, ISET, the CC1/CC2 sink-
    advertisement pair, the Q1 gate pull-up, the CHG_STAT pull-up, the ESR resistor) are
    all E96 values, matching this project's project-wide 1% resistor discipline (stated
    explicitly, e.g., "R1=34.8k/R2=10.0k (E96): +5V5 = Vref*4.48" in this file's own
    annotation text) -- but until this task, that discipline lived only in comments and
    on-sheet text, not in a field `kicad-cli sch export bom` can emit. A caller-supplied
    `extra_props["Tolerance"]` would override this default (no call site on this sheet
    does). Device:C does NOT get a Tolerance default the way Device:R does -- most of
    this sheet's capacitors are bypass/bulk-storage, where a manufacturing tolerance
    number would be invented rather than sourced. CORRECTED (Task 7): this docstring
    used to claim Tolerance is "intentionally NOT added to any Device:C here" at all,
    which Phase 2 Task 2 made false the moment it added Tolerance "20%" to c_pump/c_out
    (the doubler's pump/reservoir caps, spec Sec.3.6 -- their bias-derated X5R value
    only means something alongside the manufacturing tolerance that bounds it) via
    `extra_props`, exactly the caller-supplied-override path described above. The
    claim now holds only for this sheet's *undifferentiated* bypass caps (c_vbus_in,
    c_vin, c_in, c9, c10...); c_pump/c_out (Task 2) and c_dbl (Task 3, spec Sec.4.2)
    are precision-enough that Tolerance is sourced and asserted on the BOM.
    """
    if libname == "Device" and symname == "R":
        extra_props = {"Tolerance": "1%", **(extra_props or {})}
    ref = sch.next_ref(ref_prefix)
    pins = sch.place(libname, symname, ref, value, x, y, footprint=footprint, extra_props=extra_props)
    x1, y1 = pin_pos(x, y, pins["1"])
    sch.label(net1, x1, y1)
    x2, y2 = pin_pos(x, y, pins["2"])
    sch.label(net2, x2, y2)
    return ref


def _place_cell_and_switch(sch, refs):
    """Step 1: one protected Li-ion cell on a JST-PH connector, DPDT power switch.

    The cell's own raw terminal (VCELL, local -- not a contract net) feeds the charger's
    OUT pin directly and switch pole 1's common: the cell sits ON the charger, and the
    switch is DOWNSTREAM of it, exactly as the brief specifies -- charging works with the
    box switched off, because nothing in the charge path (J1 -> U_CHG's OUT pin) passes
    through the switch at all.

    Pole 1 (unit 1) gates VCELL -> VBAT (the contract net every regulator downstream reads
    from): common=VCELL, one throw=VBAT, the other throw left open (a DPDT used as a plain
    ON/OFF switch uses one throw per pole; the second throw is simply unconnected).

    Pole 2 (unit 2) is the interlock (spec Sec 5.3, brief Step 2) -- REWIRED at fix round 1
    for the P-FET interlock (see module docstring and _place_charger() below). SW_CHG_INH
    is now Q1's GATE node, not a charger CE pin, and a P-FET high-side switch needs its
    gate referenced to ITS OWN source (VBUS_F as of Task 6/spec Sec.4.5 -- see
    _place_charger() below; VBUS itself before that), not to the battery-referenced
    AGND/VCELL swing the old CE-drive scheme used -- so the two throws swap roles from
    fix round 0:

        common=SW_CHG_INH, one throw=AGND (switch OFF position), the other
        throw=open/no_connect (switch ON position).

    Switch OFF: common connects to the AGND throw -> SW_CHG_INH is pulled hard to AGND ->
    Q1's Gate sits far below its Source (VBUS_F) -> Vgs strongly negative -> Q1 ON ->
    charging proceeds. Switch ON: common connects to the OPEN throw -> nothing pulls
    SW_CHG_INH down any more, so _place_charger()'s own 100k pull-up (SW_CHG_INH to VBUS,
    unmoved by Task 6 -- see that function's own docstring) wins by default ->
    Vgs~0V -> Q1 OFF -> no power reaches the charger at all. This is the whole interlock,
    built from ordinary switch contacts plus one resistor: no logic, nothing to trust beyond
    a mechanical DPDT actuator moving both poles together and a resistor holding a defined
    default state when the switch contact isn't overriding it.

    SWITCH THROW PAIRING IS NOW DOCUMENTED AND CORRECT (2026-09-12). This block used to say
    the pairing was unverified and that the C&K datasheet 403s on every fetch, making it "a
    physical-sample question, not a documents one". The 403 was real for ckswitches.com and
    Littelfuse, but not universal -- the JS Series datasheet was obtained from the Octopart
    mirror (datasheet.octopart.com/JS202011CQN-ITT-datasheet-13385845.pdf), and its CIRCUIT
    DIAGRAM answers the question outright:

        commons are terminals 2 and 5; the two shorting bars span 1-2 and 4-5 in position 1,
        so the co-actuated throw pairs are {1,4} and {3,6}.

    That is exactly what Switch:SW_DPDT_x2 assumes and exactly how this function wires it,
    so VBAT and the interlock's default-safe state do change together on one actuator
    motion, as intended:
        position 1 -> pole1 2-1: VCELL->VBAT (POWER ON);  pole2 5-4: open -> SW_CHG_INH
                      floats -> pulled up -> Q1 OFF -> NO CHARGING
        position 2 -> pole1 2-3: open (POWER OFF);        pole2 5-6: AGND -> Q1 ON ->
                      CHARGING ALLOWED

    WHAT IS STILL OPEN is narrower, and is a FOOTPRINT question rather than a schematic one:
    the datasheet's PCB hole-layout drawing gives the mechanical pattern (2.5mm x 3.3mm,
    6 x 0.9mm, matching SW_CK_JS202011CQN_DPDT_Straight exactly) but NUMBERS NO HOLE, so it
    cannot confirm that KiCad's pad numbering maps to C&K's physical terminal numbering.
    KiCad puts pad 4 at the bottom row's right and pad 6 at its left; the circuit diagram
    reads 4->6 left to right. If that is a real mirror rather than a drawing-view
    difference, the nets land mirrored on the board and the interlock inverts after all.
    Task 14 acceptance check 8 (switch ON + USB in -> charge current must be zero) tests the
    ASSEMBLED board and therefore still catches that, which is why it remains the gate.
    """
    refs["cell_conn"] = []
    refs["switch"] = []

    j1_ref = sch.next_ref("J")
    j1_pins = sch.place(
        "Connector_Generic", "Conn_01x02", j1_ref, "Battery cell (JST-PH)",
        X_J1, Y_J1, footprint=FOOTPRINT_CONN2,
        extra_props={"MPN": "S2B-PH-K-S(LF)(SN)", "Manufacturer": "JST"},
    )
    x, y = pin_pos(X_J1, Y_J1, j1_pins["1"])
    sch.label("VCELL", x, y)
    x, y = pin_pos(X_J1, Y_J1, j1_pins["2"])
    sch.label("AGND", x, y)
    refs["cell_conn"].append(j1_ref)

    sw1_ref = sch.next_ref("SW")
    # Pole 1: B(2)=common=VCELL, A(1)=VBAT, C(3)=open (unused throw).
    p1_pins = sch.place(
        "Switch", "SW_DPDT_x2", sw1_ref, "Power (DPDT)",
        X_SW1, Y_SW1, unit=1, footprint=FOOTPRINT_SW_DPDT,
        extra_props={"MPN": "JS202011CQN", "Manufacturer": "C&K"},
    )
    x, y = pin_pos(X_SW1, Y_SW1, p1_pins["2"])
    sch.label("VCELL", x, y)
    x, y = pin_pos(X_SW1, Y_SW1, p1_pins["1"])
    sch.label("VBAT", x, y)
    x, y = pin_pos(X_SW1, Y_SW1, p1_pins["3"])
    sch.no_connect(x, y)

    # Pole 2: B(5)=common=SW_CHG_INH, A(4)=open (switch-ON -> Q1 OFF via the pull-up in
    # _place_charger()), C(6)=AGND (switch-OFF -> Q1 ON) -- see docstring above for the
    # fix-round-1 swap (fix round 0 used A(4)=AGND, C(6)=VCELL, driving a charger CE pin
    # directly instead of a P-FET gate referenced to VBUS).
    p2_y = Y_SW1 + SAT_DY
    p2_pins = sch.place(
        "Switch", "SW_DPDT_x2", sw1_ref, "Power (DPDT)",
        X_SW1, p2_y, unit=2, footprint=FOOTPRINT_SW_DPDT,
        extra_props={"MPN": "JS202011CQN", "Manufacturer": "C&K"},
    )
    x, y = pin_pos(X_SW1, p2_y, p2_pins["5"])
    sch.label("SW_CHG_INH", x, y)
    x, y = pin_pos(X_SW1, p2_y, p2_pins["4"])
    sch.no_connect(x, y)
    x, y = pin_pos(X_SW1, p2_y, p2_pins["6"])
    sch.label("AGND", x, y)
    refs["switch"].append(sw1_ref)


def _place_charger(sch, refs):
    """Step 2: USB-C sink (5.1k on each CC pin, no PD negotiation), the VBUS interlock
    P-FET (Q1), and the BQ21040DBV charger, programmed to ~500mA.

    FIX ROUND 1 REWRITE (module docstring, item 1): the interlock now gates VBUS upstream
    of the charger with a P-FET instead of driving the charger's own CE pin. This function
    places Q1 and its pull-up FIRST (between the USB-C connector and the charger, matching
    the real current path), then the charger itself downstream of Q1's Drain on a new local
    net (VBUS_CHG), not directly on raw VBUS any more.

    Q1 (AO3401A, stock Transistor_FET:AO3401A -- `(extends "TP0610T")`, confirmed via the
    real AOSMD datasheet: SOT-23, Vgs(th) -0.5 to -1.3V, RDS(on) MAX 60mOhm @ Vgs=-4.5V,
    ID -4A continuous, VDS -30V, VGS +-12V -- all comfortable margin over this circuit's
    worst case: ~500mA charge current, Vgs swinging 0 to ~-5.25V, VDS never exceeding
    VBUS_F itself, which is raw VBUS less only the CM choke's own small DC drop, Task 6):
        Source(2) = VBUS_F    (Task 6/spec Sec.4.5 -- the CM-choke-filtered rail; still
                                the permanent, upstream-of-Q1 rail, now downstream of that
                                choke rather than raw VBUS itself)
        Drain(3)  = VBUS_CHG  (the switched, downstream rail -- charger's own VIN)
        Gate(1)   = SW_CHG_INH

    BODY DIODE ORIENTATION, checked rather than assumed. A P-channel MOSFET's intrinsic
    body diode has its anode at DRAIN and cathode at SOURCE (body/substrate is N-type,
    tied to Source per standard discrete construction; the body-drain junction is a
    P-type-drain/N-type-body diode, forward-biased when Drain > Source, conducting
    Drain-to-Source -- the opposite of the "always leaks" orientation a reversed placement
    would give). With Source=VBUS_F (Task 6 -- the CM-choke-filtered, still-higher supply-
    side node) and Drain=VBUS_CHG (a node that, in this circuit, can only ever be charged UP
    TO VBUS_F through Q1 itself or bleed down through the charger's own input impedance --
    nothing here can drive it above VBUS_F), the body diode is never forward-biased in the
    direction that would leak charge current
    around Q1 while it is OFF. Reversing Source/Drain would defeat the whole interlock via
    the body diode alone, silently, with ERC saying nothing about it (a MOSFET's body diode
    is baked into its symbol, not a separate component ERC could flag as backwards) --
    exactly the class of "plausible but wrong" failure this project's tooling exists to
    avoid, which is why this reasoning is spelled out rather than left as "Source here,
    Drain there."

    R(100k), SW_CHG_INH to VBUS (unmoved by Task 6 -- deliberately still VBUS, not VBUS_F;
    see that task's own hazard note): Q1's gate pull-up. Default-safe: with nothing pulling
    SW_CHG_INH down (switch ON, per _place_cell_and_switch()'s pole 2), this resistor holds
    Gate~=VBUS, and Source (VBUS_F, Task 6) sits within a few mV of VBUS at this resistor's
    own ~50uA pull-up current across the CM choke's own small DCR -- so Gate~=Source still
    holds -> Vgs~0V -> Q1 OFF -> VBUS_CHG=0V -> no power reaches the charger at all, which is
    the stronger guarantee the module docstring describes. When the switch pulls SW_CHG_INH
    to AGND instead (switch OFF), this resistor's own ~50uA (5V/100k) is negligible next to
    the charge current Q1's channel itself carries once ON.

    CE POLARITY TRAP: GONE. There is no enable pin to wire at all any more -- BQ21040DBV
    charges whenever it sees power on VIN, unconditionally, which is exactly what makes
    interrupting VBUS upstream of it a complete interlock rather than something that also
    has to get an IC's own active-high-vs-active-low convention right.

    WHAT THE INTERLOCK DOES NOT COVER (spec Sec 5.4, brief Step 2): plugging a USB cable in
    bonds this board's ground to mains earth through the VBUS return the instant the
    connector mates, whether or not Q1 is conducting -- Q1 stops CURRENT, it does not and
    cannot stop that galvanic path. Nothing on this board catches that. STILL TRUE, UNCHANGED
    IN KIND, after Task 6 fix round 1 gave the return its own net (VBUS_RTN, see the CM
    choke's own placement comment below): the bond now runs through winding B's own DCR (a
    real but small resistance, tens of milliohms) instead of a dead-short trace, which is a
    change in DEGREE, not in KIND -- AGND is still directly, resistively committed to
    whatever the cable's own ground is doing the instant the connector mates, exactly the
    galvanic path this paragraph describes and exactly what spec Sec.5.4 already accepts as
    residual. VBUS_DET (see _place_vbus_det() below) taps raw VBUS UPSTREAM of Q1 for exactly
    this reason -- it must read "cable in" even while Q1 blocks charging -- and drives the
    USB-CONNECTED indicator on the Task 7 sheet; that indicator is the ONLY defence against a
    cable left plugged in without charging.
    """
    refs["cc_r"] = []

    j2_ref = sch.next_ref("J")
    j2_pins = sch.place(
        "Connector", "USB_C_Receptacle_PowerOnly_6P", j2_ref, "USB-C (power only)",
        X_J2, Y_J2, footprint=FOOTPRINT_USB_C,
        extra_props={"MPN": "USB4125-GF-A", "Manufacturer": "GCT"},
    )
    # FIX ROUND 1 (Task 6 coordinator ruling, post-review): J2's own GND pins (A12/B12) and
    # shell (SH) moved OFF AGND onto a new net, VBUS_RTN -- the cable-side return conductor,
    # now electrically distinct from the board's own internal AGND. This is what makes the
    # CM choke below a REAL common-mode choke rather than a single-winding inductor: a CM
    # choke needs BOTH conductors of the pair (VBUS and its return) threaded through it, and
    # before this fix round there was no second, electrically distinct conductor to thread --
    # see this same function's own "USB-C INPUT FILTERING" comment block, just below, for
    # the full reasoning and why the original round-1 "leave winding B unused" choice was
    # wrong, not merely incomplete. VBUS keeps its own identity (still the net at J2's own
    # VBUS pins, per this task's stated interface); only the RETURN side gets the new name.
    j2_map = {
        "A9": "VBUS", "B9": "VBUS", "A12": "VBUS_RTN", "B12": "VBUS_RTN", "SH": "VBUS_RTN",
        "A5": "CC1", "B5": "CC2",
    }
    for num, net in j2_map.items():
        x, y = pin_pos(X_J2, Y_J2, j2_pins[num])
        sch.label(net, x, y)
    refs["j2"] = j2_ref

    # 5.1k sink-advertisement resistors, CC1/CC2 to VBUS_RTN (fix round 1 -- WAS AGND).
    # CC1/CC2 are cable-side terminations: a CC pulldown advertises current capability by
    # presenting 5.1k between the CC pin and the SAME local ground the connector's own GND
    # pins present to the host, which is now VBUS_RTN, not the board's internal AGND -- the
    # host reads CC relative to ITS OWN ground, reached via the cable's return conductor
    # (VBUS_RTN), not through winding B. Referencing AGND instead would put the DC drop
    # winding B develops under charge current (a few tens of mV at the ~500mA ISET
    # programs, see the choke's own comment below) directly into the CC measurement,
    # perturbing exactly the signal a host uses to decide how much current it may supply --
    # a real, if small, correctness defect, not just a style preference. This is the answer
    # to the coordinator's own "work it out and say why."
    r_cc1 = two_pin(sch, "Device", "R", "R", "5.1k", X_CC, Y_CC, "CC1", "VBUS_RTN", footprint=FOOTPRINT_R)
    r_cc2 = two_pin(sch, "Device", "R", "R", "5.1k", X_CC + SAT_DX, Y_CC, "CC2", "VBUS_RTN", footprint=FOOTPRINT_R)
    refs["cc_r"] += [r_cc1, r_cc2]

    # USB entry bypass, raw VBUS to VBUS_RTN (fix round 1 -- WAS AGND). Stays upstream of Q1
    # AND upstream of both choke windings, right at the connector. Referencing VBUS_RTN
    # rather than AGND here for the same reason the TVS below must: a cap from VBUS straight
    # to the board's internal AGND would bypass BOTH windings in parallel with the choke
    # itself, shorting out its common-mode impedance at any frequency where 1uF's own
    # impedance (well under 1ohm above a few hundred kHz) undercuts it -- defeating the part
    # this task exists to add, silently, the same class of "looks like protection, isn't"
    # trap the TVS window's own reasoning warns about.
    c_vbus_in = two_pin(sch, "Device", "C", "C", "1uF", X_CC, Y_CC + SAT_DY, "VBUS", "VBUS_RTN", footprint=FOOTPRINT_C_SMALL)
    refs["vbus_in_c"] = c_vbus_in

    # USB-C INPUT FILTERING (Task 6, spec Sec.4.5). Safe here specifically because Sec.5.3's
    # interlock makes charging-while-measuring physically impossible -- the device is not
    # measuring when this connector is energized.
    #
    # This does NOT close Sec.5.4's residual: plugging the cable in bonds ground through the
    # VBUS return whether or not current flows. That stays open and accepted. Do not let a
    # later reader mistake this block for the fix.
    #
    # FIX ROUND 1 (post-review ruling): a common-mode choke needs BOTH conductors of the
    # pair threaded through it -- one winding on the line, one on its return -- or it is not
    # actually doing common-mode rejection, regardless of what part sits in the footprint.
    # The original round used only winding A (VBUS -> VBUS_F) and left winding B unconnected
    # because AGND was the only ground net in scope and threading it through a second
    # winding looked like a bigger, unauthorized architecture change. The reviewer's ruling:
    # do it anyway, correctly scoped -- J2's own GND pins (A12/B12) and shell (SH) move off
    # AGND onto a new net, VBUS_RTN (see j2_map above), and winding B goes between VBUS_RTN
    # and AGND. AGND remains the single, unified board reference; VBUS_RTN is not a second
    # reference, it is the cable-side name for the same node, reached from AGND through
    # winding B's own small DCR. See that winding's own placement below for the full
    # before/after electrical argument (DC bonding, dot convention, CC1/CC2, current rating).
    assert TVS_STANDOFF_V and TVS_CLAMP_MAX_V, "Step 3 was skipped -- see FOOTPRINT_TVS"

    # TVS first, right at the connector, clamping the PAIR (VBUS to VBUS_RTN) ahead of both
    # windings -- fix round 1: was VBUS-to-AGND. A surge arrives on the pair it was coupled
    # onto (VBUS and the cable's own return, now VBUS_RTN) and has to be shunted across that
    # SAME pair; clamping to AGND instead would route the surge current back through winding
    # B to reach the clamp, adding that winding's own impedance (small at DC, real at the
    # fast edge rates a surge/ESD event actually has) into the protection path for no
    # reason, and would present the clamp's own let-through voltage as an ADDITIONAL offset
    # between VBUS_RTN and AGND on top of whatever winding B itself drops. Clamping directly
    # across the pair it arrives on avoids both problems -- the TVS sees the full surge
    # rather than one already softened (or routed the wrong way) by an inductor.
    #
    # MPN (fix round 1 -- was deferred to Task 7; added now per the coordinator's ruling
    # that the suite must end green, i.e. every non-passive needs an orderable part number).
    # SMAJ6.0A-13-F (Diodes Incorporated), unidirectional SMA TVS. Verified against the real
    # manufacturer datasheet (Diodes Inc DS19005 Rev. 19-2, October 2021,
    # https://www.diodes.com/assets/Datasheets/SMAJ5.0CA-SMAJ200CA.pdf, retrieved via
    # DigiKey this session and read in full, not taken from the search-result summary),
    # Electrical Characteristics table, SMAJ6.0(C)A row: VRWM (reverse standoff) = 6.0V,
    # Max. Clamping Voltage VC = 10.3V @ IPP = 38.8A (8/20us), UNI- marking "HG" (Note 8:
    # the plain "A" suffix with no "C" is the unidirectional version -- this is that one,
    # not SMAJ6.0CA). 6.0V is the smallest standard standoff step at or above this design's
    # own 5.5V floor (the next step down, SMAJ5.0A at 5.0V, does not clear it); 10.3V clamp
    # sits comfortably inside the <=20V ceiling with room to spare. DigiKey part
    # 768799 / SMAJ6-0A-13-F, 203,874 in stock, Active, not discontinued or EOL at search
    # time.
    #
    # RE-VERIFIED, NOT REPLACED (Task 7): re-queried DigiKey 2026-09-12 rather than
    # trusting the figures above unchanged -- still Active, still 203,874 in stock (the
    # exact count above, unchanged since Task 6's own check), qty-1 price $0.53
    # (SMAJ6.0A-FDICT-ND, cut tape). No substitution warranted; procurement-check.md
    # carries the full evidence row.
    #
    # KNOWN COSMETIC RENDERING OVERLAP, NOT FIXED (same class as U3's own note in
    # _place_doubler() above): D_TVS's pin 1 (A1, at local x=-3.81) is a LEFT-side pin, and
    # kicad_sch.py's own label() always left-justifies text starting exactly at the pin's
    # tip regardless of which side of the body that pin is on -- correct for a right-side
    # pin, where the text runs away from the body, backwards for a left-side one, where it
    # runs back INTO the body instead. This is the exact defect _place_doubler() already
    # names for U3 (LP2951); Q1's own Gate/pin-1 label ("SW_CHG_INH", pre-existing, fix
    # round 1) shows the identical overlap for the identical reason -- confirmed by
    # rendering this sheet to SVG and inspecting it (Task 6 self-review), not new here.
    # The CM choke's own pins 1 and 3 below (both left-side, fix round 1's winding B now
    # labels pin 3 too, where it used to be a plain no_connect mark) show the same mild
    # overlap, now against the choke's own "CM choke (USB)" Value text as well. Wiring
    # correctness does not depend on this rendering -- confirmed independently via the
    # exported netlist (task-6-report.md) -- so, matching that same precedent, this is named
    # rather than worked around: fixing it means either patching the vendored kicad_sch.py
    # (required to stay byte-identical to wl-sync's copy) or hand-picking per-symbol label
    # offsets this generator has no mechanism for.
    d_tvs = two_pin(sch, "Device", "D_TVS", "D", f"TVS {TVS_STANDOFF_V}V",
                    X_TVS, Y_TVS, "VBUS", "VBUS_RTN",
                    footprint=FOOTPRINT_TVS,
                    extra_props={"MPN": "SMAJ6.0A-13-F", "Manufacturer": "Diodes Incorporated"})
    refs["tvs"] = d_tvs

    cmc_ref = sch.next_ref("L")
    cmc_pins = sch.place(
        "Device", "L_Coupled", cmc_ref, "CM choke (USB)",
        X_CMC, Y_CMC, footprint=FOOTPRINT_CMC,
        extra_props={"I_rated_min": "500mA", "MPN": "744224",
                     "Manufacturer": "Wurth Elektronik"},
    )
    # I_rated_min IS THE SELECTION CRITERION, SO IT GOES ON THE BOM. Like L2's and FB1's
    # DCR_max, this part is chosen on a parameter that is not its headline value: once the
    # Task 6 fix round threaded the USB return through winding {2,3}, that winding carries
    # the FULL ~500mA ISET charge current (see this function's own ISET note below) as its return
    # path, not the leakage a signal-line choke is normally sized for. A substitution made
    # on inductance or common-mode impedance alone can be a part that saturates or
    # overheats on every charge cycle. procurement-check.md recorded the criterion from
    # Task 7 onward but nothing carried it to the artifact a purchaser reads -- added here
    # (final whole-branch review, 2026-09-12) so the limit ships with the part, and
    # exported by hardware/README.md's BOM recipe alongside DCR_max.
    # MPN (Task 7): Wurth Elektronik 744224, WE-SL2 SMT Common Mode Line Filter --
    # the exact series this footprint is named after (Inductor_SMD:L_CommonMode_
    # Wuerth_WE-SL2). Verified against the manufacturer's own datasheet ("WE-SL2 SMT
    # Common Mode Line Filter", order code 744224, Rev 007.003, dated 2023-04-12,
    # retrieved via DigiKey this session and read in full): Rated Current I_R = 1200mA
    # max (@ deltaT=40K) -- comfortably above the ~500mA USB charge current this
    # winding now carries with margin, the criterion this fix round added for Task 7
    # to check. DC Resistance R_DC = 0.13ohm max, Rated Voltage 80V, Filter Type
    # "Power, Signal Line" (this specific SKU, not just the series in general, is
    # explicitly rated for a power line, matching this use). AEC-Q200 Grade 1,
    # Active, 14,185 in stock at DigiKey 2026-09-12.
    #
    # PIN-TO-WINDING MAPPING, CORRECTED (Task 7) -- THE REAL PART DOES NOT WIND THE WAY
    # THE ABSTRACT SYMBOL DRAWS IT. Confirmed directly against three independent
    # sources, not assumed: (1) Device.kicad_sym's own L_Coupled geometry -- pins 1/3
    # sit on the symbol's LEFT at y=+2.54/-2.54 respectively, pins 2/4 on the RIGHT at
    # the SAME two y-values, so the symbol's OWN ARTWORK draws one coil linking 1-2
    # (both at y=+2.54) and a second linking 3-4 (both at y=-2.54), dots on 1 and 3;
    # (2) the installed L_CommonMode_Wuerth_WE-SL2.kicad_mod footprint's own pad
    # coordinates -- pad 1 (-3.75,-1.27) and pad 4 (+3.75,-1.27) share a row, pad 2
    # (-3.75,+1.27) and pad 3 (+3.75,+1.27) share the OTHER row, with the footprint's
    # F.Fab pin-1 chamfer positioned at that same pad-1 corner; (3) the 744224
    # datasheet's own "Schematic:" diagram, read directly -- it draws one winding
    # between REAL pins 1 and 4 (dots on 1) and a second between REAL pins 2 and 3
    # (dot on 2), i.e. a straight-through winding, the standard construction for this
    # horizontal 4-pad package style. (2) and (3) agree with each other and DISAGREE
    # with (1): the real part's windings are {1,4} and {2,3}, not the {1,2}/{3,4} the
    # generic symbol's own coil artwork happens to draw. A symbol's internal drawing
    # is schematic-only decoration; the ELECTRICAL truth is footprint pad N <-> real
    # part pin N once the two are numbered consistently, which the footprint's own
    # pin-1 chamfer confirms they are here.
    #
    # This is not a cosmetic distinction. Fix round 1's wiring (pin1=VBUS, pin2=
    # VBUS_F, pin3=VBUS_RTN, pin4=AGND) assumed the {1,2}/{3,4} pairing. Against the
    # REAL part's {1,4}/{2,3} pairing, that wiring would have put VBUS (pin1) and AGND
    # (pin4) on the SAME physical winding -- a near-direct short from raw USB VBUS to
    # the board's own ground reference through ~0.13ohm, on every cable insertion,
    # upstream of Q1's interlock entirely -- while VBUS_F (pin2) and VBUS_RTN (pin3)
    # would share the OTHER winding, meaning VBUS_F would never be reached from VBUS
    # through this part at all: Q1's source would float (net VBUS_F carries no other
    # connection on this sheet), and charging would not merely be EMC-imperfect, it
    # would not work. Only a real MPN's own datasheet -- unavailable before this task
    # picked one -- could have caught this; the abstract symbol alone cannot.
    #
    # CORRECTED WIRING below: pin 1 (dot, real winding {1,4}) = VBUS, staying the
    # line's upstream/connector end exactly as before. pin 4 (real winding {1,4}'s
    # other end) = VBUS_F, the line's downstream end -- SWAPPED from AGND. pin 2 (dot,
    # real winding {2,3}) = VBUS_RTN, the return's upstream/connector end -- SWAPPED
    # from VBUS_F. pin 3 (real winding {2,3}'s other end) = AGND, the return's
    # downstream end -- SWAPPED from VBUS_RTN.
    #
    # DOT ORIENTATION, re-derived against the CORRECTED pairing: both real dots (pins
    # 1 and 2, per the 744224 datasheet's own schematic) sit on the connector/upstream
    # side -- pin 1 on the line, pin 2 on the return -- matching the same "both dots on
    # the upstream side" shape fix round 1 reasoned about, just carried by the correct
    # pins. Charge current enters winding {1,4}'s dot (VBUS -> VBUS_F, into the board)
    # and the equal return current must exit winding {2,3}'s dot (AGND, non-dot end,
    # pin 3 -> VBUS_RTN, dot end, pin 2, i.e. OUT of the dot) to complete the circuit --
    # one current enters a dot, the other exits a dot, so their flux contributions
    # SUBTRACT and cancel: LOW impedance to charge current. Common-mode noise entering
    # both dots simultaneously (both "into the board" on VBUS and VBUS_RTN at once)
    # sees fluxes ADD: HIGH impedance, rejected. Same physics fix round 1 already
    # worked out; only the pin numbers carrying it were wrong.
    #
    # THE FLOAT STILL DOES NOT CHANGE. AGND remains the single, unified board
    # reference; VBUS_RTN reaches it through exactly one path, winding {2,3}'s own DCR
    # (0.13ohm max, per the datasheet above), same conclusion fix round 1 reached, now
    # resting on the corrected winding. Confirmed structurally, not just argued: see
    # test_usb_return_is_isolated_through_the_choke_not_bonded_directly() in
    # tests/test_netlist.py, which asserts winding {2,3} is the ONLY thing bridging
    # VBUS_RTN and AGND -- that assertion is by NET membership on this one reference,
    # not by pin pair, so it holds unchanged under this correction; it would not have
    # caught the mis-pairing itself.
    cx, cy = pin_pos(X_CMC, Y_CMC, cmc_pins["1"])
    sch.label("VBUS", cx, cy)
    cx, cy = pin_pos(X_CMC, Y_CMC, cmc_pins["2"])
    sch.label("VBUS_RTN", cx, cy)
    cx, cy = pin_pos(X_CMC, Y_CMC, cmc_pins["3"])
    sch.label("AGND", cx, cy)
    cx, cy = pin_pos(X_CMC, Y_CMC, cmc_pins["4"])
    sch.label("VBUS_F", cx, cy)
    refs["cmc"] = cmc_ref

    # Q1: the interlock (module docstring + this function's own docstring above).
    q1_ref = sch.next_ref("Q")
    q1_pins = sch.place(
        "Transistor_FET", "AO3401A", q1_ref, "AO3401A", X_Q1, Y_Q1, footprint=FOOTPRINT_SOT23_3,
        extra_props={"MPN": "AO3401A", "Manufacturer": "Alpha & Omega"},
    )
    qx, qy = pin_pos(X_Q1, Y_Q1, q1_pins["1"])  # G
    sch.label("SW_CHG_INH", qx, qy)
    qx, qy = pin_pos(X_Q1, Y_Q1, q1_pins["2"])  # S -- Task 6: VBUS_F, not raw VBUS (the
    # CM choke's own output). The SW_CHG_INH pull-up just below stays wired to raw VBUS,
    # UNCHANGED -- see this function's own docstring, "R(100k)" paragraph, and the task's
    # own hazard note: moving the pull-up's reference along with the source is not needed
    # (VBUS_F sits within a few mV of VBUS at the pull-up's own microamp-scale current)
    # and touching it at all when it does not need to move is exactly the kind of edit
    # that risks inverting this interlock for no reason.
    sch.label("VBUS_F", qx, qy)
    qx, qy = pin_pos(X_Q1, Y_Q1, q1_pins["3"])  # D
    sch.label("VBUS_CHG", qx, qy)
    refs["q1"] = q1_ref

    r_pullup = two_pin(sch, "Device", "R", "R", "100k", X_Q1, Y_Q1 + SAT_DY, "SW_CHG_INH", "VBUS", footprint=FOOTPRINT_R)
    refs["pullup_r"] = r_pullup

    u_ref = sch.next_ref("U")
    u_pins = sch.place(
        "Battery_Management", "BQ21040DBV", u_ref, "BQ21040DBVR", X_U_CHG, Y_U_CHG, footprint=FOOTPRINT_SOT23_6,
        extra_props={"MPN": "BQ21040DBVR", "Manufacturer": "Texas Instruments"},
    )
    u_map = {
        "6": "VBUS_CHG",   # VIN -- downstream of Q1 now, not raw VBUS (fix round 1)
        "5": "AGND",       # GND
        "2": "VCELL",      # OUT -- charges the raw cell directly, upstream of the switch
        "1": "TS_BIAS",    # TS -- biased below, per the datasheet's own instruction
        "4": "ISET_NODE",  # ISET -- 1.08k to AGND sets ~500mA, below
        "3": "CHG_STAT",   # CHRGb (open-drain) -- pulled up below, to raw VBUS not VBUS_CHG
    }
    for num, net in u_map.items():
        x, y = pin_pos(X_U_CHG, Y_U_CHG, u_pins[num])
        sch.label(net, x, y)
    refs["u_chg"] = u_ref

    # TS (pin 1): this cell's leads carry no NTC thermistor, so TS must NOT be grounded
    # directly -- the datasheet's own Pin Descriptions table (pin 1) is explicit: "Pulling
    # terminal Low disables the IC," which would silently defeat charging entirely, not just
    # temperature sensing. Its own next sentence is the actual instruction for this case:
    # "If NTC sensing is not needed, connect this terminal to VSS through an external 10 kOhm
    # resistor" -- TS's own ~50uA bias current through 10.0k biases it to ~0.5V, inside the
    # datasheet's own "normal temperature charging" window (VTS-45C..VTS-0C, roughly
    # 0.275-1.25V typ), so the IC always reads "comfortable room temperature" rather than
    # "disabled" or "too hot"/"too cold." This is the single easiest thing on this sheet to
    # get backwards in the OPPOSITE direction from the old CE trap: a plain wire to AGND
    # looks tidier than a resistor and is exactly wrong here.
    r_ts = two_pin(
        sch, "Device", "R", "R", "10.0k",
        X_U_CHG - SAT_DX, Y_U_CHG - SAT_DY, "TS_BIAS", "AGND", footprint=FOOTPRINT_R,
    )
    refs["ts_r"] = r_ts

    # ISET (pin 4): I_OUT[A] = KISET / RISET[ohm], KISET=540 A*ohm typ (Electrical
    # Characteristics table). 1.08k gives 540/1.08=500.0mA typ -- not a rounded guess, this
    # is the SAME resistor value the datasheet's own VDO(IN-OUT) test condition line uses at
    # IOUT=0.5A ("Adjust VIN down until IOUT = 0.5 A, ... RISET = 1.08kOhm"), so this design
    # point is independently corroborated by the datasheet's own test bench, not just by the
    # formula.
    r_iset = two_pin(
        sch, "Device", "R", "R", "1.08k",
        X_U_CHG - SAT_DX, Y_U_CHG, "ISET_NODE", "AGND", footprint=FOOTPRINT_R,
    )
    refs["iset_r"] = r_iset

    # OUT-pin stability cap (datasheet Pin Descriptions, pin 2: "Expected range of bypass
    # capacitors 1uF to 10uF").
    c_vcell = two_pin(
        sch, "Device", "C", "C", "10uF",
        X_U_CHG + SAT_DX, Y_U_CHG - SAT_DY, "VCELL", "AGND", footprint=FOOTPRINT_C_BULK,
    )
    refs["vcell_c"] = c_vcell

    # CHRGb pull-up -- to raw VBUS, deliberately NOT to VBUS_CHG (the charger's own,
    # Q1-switched supply). Pulling to VBUS_CHG would read CHG_STAT LOW ("charging") whenever
    # Q1 is OFF and the charger has no power at all -- the open-drain output inside an
    # unpowered IC cannot sink, so an external pull-up referenced to the SAME rail that just
    # went to 0V would itself sag to 0V and misreport "charging" during exactly the state
    # this sheet's whole interlock exists to produce. Referenced to raw VBUS instead, the
    # status net reads a true HIGH ("not charging") whenever Q1 blocks power, and a true LOW
    # only when the charger is genuinely powered AND actively pulling it down -- matching
    # the physical truth in every switch/cable combination, not just the common one.
    r_stat_pu = two_pin(sch, "Device", "R", "R", "10.0k", X_U_CHG + SAT_DX, Y_U_CHG, "CHG_STAT", "VBUS", footprint=FOOTPRINT_R)
    refs["chgstat_pu_r"] = r_stat_pu

    # VIN-side bypass, on VBUS_CHG now that it is a distinct node from raw VBUS (datasheet
    # Pin Descriptions, pin 6: "Expected range of bypass capacitors 1uF to 10uF, connect
    # from IN to VSS").
    c_vin = two_pin(sch, "Device", "C", "C", "1uF", X_U_CHG + SAT_DX, Y_U_CHG + SAT_DY, "VBUS_CHG", "AGND", footprint=FOOTPRINT_C_SMALL)
    refs["vin_c"] = c_vin


def _place_doubler(sch, refs):
    """Step 3: LM2660 charge-pump doubler (VBAT -> ~2xVBAT raw) into an LP2951ACM/NOPB LDO
    (-> +5V5). See gen_wl_shook_lib.py's own LM2660 comment block for the full doubler-mode
    pin repurposing (pins silkscreened GND/OUT/V+ do NOT mean what they say in this mode)
    and this file's own module docstring item 1 for the 80kHz-vs-~85kHz frequency accounting.

    LDO CHANGED at fix round 2 -- see the module docstring's "FIX ROUND 2" section and
    task-4-report.md for the full derivation. AP1117-ADJ (a 1A-class part run at ~1% of its
    rating, whose light-load dropout had to be read off a different manufacturer's graph) is
    replaced by LP2951ACM/NOPB (a 100mA-class part run at ~10% of its rating, whose light-load
    dropout is genuinely TABULATED). The doubler stage itself (LM2660, D1, the pump/reservoir
    caps) is UNCHANGED from fix round 1.

    D1 (1N5817, per the datasheet's own recommendation) bridges the input node (VBAT, same
    node FC is tied to) to the doubled output: it is "only needed for start-up" (datasheet
    Sec 9.2.2.2) -- the internal oscillator's own power rail is (V+, LV), and V+ starts at
    0V before the pump has run a single cycle, so D1 bootstraps charge onto V+ from VBAT
    until the pump itself takes over. FC tied to the same VBAT node (rather than left
    floating) additionally selects the 80kHz setting immediately at power-up, before V+ has
    risen enough to be a usable logic reference on its own.
    """
    refs["dbl_c"] = []

    u_ref = sch.next_ref("U")
    u_pins = sch.place(
        "wl-shook", "LM2660", u_ref, "LM2660 (doubler)", X_U_DBL, Y_U_DBL, footprint=FOOTPRINT_SOIC8,
        extra_props={"MPN": "LM2660M/NOPB", "Manufacturer": "Texas Instruments"},
    )
    u_map = {
        "3": "VBAT",        # silkscreen "GND" -- doubler-mode positive input
        "1": "VBAT",        # FC -- tied to the input node; selects fOSC=80kHz (typ)
        "5": "AGND",        # silkscreen "OUT" -- doubler-mode ground reference
        "6": "AGND",        # LV -- tied to ground in doubler mode (datasheet Sec 9.2.2)
        "8": "VDBL_RAW",    # silkscreen "V+" -- doubler-mode output, ~2x VBAT unloaded
        "2": "PUMP_P",      # CAP+
        "4": "PUMP_N",      # CAP-
    }
    for num, net in u_map.items():
        x, y = pin_pos(X_U_DBL, Y_U_DBL, u_pins[num])
        sch.label(net, x, y)
    px, py = pin_pos(X_U_DBL, Y_U_DBL, u_pins["7"])  # OSC -- not driven, not slowed
    sch.no_connect(px, py)
    refs["u_dbl"] = u_ref

    # D1: anode(2) at VBAT (source side), cathode(1) at VDBL_RAW (bootstrap target).
    d1_ref = sch.next_ref("D")
    d1_pins = sch.place(
        "Diode", "1N5817", d1_ref, "B5817W", X_D1, Y_D1,
        footprint=FOOTPRINT_DIODE,
        extra_props={"MPN": "B5817W", "Manufacturer": "Good-Ark Semiconductor"},
    )
    ax, ay = pin_pos(X_D1, Y_D1, d1_pins["2"])
    sch.label("VBAT", ax, ay)
    kx, ky = pin_pos(X_D1, Y_D1, d1_pins["1"])
    sch.label("VDBL_RAW", kx, ky)
    refs["d1"] = d1_ref

    # Pump cap (CAP+/CAP-) and output reservoir cap (VDBL_RAW/AGND), 47uF each -- matching
    # the datasheet's own Figure 21 worked example (doubler feeding a downstream LDO, the
    # exact same topology used here), not an arbitrarily chosen value.
    c_pump = two_pin(sch, "Device", "C", "C", "47uF", X_U_DBL - SAT_DX, Y_U_DBL, "PUMP_P", "PUMP_N",
                     footprint=FOOTPRINT_C_BULK_HV,
                     extra_props={"Voltage": "25V", "Tolerance": "20%", "Dielectric": "X5R"})
    c_out = two_pin(sch, "Device", "C", "C", "47uF", X_U_DBL, Y_U_DBL + SAT_DY, "VDBL_RAW", "AGND",
                    footprint=FOOTPRINT_C_BULK_HV,
                    extra_props={"Voltage": "25V", "Tolerance": "20%", "Dielectric": "X5R"})
    refs["dbl_c"] += [c_pump, c_out]
    # This 47uF stays the pump's own output reservoir either way. Before Sec.4.2's
    # containment LC (just below) existed, it also doubled as U_LDO's own input cap
    # (one net, VDBL_RAW, shared -- see gen_breakout_power.py's own pi_filter()
    # docstring for that reasoning). The LC now separates the two: the LDO's input
    # net is VDBL_FILT, not VDBL_RAW, and c_dbl (below) is its real input cap. c_out
    # does not move -- it is the filter's SOURCE reservoir, not its shunt.

    # DOUBLER CONTAINMENT (spec Sec.4.2). L-C between the pump's reservoir and the
    # LDO input. Corner 1/(2*pi*sqrt(100uH*10uF)) = 5.03kHz, so the 80kHz carrier
    # (fOSC typ, FC tied high) sits 15.9x above it -- about 48dB of ideal 2nd-order
    # attenuation.
    #
    # MIDDLEBROOK, AGAINST THE RIGHT IMPEDANCE (corrected, final whole-branch review
    # 2026-09-12 -- this block previously compared Z0 to the load and called the
    # result "two and a half decades"; both halves were wrong). The criterion is
    # |Z_out,filter| << |Z_in,load| at ALL frequencies, and an undamped LC's OUTPUT
    # impedance does not sit at Z0 -- it PEAKS at resonance to Q*Z0. So the number to
    # compare is the peak, not Z0:
    #
    #   Z0   = sqrt(L/C) = sqrt(100uH/10uF)        = 3.16ohm
    #   Q    ~ Z0/DCR    = 3.16 / 0.456            = 6.93      (SRN6045TA-101M, DCR max)
    #   |Z_out|peak ~ Q*Z0 = 6.93 * 3.16           = 21.9ohm   at 5.03kHz
    #   |Z_in,load| = V/I  = 5.90V / 10mA          = 590ohm    (headroom worst case)
    #   margin      = 590 / 21.9                   = 26.9x = 28.6dB
    #
    # 28.6dB, not the 45dB the Z0 comparison implied -- and even on its own terms that
    # comparison was 590/3.16 = 187x = 2.27 decades, not "two and a half". The
    # CONCLUSION survives, with more room than it used to: this same calculation gave
    # 18.0dB (8.0x) for the part this rail carried until Phase 3 Task 1 re-selected it
    # (SRR1210A-101M, DCR 0.135ohm -- see FOOTPRINT_L's own comment, above, for why:
    # board area, not this margin). Still worth re-checking if L, C or the part's DCR
    # ever moves again.
    #
    # THE INVERSION, RECORDED BY THE PHASE 2 REVIEW AND NOT ACTED ON UNTIL NOW: for the
    # HEADROOM budget, low DCR is strictly better, and the <=2.0ohm ceiling is a worst
    # case to stay under. For MIDDLEBROOK it is exactly backwards -- DCR is this
    # filter's dominant damping term, so a LOWER-DCR part is higher-Q and LESS damped.
    # The two criteria still pull in opposite directions on the same parameter, and a
    # future substitution must be checked against BOTH, not just the DCR ceiling the
    # next paragraph states -- but this substitution, made for board area alone, moved
    # DCR from 0.135ohm to 0.456ohm, which happens to be BETTER on both counts at once
    # (more headroom margin AND more damping margin, Q 23.4 -> 6.93). Not a targeted
    # outcome, and not guaranteed to hold for whatever substitution comes after this
    # one either -- both checks stay required.
    #
    # DCR IS A BUDGET ITEM, NOT A DETAIL. This inductor sits in series with a rail
    # whose headroom is closed on paper at 174mV (see the +5V5 HEADROOM BUDGET
    # annotation below, which this task re-derived). At 10mA, DCR <= 2.0ohm costs
    # 20mV and leaves 154mV; DCR = 17.4ohm would close the budget to zero. The BOM
    # carries the limit so a substitution cannot quietly spend it.
    #
    # MPN (Phase 3 Task 1, re-selected -- Task 7's original SRR1210A-101M pick and why
    # it was replaced are FOOTPRINT_L's own comment, above): Bourns SRN6045TA-101M.
    # Verified against DigiKey's own listing (2026-09-12, read in full, not a
    # search-result summary): L=100uH, Tol +-20% (matches this call's own Tolerance
    # below, confirmed rather than coincidental), DCR(ohm) Max = 0.456 -- comfortably
    # inside the <=2.0ohm budget above (costs 4.56mV at 10mA, not 20mV). Irms=920mA/
    # Isat=1.33A, ~92x anything this ~10mA rail needs. AEC-Q200 qualified, Active,
    # 39,634 in stock at DigiKey 2026-09-12 -- hardware/procurement-check.md's
    # Magnetics row carries price/lead time and the reason for the re-selection.
    l_dbl = two_pin(sch, "Device", "L", "L", "100uH", X_U_DBL + SAT_DX, Y_U_DBL + SAT_DY,
                    "VDBL_RAW", "VDBL_FILT", footprint=FOOTPRINT_L,
                    extra_props={"DCR_max": "2.0ohm", "Tolerance": "20%",
                                 "MPN": "SRN6045TA-101M", "Manufacturer": "Bourns"})
    c_dbl = two_pin(sch, "Device", "C", "C", "10uF", X_U_DBL + 2 * SAT_DX, Y_U_DBL + SAT_DY,
                    "VDBL_FILT", "AGND", footprint=FOOTPRINT_C_BULK_HV,
                    extra_props={"Voltage": "25V", "Tolerance": "20%", "Dielectric": "X7R"})
    refs["l_dbl"] = l_dbl
    refs["c_dbl"] = c_dbl

    ldo_ref = sch.next_ref("U")
    ldo_pins = sch.place(
        # Stock symbol is named "LP2951-5.0_SOIC" (extends "LP2951-3.0_SOIC", auto-flattened
        # by kicad_sch.py's own extract_symbol() -- the same mechanism already proven for
        # AO3401A's (extends "TP0610T") chain, no special handling needed). The "-5.0" in the
        # stock symbol's own name is cosmetic: SENSE/VTAP (the internal fixed-output divider)
        # are left OPEN below, per the datasheet's own Fig.40 "Adjustable Regulator" circuit,
        # so no factory-trimmed fixed voltage is ever in the loop regardless of which -XX
        # symbol stands in for it. Value is overridden to the real ordered MPN, the same
        # convention wl-sync's own README documents for an extends-chain symbol standing in
        # for a specific ordered part ("Tasks 2 and 3 sidestepped this by naming the
        # extends-free root symbol instead and overriding its Value property").
        "Regulator_Linear", "LP2951-5.0_SOIC", ldo_ref, "LP2951ACM/NOPB",
        X_U_LDO, Y_U_LDO, footprint=FOOTPRINT_SOIC8,
        extra_props={"MPN": "LP2951ACM/NOPB", "Manufacturer": "Texas Instruments"},
    )
    ldo_map = {
        "8": "VDBL_FILT",  # IN -- behind the Sec.4.2 LC, not on the raw pump output
        "1": "+5V5",      # OUT
        "7": "LDO_FB",    # FEEDBACK
        "4": "AGND",      # GROUND
        "3": "AGND",      # SHUTDOWN -- tied low = "regulator ON" always. Datasheet Fig.40's
        # own footnote: "*Drive with TTL-high to shut down. Ground or leave open if shutdown
        # feature is not to be used." Tied definitively to AGND rather than left floating,
        # same discipline as every other unused active pin on this sheet (e.g. BQ21040's TS).
    }
    for num, net in ldo_map.items():
        x, y = pin_pos(X_U_LDO, Y_U_LDO, ldo_pins[num])
        sch.label(net, x, y)
    # SENSE(2) and VTAP(6): "Note: Pins 2 and 6 are left open" -- Fig.40's own instruction for
    # adjustable-mode operation; both belong only to the internal fixed-output divider, which
    # this circuit does not use. ERROR(5): open-drain status output, no contract net consumes
    # it and the datasheet itself says "The resistor is not required if this output is
    # unused" -- left genuinely unused, same treatment LM2660's own OSC pin already got above.
    for num in ("2", "5", "6"):
        x, y = pin_pos(X_U_LDO, Y_U_LDO, ldo_pins[num])
        sch.no_connect(x, y)
    refs["u_ldo"] = ldo_ref

    # KNOWN COSMETIC DEFECT, NOT FIXED: U3's own body renders with its pin-name text
    # (SENSE/SHUTDOWN/FEEDBACK/VTAP -- considerably longer than AP1117-ADJ's own VI/VO/ADJ,
    # or LM2660's FC/LV/OSC) crowded against this generator's own global labels and the
    # symbol's Reference/Value text, to the point of real overlap, not just proximity --
    # confirmed by rendering this sheet to SVG and inspecting it. Root cause, worked out
    # rather than assumed: the stock symbol's own pin stubs are a fixed 2.54mm (checked
    # directly in Regulator_Linear.kicad_sym), kicad_sch.py's label() always left-justifies
    # text starting exactly at the pin's own tip regardless of which side of the body that
    # pin is on (correct for a right-side pin, where the text then runs away from the body;
    # backwards for a left-side one, where it runs back toward the body instead), and
    # place()'s own Reference/Value offset is a fixed (+2.032, +0/+2.54) from the placement
    # anchor -- landing inside this specific body regardless of where the whole symbol is
    # placed on the page. None of those three are within this round's reach: the first two
    # live in hardware/gen/kicad_sch.py, vendored and required to stay byte-identical to
    # wl-sync's this round; the third would mean hand-patching a stock library symbol, which
    # this project's own "extend, don't rewrite" library discipline reserves for genuinely
    # custom parts, not stock ones. Wiring correctness does not depend on this rendering --
    # confirmed independently via the exported netlist (task-4-report.md) -- so this is
    # named as a real, present, and understood limitation rather than fixed by a workaround
    # or hidden by not looking closely enough to find it. Same class of issue, more severe
    # instance, as fix round 0's own accepted AP1117-ADJ VI/VO note.

    # Vout = Vref*(1 + R1/R2). LP2951ACM/NOPB's own current TI datasheet (SLVS582L Rev L,
    # revised June 2026) discloses that this ordering code can ship with either of two
    # different internal die revisions -- "Legacy chip" or "New chip" -- distinguishable only
    # by a reel-label CSO code, not by part number (Table 8-1, "Device Nomenclature"). Both
    # dice's own Reference-voltage limits are used below, worst case taken across BOTH, not
    # assumed to be one or the other -- see task-4-report.md for the full table and for why a
    # newer "-ADJ" ordering suffix that pins down a single die was considered and rejected (a
    # real second-source/stocking concern for a brand-new suffix versus this decades-
    # established plain part number).
    #   Legacy chip, 25C: MIN 1.218  TYP 1.235  MAX 1.252 V
    #   New chip,    25C: MIN 1.192  TYP 1.200  MAX 1.208 V
    #   (SLVS582L Rev L Sec 5.5, "Reference voltage" row, VIN=VOUT(nominal)+1V / IL=100uA
    #   condition; independently corroborated by TI SNVS764Q Rev Q -- the Legacy-chip-only
    #   "-N" version of this same part -- which gives 1.220/1.235/1.250 V for the identical
    #   condition, within 2mV of SLVS582L's own Legacy-chip row.)
    # Combined worst case: Vref = 1.192 .. 1.252 V. R1=34.8k, R2=10.0k (both E96 1%, chosen so
    # 1+R1/R2=4.48 lands the typical output within ~0.6% of the 5.500V target -- LP2951's
    # 1.235V typ reference does not divide as evenly into 5.500V as AP1117-ADJ's own 1.25V
    # did): +5V5 = Vref*4.48 = 5.340V (worst-case low) .. 5.609V (worst-case high) across
    # either die. FEEDBACK bias-current error (Legacy MAX 60nA over temp * R1=34.8k) is
    # <=2.1mV -- negligible next to the ~270mV Vref-driven spread, the same conclusion fix
    # round 1 reached for AP1117-ADJ's own equivalent term.
    # Satellite layout: fix round 1's own X_U_LDO-2*SAT_DX column for r1/r2 reached all the
    # way back to X=283.8, almost on top of the doubler's own C_out satellite at (280, 40.32)
    # -- found by rendering this sheet to SVG and inspecting it (see task-4-report.md), the
    # same discipline both prior rounds used. Fixed by keeping every LDO satellite within a
    # single SAT_DX of X_U_LDO (matching every other stage's own satellite reach on this
    # sheet) and stacking the third left-side part (cff) into its own third row instead of
    # reaching out a second column.
    r1 = two_pin(sch, "Device", "R", "R", "34.8k", X_U_LDO - SAT_DX, Y_U_LDO, "+5V5", "LDO_FB", footprint=FOOTPRINT_R)
    r2 = two_pin(sch, "Device", "R", "R", "10.0k", X_U_LDO - SAT_DX, Y_U_LDO + SAT_DY, "LDO_FB", "AGND", footprint=FOOTPRINT_R)
    cff = two_pin(sch, "Device", "C", "C", "10nF", X_U_LDO - SAT_DX, Y_U_LDO + 2 * SAT_DY, "+5V5", "LDO_FB", footprint=FOOTPRINT_C_SMALL)
    refs["ldo_r"] = [r1, r2]

    # Output-capacitor ESR fix -- required for this specific part, not carried over from
    # AP1117-ADJ. The Legacy chip's control loop needs a MINIMUM output-cap ESR (30mOhm to
    # 5ohm, SLVS582L Sec 7.2.1.1.1.1, "ESR Range (Legacy Chip)") for stability; a bare ceramic
    # capacitor's own ESR (5-10mOhm typ) sits BELOW that floor and can leave the loop
    # unstable. The datasheet's own fix is "add a series resistor between 0.1Ohm to 2Ohm" in
    # series with the output capacitor (SLVS582L Sec 7.2.1.1.1, "Recommended Capacitors for
    # the Legacy Chip"). The New chip has no such floor (ESR range 0-2ohm, no minimum) so this
    # resistor is harmless either way -- and since which die actually ships is not knowable
    # from the part number (see above), it is included unconditionally rather than gambled on.
    # R_esr sits between +5V5 and the capacitor's own node, NOT in the main power path, so it
    # carries only the capacitor's own ripple current, not the DC load current: no DC headroom
    # cost, and no Kelvin-sense compensation needed at the feedback divider (R1 still taps
    # +5V5 directly, unchanged from AP1117-ADJ's own equivalent connection above).
    #
    # >>> WHAT BYPASSES THIS RESISTOR, measured 2026-08-15 -- read this before adding any
    # >>> capacitor to +5V5, on ANY sheet.
    # >>>
    # >>> R_esr only supplies the ESR the loop needs for capacitance that sits BEHIND it. Every
    # >>> other capacitor hung directly +5V5 -> AGND is a near-zero-ESR ceramic in PARALLEL with
    # >>> the branch this resistor exists to stabilise, and shorts it out above the frequency
    # >>> where that capacitor's own impedance falls below 1.0 ohm.
    # >>>
    # >>> Behind R_esr:  C_ldo_out, 10uF (the one this resistor is for).
    # >>> Bypassing it:  SIX capacitors totalling 0.33uF, on TWO sheets --
    # >>>     this sheet:  C8   0.1uF   (REF3030 input bypass, placed a few lines below)
    # >>>     detector:    C33  0.1uF   C36  0.1uF   (MCP6004 x2)
    # >>>                  C24  0.01uF  C28  0.01uF  C32  0.01uF  (LTC1966 x3)
    # >>>
    # >>> Corner where the bank's impedance equals R_esr: f = 1/(2*pi*1.0*0.33uF) = 482kHz.
    # >>>
    # >>> An earlier deferred note scoped this to REF3030's single 0.1uF and inferred a
    # >>> "multi-MHz" corner (1/(2*pi*1.0*0.1uF) = 1.59MHz). That was wrong by 3.3x, and wrong in
    # >>> the direction that matters: 70% of the bypassing capacitance belongs to the DETECTOR
    # >>> sheet, which was written later, by a task with no way to know R_esr existed -- no file
    # >>> outside this one mentions ESR at all. This is a SEAM between sheets, not an oversight
    # >>> inside one, which is exactly the kind of thing a per-sheet review cannot see.
    # >>>
    # >>> Does it bite? Probably not: 482kHz is still well above any plausible LP2951 light-load
    # >>> loop crossover, so the ESR zero is intact where the loop actually needs it, and the
    # >>> conclusion the deferred note reached survives. But it survives on a number nobody had
    # >>> computed, with 3.3x less margin than claimed, and NOTHING IN THIS PROJECT HAS EVER
    # >>> MEASURED THE LOOP. This is the one place in this design where a real stability question
    # >>> was raised and answered only by inference. It is now design-review row 12, with a named
    # >>> bring-up measurement (Task 14) rather than an argument.
    # >>>
    # >>> If more +5V5 bypassing is ever added, recompute the corner. At 3.3uF the corner falls to
    # >>> 48kHz, which is squarely inside where an LDO loop lives, and the ESR fix stops working.
    #
    # Column is X_U_LDO+SAT_DX, rows Y_U_LDO+SAT_DY / +2*SAT_DY -- NOT X_U_LDO itself (that
    # sits directly under GND/pin4's own stub, (0,-12.7) local i.e. straight down from the
    # placement anchor, and would land a satellite on top of that pin's own "AGND" label) and
    # NOT row Y_U_LDO (that collides with REF3030's own C_in satellite at (X_U_REF-SAT_DX,
    # Y_U_REF) = (401.9, 20), only 3.8mm from (X_U_LDO+SAT_DX, Y_U_LDO) = (398.1, 20)). Both
    # found and fixed the same rendering-based way as the r1/r2 move above.
    r_esr = two_pin(sch, "Device", "R", "R", "1.0", X_U_LDO + SAT_DX, Y_U_LDO + SAT_DY, "+5V5", "LDO_OUT_ESR", footprint=FOOTPRINT_R)
    c_ldo_out = two_pin(sch, "Device", "C", "C", "10uF", X_U_LDO + SAT_DX, Y_U_LDO + 2 * SAT_DY, "LDO_OUT_ESR", "AGND", footprint=FOOTPRINT_C_BULK)
    refs["ldo_esr_r"] = r_esr
    refs["ldo_c"] = [cff, c_ldo_out]


def _place_reference(sch, refs):
    """Step 4: REF3030 (TI, SOT-23-3), 3.000V precision reference, fed from +5V5 (see
    module docstring item 2 for why not VBAT directly). REF30E grade (REF3030EAIDBZR):
    +-0.1% initial accuracy, 15-20ppm/C drift, +-10mA max output -- comfortable margin
    over the ADXL354's own 150uA (part-selection.md Sec 2.8) plus whatever modest current
    Task 6's own pedestal divider draws once it exists (not built on this sheet -- see
    module docstring). UNCHANGED at fix round 1.

    Powering the ADXL354 from this reference rather than from a rail is the entire point
    of this part existing: the accelerometer's sensitivity is ratiometric to its own
    supply (design spec Sec 4.1), so a rail that sags with state of charge would make
    sensitivity itself drift across a session -- a slow, invisible gain error sitting
    underneath the same behavioural threshold the pedestal is meant to make trustworthy.
    """
    u_ref = sch.next_ref("U")
    u_pins = sch.place(
        "Reference_Voltage", "REF3030", u_ref, "REF3030EAIDBZR", X_U_REF, Y_U_REF, footprint=FOOTPRINT_SOT23_3,
        # OPEN QUESTION (task-6-report.md): Value here still reads "REF3030EAIDBZR" (the
        # REF30E family) while the MPN below is "REF3030AIDBZR" (the REF30 part confirmed
        # Active with stock). Both are 3.0V SOT-23-3 but different order codes -- this task
        # records the brief's given MPN verbatim without silently overwriting Value to match
        # it, since doing so would also be asserting (unverified here) that the REF30E-grade
        # accuracy/drift numbers this function's own docstring cites still hold for the "A"
        # grade. Deliberately left as a visible Value/MPN mismatch for the design review to
        # resolve, not resolved by this edit.
        extra_props={"MPN": "REF3030AIDBZR", "Manufacturer": "Texas Instruments"},
    )
    u_map = {"1": "+5V5", "2": "+3V0REF", "3": "AGND"}  # IN, OUT, GND
    for num, net in u_map.items():
        x, y = pin_pos(X_U_REF, Y_U_REF, u_pins[num])
        sch.label(net, x, y)
    refs["u_ref"] = u_ref

    c_in = two_pin(sch, "Device", "C", "C", "0.1uF", X_U_REF - SAT_DX, Y_U_REF, "+5V5", "AGND", footprint=FOOTPRINT_C_SMALL)
    c_out = two_pin(sch, "Device", "C", "C", "1uF", X_U_REF + SAT_DX, Y_U_REF, "+3V0REF", "AGND", footprint=FOOTPRINT_C_SMALL)
    refs["ref_c"] = [c_in, c_out]


def _place_vbus_det(sch, refs):
    """Bring VBUS_DET out through a resistive divider (brief Step 2, verbatim: "through a
    divider") for the USB-CONNECTED indicator on the Task 7 sheet. 10.0k/10.0k halves VBUS
    (~5V when a cable is present) to ~2.5V -- clearly distinguishable from 0V (no cable)
    while leaving Task 7 free to pick whatever comparator/logic threshold it needs, rather
    than exposing raw unfiltered VBUS directly to that sheet's own input. UNCHANGED at fix
    round 1 -- still taps raw VBUS, which as of the P-FET interlock rework is now
    unambiguously "upstream of the interlock" rather than merely "the charger's own input,"
    the same node either way (see _place_charger()'s own docstring for why that matters).
    """
    r_hi = two_pin(sch, "Device", "R", "R", "10.0k", X_VBUSDET, Y_VBUSDET, "VBUS", "VBUS_DET", footprint=FOOTPRINT_R)
    r_lo = two_pin(sch, "Device", "R", "R", "10.0k", X_VBUSDET, Y_VBUSDET + SAT_DY, "VBUS_DET", "AGND", footprint=FOOTPRINT_R)
    refs["vbusdet_r"] = [r_hi, r_lo]


def _place_annotations(sch):
    """On-sheet documentation notes (brief Steps 2-3, and the task's own required
    call-outs) -- Sch.text() takes one line at a time (kicad_sch.py's own gotcha: a raw
    newline in a (text ...) element makes KiCad refuse to load the file), so each note is
    wrapped into short lines here rather than passed as one multi-line string.

    Fix round 1 rewrote the interlock block for the P-FET, and added two new blocks: the
    +5V5 headroom budget (brief Change 2/3) and the switch-throw-pairing risk (brief Minor
    2, matching hardware/README.md's own ADXL354-pin-1 precedent for this class of flag).
    Fix round 2 rewrote the headroom-budget block again, in place, now that the LDO swap
    (AP1117-ADJ -> LP2951ACM/NOPB) closes the budget against tabulated numbers instead of a
    graph reading -- the two-framing hedge fix round 1 needed (does the LDO hold regulation
    or not) is dropped, since this round confirms it does, with margin to spare. The
    interlock, residual-risk, doubler, reference, and switch-risk blocks are unchanged from
    fix round 1, except that Task 6 (spec Sec.4.5) touched the interlock block's own
    Source=VBUS line in place -- Q1's Source moved to VBUS_F (the new CM-choke-filtered
    rail) that one word, not a rewrite; the interlock's own logic (pull-up target, switch
    wiring, Vgs sense) is exactly fix round 1's.

    Task 7 adds one new block, lines_cmchoke: a coordinator fix-round finding that L1's
    generic schematic symbol draws its two windings paired {1,2}/{3,4}, while the real
    Wurth WE-SL2 744224 part's real windings are {1,4}/{2,3} (confirmed against its own
    datasheet and the installed footprint's pad geometry) -- a future reader "correcting"
    this placement's wiring to match the symbol's own artwork would silently reintroduce
    the VBUS-to-AGND short this task's fix round closed. Same treatment as the switch-throw
    risk above: a physical/real-part fact the schematic symbol alone cannot show, flagged
    on-sheet rather than left only in a code comment nobody reading the rendered page sees.
    """
    lines_interlock = [
        "INTERLOCK: Q1 (P-FET) sits in series with VBUS, upstream of the charger --",
        "gated by the power switch, so charging while the device is running would bond",
        "the analog reference to mains earth and break wl-sync Sec 5.3's loop-free",
        "premise. This is the interlock, not a preference. Q1: Source=VBUS_F (Task 6 --",
        "the CM-choke-filtered rail, spec Sec.4.5; was raw VBUS before that choke existed),",
        "Drain=VBUS_CHG (charger VIN), Gate=SW_CHG_INH, pulled to VBUS by R(100k).",
        "Switch ON: SW_CHG_INH floats to VBUS via that pull-up -> Vgs~0V -> Q1 OFF ->",
        "VBUS_CHG=0V, no power reaches the charger at all. Switch OFF: SW_CHG_INH is",
        "pulled to AGND by the switch -> Vgs~-VBUS_F -> Q1 fully ON -> charging proceeds.",
        "No IC enable-pin polarity to get backwards: the FET is either hard off or hard",
        "on by construction (fix round 1 -- see task-4-report.md for why this replaced",
        "a CE-pin interlock).",
    ]
    lines_residual = [
        "RESIDUAL RISK (spec Sec 5.4): plugging the USB cable in bonds this board's",
        "ground to mains earth through the VBUS return whether or not Q1 is",
        "conducting -- Q1 stops CURRENT, not this galvanic path. Nothing on this sheet",
        "catches that. VBUS_DET taps raw VBUS UPSTREAM of Q1 for exactly this reason",
        "(it must read \"cable in\" even while Q1 blocks charging) and drives the",
        "USB-CONNECTED indicator on the Task 7 sheet; that indicator is the ONLY",
        "defence against a cable left plugged in without charging.",
    ]
    lines_doubler = [
        "DOUBLER (LM2660): the only switcher in this box (wl-sync decisions 3 and 10",
        "reject switchers near headstages generally; this one is unavoidable -- the",
        "output buffer needs headroom above the cell to reach 5.000V). fOSC=80kHz (typ,",
        "FC tied high) -- close to the design spec's own ~85kHz carrier estimate; the",
        "difference is <1dB against the Task 6 output filter's ~80dB attenuation at",
        "either frequency, so it does not change the argument. The enclosure is",
        "3D-printed resin with no Faraday cage of its own (spec Sec 7.4) -- a copper-foil",
        "liner is the only containment, which raises the value of keeping this doubler's",
        "switching node (PUMP_P/PUMP_N, VDBL_RAW) physically small at layout (Task 10).",
    ]
    lines_headroom = [
        "+5V5 HEADROOM BUDGET, worst case at VBAT=3.0V (end of discharge), 10mA total load",
        "(spec Sec 5.1's own high end). Doubler sag: V(VDBL_RAW) = 2*VBAT - I*R_OUT =",
        "6.00V - 10mA*10ohm (LM2660 Table 6.5 MAX @5V/100mA) = 5.90V -- unchanged from fix",
        "round 1; this round only replaces the LDO (AP1117-ADJ -> LP2951ACM/NOPB, TI).",
        "LP2951 wired adjustable per its own Fig.40 (SHUTDOWN->AGND, SENSE/VTAP open,",
        "FEEDBACK->R1/R2). Its current datasheet (SLVS582L Rev L, 2026) shows this ordering",
        "code can ship with a 'Legacy' or 'New' internal die, undetermined by part number --",
        "worst case below is taken across BOTH, not assumed to be one or the other.",
        "Dropout, TABULATED not graph-read (TI SNVS764Q Rev Q and SLVS582L Rev L agree",
        "exactly): Legacy-die 50/80mV TYP/MAX @100uA, 380/450mV @100mA (25C); New-die is",
        "always lower. R*I-interpolated (MOSFET pass device) worst case @10mA ~=117mV,",
        "well inside the 291mV headroom (5.90V doubler sag - 5.609V worst-case-high",
        "target) -- the LDO holds regulation. MARGIN, SPELLED OUT because the next",
        "paragraph spends it: 291mV headroom - 117mV worst-case dropout = 174mV.",
        "PHASE 2 (Sec.4.2) inserts a 100uH LC between VDBL_RAW and the LDO input",
        "(VDBL_FILT). Its DCR is specified <= 2.0ohm, costing 10mA*2.0ohm = 20mV of",
        "the 174mV margin above and leaving 154mV. This line exists because the",
        "budget was closed on paper BEFORE the filter existed: a series element in a",
        "closed budget is a change to the budget, not an addition beside it.",
        "Vref 25C min/typ/max: Legacy 1.218/1.235/",
        "1.252V, New-die 1.192/1.200/1.208V -- combined worst case 1.192-1.252V.",
        "R1=34.8k/R2=10.0k (E96): +5V5 = Vref*4.48 = 5.340-5.609V across either die.",
        "Worst-case margin over the 5.000V floor: 340mV -- earned from tabulated primary",
        "data covering both possible dice, not assumed. Output cap moved behind a 1.0ohm",
        "series R (LDO_OUT_ESR node): the Legacy die needs minimum output-cap ESR for loop",
        "stability that a bare ceramic does not provide (SLVS582L Sec 7.2.1.1.1.1). Full",
        "derivation in task-4-report.md, Fix round 2.",
    ]
    lines_ref = [
        "+3V0REF is not a rail: it supplies the ADXL354 directly and (via a divider on",
        "the Task 6 sheet, not this one) the 0.250V pedestal. The ADXL354's sensitivity",
        "is ratiometric to its own supply, so powering it from a battery-derived rail",
        "would make sensitivity track state of charge -- a slow, invisible gain drift",
        "across a session. Sourced from +5V5, not VBAT directly, for headroom margin",
        "across the full 3.0-4.2V battery range (see this file's own module docstring).",
    ]
    lines_switchrisk = [
        "SWITCH THROW PAIRING (documented 2026-09-12, and correct): the C&K JS Series",
        "datasheet's own CIRCUIT DIAGRAM gives commons at terminals 2 and 5, with the",
        "shorting bars spanning 1-2 and 4-5 -- so the co-actuated throw pairs are {1,4}",
        "and {3,6}, exactly what Switch:SW_DPDT_x2 assumes and exactly how SW1 is wired",
        "here. Position 1 = power ON + charging inhibited; position 2 = power OFF +",
        "charging allowed, as intended. STILL OPEN, and narrower: the datasheet's hole",
        "layout numbers no hole, so KiCad's pad numbering is not confirmed against C&K's",
        "terminal numbering -- a mirrored bottom row would invert this after all. Task 14",
        "check 8 (switch ON + USB in -> charge current zero) tests the assembled board and",
        "catches that; it remains the gate.",
    ]
    lines_cmchoke = [
        "L1 (USB CM choke, Wurth WE-SL2 744224): Device:L_Coupled's own drawn artwork",
        "pairs pins {1,2} and {3,4} into its two windings -- the REAL part does NOT",
        "wind that way. Confirmed (Task 7) against 744224's own datasheet schematic",
        "and the installed footprint's pad geometry, which agree with each other: the",
        "real windings are {1,4} (VBUS<->VBUS_F, the line) and {2,3} (VBUS_RTN<->AGND,",
        "the return). DO NOT 'correct' this wiring to match the symbol's own drawing --",
        "that shorts VBUS to AGND through one real winding's DCR. Guarded by",
        "test_cm_choke_real_winding_pairs_carry_the_intended_nets() in test_netlist.py.",
    ]
    y = Y_NOTE0
    for block in (
        lines_interlock, lines_residual, lines_headroom, lines_doubler, lines_ref,
        lines_switchrisk, lines_cmchoke,
    ):
        for line in block:
            sch.text(line, X_NOTE, y)
            y += NOTE_DY
        y += NOTE_DY  # blank-line gap between blocks


def build() -> tuple[Sch, dict]:
    """Returns (sch, refs) -- `refs` maps a role name to the reference designator(s) that
    play it, matching gen_breakout_power.py's own convention.

    `sch` is constructed with an explicit `instance_path_prefix`, read off the REAL,
    already-committed shook.kicad_sch (this file's own parent sheet) -- see
    kicad_sch.py's Sch class docstring and this file's own module docstring for why a
    child sheet's own default (a self-referential path using ITS OWN root uuid) is wrong
    for anything but a hierarchy root, and why that defect is invisible to both
    `kicad-cli sch erc` and `kicad-cli sch export netlist` alike (confirmed in wl-sync;
    both recompute sheetpath by walking the real file hierarchy, never by reading this
    bookkeeping) -- it still matters for KiCad's own GUI cross-probing and any future
    PCB generator's schematic cross-link, so it is not skipped just because ERC would
    stay silent either way.
    """
    shook_text = SHOOK_ROOT_SCH.read_text()
    shook_root_uuid = find_root_uuid(shook_text)
    instance_path = find_sheet_instance_path(shook_text, shook_root_uuid, POWER_SHEETFILE)

    sch = Sch(project="shook", instance_path_prefix=instance_path)
    refs: dict = {}

    _place_cell_and_switch(sch, refs)
    _place_charger(sch, refs)
    _place_doubler(sch, refs)
    _place_reference(sch, refs)
    _place_vbus_det(sch, refs)
    _place_annotations(sch)

    # PWR_FLAGs: VBAT, VBUS, VBUS_CHG, AGND, VDBL_FILT -- five contract-or-local nets with no
    # genuine power_out pin of their own anywhere on this sheet (every OTHER net that needs
    # one has a real driver: VCELL from U_CHG's OUT pin, +5V5 from U_LDO's VO pin, +3V0REF
    # from U_REF's OUT pin -- flagging those too would trip ERC's pin_to_pin "two power
    # outputs connected" rule instead of satisfying anything, same reasoning kicad_sch.py's
    # own power_flag() docstring gives). VBAT's only pins are the switch's own passive
    # contact and LM2660's power_in-typed silkscreen-GND pin (doubler mode) -- no power_out
    # anywhere on that net. VBUS's only pins are the USB-C connector's own passive VBUS
    # contacts, the Task 6 TVS/CM-choke's own passive pins, and this sheet's various
    # pull-up/divider/bypass passives (Q1's own Source pin moved off VBUS onto VBUS_F at
    # Task 6 -- see _place_charger()) -- a connector, like a switch or a discrete MOSFET
    # terminal, never itself "drives" a net in ERC's sense. VBUS_CHG is fix round 1's own
    # new net: Q1's passive-typed Drain pin and BQ21040DBV's power_in-typed VIN pin, same
    # story -- it needed a PWR_FLAG of its own the moment the charger's VIN pin stopped
    # sitting directly on the already-flagged VBUS net. AGND is touched by many passive/
    # power_in pins and none typed power_out, the same as every other sheet's ground net in
    # this project. VDBL_FILT is Task 3's own new net (spec Sec.4.2): L1 and C_dbl are both
    # passive-typed (an inductor and a capacitor), and U3 pin 8 (IN) is power_in --
    # confirmed by `kicad-cli sch erc` itself, which reported a genuine new
    # "power_pin_not_driven" error on U3 pin 8 the moment it moved off VDBL_RAW (driven by
    # LM2660 pin 8, power_out) and onto this net, behind the inductor, where nothing drives
    # it. Same story as VBUS_CHG, one stage further downstream.
    #
    # VBUS_F is Task 6's own new net (spec Sec.4.5) and DELIBERATELY has no PWR_FLAG here,
    # unlike VBUS_CHG/VDBL_FILT above despite the superficial resemblance ("new net behind a
    # filter element"): VBUS_F's only pins are the CM choke's own pin 2 and Q1's own Source
    # pin (Transistor_FET:AO3401A pin 2, confirmed passive-typed against the real library
    # the same way this file's own module docstring already confirms for Q1's other pins) --
    # BOTH passive, unlike VBUS_CHG's charger VIN or VDBL_FILT's LDO IN, neither of which is
    # power_in-typed here. `kicad-cli sch erc` confirms this empirically (0 violations with
    # no VBUS_F flag added), not merely by this reasoning alone -- see task-6-report.md.
    #
    # VBUS_RTN is Task 6 fix round 1's own new net (the coordinator's ruling that the CM
    # choke needs both conductors of the pair threaded through it -- see _place_charger()'s
    # own comment on the choke's placement) and ALSO gets no PWR_FLAG, same reasoning as
    # VBUS_F: every pin on it (J2's A12/B12/SH, the CC1/CC2 pull-downs' own far pins,
    # c_vbus_in's own pin, the TVS's own pin, and the CM choke's winding-B pin 3) is
    # passive-typed -- confirmed directly from the exported netlist's own `pintype` field
    # for every node on this net, not assumed -- so there is no power_in pin anywhere on it
    # for ERC's power_pin_not_driven rule to fire against. `kicad-cli sch erc` confirms this
    # empirically too (0 violations with no VBUS_RTN flag added).
    sch.power_flag("VBAT", GRID(X_PWRFLAG0), GRID(Y_PWRFLAG))
    sch.power_flag("VBUS", GRID(X_PWRFLAG0 + PWRFLAG_DX), GRID(Y_PWRFLAG))
    sch.power_flag("VBUS_CHG", GRID(X_PWRFLAG0 + 2 * PWRFLAG_DX), GRID(Y_PWRFLAG))
    sch.power_flag("AGND", GRID(X_PWRFLAG0 + 3 * PWRFLAG_DX), GRID(Y_PWRFLAG))
    sch.power_flag("VDBL_FILT", GRID(X_PWRFLAG0 + 4 * PWRFLAG_DX), GRID(Y_PWRFLAG))

    return sch, refs


def main():
    sch, refs = build()
    OUT.mkdir(parents=True, exist_ok=True)
    sch_path = OUT / "power.kicad_sch"
    sch_path.write_text(sch.render(paper="A2"))
    write_project_stub(OUT.parent / "shook.kicad_pro")  # no-op if already written
    print(f"wrote {sch_path} ({sch_path.stat().st_size} bytes)")
    print(f"reference counters: {sch.ref_counters}")
    return refs


if __name__ == "__main__":
    main()
