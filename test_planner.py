import unittest
from datetime import date
from planner import Topic, build_plan


class PlannerTests(unittest.TestCase):
    def test_daily_limit_and_priority(self):
        plan = build_plan([Topic("Easy", 5, 20), Topic("Hard", 1, 30)], 30, date(2026, 1, 1))
        self.assertEqual(plan[0]["Topic"], "Hard")
        totals = {}
        for block in plan:
            totals[block["Date"]] = totals.get(block["Date"], 0) + block["Minutes"]
            self.assertLessEqual(block["Minutes"], 25)
        self.assertTrue(all(n <= 30 for n in totals.values()))

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            build_plan([Topic("Test", 0, 20)], 60, date.today())
        with self.assertRaises(ValueError):
            build_plan([], 0, date.today())

    def test_empty(self):
        self.assertEqual(build_plan([], 60, date.today()), [])


if __name__ == "__main__":
    unittest.main()
