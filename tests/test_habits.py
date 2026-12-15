import io
import os
import sys
import tempfile
import unittest
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from habits import HabitStore, main  # noqa: E402

TODAY = date(2026, 12, 15)


class HabitStoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "habits.json")
        self.store = HabitStore(self.path)
        self.store.add("Read", today=TODAY - timedelta(days=40))

    def tearDown(self):
        self.tmp.cleanup()

    def check_days_ago(self, *offsets):
        for offset in offsets:
            self.store.check("Read", TODAY - timedelta(days=offset))

    def test_add_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            self.store.add("Read")

    def test_add_empty_rejected(self):
        with self.assertRaises(ValueError):
            self.store.add("   ")

    def test_check_is_idempotent(self):
        self.assertTrue(self.store.check("Read", TODAY))
        self.assertFalse(self.store.check("Read", TODAY))
        self.assertEqual(self.store.stats("Read", TODAY)["total_done"], 1)

    def test_uncheck(self):
        self.store.check("Read", TODAY)
        self.assertTrue(self.store.uncheck("Read", TODAY))
        self.assertFalse(self.store.uncheck("Read", TODAY))

    def test_unknown_habit_rejected(self):
        with self.assertRaises(ValueError):
            self.store.check("Nope", TODAY)

    def test_current_streak_including_today(self):
        self.check_days_ago(0, 1, 2, 4)
        self.assertEqual(self.store.current_streak("Read", TODAY), 3)

    def test_current_streak_today_pending(self):
        self.check_days_ago(1, 2, 3)
        self.assertEqual(self.store.current_streak("Read", TODAY), 3)

    def test_current_streak_broken(self):
        self.check_days_ago(2, 3)
        self.assertEqual(self.store.current_streak("Read", TODAY), 0)

    def test_longest_streak(self):
        self.check_days_ago(0, 10, 11, 12, 13, 20, 21)
        self.assertEqual(self.store.longest_streak("Read"), 4)

    def test_completion_rate(self):
        self.check_days_ago(0, 1, 3, 6, 20)
        self.assertEqual(self.store.completion_rate("Read", 7, TODAY), 57.1)
        self.assertEqual(self.store.completion_rate("Read", 30, TODAY), 16.7)

    def test_persistence_roundtrip(self):
        self.check_days_ago(0, 1)
        self.store.save()
        reloaded = HabitStore(self.path)
        self.assertEqual(reloaded.current_streak("Read", TODAY), 2)

    def test_delete(self):
        self.store.delete("Read")
        self.assertNotIn("Read", self.store.habits)
        with self.assertRaises(ValueError):
            self.store.delete("Read")

    def test_export_csv(self):
        self.check_days_ago(1, 0)
        out = io.StringIO()
        self.store.export_csv(out)
        lines = out.getvalue().strip().splitlines()
        self.assertEqual(lines[0], "habit,date")
        self.assertEqual(lines[1], "Read,2026-12-14")
        self.assertEqual(lines[2], "Read,2026-12-15")

    def test_cli_flow(self):
        path = os.path.join(self.tmp.name, "cli.json")
        self.assertEqual(main(["--file", path, "add", "Walk"]), 0)
        self.assertEqual(main(["--file", path, "check", "Walk"]), 0)
        self.assertEqual(main(["--file", path, "list"]), 0)
        self.assertEqual(main(["--file", path, "stats", "Walk"]), 0)
        self.assertEqual(main(["--file", path, "check", "Missing"]), 1)
        self.assertEqual(
            main(["--file", path, "check", "Walk", "--date", "15-12-2026"]), 1)


if __name__ == "__main__":
    unittest.main()
