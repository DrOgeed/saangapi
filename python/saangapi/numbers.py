"""Swahili number words. Some have two readings, and then both are given."""
from __future__ import annotations

import re
from typing import NamedTuple

from .words import SCALES, TENS, UNITS

TOKEN = re.compile(r"[^\W\d_]+(?:['’‘ʼ][^\W\d_]+)*|[0-9]+|[^\s\w]|_")


class Token(NamedTuple):
    text: str
    start: int
    end: int
    joined: bool  # no space before it


def tokens(text: str) -> list[Token]:
    out, last = [], -1
    for m in TOKEN.finditer(text):
        out.append(Token(m[0].lower(), m.start(), m.end(), m.start() == last))
        last = m.end()
    return out


def at(ts: list[Token], i: int) -> str:
    return ts[i].text if 0 <= i < len(ts) else ""


def is_digits(word: str) -> bool:
    return word.isascii() and word.isdigit()


def digits(ts: list[Token], i: int):
    """(next, value) for 25, 1,500 and 2.5"""
    if not is_digits(at(ts, i)):
        return None
    value, j = at(ts, i), i + 1
    while at(ts, j) == "," and ts[j].joined and is_digits(at(ts, j + 1)) and ts[j + 1].joined and len(at(ts, j + 1)) == 3 and len(value) <= 12:
        value, j = value + at(ts, j + 1), j + 2
    if at(ts, j) == "." and ts[j].joined and is_digits(at(ts, j + 1)) and ts[j + 1].joined:
        return j + 2, float(value + "." + at(ts, j + 1))
    return j, int(value)


def readings(ts: list[Token], i: int, below: float = float("inf")) -> list[tuple[int, float]]:
    """Every (next, value) a number starting here can have."""
    word, out = at(ts, i), []
    if is_digits(word):
        found = digits(ts, i)
        return [found] if found[1] < below else []
    if word in UNITS and UNITS[word] < below:
        out.append((i + 1, UNITS[word]))
    if word in TENS and TENS[word] < below:
        out.append((i + 1, TENS[word]))
        j = i + 2 if at(ts, i + 1) == "na" else i + 1
        if at(ts, j) in UNITS and TENS[word] + UNITS[at(ts, j)] < below:
            out.append((j + 1, TENS[word] + UNITS[at(ts, j)]))
    if word in SCALES and SCALES[word][0] < below:
        scale, most = SCALES[word]
        for j, times in [(i + 1, 0)] + [r for r in readings(ts, i + 1, most) if r[1] >= 1]:
            base = scale * (times or 1)
            out.append((j, base))
            joined = at(ts, j) == "na"
            if at(ts, j - 1) in SCALES and not joined:
                continue  # "elfu mbili" is never 1000 and 2
            k = j + 1 if joined else j
            if joined and at(ts, k) == "nusu" and scale >= 1000:
                out.append((k + 1, base + scale / 2))
            if joined or not is_digits(at(ts, k)):
                out += [(n, base + rest) for n, rest in readings(ts, k, scale)]
    return [(j, int(v) if v == int(v) else v) for j, v in dict.fromkeys(out)]


def numbers(text: str) -> list:
    """What a number in words can mean, the likeliest first.

    "elfu tano" gives [5000]. "elfu ishirini na tano" gives [25000, 20005],
    because Swahili says both the same way.
    """
    ts = tokens(text)
    if len(ts) == 1 and ts[0].text == "sifuri":
        return [0]
    return sorted({value for end, value in readings(ts, 0) if end == len(ts)}, reverse=True)
