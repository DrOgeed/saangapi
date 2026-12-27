// Says times and dates in Swahili, so that they can only be read one way.
import { local, midnight, weekdayOf } from "./reading.js";
import { HOUR_NAMES, MONTH_NAMES, WEEKDAY_NAMES } from "./words.js";

const NEAR = { "-2": "juzi", "-1": "jana", 0: "leo", 1: "kesho", 2: "kesho kutwa" };

const partOfDay = hour => hour < 4 || hour >= 19 ? "usiku" : hour < 6 ? "alfajiri" : hour < 12 ? "asubuhi" : hour < 16 ? "mchana" : "jioni";
const clockOf = at => ` (${at.getUTCHours()}:${String(at.getUTCMinutes()).padStart(2, "0")})`;

function timeOf(at) {
  const hour = at.getUTCHours(), minute = at.getUTCMinutes();
  const after = { 0: "", 15: " na robo", 30: " na nusu", 45: " kasorobo" }[minute] ?? ` na dakika ${minute}`;
  return `saa ${HOUR_NAMES[(hour + (minute === 45) + 5) % 12 + 1]}${after} ${partOfDay(hour)}`;
}

function dateOf(at, now) {
  const near = now && NEAR[Math.round((midnight(at) - midnight(now)) / 86400000)];
  if (near) return near;
  // Without a year a date is taken to be the next one, so say it for others.
  const year = now && at.getUTCFullYear() === now.getUTCFullYear() && at > now ? "" : ` ${at.getUTCFullYear()}`;
  return `${WEEKDAY_NAMES[weekdayOf(at)]} tarehe ${at.getUTCDate()} ${MONTH_NAMES[at.getUTCMonth() + 1]}${year}`;
}

function bothOf(at, now, digits) {
  const clock = digits ? clockOf(at) : "";
  // "leo saa saba usiku" could be tonight or last night. This cannot.
  if (at.getUTCHours() < 4) return `${timeOf(at)} wa kuamkia ${dateOf(at, now)}${clock}`;
  return `${dateOf(at, now)} ${timeOf(at)}${clock}`;
}

const given = now => now === undefined || now === null ? null : local(now);

/** 8:30 is "saa mbili na nusu asubuhi". */
export const sayTime = (at, { digits = false } = {}) => timeOf(local(at)) + (digits ? clockOf(local(at)) : "");

/** "kesho" when it is near now, "Jumanne tarehe 5 Januari 2027" otherwise. */
export const sayDate = (at, now) => dateOf(local(at), given(now));

/** A day and a time: "kesho saa tatu asubuhi". */
export const say = (at, now, { digits = false } = {}) => bothOf(local(at), given(now), digits);

/** A question that settles which reading is meant, or "" if there is no doubt. */
export function ask(found, now) {
  if (found.sure) return "";
  if (!found.options.length) return "Hakuna tarehe hiyo kwenye kalenda. Ulimaanisha tarehe gani?";
  if (found.clash) {
    const [weekday, ...date] = sayDate(found.options[0].at).split(" ");
    return `T${date.join(" ").slice(1)} ni ${weekday}. Ulimaanisha siku gani?`;
  }
  const said = found.options.map(o => o.grain === "minute" ? say(o.at, now, { digits: true }) : (o.grain === "part" ? "usiku wa manane wa kuamkia " : "") + sayDate(o.at, now));
  return `Unamaanisha ${said.slice(0, -1).join(", ")} au ${said[said.length - 1]}?`;
}
