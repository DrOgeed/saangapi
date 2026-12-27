// The words Saangapi knows. python/saangapi/words.py holds the same list.

// Numbers, also as they change with the noun: miezi miwili, watu wawili, masaa mawili.
export const UNITS = {
  moja: 1, mbili: 2, tatu: 3, nne: 4, tano: 5, sita: 6, saba: 7, nane: 8, tisa: 9, mmoja: 1, kimoja: 1, wawili: 2, miwili: 2, mawili: 2,
  viwili: 2, watatu: 3, mitatu: 3, matatu: 3, vitatu: 3, wanne: 4, minne: 4, manne: 4, vinne: 4, watano: 5, mitano: 5, matano: 5, vitano: 5,
  wanane: 8, minane: 8, manane: 8, vinane: 8,
};
export const PLAIN_UNITS = {
  moja: 1, mbili: 2, tatu: 3, nne: 4, tano: 5, sita: 6, saba: 7, nane: 8, tisa: 9,
};
export const TENS = {
  kumi: 10, ishirini: 20, thelathini: 30, thalathini: 30, arobaini: 40, arubaini: 40, hamsini: 50, sitini: 60, sabini: 70, themanini: 80,
  tisini: 90,
};
// Scale: value and the size its multiplier must stay below.
export const SCALES = {
  mia: [100, 10], elfu: [1000, 1000], laki: [100000, 100], milioni: [1000000, 1000], bilioni: [1000000000, 1000],
};
export const ORDINALS = {
  mosi: 1, kwanza: 1, pili: 2,
};

export const WEEKDAYS = {
  jumatatu: 0, jumanne: 1, jumatano: 2, alhamisi: 3, alhamis: 3, ijumaa: 4, jumamosi: 5, jumapili: 6,
};
export const MONTHS = {
  januari: 1, februari: 2, machi: 3, aprili: 4, mei: 5, juni: 6, julai: 7, agosti: 8, septemba: 9, oktoba: 10, novemba: 11, desemba: 12,
};
export const DAYS = {
  leo: 0, jana: -1, juzi: -2, kesho: 1, keshokutwa: 2,
};

// Time units and what they are called.
export const LENGTHS = {
  sekunde: "second", dakika: "minute", saa: "hour", masaa: "hour", siku: "day", wiki: "week", juma: "week", majuma: "week", mwezi: "month",
  miezi: "month", mwaka: "year", miaka: "year",
};
export const NEXT = new Set(["ijayo", "inayokuja", "lijalo", "ujao", "unaokuja", "yajayo", "zijazo"]);
export const LAST = new Set(["iliyopita", "lililopita", "uliopita", "yaliyopita", "zilizopita"]);
export const THIS = new Set(["hii", "hili", "huu"]);

// Part of the day: first hour, end hour, and the hours in which a user of the
// Swahili clock and one of the international clock would use the word.
// 30 is six in the morning.
export const PARTS = {
  asubuhi: [6, 12, [4, 12], [5, 12]],
  mchana: [12, 16, [10, 18], [11, 17]],
  adhuhuri: [12, 14, [11, 15], [11, 15]],
  alasiri: [15, 18, [13, 19], [13, 19]],
  jioni: [16, 19, [15, 21], [16, 21]],
  magharibi: [18, 20, [17, 21], [17, 21]],
  usiku: [19, 30, [18.5, 30], [19, 30]],
  alfajiri: [4, 6, [3, 7], [3, 7]],
};
export const QUARTER_TO = new Set(["kasarobo", "kasorobo", "kasororobo"]);
export const HOUR_NAMES = ["", "moja", "mbili", "tatu", "nne", "tano", "sita", "saba", "nane", "tisa", "kumi", "kumi na moja", "kumi na mbili"];
export const WEEKDAY_NAMES = ["Jumatatu", "Jumanne", "Jumatano", "Alhamisi", "Ijumaa", "Jumamosi", "Jumapili"];
export const MONTH_NAMES = ["", "Januari", "Februari", "Machi", "Aprili", "Mei", "Juni", "Julai", "Agosti", "Septemba", "Oktoba", "Novemba", "Desemba"];
