"""The VS Code extension's recorder (JavaScript) writes logs the Python tool scores and certifies.

Runs the extension's own Node tests, then feeds the recorder a human-paced edit stream and a pasted one through a
tiny Node driver and certifies both. Skipped where Node is not installed (CI runs Python only).
"""

import json
import os
import shutil
import subprocess
import tempfile
import unittest

from human_made.core import analyze, certify, verdict, verify

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT = os.path.join(HERE, "editor", "vscode")
NODE = shutil.which("node")

DRIVER = r"""
const { Recorder } = require(process.argv[2]);
const fs = require("fs");
const mode = process.argv[3];
let t = 0, seed = 7;
const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const r = new Recorder(() => t);
const text = "The river was quiet that morning, and the fog had not lifted yet. Nobody spoke for a while.";
if (mode === "paste") {
  r.change({ rangeOffset: 0, rangeLength: 0, text });
} else {
  let pos = 0;
  for (const ch of text) {
    t += 0.08 + rnd() * 0.25 + (".,".includes(ch) && rnd() < 0.5 ? 2.5 + rnd() * 3 : 0);
    r.change({ rangeOffset: pos, rangeLength: 0, text: ch });
    pos += 1;
    if (rnd() < 0.05) { t += 0.4; r.change({ rangeOffset: pos - 1, rangeLength: 1, text: "" }); t += 0.2;
      r.change({ rangeOffset: pos - 1, rangeLength: 0, text: ch }); }
  }
}
fs.writeFileSync(process.argv[4], r.jsonl());
fs.writeFileSync(process.argv[5], text);
"""


@unittest.skipUnless(NODE, "Node is not installed")
class VSCodeExtensionTests(unittest.TestCase):
    def test_node_unit_tests_pass(self):
        r = subprocess.run([NODE, "--test"], cwd=EXT, capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def run_driver(self, mode, tmp):
        driver, log, text = (os.path.join(tmp, n) for n in ("d.js", f"{mode}.jsonl", f"{mode}.txt"))
        with open(driver, "w", encoding="utf-8") as fh:
            fh.write(DRIVER)
        r = subprocess.run(
            [NODE, driver, os.path.join(EXT, "recorder.js"), mode, log, text],
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(log, encoding="utf-8") as fh:
            events = [json.loads(line) for line in fh if line.strip()]
        with open(text, encoding="utf-8") as fh:
            return events, fh.read()

    def test_extension_logs_certify(self):
        with tempfile.TemporaryDirectory() as tmp:
            events, text = self.run_driver("type", tmp)
            label, reasons = verdict(analyze(events))
            self.assertEqual(label, "human-made", reasons)
            cert = certify(events, text, "Ana", key=b"k")
            self.assertEqual(verify(cert, text, key=b"k")[0], True)
            pasted, _ = self.run_driver("paste", tmp)
            self.assertEqual(verdict(analyze(pasted))[0], "unverified")


if __name__ == "__main__":
    unittest.main()
