// Finds times, dates and lengths of time in Swahili text.
//
// Two things make Swahili times easy to get wrong. The clock starts at seven
// in the morning, so "saa mbili asubuhi" is 8:00. And people who write digits
// use that clock or the international one, so "saa 3 usiku" is 21:00 for one
// writer and 3:00 for the next. Where a phrase has more than one reading, all
// of them are returned and `sure` is false.
//
// This is python/saangapi/reading.py in JavaScript, function by function.
import { at, isDigits, joined, own, readings, tokens } from "./numbers.js";
import { DAYS, LAST, LENGTHS, MONTHS, NEXT, ORDINALS, PARTS, PLAIN_UNITS, QUARTER_TO, THIS, WEEKDAYS } from "./words.js";

const MINUTE = 60000, HOUR = 60 * MINUTE, DAY = 24 * HOUR;

// Local times are kept as Dates whose UTC fields hold the local clock, so that
// the time zone of the computer cannot interfere.
export function local(now) {
  if (typeof now === "string") {
    const m = /^(\d{4})-(\d\d)-(\d\d)(?:[T ](\d\d):(\d\d)(?::(\d\d))?)?/.exec(now);
    if (!m) throw new RangeError(`not a time: ${now}`);
    return new Date(Date.UTC(+m[1], m[2] - 1, +m[3], +(m[4] || 0), +(m[5] || 0), +(m[6] || 0)));
  }
  const d = now ?? new Date();
  return new Date(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate(), d.getHours(), d.getMinutes(), d.getSeconds()));
}
const plus = (date, ms) => new Date(+date + ms);
export const midnight = date => new Date(Math.floor(+date / DAY) * DAY);
export const weekdayOf = date => (date.getUTCDay() + 6) % 7;
const iso = date => date.toISOString().slice(0, 16);

const option = (from, until, grain, clock = "") => ({ at: from, until, grain, clock });
const inside = (a, min, max) => a >= min && a <= max;

// Reading single pieces. Each takes a position and gives [next position, value]
// or null.

// The longest whole number from least to most.
function small(ts, i, most, least = 1) {
  const fits = readings(ts, i, most + 1).filter(([, v]) => v >= least && Number.isInteger(v));
  return fits.length ? fits.reduce((a, b) => b[0] > a[0] || (b[0] === a[0] && b[1] > a[1]) ? b : a) : null;
}

function hourWord(ts, i) {
  if (at(ts, i) === "kumi") {
    if (at(ts, i + 1) === "na" && ["moja", "mbili"].includes(at(ts, i + 2))) return [i + 3, 10 + PLAIN_UNITS[at(ts, i + 2)]];
    return [i + 1, 10];
  }
  const unit = own(PLAIN_UNITS, at(ts, i));
  return unit ? [i + 1, unit] : null;
}

// am or pm, also written a.m.
function halfDay(ts, i) {
  if (["am", "pm"].includes(at(ts, i))) return [i + 1, at(ts, i)];
  if (["a", "p"].includes(at(ts, i)) && at(ts, i + 1) === "." && at(ts, i + 2) === "m" && joined(ts, i + 2)) return [i + 3 + (at(ts, i + 3) === "."), at(ts, i) + "m"];
  return null;
}

// Words after a time that change nothing here: seconds, kamili, hivi.
function trail(ts, k) {
  if (at(ts, k) === "na" && at(ts, k + 1) === "sekunde" && small(ts, k + 2, 59)) k = small(ts, k + 2, 59)[0];
  while (["kamili", "hivi"].includes(at(ts, k))) k++;
  return k;
}

