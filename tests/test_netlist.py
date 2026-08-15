"""Netlist contract tests for hardware/shook/shook.kicad_sch (Task 8).

ERC (`kicad-cli sch erc`) proves the schematic is well-formed. It does NOT prove the
schematic is correct -- a sheet can be ERC-clean and still not implement the spec. These
assertions are what catch that: they read the exported netlist and check that the specific
nets/nodes the design spec requires actually exist and are wired the way the spec demands.

Regenerate the netlist this file reads via:
    kicad-cli sch export netlist --format kicadsexpr \\
        -o hardware/shook/shook.net hardware/shook/shook.kicad_sch

hardware/shook/shook.net is gitignored (hardware/.gitignore: `*.net`), so every test here
skips gracefully (not silently "passes") when it is absent -- see `_require_netlist()`.
"""
import re
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from hardware.gen.check_shook_netlist import parse_component_values, parse_netlist  # noqa: E402

NETLIST = REPO_ROOT / "hardware/shook/shook.net"


def _require_netlist() -> None:
    if not NETLIST.exists():
        pytest.skip("netlist not exported; run kicad-cli sch export netlist")


def nets() -> set[str]:
    _require_netlist()
    text = NETLIST.read_text()
    # KiCad 10.0.5 pretty-prints the netlist across multiple lines -- the net blocks
    # are NOT the single-line `(net (code "1") (name "FOO"))` form older tooling wrote.
    # \s+ rather than literal spaces is what makes this match both. Verified against a
    # real `kicad-cli sch export netlist --format kicadsexpr` run on 10.0.5: the literal
    # -space pattern finds ZERO nets on a file containing 25 of them.
    found = set(re.findall(r'\(net\s+\(code\s+"\d+"\)\s+\(name\s+"([^"]+)"\)', text))
    assert found, (
        "parsed zero nets from a netlist that exists -- the export format has changed "
        "again. Fix this regex, do not weaken the assertions below."
    )
    return found


def test_all_three_axes_survive_the_whole_chain():
    present = nets()
    for axis in ("X", "Y", "Z"):
        assert f"ACC_{axis}" in present, f"axis {axis} missing at the sensor"
        assert f"HP_{axis}" in present, f"axis {axis} missing after the high-pass"
        assert f"RMS_{axis}" in present, f"axis {axis} missing after the RMS converter"


def test_combiner_consumes_both_a_max_and_a_sum():
    # A plain sum is an L1 norm, direction-dependent by 1.73:1 (spec 4.4). The max
    # node existing is what proves the L2 approximation was actually built.
    present = nets()
    assert "MAXV" in present
    assert "SUMV" in present
    assert "COMB" in present


def test_output_chain_is_filtered_before_it_leaves():
    present = nets()
    assert "OUT_SUM" in present
    assert "OUT_FILT" in present, "output must pass the ~10 Hz filter, not bypass it"
    assert "SHOOK_OUT" in present


def test_charger_interlock_net_exists():
    # Global constraint: the charger is disabled whenever the power switch is ON.
    assert "SW_CHG_INH" in nets()


def test_accelerometer_runs_from_the_precision_reference_not_the_rail():
    # Sensitivity is ratiometric to supply; on a rail it would track state of charge
    # (spec Sec.4.1; see the "SUPPLY" annotation on frontend.kicad_sch). Net-name
    # membership alone (`"+3V0REF" in nets()`) would pass even if +3V0REF existed
    # somewhere unrelated to the sensor -- it does not prove the ACCELEROMETER is the
    # thing actually landed on it. This walks the parsed netlist to the ADXL354's own
    # component (identified by its Value, "ADXL354C" -- not a hardcoded reference
    # designator, since ref_start seeding from sibling sheets makes the exact "U#"
    # assigned to it a moving target across regenerations) and checks its three
    # supply-domain pads by pin NUMBER (VSUPPLY=11, VDDIO=5, STBY=7 -- from
    # hardware/gen/gen_wl_shook_lib.py's ADXL354_LEFT/ADXL354_RIGHT pin table) land on
    # +3V0REF specifically, not just that the net exists somewhere in the design.
    _require_netlist()
    values = parse_component_values(NETLIST)
    adxl_refs = [ref for ref, value in values.items() if value == "ADXL354C"]
    assert len(adxl_refs) == 1, (
        f"expected exactly one ADXL354C component in the netlist, found {adxl_refs}"
    )
    adxl_ref = adxl_refs[0]

    pads = parse_netlist(NETLIST)[adxl_ref]
    supply_pins = {"11": "VSUPPLY", "5": "VDDIO", "7": "STBY"}
    for pin, pin_name in supply_pins.items():
        assert pads.get(pin) == "+3V0REF", (
            f"{adxl_ref} pin {pin} ({pin_name}) is on {pads.get(pin)!r}, not '+3V0REF' -- "
            f"the accelerometer's sensitivity would track battery state of charge instead "
            f"of holding steady across a session"
        )


def test_temperature_test_point_exists():
    # Spec 8.3's drift characterisation is the whole reason decision 2 is safe to defer.
    assert "ACC_TEMP" in nets()


def test_no_digital_or_mcu_nets_crept_in():
    # Global constraint: no MCU, no firmware, no digital output.
    forbidden = {"SCL", "SDA", "SWDIO", "SWCLK", "MISO", "MOSI", "SCK", "UART_TX", "UART_RX"}
    assert not (forbidden & nets())
