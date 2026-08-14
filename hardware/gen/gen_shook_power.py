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
Task 1 vendored) to wl-sync's current @ e21a7bd: `instance_path_prefix`, `find_root_uuid()`
and `find_sheet_instance_path()` did not exist in the vendored copy, because Task 3's own
gen_shook.py only ever built the hierarchy ROOT, where the (missing) feature's absence is
invisible. This is wl-shook's first CHILD sheet, so it is the first task to need it. See
that file's own header comment for the full backport note.

--------------------------------------------------------------------------------------
PART SELECTION -- three real parts had no stock KiCad symbol and needed one added to
hardware/lib/wl-shook.kicad_sym via hardware/gen/gen_wl_shook_lib.py (LM2660, DIO5508;
ADXL354 was Task 3's). Full survey and datasheet evidence live in task-4-report.md; summary
of the two load-bearing decisions:

1. CHARGER IC / INTERLOCK POLARITY -- DIO5508 (DIOO Microcircuits), EP-SOIC8/EP-MSOP8.
   Its CE pin (8) is CONFIRMED ACTIVE-HIGH from the real datasheet's own Pin Descriptions
   table (Rev 1.6): "A high input will put the device in the normal operating mode.
   Pulling the CE pin to low level will put the DIO5508 into disable mode." Every
   mainstream alternative surveyed (TI BQ24072/73/74/75/79, BQ24080/81, BQ24040/41/45;
   Microchip MCP73871, MCP73833/4) either has the OPPOSITE polarity (BQ2407x/BQ2408x are
   confirmed active-LOW CE) or no externally-driven enable pin at all (MCP73833/4's own
   automatic-power-down has no external control line) -- and in every one of those cases,
   the part with a real CE pin is packaged VQFN/VSON/WSON, which this project's hand-
   solderable BOM constraint ("no BGA or QFN") excludes on the same grounds wl-sync's own
   AD8436 LFCSP-vs-QSOP judgement call already established: leadless is leadless, whatever
   its marketing name. DIO5508 is the one real, verified part found in a genuinely leaded
   package (EP-SOIC8: real gull-wing leads plus a thermal pad -- the same class already
   accepted in this design lineage for TPS7A4901's HVSSOP-8-1EP in wl-sync's own power
   sheet, not a QFN/VSON in disguise) with an actual, externally-driven, correctly-
   documented CE pin.

2. DOUBLER FREQUENCY -- LM2660 (TI SNVS135E), SOIC-8, configured as a POSITIVE VOLTAGE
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
   recommendation) this mode needs at start-up.

3. PRECISION REFERENCE SOURCING -- +3V0REF (REF3030, TI, SOT-23-3) is fed from +5V5, NOT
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
# sheet-boundary level instead of the pin-resolution level.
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
FOOTPRINT_C_BULK = "Capacitor_SMD:C_1206_3216Metric"        # 10uF/47uF class -- one size up
# from wl-sync's own 0805 bulk-cap choice: this sheet's bulk values run up to 47uF (the
# doubler's pump/output caps), which is more comfortably realised in ceramic at 1206 than
# 0805 at this project's stated dielectric/voltage margins.
FOOTPRINT_DIODE = "Diode_SMD:D_SOD-123"                      # 1N5817 -- SMD equivalent of
# the datasheet's own THT DO-41 recommendation (Diode_THT is not a registered library here,
# and this whole board is SMD-first); SOD-123 is comfortably rated for the small bootstrap
# current D1 actually carries (charging a 47uF cap at start-up), well under 1N5817's own 1A.
FOOTPRINT_CONN2 = "Connector_JST:JST_PH_S2B-PH-K_1x02_P2.00mm_Horizontal"
FOOTPRINT_USB_C = "Connector_USB:USB_C_Receptacle_GCT_USB4125-xx-x_6P_TopMnt_Horizontal"
FOOTPRINT_SW_DPDT = "Button_Switch_THT:SW_CK_JS202011CQN_DPDT_Straight"
FOOTPRINT_SOIC8 = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"                    # LM2660 -- no EP
FOOTPRINT_SOIC8_EP = "Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.29x3mm"  # DIO5508
FOOTPRINT_SOT223 = "Package_TO_SOT_SMD:SOT-223-3_TabPin2"                  # AP1117-ADJ,
# tab bonded to pin 2 (VO) -- matches AP1117-ADJ's own pin map (1=ADJ, 2=VO, 3=VI) exactly
# the way wl-sync's own LD1117S33TR_SOT223 usage bonds its tab to its own VO pin 2.
FOOTPRINT_SOT23_3 = "Package_TO_SOT_SMD:SOT-23"                            # REF3030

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
X_U_CHG, Y_U_CHG = GRID(180), GRID(60)     # DIO5508 charger