// implied: the second time in "saa 2 hadi 4", which needs no "saa".
function clock(ts, i, implied = false) {
  const said = at(ts, i) === "saa" || implied, j = at(ts, i) === "saa" ? i + 1 : i, word = at(ts, j);
  let found, written;
  if (isDigits(word)) {
    let hour = Number(word), minute = 0, k = j + 1, exact = false;
    if ((at(ts, k) === ":" || (said && at(ts, k) === ".")) && joined(ts, k) && isDigits(at(ts, k + 1)) && joined(ts, k + 1) && at(ts, k + 1).length === 2) {
      minute = Number(at(ts, k + 1));
      k += 2;
      exact = true;
      if (at(ts, k) === ":" && joined(ts, k) && isDigits(at(ts, k + 1)) && joined(ts, k + 1)) k += 2; // seconds
    } else if (said && word.length === 4) {
      [hour, minute, exact] = [Number(word.slice(0, 2)), Number(word.slice(2)), true];
    }
    if ((word.length > 2 && !(said && word.length === 4)) || hour > 24 || minute > 59 || (hour === 24 && minute)) return null;
    const half = halfDay(ts, k);
    if (half && inside(hour, 1, 12)) return [half[0], { hour, shift: minute, written: half[1] }];
    const hrs = ["hrs", "hours"].includes(at(ts, k));
    // Two digits before the colon, or an hour beyond 12, is the 24 hour clock.
    const full = hour > 12 || hour === 0 || (exact && word[0] === "0") || (exact && !said && word.length === 2) || hrs;
    const named = own(PARTS, at(ts, k)) || (["ya", "za"].includes(at(ts, k)) && own(PARTS, at(ts, k + 1)));
    if (!said && !(full && exact) && !named) return null;
    if (!said && !exact) return null;
    if (full) return [k + hrs, { hour: hour % 24, shift: minute, written: "24" }];
    if (exact) return [trail(ts, k), { hour, shift: minute, written: "digits" }];
    [found, written] = [[k, hour], "digits"];
  } else {
    [found, written] = [said ? hourWord(ts, j) : null, "words"];
  }
  if (!found) return null;
  let [k, hour] = found, shift = 0;
  const next = at(ts, k + 1), skip = k + 1 + (next === "dakika");
  if (["unusu", "nusu"].includes(at(ts, k))) [k, shift] = [k + 1, 30];
  else if (["na", "u"].includes(at(ts, k)) && next === "nusu") [k, shift] = [k + 2, 30];
  else if (at(ts, k) === "na" && next === "robo") [k, shift] = at(ts, k + 2) === "tatu" ? [k + 3, 45] : [k + 2, 15];
  else if (at(ts, k) === "na" && next === "dakika" && small(ts, k + 2, 59)) [k, shift] = small(ts, k + 2, 59);
  else if (QUARTER_TO.has(at(ts, k))) [k, shift] = [k + 1, -15];
  else if (at(ts, k) === "kasoro" && next === "robo") [k, shift] = [k + 2, -15];
  else if (at(ts, k) === "kasoro" && small(ts, skip, 59)) {
    [k, shift] = small(ts, skip, 59);
    shift = -shift;
  }
  return [trail(ts, k), { hour, shift, written }];
}

// [next, unit, number] for "siku tatu", "nusu saa", "wiki 2 na nusu"
function quantity(ts, i) {
  if (["nusu", "robo"].includes(at(ts, i)) && at(ts, i + 1) === "saa") return [i + 2, "minute", at(ts, i) === "nusu" ? 30 : 15];
  const unit = own(LENGTHS, at(ts, i)), found = unit && small(ts, i + 1, 9999);
  if (!found) return null;
  const [k, n] = found, next = at(ts, k + 1);
  if (at(ts, k) === "na" && ["nusu", "robo"].includes(next) && ["hour", "minute"].includes(unit)) {
    return [k + 2, unit === "hour" ? "minute" : "second", n * 60 + (next === "nusu" ? 30 : 15)];
  }
  if (at(ts, k) === "na" && next === "dakika" && unit === "hour" && small(ts, k + 2, 59)) {
    const [end, more] = small(ts, k + 2, 59);
    return [end, "minute", n * 60 + more];
  }
  return [k, unit, n];
}

// Working out dates. A date is {days: [[first day, day after the last, grain]], weekday}.

const oneDay = day => [day, plus(day, DAY), "day"];
const only = day => ({ days: day ? [oneDay(day)] : [], weekday: null }); // no day at all for 31 February

// Months counted on from January, so month 13 is January a year later.
function monthStart(year, month) {
  const d = new Date(0);
  d.setUTCFullYear(year, month - 1, 1);
  return d;
}
const monthSpan = (year, month) => [monthStart(year, month), monthStart(year, month + 1), "month"];

function calendarDay(year, month, day) {
  const first = monthStart(year, month), found = plus(first, (day - 1) * DAY);
  return day >= 1 && found.getUTCMonth() === first.getUTCMonth() ? found : null;
}

