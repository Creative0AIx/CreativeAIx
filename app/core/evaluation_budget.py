"""Shared V2 test ceiling, separate from normal application usage."""
from pathlib import Path

from core.budget_journal import BudgetJournal, Quota


class EvaluationBudget(BudgetJournal):
    """Reserve against both ceilings before dispatch. A crash retains both estimates."""

    def __init__(self, path, run_id, root_limit, child_limit, *, directory=None):
        super().__init__(path, run_id, root_limit, child_limit)
        root = directory if directory is not None else Path.home() / ".creative-aix" / "evaluations"
        cap = Quota(0, 10000, 100_000_000, 10_000_000)
        self.campaign = BudgetJournal(root / "v2.sqlite3", "creative-aix-v2", cap, cap)

    def reserve(self, scope, charge):
        # No dispatch if either write fails. Never refund an uncertain reservation.
        local_id = super().reserve(scope, charge)
        campaign_id = self.campaign.reserve(scope, charge)
        return local_id, campaign_id

    def settle(self, identifier, *, tokens, cost_usd):
        local_id, campaign_id = identifier
        self.campaign.settle(campaign_id, tokens=tokens, cost_usd=cost_usd)
        super().settle(local_id, tokens=tokens, cost_usd=cost_usd)