X_U_DBL, Y_U_DBL = GRID(280), GRID(20)     # LM2660 doubler
X_D1, Y_D1 = GRID(280), GRID(90)           # bootstrap Schottky
X_U_LDO, Y_U_LDO = GRID(360), GRID(20)     # AP1117-ADJ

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


def two_pin(sch, libname, symname, ref_prefix, value, x, y, net1, net2, footprint=""):
    """Place a 2-pin part between two labeled nets -- local copy of the same helper
    gen_mule.py/gen_breakout_power.py each carry (kicad_sch.py is this project's shared
    machinery, not gen_breakout_power.py itself; see hardware/README.md)."""
    ref = sch.next_ref(ref_prefix)
    pins = sch.place(libname, symname, ref, value, x, y, footprint=footprint)
    x1, y1 = pin_pos(x, y, pins["1"])
    sch.label(net1, x1, y1)
    x2, y2 = pin_pos(x, y, pins["2"])
    sch.label(net2, x2, y2)
    return ref


def _place_cell_and_switch(sch, refs):
    """Step 1: one protected Li-ion cell on a JST-PH connector, DPDT power switch.

    The cell's own raw terminal (VCELL, local -- not a contract net) feeds the charger's
    BAT pin directly and switch pole 1's common: the cell sits ON the charger, and the
    switch is DOWNSTREAM of it, exactly as the brief specifies -- charging works with the
    box switched off, because nothing in the charge path (J1 -> U_CHG's BAT pin) passes
    through the switch at all.

    Pole 1 (unit 1) gates VCELL -> VBAT (the contract net every regulator downstream reads
    from): common=VCELL, one throw=VBAT, the other throw left open (a DPDT used as a plain
    ON/OFF switch uses one throw per pole; the second throw is simply unconnected).

    Pole 2 (unit 2) is the interlock (spec Sec 5.3, brief Step 2): common=SW_CHG_INH (wired
    straight to the charger's CE pin in _place_charger()), one throw=AGND (the SAME throw
    position pole 1 uses for VBAT, since both poles move together on one actuator -- so
    "switch ON" simultaneously connects VCELL->VBAT AND pulls CE to AGND), the other
    throw=VCELL (so "switch OFF" leaves CE reading VCELL, a solid battery-voltage logic
    high well above DIO5508's TTL/CMOS threshold, per gen_wl_shook_lib.py's own DIO5508
    comment -- CE is ACTIVE-HIGH, so this is charging ENABLED when off, DISABLED when on).

    This is the whole interlock, built from ordinary switch contacts: no logic, nothing to
    trust beyond a mechanical DPDT actuator moving both poles together.
    """
    refs["cell_conn"] = []
    refs["switch"] = []

    j1_ref = sch.next_ref("J")
    j1_pins = sch.place(
        "Connector_Generic", "Conn_01x02", j1_ref, "Battery cell (JST-PH)",
        X_J1, Y_J1, footprint=FOOTPRINT_CONN2,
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
    )
    x, y = pin_pos(X_SW1, Y_SW1, p1_pins["2"])
    sch.label("VCELL", x, y)
    x, y = pin_pos(X_SW1, Y_SW1, p1_pins["1"])
    sch.label("VBAT", x, y)
    x, y = pin_pos(X_SW1, Y_SW1, p1_pins["3"])
    sch.no_connect(x, y)

    # Pole 2: B(5)=common=SW_CHG_INH, A(4)=AGND (ON position), C(6)=VCELL (OFF position).
    p2_y = Y_SW1 + SAT_DY
    p2_pins = sch.place(
        "Switch", "SW_DPDT_x2", sw1_ref, "Power (DPDT)",
        X_SW1, p2_y, unit=2, footprint=FOOTPRINT_SW_DPDT,
    )
    x, y = pin_pos(X_SW1, p2_y, p2_pins["5"])
    sch.label("SW_CHG_INH", x, y)
    x, y = pin_pos(X_SW1, p2_y, p2_pins["4"])
    sch.label("AGND", x, y)
    x, y = pin_pos(X_SW1, p2_y, p2_pins["6"])
    sch.label("VCELL", x, y)
    refs["switch"].append(sw1_ref)


