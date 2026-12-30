from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from workflow import (completed_minutes, load_state, log_study, make_work,
                      save_state, schedule_work)
from quiz import validate_quiz

START = date(2027, 1, 1)


def topic(name="Python", confidence=2, minutes=45, days=14):
    return {"name": name, "confidence": confidence, "minutes": minutes,
            "exam": (START + timedelta(days=days)).isoformat()}


class WorkflowTests(unittest.TestCase):
    def test_deadlines_capacity_and_repetition(self):
        items = make_work([topic()], START)
        self.assertEqual(len(items), 4)
        self.assertEqual([i["stage"] for i in items], ["initial", "review_1", "review_2", "review_3"])
        blocks, missing = schedule_work(items, [], START, 30)
        self.assertFalse(missing)
        totals = {}
        for block in blocks:
            totals[block["date"]] = totals.get(block["date"], 0) + block["minutes"]
            self.assertLessEqual(block["minutes"], 25)
            self.assertLess(block["date"], topic()["exam"])
        self.assertTrue(all(v <= 30 for v in totals.values()))
        self.assertEqual(sum(totals.values()), sum(i["minutes"] for i in items))

    def test_capacity_conflict_is_reported(self):
        items = make_work([topic(days=1)], START)
        blocks, missing = schedule_work(items, [], START, 15)
        self.assertEqual(sum(b["minutes"] for b in blocks), 15)
        self.assertEqual(sum(missing.values()) + 15, sum(i["minutes"] for i in items))

    def test_logging_replans_remaining_and_rejects_overflow(self):
        items = make_work([topic()], START, spaced=False)
        state = {"items": items, "events": []}
        log_study(state, items[0]["id"], 20, START)
        blocks, _ = schedule_work(items, state["events"], START + timedelta(days=1), 30)
        self.assertEqual(sum(b["minutes"] for b in blocks), items[0]["minutes"] - 20)
        self.assertEqual(completed_minutes(state["events"])[items[0]["id"]], 20)
        with self.assertRaises(ValueError):
            log_study(state, items[0]["id"], 1000, START)

    def test_invalid_dates_and_local_roundtrip(self):
        with self.assertRaises(ValueError):
            make_work([topic(days=0)], START)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "local.json"
            self.assertEqual(load_state(path), {})
            save_state(path, {"name": "学习"})
            self.assertEqual(load_state(path), {"name": "学习"})

    def test_quiz_validation(self):
        valid = {"question": "Q?", "options": ["A", "B", "C", "D"],
                 "answer": 0, "explanation": "A"}
        validate_quiz([valid, valid, valid])
        with self.assertRaises(ValueError):
            validate_quiz([{**valid, "answer": 4}] * 3)


if __name__ == "__main__":
    unittest.main()