// now, n units later. The 31st becomes the 30th where it has to.
function move(now, unit, n) {
  let out;
  if (unit === "month" || unit === "year") {
    const first = monthStart(now.getUTCFullYear(), now.getUTCMonth() + 1 + n * (unit === "year" ? 12 : 1));
    const last = plus(monthStart(first.getUTCFullYear(), first.getUTCMonth() + 2), -DAY).getUTCDate();
    out = plus(first, (Math.min(now.getUTCDate(), last) - 1) * DAY + (+now - +midnight(now)));
  } else {
    out = plus(now, n * { second: 1000, minute: MINUTE, hour: HOUR, day: DAY, week: 7 * DAY }[unit]);
  }
  return inside(out.getUTCFullYear(), 1000, 9000) ? out : null;
}

function direction(ts, i) {
  const word = at(ts, i);
  return NEXT.has(word) ? 1 : LAST.has(word) ? -1 : THIS.has(word) ? 0 : null;
}

// An optional year: "2027", "mwaka 2027", "mwaka wa elfu mbili ...", "mwaka ujao".
function yearAfter(ts, i, now) {
  let j = i + (at(ts, i) === ",");
  const year = now.getUTCFullYear();
  if (at(ts, j) === "mwaka") {
    j += 1 + (at(ts, j + 1) === "wa");
    const turn = direction(ts, j) ?? (at(ts, j) === "jana" ? -1 : null);
    return turn !== null ? [j + 1, year + turn] : small(ts, j, 2199, 1900);
  }
  if (at(ts, j) === "mwakani") return [j + 1, year + 1];
  return at(ts, j).length === 4 && isDigits(at(ts, j)) && inside(Number(at(ts, j)), 1900, 2199) ? [j + 1, Number(at(ts, j))] : null;
}

// A month: "Januari", "mwezi wa kwanza", "mwezi wa 3", "mwezi ujao".
// Gives [next, month, year or null].
function monthAfter(ts, i, now) {
  let j = i + (at(ts, i) === ",");
  if (["ya", "wa"].includes(at(ts, j)) && (at(ts, j + 1) === "mwezi" || own(MONTHS, at(ts, j + 1)))) j++;
  if (own(MONTHS, at(ts, j))) return [j + 1, MONTHS[at(ts, j)], null];
  if (at(ts, j) !== "mwezi") return null;
  const turn = direction(ts, j + 1);
  if (turn !== null) {
    const first = monthStart(now.getUTCFullYear(), now.getUTCMonth() + 1 + turn);
    return [j + 2, first.getUTCMonth() + 1, first.getUTCFullYear()];
  }
  j += 1 + (at(ts, j + 1) === "wa");
  if (own(MONTHS, at(ts, j))) return [j + 1, MONTHS[at(ts, j)], null];
  if (own(ORDINALS, at(ts, j))) return [j + 1, ORDINALS[at(ts, j)], null];
  const found = small(ts, j, 12);
  return found ? [...found, null] : null;
}

// The first candidate that is not over yet, or for the past the last one that
// has begun.
function nearest(make, now, prefer, from, to) {
  const today = +midnight(now), found = [];
  for (let n = from; n < to; n++) found.push(make(n));
  const days = found.filter(Boolean);
  return (prefer === "past" ? days.reverse().find(d => +d <= today) : days.find(d => +d >= today)) ?? null;
}

// The rest of "tarehe 5 ...": a month and a year, both optional.
function dayAndMonth(ts, k, day, now, prefer, month = null) {
  const thisYear = now.getUTCFullYear();
  let year;
  if (month === null) {
    const found = monthAfter(ts, k, now);
    if (!found) {
      const near = nearest(n => calendarDay(thisYear, now.getUTCMonth() + 1 + n, day), now, prefer, -12, 13);
      return near ? [k, only(near)] : null;
    }
    [k, month, year] = found;
    if (year) return [k, only(calendarDay(year, month, day))];
  }
  const found = yearAfter(ts, k, now);
  if (found) return [found[0], only(calendarDay(found[1], month, day))];
  return [k, only(nearest(n => calendarDay(thisYear + n, month, day), now, prefer, -8, 9))];
}