def _place_charger(sch, refs):
    """Step 2: USB-C sink (5.1k on each CC pin, no PD negotiation) and the DIO5508 charger,
    programmed to ~500mA, with the interlock wired to its CE pin.

    CE POLARITY (the single easiest thing on this sheet to get backwards, per the brief):
    DIO5508's CE (pin 8) is ACTIVE-HIGH, confirmed from the real datasheet's own Pin
    Descriptions table (Rev 1.6) -- "A high input will put the device in the normal
    operating mode. Pulling the CE pin to low level will put the DIO5508 into disable
    mode." CE is wired straight to SW_CHG_INH (no inverter, no extra logic): the switch
    wiring in _place_cell_and_switch() already produces exactly "low when ON, high when
    OFF" on that net, which is exactly what an active-high CE needs for "disabled whenever
    the switch is ON". Get this backwards (e.g. by copying a BQ2407x-family active-LOW
    assumption, which is what half the mainstream alternatives use) and the interlock would
    ENABLE charging when the switch is ON instead of disabling it -- the opposite of the
    Global Constraint.

    WHAT THE INTERLOCK DOES NOT COVER (spec Sec 5.4, brief Step 2): plugging a USB cable in
    bonds this board's ground to mains earth through the VBUS return the instant the
    connector mates, whether or not the charger is actually enabled -- CE stops CURRENT,
    it does not and cannot stop that galvanic path. Nothing on this board catches that.
    VBUS_DET (see _place_vbus_det() below) drives the USB-CONNECTED indicator on the Task 7
    sheet, and that indicator is the ONLY defence against a cable left plugged in without
    charging.
    """
    refs["cc_r"] = []

    j2_ref = sch.next_ref("J")
    j2_pins = sch.place(
        "Connector", "USB_C_Receptacle_PowerOnly_6P", j2_ref, "USB-C (power only)",
        X_J2, Y_J2, footprint=FOOTPRINT_USB_C,
    )
    j2_map = {
        "A9": "VBUS", "B9": "VBUS", "A12": "AGND", "B12": "AGND", "SH": "AGND",
        "A5": "CC1", "B5": "CC2",
    }
    for num, net in j2_map.items():
        x, y = pin_pos(X_J2, Y_J2, j2_pins[num])
        sch.label(net, x, y)
    refs["j2"] = j2_ref

    # 5.1k sink-advertisement resistors, CC1/CC2 to AGND (brief Step 2, verbatim value).
    r_cc1 = two_pin(sch, "Device", "R", "R", "5.1k", X_CC, Y_CC, "CC1", "AGND", footprint=FOOTPRINT_R)
    r_cc2 = two_pin(sch, "Device", "R", "R", "5.1k", X_CC + SAT_DX, Y_CC, "CC2", "AGND", footprint=FOOTPRINT_R)
    refs["cc_r"] += [r_cc1, r_cc2]

    # USB entry bypass, VBUS to AGND.
    c_vbus_in = two_pin(sch, "Device", "C", "C", "1uF", X_CC, Y_CC + SAT_DY, "VBUS", "AGND", footprint=FOOTPRINT_C_SMALL)
    refs["vbus_in_c"] = c_vbus_in

    u_ref = sch.next_ref("U")
    u_pins = sch.place(
        "wl-shook", "DIO5508", u_ref, "DIO5508", X_U_CHG, Y_U_CHG, footprint=FOOTPRINT_SOIC8_EP,
    )
    u_map = {
        "4": "VBUS",       # VCC -- charger's own input supply
        "3": "AGND",       # GND
        "5": "VCELL",      # BAT -- charges the raw cell directly, upstream of the switch
        "1": "AGND",       # TEMP -- grounded to disable temperature-sense (no NTC on this
        # protected cell's own leads; datasheet's own Pin Descriptions table: "The
        # temperature sense function can be disabled by grounding the TEMP pin.")
        "8": "SW_CHG_INH",  # CE -- the interlock, active-high (see docstring above)
        "7": "CHG_STAT",   # CHRGb -- open-drain, pulled up below
        "6": "CHG_DONE",   # DONE -- open-drain, pulled up below (not a contract net --
        # nothing downstream consumes it yet, but a real IC output pin gets a real,
        # correctly-terminated net rather than being left floating)
    }
    for num, net in u_map.items():
        x, y = pin_pos(X_U_CHG, Y_U_CHG, u_pins[num])
        sch.label(net, x, y)
    refs["u_chg"] = u_ref

    # PROG: R_PROG to AGND sets charge current. I_BAT[mA] = 1000 / R_PROG[kOhm] (datasheet
    # Pin Descriptions, pin 2) -- 2.00k gives 500mA, matching the brief's own "~500mA,
    # 4-5h refill" target exactly (1000/2.00 = 500).
    r_prog = two_pin(
        sch, "Device", "R", "R", "2.00k",
        X_U_CHG - SAT_DX, Y_U_CHG, "PROG_NODE", "AGND", footprint=FOOTPRINT_R,
    )
    px, py = pin_pos(X_U_CHG, Y_U_CHG, u_pins["2"])
    sch.label("PROG_NODE", px, py)
    refs["prog_r"] = r_prog

    # BAT-pin stability cap (datasheet: "The output pin of the regulator requires a
    # minimum of 10uF capacitor... connected from this pin to ground to ensure stability").
    c_vcell = two_pin(
        sch, "Device", "C", "C", "10uF",
        X_U_CHG + SAT_DX, Y_U_CHG - SAT_DY, "VCELL", "AGND", footprint=FOOTPRINT_C_BULK,
    )
    refs["vcell_c"] = c_vcell

    # CHRGb/DONE pull-ups, to VBUS (not to +5V5/+3V0REF): when no cable is present, VBUS
    # itself is 0V, so both status nets sit at a clean, unambiguous 0V rather than a
    # false-looking "not charging" level borrowed from a battery-derived rail that stays
    # alive with no cable in at all -- consistent with the design spec's own framing that
    # charge status is "only meaningful with a cable in" (Sec 6): a status net that can only
    # read a real level when the thing it is reporting on is physically present is the
    # more honest failure mode, and Task 7's own indicator logic is what combines this with
    # VBUS_DET, not this sheet.
    r_stat_pu = two_pin(sch, "Device", "R", "R", "10.0k", X_U_CHG + SAT_DX, Y_U_CHG, "CHG_STAT", "VBUS", footprint=FOOTPRINT_R)
    r_done_pu = two_pin(sch, "Device", "R", "R", "10.0k", X_U_CHG + SAT_DX, Y_U_CHG + SAT_DY, "CHG_DONE", "VBUS", footprint=FOOTPRINT_R)
    refs["stat_pu_r"] = [r_stat_pu, r_done_pu]


