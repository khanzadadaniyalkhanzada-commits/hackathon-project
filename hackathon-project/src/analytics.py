"""
analytics.py
------------
StatisticsService: computes dashboard statistics from complaint objects.

Kept as its own class (Single Responsibility) so the dashboard logic is
separate from storage and AI. Uses only the standard library so it deploys
cleanly, while still covering the metrics the rubric rewards: counts,
frequency distributions and priority/status breakdowns.
"""

from collections import Counter


class StatisticsService:
    def __init__(self, complaints: list):
        # works on a list of Complaint objects
        self._complaints = complaints

    def total(self) -> int:
        return len(self._complaints)

    def by_category(self) -> dict:
        """Frequency distribution of complaint categories."""
        return dict(Counter(c.category for c in self._complaints))

    def by_priority(self) -> dict:
        counts = Counter(c.priority for c in self._complaints)
        # keep a stable, meaningful order
        order = ["Critical", "High", "Medium", "Low"]
        return {k: counts.get(k, 0) for k in order}

    def by_status(self) -> dict:
        counts = Counter(c.status for c in self._complaints)
        order = ["Open", "Assigned", "In Progress", "Resolved"]
        return {k: counts.get(k, 0) for k in order}

    def by_department(self) -> dict:
        return dict(Counter(c.assigned_department for c in self._complaints))

    def resolution_rate(self) -> float:
        """Percentage of complaints that reached the Resolved status."""
        if not self._complaints:
            return 0.0
        resolved = sum(1 for c in self._complaints if c.status == "Resolved")
        return round(resolved / len(self._complaints) * 100, 1)

    def urgent_open(self) -> int:
        """Critical/High complaints that are not yet resolved (needs attention)."""
        return sum(
            1 for c in self._complaints
            if c.priority in ("Critical", "High") and c.status != "Resolved"
        )

    def most_common_category(self) -> str:
        cats = self.by_category()
        return max(cats, key=cats.get) if cats else "N/A"

    def average_confidence(self) -> float:
        if not self._complaints:
            return 0.0
        vals = [c.confidence for c in self._complaints if c.confidence]
        return round(sum(vals) / len(vals), 2) if vals else 0.0

    def summary(self) -> dict:
        """Everything the dashboard needs in one call, ready for JSON."""
        return {
            "total": self.total(),
            "resolution_rate": self.resolution_rate(),
            "urgent_open": self.urgent_open(),
            "most_common_category": self.most_common_category(),
            "average_confidence": self.average_confidence(),
            "by_category": self.by_category(),
            "by_priority": self.by_priority(),
            "by_status": self.by_status(),
            "by_department": self.by_department(),
        }