// 2027-01-05, 5/1/2027, 5.1.2027 and, after "tarehe", 5/1.
function numericDate(ts, i, now, prefer, alone) {
  const first = at(ts, i), mark = at(ts, i + 1), second = at(ts, i + 2);
  if (!isDigits(first) || !["/", "-", "."].includes(mark) || !joined(ts, i + 1)) return null;
  if (!isDigits(second) || second.length > 2 || !joined(ts, i + 2)) return null;
  const third = at(ts, i + 3) === mark && joined(ts, i + 3) && joined(ts, i + 4) ? at(ts, i + 4) : "", b = Number(second);
  if (isDigits(third)) {
    let year, day;
    if (first.length === 4 && third.length <= 2) [year, day] = [Number(first), Number(third)];
    else if (first.length <= 2 && [2, 4].includes(third.length)) [year, day] = [Number(third) + (third.length === 2 ? 2000 : 0), Number(first)];
    else return null;
    return inside(b, 1, 12) && inside(day, 1, 31) && inside(year, 1000, 9000) ? [i + 5, only(calendarDay(year, b, day))] : null;
  }
  if (alone || mark === "." || first.length > 2 || !inside(b, 1, 12)) return null;
  return dayAndMonth(ts, i + 3, Number(first), now, prefer, b);
}

function date(ts, i, now, prefer) {
  const word = at(ts, i), today = midnight(now), year = now.getUTCFullYear();
  if (own(DAYS, word) !== undefined) {
    if (word === "kesho" && at(ts, i + 1) === "kutwa") return [i + 2, only(plus(today, 2 * DAY))];
    return [i + 1, only(plus(today, DAYS[word] * DAY))];
  }
  if (own(WEEKDAYS, word) !== undefined) {
    const weekday = WEEKDAYS[word], ahead = (weekday - weekdayOf(now) + 7) % 7, turn = direction(ts, i + 1);
    const days = turn === 1 ? [ahead || 7] : turn === -1 ? [ahead - 7] : turn === 0 ? [ahead]
      : prefer === "past" ? (ahead ? [ahead - 7] : [0, -7]) : (ahead ? [ahead] : [0, 7]);
    return [i + 1 + (turn !== null), { days: days.map(d => oneDay(plus(today, d * DAY))), weekday }];
  }
  if (word === "tarehe") {
    const found = numericDate(ts, i + 1, now, prefer, false);
    if (found) return found;
    const named = own(ORDINALS, at(ts, i + 1)), day = named ? [i + 2, named] : small(ts, i + 1, 31);
    return day ? dayAndMonth(ts, day[0], day[1], now, prefer) : null;
  }
  if (isDigits(word)) {
    const found = numericDate(ts, i, now, prefer, true);
    if (found) return found;
    const month = word.length <= 2 && inside(Number(word), 1, 31) && at(ts, i + 1) !== "," ? monthAfter(ts, i + 1, now) : null;
    return month && !month[2] ? dayAndMonth(ts, month[0], Number(word), now, prefer, month[1]) : null;
  }
  if (word === "wiki" || word === "juma") {
    const turn = direction(ts, i + 1) ?? (at(ts, i + 1) === "jana" ? -1 : null);
    if (turn === null) return null;
    const monday = plus(today, (7 * turn - weekdayOf(now)) * DAY);
    return [i + 2, { days: [[monday, plus(monday, 7 * DAY), "week"]], weekday: null }];
  }
  if (word === "mwakani" || word === "mwaka") {
    const found = yearAfter(ts, i, now);
    return found ? [found[0], { days: [[monthStart(found[1], 1), monthStart(found[1] + 1, 1), "year"]], weekday: null }] : null;
  }
  const found = own(MONTHS, word) || word === "mwezi" ? monthAfter(ts, i, now) : null;
  if (!found) return null;
  let [k, month, known] = found;
  const next = at(ts, k);
  if (own(MONTHS, word) && isDigits(next) && next.length <= 2 && inside(Number(next), 1, 31) && ![":", "."].includes(at(ts, k + 1))) {
    return dayAndMonth(ts, k + 1, Number(next), now, prefer, month); // "Januari 5, 2027"
  }
  if (next === "tarehe" && small(ts, k + 1, 31)) { // "mwezi wa kwanza tarehe 5"
    const [end, day] = small(ts, k + 1, 31);
    return known ? [end, only(calendarDay(known, month, day))] : dayAndMonth(ts, end, day, now, prefer, month);
  }
  const after = known ? null : yearAfter(ts, k, now);
  if (after) [k, known] = after;
  if (!known) known = nearest(n => monthStart(year + n, month), monthStart(year, now.getUTCMonth() + 1), prefer, -1, 2).getUTCFullYear();
  return [k, { days: [monthSpan(known, month)], weekday: null }];
}

