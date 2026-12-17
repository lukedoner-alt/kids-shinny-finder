"""Rebuild data.json from the City of Toronto drop-in programs feed.

Keeps the rink list (names, addresses, map points, notes) from the current
data.json and replaces only the session times.

    python scripts/update_data.py          # rewrite data.json
    python scripts/update_data.py --check  # compare with data.json, write nothing
"""

import json
import sys
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

DATA = Path(__file__).resolve().parent.parent / "data.json"
PACKAGE = (
    "https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action/"
    "package_show?id=registered-programs-and-drop-in-courses-offering"
)

# Feed course title -> category code used by index.html (see CAT there).
CATEGORIES = {
    "Shinny: Child": "C",
    "Shinny: Child (Girls)": "CGi",
    "Shinny with Family": "F",
    "Shinny: Youth": "Y",
    "Shinny: Youth (Girls)": "YG",
    "Shinny: Child with Caregiver": "CG",
    "Shinny: Child with Caregiver (Unsupervised)": "CGU",
    "Shinny: Early Years with Caregiver": "EY",
    "Shinny": "O",
    "Shinny (Unsupervised)": "U",
}
# Titles we know about and leave out on purpose (adult-only).
IGNORED_WORDS = ("Adult", "Women", "Ball Hockey", "Pick Up Hockey")


def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "kids-shinny-finder"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def drop_in_rows():
    resources = fetch_json(PACKAGE)["result"]["resources"]
    url = next(r["url"] for r in resources if r["name"] == "Drop-in.json")
    return fetch_json(url)


def age(value, default):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def dow(d):
    """Day of week as JavaScript's getDay() numbers it (Sunday = 0)."""
    return (d.weekday() + 1) % 7


def covers_exactly(dates):
    """True if every date from first to last on these weekdays is in the set."""
    days = {dow(d) for d in dates}
    d, last = min(dates), max(dates)
    while d <= last:
        if dow(d) in days and d not in dates:
            return False
        d += timedelta(days=1)
    return True


def runs(dates):
    """Split dates into runs that can be written as weekdays + from/to."""
    out, cur = [], set()
    for d in sorted(dates):
        if cur and covers_exactly(cur | {d}):
            cur.add(d)
        else:
            if cur:
                out.append(cur)
            cur = {d}
    if cur:
        out.append(cur)
    return out


def build_sessions(rows, rink_ids, today):
    slots = defaultdict(set)
    groups = defaultdict(set)
    unknown = set()
    for row in rows:
        rink = row.get("Location ID")
        title = (row.get("Course Title") or "").strip()
        if rink not in rink_ids:
            continue
        cat = CATEGORIES.get(title)
        if cat is None:
            if ("Shinny" in title or "Hockey" in title) and not any(
                w in title for w in IGNORED_WORDS
            ):
                unknown.add(title)
            continue
        mn, mx = age(row["Age Min"], 0), age(row["Age Max"], 99)
        if mn >= 18:  # adults only, no use for kids
            continue
        start = f"{int(row['Start Hour']):02d}:{int(row['Start Minute']):02d}"
        end = f"{int(row['End Hour']):02d}:{int(row['End Min']):02d}"
        d = date.fromisoformat(row["First Date"])
        last = date.fromisoformat(row["Last Date"])
        while d <= last:
            if d >= today:
                slots[(rink, cat, start, end, d)].add((mn, mx))
            d += timedelta(days=7)

    # The feed sometimes lists one slot twice with different age ranges
    # (e.g. 0-8 and 6-8). Keep only ranges not covered by a wider one.
    for (rink, cat, start, end, d), ages in slots.items():
        for mn, mx in ages:
            if not any(a <= mn and b >= mx and (a, b) != (mn, mx) for a, b in ages):
                groups[(rink, cat, mn, mx, start, end)].add(d)

    sessions = []
    for (rink, cat, mn, mx, start, end), dates in groups.items():
        for run in runs(dates):
            days = "".join(str(n) for n in sorted({dow(d) for d in run}))
            sessions.append(
                [rink, cat, mn, mx, days, start, end,
                 min(run).isoformat(), max(run).isoformat()]
            )
    sessions.sort(key=lambda s: (s[0], s[1], s[7], s[5], s[2]))
    return sessions, unknown


def expand(sessions):
    """Every single (rink, category, ages, times, date) the sessions describe."""
    out = set()
    for rink, cat, mn, mx, days, start, end, f, t, *_ in sessions:
        d, last = date.fromisoformat(f), date.fromisoformat(t)
        while d <= last:
            if str(dow(d)) in days:
                out.add((rink, cat, mn, mx, start, end, d.isoformat()))
            d += timedelta(days=1)
    return out


def main():
    check = "--check" in sys.argv
    old = json.loads(DATA.read_text(encoding="utf-8"))
    rink_ids = {r["id"] for r in old["rinks"]}

    today = datetime.now(ZoneInfo("America/Toronto")).date()
    sessions, unknown = build_sessions(drop_in_rows(), rink_ids, today)
    if not sessions:
        sys.exit("No shinny sessions found in the feed; leaving data.json alone.")
    for title in sorted(unknown):
        print(f"warning: skipped unknown kids' title: {title}")

    new = {
        "updated": today.isoformat(),
        "through": max(s[8] for s in sessions),
        "home": old["home"],
        "rinks": old["rinks"],
        "s": sessions,
    }

    # Compare from today on; past dates drop off by design.
    cutoff = today.isoformat()
    before = {x for x in expand(old["s"]) if x[6] >= cutoff}
    after = expand(sessions)
    print(f"{len(sessions)} sessions at {len(rink_ids)} rinks, through {new['through']}")
    print(f"vs current file from {cutoff}: {len(after - before)} slots added, "
          f"{len(before - after)} removed")
    if check:
        for label, diff in (("added", after - before), ("removed", before - after)):
            for slot in sorted(diff)[:25]:
                print(f"  {label}: {slot}")
        return

    DATA.write_text(
        json.dumps(new, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
