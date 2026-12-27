# Saangapi

Saangapi reads times and dates written in Swahili, and writes them. It works in Python and in JavaScript, without other packages.

*Saa ngapi?* is Swahili for "what time is it?"

```python
from saangapi import when

when("Mkutano ni kesho saa tatu asubuhi").at     # tomorrow at 9:00
```

```js
import { when } from "saangapi";

when("Mkutano ni kesho saa tatu asubuhi").options[0].at     // "2026-12-28T09:00"
```

It is meant for chatbots, reminder and booking services, USSD and SMS menus, calendars, and anything else that has to understand when somebody means.

## Why Swahili times go wrong

**The clock starts at seven in the morning.** *Saa moja*, hour one, is 7:00. *Saa tatu asubuhi* is 9:00, although *tatu* means three.

**Digits are written on two clocks.** Some people write `saa 3 usiku` and mean *saa tatu*, 21:00. Others think of the international clock and mean 3:00. Often only one reading is possible, because nobody calls two in the morning *asubuhi*. Sometimes both are:

| Written | asubuhi | mchana | jioni | usiku |
|---|---|---|---|---|
| `saa 1` | 7:00 | 13:00 | 19:00 | 19:00 or 1:00 |
| `saa 2` | 8:00 | 14:00 | 20:00 | 20:00 or 2:00 |
| `saa 3` | 9:00 | 15:00 | 15:00 or 21:00 | 21:00 or 3:00 |
| `saa 4` | 10:00 | 10:00 or 16:00 | 16:00 | 22:00 or 4:00 |
| `saa 5` | 11:00 or 5:00 | 11:00 | 17:00 | 23:00 or 5:00 |
| `saa 6` | 6:00 | 12:00 | 18:00 | 0:00 |
| `saa 7` | 7:00 | 13:00 | 19:00 | 19:00 or 1:00 |
| `saa 8` | 8:00 | 14:00 | 20:00 | 20:00 or 2:00 |
| `saa 9` | 9:00 | 15:00 | 15:00 | 21:00 or 3:00 |
| `saa 10` | 10:00 or 4:00 | 16:00 | 16:00 | 22:00 or 4:00 |
| `saa 11` | 11:00 or 5:00 | 17:00 or 11:00 | 17:00 | 23:00 or 5:00 |
| `saa 12` | 6:00 | 12:00 | 18:00 | 0:00 |

**The night belongs to two dates.** *Leo saa saba usiku*, today at one in the night, can be last night or tonight.

A program that picks one reading silently will sooner or later send somebody to the clinic at the wrong hour. Saangapi gives all readings, the likeliest first, says whether it is `sure`, and can write the question that settles it:

```python
from datetime import datetime
from saangapi import ask, when

now = datetime(2026, 12, 27, 6, 0)
found = when("Nitafika kesho saa 5 asubuhi", now)

found.sure                       # False
[o.at for o in found.options]    # 28 December at 11:00, 28 December at 5:00
ask(found, now)
# "Unamaanisha kesho saa tano asubuhi (11:00) au kesho saa kumi na moja alfajiri (5:00)?"
```

## Install

```sh
pip install git+https://github.com/DrOgeed/saangapi      # Python 3.9 or newer
npm install github:DrOgeed/saangapi                      # Node 18 or newer, and browsers
```

Or try it on the command line:

```
$ saangapi --now 2026-12-27T06:00 "Tukutane Jumanne saa nne asubuhi, kwa saa mbili"
Jumanne saa nne asubuhi: 2026-12-29 10:00
kwa saa mbili: 2 hours
```

## Functions

| Python | JavaScript | Gives |
|---|---|---|
| `find(text, now, prefer)` | `find(text, now, { prefer })` | Every time, date and length of time in a text |
| `when(text, now, prefer)` | `when(text, now, { prefer })` | The one moment a short message is about, or nothing |
| `ask(found, now)` | `ask(found, now)` | A question in Swahili when there is doubt, otherwise `""` |
| `say(at, now, digits)` | `say(at, now, { digits })` | "kesho saa tatu asubuhi" |
| `say_time(at)`, `say_date(at, now)` | `sayTime(at)`, `sayDate(at, now)` | One of the two |
| `numbers(text)` | `numbers(text)` | What a number in words can mean: "elfu tano" is `[5000]` |

`now` is the local time to count from. Leave it out for the present. `prefer` is `"future"` for plans, which is the default, or `"past"` for reports: *Ijumaa* is then last Friday.

What `find` and `when` give back:

