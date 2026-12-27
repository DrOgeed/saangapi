"""Makes random phrases and checks that Python and JavaScript agree on them.

    python tests/fuzz.py 20000 1     (how many, and the seed)
"""
import json
import random
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "python"))

from saangapi import ask, find, numbers, say, words  # noqa: E402
from saangapi.cli import plain  # noqa: E402

GLUE = ["na", "ya", "za", "wa", "wa", "hadi", "mpaka", "kati ya", "saa", "saa", "saa", "tarehe", "tarehe", "mwezi", "mwaka", "wiki", "siku", "baada ya", "kwa", "muda wa", "kwa muda wa",
        "ndani ya", "dakika", "kasoro", "robo", "nusu", "unusu", "kasorobo", "kamili", "hivi", "sasa hivi", "saa hii", "usiku wa kuamkia", "usiku wa manane", "kuamkia", "manane", "mapema",
        ",", ".", "?", "-", ":", "/", "am", "pm", "a.m.", "kutwa", "kesho kutwa", "mkutano", "tutakutana", "ni", "baadaye", "u", "\n", "hrs", "na sekunde", "kila", "wiki ijayo", "mwakani"]


def pieces(rnd):
    n = lambda a, b: str(rnd.randint(a, b))
    w = lambda d: rnd.choice(list(d))
    hour = rnd.choice(words.HOUR_NAMES[1:])
    return rnd.choice([
        lambda: f"saa {hour}", lambda: f"saa {hour} na robo", lambda: f"saa {hour} na nusu", lambda: f"saa {hour} kasorobo", lambda: f"saa {hour} kasoro dakika {n(1, 40)}",
        lambda: f"saa {n(0, 25)}", lambda: f"saa {n(0, 13)}:{rnd.randint(0, 61):02d}", lambda: f"{rnd.randint(0, 24):02d}:{rnd.randint(0, 59):02d}", lambda: f"saa {n(1, 12)}.{rnd.randint(0, 59):02d}",
        lambda: f"{n(1, 12)}:{rnd.randint(0, 59):02d} {rnd.choice(['am', 'pm', w(words.PARTS)])}",
        lambda: w(words.PARTS), lambda: w(words.PARTS), lambda: w(words.PARTS) + " " + w(words.THIS), lambda: w(words.DAYS), lambda: w(words.WEEKDAYS),
        lambda: w(words.WEEKDAYS) + " " + w(words.NEXT | words.LAST | words.THIS), lambda: f"tarehe {n(1, 32)}", lambda: f"tarehe {n(1, 31)} {w(words.MONTHS)}",
        lambda: f"tarehe {n(1, 31)} {w(words.MONTHS)} {n(2024, 2030)}", lambda: f"{n(1, 31)}/{n(1, 13)}/{n(2024, 2030)}", lambda: f"{n(28, 31)}/{n(1, 12)}/{rnd.choice([n(0, 99), n(900, 9999)])}", lambda: f"tarehe {n(1, 31)}/{n(1, 12)}", lambda: f"{n(2024, 2030)}-{rnd.randint(1, 12):02d}-{rnd.randint(1, 31):02d}",
        lambda: f"tarehe {w(words.TENS)} na {w(words.PLAIN_UNITS)} mwezi wa {rnd.choice([w(words.PLAIN_UNITS), w(words.ORDINALS), n(1, 13)])}",
        lambda: f"{w(words.LENGTHS)} {rnd.choice([w(words.UNITS), n(1, 90)])} {rnd.choice(['', w(words.NEXT), w(words.LAST), 'na nusu'])}",
        lambda: f"baada ya {w(words.LENGTHS)} {rnd.choice([w(words.UNITS), n(1, 90), n(1, 12000)])}", lambda: f"mwezi {w(words.NEXT | words.LAST | words.THIS)}", lambda: w(words.MONTHS), lambda: w(words.UNITS), lambda: w(words.TENS), lambda: n(0, 2100),
        lambda: rnd.choice(GLUE), lambda: rnd.choice(GLUE), lambda: rnd.choice(GLUE),
    ])()


def number(rnd):
    return " ".join(rnd.choice([*words.UNITS, *words.TENS, *words.SCALES, *words.SCALES, *words.SCALES, "na", "na", "na", "nusu", str(rnd.randint(1, 999))]) for _ in range(rnd.randint(1, 6)))


def case(rnd):
    now = datetime(rnd.randint(2024, 2029), 1, 1) + timedelta(minutes=rnd.randrange(366 * 24 * 60), seconds=rnd.randrange(60))
    return {"text": " ".join(pieces(rnd) for _ in range(rnd.randint(1, 6))), "now": now.isoformat(), "prefer": rnd.choice(["future", "future", "past"]), "number": number(rnd)}


def answer(c):
    now = datetime.fromisoformat(c["now"])
    found = find(c["text"], now, c["prefer"])
    return {"found": [plain(f) for f in found], "ask": [ask(f, now) for f in found], "say": [say(o.at, now, True) for f in found for o in f.options], "numbers": numbers(c["number"])}


JS = """
import { ask, find, numbers, say } from "./js/index.js";
let text = "";
for await (const part of process.stdin) text += part;
const answer = c => {
  const found = find(c.text, c.now, { prefer: c.prefer });
  return { found, ask: found.map(f => ask(f, c.now)), say: found.flatMap(f => f.options.map(o => say(o.at, c.now, { digits: true }))), numbers: numbers(c.number) };
};
process.stdout.write(JSON.stringify(JSON.parse(text).map(answer)));
"""


def main(count: int, seed: int) -> int:
    rnd = random.Random(seed)
    cases = [case(rnd) for _ in range(count)]
    out = subprocess.run(["node", "--input-type=module", "-e", JS], input=json.dumps(cases), capture_output=True, text=True, cwd=ROOT, encoding="utf-8")
    if out.returncode:
        print(out.stderr)
        return 1
    wrong, phrases = 0, 0
    for c, theirs in zip(cases, json.loads(out.stdout)):
        ours = json.loads(json.dumps(answer(c)))
        phrases += len(ours["found"])
        if ours != theirs:
            wrong += 1
            if wrong <= 5:
                print(json.dumps(c, ensure_ascii=False))
                for key in ours:
                    if ours[key] != theirs[key]:
                        print("  python    ", key, json.dumps(ours[key], ensure_ascii=False)[:900])
                        print("  javascript", key, json.dumps(theirs[key], ensure_ascii=False)[:900])
    print(f"{count} texts with {phrases} times and dates in them, {wrong} read differently")
    return bool(wrong)


if __name__ == "__main__":
    sys.exit(main(*map(int, (sys.argv[1:] + ["5000", "1"][len(sys.argv) - 1:]))))
