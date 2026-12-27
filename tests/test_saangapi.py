import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "python"))

from saangapi import ask, find, numbers, say, say_date, say_time, when, words  # noqa: E402
from saangapi.cli import main  # noqa: E402

VECTORS = json.loads((ROOT / "tests" / "vectors.json").read_text(encoding="utf-8"))
PUBLISHED = json.loads((ROOT / "tests" / "published.json").read_text(encoding="utf-8"))["phrases"]
NOW = datetime.fromisoformat(VECTORS["now"])
minute = lambda t: t.isoformat(timespec="minutes")


@pytest.mark.parametrize("case", VECTORS["cases"], ids=lambda c: c["text"] + (" (past)" if c.get("prefer") == "past" else ""))
def test_vectors(case):
    found = find(case["text"], NOW, case.get("prefer", "future"))
    assert {f.text: f.length or [minute(o.at) for o in f.options] for f in found} == case["found"]
    for f in found:
        assert case["text"][f.start:f.end] == f.text
        assert f.clash == case.get("clash", False)
        assert f.sure == (not f.clash and (f.kind == "length" or len(f.options) == 1))


@pytest.mark.parametrize("case", PUBLISHED, ids=lambda c: c["text"])
def test_published_by_teachers(case):
    found = when(case["text"], NOW)
    assert minute(found.at)[11:] == case["time"]
    named = any(re.search(rf"\b{p}\b", case["text"].lower()) for p in words.PARTS)
    assert found.sure == named, "without a part of the day there are two readings"


@pytest.mark.parametrize("text, values", VECTORS["numbers"].items())
def test_numbers(text, values):
    assert numbers(text) == values


@pytest.mark.parametrize("at, text", VECTORS["say"].items())
def test_say(at, text):
    assert say(datetime.fromisoformat(at), NOW) == text


@pytest.mark.parametrize("text, question", VECTORS["ask"].items())
def test_ask(text, question):
    assert ask(when(text, NOW), NOW) == question


@pytest.mark.parametrize("now", [NOW, datetime(2027, 2, 28, 23, 30), datetime(2028, 2, 29, 0, 30)])
def test_what_is_said_can_only_be_read_one_way(now):
    for day in (-400, -30, -2, -1, 0, 1, 2, 3, 7, 45, 366):
        for m in range(0, 1440, 1 if day == 1 else 7):
            at = now.replace(hour=0, minute=0) + timedelta(days=day, minutes=m)
            text = say(at, now)
            (found,) = find(text, now)
            assert found.sure and found.at == at and found.text == text


def test_every_number_up_to_9999():
    units = ["", *words.PLAIN_UNITS]
    tens = ["", "kumi", "ishirini", "thelathini", "arobaini", "hamsini", "sitini", "sabini", "themanini", "tisini"]
    for n in range(1, 10000):
        parts = [f"elfu {units[n // 1000]}"] * (n > 999) + [f"mia {units[n // 100 % 10]}"] * (n // 100 % 10 > 0) + [tens[n // 10 % 10]] * (n // 10 % 10 > 0) + [units[n % 10]] * (n % 10 > 0)
        text = " ".join(parts[:-1] + ["na"] * (len(parts) > 1) + parts[-1:])
        assert numbers(text) == [n], text


def test_time_zones_are_kept():
    nairobi = timezone(timedelta(hours=3))
    assert when("kesho saa tatu asubuhi", NOW.replace(tzinfo=nairobi)).at == datetime(2026, 12, 28, 9, tzinfo=nairobi)


def test_day_and_time_alone():
    assert say_time(datetime(2026, 1, 1, 18, 45), digits=True) == "saa moja kasorobo jioni (18:45)"
    assert say_date(datetime(2026, 1, 1)) == "Alhamisi tarehe 1 Januari 2026"


@pytest.mark.parametrize("text", ["", " ", "saa", "saa :", "tarehe", "baada ya", "mwaka", "99999999999999999999 saa 1:1:1:1", "saa " * 500, "elfu " * 300, "na " * 300, "ﬀ ½ ² ١٢ saa ٣", "\u0000saa mbili"])
def test_odd_input(text):
    find(text, NOW), numbers(text), when(text, NOW)


def test_wrong_preference():
    with pytest.raises(ValueError):
        find("leo", NOW, "sometime")


def test_command(capsys):
    assert main(["--now", "2026-12-27T06:00", "kesho saa 5 asubuhi, kwa saa mbili"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "kesho saa 5 asubuhi: 2026-12-28 11:00 or 2026-12-28 05:00", "    " + VECTORS["ask"]["kesho saa 5 asubuhi"], "kwa saa mbili: 2 hours"]
    assert main(["habari"]) == 1


def digit_table():
    rows = []
    for n in range(1, 13):
        cells = []
        for part in ("asubuhi", "mchana", "jioni", "usiku"):
            options = when(f"saa {n} {part}", datetime(2026, 12, 27)).options
            cells.append(" or ".join(dict.fromkeys(f"{o.at.hour}:00" for o in options)))
        rows.append(f"| `saa {n}` | " + " | ".join(cells) + " |")
    return "\n".join(rows)


def test_the_readme_is_right():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert digit_table() in text
    listed = text.split("## What it reads")[1].split("A time takes the day")[0]
    for phrase in re.findall(r"\*([^*]+)\*", listed):
        found = [f.text for f in find(phrase if phrase != "8 pm" else "saa 8 pm", NOW)]
        assert "".join(found) or phrase in ("alfajiri", "asubuhi", "adhuhuri", "mchana", "alasiri", "jioni", "magharibi", "usiku", "usiku wa manane", "saa"), phrase