// Times counted from now: "baada ya siku tatu", "dakika kumi zilizopita".
// Gives [next, options, whether it is a clock time].
function shifted(ts, i, now) {
  const floor = d => new Date(Math.floor(+d / MINUTE) * MINUTE);
  if ((at(ts, i) === "sasa" && at(ts, i + 1) === "hivi") || (at(ts, i) === "saa" && ["hii", "hizi"].includes(at(ts, i + 1)))) {
    return [i + 2, [option(floor(now), plus(floor(now), MINUTE), "minute")], true];
  }
  const after = at(ts, i) === "baada" && at(ts, i + 1) === "ya", found = quantity(ts, after ? i + 2 : i);
  if (!found) return null;
  let [k, unit, n] = found, turn = after ? 1 : direction(ts, k);
  if (!after) {
    if (turn === null && at(ts, k) === "baadaye") turn = 1;
    if (!turn) return null;
    k++;
  }
  const moved = move(now, unit, n * turn);
  if (!moved) return null;
  if (unit === "second") return [k, [option(moved, plus(moved, MINUTE), "minute")], true];
  if (unit === "minute" || unit === "hour") return [k, [option(floor(moved), plus(floor(moved), MINUTE), "minute")], true];
  return [k, [option(...oneDay(midnight(moved)))], false];
}

// Putting the pieces together.

const FILLERS = new Set([",", "ya", "za", "wa", "siku", "mnamo", "majira", "wakati", "katika"]);
const allDays = found => found.days.every(d => d[2] === "day");

// The day after "usiku wa kuamkia", perhaps with its date: "Jumatatu tarehe 28".
function eveOf(ts, i, now, prefer) {
  const found = date(ts, at(ts, i) === "siku" && at(ts, i + 1) === "ya" ? i + 2 : i, now, prefer);
  if (!found || !allDays(found[1])) return null;
  if (found[1].weekday !== null) {
    const more = date(ts, found[0] + (at(ts, found[0]) === ","), now, prefer);
    if (more && more[1].weekday === null && allDays(more[1])) return [more[0], { days: more[1].days, weekday: found[1].weekday }];
  }
  return found;
}

// [next, {part, deep, eve, today}]
function part(ts, i, now, prefer) {
  const name = at(ts, i);
  if (!own(PARTS, name)) return null;
  let k = i + 1, deep = false, eve = null;
  if (name === "asubuhi" && at(ts, k) === "na" && at(ts, k + 1) === "mapema") k += 2;
  if (name === "usiku" && at(ts, k) === "wa" && at(ts, k + 1) === "manane") [k, deep] = [k + 2, true];
  if (name === "usiku" && ["wa", "ya"].includes(at(ts, k)) && at(ts, k + 1) === "kuamkia") {
    const found = eveOf(ts, k + 2, now, prefer);
    if (found) [k, eve] = found;
  }
  const today = direction(ts, k) === 0;
  return [k + today, { part: name, deep, eve, today }];
}

// The longest phrase that starts at i: [next, parts]
function collect(ts, i, now, prefer, implied = false) {
  const parts = { date: null, weekday: null, clock: null, part: "", today: false, deep: false, eve: null };
  let end = null, k = i;
  while (k < ts.length) {
    let found = null;
    if (!parts.clock && (found = clock(ts, k, implied && k === i))) parts.clock = found[1];
    if (!found && !parts.part && (found = part(ts, k, now, prefer))) Object.assign(parts, found[1]);
    if (!found) {
      const piece = date(ts, k, now, prefer), slot = piece && (piece[1].weekday !== null ? "weekday" : "date");
      if (piece && !parts[slot]) {
        found = piece;
        parts[slot] = piece[1];
      }
    }
    if (found) k = end = found[0];
    else if (end !== null && FILLERS.has(at(ts, k))) k++;
    else break;
  }
  if (end === null || !(parts.clock || parts.date || parts.weekday || (parts.part && (parts.today || parts.eve)))) return null;
  return [end, parts];
}

