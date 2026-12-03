"""Check the audited reconciliation and a hand-computed synthetic scenario."""

import pytest

from touchline_dynamics.research.football_economics import (
    AUDITED_YEARS,
    break_even_qualification_uplift,
)


def test_audited_results_reconcile():
    for year in AUDITED_YEARS:
        assert year.revenue == year.commercial + year.broadcasting + year.matchday
    assert [year.operating_before_disposals for year in AUDITED_YEARS] == [-67172, -24246]
    assert [year.operating_result for year in AUDITED_YEARS] == [-18430, 22635]


def test_break_even_uplift_and_feasibility():
    assert break_even_qualification_uplift(10, 40) == 0.25
    assert break_even_qualification_uplift(50, 40) == 1.25
    assert break_even_qualification_uplift(-10, 40) == -0.25
    with pytest.raises(ValueError, match="positive"):
        break_even_qualification_uplift(10, 0)
