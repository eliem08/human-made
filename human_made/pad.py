"""The writing pad: one HTML file that records how a text is written, for `certify`.

`human-made pad --out pad.html` writes it; open it in any browser, write, then press "Save session" to download
`session.jsonl` (the process log) and `text.txt` (what you wrote). Then:

    human-made certify session.jsonl text.txt --author "Your Name"

What is recorded: for every edit, the time, whether it was typing, pasting or deleting, how many characters, and
where. Not which keys or which words: the log holds counts and positions only, so it can be shared with a
certificate without revealing drafts. Nothing leaves the browser; the page makes no network requests.
"""

PAD_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:">
<title>human-made writing pad</title>
<style>
  :root { color-scheme: light dark; --ink: #1d232a; --mute: #5b6670; --line: #d6dbe0; --bg: #fbfbf8; --accent: #2f6f4f; }
  @media (prefers-color-scheme: dark) { :root { --ink: #e8eaec; --mute: #9aa4ad; --line: #3a4148; --bg: #16191c; --accent: #6fbf94; } }
  body { margin: 0; background: var(--bg); color: var(--ink); font: 16px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; }
  main { max-width: 760px; margin: 0 auto; padding: 24px 20px 40px; }
  h1 { font-size: 20px; margin: 0 0 4px; }
  p.mute, .mute { color: var(--mute); font-size: 14px; }
  textarea { box-sizing: border-box; width: 100%; min-height: 55vh; padding: 16px; border: 1px solid var(--line);
    border-radius: 8px; background: transparent; color: inherit; font: 18px/1.6 Georgia, "Times New Roman", serif; resize: vertical; }
  textarea:focus { outline: 2px solid var(--accent); outline-offset: 1px; }
  .bar { display: flex; flex-wrap: wrap; gap: 8px 20px; align-items: center; margin: 10px 0; font-size: 14px; }
  .bar b { font-variant-numeric: tabular-nums; }
  button { font: inherit; padding: 8px 14px; border-radius: 6px; border: 1px solid var(--accent); background: var(--accent);
    color: #fff; cursor: pointer; }
  button.ghost { background: transparent; color: var(--accent); }
  button:disabled { opacity: .5; cursor: default; }
  code { font-size: 13px; }
</style>
</head>
<body>
<main>
  <h1>human-made writing pad</h1>
  <p class="mute">Write here. The pad records how the text is written (typing, pasting, deleting and when), never which
    keys or words. Nothing leaves this page.</p>
  <textarea id="pad" spellcheck="true" autocomplete="off" aria-label="Your text" placeholder="Start writing…"></textarea>
  <div class="bar" aria-live="polite">
    <span>typed <b id="typed">0</b></span><span>pasted <b id="pasted">0</b></span>
    <span>deleted <b id="deleted">0</b></span><span>edits <b id="edits">0</b></span>
  </div>
  <div class="bar">
    <button id="save" disabled>Save session</button>
    <button id="reset" class="ghost">Start over</button>
  </div>
  <p class="mute">Saving downloads <code>session.jsonl</code> and <code>text.txt</code>. Then run
    <code>human-made certify session.jsonl text.txt --author "Your Name"</code>.
    Editing the text anywhere else afterwards makes the certificate fail to verify.</p>
</main>
<script>
(() => {
  const pad = document.getElementById("pad");
  let events = [], t0 = null, pending = null;
  const totals = { insert: 0, paste: 0, delete: 0 };
  const now = () => {
    const t = performance.now() / 1000;
    if (t0 === null) t0 = t;
    return Math.round((t - t0) * 1000) / 1000;
  };
  const push = (type, n, pos) => {
    if (n <= 0) return;
    events.push({ t: now(), type, n, pos });
    totals[type] += n;
  };
  const show = () => {
    document.getElementById("typed").textContent = totals.insert;
    document.getElementById("pasted").textContent = totals.paste;
    document.getElementById("deleted").textContent = totals.delete;
    document.getElementById("edits").textContent = events.length;
    document.getElementById("save").disabled = !pad.value.length;
  };
  pad.addEventListener("beforeinput", (e) => {
    pending = { kind: e.inputType || "", sel: pad.selectionEnd - pad.selectionStart, pos: pad.selectionStart, len: pad.value.length };
  });
  pad.addEventListener("input", () => {
    const p = pending || { kind: "", sel: 0, pos: pad.selectionStart, len: 0 };
    pending = null;
    const delta = pad.value.length - p.len;
    if (p.kind.startsWith("delete")) {
      push("delete", -delta, pad.selectionStart);
    } else {
      push("delete", p.sel, p.pos);  // typing or pasting over a selection replaces it
      const added = delta + p.sel;
      const pasted = /FromPaste|FromDrop|Replacement|FromYank/.test(p.kind) || p.kind === "" && added > 1;
      push(pasted ? "paste" : "insert", added, p.pos);
    }
    show();
  });
  const download = (name, text, type) => {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text], { type }));
    a.download = name;
    document.body.appendChild(a);
    a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
  };
  window.humanMadeSession = () => ({ events: events.slice(), text: pad.value });
  document.getElementById("save").addEventListener("click", () => {
    download("session.jsonl", events.map((e) => JSON.stringify(e)).join("\n") + "\n", "application/x-ndjson");
    setTimeout(() => download("text.txt", pad.value, "text/plain;charset=utf-8"), 300);
  });
  document.getElementById("reset").addEventListener("click", () => {
    if (pad.value && !confirm("Clear the text and the recorded session?")) return;
    pad.value = ""; events = []; t0 = null; totals.insert = totals.paste = totals.delete = 0;
    show(); pad.focus();
  });
  window.addEventListener("beforeunload", (e) => { if (pad.value) { e.preventDefault(); e.returnValue = ""; } });
  show();
})();
</script>
</body>
</html>
"""
