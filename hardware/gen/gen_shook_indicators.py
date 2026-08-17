"""Generator for hardware/shook/sheets/indicators.kicad_sch -- Task 7 of
docs/superpowers/plans/2026-08-13-wl-shook.md (.superpowers/sdd/2026-08-13-wl-shook/
task-7-brief.md): the wl-shook INDICATORS AND CONTROLS sheet, the LAST of the four
schematic sheets. A momentary battery gauge (quad comparator, three LEDs, gated
entirely by a TEST button), a charge-status LED driven from the charger's own status
pin, and a USB-CONNECTED warning LED built to be genuinely unmissable and to work even
with a dead battery.

Modelled directly on hardware/gen/gen_shook_detector.py (Task 6), the immediately
preceding generator of this exact kind in this repo -- per the brief's own instruction:
same GRID()/two_pin()/per-stage _place_X(sch, refs) decomposition, same build()/main()
split, same on-sheet annotation style, same instance_path_prefix wiring for a CHILD
sheet, same SIBLING-SHEET REFERENCE COLLISION handling -- extended here to THREE
siblings (power.kicad_sch, frontend.kicad_sch AND detector.kicad_sch, all already
committed), the highest-risk mechanical step this task's own brief calls out by name.

--------------------------------------------------------------------------------------
THE CONSTRAINT ON THIS SHEET THAT IS NOT AN ELECTRICAL ONE (task framing, spec Sec.6):
"All indicators face the experimenter. None face the animal." A continuously lit LED
is a light source in the behavioural environment; a blinking one is worse. This is why
the gauge is MOMENTARY (lit only while TEST_BTN is held) rather than continuous -- and
that single design choice does two jobs at once, not one: it keeps a light source out
of the behavioural environment, AND (the reason nobody writes down) it removes most of
the indicator current budget, since LEDs dominate the board's 6-10mA total (spec Sec.5.1).
Recorded as a schematic text block below (_place_annotations(), "EXPERIMENTER-FACING
PANEL") so Task 10's floorplan acts on it rather than rediscovering it -- a constraint
that lives only in a spec is one a layout can silently violate.
--------------------------------------------------------------------------------------
NET-NAME CONTRACT -- task-7-brief.md's own Interfaces block lists exactly 4 produced
names and this file matches them character-for-character (checked by CONTRACT_NETS
below and cross-referenced against every net actually emitted): TEST_BTN, GAUGE1,
GAUGE2, GAUGE3. Documented consumed: VBAT, VBUS_DET, CHG_STAT, +3V0REF, AGND (Task 4).

A FIFTH net, VBUS (raw, not the divided VBUS_DET), is ALSO consumed here and is NOT in
the brief's documented Consumes list -- a deliberate, reasoned deviation, not an
oversight, explained in full under "WHY THIS SHEET ALSO CONSUMES RAW VBUS" below and
flagged prominently again in task-7-report.md. Both charge-status and USB-CONNECTED
are, by construction, facts about the USB port -- and both must stay correctly
readable regardless of the power switch position (spec Sec.5.1: the charger sits
upstream of the switch, so normal charging happens WITH THE SWITCH OFF) and regardless
of battery state (down to and including a fully dead or physically removed cell, for
USB-CONNECTED specifically -- see its own section below). No documented consumed net
can supply that: VBAT/+3V0REF both require the switch ON (wrong precondition -- would
leave the charge-status LED dark during ordinary switch-off charging, the very case it
exists to show), and VBUS_DET's own fixed 5k Thevenin source resistance (power sheet's
existing 10k/10k divider) cannot deliver bright LED drive current on its own. Raw VBUS
is the only project net that is present exactly when a cable is plugged in and nothing
else, which is exactly the precondition both of these indicators need.
--------------------------------------------------------------------------------------
STEP 1 -- MOMENTARY BATTERY GAUGE.

PART: LM339 (Texas Instruments -- also sold historically as National Semiconductor;
this exact part number, package and pin table confirmed against TWO independent
primary sources this session: (a) the real datasheet, TI SNOSBJ3E "LM139-N, LM239-N,
LM2901-N, LM3302-N, LM339-N Low-Power Low-Offset Voltage Quad Comparators", retrieved
and read in full, and (b) this project's own kicad_sch.py parser run directly against
the stock Comparator.kicad_sym LM339 entry -- both agree exactly on every pin number:
Pin Configuration table (package: 14-Pin CDIP/SOIC/PDIP): OUTPUT2=1, OUTPUT1=2, V+=3,
INPUT1-=4, INPUT1+=5, INPUT2-=6, INPUT2+=7, INPUT3-=8, INPUT3+=9, INPUT4-=10,
INPUT4+=11, GND=12, OUTPUT4=13, OUTPUT3=14. KiCad's own unit numbering does NOT match
the datasheet's own channel numbering one-to-one (KiCad unit 3 carries the datasheet's
"Channel 4" pins {10,11,13}, unit 4 carries "Channel 3" pins {8,9,14}) -- confirmed
directly via kicad_sch.py's own unit_pins(), not assumed from pin-number adjacency,
and irrelevant electrically since every wire below is placed by PIN NUMBER, not by
"channel" label.

WHY LM339 (matches the brief's own "quad comparator" wording exactly): SOIC-14, hand-
solderable, matching this board's other quad SOIC-14 IC (MCP6004, already qualified on
frontend.kicad_sch/detector.kicad_sch); genuinely a "quad" (four largely-independent
comparators, one per gauge threshold, with one spare -- see "UNUSED FOURTH CHANNEL"
below); OPEN-COLLECTOR outputs are exactly the right electrical type for the
"sink-through-an-LED" bar-graph topology below, needing no separate driver stage.

ELECTRICAL CHARACTERISTICS USED, all from the SNOSBJ3E datasheet's own "Electrical
Characteristics: LM239, LM339, LM2901, LM3302" table (V+=5Vdc, TA=25C unless noted --
the LM239/LM339 column specifically, not the tighter-binned "A" grade):
    Supply current, RL=infinity on all 4 comparators: 0.8mA typ / 2.0mA max
    Input offset voltage: 2.0mV typ / 5.0mV max
    Input bias current: 25nA typ / 250nA max
    Input common-mode voltage range: 0V to V+ - 1.5V  <- load-bearing, see below
    Output sink current (VIN-=1V, VIN+=0V, VO<=1.5V): 6.0mA min / 16mA typ
    Saturation voltage (ISINK<=4mA): 250mV typ / 400mV max  <- the tabulated point this
        sheet's own gauge-LED resistor is deliberately sized against, see STEP 1 below
    Output leakage current (comparator OFF): 0.1nA typ / 1.0uA max -- confirms an
        unlit gauge LED really does draw ~nothing extra while the gauge IS powered

TOPOLOGY -- classic bar-graph "fuel gauge" via three level comparators, IN- common:
Each channel's IN- is tied to VBAT_SENSE (a divided proxy of the battery voltage, common
to all three -- built once, see "VBAT_SENSE DIVIDER" below); each channel's own IN+ is
its own individual threshold tap off +3V0REF (its own two-resistor divider, see
"THRESHOLD LADDER" below). Output is open-collector: LOW (sinking) when IN+ < IN-, i.e.
when VBAT_SENSE (the battery) is ABOVE that channel's own threshold -- so as the battery
depletes and VBAT_SENSE falls, the HIGHEST-threshold channel (GAUGE3) goes dark first,
then GAUGE2, leaving GAUGE1 (the lowest threshold) lit longest -- the standard "how many
bars are lit" fuel-gauge reading, built from the "OR of independent level detectors"
topology rather than anything sequential.

GATING -- EVERYTHING in this circuit block (LM339's own V+, all three gauge LEDs' own
drive current) is switched by TEST_BTN, and ONLY by TEST_BTN -- no exception, matching
the brief's "lit only while held" literally. TEST_BTN itself gates VBAT (the brief's own
documented Consumes list), not a regulated rail: a momentary SPST pushbutton (SW1) sits
between VBAT and the TEST_BTN net; TEST_BTN net is LM339's own V+ (unit 5) and the
supply-side of every gauge LED's own series resistor. Released, TEST_BTN net floats to
0V (nothing else drives it -- there is no pull-down needed since a floating, unpowered
comparator with floating gauge-LED anodes draws and shows nothing), and every part in
this block (comparator + 3 LEDs) is at 0V, drawing 0mA.

WHY GATE VBAT, NOT +5V5, EVEN THOUGH +5V5 GIVES BETTER HEADROOM -- considered and
rejected. +5V5 is NOT in task-7-brief.md's documented Consumes list (only VBAT,
VBUS_DET, CHG_STAT, +3V0REF, AGND are); +3V0REF, the other regulated rail that IS
documented, is numerically no better than VBAT's own worst case (3.0V established in
Task 4, see "GAUGE-LED SERIES RESISTOR" below) and is separately disqualified on its
own current budget (REF3030 is rated +-10mA max output, Task 4's own docstring already
earmarks its remaining headroom for "whatever modest current [a] divider draws" --
three gauge LEDs sinking several mA simultaneously would eat most or all of that
rating, a precision voltage reference is the wrong thing to run switched LED current
through in any case). VBAT is the one supply this circuit is explicitly chartered to
measure AND the one documented net left that can plausibly source LED current -- using
it for both jobs costs headroom (VBAT's own 3.0-4.2V full-discharge range is a much
smaller design constraint than +5V5's ~5.34-5.61V) but stays inside the documented
contract. The consequence -- gauge LED brightness itself varies with VBAT, dimmer near
end of discharge -- is accepted and stated plainly on the sheet and below, not hidden;
see "GAUGE-LED SERIES RESISTOR".

VBAT_SENSE DIVIDER -- one 2-resistor divider, VBAT -> R_vs_hi -> VBAT_SENSE -> R_vs_lo
-> AGND, common to all three comparators' own IN- pins. NOT gated by TEST_BTN (a 2-
terminal SPST pushbutton has exactly one make/break contact and already gates the
LED/comparator supply path -- gating a second, independent net through the same
mechanical contact is not possible without a second pole, and this divider's own
quiescent draw is small enough that leaving it permanently connected is the right
trade; see "QUIESCENT CURRENT" below for the actual number). R_vs_lo=100k, R_vs_hi=301k
(E96; exact 3x would be 300k, not an E96 value) -- realized ratio
100/(100+301)=0.249377 (vs the ideal 0.25, -0.25%). Large (100k-class) resistors
deliberately, not the 10k-class VBUS_DET already uses on the power sheet: this divider
only needs to bias a comparator input whose own bias current is 25nA typ/250nA max
(negligible against even a 401k Thevenin source -- 250nA*401k=100uV, dwarfed by the
~300mV gaps between gauge thresholds) and large resistors are what keep its own
always-on quiescent draw small.

THRESHOLD LADDER -- three INDEPENDENT 2-resistor dividers off +3V0REF (brief Step 1:
"against +3V0REF through a divider"), not one shared series ladder. Independent
dividers were chosen over a single 4-resistor string deliberately: the three target
taps (see below) are close together as a FRACTION of +3V0REF (29-32% of full scale),
which would force a single series ladder's own resistors into an extremely uneven
ratio (the two closest-spaced taps would need adjacent segment resistors differing by
roughly 45x, computed the same way as the realized-voltage table below) for no
benefit -- three independent dividers let each threshold be sized, and independently
retargeted later, without recomputing the other two. All three share R_lo=100k
(matching VBAT_SENSE's own scale, for the same low-quiescent-draw reason) with an
individually computed R_hi.

*** GAUGE THRESHOLD VOLTAGES FOLLOW THE DISCHARGE CURVE, NOT AN EVEN QUARTERING --
RULED 2026-08-15 (plan amended, commit 10147c1), AND STILL FLAGGED PROVISIONAL. ***
The sheet this generator originally produced used an even quartering of VBAT's
established 3.0-4.2V operating window (Task 4) -- 3.3V/3.6V/3.9V target -- and
flagged that default explicitly provisional rather than picking it silently. That
caution was correct, and the ruling is that even quartering itself is wrong for this
cell chemistry: a single lithium cell's discharge curve is not linear in voltage.
Most of the usable charge sits between 3.9V and 3.7V, where the curve is flat; below
roughly 3.6V it falls away steeply, so a first warning that trips at 3.3V arrives
when almost nothing is left.

This gauge carries more weight than an ordinary fuel gauge because spec decision 9
declined a low-battery cutoff: a cell that goes flat mid-session drops this board's
own output to 0V, which the downstream comparator reads as stillness, so the task
runs ungated for the rest of the day with nothing else catching that failure in real
time -- this gauge is the ONLY warning it ever gets. At the spec's own 6-10mA draw, a
week of sessions costs roughly 320mAh, about 16% of a 2000mAh cell (spec Sec.5.1), so
the first trip is set to leave a full week of sessions in reserve, not a token
margin: tripping at 3.70V leaves roughly a quarter of the charge, real warning rather
than a countdown.

No specific cell part number has been ordered (power.kicad_sch's own J1 value is
still literally "Battery cell (JST-PH)", generic), so there is STILL no real
discharge curve to fit these thresholds to, and this project's own discipline ("do
not guess at a datasheet number -- say it is unsourced") still applies exactly here
-- the 3.90V/3.70V/3.50V targets below are a chemistry-informed default, not a claim
about state-of-charge percentage for this specific unordered cell. Recomputing these
against a real cell's own datasheet discharge curve once one is actually ordered is
booked as a TASK 13 (order and assemble) procurement follow-up, not silently
dropped -- see this sheet's own annotation. Realized (E96 resistors, computed below,
not forced exact):
    GAUGE1 (lowest threshold):  target 3.50V, R_hi=243k -> realized 3.507V (+7mV)
    GAUGE2 (mid threshold):     target 3.70V, R_hi=226k -> realized 3.690V (-10mV)
    GAUGE3 (highest threshold): target 3.90V, R_hi=210k -> realized 3.881V (-19mV)
Retargeting any one of these later is a single resistor (R_hi on that channel's own
divider) -- the three dividers' independence (above) is what makes that a one-line
change rather than a full ladder recompute.

COMMON-MODE RANGE CHECK -- the datasheet's own "0V to V+ - 1.5V" limit, worst case at
TEST_BTN's own lowest voltage (VBAT=3.0V): ceiling = 3.0 - 1.5 = 1.5V. Every signal
into this comparator (VBAT_SENSE: 0.748-1.047V across VBAT's own 3.0-4.2V range; the
three REF taps: 0.875-0.968V) sits comfortably under that ceiling with real margin
(>=450mV at the worst corner) -- checked against the REAL sourced number, not assumed.

GAUGE-LED SERIES RESISTOR -- R=392ohm (E96) per channel, deliberately sized so the
WORST-CASE-BRIGHT corner (VBAT=4.2V, LED Vf=2.2V typ, comparator Vsat=0.25V typ) lands
close to the comparator's own TABULATED test condition (ISINK<=4mA, VOL 250/400mV
typ/max) rather than extrapolating past it:
    worst-case-bright (VBAT=4.2V, Vf=2.2V typ, Vsat=0.25V typ): I=(4.2-2.2-0.25)/392
        = 4.46mA -- at the edge of, not meaningfully beyond, the tabulated 4mA point.
    typical (VBAT=3.6V nominal, Vf=2.2V typ, Vsat=0.25V typ): I=1.15/392 = 2.93mA
    worst-case-dim (VBAT=3.0V floor, Vf=2.5V max, Vsat=0.4V max, ALL THREE simultaneously
        at their own worst corner): I=0.1/392 = 0.26mA -- genuinely dim, stated
        honestly rather than rounded away. This all-worst-corners-at-once combination
        is conservative, not typical, AND -- worth noting explicitly -- it can only
        ever actually apply to GAUGE1 (the lowest threshold): GAUGE2/GAUGE3 require
        VBAT to be simultaneously ABOVE their own, higher thresholds (3.690V/3.881V) to
        be lit AT ALL, which directly contradicts the VBAT=3.0V assumption the dim
        corner needs -- so GAUGE2 and GAUGE3, whenever they are lit, are never dimmer
        than their own "typical" figures above.
Consequence stated plainly, not hidden: because this whole block is gated by raw VBAT
(see above) rather than a regulated rail, gauge LED BRIGHTNESS itself varies with
battery state -- dimmer near end of discharge. The GAUGE INDICATION (how many LEDs
light) is carried by the threshold comparison, not by brightness; brightness variation
is an accepted, honestly-quantified side effect of the documented-net constraint, not a
second, competing indication channel.

LED PART -- Kingbright APT3216SGC, "Super Bright Green (GaP)", 3.2x1.6mm SMD (the 1206
imperial size -- the "3216" in the part number IS the metric package size, not the more
common "0805" this task's brief text loosely suggested; corrected here against the real
datasheet rather than assumed from the part family's naming pattern).

*** BOM-CLOSURE FIX (2026-08-17, task-4-brief.md, .superpowers/sdd/2026-08-17-wl-shook-
phase1-bom-closure/), CORRECTED (fix round 1) *** This generator originally named
"APTL3216SGC" here. THAT PART NUMBER IS REAL, NOT INVENTED -- Kingbright's own
datasheet for it (Spec No. DSAH7934/1203004620 Rev V.3B, dated 06/30/2021, retrieved
directly from kingbrightusa.com and read in full during this correction) exists and
matches, figure for figure, what this docstring originally cited here: VF=2.2V typ/
2.5V max @ IF=20mA, Iv=8mcd min/18mcd typ @ IF=20mA, 80 degree viewing angle, "Super
Bright Green (GaP)", 1.1mm thick. The original citation was reading a genuine
datasheet for a genuine part correctly -- none of those numbers were fabricated, and
an earlier version of this note wrongly called the value "invented" and described it
as a naming-pattern splice. It was neither; it names a real Kingbright SKU.

THE ACTUAL DEFECT is narrower than first stated: this real, correctly-documented part
returns ZERO hits at DigiKey (confirmed directly, both in the original fix and again
during this correction); LCSC and element14/Newark corroborate (task-4-brief.md's own
distributor check). Kingbright manufactures APTL3216SGC and publishes a real datasheet
for it, but mainstream distributors do not carry it -- a real, genuinely-documented,
correctly-sized-against part can still be nothing anyone can buy, which is a different
and narrower failure than a fictitious part number. Fixed to APT3216SGC -- a
DIFFERENT, DISTRIBUTOR-STOCKED Kingbright series -- confirmed from ITS OWN datasheet
(Spec No. DSAC0900/1203001968 Rev V.18B, dated 12/14/2024, retrieved and read in
full). Chosen because it is stocked and its own VF (2.2V typ/2.5V max) is IDENTICAL
to APTL3216SGC's, not because APTL3216SGC was fictitious. The neighbouring
APTL3216CGCK (also real, also distributor-stocked, also 3.2x1.6mm SMD green) was
considered and REJECTED on separate, still-valid datasheet grounds: it is a different
chip technology (AlGaInP, not this part's own GaP) that Kingbright does not brand
"Super Bright", and its own VF=2.1V typ/2.5V max departs from the 2.2V typ/2.5V max
this sheet's own series-resistor math below already assumes, where APT3216SGC's real
VF matches that assumption exactly -- see below.

Real datasheet: VF=2.2V typ/2.5V max @ IF=20mA (an EXACT match to the value already used
throughout this sheet's own resistor sizing below, both here and in STEP 2 -- NO
resistor value changes as a result of this fix); Iv=5mcd min/12mcd typ @ IF=20mA, 160
degree viewing angle. Used here at a few mA, well below its own 20mA test point (this
generator does not claim a specific mcd figure at 2.9-4.5mA -- not separately
tabulated, and the datasheet's own normalised graph shows luminous intensity falling
roughly linearly with current in this region, so real output is dimmer than the 12mcd
typ headline figure, consistent with "modest, glanceable, not showy" being the actual
design intent for a button-actuated check rather than a continuous display).
Reused for the charge-status LED too (STEP 2) -- same part, same green -- a deliberate
BOM-diversity reduction, not an oversight: see "WHY REUSE THE SAME GREEN LED" under
STEP 2 below for the full reasoning (the short version: it is what makes the USB-
CONNECTED LED, STEP 3, visually the odd one out on the panel).

UNUSED FOURTH CHANNEL -- LM339 places four independent comparators; this gauge only
needs three (brief Step 1: "three thresholds, three LEDs"). The fourth (KiCad unit 4,
real pins IN-=8/IN+=9/OUT=14) is tied off decisively rather than left floating: IN+(9)
-> TEST_BTN (the highest voltage this gated rail ever reaches), IN-(8) -> AGND (the
lowest) -- guarantees IN+ > IN- unconditionally, so this channel's own output stays
open/high-Z by construction, never toggling, never contributing current. OUT(14) is a
genuine no_connect (nothing consumes it -- an open-collector output left floating is
electrically inert, unlike a floating INPUT, which is why the two input pins get
decisive ties here but the output does not need one). Floating BOTH inputs instead
would have risked ERC's own input-not-driven check and, worse, an ill-defined
near-equal-inputs state a real comparator can genuinely oscillate in (SNOSBJ3E Sec 7.3:
"can easily oscillate if the output lead is inadvertently allowed to capacitively
couple to the inputs... during the output voltage transition intervals" for a
near-balanced input pair) -- decisively tied off, this channel never enters that
regime at all.

QUIESCENT CURRENT (TEST_BTN released, device switched ON) -- RECOMPUTED against the
new threshold R_hi values above (fix round 1; the divider network is the quiescent
path, so retargeting the thresholds moves this number too). VBAT_SENSE divider:
VBAT/(100k+301k) = 7.5-10.5uA across VBAT's own 3.0-4.2V range -- unchanged, this
divider was not touched by the threshold ruling. Three REF-ladder dividers combined:
3.000V/(100k+R_hi) summed across the three (now 243k/226k/210k) R_hi values above =
27.6uA (was 26.9uA against the old 267k/232k/210k set -- slightly higher because two
of the three R_hi values are now smaller). Total: ~35-38uA, permanently drawn from
VBAT and +3V0REF whenever the device is switched on, whether or not the button is
ever pressed. Stated exactly because the brief's own reasoning ("momentary... removes
MOST of the current budget") says most, not all -- this is the honest, bounded "not
all" residual, three orders of magnitude below the LED currents it is being compared
against, not a number worth engineering away further.
--------------------------------------------------------------------------------------
STEP 2 -- CHARGE STATUS.

SIGNAL -- CHG_STAT (Task 4's own contract net): BQ21040DBV's own CHRGb pin (open-drain),
already pulled up to raw VBUS by a 10.0k resistor on power.kicad_sch. Real datasheet
behaviour (TI SLUSCE2D, "bq21040 0.8-A, Single-Input, Single-Cell Li-Ion and Li-Pol
Battery Charger", retrieved and read in full this session), Pin Functions table, pin 3:
"Low (FET on) indicates charging and Open Drain (FET off) indicates no Charging or
Charge complete." -- ONE open-drain pin, TWO electrical states, not three. Spec Sec.6's
own table wording ("Charging / full / fault") describes the FUNCTIONAL intent; the
charger IC this board already committed to (Task 4) cannot electrically distinguish
"full" from "fault" from "no cable" from "already finished charging" -- all of those
read identically (CHG_STAT high, LED off) on this pin. Section 8.3.4 of the same
datasheet adds a real, non-obvious quirk worth stating rather than discovering later:
"The CHG̅ terminal is active low only during the first charge cycle... exiting TTDM or
a [VRCH threshold] drop will NOT turn the CHG̅ terminal back on" -- i.e. if a
partially-depleted cell gets topped off in a brief recharge AFTER its first full charge
cycle, this LED will NOT relight to show that top-off happening. Stated on the sheet
(_place_annotations(), "CHARGE STATUS -- WHAT THE LED ACTUALLY MEANS") so nobody reads
more into a dark LED than the part can actually tell them.

TOPOLOGY -- VBUS -> R_chg -> LED (K at CHG_STAT) -> [sunk internally by BQ21040's own
CHRGb FET when charging]. When NOT charging, CHRGb is high-Z and CHG_STAT sits at
essentially the SAME potential as this branch's own supply (VBUS, via the existing
10k pull-up) -- negligible voltage across the LED (only its own <=10uA reverse leakage,
per the LED's own datasheet reverse-current spec), so it stays off, not merely dim.

R_chg=392ohm (E96), sized against the SAME datasheet-tabulated condition discipline as
the gauge LEDs: BQ21040's own "CHG INDICATION" table gives VOL MAX=0.4V at the EXACT
test condition ISINK=5mA -- R_chg is chosen so this branch's own worst-case current
lands at essentially that same 5mA point, not extrapolated past it:
    worst-case-low (VBUS=4.75V, Vf=2.5V max, VOL=0.4V max): I=(4.75-2.5-0.4)/392=4.72mA
    typical (VBUS=5.0V, Vf=2.2V typ, VOL~0.2V est): I~=6.6mA (VOL not tabulated below
        the 5mA point, so this is a slightly-conservative estimate, not an exact figure)
    worst-case-high (VBUS=5.25V, Vf=2.2V typ, VOL~0.15V est): I~=7.4mA
Combined sink on CHG_STAT while charging (this LED's own current, 4.7-7.4mA across
the corners above, PLUS the existing 10k pull-up's own ~0.48-0.53mA): ~5.2-7.9mA
total -- checked directly against BQ21040's own Absolute Maximum Ratings table
("Output sink current, CHG̅: 15mA MAX"): well inside it with real margin, confirmed
rather than assumed, since this branch is new load added onto a net an earlier
task's own part rating already had to satisfy on its own.

WHY REUSE THE SAME GREEN LED AS THE GAUGE -- deliberate, not an oversight. This part
(APT3216SGC) is used FOUR times on this sheet (GAUGE1/2/3 plus this one) rather than
sourcing a separate amber/red "charging" colour. Reasoning: (a) it reduces this small
sheet's own BOM diversity to two LED part numbers total (this one, and the USB one);
(b) more importantly, it means the ONLY visually distinct indicator anywhere on this
panel is USB-CONNECTED (STEP 3) -- bigger package, different colour, continuously live
-- which makes that specific indicator stand out BY CONTRAST against everything else,
reinforcing rather than competing with "bright and unmissable". This is a reasoned,
flagged, revisitable choice (not a claim that colour differentiation between "gauge"
and "charging" has no value) -- Task 10's own panel silkscreen labelling is what
actually disambiguates position on the real board, and a reviewer preferring a second
LED colour for charge status can swap APT3216SGC for an amber/red equivalent in the
same 1206 footprint without touching anything else on this sheet.
--------------------------------------------------------------------------------------
STEP 3 -- USB-CONNECTED INDICATOR. THE SINGLE MOST IMPORTANT CIRCUIT ON THIS SHEET.

WHY: spec Sec.5.4, restated because it is the reason this indicator exists at all.
Plugging a USB cable in bonds this board's ground to mains earth through the VBUS
return WHETHER OR NOT CURRENT FLOWS -- the power-switch interlock (Task 4's own Q1)
stops CHARGE CURRENT, it does not and cannot stop that galvanic path. Nothing else on
this board catches it. This LED is "the only defence" (brief, spec) in a literal sense
-- there is no second, independent mechanism anywhere in this design that also detects
a plugged-in cable -- which is exactly why it is engineered for the fewest possible
dependencies, not the most features.

WHY THIS SHEET ALSO CONSUMES RAW VBUS (repeated from the module-level note above,
because it is the load-bearing decision for THIS specific circuit): this indicator
must work regardless of the power switch position (the hazard exists the instant a
cable mates, independent of switch state) AND regardless of battery state, INCLUDING a
fully dead or physically removed cell -- an "only defence" that stops working exactly
when the board is least trustworthy (a dead/marginal battery) would be a much weaker
defence. VBAT/+3V0REF/+5V5 all require the switch ON and a working cell; VBUS_DET
(Task 4's own divided proxy, the ONLY USB-side net in the brief's documented Consumes
list) is present under exactly the right condition (cable in, full stop) but its own
5k Thevenin source resistance (10k/10k on the power sheet) cannot deliver real LED
drive current without a local gain stage. VBUS itself is present under that same
condition AND is a low-impedance node capable of supplying the current this indicator
actually needs. Using it costs nothing from the battery (see "COMPLETE INDEPENDENCE"
below) and is the only way to build a USB-CONNECTED indicator that is ACTUALLY
unconditional rather than unconditional-with-caveats.

TOPOLOGY -- small-signal NPN switch, base driven by VBUS_DET (the documented sense
signal), collector switching a bright LED fed from raw VBUS (the documented-adjacent
supply, reasoned above):
    VBUS_DET -> R_base(1.0k) -> Q_USB base
    Q_USB emitter -> AGND
    VBUS -> R_led(221ohm) -> LED_USB anode; LED_USB cathode -> Q_USB collector
Cable in: VBUS_DET~=VBUS/2 (power sheet's existing divider) drives Q_USB's base on,
pulling its collector toward AGND, completing the LED's own current path from VBUS.
Cable out: VBUS=VBUS_DET=0V, Q_USB off, LED dark. No pull-down anywhere is needed for
the "off" state -- with no VBUS, there is no supply for the LED to conduct from either.

PART -- MMBT3904 (small-signal NPN, SOT-23). Real datasheet numbers (Diotec
Semiconductor "MMBT3904/MMBT3904-AQ", Version 2025-11-18, retrieved and read in full
this session -- a JEDEC-multisourced, decades-standard part; this exact primary source
was used because onsemi's/Diodes Inc's own hosted PDFs would not parse through this
session's fetch tooling, but MMBT3904 is defined by the same industry-standard
characteristics across every manufacturer, not a proprietary Diotec bin): hFE
100min/300max @ IC=10mA,VCE=1V; VCEsat<=0.2V @ IC=10mA,IB=1mA; VBEsat 0.65V
min/0.85V max @ IC=10mA,IB=1mA.

SYMBOL SOURCING GOTCHA, found and worked around this session, recorded here because it
is exactly the class of silent-or-cryptic failure this project's own tooling exists to
avoid: the STOCK KiCad "Transistor_BJT:MMBT3904" symbol uses `(extends "Q_NPN_BEC")`
and its own child block overrides a property (`ki_fp_filters`) that its immediate
parent Q_NPN_BEC does NOT itself define -- exactly the case kicad_sch.py's own
extract_symbol()/_flatten_extends() hard-asserts on rather than silently dropping
(module docstring there: "needs a real insertion point worked out, not a silent
drop"). Confirmed by direct extraction attempt (AssertionError, not a guess). Per this
task's own explicit instruction, kicad_sch.py is NOT touched to special-case this.
WORKAROUND (the exact technique kicad_sch.py's own module docstring already documents
for precisely this situation, and which this project's Tasks 2/3 already used): place
the extends-free ROOT symbol instead (Transistor_BJT:Q_NPN_BEC -- confirmed genuinely
extends-free by direct inspection) and override its Value property to the real ordered
part number, "MMBT3904", plus its Footprint property to the real package
(Package_TO_SOT_SMD:SOT-23 -- copied from the child MMBT3904 symbol's own Footprint
property, itself confirmed by direct inspection, not guessed). Pin map confirmed via
TWO independent sources, matching this project's own standing discipline: (a)
Q_NPN_BEC's own Sim.Pins property, "1=B 2=E 3=C", and (b) the real Diotec datasheet's
own pinout diagram, which shows the identical B(1)/E(2)/C(3) SOT-23 assignment.

BASE-DRIVE ANALYSIS -- worked as a real load-line problem, not two disconnected
bounds. VBUS_DET's own fixed Thevenin source (10k||10k=5k, open-circuit output=VBUS/2)
caps available base current: at the worst case (VBUS=4.75V, low end of ordinary USB
supply behaviour; VBEsat MAX=0.85V, the least favourable reading):
    IB = (VBUS/2 - 0.85V) / (5k + R_base) = (2.375 - 0.85) / 6000 = 254uA
Even at hFE's own datasheet-MINIMUM (100, the least favourable corner), this base
current supports up to IB*hFE_min = 254uA*100 = 25.4mA in the active region -- FAR
more than R_led's own Ohm's-law-limited ceiling (below, ~9.7mA worst case), which
means the resistor network, not the transistor's own beta, governs the real operating
current at EVERY corner across the part's full hFE 100-300 range: Q_USB is
comfortably hard-saturated whenever VBUS is present, not marginally driven. (R_base=
1.0k chosen for conventional good practice -- caps worst-case base current under an
anomalous high-VBUS excursion, e.g. toward BQ21040's own 6.65V typ OVP trip point, and
reduces this branch's own loading on the shared VBUS_DET divider slightly -- not
required for protection, since even R_base=0 would stay well inside safe base-current
territory for a 200mA-rated part.)

LED-CURRENT (RESISTOR-LIMITED, the value that actually governs -- see above):
    R_led=221ohm (E96), VBUS -> R_led -> LED -> Q_USB collector (Vce~=saturation,
    comfortably low given the beta margin above -- not separately tabulated at this
    exact IB/IC pair, so not claimed to a precision the datasheet does not support).
    worst-case-low (VBUS=4.75V, Vf=2.3V max @ the LED's own 10mA test point):
        I=(4.75-2.3-0.3est)/221 = 9.7mA
    typical (VBUS=5.0V, Vf=1.9V typ): I=(5.0-1.9-0.3est)/221 = 12.7mA
Both comfortably inside MMBT3904's own 200mA IC rating and the LED's own 30mA DC max.

LED PART -- Kingbright WP7113ID, "High Efficiency Red", T-1 3/4 (5mm) THT, DIFFERENT
from the gauge/charge-status LED deliberately (see STEP 2's "WHY REUSE THE SAME GREEN
LED" for the contrast argument this depends on). Real datasheet (Kingbright Spec No.
DSAF0012/1101005042 Rev V.14A, retrieved and read in full this session): VF=1.9V
typ/2.3V max @ IF=10mA; Iv=25mcd min/50mcd typ @ IF=10mA, 30 degree viewing angle (a
NARROW angle -- concentrates output toward whoever is looking square at the panel,
i.e. the experimenter checking it, rather than spreading it wide). Operated here at
~10-13mA, AT OR ABOVE the 10mA point the 50mcd typ figure is tabulated at (not below
it, unlike the gauge LEDs) -- so this part's own real luminous output at its actual
operating current is AT LEAST the full tabulated 50mcd typ, not a fraction of it, on
top of already being a "High Efficiency" bin roughly 3-5x more efficient per mA than
the gauge LED's own "Super Bright Green" figures (50mcd@10mA vs 18mcd@20mA -- almost
6x the intensity at half the current). "Bright and unmissable" is therefore backed by
FOUR independent, stacked properties, not one: a higher-efficiency LED part, a larger
5mm lens versus the gauge's 1206 SMD, continuous (not momentary) operation whenever a
cable is in, and a colour/position that appears nowhere else on this panel.

COMPLETE INDEPENDENCE -- stated once, plainly, because it is this circuit's single
most important property: this indicator's entire current path (Q_USB, R_base, R_led,
LED_USB) touches ONLY VBUS_DET and VBUS. It shares no net, no rail, and no component
with VBAT, +3V0REF, +5V5, or TEST_BTN anywhere on this sheet or the power sheet. It
draws ZERO current from the battery in every state, works with the power switch in
either position, and works with a completely dead or physically absent cell -- the
"only defence" the spec names is not allowed to share a single failure mode with the
thing it is defending against.
--------------------------------------------------------------------------------------
STEP 4 -- EXPERIMENTER-FACING PANEL. See _place_annotations(), "EXPERIMENTER-FACING
PANEL" block, for the literal required text (spec Sec.6, task framing). Recorded here
only as a cross-reference: every indicator this sheet places (TEST_BTN's own button,
all three gauge LEDs, the charge-status LED, USB-CONNECTED) is a front-panel part by
construction (nothing on this sheet is an internal/hidden component) -- Task 10's own
floorplan is where that constraint becomes a physical fact rather than a schematic
convention, which is exactly why it is recorded here as text the layout task reads,
not left to be inferred from which parts happen to look "panel-shaped".
--------------------------------------------------------------------------------------
CURRENT BUDGET SUMMARY (task-7-report.md restates this; recorded here too so the
sheet and the report cannot silently drift apart):
    Quiescent, battery-drawn (TEST_BTN released, no cable, device switched on):
        ~35-38uA (VBAT_SENSE + 3x REF-ladder dividers, recomputed fix round 1 against
        the new 243k/226k/210k threshold R_hi set -- see "QUIESCENT CURRENT" above).
        Nothing else on this sheet draws from the battery when idle -- charge-status
        and USB-CONNECTED are both entirely VBUS-sourced (zero battery draw in every
        state, cable in or out).
    Momentary, battery-drawn (TEST_BTN held): LM339 supply current (0.8mA typ/2.0mA
        max) PLUS up to three gauge LEDs simultaneously (2.9-4.5mA typical-to-bright
        each, per channel, per "GAUGE-LED SERIES RESISTOR" above) = roughly 9.5-15.5mA
        typical, up to ~15.4mA at the worst-case-bright corner (VBAT near 4.2V) -- for
        as long as the button is physically held, not continuously. At a 2000mAh cell
        (spec Sec.5.1) this is a ~0.007-0.008C draw even at its peak: trivial to the
        cell, and because it is bounded to a few seconds per press rather than
        continuous, it does not meaningfully move the board's own ~200-300h runtime
        estimate (also spec Sec.5.1), which is computed against continuous/idle draw.
    VBUS-drawn, NOT from the battery (charging in progress, and/or a cable plugged
        in): charge-status LED ~5.2-7.9mA combined with its own existing pull-up
        (STEP 2's own detailed combined derivation -- fix round 1 corrected this
        line's upper bound only; fix round 2 corrected the remaining lower bound
        to match STEP 2 exactly. Nothing electrical changed, only the summary
        figure); USB-CONNECTED ~9.7-12.7mA (STEP 3). Neither competes with the
        battery-runtime budget at all -- both draw entirely from the USB source.
--------------------------------------------------------------------------------------
Run directly: `python3 hardware/gen/gen_shook_indicators.py` (writes
hardware/shook/sheets/indicators.kicad_sch). Requires hardware/shook/shook.kicad_sch
(Task 3) AND all three sibling sheets -- power.kicad_sch (Task 4), frontend.kicad_sch
(Task 5), detector.kicad_sch (Task 6) -- to already exist on disk: build() reads all
four, the first for this file's own ancestor path, the other three for find_max_refs()
(see "SIBLING-SHEET REFERENCE COLLISION" below -- this is this project's FOURTH and
LAST real child sheet, so seeding past all three already-committed siblings, not just
one or two, is what this task's own brief calls "the highest-risk mechanical error on
this sheet").

SIBLING-SHEET REFERENCE COLLISION, extended to three siblings -- same situation
gen_shook_detector.py's own module docstring already documents for two: wl-shook's own
vendored hardware/gen/kicad_sch.py is pinned at wl-sync @ 4638ba8 and does not carry
merge_max_refs() (added upstream only at wl-sync's own later commit). Per this
project's "extend, never rewrite" discipline applied to a helper function rather than
a library table, `_merge_max_refs()` below is a small LOCAL reimplementation of the
same per-prefix-maximum logic, identical to gen_shook_detector.py's own copy (not
imported from it -- these generator files are siblings, not a shared library, matching
how kicad_sch.py itself is the only intentionally-shared machinery in this project).
"""
from pathlib import Path

