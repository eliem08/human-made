"use strict";
const test = require("node:test");
const assert = require("node:assert");
const { Recorder } = require("../recorder");

function clock(times) {
  let i = 0;
  return () => times[Math.min(i++, times.length - 1)];
}

test("typing, deleting and pasting become counts and positions, never text", () => {
  const r = new Recorder(clock([100, 100.2, 100.5, 101.0]));
  r.change({ rangeOffset: 0, rangeLength: 0, text: "H" });
  r.change({ rangeOffset: 1, rangeLength: 0, text: "i" });
  r.change({ rangeOffset: 1, rangeLength: 1, text: "" });
  r.change({ rangeOffset: 1, rangeLength: 0, text: "x".repeat(40) });
  assert.deepStrictEqual(r.events, [
    { t: 0, type: "insert", n: 1, pos: 0 },
    { t: 0.2, type: "insert", n: 1, pos: 1 },
    { t: 0.5, type: "delete", n: 1, pos: 1 },
    { t: 1, type: "paste", n: 40, pos: 1 },
  ]);
  assert.ok(!r.jsonl().includes("Hi") && !r.jsonl().includes("xxx"));
  assert.deepStrictEqual(r.totals(), { insert: 2, paste: 40, delete: 1 });
});

test("typing over a selection is a delete then an insert; undo is not typing", () => {
  const r = new Recorder(clock([5, 6]));
  r.change({ rangeOffset: 10, rangeLength: 3, text: "a" });
  r.undo({ rangeOffset: 10, rangeLength: 1, text: "abc" });
  assert.deepStrictEqual(r.events.map((e) => e.type), ["delete", "insert", "delete", "paste"]);
});

test("characters are counted, not UTF-16 units", () => {
  const r = new Recorder(clock([1]));
  r.change({ rangeOffset: 0, rangeLength: 0, text: "é😀" });
  assert.strictEqual(r.events[0].n, 2);
});