const isNight = minute => !(minute >= 6 * 60 && minute < 19 * 60);
const sortBy = (list, key) => list.map(x => [key(x), x]).sort(([a], [b]) => {
  const n = a.findIndex((v, i) => v !== b[i]);
  return n < 0 ? 0 : a[n] < b[n] ? -1 : 1;
}).map(([, x]) => x);

// The minutes of the day a clock time can mean, the likeliest first.
function hours(c, name, deep) {
  const wrap = m => ((m % 1440) + 1440) % 1440;
  if (["24", "am", "pm"].includes(c.written)) {
    const hour = c.written === "24" ? c.hour : c.hour % 12 + (c.written === "pm" ? 12 : 0);
    return [[wrap(hour * 60 + c.shift), "international"]];
  }
  const every = [];
  for (const [which, add] of [["swahili", 6], ...(c.written === "digits" ? [["international", 0]] : [])]) {
    for (const half of [0, 720]) every.push([wrap((c.hour + add) * 60 + half + c.shift), which]);
  }
  if (!name) return sortBy(every, x => [isNight(x[0]), x[1] !== "swahili", x[0]]);
  const fits = (minute, span) => {
    const [first, end] = deep ? [0, 5.5] : span;
    return [minute, minute + 1440].some(m => m >= first * 60 && m < end * 60);
  };
  const [first, end, loose, strict] = PARTS[name];
  const good = every.filter(x => fits(x[0], x[1] === "swahili" ? loose : strict));
  if (!good.length) {
    // "saa tatu jioni" fits neither way, so offer the two that come closest.
    const away = minute => Math.min(...[minute - 1440, minute, minute + 1440].map(m => Math.max(first * 60 - m, m - end * 60, 0)));
    return sortBy(every, x => [away(x[0]), x[1] !== "swahili", x[0]]).slice(0, 2);
  }
  // Inside the usual hours first. At night, before midnight first: more things
  // are planned for nine in the evening than for three in the morning.
  return sortBy(good, x => [!fits(x[0], [first, end]), name === "usiku" && x[0] < 720, x[1] !== "swahili"]);
}

// {options, clash}
function resolve(p, now, prefer) {
  const today = midnight(now);
  let clash = false, days = (p.date ?? p.weekday)?.days ?? null;
  if (p.date && !p.date.days.length) return { options: [], clash };
  if (p.date && p.weekday) {
    const [first, , grain] = p.date.days[0], weekday = p.weekday.weekday;
    if (grain === "week") days = [oneDay(plus(first, weekday * DAY))];
    else if (grain === "day") clash = weekdayOf(first) !== weekday;
    else {
      const near = nearest(n => weekdayOf(plus(first, n * DAY)) === weekday ? plus(first, n * DAY) : null, new Date(Math.max(+first, +today)), "future", 0, 7);
      days = [oneDay(near ?? first)];
    }
  }
  if (!days && p.today) days = [oneDay(today)];
  if (p.eve) {
    days = p.eve.days;
    clash = p.eve.weekday !== null && days.some(([first]) => weekdayOf(first) !== p.eve.weekday);
  }
  let options = [];
  if (!p.clock) {
    for (const [first, end, grain] of days) {
      if (grain === "day" && p.part) {
        const [begin, stop] = PARTS[p.part];
        let spans = p.deep ? [[24, 29], [0, 5]] : [[begin, stop]];
        if (p.eve) spans = p.deep ? [[0, 5]] : [[begin - 24, stop - 24]];
        for (const [b, e] of spans) options.push(option(plus(first, b * HOUR), plus(first, e * HOUR), "part"));
      } else {
        options.push(option(first, end, grain));
      }
    }
    return { options, clash };
  }
  const times = hours(p.clock, p.part, p.deep);
  const minute = (day, m, which) => option(plus(day, m * MINUTE), plus(day, (m + 1) * MINUTE), "minute", which);
  if (!days) {
    for (const [m, which] of times) {
      const same = minute(today, m, which);
      if (prefer === "past") options.push(+same.at <= +now ? same : minute(plus(today, -DAY), m, which));
      else options.push(+same.until > +now ? same : minute(plus(today, DAY), m, which));
    }
    return { options, clash };
  }
  for (const [first, , grain] of days) {
    if (grain !== "day") continue;
    for (const [m, which] of times) {
      if (p.eve) options.push(minute(m >= 720 ? plus(first, -DAY) : first, m, which));
      // One in the morning belongs to the night that began the day before.
      else if (p.part === "usiku" && m < 300 && !["24", "am", "pm"].includes(p.clock.written)) options.push(minute(plus(first, DAY), m, which), minute(first, m, which));
      else options.push(minute(first, m, which));
    }
  }
  const off = o => prefer === "future" ? +o.at < +now : +o.at > +now;
  return { options: [...options.filter(o => !off(o)), ...options.filter(off)], clash };
}

