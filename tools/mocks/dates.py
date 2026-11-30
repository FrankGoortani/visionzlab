"""Dates in the demos (#108). Cases are written as if today were Tue 24 Nov 2026 (ANCHOR, also in kit/mock.js).

At view time mock.js moves every date in a case forward by the whole weeks since ANCHOR (rounded to the nearest
week), so "need by Friday" stays a Friday a few days ahead. All dates in a case move together, so day counts
between them stay true.

A case tied to a calendar period (a statement to 31 Oct, a year end, a price list effective 1 Jan) can't move:
shifted, "1 to 31 Oct" would become "1 to 21 Nov". Such a case is frozen as a whole. `mode()` freezes a case
automatically when it has a month-end or 1 Jan date written without a weekday in front ("Mon 30 Nov" is an
ordinary day). `case(..., dates="shift" | "fixed")` overrides it.

The build also checks that every weekday written next to a date is right.
"""
import calendar
import datetime as dt
import json
import re

ANCHOR = dt.date(2026, 11, 24)
FULL = list(calendar.month_name)[1:]
ABBR = [m[:3] for m in FULL]
_MO = "|".join(FULL + ABBR)  # full names first, so "November" isn't read as "Nov"
_WD = "|".join(list(calendar.day_name) + list(calendar.day_abbr))
DATE_RE = re.compile(rf"\b(?:(\d{{4}})-(\d{{2}})-(\d{{2}})|(\d{{1,2}}) ({_MO})(?: (\d{{4}}))?|(?<!\d )({_MO}) (\d{{1,2}})(?![\d:])(?:, (\d{{4}}))?)\b")
WD_DATE_RE = re.compile(rf"\b({_WD}),? (?:(\d{{1,2}}) ({_MO})(?: (\d{{4}}))?|({_MO}) (\d{{1,2}})(?:, (\d{{4}}))?)\b")


def _month(name):
    return (FULL.index(name) if name in FULL else ABBR.index(name)) + 1


def _nearest(m, d):
    """A date written without a year is taken in the year that puts it nearest ANCHOR (as mock.js does)."""
    years = [y for y in (ANCHOR.year - 1, ANCHOR.year, ANCHOR.year + 1) if not (m == 2 and d == 29 and not calendar.isleap(y))]
    return min((dt.date(y, m, d) for y in years), key=lambda x: abs((x - ANCHOR).days))


def dates(text):
    """Yield (match, date or None) for every date-shaped string."""
    for x in DATE_RE.finditer(text):
        g = x.groups()
        try:
            if g[0]:
                yield x, dt.date(int(g[0]), int(g[1]), int(g[2]))
            else:
                d, m, y = (g[3], g[4], g[5]) if g[3] else (g[7], g[6], g[8])
                yield x, dt.date(int(y), _month(m), int(d)) if y else _nearest(_month(m), int(d))
        except ValueError:
            yield x, None


def mode(c):
    if c.get("dates") in ("shift", "fixed"):
        return c["dates"]
    blob = json.dumps(c, ensure_ascii=False)
    for x, d in dates(blob):
        if d and (d.day == calendar.monthrange(d.year, d.month)[1] or (d.month, d.day) == (1, 1)):
            # 11 characters is the longest weekday prefix, "Wednesday, "
            if not re.search(rf"\b(?:{_WD}),? $", blob[max(0, x.start() - 11):x.start()]):
                return "fixed"
    return "shift"


def _years(m, y):
    """The years a weekday check accepts for a date in month m, written with year y or without one."""
    if y:
        return [int(y)]
    if m < ANCHOR.month - 3:
        return [ANCHOR.year, ANCHOR.year + 1]
    if m > ANCHOR.month + 8:
        return [ANCHOR.year - 1, ANCHOR.year]
    return [ANCHOR.year]


def weekday_errors(c):
    """Weekdays written next to a date that don't match it. A date without a year is taken in ANCHOR's year, or,
    for January to July, also the next one (an event next June is 2027). That is stricter than mock.js, which
    picks any nearby year where the weekday fits, so whatever passes here also shifts correctly there."""
    out = []
    for x in WD_DATE_RE.finditer(json.dumps(c, ensure_ascii=False)):
        wd, d1, m1, y1, m2, d2, y2 = x.groups()
        d, m, y = (int(d1), _month(m1), y1) if d1 else (int(d2), _month(m2), y2)
        try:
            ok = any(calendar.day_name[dt.date(yy, m, d).weekday()][:3] == wd[:3] for yy in _years(m, y))
        except ValueError:
            ok = False
        if not ok:
            out.append(x.group(0))
    return out
