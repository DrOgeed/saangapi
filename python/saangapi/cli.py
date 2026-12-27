"""saangapi "kesho saa tatu usiku" """
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime

from . import __version__, ask, find


def plain(found) -> dict:
    """A Found as values that JSON can hold. The JavaScript version gives the same."""
    minute = lambda t: t.isoformat(timespec="minutes")[:16]
    return {
        "text": found.text, "start": found.start, "end": found.end, "kind": found.kind, "sure": found.sure, "clash": found.clash,
        "hasDate": found.has_date, "hasTime": found.has_time, "length": found.length,
        "options": [{"at": minute(o.at), "until": minute(o.until), "grain": o.grain, "clock": o.clock} for o in found.options],
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser("saangapi", description="Finds times and dates in Swahili text.")
    p.add_argument("text", help="the text, or - to read it from standard input")
    p.add_argument("--now", type=datetime.fromisoformat, help="the time to count from, such as 2027-01-05T08:00 (default: now)")
    p.add_argument("--past", action="store_true", help="the text tells what happened, not what is planned")
    p.add_argument("--json", action="store_true", help="one line of JSON per phrase")
    p.add_argument("--version", action="version", version=f"saangapi {__version__}")
    args = p.parse_args(argv)
    now = args.now or datetime.now()
    found = find(sys.stdin.read() if args.text == "-" else args.text, now, "past" if args.past else "future")
    for f in found:
        if args.json:
            print(json.dumps(plain(f), ensure_ascii=False))
            continue
        if f.kind == "length":
            print(f"{f.text}: " + ", ".join(f"{n} {unit}{'s' if n != 1 else ''}" for unit, n in f.length.items()))
            continue
        shape = {"minute": "%Y-%m-%d %H:%M", "part": "%Y-%m-%d from %H:%M", "day": "%Y-%m-%d", "week": "week of %Y-%m-%d", "month": "%Y-%m", "year": "%Y"}
        print(f"{f.text}: " + (" or ".join(o.at.strftime(shape[o.grain]) for o in f.options) or "no such date"))
        if ask(f, now):
            print("    " + ask(f, now))
    return 0 if found else 1
