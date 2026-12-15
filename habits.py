#!/usr/bin/env python3
"""habit-tracker: track daily habits, streaks and completion stats offline.

Standard library only. Data lives in a local JSON file (default
~/.habit-tracker.json, override with --file or HABIT_TRACKER_FILE).
"""
import argparse
import csv
import json
import os
import sys
from datetime import date, timedelta

DEFAULT_FILE = os.environ.get(
    "HABIT_TRACKER_FILE", os.path.expanduser("~/.habit-tracker.json"))


def parse_date(text):
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise ValueError(f"invalid date '{text}', use YYYY-MM-DD")


class HabitStore:
    """Habits stored as {name: {"created": iso, "done": [iso, ...]}}."""

    def __init__(self, path=DEFAULT_FILE):
        self.path = path
        self.habits = {}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
            if not isinstance(data, dict):
                raise ValueError(f"{path} does not contain a habit store")
            self.habits = data

    def save(self):
        directory = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(directory, exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(self.habits, fh, indent=2, sort_keys=True)
        os.replace(tmp, self.path)

    def add(self, name, today=None):
        name = name.strip()
        if not name:
            raise ValueError("habit name must not be empty")
        if name in self.habits:
            raise ValueError(f"habit '{name}' already exists")
        self.habits[name] = {
            "created": (today or date.today()).isoformat(), "done": []}
        return name

    def delete(self, name):
        if name not in self.habits:
            raise ValueError(f"no habit named '{name}'")
        del self.habits[name]

    def _habit(self, name):
        if name not in self.habits:
            raise ValueError(f"no habit named '{name}'")
        return self.habits[name]

    def check(self, name, day=None):
        habit = self._habit(name)
        day = day or date.today()
        iso = day.isoformat()
        if iso in habit["done"]:
            return False
        habit["done"].append(iso)
        habit["done"].sort()
        return True

    def uncheck(self, name, day=None):
        habit = self._habit(name)
        iso = (day or date.today()).isoformat()
        if iso not in habit["done"]:
            return False
        habit["done"].remove(iso)
        return True

    def done_dates(self, name):
        return {date.fromisoformat(d) for d in self._habit(name)["done"]}

    def current_streak(self, name, today=None):
        """Consecutive days ending today (or yesterday, if today pending)."""
        done = self.done_dates(name)
        today = today or date.today()
        cursor = today if today in done else today - timedelta(days=1)
        streak = 0
        while cursor in done:
            streak += 1
            cursor -= timedelta(days=1)
        return streak

    def longest_streak(self, name):
        days = sorted(self.done_dates(name))
        best = run = 0
        previous = None
        for day in days:
            run = run + 1 if previous and day - previous == timedelta(days=1) else 1
            best = max(best, run)
            previous = day
        return best

    def completion_rate(self, name, days, today=None):
        """Percentage of the last `days` days (including today) done."""
        if days <= 0:
            raise ValueError("days must be positive")
        today = today or date.today()
        done = self.done_dates(name)
        hits = sum(1 for i in range(days)
                   if today - timedelta(days=i) in done)
        return round(100.0 * hits / days, 1)

    def stats(self, name, today=None):
        habit = self._habit(name)
        return {
            "name": name,
            "created": habit["created"],
            "total_done": len(habit["done"]),
            "current_streak": self.current_streak(name, today),
            "longest_streak": self.longest_streak(name),
            "last_7_days_percent": self.completion_rate(name, 7, today),
            "last_30_days_percent": self.completion_rate(name, 30, today),
            "done_today": (today or date.today()).isoformat() in habit["done"],
        }

    def export_csv(self, out):
        writer = csv.writer(out)
        writer.writerow(["habit", "date"])
        for name in sorted(self.habits):
            for iso in self.habits[name]["done"]:
                writer.writerow([name, iso])


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="habit-tracker",
        description="Track daily habits, streaks and completion stats offline.")
    parser.add_argument("--file", default=DEFAULT_FILE,
                        help="JSON data file (default: %(default)s)")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("add", help="add a new habit")
    p.add_argument("name")
    sub.add_parser("list", help="list habits with today's status and streak")
    for cmd, helptext in [("check", "mark a habit done"),
                          ("uncheck", "remove a done mark")]:
        p = sub.add_parser(cmd, help=helptext)
        p.add_argument("name")
        p.add_argument("--date", help="YYYY-MM-DD (default: today)")
    p = sub.add_parser("delete", help="delete a habit and its history")
    p.add_argument("name")
    p = sub.add_parser("stats", help="streaks and completion rates")
    p.add_argument("name", nargs="?", help="omit for all habits")
    p = sub.add_parser("export", help="export history as CSV")
    p.add_argument("--output", help="write to this file instead of stdout")

    args = parser.parse_args(argv)
    try:
        store = HabitStore(args.file)
        if args.command == "add":
            store.add(args.name)
            store.save()
            print(f"Added habit '{args.name.strip()}'.")
        elif args.command == "list":
            if not store.habits:
                print("No habits yet. Add one: habit-tracker add \"Read 20 minutes\"")
            for name in sorted(store.habits):
                s = store.stats(name)
                mark = "x" if s["done_today"] else " "
                print(f"[{mark}] {name}  streak {s['current_streak']}d  "
                      f"best {s['longest_streak']}d  total {s['total_done']}")
        elif args.command in ("check", "uncheck"):
            day = parse_date(args.date) if args.date else None
            changed = (store.check if args.command == "check"
                       else store.uncheck)(args.name, day)
            store.save()
            when = (day or date.today()).isoformat()
            if changed:
                verb = "Done" if args.command == "check" else "Unchecked"
                print(f"{verb}: {args.name} on {when} "
                      f"(streak {store.current_streak(args.name)}d)")
            else:
                print(f"No change: {args.name} on {when} already "
                      f"{'done' if args.command == 'check' else 'not done'}.")
        elif args.command == "delete":
            store.delete(args.name)
            store.save()
            print(f"Deleted habit '{args.name}'.")
        elif args.command == "stats":
            names = [args.name] if args.name else sorted(store.habits)
            if not names:
                print("No habits yet.")
            for name in names:
                s = store.stats(name)
                print(f"{name}: streak {s['current_streak']}d "
                      f"(best {s['longest_streak']}d), total {s['total_done']}, "
                      f"last 7d {s['last_7_days_percent']}%, "
                      f"last 30d {s['last_30_days_percent']}%, "
                      f"since {s['created']}")
        elif args.command == "export":
            if args.output:
                with open(args.output, "w", newline="", encoding="utf-8") as fh:
                    store.export_csv(fh)
                print(f"Wrote {args.output}")
            else:
                store.export_csv(sys.stdout)
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
