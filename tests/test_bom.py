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

    COUNTS UPDATED AT NP-F POWER (2026-12-06, plan Task 2), re-verified the same way: 153 raw
    blocks, 6 of them PWR_FLAGs (power now flags VBAT, AGND, PACK_F, VHOLD and GND_SW;
    indicators TEST_BTN), 147 others, of which U6/U10/U11/U12 still contribute 4 extras
    apiece -- SW1 no longer does, being an SPDT drawn as one unit -- so 131 unique references
    (56 R + 42 C). The USB charger, doubler and their indicators left; the NP-F entry,
    ideal diode and holdover bank came in.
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
                # NP-F power (2026-12-06): the holdover cells, the entry TVS and the entry
                # ferrite are likewise chosen on parameters that are not their value.
                "v_rated": prop("V_rated"),
                "esr_max": prop("ESR_max"),
                "i_leak_max": prop("I_leak_max"),
                "v_standoff": prop("V_standoff"),
                "v_clamp_max": prop("V_clamp_max"),
                "z_min": prop("Z_min"),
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
    # 142 until NP-F power (2026-12-06), which removed the USB charger, the doubler and their
    # indicators and added the pack entry, ideal diode and holdover bank: 131.
    assert len(parts) == 131, f"expected exactly 131 placed components, parsed {len(parts)}"
    assert any(p["ref"] == "U5" for p in parts), "U5 (ADXL354) not found -- parser is wrong"


#: A curated cross-section of components -- one per sheet, plus the THT_ONLY_VALUES-sensitive
#: diode -- whose Value this test knows and checks exactly. Re-verified directly against
#: parse_placed_parts() output on 2026-12-06 (NP-F power, plan Task 2), which renumbered the
#: power sheet and shifted the D prefix down by one:
#:   - the doubler's bootstrap Schottky (B5817W, formerly "D2", THT_ONLY_VALUES-sensitive
#:     against "1N5817") LEFT with the doubler, so that check now rests on the detector's
#:     1N4148W alone, which moved "D3" -> "D2";
#:   - the LP2951 ESR-zero resistor moved "R9" -> "R8" (still "1.0", still one of the four
#:     non-interchangeable value sets the project's Global Constraints protect);
#:   - "D1" is now the pack-entry TVS, SMAJ11A.
KNOWN_VALUES = {
    "U5": "ADXL354C",           # frontend.kicad_sch
    "D1": "SMAJ11A",            # power.kicad_sch -- the NP-F pack-entry TVS
    "D2": "1N4148W-7-F",        # detector.kicad_sch -- THT_ONLY_VALUES-sensitive: must read as
    # the real SMD order code, not "1N4148" (which the through-hole/SMD-footprint check would
    # flag) and not "" (which it silently would not)
    "R8": "1.0",                # power.kicad_sch -- the LP2951 ESR-zero resistor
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
    components spanning all four sheets, including D2, whose correct value must read as the
    SMD order code and not as the through-hole generic those two tests distinguish between. A broken parser fails here loudly instead of two tests over, silently.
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


def test_parts_chosen_on_a_hidden_parameter_carry_it_to_the_bom():
    """Parts selected on a parameter that is not their headline value must carry that limit
    on the BOM, not in a comment -- a substitution on the headline alone breaks what the
    limit protects.

    REWRITTEN AT NP-F POWER (2026-12-06, plan Task 2). This test named L1 (the USB CM choke,
    I_rated_min), L2 (the doubler's LC inductor, DCR_max) and FB1 (the output ferrite,
    DCR_max) by designator. L1 and L2 left with USB charging and the doubler, and the new
    pack-entry ferrite took "FB1", moving the output ferrite to "FB2" -- the designator
    identity this test used to defend as safe ("the ONLY L- and FB-prefixed parts on the
    board") is exactly what broke. Every part is now found by the nets it bridges.

    The constraint is not the same KIND for every part, so each is checked against the
    properties that actually constrain it:
      - output ferrite (OUT_PROT-SHOOK_OUT): DCR_max -- interface-note.md's published 100ohm
        output impedance (spec Sec.4.3);
      - pack-entry ferrite (PACK_RAW-PACK_F): Z_min (its 165 ohm low limit is why it was
        chosen over a 120 ohm part) and I_rated_min (it carries the whole inrush peak);
      - the four holdover cells: V_rated, ESR_max, I_leak_max -- what the series-voltage
        margin, the hold time and the OFF drain were derived from (npf_budget.py);
      - the pack-entry TVS: V_standoff and V_clamp_max -- above the 8.4 V pack, below the
        LP2951's 30 V absolute maximum.
    Every one must also carry an MPN: a limit nobody is bound to meet by naming a real part
    is a limit in name only, and PASSIVE_PREFIXES exempts L/FB/C from the MPN sweep above.
    """
    _ensure_netlist()
    pads = parse_netlist(NETLIST)
    placed = {p["ref"]: p for p in parse_placed_parts()}

    def bridging(prefixes, a, b):
        return sorted(r for r, by_pad in pads.items()
                      if r.rstrip("0123456789") in prefixes and {a, b} <= set(by_pad.values()))

    out_fb = bridging({"FB", "L"}, "OUT_PROT", "SHOOK_OUT")
    entry_fb = bridging({"FB", "L"}, "PACK_RAW", "PACK_F")
    tvs = bridging({"D"}, "PACK_RAW", "AGND")
    bank = sorted(r for r, by_pad in pads.items() if r.startswith("C")
                  and placed.get(r, {}).get("value") == "1F")
    assert len(out_fb) == 1 and len(entry_fb) == 1 and len(tvs) == 1 and len(bank) == 4, (
        f"resolved output ferrite {out_fb}, entry ferrite {entry_fb}, TVS {tvs}, bank {bank}"
    )

    #: ref -> (constraining properties, what a headline-only substitution would break)
    constrained = {
        out_fb[0]: (("dcr_max",), "interface-note.md's published 100ohm output impedance"),
        entry_fb[0]: (("z_min", "i_rated_min"), "the entry's RF floor and its inrush rating"),
        tvs[0]: (("v_standoff", "v_clamp_max"), "the pack-entry clamp window"),
        **{c: (("v_rated", "esr_max", "i_leak_max"), "the holdover budget") for c in bank},
    }
    # Every L/FB part on the board is one this test knows: a new inductor or ferrite added
    # later fails here until someone states what it was chosen on.
    l_and_fb = sorted(r for r in placed if r.rstrip("0123456789") in ("L", "FB"))
    assert l_and_fb == sorted(out_fb + entry_fb), (
        f"the board's L/FB parts are {l_and_fb} but this test knows {sorted(out_fb + entry_fb)}"
    )
    for ref, (keys, what_breaks) in sorted(constrained.items()):
        part = placed[ref]
        missing = [k for k in keys if not part[k]]
        assert not missing, (
            f"{ref} ({part['value']!r}) is chosen on {keys}, but {missing} are not on it -- "
            f"a substitution on the headline value will break {what_breaks} silently"
        )
        assert part["mpn"], f"{ref} is chosen on {keys} but carries no MPN"
