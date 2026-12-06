"""The NP-F power budget (spec 2026-12-06 §4.2, §4.3, §5, §6), checked as numbers.

Every figure these tests exercise is derived in `hardware/gen/npf_budget.py` from a cited
datasheet value or from the repository's own existing budget -- nothing here is measured.
"""
from hardware.gen import npf_budget as B


def test_gauge_thresholds_are_twice_todays_per_cell_thresholds():
    per_cell_today = [3.0 * 100 / (100 + r) / (100 / 401) for r in (243, 226, 210)]
    for got, cell in zip(B.gauge_thresholds_v(), per_cell_today):
        assert abs(got - 2 * cell) / (2 * cell) < 0.01


def test_v_min_ldo_is_built_on_the_existing_headroom_budget():
    assert 5.72 <= B.v_min_ldo() <= 5.85


def test_design_load_is_at_least_the_specs_ten_milliamps():
    assert B.design_load_a() >= 0.010


def test_bank_holds_fifteen_seconds_from_the_swap_cue_at_end_of_life():
    assert B.bank_c_end_of_life_f() >= B.required_bank_c_f()


def test_off_state_drain_is_within_twenty_microamps():
    assert B.off_drain_ua() <= 20.0


def test_marker_level_is_an_eighth_of_a_volt():
    assert abs(B.mark_v() - 0.125) <= 0.005   # divider alone; ±25 mV is the BNC budget


def test_pack_present_thresholds_have_hysteresis_and_clear_a_low_pack():
    assert B.PACK_PRESENT_FALL_V < B.PACK_PRESENT_RISE_V <= 5.5
    assert B.PACK_PRESENT_FALL_V >= 4.0


def test_hold_time_stays_inside_its_window_at_every_corner():
    assert B.t_hold_s("min") >= 1.5 and B.t_hold_s("max") <= 3.0
    assert abs(B.t_hold_s("nom") - 2.0) <= 0.2


def test_every_new_ic_is_certified_non_switching():
    ics = {"ideal_diode", "marker_comparator", "marker_switch", "rail_fail_comparator"}
    for role in ics & B.PARTS.keys():
        assert B.PARTS[role].mpn in B.NON_SWITCHING


def test_every_part_carries_a_datasheet_citation():
    for p in B.PARTS.values():
        assert p.mpn and p.manufacturer and p.datasheet


def test_hold_window_holds_for_a_deliberate_swap_of_one_second_or_more():
    for absence in (1.0, 15.0):
        assert B.t_hold_s("min", absence_s=absence) >= 1.5
        assert B.t_hold_s("max", absence_s=absence) <= 3.0


def test_hold_after_a_short_knock_out_is_still_at_least_a_second():
    assert B.t_hold_s("min", absence_s=0.1) >= 1.0


def test_the_knock_out_hold_is_at_least_a_second_from_seventy_milliseconds_up():
    """Ruling (2026-12-06, plan Task 1): a knock-out shorter than a deliberate swap may hold
    less than 1.5 s but at least 1.0 s. Detection-edge exception: an absence that only just
    outlasts the PACK_F fall (~60 ms) leaves HOLD barely set, so its worst-case hold runs from
    0 s at the edge. The edge is computed, not assumed: it must lie between the detection
    delay and 70 ms, and from 70 ms to a full 15 s swap the worst case holds >= 1.0 s (and in
    fact >= 1.5 s)."""
    edge = B.knockout_hold_edge_s(1.0)
    assert B.pack_f_fall_time_s() < edge < 0.070
    assert B.t_hold_s("min", absence_s=edge - 1e-4) < 1.0 <= B.t_hold_s("min", absence_s=edge)
    assert B.knockout_hold_edge_s(1.5) < 0.070
    absences = [ms / 1000 for ms in range(70, 1000, 5)] + [1.0, 2.0, 5.0, 10.0, 15.0]
    for a in absences:
        assert B.t_hold_s("min", absence_s=a) >= 1.5


def test_the_worst_case_swap_cue_still_gets_fifteen_seconds_at_the_datasheet_load():
    """GAUGE1's cue at its worst-case low (1 % dividers, REF3030 0.2 % + 50 ppm/C over 0-70 C,
    LM339 VIO and input currents over 0-70 C) is well below the nominal 6.98 V. At the 10 mA
    floor that leaves an end-of-life bank short of 15 s; at the datasheet-maximum load (sum of
    LOAD_MA) it does not. So 15 s at end of life rests on the 10 mA floor being pessimistic."""
    worst = B.gauge1_cue_min_v("0-70C")
    assert worst < B.gauge1_cue_min_v("0-70C", bias=False) < B.v_start()
    assert B.gauge1_cue_min_v("25C") > worst
    i_ds = sum(B.LOAD_MA.values()) * 1e-3
    assert B.holdover_eol_s(worst, i_ds) >= B.T_HOLD_SWAP_S
    assert B.holdover_eol_s(B.v_start(), B.design_load_a()) >= B.T_HOLD_SWAP_S


def test_nominal_hold_after_a_fifteen_second_swap_is_two_seconds():
    assert abs(B.t_hold_s("nom", absence_s=15.0) - 2.0) <= 0.2


def test_the_gnd_clamp_keeps_ltc4412_gate_inside_its_absolute_maximum():
    """SW1 OFF: GATE sits at PACK_ID and the controller's GND is clamped one Schottky drop
    above it, so GATE - GND >= -VF. 4412hvfs: GATE -0.3 V min, referenced to GND. At 25 C
    (the datasheet tabulates no cold VF maximum)."""
    assert B.gnd_clamp_current_max_a() >= B.V_PACK_MAX / B.PACK_BLEED_R
    assert -B.gnd_clamp_vf_max_v() > B.LTC4412_GATE_MIN_V


def test_the_rail_failure_trip_sits_between_the_regulation_floor_and_the_swap_cue():
    """Task 5 ruling C1. Worst-case low trip above the VBAT at which +5V5 leaves regulation
    (so SHOOK_OUT reads dead before the rail goes out of spec); worst-case high trip below
    v_min_ldo() (so a 15 s swap on an end-of-life bank never trips it)."""
    assert B.rail_fail_trip_v("min") > B.rail_fail_trip_floor_v()
    assert B.rail_fail_trip_v("max") < B.v_min_ldo()
    assert B.rail_fail_trip_v("min") < B.rail_fail_trip_v("nom") < B.rail_fail_trip_v("max")
    assert "TLV7041DBVR" in B.NON_SWITCHING


def test_the_rail_failure_divider_does_not_draw_from_the_pack_while_off():
    """It hangs on VBAT, downstream of SW1: it is a load while ON, never OFF drain."""
    assert "rail_fail_comparator" not in B.OFF_DRAIN_UA
    assert B.design_load_a() >= 10e-3


def test_the_gnd_sw_snubber_discharge_stays_inside_the_bss138_rating():
    """Task 5 ruling C4: the BSS138 dumps the snubber cap when SW1 closes."""
    assert B.gnd_sw_snub_peak_a() <= B.BSS138_ID_MAX_A
