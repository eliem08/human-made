<!-- sell-kit:start -->
# Human Made

[![CI](https://github.com/eliem08/human-made/actions/workflows/ci.yml/badge.svg)](https://github.com/eliem08/human-made/actions/workflows/ci.yml)

> **Evidence that a person wrote it, from how it was written.**

**Who it's for:** Writers, publishers and schools that need to show work is human.

**The problem:** AI detectors guess and get it wrong, and writers have no way to prove they actually did the work.

**What you get:** Turn writing-process signals into a tiered, signed certificate bound to the exact text, which readers can check against the issuer.

## Quickstart

Customers receive a release archive with the wheel and the examples. Python 3.10+ and no other dependencies.

```bash
pip install human_made-0.1.0-py3-none-any.whl
human-made score examples/session.jsonl
human-made certify examples/session.jsonl examples/essay.txt --author "Sam Lee"
human-made pad --out pad.html
```

## Web app and API

Every command is also a JSON API endpoint and a browser form, served by the built-in web app.

```bash
human-made-web --port 8000          # then open http://127.0.0.1:8000
human-made-web keys create --label "first customer"   # prints an API key (stored hashed)
docker build -t human-made . && docker run -p 8000:8000 -e API_KEYS=sk_... -v human-made-data:/data human-made
```

Every API call needs `Authorization: Bearer <key>` once any key exists; a server on a public address refuses to start without one. Calls are rate-limited per key (60/min, `--rate`) and metered: `human-made-web usage` prints calls per key for billing.

Endpoints: `POST /api/score`, `POST /api/certify`, `POST /api/verify`, `POST /api/pad`, plus `GET /healthz` and `GET /api/spec` (machine-readable field list).
Files are sent as `{"name": ..., "content": ...}`, folders as `{"files": [...]}` or a base64 zip.

## Deploy and sell

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/eliem08/human-made)

`render.yaml` (one click, above) and `fly.toml` (`fly launch --copy-config`) both run the Dockerfile with a persistent `/data` volume and a `/healthz` check.
To sell self-serve, set four variables and point a Stripe webhook at `https://<your-host>/billing/webhook` (events `checkout.session.completed` and `customer.subscription.deleted`):

| Variable | Example |
|---|---|
| `STRIPE_SECRET_KEY` | `sk_live_...` |
| `STRIPE_WEBHOOK_SECRET` | `whsec_...` |
| `STRIPE_PRICES` | `team=price_123,business=price_456` |
| `PUBLIC_URL` | `https://human-made.example.com` |
| `PLAN_QUOTAS` (optional) | `team=10000,business=250000` successful calls per key per month |

Buyers pick a plan on `/pricing`, pay on Stripe Checkout and see their API key once on the success page. Cancelling the subscription revokes the key. A selling server always requires a key.

## Pricing

Monthly plans start with a 14-day free trial. Prices in USD, billed monthly unless noted.

| Plan | Price | Includes |
|---|---|---|
| **Writer** | $6 per month | Unlimited certificates; Certificate verification |
| **Publisher** | $199 per month | Up to 50 writers; Hosted verification API |
| **Education** | $3 per student per year | Assignment certificates |

To start a trial or buy a plan, [request access](https://github.com/eliem08/human-made/issues/new?title=Human%20Made%20trial&labels=sales).

Plan note: every plan runs the same software, and every API key unlocks all of it. Monthly call volumes are
enforced when `PLAN_QUOTAS` is set (see Deploy and sell); seat and agent limits are licence terms the code does
not enforce. Support, SLA and done-for-you items are services.

## Licence

Proprietary. Copyright (c) 2026 eliem08. All rights reserved. Use requires a paid plan or an active trial; see [LICENSE](LICENSE).
<!-- sell-kit:end -->

## What it does

- **Process log** (JSONL) from an editor plugin: `{t, type: insert|delete|paste, n, pos}`
- **Signals**:
  - paste ratio — pasted characters / final characters
  - revision ratio — deleted / inserted characters
  - typing cadence — coefficient of variation of inter-keystroke intervals
    (humans are irregular; replayed / scripted input is metronomic)
  - pauses — share of gaps > 2 s (thinking time)
  - throughput — characters per active minute vs. human typing range
- **Verdict tiers**: `human-made`, `human-led` (some assisted/pasted input), `unverified`
- **Certificate**: HMAC-signed JSON binding SHA-256(final text) + tier + signal summary + timestamp
- **Verify**: anyone with the verification key checks that a text matches its label
  (changing one character breaks it)

## Quickstart

```bash
pip install -e .
human-made score examples/session.jsonl
human-made certify examples/session.jsonl examples/essay.txt --author "Sam Lee" > cert.json
human-made verify cert.json examples/essay.txt
```

## Write in the browser pad

```bash
human-made pad --out pad.html        # one HTML file; open it in any browser and write
# press "Save session": downloads session.jsonl and text.txt
human-made certify session.jsonl text.txt --author "Your Name" > cert.json
human-made verify cert.json text.txt
```

- **What it records:** for every edit, the time, whether it was typing, pasting or deleting, how many characters,
  and where. Not which keys or words, so the log can travel with a certificate without revealing drafts.
- **Offline:** the page's security policy blocks every network request. Nothing leaves the browser.
- **Tried in a real browser:** an automation tool typing into the pad was labelled `unverified` (51,220
  characters a minute, too regular), and the certificate verified against the saved text. A person typing has
  not certified through the pad yet.
- An editor extension (VS Code, Google Docs) is still on the roadmap.

## Write in VS Code

`editor/vscode/` is a VS Code extension that records how each Markdown or plain-text file is written:

- **How it records:** while you write, the status bar shows what has been typed and pasted. The command
  "human-made: Save writing session" saves `<file>.session.jsonl` beside the file; certify it with
  `human-made certify notes.md.session.jsonl notes.md --author "Your Name"`.
- **Counts and positions only,** the same log as the browser pad; the text itself is never recorded.
  Undo and redo count as edits but not as typing. A single insertion of 20 or more characters counts as a paste,
  because VS Code does not say whether text was typed or pasted.
- **Tested:** the recorder's own Node tests, plus a test that feeds it human-paced typing and a paste through the
  real Python tool. The typing certifies as human-made and the paste does not.
- **Not yet tested inside VS Code or published to the Marketplace.** To try it, open the `editor/vscode` folder
  in VS Code and press F5.

## Roadmap

- Google Docs and Obsidian extensions emitting the same process log as the pad and VS Code
- Public-key signatures (Ed25519) and C2PA manifest embedding
- Process replay viewer for disputes, privacy-preserving (no keystroke content stored)

## Development

Zero runtime dependencies; Python 3.10+.

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python -m unittest discover -s tests -t .           # unit + CLI smoke tests
ruff check . && ruff format --check .               # lint + format
```

```
human_made/core.py       domain logic (pure, importable, fully tested)
human_made/__main__.py   CLI (`human-made ...` / `python -m human_made ...`)
tests/                unit tests + generated CLI smoke tests
examples/             sample inputs used by the docs and smoke tests
```

CI runs lint and tests on Ubuntu and Windows across Python 3.10, 3.12 and 3.13.
Design, data model, trade-offs and production path: **[ARCHITECTURE.md](ARCHITECTURE.md)**.

Part of the [agent-economy](https://github.com/eliem08/agent-economy) portfolio (idea #35).
