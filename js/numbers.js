// Swahili number words. Some have two readings, and then both are given.
import { SCALES, TENS, UNITS } from "./words.js";

const TOKEN = /\p{L}+(?:['’‘ʼ]\p{L}+)*|[0-9]+|[^\s\p{L}0-9]/gu;
export const own = (object, key) => Object.prototype.hasOwnProperty.call(object, key) ? object[key] : undefined;
export const isDigits = word => /^[0-9]+$/.test(word);

// [{text, start, end, joined}], joined when there is no space before it
export function tokens(text) {
  const out = [];
  let last = -1;
  for (const m of text.matchAll(TOKEN)) {
    out.push({ text: m[0].toLowerCase(), start: m.index, end: m.index + m[0].length, joined: m.index === last });
    last = m.index + m[0].length;
  }
  return out;
}

export const at = (ts, i) => i >= 0 && i < ts.length ? ts[i].text : "";
export const joined = (ts, i) => i < ts.length && ts[i].joined;

// [next, value] for 25, 1,500 and 2.5
function digits(ts, i) {
  let value = at(ts, i), j = i + 1;
  while (at(ts, j) === "," && joined(ts, j) && isDigits(at(ts, j + 1)) && joined(ts, j + 1) && at(ts, j + 1).length === 3 && value.length <= 12) {
    value += at(ts, j + 1);
    j += 2;
  }
  if (at(ts, j) === "." && joined(ts, j) && isDigits(at(ts, j + 1)) && joined(ts, j + 1)) return [j + 2, Number(value + "." + at(ts, j + 1))];
  return [j, Number(value)];
}

// Every [next, value] a number starting at i can have.
export function readings(ts, i, below = Infinity) {
  const word = at(ts, i), out = [];
  if (isDigits(word)) {
    const found = digits(ts, i);
    return found[1] < below ? [found] : [];
  }
  const unit = own(UNITS, word), ten = own(TENS, word), scales = own(SCALES, word);
  if (unit < below) out.push([i + 1, unit]);
  if (ten < below) {
    out.push([i + 1, ten]);
    const j = at(ts, i + 1) === "na" ? i + 2 : i + 1, more = own(UNITS, at(ts, j));
    if (ten + more < below) out.push([j + 1, ten + more]);
  }
  if (scales && scales[0] < below) {
    const [scale, most] = scales;
    for (const [j, times] of [[i + 1, 0], ...readings(ts, i + 1, most).filter(r => r[1] >= 1)]) {
      const base = scale * (times || 1), linked = at(ts, j) === "na";
      out.push([j, base]);
      if (own(SCALES, at(ts, j - 1)) && !linked) continue; // "elfu mbili" is never 1000 and 2
      const k = linked ? j + 1 : j;
      if (linked && at(ts, k) === "nusu" && scale >= 1000) out.push([k + 1, base + scale / 2]);
      if (linked || !isDigits(at(ts, k))) for (const [n, rest] of readings(ts, k, scale)) out.push([n, base + rest]);
    }
  }
  const seen = new Set();
  return out.filter(([j, v]) => !seen.has(j + ":" + v) && seen.add(j + ":" + v));
}

/** What a number in words can mean, the likeliest first. "elfu ishirini na
 * tano" gives [25000, 20005], because Swahili says both the same way. */
export function numbers(text) {
  const ts = tokens(text);
  if (ts.length === 1 && ts[0].text === "sifuri") return [0];
  return [...new Set(readings(ts, 0).filter(([end]) => end === ts.length).map(([, v]) => v))].sort((a, b) => b - a);
}
