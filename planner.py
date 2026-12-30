from dataclasses import dataclass
from datetime import date, timedelta
from math import ceil


@dataclass(frozen=True)
class Topic:
    name: str
    confidence: int
    minutes: int


def build_plan(topics: list[Topic], daily_minutes: int, start: date) -> list[dict]:
    """Allocate study blocks to topics, prioritising low confidence."""
    if daily_minutes <= 0:
        raise ValueError("Daily minutes must be positive")
    if any(t.minutes <= 0 or not 1 <= t.confidence <= 5 or not t.name.strip() for t in topics):
        raise ValueError("Topics need a name, positive minutes and confidence from 1 to 5")
    remaining = [(t.name, max(1, ceil(t.minutes * (1 + (5 - t.confidence) / 5))))
                 for t in sorted(topics, key=lambda t: t.confidence)]
    plan = []
    day, available = 0, daily_minutes
    for name, minutes in remaining:
        while minutes:
            if available == 0:
                day += 1
                available = daily_minutes
            block = min(minutes, available, 25)
            plan.append({"Date": (start + timedelta(days=day)).isoformat(),
                         "Topic": name, "Minutes": block})
            minutes -= block
            available -= block
    return plan
