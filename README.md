# habit-tracker — Daily Habit Tracker with Streaks (Python CLI)

A simple offline **habit tracker** for the command line: add daily habits,
check them off, and see your **current streak, longest streak, and
completion rate** for the last 7 and 30 days. No account, no internet, no
dependencies — just Python 3.10+ standard library. Your data stays in one
local JSON file you own.

Perfect for students, freelancers and anyone building a routine — reading,
exercise, coding practice, language learning, prayer, journaling — who
wants a fast, private, distraction-free habit tracker instead of another
app subscription.

## Features

- Add, list and delete habits
- Check off today, or backfill/undo any date (`--date YYYY-MM-DD`)
- Current streak (today still pending does not break it) and longest streak
- Completion percentage for the last 7 and 30 days, total check-ins
- CSV export of your full history for spreadsheets or backup
- Local JSON storage (`~/.habit-tracker.json`, override with `--file`)
- Zero dependencies, works offline on Windows, macOS and Linux

## Setup

Requires Python 3.10 or newer. Nothing to install:

```bash
git clone https://github.com/kabbo1020/habit-tracker.git
cd habit-tracker
python3 habits.py --help
```

## Usage

```bash
python3 habits.py add "Read 20 minutes"
python3 habits.py add "Morning walk"
python3 habits.py check "Read 20 minutes"            # done today
python3 habits.py check "Morning walk" --date 2026-12-14   # backfill
python3 habits.py uncheck "Morning walk"             # undo today
python3 habits.py list                               # status + streaks
python3 habits.py stats                              # all habits
python3 habits.py stats "Read 20 minutes"            # one habit
python3 habits.py export --output habits.csv         # CSV history
python3 habits.py delete "Morning walk"
```

Example output:

```text
[x] Read 20 minutes  streak 6d  best 12d  total 34
[ ] Morning walk     streak 3d  best 9d   total 21
```

Use a different data file (e.g. per project or synced folder):

```bash
python3 habits.py --file ~/Dropbox/habits.json list
```

## Tests

```bash
python3 -m unittest discover -s tests
```

14 tests cover streaks (including the today-pending case), completion
rates, persistence, CSV export and the CLI.

## Keywords

habit tracker, daily habit tracker, streak tracker, habit tracking app,
python habit tracker, command line habit tracker, cli productivity tool,
routine tracker, goal tracker, self improvement, offline habit tracker,
no account habit app, python cli, productivity

## License

MIT — see [LICENSE](LICENSE).