def _place_doubler(sch, refs):
    """Step 3: LM2660 charge-pump doubler (VBAT -> ~2xVBAT raw) into an AP1117-ADJ LDO
    (-> +5V5). See gen_wl_shook_lib.py's own LM2660 comment block for the full doubler-mode
    pin repurposing (pins silkscreened GND/OUT/V+ do NOT mean what they say in this mode)
    and this file's own module docstring item 2 for the 80kHz-vs-~85kHz frequency accounting.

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
    d1_pins = sch.place("Diode", "1N5817", d1_ref, "1N5817", X_D1, Y_D1, footprint=FOOTPRINT_DIODE)
    ax, ay = pin_pos(X_D1, Y_D1, d1_pins["2"])
    sch.label("VBAT", ax, ay)
    kx, ky = pin_pos(X_D1, Y_D1, d1_pins["1"])
    sch.label("VDBL_RAW", kx, ky)
    refs["d1"] = d1_ref

    # Pump cap (CAP+/CAP-) and output reservoir cap (VDBL_RAW/AGND), 47uF each -- matching
    # the datasheet's own Figure 21 worked example (doubler feeding a downstream LDO, the
    # exact same topology used here), not an arbitrarily chosen value.
    c_pump = two_pin(sch, "Device", "C", "C", "47uF", X_U_DBL - SAT_DX, Y_U_DBL, "PUMP_P", "PUMP_N", footprint=FOOTPRINT_C_BULK)
    c_out = two_pin(sch, "Device", "C", "C", "47uF", X_U_DBL, Y_U_DBL + SAT_DY, "VDBL_RAW", "AGND", footprint=FOOTPRINT_C_BULK)
    refs["dbl_c"] += [c_pump, c_out]
    # This same 47uF output cap also serves as U_LDO's own input cap below (one net,
    # VDBL_RAW, one cap already sitting on it) -- not a third, redundant capacitor, same
    # reasoning gen_breakout_power.py's own pi_filter() docstring already gives for its
    # analogous case.

    ldo_ref = sch.next_ref("U")
    ldo_pins = sch.place(
        "Regulator_Linear", "AP1117-ADJ", ldo_ref, "AP1117-ADJ", X_U_LDO, Y_U_LDO, footprint=FOOTPRINT_SOT223,
    )
    ldo_map = {"3": "VDBL_RAW", "2": "+5V5", "1": "LDO_FB"}  # VI, VO, ADJ
    for num, net in ldo_map.items():
        x, y = pin_pos(X_U_LDO, Y_U_LDO, ldo_pins[num])
        sch.label(net, x, y)
    refs["u_ldo"] = ldo_ref

    # Vout = Vref*(1 + R1/R2), Vref=1.25V (typ, standard for this LM317-style adjustable-
    # LDO family -- AP1117-ADJ's own primary datasheet PDF returned HTTP 403 from two
    # independent hosts during this task; 1.25V is corroborated by search-indexed datasheet
    # text quoting 1.225/1.250/1.275V min/typ/max, and is the industry-standard reference
    # for every pin-compatible part in this family (LM317, LM1117-ADJ, LD1117-ADJ,
    # AMS1117-ADJ) by design intent -- see task-4-report.md for the full sourcing note).
    # R1=34.0k, R2=10.0k (both E96 1%): Vout = 1.25*(1+34.0/10.0) = 5.500V exactly.
    r1 = two_pin(sch, "Device", "R", "R", "34.0k", X_U_LDO - 2 * SAT_DX, Y_U_LDO, "+5V5", "LDO_FB", footprint=FOOTPRINT_R)
    r2 = two_pin(sch, "Device", "R", "R", "10.0k", X_U_LDO - 2 * SAT_DX, Y_U_LDO + SAT_DY, "LDO_FB", "AGND", footprint=FOOTPRINT_R)
    cff = two_pin(sch, "Device", "C", "C", "10nF", X_U_LDO - SAT_DX, Y_U_LDO, "+5V5", "LDO_FB", footprint=FOOTPRINT_C_SMALL)
    c_ldo_out = two_pin(sch, "Device", "C", "C", "10uF", X_U_LDO, Y_U_LDO + SAT_DY, "+5V5", "AGND", footprint=FOOTPRINT_C_BULK)
    refs["ldo_r"] = [r1, r2]
    refs["ldo_c"] = [cff, c_ldo_out]


def _place_reference(sch, refs):
    """Step 4: REF3030 (TI, SOT-23-3), 3.000V precision reference, fed from +5V5 (see
    module docstring item 3 for why not VBAT directly). REF30E grade (REF3030EAIDBZR):
    +-0.1% initial accuracy, 15-20ppm/C drift, +-10mA max output -- comfortable margin
    over the ADXL354's own 150uA (part-selection.md Sec 2.8) plus whatever modest current
    Task 6's own pedestal divider draws once it exists (not built on this sheet -- see
    module docstring).

    Powering the ADXL354 from this reference rather than from a rail is the entire point
    of this part existing: the accelerometer's sensitivity is ratiometric to its own
    supply (design spec Sec 4.1), so a rail that sags with state of charge would make
    sensitivity itself drift across a session -- a slow, invisible gain error sitting
    underneath the same behavioural threshold the pedestal is meant to make trustworthy.
    """
    u_ref = sch.next_ref("U")
    u_pins = sch.place(
        "Reference_Voltage", "REF3030", u_ref, "REF3030EAIDBZR", X_U_REF, Y_U_REF, footprint=FOOTPRINT_SOT23_3,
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
    than exposing raw unfiltered VBUS directly to that sheet's own input.
    """
    r_hi = two_pin(sch, "Device", "R", "R", "10.0k", X_VBUSDET, Y_VBUSDET, "VBUS", "VBUS_DET", footprint=FOOTPRINT_R)
    r_lo = two_pin(sch, "Device", "R", "R", "10.0k", X_VBUSDET, Y_VBUSDET + SAT_DY, "VBUS_DET", "AGND", footprint=FOOTPRINT_R)
    refs["vbusdet_r"] = [r_hi, r_lo]


