"""fab-prep Task 5: the parts map -- every BOM line gets a real maker part and a statement of
who places it, ahead of the PCBWay turnkey order (5 boards, 1 assembled).

`hardware/shook/fab/parts-map.csv` is hand-kept. Its columns follow wl-sync's
`hardware/breakout/fab/jlc-parts.csv` (Value, Footprint, Placement, MPN, Manufacturer, LCSC
Part #, Substitutes, Spec, PCBWay, Note) and add what wl-sync's PCBWay turnkey export writes
(Line, Qty, Designators, Description, Package, Type) plus each row's check evidence (Part data,
Status, Stock, Source, Checked, Open). The map is keyed on MPN plus Manufacturer; the LCSC
number is informational only.

Rows are matched the way wl-sync's `export_fab.assign` matches them: a part's Value and its
Footprint (library prefix dropped) fnmatch the row's. Nothing here resolves a part by its
designator; the two checks that need one particular part find it by the nets it bridges.

Every distributor figure is a read on the date in the evidence file
(`hardware/shook/fab/sources/parts-evidence-2026-12-07.json`), and every datasheet figure carries
its document and page. Nothing is measured.
"""
import csv
import json
import re
import sys
from fnmatch import fnmatchcase
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hardware.gen.check_shook_netlist import parse_netlist  # noqa: E402
from hardware.gen import npf_budget as B  # noqa: E402
from test_bom import SCH_DIR, _bom_rows, _quantity, parse_placed_parts  # noqa: E402
from test_netlist import NETLIST, _ensure_netlist  # noqa: E402

MAP_CSV = SCH_DIR / "fab" / "parts-map.csv"
EVIDENCE = SCH_DIR / "fab" / "sources" / "parts-evidence-2026-12-07.json"
BOARD = SCH_DIR / "shook.kicad_pcb"

COLUMNS = ["Value", "Footprint", "Placement", "MPN", "Manufacturer", "Description", "Package",
           "Type", "Substitutes", "Spec", "PCBWay", "Line", "Qty", "Designators", "LCSC Part #",
           "Part data", "Status", "Stock", "Source", "Checked", "Open", "Note"]
PLACEMENTS = {"pcbway", "hand-fit", "dnp", "no-part"}

#: A commodity line no reachable source could fill (controller ruling 3). Counted, never
#: guessed: R56's 1.05M 0.1 % 0603 exists nowhere in stock or in a catalogue (task-5-report.md).
NO_MPN = "NO MPN"
NO_MPN_ROWS = 1

#: U4, REF30 or REF30E, is the owner's call (controller ruling 4). Its MPN cell holds this marker
#: naming both order codes; one row, no more.
PENDING = "PENDING OWNER: "
PENDING_ROWS = 1

