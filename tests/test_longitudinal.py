from datetime import UTC, datetime, timedelta

import pytest

from touchline_dynamics.research.longitudinal import fit_segmented, scan_change_points


def series():
    start = datetime(2026, 1, 1, tzinfo=UTC)
    times = [start + timedelta(weeks=i) for i in range(32)]
    intervention = times[16]
    y = [
        1 + 0.1 * (i - 16) - 2 * (i >= 16) - 0.2 * max(i - 16, 0)
        + 0.02 * ((i % 3) - 1)
        for i in range(32)
    ]
    return times, y, intervention


def test_recovers_synthetic_level_and_slope():
    times, y, intervention = series()
    fitted = fit_segmented(times, y, intervention)
    assert fitted["n_pre"] == fitted["n_post"] == 16
    assert fitted["coefficients"]["post"]["estimate"] == pytest.approx(-2, abs=0.03)
    assert fitted["coefficients"]["post_weeks"]["estimate"] == pytest.approx(-0.2, abs=0.01)
    assert fitted["four_week_difference_from_pretrend"]["estimate"] == pytest.approx(-2.8, abs=0.04)


def test_change_point_identifies_synthetic_break():
    times, y, intervention = series()
    result = scan_change_points(times, y)
    assert result["selected_break"] == intervention.isoformat()
    assert result["bic_improvement"] > 0


def test_no_break_for_linear_series():
    times, _, _ = series()
    result = scan_change_points(times, [1 + 0.1 * i for i in range(len(times))])
    assert result["selected_break"] is None


def test_insufficient_preperiod():
    times, y, _ = series()
    with pytest.raises(ValueError, match="Insufficient"):
        fit_segmented(times, y, times[2])


def test_rejects_collinear_covariate():
    times, y, intervention = series()
    with pytest.raises(ValueError, match="Rank-deficient"):
        fit_segmented(times, y, intervention, {"duplicate": [1.0] * len(times)})


def test_rejects_duplicate_timestamps():
    times, y, intervention = series()
    times[1] = times[0]
    with pytest.raises(ValueError, match="strictly increasing"):
        fit_segmented(times, y, intervention)
