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
    individual parts" section. 96 of 129 components are generic R/C (59 R +
    37 C); L is included for the same series-based policy even though no
    inductors are placed on this board today.
  - TP: procurement-check.md's own words for TP1 -- "a bare plated pad.
    Nothing to order." A test point isn't a passive being exempted from
    sourcing; it is a pad with no part to source at all.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCH_DIR = ROOT / "hardware" / "shook"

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
PASSIVE_PREFIXES = {"R", "C", "L", "TP"}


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
    poles (2 blocks). Across the four sheets there are 151 raw `(symbol
    (lib_id ...` blocks, 5 of which are PWR_FLAG power symbols (Reference
    starts with "#", excluded below). Of the remaining 146, U6/U10/U11/U12
    contribute 4 extra blocks apiece and SW1 contributes 1, i.e. 17 extras --
    which is exactly the gap between 146 and the 129 unique reference
    designators this returns. 129 is also the number procurement-check.md
    itself uses ("96 of the 129 components are generic R/C" -- 59 R + 37 C,
    both verified against that file's own passives table). Returning raw
    blocks instead would both overshoot "~129" and print the same missing-MPN
    offender 5 times for one physical IC.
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
    """Guards the two tests above against silently passing on an empty parse."""
    parts = parse_placed_parts()
    assert len(parts) >= 120, f"expected ~129 placed components, parsed {len(parts)}"
    assert any(p["ref"] == "U5" for p in parts), "U5 (ADXL354) not found -- parser is wrong"
