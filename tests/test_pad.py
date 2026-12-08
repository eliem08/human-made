"""The browser writing pad: writes one offline HTML file whose log feeds score/certify."""

import contextlib
import io
import os
import re
import tempfile
import unittest

from human_made.__main__ import main
from human_made.core import analyze, verdict
from human_made.pad import PAD_HTML

# Recorded in a real browser from the pad: an automation tool typing two chunks and four backspaces.
BROWSER_LOG = [
    {"t": 0, "type": "insert", "n": 33, "pos": 0},
    {"t": 0.017, "type": "delete", "n": 1, "pos": 32},
    {"t": 0.027, "type": "delete", "n": 1, "pos": 31},
    {"t": 0.044, "type": "delete", "n": 1, "pos": 30},
    {"t": 0.06, "type": "delete", "n": 1, "pos": 29},
    {"t": 0.082, "type": "insert", "n": 37, "pos": 29},
]


class PadTests(unittest.TestCase):
    def test_pad_is_offline_and_records_counts_only(self):
        self.assertIn("default-src 'none'", PAD_HTML)  # the page can make no network requests
        self.assertIsNone(re.search(r"(fetch|XMLHttpRequest|sendBeacon|WebSocket)\s*\(", PAD_HTML))
        self.assertIn("events.push({ t: now(), type, n, pos })", PAD_HTML)  # no characters or keys in the log
        for kind in ("FromPaste", "FromDrop", 'startsWith("delete")'):
            self.assertIn(kind, PAD_HTML)

    def test_browser_log_is_scored_and_machine_typing_is_caught(self):
        s = analyze(BROWSER_LOG)
        self.assertEqual((s.typed_chars, s.deleted_chars, s.final_chars), (70, 4, 66))
        label, reasons = verdict(s)
        self.assertEqual(label, "unverified")
        self.assertTrue(any("faster than human" in r for r in reasons))

    def test_cli_writes_the_pad(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "pad.html")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(["pad", "--out", out]), 0)
            with open(out, encoding="utf-8") as fh:
                self.assertEqual(fh.read(), PAD_HTML)


if __name__ == "__main__":
    unittest.main()
