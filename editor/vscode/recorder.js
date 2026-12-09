// Turns editor change events into the human-made process log (one JSON object per line, same as the writing pad):
// {t: seconds since the first edit, type: "insert" | "paste" | "delete", n: characters, pos: offset}.
// Counts and positions only: the text itself is never recorded.
"use strict";

const PASTE_CHARS = 20; // a single change this long is not typing (VS Code does not say whether it was a paste)

class Recorder {
  constructor(now = () => Date.now() / 1000) {
    this.now = now;
    this.t0 = null;
    this.events = [];
  }

  /** change: {rangeOffset, rangeLength, text} as in vscode.TextDocumentContentChangeEvent */
  change(c) {
    const t = this.now();
    if (this.t0 === null) this.t0 = t;
    const at = Math.round((t - this.t0) * 1000) / 1000;
    if (c.rangeLength > 0) this.events.push({ t: at, type: "delete", n: c.rangeLength, pos: c.rangeOffset });
    const n = [...(c.text || "")].length;
    if (n > 0) this.events.push({ t: at, type: n >= PASTE_CHARS ? "paste" : "insert", n, pos: c.rangeOffset });
  }

  /** Undo and redo replay old text; they count as edits but not as typing. */
  undo(c) {
    const t = this.now();
    if (this.t0 === null) this.t0 = t;
    const at = Math.round((t - this.t0) * 1000) / 1000;
    if (c.rangeLength > 0) this.events.push({ t: at, type: "delete", n: c.rangeLength, pos: c.rangeOffset });
    const n = [...(c.text || "")].length;
    if (n > 0) this.events.push({ t: at, type: "paste", n, pos: c.rangeOffset });
  }

  jsonl() {
    return this.events.map((e) => JSON.stringify(e)).join("\n") + (this.events.length ? "\n" : "");
  }

  totals() {
    const out = { insert: 0, paste: 0, delete: 0 };
    for (const e of this.events) out[e.type] += e.n;
    return out;
  }
}

module.exports = { Recorder, PASTE_CHARS };