from kicad_sch import (
    Sch,
    find_max_refs,
    find_root_uuid,
    find_sheet_instance_path,
    pin_pos,
    write_project_stub,
)

OUT = Path(__file__).resolve().parent.parent / "shook" / "sheets"
SHOOK_ROOT_SCH = OUT.parent / "shook.kicad_sch"
POWER_SCH = OUT / "power.kicad_sch"        # sibling -- read only for find_max_refs()
FRONTEND_SCH = OUT / "frontend.kicad_sch"  # sibling -- read only for find_max_refs()
DETECTOR_SCH = OUT / "detector.kicad_sch"  # sibling -- read only for find_max_refs()
INDICATORS_SHEETFILE = "sheets/indicators.kicad_sch"  # exactly as shook.kicad_sch's own
# (sheet ...) block spells its Sheetfile property (gen_shook.py's SHEET_NAMES /
# f"sheets/{name}.kicad_sch") -- find_sheet_instance_path() matches on this literal string.


def _merge_max_refs(*ref_maps: dict[str, int]) -> dict[str, int]:
    """Per-prefix MAXIMUM across multiple find_max_refs() results -- see module
    docstring, "SIBLING-SHEET REFERENCE COLLISION". Identical logic to
    gen_shook_detector.py's own copy of the same function (not imported -- see that
    docstring note above) and to wl-sync's own later merge_max_refs().
    """
    merged: dict[str, int] = {}
    for ref_map in ref_maps:
        for prefix, n in ref_map.items():
            if n > merged.get(prefix, 0):
                merged[prefix] = n
    return merged