function unique(options) {
  const seen = new Set();
  return options.filter(o => !seen.has(`${+o.at} ${+o.until}`) && seen.add(`${+o.at} ${+o.until}`));
}

// Whether what stands between two times makes them a range.
function ranged(ts, j, k, i) {
  const between = ts.slice(j, k).map(t => t.text).join(" ");
  return ["hadi", "mpaka", "-", "–"].includes(between) || (between === "na" && at(ts, i - 2) === "kati" && at(ts, i - 1) === "ya");
}

const moment = (options, has) => ({ kind: "moment", options: unique(options), length: {}, hasDate: false, hasTime: false, clash: false, ...has });

// [next, found, parts or null] for a phrase that starts exactly at i.
function firstAt(ts, i, now, prefer, implied) {
  const counted = shifted(ts, i, now), whole = collect(ts, i, now, prefer, implied);
  if (counted && (!whole || counted[0] >= whole[0])) {
    let [k, options, timed] = counted;
    // "baada ya saa mbili" is in two hours, or after eight o'clock.
    if (at(ts, i) === "baada" && at(ts, i + 2) === "saa") {
      const other = collect(ts, i + 2, now, prefer);
      if (other && other[0] > k) return null; // "baada ya saa mbili asubuhi": the time says it all
      if (other?.[1].clock) options = [...options, ...resolve(other[1], now, prefer).options];
    } else {
      const follow = timed ? null : collect(ts, k, now, prefer);
      if (follow && follow[1].clock && !follow[1].date && !follow[1].weekday) {
        // "baada ya siku tatu saa mbili asubuhi"
        const p = { ...follow[1], date: { days: [[options[0].at, options[0].until, "day"]], weekday: null } };
        return [follow[0], moment(resolve(p, now, prefer).options, { hasDate: true, hasTime: true }), p];
      }
    }
    return [k, moment(options, { hasDate: !timed, hasTime: timed }), null];
  }
  if (whole) {
    const [k, p] = whole, { options, clash } = resolve(p, now, prefer);
    if (options.length || p.date || p.eve) return [k, moment(options, { hasDate: Boolean(p.date || p.weekday || p.eve || p.today), hasTime: Boolean(p.clock), clash }), p];
  }
  return measured(ts, i);
}

// A length: "kwa saa mbili", "dakika 30", "masaa mawili".
function measured(ts, i) {
  let k = i, marked = false;
  if (at(ts, k) === "kwa") [k, marked] = [k + 1, true];
  else if (at(ts, k) === "ndani" && at(ts, k + 1) === "ya") [k, marked] = [k + 2, true];
  if (at(ts, k) === "muda" && at(ts, k + 1) === "wa") [k, marked] = [k + 2, true];
  const found = quantity(ts, k);
  // "saa mbili" alone is a time, and "siku moja" often means "once".
  if (!found || (!marked && (at(ts, k) === "saa" || (found[2] === 1 && ["siku", "mwaka"].includes(at(ts, k)))))) return null;
  return [found[0], { ...moment([]), kind: "length", length: { [found[1]]: found[2] } }, null];
}

const isDated = p => Boolean(p.date || p.weekday || p.eve || p.today);