| Python | JavaScript | Meaning |
|---|---|---|
| `text`, `start`, `end` | the same | The phrase and where it stands |
| `kind` | `kind` | `"moment"` or `"length"` |
| `options` | `options` | The readings, the likeliest first. Each has `at`, `until`, `grain` (`minute`, `part`, `day`, `week`, `month`, `year`) and `clock` |
| `sure` | `sure` | There is one reading only |
| `clash` | `clash` | The weekday does not fit the date, as in *Jumatatu tarehe 5 Januari 2027*, a Tuesday |
| `has_date`, `has_time` | `hasDate`, `hasTime` | What the text says. Without a date, the next such time after `now` is given |
| `length` | `length` | `{"hour": 2}` for *kwa saa mbili* |

Times are `datetime` objects in Python, with the time zone of `now` if it has one. In JavaScript they are local times as text, such as `"2026-12-28T09:00"`, which `new Date()` accepts. A date that does not exist, such as 31 February, has no options.

## What it reads

- Clock times: *saa mbili na nusu asubuhi*, *saa tatu kasorobo*, *saa nne kasoro dakika tano*, *saa kumi na dakika ishirini jioni*, *saa 2:30 usiku*, *14:30*, *8 pm* after *saa*
- Parts of the day: *alfajiri*, *asubuhi*, *adhuhuri*, *mchana*, *alasiri*, *jioni*, *magharibi*, *usiku*, *usiku wa manane*, *usiku wa kuamkia Jumatatu*
- Days: *juzi*, *jana*, *leo*, *kesho*, *kesho kutwa*, *Ijumaa ijayo*, *Jumatano ya wiki ijayo*
- Dates: *tarehe 5 Januari 2027*, *tarehe tano mwezi wa kwanza*, *tarehe mosi Juni*, *5/1/2027* (day first), *2027-01-05*, *mwezi ujao*, *mwaka jana*
- Counted from now: *baada ya siku tatu*, *dakika kumi zilizopita*, *miezi miwili ijayo*
- Ranges: *saa mbili hadi saa nne asubuhi*, *saa 2 hadi 4 asubuhi*, *kati ya saa tano na saa saba mchana*
- Lengths: *kwa saa mbili*, *masaa mawili na nusu*, *dakika 30*

A time takes the day from its sentence. In "Kesho tutakutana Kisumu saa nne asubuhi" the meeting is tomorrow.

It does not read repetition (*kila Jumatatu* is read as one Monday), *mwisho wa mwezi*, *wikendi*, holidays by name, or English. Seconds are read and dropped.

## Numbers have two readings too

*Elfu ishirini na tano* is 25,000, and it is also 20 thousand and five. For money that matters, so `numbers` gives both:

```python
numbers("elfu ishirini na tano")     # [25000, 20005]
numbers("elfu mbili mia tano")       # [2500]
```

## Choices that were made

These could have gone another way. Tell us in an issue if they are wrong where you live.

- *Usiku* with digits: the evening comes before the small hours, because more is planned for 21:00 than for 3:00. Both are always given.
- *Ijumaa ijayo* is the next Friday to come, not the Friday of next week. *Ijumaa ya wiki ijayo* is that one.
- *Jumapili*, said on a Sunday, is today or in a week.
- A week starts on Monday.
- *Baada ya saa mbili* is in two hours or after eight o'clock.
- When Saangapi writes a time between midnight and four, it says *usiku wa kuamkia* and the day, because *leo saa saba usiku* could be misread.

## How it was tested

- [tests/published.json](tests/published.json) holds 77 phrases with their times, as published by six teaching sites, the University of Kansas and Baylor University among them. Saangapi's first reading is right for all 77. It is sure of the 66 that name a part of the day, and gives two readings for the other 11. `dateparser` 1.5.1, which accepts Swahili as a language, got none of them right. Lines were left out where a page gives no clock time or has a slip of its own, such as 3:45 for *saa nne kasoro robo*.
- [tests/vectors.json](tests/vectors.json) holds hand-checked expectations for everything listed above. Python and JavaScript run the same file.
- Every minute of the day, on 36 days in three different years, was written and read back. All 51,840 came back as the same moment, and as sure.
- [tests/fuzz.py](tests/fuzz.py) makes random texts and compares the two versions. In the last 200,000 texts, with 400,000 phrases in them, they did not differ once.

The teaching sites use textbook Swahili. Saangapi has not been measured on a large set of real messages, and spoken forms, Sheng and spelling mistakes are not covered. Examples that go wrong are welcome in the issues.

## Development

```sh
git clone https://github.com/DrOgeed/saangapi && cd saangapi
pip install -e ".[test]"
pytest                        # Python
npm test                      # JavaScript
python tests/fuzz.py 20000 1  # both, compared
```

[python/saangapi/reading.py](python/saangapi/reading.py) and [js/reading.js](js/reading.js) have the same functions in the same order. A change to one belongs in the other, and `fuzz.py` notices when it is missing.

## Licence

Free for personal, research, educational and other noncommercial use under the [PolyForm Noncommercial License](LICENSE.md). To use it in or for a business, open an issue to ask for a commercial licence.
