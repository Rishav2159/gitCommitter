#!/usr/bin/env python3
"""Backfill a believable-looking commit history (empty commits by default)."""
import argparse
import os
import random
import subprocess
import sys
from datetime import datetime, timedelta

MESSAGES = [
    "chore: save progress", "wip: checkpoint", "docs: update notes",
    "refactor: tidy up", "fix: small correction", "feat: add initial draft",
    "chore: cleanup", "docs: add examples", "refactor: simplify logic",
    "fix: handle edge case", "feat: add helper", "chore: update config",
    "docs: fix typo", "refactor: rename for clarity", "test: add checks",
    "chore: reorganize files", "feat: improve output", "fix: minor bug",
    "docs: expand readme section", "chore: bump version notes",
    "refactor: extract function", "fix: formatting", "wip: experiment",
    "feat: wire up basic flow", "chore: save snapshot",
]


def run_git(args, env=None, check=True):
    return subprocess.run(["git", *args], env=env, capture_output=True,
                          text=True, check=check)


def parse_date(s):
    return datetime.strptime(s, "%Y-%m-%d").date()


def plan(rng, start, end, max_per_day, now):
    """Yield (datetime, message) in chronological order, mimicking human habits."""
    tz = now.tzinfo
    last_msg = None
    for offset in range((end - start).days + 1):
        day = start + timedelta(days=offset)
        weekend = day.weekday() >= 5
        if rng.random() < (0.60 if weekend else 0.20):  # skip most weekends, some weekdays
            continue
        n = rng.choices([1, 2, 3, 4], weights=[3, 3, 2, 1])[0]
        n = min(n, max_per_day)
        if rng.random() < 0.05:  # occasional burst day
            n = min(n + 2, max_per_day + 2)
        times = sorted(
            datetime(day.year, day.month, day.day,
                     rng.choices([rng.randint(7, 8), rng.randint(9, 18), rng.randint(19, 23)],
                                 weights=[1, 7, 2])[0],
                     rng.randint(0, 59), rng.randint(0, 59), tzinfo=tz)
            for _ in range(n))
        for when in times:
            if when > now:  # never future-date today's commits
                continue
            msg = rng.choice(MESSAGES)
            while msg == last_msg:
                msg = rng.choice(MESSAGES)
            last_msg = msg
            yield when, msg


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--days", type=int, default=365, help="days back from --end (default 365)")
    p.add_argument("--start", type=parse_date, help="first day, YYYY-MM-DD (overrides --days)")
    p.add_argument("--end", type=parse_date, help="last day, YYYY-MM-DD (default today)")
    p.add_argument("--max-per-day", type=int, default=6)
    p.add_argument("--seed", type=int, help="reproducible random seed")
    p.add_argument("--file", help="append to this file and commit it instead of empty commits")
    p.add_argument("--dry-run", action="store_true", help="print plan, commit nothing")
    args = p.parse_args()

    if args.days < 1 or args.max_per_day < 1:
        p.error("--days and --max-per-day must be >= 1")

    if run_git(["rev-parse", "--is-inside-work-tree"], check=False).stdout.strip() != "true":
        print("error: not inside a git repository", file=sys.stderr)
        return 1
    for key in ("user.name", "user.email"):
        if not run_git(["config", key], check=False).stdout.strip():
            print(f"error: git {key} is not set", file=sys.stderr)
            return 1

    rng = random.Random(args.seed)
    now = datetime.now().astimezone()
    end = args.end or now.date()
    start = args.start or end - timedelta(days=args.days - 1)
    if start > end:
        p.error("--start must be <= --end")
    entries = sorted(plan(rng, start, end, args.max_per_day, now))
    print(f"{len(entries)} commits from {start} to {end}"
          f"{' (dry run)' if args.dry_run else ''}")
    if args.dry_run:
        for when, msg in entries[:10]:
            print(f"  {when:%Y-%m-%d %H:%M}  {msg}")
        if len(entries) > 10:
            print(f"  ... and {len(entries) - 10} more")
        return 0

    for when, msg in entries:
        env = {**os.environ,
               "GIT_AUTHOR_DATE": when.isoformat(),
               "GIT_COMMITTER_DATE": when.isoformat()}
        if args.file:
            with open(args.file, "a") as f:
                f.write(f"{when:%Y-%m-%d %H:%M}  {msg}\n")
            run_git(["add", "--", args.file])
        run_git(["commit", "--allow-empty", "-m", msg]
                if not args.file else ["commit", "-m", msg], env=env)
    print("done. push with: git push")
    return 0


if __name__ == "__main__":
    sys.exit(main())
