"""Audited financial anchors and incremental qualification scenarios."""

from dataclasses import dataclass
from math import isfinite

# Consolidated annual figures, in nominal GBP thousands, from Item 5.A.
# Both rows were published retrospectively in this source for the Jan 2026 decision.
SOURCE = "https://www.sec.gov/Archives/edgar/data/1549107/000110465926110384/manu-20260630x20f.htm"


@dataclass(frozen=True)
class FinancialYear:
    """Selected audited statement of profit or loss figures in GBP thousands."""

    year: int
    revenue: int
    commercial: int
    broadcasting: int
    matchday: int
    operating_expenses: int
    intangible_disposal_profit: int
    net_finance_costs: int

    @property
    def operating_before_disposals(self) -> int:
        """Return operating result before intangible disposal profit."""
        return self.revenue - self.operating_expenses

    @property
    def operating_result(self) -> int:
        """Return operating result after intangible disposal profit."""
        return self.operating_before_disposals + self.intangible_disposal_profit

    @property
    def commercial_share(self) -> float:
        """Return commercial revenue as a fraction of total revenue."""
        return self.commercial / self.revenue


AUDITED_YEARS = (
    FinancialYear(2025, 666514, 333274, 172977, 160263, 733686, 48742, 21234),
    FinancialYear(2026, 677649, 317329, 206765, 153555, 701895, 46881, 69620),
)


def break_even_qualification_uplift(
    incremental_switch_cost: float, net_value_if_qualified: float
) -> float:
    """Return the required probability change versus a specified comparator.

    Inputs use the same currency, horizon and present-value basis. Include
    incremental switch costs net of other benefits and use qualification
    value after incremental costs of playing in the competition. Apply the
    function independently for retention and delayed review. The threshold
    can be negative or exceed one, so report it without clipping and check
    feasibility against the comparator's qualification probability.
    """
    if not isfinite(incremental_switch_cost):
        raise ValueError("Incremental switch cost must be finite")
    if not isfinite(net_value_if_qualified) or net_value_if_qualified <= 0:
        raise ValueError("Net qualification value must be finite and positive")
    return incremental_switch_cost / net_value_if_qualified
