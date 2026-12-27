"""Says times and dates in Swahili, so that they can only be read one way."""
from __future__ import annotations

from datetime import datetime

from .reading import Found, Option, midnight
from .words import HOUR_NAMES, MONTH_NAMES, WEEKDAY_NAMES

NEAR = {-2: "juzi", -1: "jana", 0: "leo", 1: "kesho", 2: "kesho kutwa"}


def part_of_day(hour: int) -> str:
    return "usiku" if hour < 4 or hour >= 19 else "alfajiri" if hour < 6 else "asubuhi" if hour < 12 else "mchana" if hour < 16 else "jioni"


def say_time(at: datetime, digits: bool = False) -> str:
    """8:30 is "saa mbili na nusu asubuhi"."""
    hour, minute = at.hour, at.minute
    after = {0: "", 15: " na robo", 30: " na nusu", 45: " kasorobo"}.get(minute, f" na dakika {minute}")
    name = HOUR_NAMES[(hour + (minute == 45) + 5) % 12 + 1]
    return f"saa {name}{after} {part_of_day(hour)}" + (f" ({hour}:{minute:02d})" if digits else "")


def say_date(at: datetime, now: datetime | None = None) -> str:
    """"kesho" when it is near now, "Jumanne tarehe 5 Januari 2027" otherwise."""
    if now:
        near = NEAR.get((midnight(at) - midnight(now)).days)
        if near:
            return near
    # Without a year a date is taken to be the next one, so say it for others.
    year = "" if now and at.year == now.year and at > now else f" {at.year}"
    return f"{WEEKDAY_NAMES[at.weekday()]} tarehe {at.day} {MONTH_NAMES[at.month]}{year}"


def say(at: datetime, now: datetime | None = None, digits: bool = False) -> str:
    """A day and a time: "kesho saa tatu asubuhi"."""
    clock = f" ({at.hour}:{at.minute:02d})" if digits else ""
    if at.hour < 4:
        # "leo saa saba usiku" could be tonight or last night. This cannot.
        return f"{say_time(at)} wa kuamkia {say_date(at, now)}{clock}"
    return f"{say_date(at, now)} {say_time(at)}{clock}"


def say_option(o: Option, now: datetime | None) -> str:
    if o.grain == "minute":
        return say(o.at, now, digits=True)
    return ("usiku wa manane wa kuamkia " if o.grain == "part" else "") + say_date(o.at, now)


def ask(found: Found, now: datetime | None = None) -> str:
    """A question that settles which reading is meant, or "" if there is no doubt."""
    if found.sure:
        return ""
    if not found.options:
        return "Hakuna tarehe hiyo kwenye kalenda. Ulimaanisha tarehe gani?"
    if found.clash:
        weekday, date = say_date(found.at).split(" ", 1)
        return f"T{date[1:]} ni {weekday}. Ulimaanisha siku gani?"
    said = [say_option(o, now) for o in found.options]
    return f"Unamaanisha {', '.join(said[:-1])} au {said[-1]}?"
