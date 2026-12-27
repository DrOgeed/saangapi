import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { ask, find, numbers, say, sayDate, sayTime, when } from "../js/index.js";
import * as words from "../js/words.js";

const read = name => JSON.parse(readFileSync(new URL(name, import.meta.url), "utf8"));
const vectors = read("vectors.json"), now = vectors.now;

for (const { text, prefer, found, clash = false } of vectors.cases) {
  test(`${text}${prefer === "past" ? " (past)" : ""}`, () => {
    const got = find(text, now, { prefer });
    assert.deepEqual(Object.fromEntries(got.map(f => [f.text, f.kind === "length" ? f.length : f.options.map(o => o.at)])), found);
    for (const f of got) {
      assert.equal(text.slice(f.start, f.end), f.text);
      assert.equal(f.clash, clash);
    }
  });
}

test("times published by teachers", () => {
  for (const { text, time } of read("published.json").phrases) assert.equal(when(text, now).options[0].at.slice(11), time, text);
});

test("numbers, sentences and questions", () => {
  for (const [text, values] of Object.entries(vectors.numbers)) assert.deepEqual(numbers(text), values, text);
  for (const [at, text] of Object.entries(vectors.say)) assert.equal(say(at, now), text);
  for (const [text, question] of Object.entries(vectors.ask)) assert.equal(ask(when(text, now), now), question);
  assert.equal(sayTime("2026-01-01T18:45", { digits: true }), "saa moja kasorobo jioni (18:45)");
  assert.equal(sayDate("2026-01-01"), "Alhamisi tarehe 1 Januari 2026");
});

test("a Date is read as local time", () => {
  assert.equal(when("kesho saa tatu asubuhi", new Date(2026, 11, 27, 23, 30)).options[0].at, "2026-12-28T09:00");
  assert.equal(say(new Date(2026, 11, 28, 9), new Date(2026, 11, 27, 6)), "kesho saa tatu asubuhi");
});

test("odd input", () => {
  for (const text of ["", " ", "saa", "saa :", "baada ya", "constructor", "saa constructor", "tarehe 5 toString", "saa ".repeat(500), "elfu ".repeat(300)]) {
    find(text, now);
    numbers(text);
  }
  assert.throws(() => find("leo", now, { prefer: "sometime" }), RangeError);
  assert.throws(() => find("leo", "yesterday"), RangeError);
});

test("the words are the same as in Python", () => {
  const python = readFileSync(new URL("../python/saangapi/words.py", import.meta.url), "utf8");
  for (const name of ["UNITS", "PLAIN_UNITS", "TENS", "SCALES", "ORDINALS", "WEEKDAYS", "MONTHS", "DAYS", "LENGTHS", "PARTS"]) {
    const [block] = python.slice(python.indexOf(`\n${name} = {`)).split("}");
    const keys = [...block.matchAll(/"(\p{L}+)": /gu)].map(m => m[1]);
    assert.deepEqual(Object.keys(words[name]), [...new Set(keys)], name);
  }
});
