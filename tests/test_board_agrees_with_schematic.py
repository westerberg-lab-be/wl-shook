"""The board and the schematic must name the same part at every designator.

This file exists because nothing else could see a disagreement. tests/test_bom.py
parses only .kicad_sch, so a .kicad_pcb carrying a stale Value or Footprint was
invisible to every gate -- which is how 67 value and 15 footprint disagreements
accumulated, and how spec Sec.5.3 came to enumerate 15 of them, values only.

Compares BOTH properties. Value alone is not enough: Phase 2 moved C4/C5 from
1206 to 1210 in the schematic while the board kept 1206, and a value-only diff
reconciles every value and still leaves a 1206 land pattern under a 1210 part.
"""
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from hardware.gen.board_schematic_diff import compare, Disagreement  # noqa: E402


def test_reports_a_value_disagreement():
    board = {"C4": ("47uF", "Capacitor_SMD:C_1206_3216Metric")}
    sch   = {"C4": ("100uF", "Capacitor_SMD:C_1206_3216Metric")}
    assert compare(board, sch) == [Disagreement("C4", "value", "47uF", "100uF")]


def test_reports_a_footprint_disagreement_even_when_the_value_matches():
    board = {"C4": ("47uF", "Capacitor_SMD:C_1206_3216Metric")}
    sch   = {"C4": ("47uF", "Capacitor_SMD:C_1210_3225Metric")}
    assert compare(board, sch) == [
        Disagreement("C4", "footprint",
                     "Capacitor_SMD:C_1206_3216Metric",
                     "Capacitor_SMD:C_1210_3225Metric")
    ]


def test_reports_both_when_both_differ():
    board = {"D1": ("1N5817", "Diode_SMD:D_SOD-123")}
    sch   = {"D1": ("TVS 5.5V", "Diode_SMD:D_SMA")}
    assert len(compare(board, sch)) == 2


def test_silence_when_they_agree():
    same = {"R9": ("1.0", "Resistor_SMD:R_0603_1608Metric")}
    assert compare(same, same) == []


def test_a_designator_on_only_one_side_is_reported_not_skipped():
    """The failure mode this guards: a part in the netlist that never reached the
    board is exactly Task 1's defect, and a diff that quietly ignores one-sided
    designators would report the board clean while a component is missing."""
    board = {}
    sch   = {"TP2": ("SHIELD tie (foil liner)", "TestPoint:TestPoint_Pad_D2.5mm")}
    assert compare(board, sch) == [Disagreement("TP2", "missing-from-board", None,
                                                "SHIELD tie (foil liner)")]


def test_a_designator_on_only_the_board_is_reported_too():
    """The mirror of the missing-from-board case, and not hypothetical: a footprint
    the board still carries after the netlist dropped it is an orphan, and Task 9
    asserts on this helper's output against the real board. An untested branch here
    would let Task 9 report a board clean while it carries a stale part."""
    board = {"L9": ("100uH", "Inductor_SMD:L_Bourns_SRN6045TA")}
    sch   = {}
    assert compare(board, sch) == [
        Disagreement("L9", "missing-from-schematic", "100uH", None)
    ]
