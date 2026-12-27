"""Finds times, dates and lengths of time in Swahili text.

Two things make Swahili times easy to get wrong. The clock starts at seven in
the morning, so "saa mbili asubuhi" is 8:00. And people who write digits use
that clock or the international one, so "saa 3 usiku" is 21:00 for one writer
and 3:00 for the next. Where a phrase has more than one reading, all of them
are returned and `sure` is False.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta

from .numbers import Token, at, is_digits, readings, tokens
from .words import DAYS, LAST, LENGTHS, MONTHS, NEXT, ORDINALS, PARTS, PLAIN_UNITS, QUARTER_TO, THIS, WEEKDAYS

DAY = 24 * 60  # minutes


@dataclass(frozen=True)
class Option:
    """One reading. `until` is when it is over: a day later for a date."""
    at: datetime
    until: datetime
    grain: str  # minute, part, day, week, month, year
    clock: str = ""  # swahili or international, when a clock time was given


@dataclass
class Found:
    """A phrase and what it can mean, the likeliest reading first."""
    text: str
    start: int
    end: int
    kind: str  # moment or length
    options: list[Option] = field(default_factory=list)
    length: dict = field(default_factory=dict)  # {"hour": 2} for "kwa saa mbili"
    has_date: bool = False
    has_time: bool = False
    clash: bool = False  # a weekday and a date that do not belong together

    @property
    def sure(self) -> bool:
        return not self.clash and (self.kind == "length" or len(self.options) == 1)

    @property
    def at(self) -> datetime | None:
        """The likeliest reading. Check `sure` before relying on it."""
        return self.options[0].at if self.options else None


@dataclass
class Clock:
    hour: int
    shift: int  # minutes after the hour, negative for kasoro
    written: str  # words, digits, 24, am, pm


@dataclass
class Date:
    days: list  # [(first day, day after the last, grain)], likeliest first
    weekday: int | None = None


@dataclass
class Parts:
    date: Date | None = None
    weekday: Date | None = None
    clock: Clock | None = None
    part: str = ""
    today: bool = False  # "usiku huu"
    deep: bool = False  # "usiku wa manane"
    eve: Date | None = None  # "usiku wa kuamkia Jumatatu"
    exact: list | None = None  # already worked out, as for "dakika tano zilizopita"


# Reading single pieces. Each takes a position and gives (next position, value)
# or None.


def small(ts: list[Token], i: int, most: int, least: int = 1):
    """The longest whole number from least to most."""
    fits = [(j, v) for j, v in readings(ts, i, most + 1) if v >= least and v == int(v)]
    return max(fits) if fits else None


def hour_word(ts, i):
    if at(ts, i) == "kumi":
        if at(ts, i + 1) == "na" and at(ts, i + 2) in ("moja", "mbili"):
            return i + 3, 10 + PLAIN_UNITS[at(ts, i + 2)]
        return i + 1, 10
    return (i + 1, PLAIN_UNITS[at(ts, i)]) if at(ts, i) in PLAIN_UNITS else None


def half_day(ts, i):
    """am or pm, also written a.m."""
    if at(ts, i) in ("am", "pm"):
        return i + 1, at(ts, i)
    if at(ts, i) in ("a", "p") and at(ts, i + 1) == "." and at(ts, i + 2) == "m" and ts[i + 2].joined:
        return i + 3 + (at(ts, i + 3) == "."), at(ts, i) + "m"
    return None


def clock(ts, i, implied=False):
    """implied: the second time in "saa 2 hadi 4", which needs no "saa"."""
    said = at(ts, i) == "saa" or implied
    j = i + 1 if at(ts, i) == "saa" else i
    word = at(ts, j)
    if is_digits(word):
        hour, minute, k, exact = int(word), 0, j + 1, False
        if at(ts, k) in (":", "." if said else ":") and ts[k].joined and is_digits(at(ts, k + 1)) and ts[k + 1].joined and len(at(ts, k + 1)) == 2:
            minute, k, exact = int(at(ts, k + 1)), k + 2, True
            if at(ts, k) == ":" and ts[k].joined and is_digits(at(ts, k + 1)) and ts[k + 1].joined:
                k += 2  # seconds
        elif said and len(word) == 4:
            hour, minute, exact = int(word[:2]), int(word[2:]), True
        if len(word) > 2 and not (said and len(word) == 4) or hour > 24 or minute > 59 or (hour == 24 and minute):
            return None
        half = half_day(ts, k)
        if half and 1 <= hour <= 12:
            return half[0], Clock(hour, minute, half[1])
        # Two digits before the colon, or an hour beyond 12, is the 24 hour clock.
        full = hour > 12 or hour == 0 or (exact and word[0] == "0") or (exact and not said and len(word) == 2) or at(ts, k) in ("hrs", "hours")
        if not said and not (full and exact) and at(ts, k) not in PARTS and not (at(ts, k) in ("ya", "za") and at(ts, k + 1) in PARTS):
            return None
        if not said and not exact:
            return None
        if full:
            return k + (at(ts, k) in ("hrs", "hours")), Clock(hour % 24, minute, "24")
        if exact:
            return trail(ts, k), Clock(hour, minute, "digits")
        found, written = (k, hour), "digits"
    else:
        found, written = hour_word(ts, j) if said else None, "words"
    if not found:
        return None
    k, hour = found
    shift = 0
    if at(ts, k) in ("unusu", "nusu"):
        k, shift = k + 1, 30
    elif at(ts, k) in ("na", "u") and at(ts, k + 1) == "nusu":
        k, shift = k + 2, 30
    elif at(ts, k) == "na" and at(ts, k + 1) == "robo":
        k, shift = (k + 3, 45) if at(ts, k + 2) == "tatu" else (k + 2, 15)
    elif at(ts, k) == "na" and at(ts, k + 1) == "dakika" and small(ts, k + 2, 59):
        k, shift = small(ts, k + 2, 59)
    elif at(ts, k) in QUARTER_TO:
        k, shift = k + 1, -15
    elif at(ts, k) == "kasoro" and at(ts, k + 1) == "robo":
        k, shift = k + 2, -15
    elif at(ts, k) == "kasoro" and small(ts, k + 1 + (at(ts, k + 1) == "dakika"), 59):
        k, shift = small(ts, k + 1 + (at(ts, k + 1) == "dakika"), 59)
        shift = -shift
    return trail(ts, k), Clock(hour, shift, written)


def trail(ts, k):
    """Words after a time that change nothing here: seconds, kamili, hivi."""
    if at(ts, k) == "na" and at(ts, k + 1) == "sekunde" and small(ts, k + 2, 59):
        k = small(ts, k + 2, 59)[0]
    while at(ts, k) in ("kamili", "hivi"):
        k += 1
    return k


def quantity(ts, i):
    """(next, unit, number) for "siku tatu", "nusu saa", "wiki 2 na nusu"."""
    if at(ts, i) in ("nusu", "robo") and at(ts, i + 1) == "saa":
        return i + 2, "minute", 30 if at(ts, i) == "nusu" else 15
    unit = LENGTHS.get(at(ts, i))
    if not unit:
        return None
    found = small(ts, i + 1, 9999)
    if not found:
        return None
    k, n = found
    if at(ts, k) == "na" and at(ts, k + 1) in ("nusu", "robo") and unit in ("hour", "minute"):
        minutes = {"nusu": 30, "robo": 15}[at(ts, k + 1)]
        return (k + 2, "minute", n * 60 + minutes) if unit == "hour" else (k + 2, "second", n * 60 + minutes)
    if at(ts, k) == "na" and at(ts, k + 1) == "dakika" and unit == "hour" and small(ts, k + 2, 59):
        k, more = small(ts, k + 2, 59)
        return k, "minute", n * 60 + more
    return k, unit, n


# Working out dates.


def midnight(now: datetime) -> datetime:
    return now.replace(hour=0, minute=0, second=0, microsecond=0)


def one_day(day: datetime):
    return day, day + timedelta(1), "day"


def month_start(year: int, month: int, now: datetime) -> datetime:
    """Months counted on from January, so month 13 is January a year later."""
    return midnight(now).replace(year=year + (month - 1) // 12, month=(month - 1) % 12 + 1, day=1)


def month_span(year, month, now):
    return month_start(year, month, now), month_start(year, month + 1, now), "month"


def calendar_day(year: int, month: int, day: int, now: datetime) -> datetime | None:
    first = month_start(year, month, now)
    found = first + timedelta(day - 1)
    return found if day >= 1 and found.month == first.month else None


def move(now: datetime, unit: str, n: int) -> datetime | None:
    """now, n units later. The 31st becomes the 30th where it has to."""
    try:
        if unit in ("month", "year"):
            first = month_start(now.year, now.month + n * (12 if unit == "year" else 1), now)
            last = (month_start(first.year, first.month + 1, now) - timedelta(1)).day
            moved = now.replace(year=first.year, month=first.month, day=min(now.day, last))
            return moved if 1000 <= moved.year <= 9000 else None
        return now + timedelta(**{{"second": "seconds", "minute": "minutes", "hour": "hours", "day": "days", "week": "weeks"}[unit]: n})
    except (ValueError, OverflowError):
        return None


def direction(ts, i):
    word = at(ts, i)
    return 1 if word in NEXT else -1 if word in LAST else 0 if word in THIS else None


def year_after(ts, i, now):
    """An optional year: "2027", "mwaka 2027", "mwaka wa elfu mbili ...", "mwaka ujao"."""
    j = i + (at(ts, i) == ",")
    named = at(ts, j) in ("mwaka",)
    if named:
        j += 1 + (at(ts, j + 1) == "wa")
        turn = direction(ts, j)
        if turn is None and at(ts, j) == "jana":
            turn = -1
        if turn is not None:
            return j + 1, now.year + turn
        found = small(ts, j, 2199, 1900)
        return found
    if at(ts, j) == "mwakani":
        return j + 1, now.year + 1
    return (j + 1, int(at(ts, j))) if len(at(ts, j)) == 4 and is_digits(at(ts, j)) and 1900 <= int(at(ts, j)) < 2200 else None


def month_after(ts, i, now):
    """A month: "Januari", "mwezi wa kwanza", "mwezi wa 3", "mwezi ujao".
    Gives (next, month, year or None)."""
    j = i + (at(ts, i) == ",")
    j += at(ts, j) in ("ya", "wa") and at(ts, j + 1) in ("mwezi", *MONTHS)
    if at(ts, j) in MONTHS:
        return j + 1, MONTHS[at(ts, j)], None
    if at(ts, j) != "mwezi":
        return None
    turn = direction(ts, j + 1)
    if turn is not None:
        first = month_start(now.year, now.month + turn, now)
        return j + 2, first.month, first.year
    j += 1 + (at(ts, j + 1) == "wa")
    if at(ts, j) in MONTHS:
        return j + 1, MONTHS[at(ts, j)], None
    if at(ts, j) in ORDINALS:
        return j + 1, ORDINALS[at(ts, j)], None
    found = small(ts, j, 12)
    return (*found, None) if found else None


def nearest(make, now: datetime, prefer: str, steps: range):
    """The first candidate that is not over yet, or for the past the last one
    that has begun."""
    today = midnight(now)
    found = [d for d in map(make, steps) if d]
    if prefer == "past":
        return next((d for d in reversed(found) if d <= today), None)
    return next((d for d in found if d >= today), None)


def day_and_month(ts, k, day: int, now, prefer, month=None):
    """The rest of "tarehe 5 ...": a month and a year, both optional."""
    if month is None:
        found = month_after(ts, k, now)
        if not found:
            found_day = nearest(lambda n: calendar_day(now.year, now.month + n, day, now), now, prefer, range(-12, 13))
            return (k, Date([one_day(found_day)])) if found_day else None
        k, month, year = found
        if year:
            return k, only(calendar_day(year, month, day, now))
    found = year_after(ts, k, now)
    if found:
        k, year = found
        exact = calendar_day(year, month, day, now)
    else:
        exact = nearest(lambda n: calendar_day(now.year + n, month, day, now), now, prefer, range(-8, 9))
    return k, only(exact)


def only(day: datetime | None) -> Date:
    """That day, or no day at all for 31 February."""
    return Date([one_day(day)] if day else [])


def numeric_date(ts, i, now, prefer, alone: bool):
    """2027-01-05, 5/1/2027, 5.1.2027 and, after "tarehe", 5/1."""
    if not is_digits(at(ts, i)) or at(ts, i + 1) not in ("/", "-", ".") or not ts[i + 1].joined:
        return None
    mark, second = at(ts, i + 1), at(ts, i + 2)
    if not is_digits(second) or len(second) > 2 or not ts[i + 2].joined:
        return None
    third = at(ts, i + 4) if at(ts, i + 3) == mark and ts[i + 3].joined and i + 4 < len(ts) and ts[i + 4].joined else ""
    if is_digits(third):
        a, b, c = at(ts, i), int(second), third
        if len(a) == 4 and len(c) <= 2:
            year, day = int(a), int(c)
        elif len(a) <= 2 and len(c) in (2, 4):
            year, day = int(c) + (2000 if len(c) == 2 else 0), int(a)
        else:
            return None
        return (i + 5, only(calendar_day(year, b, day, now))) if 1 <= b <= 12 and 1 <= day <= 31 and 1000 <= year <= 9000 else None
    if alone or mark == "." or len(at(ts, i)) > 2 or not 1 <= int(second) <= 12:
        return None
    return day_and_month(ts, i + 3, int(at(ts, i)), now, prefer, int(second))


def date(ts, i, now, prefer):
    word, today = at(ts, i), midnight(now)
    if word in DAYS:
        if word == "kesho" and at(ts, i + 1) == "kutwa":
            return i + 2, Date([one_day(today + timedelta(2))])
        return i + 1, Date([one_day(today + timedelta(DAYS[word]))])
    if word in WEEKDAYS:
        number, k = WEEKDAYS[word], i + 1
        ahead = (number - now.weekday()) % 7
        turn = direction(ts, k)
        if turn == 1:
            days = [ahead or 7]
        elif turn == -1:
            days = [ahead - 7]
        elif turn == 0:
            days = [ahead]
        elif prefer == "past":
            days = [ahead - 7] if ahead else [0, -7]
        else:
            days = [ahead] if ahead else [0, 7]
        k += turn is not None
        return k, Date([one_day(today + timedelta(d)) for d in days], number)
    if word == "tarehe":
        found = numeric_date(ts, i + 1, now, prefer, False)
        if found:
            return found
        named = at(ts, i + 1)
        found = (i + 2, ORDINALS[named]) if named in ORDINALS else small(ts, i + 1, 31)
        return day_and_month(ts, found[0], found[1], now, prefer) if found else None
    if is_digits(word):
        found = numeric_date(ts, i, now, prefer, True)
        if found:
            return found
        month = month_after(ts, i + 1, now) if len(word) <= 2 and 1 <= int(word) <= 31 and at(ts, i + 1) != "," else None
        return day_and_month(ts, month[0], int(word), now, prefer, month[1]) if month and not month[2] else None
    if word in ("wiki", "juma"):
        turn = direction(ts, i + 1)
        if turn is None and at(ts, i + 1) == "jana":
            turn = -1
        if turn is None:
            return None
        monday = today + timedelta(7 * turn - now.weekday())
        return i + 2, Date([(monday, monday + timedelta(7), "week")])
    if word == "mwakani" or word == "mwaka":
        found = year_after(ts, i, now)
        if not found:
            return None
        return found[0], Date([(month_start(found[1], 1, now), month_start(found[1] + 1, 1, now), "year")])
    found = month_after(ts, i, now) if word in MONTHS or word == "mwezi" else None
    if found:
        k, month, year = found
        if word in MONTHS and is_digits(at(ts, k)) and len(at(ts, k)) <= 2 and 1 <= int(at(ts, k)) <= 31 and at(ts, k + 1) not in (":", "."):
            return day_and_month(ts, k + 1, int(at(ts, k)), now, prefer, month)  # "Januari 5, 2027"
        if at(ts, k) == "tarehe" and small(ts, k + 1, 31):  # "mwezi wa kwanza tarehe 5"
            k, day = small(ts, k + 1, 31)
            return (k, only(calendar_day(year, month, day, now))) if year else day_and_month(ts, k, day, now, prefer, month)
        after = None if year else year_after(ts, k, now)
        if after:
            k, year = after
        if not year:
            now_month = midnight(now).replace(day=1)
            begin = nearest(lambda n: month_start(now.year + n, month, now), now_month, prefer, range(-1, 2))
            year = begin.year
        return k, Date([month_span(year, month, now)])
    return None


def shifted(ts, i, now):
    """Times counted from now: "baada ya siku tatu", "dakika kumi zilizopita"."""
    if at(ts, i) in ("sasa", "saa") and at(ts, i + 1) in (("hivi",) if at(ts, i) == "sasa" else ("hii", "hizi")):
        minute = now.replace(second=0, microsecond=0)
        return i + 2, [Option(minute, minute + timedelta(minutes=1), "minute")], True
    after = at(ts, i) == "baada" and at(ts, i + 1) == "ya"
    found = quantity(ts, i + 2 if after else i)
    if not found:
        return None
    k, unit, n = found
    turn = 1 if after else direction(ts, k)
    if not after:
        if turn is None and at(ts, k) == "baadaye":
            turn = 1
        if not turn:
            return None
        k += 1
    moved = move(now, unit, n * turn)
    if moved is None:
        return None
    if unit in ("second", "minute", "hour"):
        moved = moved.replace(second=0, microsecond=0) if unit != "second" else moved.replace(microsecond=0)
        return k, [Option(moved, moved + timedelta(minutes=1), "minute")], True
    return k, [Option(*one_day(midnight(moved)))], False


# Putting the pieces together.


FILLERS = {",", "ya", "za", "wa", "siku", "mnamo", "majira", "wakati", "katika"}


def eve_of(ts, i, now, prefer):
    """The day after "usiku wa kuamkia", perhaps with its date: "Jumatatu tarehe 28"."""
    found = date(ts, i + 2 if at(ts, i) == "siku" and at(ts, i + 1) == "ya" else i, now, prefer)
    if not found or any(grain != "day" for _, _, grain in found[1].days):
        return None
    if found[1].weekday is not None:
        more = date(ts, found[0] + (at(ts, found[0]) == ","), now, prefer)
        if more and more[1].weekday is None and all(grain == "day" for _, _, grain in more[1].days):
            return more[0], Date(more[1].days, found[1].weekday)
    return found


def part(ts, i, now, prefer):
    """(next, name, deep, eve, today)"""
    name = at(ts, i)
    if name not in PARTS:
        return None
    k, deep, eve = i + 1, False, None
    if name == "asubuhi" and at(ts, k) == "na" and at(ts, k + 1) == "mapema":
        k += 2
    if name == "usiku" and at(ts, k) == "wa" and at(ts, k + 1) == "manane":
        k, deep = k + 2, True
    if name == "usiku" and at(ts, k) in ("wa", "ya") and at(ts, k + 1) == "kuamkia":
        found = eve_of(ts, k + 2, now, prefer)
        if found:
            k, eve = found
    today = direction(ts, k) == 0
    return k + today, name, deep, eve, today


def collect(ts, i, now, prefer, implied=False):
    """The longest phrase that starts at i: (next, Parts)"""
    parts, end, k = Parts(), None, i
    while k < len(ts):
        found = None
        if not parts.clock:
            found = clock(ts, k, implied and k == i)
            if found:
                parts.clock = found[1]
        if not found and not parts.part:
            piece = part(ts, k, now, prefer)
            if piece:
                found = piece
                _, parts.part, parts.deep, parts.eve, parts.today = piece
        if not found:
            piece = date(ts, k, now, prefer)
            if piece and piece[1].weekday is not None and not parts.weekday:
                found, parts.weekday = piece, piece[1]
            elif piece and piece[1].weekday is None and not parts.date:
                found, parts.date = piece, piece[1]
        if found:
            k = end = found[0]
        elif end is not None and at(ts, k) in FILLERS:
            k += 1
        else:
            break
    if end is None or not (parts.clock or parts.date or parts.weekday or (parts.part and (parts.today or parts.eve))):
        return None
    return end, parts


def hours(c: Clock, name: str, deep: bool) -> list[tuple[int, str]]:
    """The minutes of the day a clock time can mean, the likeliest first."""
    if c.written in ("24", "am", "pm"):
        hour = c.hour if c.written == "24" else c.hour % 12 + 12 * (c.written == "pm")
        return [((hour * 60 + c.shift) % DAY, "international")]
    both = [("swahili", 6)] + ([("international", 0)] if c.written == "digits" else [])
    every = [((c.hour * 60 + add * 60 + half + c.shift) % DAY, which) for which, add in both for half in (0, DAY // 2)]
    is_night = lambda minute: not 6 * 60 <= minute < 19 * 60
    if not name:
        return sorted(every, key=lambda x: (is_night(x[0]), x[1] != "swahili", x[0]))

    def fits(minute, window):
        first, end = (0, 5.5) if deep else window
        return any(first * 60 <= m < end * 60 for m in (minute, minute + DAY))
    first, end, loose, strict = PARTS[name]
    good = [x for x in every if fits(x[0], loose if x[1] == "swahili" else strict)]
    if not good:
        # "saa tatu jioni" fits neither way, so offer the two that come closest.
        away = lambda minute: min(max(first * 60 - m, m - end * 60, 0) for m in (minute - DAY, minute, minute + DAY))
        return sorted(every, key=lambda x: (away(x[0]), x[1] != "swahili", x[0]))[:2]
    # Inside the usual hours first. At night, before midnight first: more
    # things are planned for nine in the evening than for three in the morning.
    return sorted(good, key=lambda x: (not fits(x[0], (first, end)), x[0] < 12 * 60 if name == "usiku" else False, x[1] != "swahili"))


def resolve(p: Parts, now: datetime, prefer: str) -> tuple[list[Option], bool]:
    """(options, clash)"""
    today, clash = midnight(now), False
    days = p.date.days if p.date else p.weekday.days if p.weekday else None
    if p.date and not p.date.days:
        return [], clash
    if p.date and p.weekday:
        first, _, grain = p.date.days[0]
        if grain == "week":
            days = [one_day(first + timedelta(p.weekday.weekday))]
        elif grain == "day":
            clash = first.weekday() != p.weekday.weekday
        else:
            inside = nearest(lambda n: first + timedelta(n) if (first + timedelta(n)).weekday() == p.weekday.weekday else None, max(first, today), "future", range(0, 7))
            days = [one_day(inside or first)]
    if days is None and p.today:
        days = [one_day(today)]
    if p.eve:
        days = p.eve.days
        clash = p.eve.weekday is not None and any(first.weekday() != p.eve.weekday for first, _, _ in days)
    options = []
    if not p.clock:
        for first, end, grain in days:
            if grain == "day" and p.part:
                begin, stop = PARTS[p.part][:2]
                spans = [(24, 29), (0, 5)] if p.deep else [(begin, stop)]
                if p.eve:
                    spans = [(0, 5)] if p.deep else [(begin - 24, stop - 24)]
                options += [Option(first + timedelta(hours=b), first + timedelta(hours=e), "part") for b, e in spans]
            else:
                options.append(Option(first, end, grain))
        return options, clash

    times = hours(p.clock, p.part, p.deep)
    minute = lambda day, m, which: Option(day + timedelta(minutes=m), day + timedelta(minutes=m + 1), "minute", which)
    if days is None:
        for m, which in times:
            this = minute(today, m, which)
            if prefer == "past":
                this = this if this.at <= now else minute(today - timedelta(1), m, which)
            else:
                this = this if this.until > now else minute(today + timedelta(1), m, which)
            options.append(this)
        return options, clash
    for first, _, grain in days:
        if grain != "day":
            continue
        for m, which in times:
            if p.eve:
                options.append(minute(first - timedelta(1) if m >= 12 * 60 else first, m, which))
            elif p.part == "usiku" and m < 5 * 60 and p.clock.written not in ("24", "am", "pm"):
                # One in the morning belongs to the night that began the day before.
                options += [minute(first + timedelta(1), m, which), minute(first, m, which)]
            else:
                options.append(minute(first, m, which))
    if any((o.at < now) if prefer == "future" else (o.at > now) for o in options):
        options.sort(key=lambda o: (o.at < now) if prefer == "future" else (o.at > now))
    return options, clash


def unique(options: list[Option]) -> list[Option]:
    out: dict = {}
    for o in options:
        out.setdefault((o.at, o.until), o)
    return list(out.values())


def find(text: str, now: datetime | None = None, prefer: str = "future") -> list[Found]:
    """All times, dates and lengths of time in a text, in order.

    now is the local time to count from. prefer is "future" for plans and
    reminders, "past" for reports of what happened.
    """
    if prefer not in ("future", "past"):
        raise ValueError('prefer must be "future" or "past"')
    now = now or datetime.now()
    ts, out, pieces, i, implied = tokens(text), [], [], 0, False
    while i < len(ts):
        found = first_at(ts, i, now, prefer, implied)
        if not found:
            i += 1
            continue
        j, item, parts = found
        item.text, item.start, item.end = text[ts[i].start:ts[j - 1].end], ts[i].start, ts[j - 1].end
        out.append(item)
        pieces.append((i, j, parts))
        # "saa 2 hadi 4 asubuhi": the 4 is a time too, unless it starts a date.
        implied = bool(parts and parts.clock and ranged(ts, j, j + 1, i) and not date(ts, j + 1, now, prefer))
        i = j + implied
    link(text, ts, out, pieces, now, prefer)
    return out


def when(text: str, now: datetime | None = None, prefer: str = "future") -> Found | None:
    """The one moment a short message is about: the first with a clock time,
    or else the first date."""
    moments = [f for f in find(text, now, prefer) if f.kind == "moment"]
    return next((f for f in moments if f.has_time), moments[0] if moments else None)


def ranged(ts, j: int, k: int, i: int) -> bool:
    """Whether what stands between two times makes them a range."""
    between = [t.text for t in ts[j:k]]
    return between in (["hadi"], ["mpaka"], ["-"], ["\u2013"]) or (between == ["na"] and at(ts, i - 2) == "kati" and at(ts, i - 1) == "ya")


def first_at(ts, i, now, prefer, implied=False):
    """(next, Found, Parts or None) for a phrase that starts exactly at i."""
    counted = shifted(ts, i, now)
    whole = collect(ts, i, now, prefer, implied)
    if counted and (not whole or counted[0] >= whole[0]):
        k, options, timed = counted
        # "baada ya saa mbili" is in two hours, or after eight o'clock.
        if at(ts, i) == "baada" and at(ts, i + 2) == "saa":
            other = collect(ts, i + 2, now, prefer)
            if other and other[0] > k:
                return None  # "baada ya saa mbili asubuhi": the time says it all
            if other and other[1].clock:
                options = options + resolve(other[1], now, prefer)[0]
        else:
            follow = collect(ts, k, now, prefer) if not timed else None
            if follow and follow[1].clock and not follow[1].date and not follow[1].weekday:
                # "baada ya siku tatu saa mbili asubuhi"
                p = replace(follow[1], date=Date([(options[0].at, options[0].until, "day")]))
                return follow[0], Found("", 0, 0, "moment", unique(resolve(p, now, prefer)[0]), has_date=True, has_time=True), p
        return k, Found("", 0, 0, "moment", unique(options), has_date=not timed, has_time=timed), None
    if whole:
        k, p = whole
        options, clash = resolve(p, now, prefer)
        if options or p.date or p.eve:
            return k, Found("", 0, 0, "moment", unique(options), has_date=bool(p.date or p.weekday or p.eve or p.today), has_time=bool(p.clock), clash=clash), p
    return measured(ts, i)


def measured(ts, i):
    """A length: "kwa saa mbili", "dakika 30", "masaa mawili"."""
    k = i
    marked = False
    if at(ts, k) == "kwa" or at(ts, k) == "ndani" and at(ts, k + 1) == "ya":
        k, marked = k + (1 if at(ts, k) == "kwa" else 2), True
    if at(ts, k) == "muda" and at(ts, k + 1) == "wa":
        k, marked = k + 2, True
    found = quantity(ts, k)
    # "saa mbili" alone is a time, and "siku moja" often means "once".
    if not found or (not marked and (at(ts, k) == "saa" or found[2] == 1 and at(ts, k) in ("siku", "mwaka"))):
        return None
    j, unit, n = found
    return j, Found("", 0, 0, "length", length={unit: n}), None


def is_dated(p: Parts) -> bool:
    return bool(p.date or p.weekday or p.eve or p.today)


def lend(giver: Parts, taker: Parts):
    taker.date, taker.weekday, taker.eve, taker.today = giver.date, giver.weekday, giver.eve, giver.today
    if not giver.clock or giver.eve:
        taker.part = taker.part or giver.part
        taker.deep = taker.deep or giver.deep


def link(text, ts, out: list[Found], pieces, now, prefer):
    """Lets times share what a sentence says only once."""
    pieces = [(i, j, p or (Parts(date=Date([(o.at, o.until, o.grain) for o in f.options])) if f.has_date and not f.has_time else None)) for (i, j, p), f in zip(pieces, out)]

    # Which sentence each phrase is in.
    sentence = [0] * len(out)
    for n in range(1, len(out)):
        ends = any(t.text in (".", "!", "?", ";") for t in ts[pieces[n - 1][1]:pieces[n][0]]) or "\n" in text[out[n - 1].start:out[n].start]
        sentence[n] = sentence[n - 1] + ends

    def refresh(n):
        out[n].options, out[n].has_date = unique(resolve(pieces[n][2], now, prefer)[0]), True

    # "Kesho tutakutana saa nne asubuhi": the time belongs to that day.
    for n, (_, _, p) in enumerate(pieces):
        if not p or not p.clock or is_dated(p):
            continue
        for m in [*range(n - 1, max(n - 9, -1), -1), *range(n + 1, min(n + 9, len(pieces)))]:
            giver = pieces[m][2]
            if giver and is_dated(giver) and sentence[n] == sentence[m] and (not giver.date or giver.weekday or [d[2] for d in giver.date.days[:1]] == ["day"]):
                lend(giver, p)
                refresh(n)
                break

    # "saa mbili hadi saa nne asubuhi": both are in the morning.
    for n in range(len(out) - 1):
        (i, j, a), (k, _, b) = pieces[n], pieces[n + 1]
        if not a or not b or not a.clock or not b.clock or not ranged(ts, j, k, i):
            continue
        if b.part and not a.part:
            out[n].options = beside(out[n + 1].options, out[n].options, -1)
        else:
            out[n + 1].options = beside(out[n].options, out[n + 1].options, 1)


def beside(fixed: list[Option], loose: list[Option], sign: int) -> list[Option]:
    """For each fixed time, the nearest loose one before or after it on the
    same clock, within twelve hours."""
    out = []
    for f in fixed:
        near = []
        for o in loose:
            if o.clock != f.clock and any(x.clock == f.clock for x in loose):
                continue
            gap = int((o.at - f.at).total_seconds() // 60 * sign) % DAY
            if 0 < gap <= DAY // 2:
                begin = f.at + timedelta(minutes=gap * sign)
                near.append((gap, Option(begin, begin + timedelta(minutes=1), "minute", o.clock)))
        out += [o for _, o in sorted(near, key=lambda x: x[0])[:1]]
    return unique(out) or loose