# ---------------------------------------------------------------------------
# Contract nets -- see module docstring, "NET-NAME CONTRACT".
# ---------------------------------------------------------------------------
CONTRACT_NETS = ["TEST_BTN", "GAUGE1", "GAUGE2", "GAUGE3"]
assert len(CONTRACT_NETS) == 4

CONSUMED_NETS_DOCUMENTED = ["VBAT", "VBUS_DET", "CHG_STAT", "+3V0REF", "AGND"]
assert len(CONSUMED_NETS_DOCUMENTED) == 5
CONSUMED_NETS_UNDOCUMENTED = ["VBUS"]  # flagged deviation -- see module docstring

# ---------------------------------------------------------------------------
# Footprints -- picked from the part actually being placed, same discipline every
# earlier generator in this project documents its own footprint choices with.
# ---------------------------------------------------------------------------
FOOTPRINT_R = "Resistor_SMD:R_0603_1608Metric"
FOOTPRINT_C_SMALL = "Capacitor_SMD:C_0603_1608Metric"
FOOTPRINT_SOIC14 = "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm"  # LM339 -- same lib id
# gen_shook_frontend.py/gen_shook_detector.py already use for MCP6004, a different part
# in the identical 14-pin SOIC package family.
FOOTPRINT_SOT23 = "Package_TO_SOT_SMD:SOT-23"  # Q_USB (MMBT3904) -- same lib id this
# project already uses for BAT54S/AO3401A, confirmed against the real stock MMBT3904
# child symbol's own Footprint property (module docstring, "SYMBOL SOURCING GOTCHA").
FOOTPRINT_LED_1206 = "LED_SMD:LED_1206_3216Metric"  # APT3216SGC -- confirmed against
# the real Kingbright datasheet's own "3.2 x 1.6 mm SMD Chip LED Lamp" package
# description (1206 imperial = 3216 metric), and against the real stock KiCad
# LED_SMD.pretty directory (this exact footprint file exists, 2-pad).
FOOTPRINT_LED_5MM = "LED_THT:LED_D5.0mm"  # WP7113ID -- confirmed against the real
# Kingbright datasheet's own "T-1 3/4 (5mm) Solid State Lamp" package description, and
# against the real stock KiCad LED_THT.pretty directory (2-pad).
FOOTPRINT_PUSHBUTTON = "Button_Switch_THT:SW_PUSH_6mm"  # TEST_BTN -- a standard 6mm
# 4-leg tactile pushbutton, confirmed directly against the real stock KiCad
# Button_Switch_THT.pretty file: its own pads are numbered "1","1","2","2" (the
# internal diagonal-pair short baked into the footprint's own pad numbering), matching
# Switch:SW_Push's 2-pin schematic symbol exactly -- not a 4-independent-pad mismatch.