#: BOM rating column -> (Part data keys that answer it, how the part must compare).
SPEC_KEYS = {
    "Tolerance": ("Tolerance", "Resistance Tolerance"),
    "Voltage": ("Voltage - Rated", "Voltage Rating - DC"),
    "Dielectric": ("Temperature Coefficient", "Dielectric Material"),
    "DCR_max": ("DC Resistance (DCR) (Max)",),
    "I_rated_min": ("Current Rating (Max)",),
    "ESR_max": ("ESR DC (Max)",),
    "I_leak_max": ("Leakage Current (Max)",),
    "V_standoff": ("Voltage - Reverse Standoff (Typ)",),
    "V_clamp_max": ("Voltage - Clamping (Max) @ Ipp",),
    "Z_min": ("Impedance @ Frequency",),
}
VALUE_KEYS = ("Capacitance", "Resistance", "Impedance @ Frequency")
_PREFIX = {"p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6, "m": 1e-3, "": 1.0, "k": 1e3, "M": 1e6}


def _map():
    with MAP_CSV.open(newline="") as fh:
        return list(csv.DictReader(fh))


def _evidence():
    return json.loads(EVIDENCE.read_text())


def _real(row):
    """True for a row naming one orderable part (not blank, not NO MPN, not pending)."""
    return bool(row["MPN"]) and row["MPN"] != NO_MPN and not row["MPN"].startswith(PENDING)


def _assign():
    """{ref: (part, [matching rows])} -- wl-sync's match rule, every match kept."""
    rows = _map()
    out = {}
    for p in parse_placed_parts():
        fp = p["footprint"].split(":", 1)[-1]
        out[p["ref"]] = (p, [r for r in rows if fnmatchcase(p["value"], r["Value"])
                             and fnmatchcase(fp, r["Footprint"])])
    return out


def _ref_key(ref):
    m = re.match(r"([A-Za-z]+)(\d+)$", ref)
    return (m.group(1), int(m.group(2)))


def _board_attrs():
    """{footprint name without library: its (attr ...) text} from the board file."""
    out = {}
    for m in re.finditer(r'\(footprint "([^"]+)"(.*?)\n\t\)', BOARD.read_text(), re.S):
        a = re.search(r"\(attr ([^)]*)\)", m.group(2))
        out.setdefault(m.group(1).split(":", 1)[1], set()).add(a.group(1) if a else "")
    return out


def _part_data(row):
    """{key: (value, source tag)} from 'key=value [tag]; ...'. The tag is the LAST bracket of
    an item, so a value may itself hold brackets ('0603 [1608 Metric]')."""
    out = {}
    if not row["Part data"]:
        return out
    for item in row["Part data"].split("; "):
        m = re.fullmatch(r"(.+?)=(.*) \[([^\]]*)\]", item)
        assert m, f"{row['Value']}: Part data item without key=value [source]: {item!r}"
        out[m.group(1)] = (m.group(2), m.group(3))
    return out


def _num(text):
    """Leading quantity of a distributor field ('0.1 µF', '10000 pF', '100 kOhms', '1 MOhms',
    '50mOhm', '2.2A', '2.7 V', '± 25ppm/°C'), scaled by its SI prefix."""
    m = re.search(r"([0-9]*\.?[0-9]+)\s*([pnuµmkM]?)", text.replace("±", ""))
    assert m, f"no quantity in {text!r}"
    return float(m.group(1)) * _PREFIX[m.group(2)]


def _tol(text):
    """(low %, high %) of '±10%', '10%', '-10%, +30%', '-10/+30%', '± 0.1%'."""
    nums = [float(x) for x in re.findall(r"[0-9]*\.?[0-9]+", text)]
    if len(nums) == 1:
        return (-nums[0], nums[0])
    assert len(nums) == 2 and "-" in text and "+" in text, f"tolerance {text!r}"
    return (-nums[0], nums[1])


def test_the_map_carries_what_the_pcbway_export_needs():
    """wl-sync's export_fab.read_map refuses any other Placement, PCBWay or Substitutes value,
    and its PCBWay writer refuses a blank Substitutes or a 'Yes' without the Spec a substitute
    must meet (wl-sync hardware/gen/export_fab.py, read_map and pcbway)."""
    with MAP_CSV.open(newline="") as fh:
        assert next(csv.reader(fh)) == COLUMNS
    for r in _map():
        tag = f"{r['Value']} ({r['Footprint']})"
        assert r["Placement"] in PLACEMENTS, tag
        assert r["PCBWay"] in ("", "off"), tag
        assert r["Substitutes"] in ("Yes", "No"), f"{tag}: Substitutes must never be blank"
        assert r["Substitutes"] == "No" or r["Spec"], f"{tag}: Substitutes Yes without a Spec"
        assert r["Description"] and r["Package"] == r["Footprint"], tag
        assert ":" not in r["Footprint"], f"{tag}: footprints are matched without the library"


def test_every_placed_part_matches_exactly_one_row_and_every_row_is_used():
    """wl-sync takes the FIRST row that matches; demanding exactly one makes row order
    irrelevant, so a row added later cannot silently capture another line's parts."""
    assigned = _assign()
    bad = {ref: [r["Value"] for r in rows] for ref, (_, rows) in assigned.items() if len(rows) != 1}
    assert not bad, f"parts matching other than one map row: {bad}"
    used = {id(rows[0]) for _, rows in assigned.values()}
    rows = _map()
    # _assign() reads its own copy; compare by (Value, Footprint), which is unique per row.
    keys = [(r["Value"], r["Footprint"]) for r in rows]
    assert len(set(keys)) == len(keys), "two rows share a Value and Footprint"
    hit = {(rs[0]["Value"], rs[0]["Footprint"]) for _, rs in assigned.values()}
    assert hit == set(keys), f"rows no part uses: {sorted(set(keys) - hit)}"
    assert len(used) == len(rows)
    assert len(assigned) == 157


def test_designators_quantities_lines_and_types_agree_with_the_design():
    """Line, Qty, Designators and Type are written into the map for the PCBWay turnkey BOM. They
    are derived, so they are checked: Designators and Qty against the parts each row matches,
    Type against the board's own footprint attributes, and Line the way wl-sync's pcbway()
    numbers lines -- one per (MPN, Manufacturer), a row with no MPN on its own, ordered by first
    designator, fitted rows only."""
    by_row = {}
    for ref, (_, rows) in _assign().items():
        by_row.setdefault((rows[0]["Value"], rows[0]["Footprint"]), []).append(ref)
    attrs = _board_attrs()
    lines = {}
    for i, r in enumerate(_map()):
        refs = sorted(by_row[(r["Value"], r["Footprint"])], key=_ref_key)
        tag = f"{r['Value']} ({r['Footprint']})"
        assert r["Designators"] == ",".join(refs), tag
        assert int(r["Qty"]) == len(refs), tag
        (attr,) = attrs[r["Footprint"]]
        if r["Placement"] == "no-part":
            assert "exclude_from_bom" in attr and r["Line"] == "" and not r["MPN"], tag
            continue
        assert "exclude_from_bom" not in attr, f"{tag}: the board leaves it off the BOM"
        assert r["Type"] == {"smd": "SMD", "through_hole": "THT"}[attr], tag
        key = (r["MPN"], r["Manufacturer"]) if r["MPN"] != NO_MPN else ("row", i)
        lines.setdefault(key, [set(), []])[0].add(r["Line"])
        lines[key][1].extend(refs)
    order = sorted(lines.values(), key=lambda v: _ref_key(min(v[1], key=_ref_key)))
    assert [v[0] for v in order] == [{str(n)} for n in range(1, len(order) + 1)]


def test_placement_classes_follow_their_rules():
    """pcbway is the default: the assembled board is a PCBWay turnkey order. hand-fit needs a
    stated reason in its Note (controller ruling 1); none is stated anywhere today, so no row is
    hand-fit. dnp must agree with the schematic, which marks no part DNP -- if one is marked
    later, this test must learn which row it is. no-part is a footprint the board itself keeps
    off the BOM (checked above)."""
    for r in _map():
        if r["Placement"] == "hand-fit":
            assert re.search(r"\bhand-fit because\b", r["Note"], re.I), (
                f"{r['Value']}: hand-fit without a stated reason")
    sheets = [SCH_DIR / "shook.kicad_sch"] + sorted((SCH_DIR / "sheets").glob("*.kicad_sch"))
    assert not any("(dnp yes)" in f.read_text() for f in sheets)
    assert not [r for r in _map() if r["Placement"] == "dnp"]


def test_the_bom_part_is_kept_and_only_u4_waits_on_the_owner():
    """A BOM line that names an MPN keeps it, with its Manufacturer as written. The single
    exception is the pending REF30/REF30E row, whose marker must still name the BOM's MPN."""
    bom = _bom_rows()
    pending = set()
    for ref, (part, (row,)) in _assign().items():
        line = bom[ref]
        if row["MPN"].startswith(PENDING):
            pending.add((row["Value"], row["Footprint"]))
            assert line["MPN"] in row["MPN"][len(PENDING):].split(" | "), ref
            assert row["Manufacturer"] == line["Manufacturer"], ref
        elif line["MPN"]:
            assert (row["MPN"], row["Manufacturer"]) == (line["MPN"], line["Manufacturer"]), (
                f"{ref}: map names {row['MPN']} ({row['Manufacturer']}), BOM {line['MPN']}"
                f" ({line['Manufacturer']})")
        elif row["Placement"] != "no-part":
            assert row["MPN"], f"{ref}: a fitted part with a blank MPN -- write {NO_MPN!r}"
    assert len(pending) == PENDING_ROWS
    assert sum(r["MPN"].startswith(PENDING) for r in _map()) == PENDING_ROWS


def test_no_mpn_rows_are_counted_and_open():
    rows = [r for r in _map() if r["MPN"] == NO_MPN]
    assert len(rows) == NO_MPN_ROWS
    bom = _bom_rows()
    for ref, (_, (row,)) in _assign().items():
        if row["MPN"] == NO_MPN:
            assert not bom[ref]["MPN"], f"{ref}: NO MPN on a line whose BOM names one"
            assert not row["Manufacturer"] and not row["Part data"], ref


def test_part_data_and_stock_agree_with_the_evidence_record():
    """Every [dk] figure is the DigiKey parameter of the BOM maker's record and every [e14]
    figure the element14 attribute, both as stored in the evidence file; Status is the DigiKey
    lifecycle status; the Stock cell is recomputed from the same file. A [ds ...] figure names its
    document and page instead."""
    ev = _evidence()
    parts = ev["parts"]
    for r in _map():
        tag = f"{r['Value']} ({r['Footprint']})"
        assert r["Checked"] == ev["read"], tag
        assert r["Source"], f"{tag}: no evidence source"
        assert r["LCSC Part #"] == "" or re.fullmatch(r"C\d+", r["LCSC Part #"]), tag
        if r["MPN"].startswith(PENDING):
            for mpn in r["MPN"][len(PENDING):].split(" | "):
                assert parts[mpn]["digikey"]["status"] == "Active", mpn
            continue
        if not _real(r):
            continue
        e = parts[r["MPN"]]
        dk = e["digikey"]
        assert r["Status"] == (dk["status"] if dk else "no DigiKey record; Farnell "
                               + e["farnell"][0]["status"]), tag
        for key, (value, src) in _part_data(r).items():
            if src == "dk":
                assert dk["parameters"][key] == value, f"{tag}: {key}"
            elif src == "e14":
                assert e["element14_attributes"][key] == value, f"{tag}: {key}"
            else:
                assert re.match(r"ds \S.* p\.\s?\d", src) or "cited in" in src, f"{tag}: {src}"

        def e14(hits):
            if isinstance(hits, dict):
                return "no answer"
            return f"{max(h['stock'] or 0 for h in hits):,}" if hits else "not listed"
        dkp = e.get("digikey_page", {}).get("stock", "not read")
        dkp = f"{int(dkp):,}" if dkp.isdigit() else dkp
        assert r["Stock"] == f"DigiKey={dkp}; Newark={e14(e['newark'])}; Farnell={e14(e['farnell'])}", tag


def test_mapped_parts_meet_or_beat_the_bom_ratings():
    """Controller ruling 3: a mapped part meets or beats every rating its BOM line states --
    Tolerance, Voltage, Dielectric, DCR_max, I_rated_min, ESR_max, I_leak_max, V_standoff,
    V_clamp_max, Z_min -- and carries the same value. A rating the BOM states and the Part data
    does not answer fails: a silent skip is how a substitution on the headline alone gets in.
    Film lines map only to film parts; C0G and 0.1 % stay at their grade (the tolerance and
    dielectric comparisons below)."""
    bom = _bom_rows()
    wrong = []
    for ref, (part, (row,)) in sorted(_assign().items(), key=lambda kv: _ref_key(kv[0])):
        if not _real(row):
            continue
        line, pd = bom[ref], _part_data(row)
        prefix = ref.rstrip("0123456789")
        if prefix in ("R", "C", "FB", "RV"):
            vk = [k for k in VALUE_KEYS if k in pd]
            assert vk, f"{ref}: no value in the Part data"
            got, want = _num(pd[vk[0]][0]), _quantity(line["Value"])
            if abs(got - want) > 1e-9 * want:
                wrong.append(f"{ref}: value {pd[vk[0]][0]} for {line['Value']}")
        for col, keys in SPEC_KEYS.items():
            if not line[col]:
                continue
            have = [k for k in keys if k in pd]
            if not have:
                wrong.append(f"{ref}: BOM states {col}={line[col]} and the Part data does not answer it")
                continue
            val = pd[have[0]][0]
            if col == "Tolerance":
                lo, hi = _tol(val)
                blo, bhi = _tol(line[col])
                ok = lo >= blo and hi <= bhi
            elif col == "Dielectric":
                if line[col].startswith("Film"):
                    ok = (("Polyester" in val or "Polypropylene" in val) and "Ceramic" not in val
                          and ("PET" in val if "PET" in line[col] else True))
                else:
                    ok = line[col] in val.split(", ")
            elif col == "Z_min":
                ztol = _tol(pd["Impedance Tolerance"][0])[0] / 100
                ok = _num(val) * (1 + ztol) >= _quantity(line[col]) - 1e-9
            elif col in ("DCR_max", "ESR_max", "I_leak_max", "V_clamp_max"):
                ok = _num(val) <= _quantity(line[col]) + 1e-12
            else:
                ok = _num(val) >= _quantity(line[col]) - 1e-12
            if not ok:
                wrong.append(f"{ref}: {col} {val!r} does not meet the BOM's {line[col]!r}")
    assert not wrong, "\n  ".join([""] + wrong)


def test_substitutes_yes_only_on_generic_passives():
    """wl-sync README section 1b: 'Yes' only for generic passives with a full Spec; never for a
    part chosen on a parameter that is not its value (a locked MPN, film, 0.1 %, the spec-bearing
    columns), ICs, diodes, connectors."""
    bom = _bom_rows()
    for ref, (part, (row,)) in _assign().items():
        if row["Substitutes"] != "Yes":
            continue
        line = bom[ref]
        assert ref.rstrip("0123456789") in ("R", "C") and row["Type"] == "SMD", ref
        assert not line["MPN"], f"{ref}: its BOM line locks an MPN"
        assert not line["Dielectric"].startswith("Film"), ref
        assert line["Tolerance"] in ("", "1%", "5%", "10%"), ref
        assert not any(line[c] for c in SPEC_KEYS if c not in ("Tolerance", "Voltage", "Dielectric")), ref


def test_the_rail_failure_divider_meets_its_budget_or_is_open():
    """npf_budget's rail-failure trip assumes 0.1 % resistors at 25 ppm/C (RAIL_FAIL_R_TOL,
    RAIL_FAIL_R_TCR). Both resistors on VBAT_UV are found by net and must meet those figures,
    or carry NO MPN with an open owner item -- never a 1 % part slipped in quietly."""
    _ensure_netlist()
    pads = parse_netlist(NETLIST)
    assigned = _assign()
    divider = sorted(r for r, by_pad in pads.items() if r.rstrip("0123456789") == "R"
                     and "VBAT_UV" in by_pad.values())
    assert len(divider) == 2, divider
    for ref in divider:
        (row,) = assigned[ref][1]
        if row["MPN"] == NO_MPN:
            assert row["Open"].startswith("OWNER"), ref
            continue
        pd = _part_data(row)
        tol = _tol(pd.get("Tolerance", pd.get("Resistance Tolerance"))[0])[1] / 100
        tcr = float(re.search(r"[0-9]*\.?[0-9]+", pd["Temperature Coefficient"][0]).group()) * 1e-6
        assert tol <= B.RAIL_FAIL_R_TOL and tcr <= B.RAIL_FAIL_R_TCR, (ref, tol, tcr)


def test_procurement_problems_are_open_owner_items():
    """A row that is not Active, has no MPN, waits on the owner, or shows no stock anywhere it
    was read carries an Open entry for the owner; and every Open entry is addressed to one."""
    for r in _map():
        tag = f"{r['Value']} ({r['Footprint']})"
        if r["Open"]:
            assert r["Open"].startswith("OWNER"), tag
        if r["Placement"] == "no-part":
            continue
        figures = [int(x.replace(",", "")) for x in re.findall(r"=([0-9][0-9,]*)", r["Stock"])]
        needs = (r["Status"] not in ("Active", "no DigiKey record; Farnell STOCKED")
                 or not _real(r) or not any(figures))
        assert r["Open"] or not needs, f"{tag}: {r['Status']}, stock {r['Stock']!r}, no Open entry"
