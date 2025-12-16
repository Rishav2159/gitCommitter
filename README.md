# gitCommitter

Backfills a git repo with backdated commits so the contribution graph looks active.

Skips most weekends, commits 1–4× on active days at human-ish hours, with varied messages.

```bash
cd your-repo
python3 git_filler.py --dry-run     # preview
python3 git_filler.py --days 365    # fill last year
python3 git_filler.py --days 90 --file activity.log  # real diffs, not empty commits
```
