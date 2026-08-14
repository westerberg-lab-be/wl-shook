import math

import pytest

from wl_shook.convert import (
    ISOTROPY_UNCERTAINTY,
    Calibration,
    device_live,
    saturated,
    volts_to_g,
)


def test_pedestal_reads_zero_g():
    assert volts_to_g(0.250) == pytest.approx(0.0)


def test_full_scale_reads_full_scale_g():
    assert volts_to_g(5.000) == pytest.approx(1.0)


def test_midpoint_is_linear():
    assert volts_to_g(2.625) == pytest.approx(0.5)


def test_spin_calibration_point_under_reads_by_the_combiner_band():
    # Spinning about a body axis puts the per-axis RMS vector on the combiner's
    # two-axis corner, which spec 4.4 places at 0.929 -- the BOTTOM of the +/-7.4%
    # band. So a true 1.000 g vector RMS reads 4.663 V, and inverting that with the
    # nominal (isotropic) constant recovers 0.929 g, not 1.000 g. Expected, not a bug.
    assert volts_to_g(4.663) == pytest.approx(0.929, abs=1e-3)


def test_quarter_g_range_scales():
    cal = Calibration(full_scale_g=0.25)
    assert volts_to_g(5.000, cal) == pytest.approx(0.25)
    assert volts_to_g(0.250, cal) == pytest.approx(0.0)


def test_below_pedestal_is_not_a_measurement():
    # 0 V means the device was off, unplugged, flat or broken (spec 9).
    assert math.isnan(volts_to_g(0.0))
    assert math.isnan(volts_to_g(0.10))


def test_device_live_discriminates_pedestal_from_zero():
    assert device_live(0.250) is True
    assert device_live(1.000) is True
    assert device_live(0.0) is False


def test_device_live_margin_tolerates_noise_below_the_pedestal():
    # A live device sitting exactly at the pedestal will dither below it.
    assert device_live(0.235) is True
    assert device_live(0.150) is False


def test_saturated_flags_full_scale():
    assert saturated(5.000) is True
    assert saturated(4.999) is False


def test_sequences_map_elementwise():
    out = volts_to_g([0.250, 2.625, 5.000])
    assert out == pytest.approx([0.0, 0.5, 1.0])


def test_isotropy_uncertainty_is_published():
    assert ISOTROPY_UNCERTAINTY == pytest.approx(0.074)