# ---------------------------------------------------------------------------
# Layout grid -- every coordinate an exact multiple of 1.27mm (KiCad's schematic
# connection grid), same GRID() helper and reasoning as every earlier generator's own.
# ---------------------------------------------------------------------------
G = 1.27


def GRID(v: float) -> float:
    return round(round(v / G) * G, 2)


SAT_DX = GRID(38.1)   # satellite horizontal offset from its own stage anchor
SAT_DY = GRID(20.32)  # satellite vertical offset (row spacing for stacked satellites)

# TEST_BTN + VBAT_SENSE column (left side).
X_BTN, Y_BTN = GRID(80), GRID(40)  # NOT X=40 -- gen_shook_detector.py's own collision
# check found a left-satellite (at X - SAT_DX) landing at negative schematic X when a
# stage anchor sat at X=40; X=80 clears that with the same >39mm margin used there.
X_VS, Y_VS = GRID(80), GRID(160)

# LM339 comparator column (four channel rows + one power row).
X_COMP = GRID(320)
ROW_PITCH = GRID(4 * SAT_DY)  # 81.28mm -- generous clearance for each row's own
# REF-ladder (left satellite, 2 parts) and gauge-LED (right satellite, 2 parts) stacks.
Y_ROW1 = GRID(40)             # unit 1 -> GAUGE1 (lowest threshold)
Y_ROW2 = GRID(Y_ROW1 + ROW_PITCH)   # unit 2 -> GAUGE2
Y_ROW3 = GRID(Y_ROW1 + 2 * ROW_PITCH)  # unit 3 -> GAUGE3
Y_ROW4 = GRID(Y_ROW1 + 3 * ROW_PITCH)  # unit 4 -> unused, tied off
Y_ROWPWR = GRID(Y_ROW1 + 4 * ROW_PITCH)  # unit 5 -> power + bypass cap