def _place_annotations(sch):
    """On-sheet documentation notes (brief Steps 2-3, and the task's own required
    call-outs) -- Sch.text() takes one line at a time (kicad_sch.py's own gotcha: a raw
    newline in a (text ...) element makes KiCad refuse to load the file), so each note is
    wrapped into short lines here rather than passed as one multi-line string.
    """
    lines_interlock = [
        "INTERLOCK: Charger enable is gated by the power switch. Charging while the",
        "device is running would bond the analog reference to mains earth and break",
        "wl-sync Sec 5.3's loop-free premise. This is the interlock, not a preference.",
        "SW_CHG_INH -> U_CHG (DIO5508) pin 8, CE. CE is ACTIVE-HIGH (DIO5508 datasheet,",
        "Pin Descriptions, pin 8): high=enabled, low=disabled. Switch ON pulls CE to",
        "AGND (disabled); switch OFF lets CE read VCELL (enabled). Get this backwards",
        "and the interlock enables charging exactly when it must not.",
    ]
    lines_residual = [
        "RESIDUAL RISK (spec Sec 5.4): plugging the USB cable in bonds this board's",
        "ground to mains earth through the VBUS return whether or not charging is",
        "enabled -- the interlock above stops CURRENT, not this galvanic path. Nothing",
        "on this sheet catches that. VBUS_DET drives the USB-CONNECTED indicator on the",
        "Task 7 sheet; that indicator is the ONLY defence against a cable left plugged",
        "in without charging.",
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
    lines_ref = [
        "+3V0REF is not a rail: it supplies the ADXL354 directly and (via a divider on",
        "the Task 6 sheet, not this one) the 0.250V pedestal. The ADXL354's sensitivity",
        "is ratiometric to its own supply, so powering it from a battery-derived rail",
        "would make sensitivity track state of charge -- a slow, invisible gain drift",
        "across a session. Sourced from +5V5, not VBAT directly, for headroom margin",
        "across the full 3.0-4.2V battery range (see this file's own module docstring).",
    ]
    y = Y_NOTE0
    for block in (lines_interlock, lines_residual, lines_doubler, lines_ref):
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

    # PWR_FLAGs: VBAT, VBUS, AGND -- the three contract-or-local nets with no genuine
    # power_out pin of their own anywhere on this sheet (every OTHER net that needs one has
    # a real driver: VCELL from U_CHG's BAT pin, +5V5 from U_LDO's VO pin, +3V0REF from
    # U_REF's OUT pin -- flagging those too would trip ERC's pin_to_pin "two power outputs
    # connected" rule instead of satisfying anything, same reasoning kicad_sch.py's own
    # power_flag() docstring gives). VBAT's only pins are the switch's own passive contact
    # and LM2660's power_in-typed silkscreen-GND pin (doubler mode) -- no power_out anywhere
    # on that net. VBUS's only pins are the USB-C connector's own passive VBUS contacts and
    # DIO5508's power_in-typed VCC pin -- a connector, like a switch, never itself "drives" a
    # net in ERC's sense. AGND is touched by many passive/power_in pins and none typed
    # power_out, the same as every other sheet's ground net in this project.
    sch.power_flag("VBAT", GRID(X_PWRFLAG0), GRID(Y_PWRFLAG))
    sch.power_flag("VBUS", GRID(X_PWRFLAG0 + PWRFLAG_DX), GRID(Y_PWRFLAG))
    sch.power_flag("AGND", GRID(X_PWRFLAG0 + 2 * PWRFLAG_DX), GRID(Y_PWRFLAG))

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
