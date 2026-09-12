"""BOM buildability invariants.

procurement-check.md found three defects by reading a table. These assert the
defect CLASSES so a regression is caught mechanically:

  1. a value naming a through-hole part on an SMD footprint
  2. a non-passive with no MPN, i.e. nothing orderable

Two different rationales exempt a component from the MPN rule, so the exempt
set is matched by EXACT prefix equality, not startswith -- startswith would
let "RV" match the "R" entry and wrongly exempt RV1, a trimmer pot
procurement-check.md names a specific MPN for, identical treatment to the
Q1/Q2/D5 rows this test correctly gates:

  - R, C, L: procurement-check.md's own "Passives -- choose a series, not 101
    individual parts" section. 104 of 142 components are generic R/C (62 R +
    42 C -- COUNTS UPDATED at Task 7, see parse_placed_parts()'s own docstring
    below for the full before/after; this bullet used to say "96 of 129...
    59 R + 37 C" and had drifted out of agreement with that docstring inside
    this same file). L is exempt from THIS rule (the prefix-based MPN check)
    for the series-based policy stated above -- NOT because no inductors are
    placed here, which was true when this bullet was first written and is
    false now: Phase 2 placed two, L1 (the USB common-mode choke) and L2 (the
    doubler filter inductor), and both carry real, datasheet-verified MPNs.
    The prefix exemption does not mean "no test checks these" -- it means a
    DIFFERENT, narrower test does:
    test_parts_chosen_on_a_hidden_parameter_carry_it_to_the_bom (below)
    asserts MPN presence specifically on the DCR-constrained L/FB parts, so
    the series-based policy and the "this specific part's identity matters"
    check both hold at once, on different parts, via different assertions.
  - TP: procurement-check.md's own words for TP1 -- "a bare plated pad.
    Nothing to order." A test point isn't a passive being exempted from
    sourcing; it is a pad with no part to source at all.
  - FB: added Phase 2 Task 4 (EMC, spec Sec.4.3's output ferrite). Not in
    procurement-check.md -- that snapshot predates it -- but the same
    series-based policy L was pre-included for applies here too: a ferrite
    bead is ordered by spec (impedance-at-frequency, DCR_max), not
    individually researched. CORRECTED ATTRIBUTION (Task 7): this used to
    cite "task-4-brief.md's own correction" as the source for that reasoning
    -- no such correction exists in that brief; the sentence quoted a
    document that says no such thing, the exact class of fabricated-source
    defect this repository's own CLAUDE.md lists among the falsehoods found
    while building the wl-orchestrator registry ("a quotation that appears
    in no source"). The exemption itself is sound and needs no invented
    citation: it is precedented directly by L's identical, pre-existing
    treatment two lines above, and Task 7's own
    test_parts_chosen_on_a_hidden_parameter_carry_it_to_the_bom (below)
    asserts that both L and FB still carry a real MPN despite the exemption,
    so a prefix-based pass here is never the end of the check.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCH_DIR = ROOT / "hardware" / "shook"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# test_netlist.py owns the ONE mechanism in this repo for "make hardware/shook/shook.net
# reflect the current schematic, or skip loudly if kicad-cli is absent" -- see its
# `_ensure_netlist()` docstring and the two fix rounds behind it. The C4/C5 test below
# needs net topology, so it reuses that function rather than growing a second copy of a
# thing that has already had to be corrected twice. `tests/` is on sys.path under
# pytest's default prepend import mode (no __init__.py here), which is what makes the
# bare module name work.
from hardware.gen.check_shook_netlist import parse_netlist  # noqa: E402
from test_netlist import NETLIST, _ensure_netlist  # noqa: E402

#: Values that name an axial/radial through-hole part. Any of these on an SMD
#: footprint is procurement-check.md finding 1 recurring.
THT_ONLY_VALUES = {
    "1N5817": "DO-41 axial",
    "1N4148": "DO-35 axial",
    "1N4001": "DO-41 axial",
    "1N4007": "DO-41 axial",
}

#: Reference prefixes exempt from the MPN requirement (see module docstring).
#: Compared by EXACT equality against the ref with trailing digits stripped --
#: NOT startswith, which would let "RV" match "R" and wrongly exempt RV1.
PASSIVE_PREFIXES = {"R", "C", "L", "TP", "FB"}


def parse_placed_parts():
    """Return every placed component -- one entry per reference designator --
    across the root sheet and its sub-sheets.

    Each symbol instance is an s-expression block `(symbol (lib_id ...) ...)`;
    the block always closes with a line holding exactly one tab before ')',
    one nesting level shallower than every property/pin/instances block inside
    it, which is what lets a non-greedy match find the real end of the block
    instead of the first nested ")" it meets.

    Multi-unit symbols are why this dedupes by reference instead of returning
    one entry per block. MCP6004 and LM339 are quad packages drawn as one
    schematic symbol per functional unit plus a shared "power" unit (5 blocks
    each, all carrying the same Reference); SW1 is a DPDT switch drawn as two
    poles (2 blocks). Across the four sheets there are 165 raw `(symbol
    (lib_id ...` blocks, 6 of which are PWR_FLAG power symbols (Reference
    starts with "#", excluded below). Of the remaining 159, U6/U10/U11/U12
    contribute 4 extra blocks apiece and SW1 contributes 1, i.e. 17 extras --
    which is exactly the gap between 159 and the 142 unique reference
    designators this returns. 142 is also the number procurement-check.md
    itself uses ("104 of the 142 components are generic R/C" -- 62 R + 42 C,
    both verified against that file's own passives table). Returning raw
    blocks instead would both overshoot "~142" and print the same missing-MPN
    offender 5 times for one physical IC.

    COUNTS UPDATED AT TASK 7 (Phase 2 EMC): the figures above were 151/5/146/
    129 (59 R + 37 C) before this plan's 13 added components (TP2, L1, L2,
    FB1, D1/TVS, and the three RFI R/C pairs on the frontend sheet plus the
    doubler's own filter cap and the output RF shunt cap) -- re-verified
    directly against parse_placed_parts() output after this task's changes,
    same discipline as the original count, not assumed from the delta alone.
    The PWR_FLAG count also moved, 5 -> 6, for the same reason
    (Phase 2 Task 3 added a power_flag for VDBL_FILT).
    """
    seen = {}
    files = [SCH_DIR / "shook.kicad_sch"] + sorted((SCH_DIR / "sheets").glob("*.kicad_sch"))
    for f in files:
        text = f.read_text()
        for block in re.findall(r"\(symbol\s+\(lib_id.*?\n\t\)", text, re.S):
            def prop(name):
                m = re.search(r'\(property "%s" "([^"]*)"' % re.escape(name), block)
                return m.group(1) if m else ""
            ref = prop("Reference")
            if not ref or ref.startswith("#") or ref in seen:
                continue
            seen[ref] = {
                "ref": ref,
                "value": prop("Value"),
                "footprint": prop("Footprint"),
                "mpn": prop("MPN"),
                "manufacturer": prop("Manufacturer"),
                "sheet": f.name,
                # Phase 2. Parts whose correctness lives in a property that is not
                # their value: the doubler reservoir's bias rating (spec Sec.3.6) and
                # the two series elements chosen on DC resistance (Sec.4.2, Sec.4.3).
                # Absent on every part that does not declare them, which is why every
                # assertion below tests the parts it names rather than sweeping.
                "voltage": prop("Voltage"),
                "dcr_max": prop("DCR_max"),
                "i_rated_min": prop("I_rated_min"),
                "dielectric": prop("Dielectric"),
            }
    return list(seen.values())


def test_no_through_hole_part_number_on_an_smd_footprint():
    """procurement-check.md finding 1: ordering the BOM verbatim buys parts that
    do not fit the land pattern. ERC and DRC are both structurally blind to it --
    the footprint is correct, the netlist is correct, and nothing compares a
    value string to a package."""
    offenders = []
    for p in parse_placed_parts():
        pkg = THT_ONLY_VALUES.get(p["value"].strip())
        if pkg and "_SMD:" in p["footprint"]:
            offenders.append(f'{p["ref"]} value={p["value"]!r} ({pkg}) on {p["footprint"]}')
    assert not offenders, (
        "through-hole part numbers on SMD footprints:\n  " + "\n  ".join(offenders)
    )


def test_every_non_passive_names_an_orderable_part():
    """Every IC, diode, transistor, connector and switch carries an MPN, so the
    BOM names something a distributor can actually match."""
    missing = []
    for p in parse_placed_parts():
        if p["ref"].rstrip("0123456789").upper() in PASSIVE_PREFIXES:
            continue
        if not p["mpn"].strip():
            missing.append(f'{p["ref"]} ({p["value"]})')
    assert not missing, "non-passives with no MPN property:\n  " + "\n  ".join(missing)


def test_parser_actually_sees_the_board():
    """Guards the two tests above against silently passing on an empty parse.

    FLOOR TIGHTENED (final whole-branch review, 2026-09-12): this used to assert
    `>= 120` against 142 actual, so the parser could lose 22 parts -- more than
    Phase 2 added in total -- and still report the board as seen. A guard with 15%
    slack is not a guard. The count is now exact, with the real number stated: if
    a future change legitimately adds or removes parts, updating this line is the
    point at which someone confirms the new count is the one they intended.
    """
    parts = parse_placed_parts()
    assert len(parts) == 142, f"expected exactly 142 placed components, parsed {len(parts)}"
    assert any(p["ref"] == "U5" for p in parts), "U5 (ADXL354) not found -- parser is wrong"


#: A curated cross-section of components -- one per sheet, plus the two THT_ONLY_VALUES-
#: sensitive refs -- whose Value this test knows and checks exactly. All verified directly
#: against parse_placed_parts() output on 2026-08-17; none of these components' Values are
#: legitimately empty (checked across all 129 placed parts before writing this, per the
#: "don't assert a blanket rule without checking" discipline this repo's other tests follow).
#:
#: D1/D2 RENUMBERED at Phase 2 Task 6 (spec Sec.4.5): the new USB-input TVS is also a
#: power-sheet "D"-prefixed part, placed (per that task's own brief) before the
#: pre-existing bootstrap diode's own next_ref("D") call within _place_charger()/
#: _place_doubler()'s call order, so it takes "D1" and the real, THT-sensitive parts
#: this test exists to check both shift down by one -- "D1" (bootstrap Schottky) ->
#: "D2", "D2" (first per-axis clamp) -> "D3". Re-verified directly against
#: parse_placed_parts() output after Task 6's regeneration, same discipline as the
#: original 2026-08-17 verification, not assumed from the shift alone.
KNOWN_VALUES = {
    "U5": "ADXL354C",           # frontend.kicad_sch
    "D2": "B5817W",             # power.kicad_sch -- THT_ONLY_VALUES-sensitive: must read as
    # the real value, not "1N5817" (which through_hole/SMD-footprint check would flag) and
    # not "" (which it silently would not)
    "D3": "1N4148W-7-F",        # detector.kicad_sch -- same reasoning, not "1N4148"
    "R9": "1.0",                # power.kicad_sch -- the LP2951 ESR-zero resistor, one of the
    # four non-interchangeable value sets the project's Global Constraints protect
    "SW2": "TEST (momentary)",  # indicators.kicad_sch
    "RV1": "5.00k",             # detector.kicad_sch
}


def test_parser_extracts_the_values_it_reports_not_just_the_references():
    """Closes a gap test_parser_actually_sees_the_board leaves open.

    That guard checks component COUNT and that U5 exists BY REFERENCE -- neither depends on
    Value parsing succeeding. If the Value-extraction regex ever broke (say, the property
    block format changed) while Reference extraction kept working, every part's "value" would
    silently come back "" -- THT_ONLY_VALUES.get("") is None for every part, so
    test_no_through_hole_part_number_on_an_smd_footprint would find zero offenders and PASS,
    vacuously, on a board that could carry the exact through-hole-on-SMD defect this suite
    exists to catch. This asserts real, SPECIFIC values -- not just non-empty ones -- for
    components spanning all four sheets, including D1 and D2, whose correct values must read
    as the SMD order code and not as the through-hole generic those two tests distinguish
    between. A broken parser fails here loudly instead of two tests over, silently.
    """
    parts = {p["ref"]: p for p in parse_placed_parts()}
    wrong = []
    for ref, expected in KNOWN_VALUES.items():
        actual = parts.get(ref, {}).get("value")
        if actual != expected:
            wrong.append(f"{ref}: expected {expected!r}, parsed {actual!r}")
    assert not wrong, (
        "Value extraction disagrees with the known schematic:\n  " + "\n  ".join(wrong)
    )


#: The two charge-pump reservoir capacitors, named by the nets they bridge rather than by
#: designator. `C4`/`C5` are what they happen to be called today; Phase 2's thirteen added
#: components moved almost every other `C` on this board, and procurement-check.md finding 5
#: records one designator (`C23`) that changed VALUE as well as number in exactly that way.
#: Net topology is the stable identity -- the same discipline test_netlist.py's
#: `_part_between()` applies everywhere else on this branch.
DOUBLER_RESERVOIRS = {
    ("PUMP_P", "PUMP_N"): "the flying capacitor across the pump",
    ("VDBL_RAW", "AGND"): "the pump's own output reservoir",
}


def test_doubler_reservoir_caps_carry_a_voltage_rating():
    """Spec Sec.3.6: a 16V X5R 1206 at VDBL_RAW's ~8.4V loses 50-70% of its marked
    capacitance. A 47uF part that behaves as 15-25uF is not a reservoir, and Sec.4.2's
    LC filter is sized against the real one. The rating is what makes the marked value
    mean something, so it must be on the BOM, not in a comment.

    REWRITTEN (final whole-branch review, 2026-09-12) on two counts, both of which made
    this test weaker than it read:
      - it hardcoded `C4`/`C5`, the one identity this branch proved unstable;
      - it asserted `part["voltage"]` for TRUTHINESS and `"1210" in footprint` as a
        SUBSTRING, so `Voltage: "1V"` on a `C_1210_3225Metric` footprint would have
        passed -- a part whose rating is below the bias it sits at, certified by the
        test written to catch exactly that.
    Both are now exact: the parts are found by the nets they bridge, and value, voltage,
    dielectric and footprint are compared for equality.
    """
    _ensure_netlist()
    pads = parse_netlist(NETLIST)
    placed = {p["ref"]: p for p in parse_placed_parts()}

    for (net_a, net_b), role in sorted(DOUBLER_RESERVOIRS.items()):
        hits = [ref for ref, by_pad in pads.items()
                if ref.startswith("C") and {net_a, net_b} <= set(by_pad.values())]
        assert len(hits) == 1, (
            f"expected exactly one capacitor between {net_a} and {net_b} ({role}), "
            f"found {sorted(hits)}"
        )
        ref = hits[0]
        assert ref in placed, f"{ref} is in the netlist but not in any .kicad_sch"
        part = placed[ref]

        assert part["value"] == "47uF", f"{ref} ({role}) is {part['value']!r}, not 47uF"
        assert part["voltage"] == "25V", (
            f"{ref} ({role}) is rated {part['voltage']!r}. Spec Sec.3.6 requires 25V: at "
            "VDBL_RAW's ~8.4V bias a 16V X5R loses 50-70% of its marked capacitance, so "
            "the rating is not a formality -- and a rating that merely EXISTS is not one "
            "that is high enough"
        )
        assert part["dielectric"] == "X5R", (
            f"{ref} ({role}) is {part['dielectric']!r}, not X5R -- 47uF in this case size "
            "does not exist in a better dielectric, so a change here means the part moved"
        )
        assert part["footprint"] == "Capacitor_SMD:C_1210_3225Metric", (
            f"{ref} ({role}) must be 1210 per spec Sec.3.6, not {part['footprint']!r}"
        )


def test_parts_chosen_on_a_hidden_parameter_carry_it_to_the_bom():
    """Three Phase 2 parts are selected on a parameter that is not their headline value.
    A substitution on the headline alone breaks, respectively, the +5V5 headroom budget,
    interface-note.md's published 100ohm output impedance, and the charger. The limit
    therefore has to be ON the BOM, not in a comment.

    EXTENDED TO COVER L1 (final whole-branch review, 2026-09-12). The comment above said
    "three parts" and the filter below said `"CommonMode" not in footprint`, which
    excluded L1 -- the third one. L1 also carried no constraining property at all, though
    procurement-check.md records it was selected on DC CURRENT RATING: once Task 6's fix
    round threaded the USB return through winding {2,3}, that winding carries the full
    ~500mA charge current. So the fix was two-sided: gen_shook_power.py now puts
    `I_rated_min` on L1, and this test stops skipping it. The constraint is not the same
    KIND for all three -- L2 and FB1 are bounded ABOVE on DCR, L1 bounded BELOW on
    current -- so each part is checked against the property that actually constrains it,
    rather than against one property that would be wrong for one of them.

    ALSO: the two `DCR_max` values and the `I_rated_min` value now reach shook-bom.csv
    itself, which they did not before -- see hardware/README.md's BOM export recipe,
    items (3)-(5). This test reads .kicad_sch, so it could pass while the artifact a
    purchaser actually reads carried no limit at all; that gap is now closed at the
    export command, not here.
    """
    placed = {p["ref"]: p for p in parse_placed_parts()}

    #: ref -> (constraining property, what a headline-only substitution would break)
    CONSTRAINED = {
        "L2": ("dcr_max", "the +5V5 headroom budget (spec Sec.4.2)"),
        "FB1": ("dcr_max", "interface-note.md's published 100ohm output impedance (Sec.4.3)"),
        "L1": ("i_rated_min", "the charger -- its return winding carries the full "
                              "~500mA charge current (Sec.4.5)"),
    }
    # Guard the loop against silently checking nothing if a designator moves: every part
    # named above must actually be on the board. Resolving these three by reference is
    # safe in a way the C4/C5 test's was not -- L1/L2/FB1 are the ONLY L- and FB-prefixed
    # parts on the board, so there is nothing for a ref shift to swap them with.
    missing = sorted(set(CONSTRAINED) - set(placed))
    assert not missing, f"constrained parts vanished from the schematic: {missing}"
    l_and_fb = sorted(r for r in placed if r.rstrip("0123456789") in ("L", "FB"))
    assert l_and_fb == sorted(CONSTRAINED), (
        f"the board's L/FB parts are {l_and_fb} but this test knows {sorted(CONSTRAINED)} "
        "-- a new inductor or ferrite was added and nothing here checks what it was "
        "chosen on"
    )

    for ref, (prop_key, what_breaks) in sorted(CONSTRAINED.items()):
        part = placed[ref]
        assert part[prop_key], (
            f"{ref} is chosen on {prop_key}, not on its headline value "
            f"({part['value']!r}) -- the limit must reach the BOM or a substitution "
            f"will break {what_breaks} silently"
        )
        # Task 7: PASSIVE_PREFIXES holds both L and FB, so
        # test_every_non_passive_names_an_orderable_part never forces any of them to
        # carry an MPN -- yet these are exactly the parts a limit means nothing without:
        # a limit on the BOM that nobody is bound to meet by picking a real part is a
        # limit in name only. This assertion selects the same parts as the one above
        # precisely so a future removal of any MPN is caught here, not just noticed by a
        # human rereading the schematic.
        assert part["mpn"], (
            f"{ref} is chosen on {prop_key} ({part[prop_key]}) but carries no MPN -- "
            "the constrained part's identity matters as much as the limit itself"
        )