X_REFDIV = GRID(X_COMP - SAT_DX)  # threshold-ladder satellites (left of the comparator)
X_GLED = GRID(X_COMP + SAT_DX)    # gauge LED + resistor satellites (right)

# Charge-status block.
X_CHG, Y_CHG = GRID(520), GRID(40)

# USB-CONNECTED block.
X_USB, Y_USB = GRID(680), GRID(40)

# Text notes -- Sch.text() has no justify option (kicad_sch.py's own default is
# centred), so X_NOTE_* below are CENTRE points, not left edges -- same gotcha every
# earlier generator's own docstring names. Three columns, well clear of X=0 on the
# left and of the rightmost component column (X_USB=680) so no column's own text
# collides with USB-CONNECTED's own satellites.
X_NOTE_A, X_NOTE_B, X_NOTE_C = GRID(150), GRID(430), GRID(780)
Y_NOTE0 = GRID(460)  # clears every placed component's own lowest Y (Y_ROWPWR+SAT_DY
# stack, well under 460) with real margin.
NOTE_DY = GRID(3.81)


def two_pin(sch, libname, symname, ref_prefix, value, x, y, net1, net2, footprint="", extra_props=None):
    """Place a 2-pin part between two labeled nets -- local copy of the same helper
    every earlier generator in this project carries (kicad_sch.py is this project's
    shared machinery, not something to import a helper out of).

    TASK 9 (BOM lock): every Device:R placed through this helper gets a structured
    "Tolerance" property of "1%" by default -- this sheet's own module docstring tags
    the VBAT_SENSE and threshold-ladder dividers, the gauge/charge-status LED series
    resistors, and USB_BASE/USB_LED "(E96)", matching this project's project-wide 1%
    resistor discipline (none of these need 1% for their own function -- an LED series
    resistor or a gauge threshold divider would work fine at 5% -- but this sheet
    follows the same single-tolerance-grade-for-every-fixed-resistor policy the other
    three sheets use, rather than inventing a second BOM line class for "doesn't need
    to be tight"). A caller-supplied `extra_props["Tolerance"]` overrides this (no call
    site on this sheet does).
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


def led(sch, refs_key, refs, value, x, y, net_k, net_a, footprint, extra_props=None):
    """Place a Device:LED (pin1=K cathode, pin2=A anode -- confirmed directly against
    the real stock symbol this session) between a cathode net and an anode net.
    extra_props forwards through to two_pin()/sch.place() unchanged -- added by
    BOM-closure Task 4 so callers can attach MPN/Manufacturer (the same
    extra_props={"MPN": ..., "Manufacturer": ...} shape gen_shook_power.py's D1 and
    gen_shook_detector.py's per-axis clamp diodes already use) without duplicating
    sch.place() at the call site."""
    ref = two_pin(sch, "Device", "LED", "D", value, x, y, net_k, net_a, footprint=footprint, extra_props=extra_props)
    refs.setdefault(refs_key, []).append(ref)
    return ref


# ---------------------------------------------------------------------------
# Step 1a: TEST_BTN pushbutton + its PWR_FLAG.
# ---------------------------------------------------------------------------
def _place_test_button(sch, refs):
    """VBAT -> SW1 -> TEST_BTN. See module docstring, "GATING". TEST_BTN needs its own
    PWR_FLAG: its only pins are SW_Push's own two passive contacts and LM339's power_in
    V+ pin (unit 5) -- no genuine power_out driver anywhere on this net, the same
    situation gen_shook_power.py's own VBAT/VBUS/VBUS_CHG/AGND flags exist for.

    *** FIX WAVE CORRECTION (2026-08-17, final whole-branch review, Finding 1) *** This
    generator previously named "PTS645SM43SMTR92 LFS" here -- a SURFACE-MOUNT part number
    (DigiKey attributes: Mounting Type Surface Mount, Termination Gull Wing) placed on
    FOOTPRINT_PUSHBUTTON, which is Button_Switch_THT:SW_PUSH_6mm -- a through-hole
    footprint, "(attr through_hole)" with four thru_hole pads. That is procurement-check.md
    finding 1 IN MIRROR IMAGE, introduced by this project's own BOM-closure phase: Task 6 was
    a bulk MPN transcription pass with no per-part package-verification gate, and this was
    the one row where the MPN's own insertion-type suffix disagreed with the footprint.

    Fixed to PTS645SM43-2 LFS -- confirmed THROUGH-HOLE directly from C&K/Littelfuse's own
    "PTS645 Series 6 mm Tactile Switches" datasheet (Revised CM.10/23/24; littelfuse.com's
    own asset host 403s automated fetches -- Akamai, the same class of block Task 5 hit on
    amphenolrf.com -- read via RS Online's mirror of the identical document instead), NOT
    inferred from the suffix and NOT taken from a distributor attribute page alone. Page 8's
    "Ordering Number" build-a-switch key defines the Insertion Type field explicitly:
    "2: Thru hole" vs "SMTR92: Surface mount G-type, tape & reel" -- for the otherwise
    IDENTICAL Termination(S=Straight)/ActuatorForce(M=160gf)/Height(43=4.3mm) prefix, i.e.
    the two part numbers name the same physical switch in every dimension except mounting,
    which is exactly the "same actuator height / force / size" sibling this fix needed. Page
    2's PCB layout for the Straight/thru-hole termination is a 4x 1mm-diameter hole pattern
    on a 6.5mm x 4.5mm grid, 6x6mm body -- an exact match to SW_PUSH_6mm's own pad grid.
    Verified Active, 5,301 in stock at DigiKey (CKN10899-ND), $0.27 qty-1, 2026-08-17 (API).
    """
    ref = sch.next_ref("SW")
    pins = sch.place(
        "Switch", "SW_Push", ref, "TEST (momentary)", X_BTN, Y_BTN,
        footprint=FOOTPRINT_PUSHBUTTON,
        extra_props={"MPN": "PTS645SM43-2 LFS", "Manufacturer": "C&K"},
    )
    x1, y1 = pin_pos(X_BTN, Y_BTN, pins["1"])
    sch.label("VBAT", x1, y1)
    x2, y2 = pin_pos(X_BTN, Y_BTN, pins["2"])
    sch.label("TEST_BTN", x2, y2)
    refs["test_btn"] = ref

    pf_x, pf_y = GRID(X_BTN + SAT_DX), GRID(Y_BTN + SAT_DY)
    sch.power_flag("TEST_BTN", pf_x, pf_y)


# ---------------------------------------------------------------------------
# Step 1b: VBAT_SENSE divider (common IN- for all three gauge comparators).
# ---------------------------------------------------------------------------
def _place_vbat_sense(sch, refs):
    r_hi = two_pin(sch, "Device", "R", "R", "301k", X_VS, Y_VS - SAT_DY, "VBAT", "VBAT_SENSE", footprint=FOOTPRINT_R)
    r_lo = two_pin(sch, "Device", "R", "R", "100k", X_VS, Y_VS + SAT_DY, "VBAT_SENSE", "AGND", footprint=FOOTPRINT_R)
    refs["vbat_sense_r"] = [r_hi, r_lo]


# ---------------------------------------------------------------------------
# Step 1c: the three gauge channels (threshold ladder + comparator + LED), the
# unused fourth channel, and the power/bypass row -- one LM339 (U_GAUGE).
# ---------------------------------------------------------------------------
GAUGE_CHANNELS = [
    # (kicad unit, in- pin, in+ pin, out pin, row Y, net name, r_hi ohms, target V, r_hi value string)
    (1, "4", "5", "2", Y_ROW1, "GAUGE1", 243_000, 3.50, "243k"),
    (2, "6", "7", "1", Y_ROW2, "GAUGE2", 226_000, 3.70, "226k"),
    (3, "10", "11", "13", Y_ROW3, "GAUGE3", 210_000, 3.90, "210k"),
]


def _place_gauge_comparator(sch, refs):
    u_ref = sch.next_ref("U")
    refs["u_gauge"] = u_ref

    for unit, in_neg, in_pos, out_pin, y, gauge_net, _r_hi_ohms, _target_v, r_hi_val in GAUGE_CHANNELS:
        u_pins = sch.place(
            "Comparator", "LM339", u_ref, "LM339DR", X_COMP, y, unit=unit,
            footprint=FOOTPRINT_SOIC14,
            extra_props={"MPN": "LM339DR", "Manufacturer": "Texas Instruments"},
        )
        px, py = pin_pos(X_COMP, y, u_pins[in_neg])
        sch.label("VBAT_SENSE", px, py)
        px, py = pin_pos(X_COMP, y, u_pins[in_pos])
        ref_net = f"{gauge_net}_REF"
        sch.label(ref_net, px, py)
        px, py = pin_pos(X_COMP, y, u_pins[out_pin])
        sch.label(gauge_net, px, py)

        # Threshold-ladder divider (left satellite): +3V0REF -> r_hi -> ref_net -> r_lo -> AGND.
        r_hi = two_pin(sch, "Device", "R", "R", r_hi_val, X_REFDIV, y - SAT_DY, "+3V0REF", ref_net, footprint=FOOTPRINT_R)
        r_lo = two_pin(sch, "Device", "R", "R", "100k", X_REFDIV, y + SAT_DY, ref_net, "AGND", footprint=FOOTPRINT_R)
        refs.setdefault("gauge_ref_r", []).extend([r_hi, r_lo])

        # Gauge LED (right satellite): TEST_BTN -> r_led -> LED(A) -> LED(K)=gauge_net.
        led_a_net = f"{gauge_net}_LED_A"
        r_led = two_pin(sch, "Device", "R", "R", "392", X_GLED, y - SAT_DY, "TEST_BTN", led_a_net, footprint=FOOTPRINT_R)
        led(
            sch, "gauge_led", refs, "APT3216SGC", X_GLED, y + SAT_DY, gauge_net, led_a_net,
            FOOTPRINT_LED_1206, extra_props={"MPN": "APT3216SGC", "Manufacturer": "Kingbright"},
        )
        refs.setdefault("gauge_led_r", []).append(r_led)

    # Unused fourth channel (real pins IN-=8, IN+=9, OUT=14) -- tied off decisively,
    # not left floating. See module docstring, "UNUSED FOURTH CHANNEL".
    u_pins = sch.place(
        "Comparator", "LM339", u_ref, "LM339DR", X_COMP, Y_ROW4, unit=4,
        footprint=FOOTPRINT_SOIC14,
        extra_props={"MPN": "LM339DR", "Manufacturer": "Texas Instruments"},
    )
    px, py = pin_pos(X_COMP, Y_ROW4, u_pins["9"])   # IN+
    sch.label("TEST_BTN", px, py)
    px, py = pin_pos(X_COMP, Y_ROW4, u_pins["8"])   # IN-
    sch.label("AGND", px, py)
    px, py = pin_pos(X_COMP, Y_ROW4, u_pins["14"])  # OUT -- genuinely unused
    sch.no_connect(px, py)

    # Power (unit 5) + bypass.
    u_pins = sch.place(
        "Comparator", "LM339", u_ref, "LM339DR", X_COMP, Y_ROWPWR, unit=5,
        footprint=FOOTPRINT_SOIC14,
        extra_props={"MPN": "LM339DR", "Manufacturer": "Texas Instruments"},
    )
    px, py = pin_pos(X_COMP, Y_ROWPWR, u_pins["3"])   # V+
    sch.label("TEST_BTN", px, py)
    px, py = pin_pos(X_COMP, Y_ROWPWR, u_pins["12"])  # V- (GND in single-supply use)
    sch.label("AGND", px, py)
    c_byp = two_pin(sch, "Device", "C", "C", "0.1uF", X_COMP + SAT_DX, Y_ROWPWR, "TEST_BTN", "AGND", footprint=FOOTPRINT_C_SMALL)
    refs["gauge_byp_c"] = c_byp


# ---------------------------------------------------------------------------
# Step 2: charge-status LED.
# ---------------------------------------------------------------------------
def _place_charge_status(sch, refs):
    r_chg = two_pin(sch, "Device", "R", "R", "392", X_CHG, Y_CHG - SAT_DY, "VBUS", "CHG_LED_A", footprint=FOOTPRINT_R)
    refs["chg_r"] = r_chg
    led(
        sch, "chg_led", refs, "APT3216SGC", X_CHG, Y_CHG + SAT_DY, "CHG_STAT", "CHG_LED_A",
        FOOTPRINT_LED_1206, extra_props={"MPN": "APT3216SGC", "Manufacturer": "Kingbright"},
    )


# ---------------------------------------------------------------------------
# Step 3: USB-CONNECTED indicator.
# ---------------------------------------------------------------------------
def _place_usb_connected(sch, refs):
    r_base = two_pin(sch, "Device", "R", "R", "1.0k", X_USB - SAT_DX, Y_USB, "VBUS_DET", "USB_BASE", footprint=FOOTPRINT_R)
    refs["usb_base_r"] = r_base

    q_ref = sch.next_ref("Q")
    q_pins = sch.place(
        "Transistor_BJT", "Q_NPN_BEC", q_ref, "MMBT3904-7-F", X_USB, Y_USB,
        footprint=FOOTPRINT_SOT23,
        extra_props={"MPN": "MMBT3904-7-F", "Manufacturer": "Diodes Incorporated"},
    )
    bx, by = pin_pos(X_USB, Y_USB, q_pins["1"])  # B
    sch.label("USB_BASE", bx, by)
    ex, ey = pin_pos(X_USB, Y_USB, q_pins["2"])  # E
    sch.label("AGND", ex, ey)
    cx, cy = pin_pos(X_USB, Y_USB, q_pins["3"])  # C
    sch.label("USB_LED_K", cx, cy)
    refs["q_usb"] = q_ref

    r_led = two_pin(sch, "Device", "R", "R", "221", X_USB + SAT_DX, Y_USB - SAT_DY, "VBUS", "USB_LED_A", footprint=FOOTPRINT_R)
    refs["usb_led_r"] = r_led
    led(
        sch, "usb_led", refs, "WP7113ID", X_USB + SAT_DX, Y_USB + SAT_DY, "USB_LED_K", "USB_LED_A",
        FOOTPRINT_LED_5MM, extra_props={"MPN": "WP7113ID", "Manufacturer": "Kingbright"},
    )


# ---------------------------------------------------------------------------
# On-sheet annotations
# ---------------------------------------------------------------------------
def _place_annotations(sch):
    """Sch.text() takes one line at a time (kicad_sch.py's own gotcha: a raw newline
    in a (text ...) element makes KiCad refuse to load the file), so each note is
    wrapped into short lines here, matching every earlier generator's own convention.
    """
    lines_panel = [
        "EXPERIMENTER-FACING PANEL (spec Sec.6, non-electrical constraint).",
        'ALL INDICATORS FACE THE EXPERIMENTER. NONE FACE THE ANIMAL. This box',
        "mounts on a chair holding an animal performing visual psychophysics. A",
        "continuously lit LED is a light source in the behavioural environment,",
        "and a blinking one is worse. Every part this sheet places (SW1's own",
        "button, GAUGE1-3, the charge-status LED, USB-CONNECTED) is a front-panel",
        "part by construction. Task 10's floorplan is where this becomes a",
        "physical fact -- carried here so a layout cannot silently violate a",
        "constraint that would otherwise live only in the spec.",
    ]
    lines_momentary = [
        "WHY THE GAUGE IS MOMENTARY, NOT CONTINUOUS -- two reasons, and the",
        "second is the one nobody writes down. It keeps a light source out of",
        "the behavioural environment (above) -- AND it removes most of the",
        "indicator current budget, since LEDs dominate this board's own 6-10mA",
        "total (spec Sec.5.1). TEST_BTN gates EVERYTHING in this circuit block",
        "(LM339's own V+, all three gauge LEDs) and only this block -- released,",
        "the whole gauge is at 0V, drawing 0mA. Charge-status and USB-CONNECTED",
        "are NOT gated by TEST_BTN -- both must stay live continuously and",
        "independent of this button (see their own blocks below).",
    ]
    lines_threshold_flag = [
        "*** GAUGE THRESHOLDS FOLLOW THE DISCHARGE CURVE, NOT AN EVEN",
        "QUARTERING. *** Ruled 2026-08-15 (plan amended, commit 10147c1).",
        "An even quartering of VBAT's 3.0-4.2V window (3.3/3.6/3.9V) is the",
        "obvious default and is wrong for this chemistry: a Li-ion cell's",
        "discharge curve is not linear in voltage. Most usable charge sits",
        "between 3.9V and 3.7V, where the curve is flat; below ~3.6V it",
        "falls away steeply, so a first warning at 3.3V arrives when almost",
        "nothing is left. This gauge matters more than a typical fuel gauge",
        "because spec decision 9 declined a low-battery cutoff -- a cell",
        "going flat mid-session drops the output to 0V, read downstream as",
        "stillness, so the task runs ungated with nothing else catching it",
        "in real time. New targets, realized (E96 resistors):",
        "    GAUGE1 (lowest):  target 3.50V, R_hi=243k -> realized 3.507V",
        "    GAUGE2 (mid):     target 3.70V, R_hi=226k -> realized 3.690V",
        "    GAUGE3 (highest): target 3.90V, R_hi=210k -> realized 3.881V",
        "STILL PROVISIONAL until a cell is actually chosen -- the exact",
        "curve is part-specific. Recompute is booked as a TASK 13",
        "procurement follow-up, not silently dropped. Retargeting one",
        "threshold later is still a single resistor (that channel's own",
        "R_hi) -- the three dividers stay independent by construction,",
        "exactly so one can move without recomputing the other two.",
    ]
    lines_gauge_elec = [
        "GAUGE ELECTRICAL SUMMARY (full derivation in this generator's own",
        "module docstring). LM339 (TI SNOSBJ3E, real datasheet): quad open-",
        "collector comparator, IN- of all three channels tied to VBAT_SENSE",
        "(a /4.0-ish divider of VBAT, 301k/100k), IN+ of each channel its own",
        "threshold tap off +3V0REF. Output LOW (LED lit) when VBAT_SENSE is",
        "ABOVE that channel's own threshold -- more charge, more bars lit.",
        "Common-mode check: ceiling = TEST_BTN(min 3.0V) - 1.5V = 1.5V; every",
        "signal into this part (0.75-1.05V) sits well under it.",
        "Gauge LED series R=392ohm/channel, sized to the comparator's own",
        "tabulated ISINK<=4mA/VOL<=400mV test point. Current varies with VBAT",
        "(this circuit is VBAT-gated, not regulated-rail-gated -- see the",
        "module docstring for why): ~2.9-4.5mA typical-to-bright, dimmer",
        "(~0.3mA) only at the simultaneous worst case of VBAT floor + LED Vf",
        "max + comparator Vsat max together, and even then only possible on",
        "GAUGE1 -- GAUGE2/3 require VBAT above their own higher thresholds to",
        "be lit at all, which is incompatible with that same dim corner.",
        "Unused 4th channel: IN+ tied to TEST_BTN, IN- tied to AGND -- forces",
        "output permanently open/high-Z, never floating, never toggling.",
    ]
    lines_charge = [
        "CHARGE STATUS -- WHAT THE LED ACTUALLY MEANS. CHG_STAT is BQ21040DBV's",
        "own CHRGb pin (Task 4): ONE open-drain pin, TWO electrical states, not",
        "three. TI SLUSCE2D (real datasheet): \"Low (FET on) indicates charging",
        'and Open Drain (FET off) indicates no Charging or Charge complete."',
        "LED OFF is ambiguous between: finished charging, no cable, a fault,",
        "or (see below) a top-off recharge after the first cycle -- this part",
        "cannot and does not distinguish those. Sec 8.3.4 of the same",
        "datasheet: the CHRGb FET is active low ONLY during the FIRST charge",
        "cycle -- a later top-off recharge will NOT relight this LED. Do not",
        "read more into a dark LED than the charger IC can actually report.",
        "R_chg=392ohm sized to BQ21040's own tabulated VOL test point",
        "(ISINK=5mA, VOL<=0.4V max) -- 4.7-7.4mA across VBUS's own corners.",
        "Combined sink on CHG_STAT while charging (this LED + the existing",
        "10k pull-up already on power.kicad_sch): ~5.2-7.9mA, checked against",
        "BQ21040's own 15mA absolute-max CHRGb sink rating -- comfortable.",
        "Same green LED (APT3216SGC) as the gauge, reused deliberately, not",
        "an oversight -- see this generator's own module docstring, \"WHY",
        'REUSE THE SAME GREEN LED", for the full reasoning: it is what makes',
        "USB-CONNECTED the one visually distinct indicator on this panel.",
    ]
    lines_usb_why = [
        "USB-CONNECTED: THE SINGLE MOST IMPORTANT CIRCUIT ON THIS SHEET.",
        "Spec Sec.5.4: plugging a USB cable in bonds this board's ground to",
        "mains earth through the VBUS return WHETHER OR NOT CURRENT FLOWS --",
        "Task 4's own switch interlock (Q1) stops charge current, not this",
        "galvanic path. Nothing else on this board catches it. This LED is",
        '"the only defence" literally: no second, independent mechanism',
        "anywhere in this design also detects a plugged-in cable.",
    ]
    lines_undocumented_net = [
        "*** THIS SHEET ALSO CONSUMES RAW VBUS -- NOT IN task-7-brief.md'S",
        'DOCUMENTED "Consumes" LIST (only VBAT/VBUS_DET/CHG_STAT/+3V0REF/AGND',
        "are). FLAGGED HERE, AND AGAIN IN task-7-report.md, AS A DELIBERATE,",
        "REASONED DEVIATION, NOT AN OVERSIGHT. ***",
        "Both charge-status (above) and USB-CONNECTED (this block) are facts",
        "about the USB port and must stay correctly readable regardless of",
        "switch position (charging normally happens WITH THE SWITCH OFF --",
        "spec Sec.5.1/5.3) and regardless of battery state, down to and",
        "including USB-CONNECTED working with a dead or physically removed",
        "cell. No documented net supplies that: VBAT/+3V0REF/+5V5 all need",
        "the switch ON (wrong precondition for the OFF-switch charging case",
        "the charge-status LED exists to show); VBUS_DET's own fixed 5k",
        "Thevenin source (power.kicad_sch's existing 10k/10k divider) cannot",
        "deliver real LED drive current on its own. Raw VBUS is present",
        "exactly when a cable is in and nothing else -- the one net that",
        "actually matches both indicators' own real precondition.",
    ]
    lines_usb_elec = [
        "USB-CONNECTED TOPOLOGY: VBUS_DET -> R_base(1.0k) -> Q_USB base;",
        "Q_USB emitter -> AGND; VBUS -> R_led(221ohm) -> LED(A); LED(K) ->",
        "Q_USB collector. Q_USB = MMBT3904 (Diotec datasheet: hFE",
        "100min/300max @ Ic=10mA). Base-drive analysis (full working in this",
        "generator's own module docstring): worst-case available base",
        "current (VBUS=4.75V, VBEsat=0.85V max) = 254uA; even at hFE's own",
        "datasheet MINIMUM (100), that supports 25.4mA in the active region",
        "-- far more than R_led's own Ohm's-law ceiling (~9.7mA worst case),",
        "so the RESISTOR governs the real current at every hFE corner, not",
        "the transistor's own beta: Q_USB is comfortably hard-saturated",
        "whenever VBUS is present. LED = WP7113ID (Kingbright, 5mm THT, High",
        "Efficiency Red): 50mcd typ @ 10mA tabulated, operated here AT OR",
        "ABOVE that current (~9.7-12.7mA) -- real output is AT LEAST the",
        "full tabulated figure, not a fraction of it, unlike the gauge LEDs.",
        '"Bright and unmissable" rests on FOUR stacked properties: a higher-',
        "efficiency LED part (~6x the gauge LED's own intensity-per-mA),",
        "a larger 5mm lens vs the gauge's 1206 SMD, continuous (not",
        "momentary) operation, and a colour/position unique on this panel.",
    ]
    lines_usb_independence = [
        "COMPLETE INDEPENDENCE, stated once because it is this circuit's",
        "single most important property: Q_USB/R_base/R_led/LED_USB touch",
        "ONLY VBUS_DET and VBUS. No shared net, rail or component with VBAT,",
        "+3V0REF, +5V5 or TEST_BTN anywhere on this sheet or the power sheet.",
        "ZERO current from the battery in every state; works with the power",
        "switch in either position; works with a dead or physically absent",
        "cell. The only defence this spec names cannot be allowed to share a",
        "single failure mode with the thing it defends against.",
    ]
    lines_budget = [
        "CURRENT BUDGET SUMMARY (task-7-report.md restates this).",
        "Quiescent, battery-drawn (TEST_BTN released, device on): ~35-38uA",
        "(VBAT_SENSE + 3x threshold-ladder dividers, recomputed fix round 1",
        "against the new 243k/226k/210k R_hi set -- charge-status and USB-",
        "CONNECTED draw nothing from the battery, ever, cable in or out).",
        "Momentary, battery-drawn (TEST_BTN held): LM339 (0.8/2.0mA typ/max)",
        "+ up to 3 gauge LEDs simultaneously (~2.9-4.5mA each) = roughly",
        "9.5-15.5mA for as long as the button is physically held -- ~0.007-",
        "0.008C on a 2000mAh cell at its peak, and bounded to a few seconds",
        "per press, so it does not move the board's own ~200-300h runtime",
        "estimate (computed against continuous draw, spec Sec.5.1).",
        "VBUS-drawn, not from the battery: charge-status ~5.2-7.9mA while",
        "actively charging (STEP 2's own combined derivation -- fix",
        "round 1 corrected this line's upper bound, fix round 2 the",
        "lower); USB-CONNECTED ~9.7-12.7mA while a cable is in. Neither",
        "competes with the battery-runtime budget at all.",
    ]
    columns = (
        (X_NOTE_A, (lines_panel, lines_momentary, lines_threshold_flag)),
        (X_NOTE_B, (lines_gauge_elec, lines_charge)),
        (X_NOTE_C, (lines_usb_why, lines_undocumented_net, lines_usb_elec, lines_usb_independence, lines_budget)),
    )
    for x, blocks in columns:
        y = Y_NOTE0
        for block in blocks:
            for line in block:
                sch.text(line, x, y)
                y += NOTE_DY
            y += NOTE_DY  # blank-line gap between blocks


def build() -> tuple[Sch, dict]:
    """Returns (sch, refs). See module docstring for instance_path_prefix / ref_start
    sourcing (this file's own ancestor path read off shook.kicad_sch; reference
    counters seeded past ALL THREE already-committed sibling sheets' own maxima)."""
    shook_text = SHOOK_ROOT_SCH.read_text()
    shook_root_uuid = find_root_uuid(shook_text)
    instance_path = find_sheet_instance_path(shook_text, shook_root_uuid, INDICATORS_SHEETFILE)

    power_text = POWER_SCH.read_text()
    frontend_text = FRONTEND_SCH.read_text()
    detector_text = DETECTOR_SCH.read_text()
    ref_start = _merge_max_refs(
        find_max_refs(power_text), find_max_refs(frontend_text), find_max_refs(detector_text)
    )

    sch = Sch(project="shook", instance_path_prefix=instance_path, ref_start=ref_start)
    refs: dict = {}

    _place_test_button(sch, refs)
    _place_vbat_sense(sch, refs)
    _place_gauge_comparator(sch, refs)
    _place_charge_status(sch, refs)
    _place_usb_connected(sch, refs)
    _place_annotations(sch)

    # PWR_FLAGs: only TEST_BTN needs one (see _place_test_button()'s own docstring).
    # VBAT, +3V0REF, AGND, VBUS, CHG_STAT, VBUS_DET are all already driven/flagged on
    # power.kicad_sch (VBAT/AGND/VBUS via genuine PWR_FLAGs there; +3V0REF/CHG_STAT via
    # real power_out-typed pins, REF3030's OUT and BQ21040DBV's CHRGb respectively;
    # VBUS_DET is a plain divider midpoint feeding only input-typed/passive pins, no
    # power_in anywhere on it) -- re-flagging any of them here would trip ERC's own
    # "two power outputs connected" rule instead of satisfying anything, the same
    # reasoning kicad_sch.py's own power_flag() docstring gives.
    return sch, refs


def main():
    sch, refs = build()
    OUT.mkdir(parents=True, exist_ok=True)
    sch_path = OUT / "indicators.kicad_sch"
    sch_path.write_text(sch.render(paper="A0"))
    write_project_stub(OUT.parent / "shook.kicad_pro")  # no-op if already written
    print(f"wrote {sch_path} ({sch_path.stat().st_size} bytes)")
    print(f"reference counters: {sch.ref_counters}")
    return refs


if __name__ == "__main__":
    main()
