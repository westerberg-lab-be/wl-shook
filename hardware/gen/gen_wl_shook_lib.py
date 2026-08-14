"""Generator for hardware/lib/wl-shook.kicad_sym -- the custom symbols this design needs
that aren't in any KiCad stock library. Task 3 (docs/superpowers/plans/
2026-08-13-wl-shook.md) confirmed by grepping every .kicad_sym under the KiCad 10.0.5
install for "ADXL35" (zero matches) that the ADXL354 has no stock symbol, unlike the BNC
(Connector_Coaxial), USB-C receptacle (Connector), JST-PH cell connector, switches, LEDs
and every passive this design also uses -- so this file drew exactly one symbol at Task 3.

Task 4 (power sheet) adds two more, LM2660 and DIO5508, for the same reason and via the
SAME build_ic_symbol() helper below -- neither part is stock-covered either, confirmed by
grepping every .kicad_sym under the KiCad 10.0.5 install (`grep -rl '(symbol "LM2660"'` /
`'(symbol "DIO5508"'` -- zero matches for both, unlike the charge-pump-doubler-adjacent
LM2665M6 and the whole BQ2407x/BQ2408x charger family, which ARE stock but were rejected on
other grounds -- see gen_shook_power.py's own module docstring and task-4-report.md for the
full part-selection reasoning). Both reuse an ALREADY-STOCK footprint (Package_SO's plain
SOIC-8 and exposed-pad SOIC-8-1EP respectively), so unlike ADXL354 neither needed a
gen_wl_shook_footprints.py addition -- only the schematic symbol was missing.

Hand-designed from scratch (no stock symbol to extract from), following the same low-level
format hardware/gen/kicad_sch.py's extract_symbol()/unit_pins() expect to read back (see
hardware/README.md's gotchas 1-2): the symbol is written BARE (`(symbol "ADXL354" ...)`, no
library prefix -- extract_symbol() adds "wl-shook:" at read time), with child unit
sub-symbols named "ADXL354_0_1" (graphics) and "ADXL354_1_1" (pins), also bare. Modelled
directly on ../wl-sync/hardware/gen/gen_wl_sync_lib.py's build_ic_symbol() (its TPS7A4901/
TPS7A3001 entries are the closest precedent: a real IC with a real per-pin electrical type,
not a generic connector) -- same PITCH/PAD/PIN_LEN constants, same two-column box layout,
same self_check() round-trip discipline before writing to disk.

PIN TABLE: taken verbatim from hardware/part-selection.md Sec.2.6 (itself transcribed from
the datasheet's own Table 8 / Figure 6, independently re-verified by a reviewer). Every pin
name below must match part-selection.md character for character -- Task 8's netlist
assertions read pin functions by name, and part-selection.md exists specifically because an
earlier plan draft got several of these names wrong (notably "STANDBY" for the real `STBY`).
Do not hand-edit a pin name here without re-checking it against part-selection.md first.

PIN ELECTRICAL TYPES (etype): not given verbatim by any source, so chosen here with
reasoning recorded once, per pin group, rather than asserted silently:
  - RANGE, ST1, ST2, STBY: digital level-select/strobe inputs to the part (tie to ground or
    VDDIO) -> "input".
  - TEMP, XOUT, YOUT, ZOUT: analog outputs the part drives -> "output".
  - VDDIO, VSS, VSUPPLY: per part-selection.md Sec.2.8, VSUPPLY is the real board supply
    (2.25-3.6V, enables the internal LDOs) and VDDIO/VSS are its digital-supply/ground
    counterparts -> "power_in" (something else on the sheet must drive them).
  - V1P8DIG, V1P8ANA: per part-selection.md Sec.2.6, "internally regulated from VSUPPLY, OR
    externally supplied if VSUPPLY is tied to VSS" -- genuinely bidirectional by board
    configuration. This design's own architecture (spec, wl-shook design doc) uses VSUPPLY
    as the real input with the internal LDOs active (the simpler, default application), so
    these two act as regulated OUTPUTS in that mode -> "power_out". Task 5 (frontend sheet,
    which actually wires this part) should revisit this pairing if it ends up tying VSUPPLY
    to VSS instead (external-1.8V-supply mode), since that would make both "power_in".
  - VSSIO: digital ground counterpart to VDDIO -> "power_in", same reasoning as VDDIO/VSS.
None of this affects Task 3's own ERC pass/fail: the root sheet this task generates places
zero components (gen_shook.py's sheet symbols reference child sheets that don't exist yet),
so this symbol is defined but not yet instantiated in any real circuit. Recorded here so
Task 5 inherits reasoned choices instead of an unexplained etype table.

Symbol layout groups pins by function for schematic readability (left column: supplies/
grounds; right column: control inputs + analog outputs), NOT by physical package side --
schematic pin placement is a free readability choice; the physical package side each pin
sits on is fixed instead in hardware/gen/gen_wl_shook_footprints.py's PIN_POSITIONS table
(the only place physical position matters).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kicad_sch import unit_pins  # noqa: E402  -- self-check reuses this

OUT = Path(__file__).resolve().parent.parent / "lib" / "wl-shook.kicad_sym"

PITCH = 2.54    # vertical pin spacing on the SCHEMATIC symbol -- unrelated to the
# FOOTPRINT's own 1.27mm land-pattern pitch (gen_wl_shook_footprints.py); matches every
# stock connector/IC symbol inspected in wl-sync's own gen_wl_sync_lib.py.
PAD = 1.27      # margin from outermost pin to the body edge, ditto
PIN_LEN = 3.81  # pin stub length, ditto


def _esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"')


def _prop(name: str, value: str, x: float, y: float, hide: bool = True) -> str:
    hide_txt = "\n\t\t\t(hide yes)" if hide else ""
    return (
        f'\t\t(property "{name}" "{_esc(value)}"\n'
        f"\t\t\t(at {x} {y} 0)\n"
        f"\t\t\t(show_name no)\n"
        f"\t\t\t(do_not_autoplace no){hide_txt}\n"
        f"\t\t\t(effects\n"
        f"\t\t\t\t(font\n"
        f"\t\t\t\t\t(size 1.27 1.27)\n"
        f"\t\t\t\t)\n"
        f"\t\t\t)\n"
        f"\t\t)"
    )


def _pin_typed(etype: str, number: str, name: str, x: float, y: float, rot: int) -> str:
    """A pin with a real electrical type (see module docstring) -- so ERC's rules (power
    pin driven, input pin driven, etc.) mean something once a later task wires this part
    into a real circuit, matching hardware/gen/kicad_sch.py's own extract_symbol() etypes
    for stock parts (e.g. Regulator_Linear:LD1117S33TR_SOT223's GND=power_in, VO=power_out)."""
    return (
        f"\t\t\t(pin {etype} line\n"
        f"\t\t\t\t(at {x} {y} {rot})\n"
        f"\t\t\t\t(length {PIN_LEN})\n"
        f'\t\t\t\t(name "{_esc(name)}"\n'
        f"\t\t\t\t\t(effects (font (size 1.27 1.27)))\n"
        f"\t\t\t\t)\n"
        f'\t\t\t\t(number "{_esc(number)}"\n'
        f"\t\t\t\t\t(effects (font (size 1.27 1.27)))\n"
        f"\t\t\t\t)\n"
        f"\t\t\t)"
    )


def _rows_y(n: int) -> list[float]:
    """Y (symbol-local, up-positive) for each of `n` pin rows, top row first, centred on
    Y=0 -- always a multiple of 1.27mm since PITCH=2.54=2x1.27."""
    top = (n - 1) * PITCH / 2
    return [top - i * PITCH for i in range(n)]


def build_ic_symbol(
    symname: str,
    ref_prefix: str,
    value: str,
    description: str,
    keywords: str,
    datasheet: str,
    footprint: str,
    left: list[tuple[str, str, str]],
    right: list[tuple[str, str, str]],
) -> str:
    """One IC symbol: `left`/`right` are [(number, name, etype), ...] top-to-bottom, drawn
    as a two-column box (matches ../wl-sync/hardware/gen/gen_wl_sync_lib.py's
    build_ic_symbol(), which this is a same-repo-local copy of rather than a cross-repo
    import -- see hardware/README.md's vendoring note for kicad_sch.py/kicad_pcb.py, same
    reasoning applies to hand-written generator code that isn't in either vendored file)."""
    n_rows = max(len(left), len(right))
    ys = _rows_y(n_rows)
    half_w = 10 * PITCH  # matches wl-sync's own proven-safe width for visible multi-
    # character pin names (this part's longest, "V1P8DIG"/"V1P8ANA"/"VSUPPLY", is 7 chars,
    # comfortably under the "GPIO14"/"NR/SS" names that width was validated against there).
    body_top = ys[0] + PAD
    body_bot = ys[n_rows - 1] - PAD

    pins_txt = [
        _pin_typed(etype, num, name, -(half_w + PIN_LEN), ys[i], 0)
        for i, (num, name, etype) in enumerate(left)
    ] + [
        _pin_typed(etype, num, name, half_w + PIN_LEN, ys[i], 180)
        for i, (num, name, etype) in enumerate(right)
    ]

    header = (
        f'(symbol "{symname}"\n'
        f"\t\t(pin_names\n"
        f"\t\t\t(offset 1.016)\n"
        f"\t\t)\n"
        f"\t\t(exclude_from_sim no)\n"
        f"\t\t(in_bom yes)\n"
        f"\t\t(on_board yes)\n"
        f"\t\t(in_pos_files yes)\n"
        f"\t\t(duplicate_pin_numbers_are_jumpers no)\n"
        f'{_prop("Reference", ref_prefix, -half_w, body_top + 2.54, hide=False)}\n'
        f'{_prop("Value", value, -half_w, body_bot - 2.54, hide=False)}\n'
        f'{_prop("Footprint", footprint, 0, 0)}\n'
        f'{_prop("Datasheet", datasheet, 0, 0)}\n'
        f'{_prop("Description", description, 0, 0)}\n'
        f'{_prop("ki_keywords", keywords, 0, 0)}'
    )
    body_rect = (
        f'\t\t(symbol "{symname}_0_1"\n'
        f"\t\t\t(rectangle\n"
        f"\t\t\t\t(start {-half_w} {body_top})\n"
        f"\t\t\t\t(end {half_w} {body_bot})\n"
        f"\t\t\t\t(stroke\n"
        f"\t\t\t\t\t(width 0.254)\n"
        f"\t\t\t\t\t(type default)\n"
        f"\t\t\t\t)\n"
        f"\t\t\t\t(fill\n"
        f"\t\t\t\t\t(type background)\n"
        f"\t\t\t\t)\n"
        f"\t\t\t)\n"
        f"\t\t)"
    )
    pins_block = f'\t\t(symbol "{symname}_1_1"\n' + "\n".join(pins_txt) + "\n\t\t)"
    return f"\t{header}\n{body_rect}\n{pins_block}\n\t\t(embedded_fonts no)\n\t)"


# ---------------------------------------------------------------------------
# ADXL354 -- 14-pin analog-output 3-axis MEMS accelerometer, E-14-1 (14-terminal ceramic
# LCC) package. Pin table verbatim from hardware/part-selection.md Sec.2.6 (datasheet
# Table 8 / Figure 6). Grouped left (supplies/grounds) / right (control inputs + analog
# outputs) for schematic readability -- see module docstring for why this differs from the
# footprint's physical pin-per-side layout, and for each etype's reasoning.
# ---------------------------------------------------------------------------
ADXL354_LEFT = [
    ("11", "VSUPPLY", "power_in"),
    ("5", "VDDIO", "power_in"),
    ("10", "V1P8ANA", "power_out"),
    ("8", "V1P8DIG", "power_out"),
    ("9", "VSS", "power_in"),
    ("6", "VSSIO", "power_in"),
]
ADXL354_RIGHT = [
    ("1", "RANGE", "input"),
    ("7", "STBY", "input"),
    ("2", "ST1", "input"),
    ("3", "ST2", "input"),
    ("4", "TEMP", "output"),
    ("12", "XOUT", "output"),
    ("13", "YOUT", "output"),
    ("14", "ZOUT", "output"),
]
_ALL_ADXL354_PINS = ADXL354_LEFT + ADXL354_RIGHT
assert len(_ALL_ADXL354_PINS) == 14
assert sorted((int(n) for n, _, _ in _ALL_ADXL354_PINS)) == list(range(1, 15)), (
    "ADXL354 pin table must cover pin numbers 1..14 exactly once each"
)
# Names must match hardware/part-selection.md Sec.2.6 character for character.
_EXPECTED_NAMES = {
    "1": "RANGE", "2": "ST1", "3": "ST2", "4": "TEMP", "5": "VDDIO", "6": "VSSIO",
    "7": "STBY", "8": "V1P8DIG", "9": "VSS", "10": "V1P8ANA", "11": "VSUPPLY",
    "12": "XOUT", "13": "YOUT", "14": "ZOUT",
}
for _num, _name, _etype in _ALL_ADXL354_PINS:
    assert _name == _EXPECTED_NAMES[_num], (
        f"pin {_num}: got {_name!r}, part-selection.md Sec.2.6 says {_EXPECTED_NAMES[_num]!r}"
    )

SYM_ADXL354 = build_ic_symbol(
    "ADXL354",
    "U",
    "ADXL354",
    "3-axis MEMS accelerometer, analog output, E-14-1 (14-terminal ceramic LCC, "
    "castellated). ADXL354B: +-2g/+-4g; ADXL354C: +-2g/+-8g, range selected by the RANGE "
    "pin (ground=lower range, VDDIO=upper range). Sensitivity 400mV/g typ at +-2g (Table "
    "1). VSUPPLY 2.25-3.6V enables internal LDOs generating V1P8DIG/V1P8ANA; tie VSUPPLY "
    "to VSS instead to supply 1.8V externally (part-selection.md Sec.2.6/2.8).",
    "accelerometer MEMS analog ADXL354 3-axis LCC castellated",
    "https://www.analog.com/media/en/technical-documentation/data-sheets/adxl354_adxl355.pdf",
    "wl-shook:ADXL354_LCC14",
    ADXL354_LEFT, ADXL354_RIGHT,
)


# ---------------------------------------------------------------------------
# LM2660 -- 8-pin CMOS switched-capacitor voltage converter (TI SNVS135E), placed on the
# power sheet as a POSITIVE VOLTAGE DOUBLER (datasheet Sec 9.2.2, Figure 24), not the more
# commonly-drawn inverter. That mode REPURPOSES three pins away from what their own
# silkscreen names suggest -- confirmed against the real datasheet text (Sec 5 Pin
# Configuration and Functions, doubler column) rather than assumed from the pin names:
#   - pin 3, silkscreened "GND", becomes the POSITIVE INPUT SUPPLY in doubler mode.
#   - pin 5, silkscreened "OUT", becomes the GROUND REFERENCE in doubler mode.
#   - pin 8, silkscreened "V+", becomes the DOUBLED OUTPUT in doubler mode.
# Etypes below are assigned by that real doubler-mode function, not by the silkscreen name,
# which is exactly why this is worth a code comment: a reader wiring "GND" to system ground
# out of habit would be wrong. FC (pin 1) is tied to the same input node as pin 3, plus a
# bootstrap Schottky (D1, 1N5817 per the datasheet's own recommendation) from that same node
# to V+ -- selects the fOSC=80kHz (typ) setting AND charges V+ at start-up before the pump
# has run (datasheet Sec 9.2.2.2, "Detailed Design Procedure"). See gen_shook_power.py's own
# _place_doubler() for the full wiring and the reasoning tying 80kHz (this real part's own
# datasheet number) to the design spec's "~85kHz" carrier estimate.
# ---------------------------------------------------------------------------
LM2660_LEFT = [
    ("3", "VIN", "power_in"),   # SILKSCREEN "GND" -- doubler mode repurposes this as the
    # positive input supply, not ground (see block comment above). Named "VIN" here, not
    # "GND", deliberately: this is a hand-authored symbol (no datasheet-mandated pin name
    # to preserve, unlike ADXL354), and a pin literally named "GND" wired to a non-ground
    # net (VBAT) both invites the exact human mistake this comment block warns about AND
    # trips kicad-cli sch erc's own ground_pin_not_ground check (confirmed empirically --
    # this is what that check flagged before the rename). Pin NUMBER 3 still matches the
    # real part exactly; only the schematic-displayed NAME differs from the chip's own
    # silkscreen, which is the one piece of this pin's identity that is actively
    # misleading for how this design uses it.
    ("5", "OUT", "power_in"),   # doubler mode: ground reference (AGND) -- NOT an output
    ("8", "V+", "power_out"),   # doubler mode: doubled positive output
]
LM2660_RIGHT = [
    ("1", "FC", "input"),
    ("6", "LV", "input"),
    ("7", "OSC", "input"),
    ("2", "CAP+", "passive"),
    ("4", "CAP-", "passive"),
]
_ALL_LM2660_PINS = LM2660_LEFT + LM2660_RIGHT
assert len(_ALL_LM2660_PINS) == 8
assert sorted((int(n) for n, _, _ in _ALL_LM2660_PINS)) == list(range(1, 9)), (
    "LM2660 pin table must cover pin numbers 1..8 exactly once each"
)
_EXPECTED_LM2660_NAMES = {
    "1": "FC", "2": "CAP+", "3": "VIN", "4": "CAP-",
    "5": "OUT", "6": "LV", "7": "OSC", "8": "V+",
}
for _num, _name, _etype in _ALL_LM2660_PINS:
    assert _name == _EXPECTED_LM2660_NAMES[_num], (
        f"LM2660 pin {_num}: got {_name!r}, expected {_EXPECTED_LM2660_NAMES[_num]!r} "
        f"(datasheet silkscreen, except pin 3 -- see LM2660_LEFT's own comment)"
    )

SYM_LM2660 = build_ic_symbol(
    "LM2660",
    "U",
    "LM2660",
    "CMOS charge-pump switched-capacitor voltage converter, 100mA, SOIC-8/VSSOP-8. Placed "
    "here as a POSITIVE VOLTAGE DOUBLER (TI SNVS135E Sec 9.2.2): pin 3 (silkscreen GND) is "
    "the positive input, pin 5 (silkscreen OUT) is the ground reference, pin 8 (silkscreen "
    "V+) is the doubled output -- doubler mode repurposes all three away from their "
    "inverter-application silkscreen names. FC=high (tied to the input via a bootstrap "
    "Schottky) selects the 80kHz (typ) oscillator.",
    "charge pump doubler switched capacitor voltage converter LM2660",
    "https://www.ti.com/lit/ds/symlink/lm2660.pdf",
    "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
    LM2660_LEFT, LM2660_RIGHT,
)


# ---------------------------------------------------------------------------
# DIO5508 -- 8-pin single-cell Li-Ion linear battery charger (DIOO Microcircuits, Rev 1.6),
# EP-SOIC8/EP-MSOP8. Selected specifically because it has a genuine, dedicated, externally
# driven Chip Enable pin in a LEADED (not QFN/DFN/VSON) package -- confirmed against the
# real datasheet's own Pin Descriptions table (pin 8): "A high input will put the device in
# the normal operating mode. Pulling the CE pin to low level will put the DIO5508 into
# disable mode." CE IS ACTIVE-HIGH -- this is the charger IC backing gen_shook_power.py's
# SW_CHG_INH interlock, and every mainstream TI/Microchip alternative surveyed for this
# task (BQ2407x, BQ24080/81, BQ24040/41/45 -- all confirmed CE active-LOW; MCP73833/4 --
# confirmed NO externally-driven enable pin at all) either had the OPPOSITE polarity or no
# enable pin, in every case in a QFN/VSON/WSON leadless package this design's hand-solderable
# BOM constraint excludes. See task-4-report.md for the full survey and datasheet evidence.
# ---------------------------------------------------------------------------
DIO5508_LEFT = [
    ("4", "VCC", "power_in"),
    ("3", "GND", "power_in"),
    ("5", "BAT", "power_out"),
]
DIO5508_RIGHT = [
    ("8", "CE", "input"),
    ("2", "PROG", "passive"),
    ("1", "TEMP", "input"),
    ("7", "CHRGb", "open_collector"),
    ("6", "DONE", "open_collector"),
]
_ALL_DIO5508_PINS = DIO5508_LEFT + DIO5508_RIGHT
assert len(_ALL_DIO5508_PINS) == 8
assert sorted((int(n) for n, _, _ in _ALL_DIO5508_PINS)) == list(range(1, 9)), (
    "DIO5508 pin table must cover pin numbers 1..8 exactly once each"
)
_EXPECTED_DIO5508_NAMES = {
    "1": "TEMP", "2": "PROG", "3": "GND", "4": "VCC",
    "5": "BAT", "6": "DONE", "7": "CHRGb", "8": "CE",
}
for _num, _name, _etype in _ALL_DIO5508_PINS:
    assert _name == _EXPECTED_DIO5508_NAMES[_num], (
        f"DIO5508 pin {_num}: got {_name!r}, datasheet Pin Descriptions table says "
        f"{_EXPECTED_DIO5508_NAMES[_num]!r}"
    )

SYM_DIO5508 = build_ic_symbol(
    "DIO5508",
    "U",
    "DIO5508",
    "1A single-cell Li-Ion linear battery charger, EP-SOIC8/EP-MSOP8. CE (pin 8) is "
    "ACTIVE-HIGH: high input = normal operating mode, low = disable mode (DIOO DIO5508 "
    "Rev 1.6, Pin Descriptions, pin 8). Charge current I_BAT[mA] = 1000 / R_PROG[kOhm]. "
    "CHRGb (pin 7) and DONE (pin 6) are open-drain, active-low status outputs.",
    "li-ion battery charger chip enable active-high DIO5508",
    "https://www.dioo.com/uploads/product/20200901/e86d8b7d37c1863ec2c11b0cd733c3a4.pdf",
    "Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.29x3mm",
    DIO5508_LEFT, DIO5508_RIGHT,
)


def self_check() -> None:
    """Round-trip the symbol through kicad_sch.py's OWN parser (the same one sch.place()
    uses) before writing anything to disk -- same discipline as
    ../wl-sync/hardware/gen/gen_wl_sync_lib.py's self_check()."""
    assert SYM_ADXL354.startswith('\t(symbol "ADXL354"'), "ADXL354: malformed header"
    pins = unit_pins(SYM_ADXL354, "ADXL354", 1)
    assert len(pins) == 14, f"ADXL354: unit_pins() found {len(pins)} pins, expected 14"
    numbers = sorted(pins, key=int)
    assert numbers == [str(i) for i in range(1, 15)], (
        f"ADXL354: pin numbers {numbers} are not a contiguous 1..14 run"
    )
    for num, expected_name in _EXPECTED_NAMES.items():
        assert pins[num].name == expected_name, (
            f"ADXL354 pin {num}: round-tripped name {pins[num].name!r} != "
            f"{expected_name!r}"
        )

    assert SYM_LM2660.startswith('\t(symbol "LM2660"'), "LM2660: malformed header"
    lm2660_pins = unit_pins(SYM_LM2660, "LM2660", 1)
    assert len(lm2660_pins) == 8, f"LM2660: unit_pins() found {len(lm2660_pins)} pins, expected 8"
    assert sorted(lm2660_pins, key=int) == [str(i) for i in range(1, 9)], (
        f"LM2660: pin numbers {sorted(lm2660_pins, key=int)} are not a contiguous 1..8 run"
    )
    for num, expected_name in _EXPECTED_LM2660_NAMES.items():
        assert lm2660_pins[num].name == expected_name, (
            f"LM2660 pin {num}: round-tripped name {lm2660_pins[num].name!r} != "
            f"{expected_name!r}"
        )

    assert SYM_DIO5508.startswith('\t(symbol "DIO5508"'), "DIO5508: malformed header"
    dio5508_pins = unit_pins(SYM_DIO5508, "DIO5508", 1)
    assert len(dio5508_pins) == 8, f"DIO5508: unit_pins() found {len(dio5508_pins)} pins, expected 8"
    assert sorted(dio5508_pins, key=int) == [str(i) for i in range(1, 9)], (
        f"DIO5508: pin numbers {sorted(dio5508_pins, key=int)} are not a contiguous 1..8 run"
    )
    for num, expected_name in _EXPECTED_DIO5508_NAMES.items():
        assert dio5508_pins[num].name == expected_name, (
            f"DIO5508 pin {num}: round-tripped name {dio5508_pins[num].name!r} != "
            f"{expected_name!r}"
        )


def main() -> None:
    self_check()
    header = (
        "(kicad_symbol_lib\n"
        "\t(version 20251024)\n"
        '\t(generator "kicad_symbol_editor")\n'
        '\t(generator_version "10.0")\n'
    )
    text = f"{header}{SYM_ADXL354}\n{SYM_LM2660}\n{SYM_DIO5508}\n)\n"
    OUT.write_text(text)
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes), 3 symbols")
    print("  - ADXL354: 14 pins")
    print("  - LM2660: 8 pins (used as a positive voltage doubler)")
    print("  - DIO5508: 8 pins (CE active-high)")


if __name__ == "__main__":
    main()