// Lets times share what a sentence says only once.
function link(text, ts, out, pieces, now, prefer) {
  pieces.forEach((piece, n) => {
    const f = out[n];
    if (!piece[2] && f.hasDate && !f.hasTime) piece[2] = { date: { days: f.options.map(o => [o.at, o.until, o.grain]), weekday: null }, weekday: null, clock: null, part: "", today: false, deep: false, eve: null };
  });
  // Which sentence each phrase is in.
  const sentence = [0];
  for (let n = 1; n < out.length; n++) {
    const ends = ts.slice(pieces[n - 1][1], pieces[n][0]).some(t => [".", "!", "?", ";"].includes(t.text)) || text.slice(out[n - 1].start, out[n].start).includes("\n");
    sentence.push(sentence[n - 1] + ends);
  }
  // "Kesho tutakutana saa nne asubuhi": the time belongs to that day.
  pieces.forEach(([, , p], n) => {
    if (!p || !p.clock || isDated(p)) return;
    for (const step of [-1, -2, -3, -4, -5, -6, -7, -8, 1, 2, 3, 4, 5, 6, 7, 8]) {
      const m = n + step, giver = pieces[m]?.[2];
      if (giver && isDated(giver) && sentence[n] === sentence[m] && (!giver.date || giver.weekday || giver.date.days[0]?.[2] === "day")) {
        Object.assign(p, { date: giver.date, weekday: giver.weekday, eve: giver.eve, today: giver.today });
        if (!giver.clock || giver.eve) Object.assign(p, { part: p.part || giver.part, deep: p.deep || giver.deep });
        out[n].options = unique(resolve(p, now, prefer).options);
        out[n].hasDate = true;
        break;
      }
    }
  });
  // "saa mbili hadi saa nne asubuhi": both are in the morning.
  for (let n = 0; n + 1 < out.length; n++) {
    const [i, j, a] = pieces[n], [k, , b] = pieces[n + 1];
    if (!a?.clock || !b?.clock || !ranged(ts, j, k, i)) continue;
    if (b.part && !a.part) out[n].options = beside(out[n + 1].options, out[n].options, -1);
    else out[n + 1].options = beside(out[n].options, out[n + 1].options, 1);
  }
}

// For each fixed time, the nearest loose one before or after it on the same
// clock, within twelve hours.
function beside(fixed, loose, sign) {
  const out = [];
  for (const f of fixed) {
    const same = loose.some(x => x.clock === f.clock), near = [];
    for (const o of loose) {
      if (same && o.clock !== f.clock) continue;
      const gap = ((sign * (+o.at - +f.at) % DAY) + DAY) % DAY;
      if (gap > 0 && gap <= DAY / 2) near.push([gap, option(plus(f.at, gap * sign), plus(f.at, gap * sign + MINUTE), "minute", o.clock)]);
    }
    if (near.length) out.push(near.reduce((a, b) => b[0] < a[0] ? b : a)[1]);
  }
  return out.length ? unique(out) : loose;
}

/** All times, dates and lengths of time in a text, in order. */
export function find(text, now, { prefer = "future" } = {}) {
  if (prefer !== "future" && prefer !== "past") throw new RangeError('prefer must be "future" or "past"');
  now = local(now);
  const ts = tokens(text), out = [], pieces = [];
  let i = 0, implied = false;
  while (i < ts.length) {
    const found = firstAt(ts, i, now, prefer, implied);
    if (!found) {
      i++;
      continue;
    }
    const [j, item, parts] = found;
    out.push({ text: text.slice(ts[i].start, ts[j - 1].end), start: ts[i].start, end: ts[j - 1].end, ...item });
    pieces.push([i, j, parts]);
    // "saa 2 hadi 4 asubuhi": the 4 is a time too, unless it starts a date.
    implied = Boolean(parts?.clock && ranged(ts, j, j + 1, i) && !date(ts, j + 1, now, prefer));
    i = j + implied;
  }
  link(text, ts, out, pieces, now, prefer);
  return out.map(f => ({
    text: f.text, start: f.start, end: f.end, kind: f.kind, sure: !f.clash && (f.kind === "length" || f.options.length === 1), clash: f.clash,
    hasDate: f.hasDate, hasTime: f.hasTime, length: f.length, options: f.options.map(o => ({ ...o, at: iso(o.at), until: iso(o.until) })),
  }));
}

/** The one moment a short message is about: the first with a clock time, or
 * else the first date. */
export function when(text, now, settings) {
  const moments = find(text, now, settings).filter(f => f.kind === "moment");
  return moments.find(f => f.hasTime) ?? moments[0] ?? null;
}
