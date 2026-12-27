export interface Option {
  /** Local time, such as "2026-12-28T09:00". `new Date(at)` reads it as local. */
  at: string;
  /** When it is over: a day later for a date. */
  until: string;
  grain: "minute" | "part" | "day" | "week" | "month" | "year";
  /** The clock this reading takes the writer to have used, "" when no clock time was given. */
  clock: "swahili" | "international" | "";
}

export interface Found {
  text: string;
  start: number;
  end: number;
  kind: "moment" | "length";
  /** True when there is only one way to read it. */
  sure: boolean;
  /** True when a weekday and a date do not belong together. */
  clash: boolean;
  hasDate: boolean;
  hasTime: boolean;
  /** The readings, the likeliest first. Empty for a date that does not exist. */
  options: Option[];
  /** For a length of time, such as { hour: 2 }. */
  length: Partial<Record<"second" | "minute" | "hour" | "day" | "week" | "month" | "year", number>>;
}

/** A Date, or local time as a string: "2026-12-27T06:00". The default is now. */
export type Now = Date | string;
export interface Settings { prefer?: "future" | "past" }

export function find(text: string, now?: Now, settings?: Settings): Found[];
export function when(text: string, now?: Now, settings?: Settings): Found | null;
export function ask(found: Found, now?: Now): string;
export function say(at: Now, now?: Now | null, settings?: { digits?: boolean }): string;
export function sayTime(at: Now, settings?: { digits?: boolean }): string;
export function sayDate(at: Now, now?: Now | null): string;
export function numbers(text: string): number[];
