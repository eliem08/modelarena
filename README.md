<!-- sell-kit:start -->
# ModelArena

[![CI](https://github.com/eliem08/modelarena/actions/workflows/ci.yml/badge.svg)](https://github.com/eliem08/modelarena/actions/workflows/ci.yml)

> **Every AI model launch covered like a big game: box scores, records and recaps.**

**Who it's for:** AI newsletters, media sites and developer-relations teams.

**The problem:** Model launches are a firehose of benchmark claims with no consistent scorekeeping or history.

**What you get:** Launch box scores, all-time records, title reigns and auto-written recaps from a simple launch feed.

## Quickstart

Customers receive a release archive with the wheel and the examples. Python 3.10+ and no other dependencies.

```bash
pip install modelarena-0.1.0-py3-none-any.whl
modelarena recap examples/launches.json Nova-3
modelarena boxscore examples/launches.json Nova-3
modelarena standings examples/launches.json --as-of 2026-10-24
```

## Web app and API

Every command is also a JSON API endpoint and a browser form, served by the built-in web app.

```bash
modelarena-web --port 8000          # then open http://127.0.0.1:8000
modelarena-web keys create --label "first customer"   # prints an API key (stored hashed)
docker build -t modelarena . && docker run -p 8000:8000 -e API_KEYS=sk_... -v modelarena-data:/data modelarena
```

Every API call needs `Authorization: Bearer <key>` once any key exists; a server on a public address refuses to start without one. Calls are rate-limited per key (60/min, `--rate`) and metered: `modelarena-web usage` prints calls per key for billing.

Endpoints: `POST /api/recap`, `POST /api/boxscore`, `POST /api/standings`, plus `GET /healthz` and `GET /api/spec` (machine-readable field list).
Files are sent as `{"name": ..., "content": ...}`, folders as `{"files": [...]}` or a base64 zip.

## Deploy and sell

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/eliem08/modelarena)

`render.yaml` (one click, above) and `fly.toml` (`fly launch --copy-config`) both run the Dockerfile with a persistent `/data` volume and a `/healthz` check.
To sell self-serve, set four variables and point a Stripe webhook at `https://<your-host>/billing/webhook` (events `checkout.session.completed` and `customer.subscription.deleted`):

| Variable | Example |
|---|---|
| `STRIPE_SECRET_KEY` | `sk_live_...` |
| `STRIPE_WEBHOOK_SECRET` | `whsec_...` |
| `STRIPE_PRICES` | `creator=price_123,publisher=price_456,media=price_789` |
| `PUBLIC_URL` | `https://modelarena.example.com` |

Buyers pick a plan on `/pricing`, pay on Stripe Checkout and see their API key once on the success page. Cancelling the subscription revokes the key. A selling server always requires a key.

## Pricing

Every plan starts with a 14-day free trial. Prices in USD, billed monthly unless noted.

| Plan | Price | Includes |
|---|---|---|
| **Creator** | $19 per month | Recaps and box scores; Standings; Personal use |
| **Publisher** | $99 per month | Everything in Creator; Commercial use; Records and reigns |
| **Media** | $499 per month | Everything in Publisher; Custom metrics; Priority support |

To start a trial or buy a plan, [request access](https://github.com/eliem08/modelarena/issues/new?title=ModelArena%20trial&labels=sales).

Plan note, owner decision on merge: there is no feature gating by plan in the code — every API key unlocks the same software (recap, box score, standings). Publisher's embeddable standings are not built — the web app deliberately sends `X-Frame-Options: DENY`, so it cannot be framed into another site — and have been removed from the sales copy; an embeddable widget would need a hosted-feed feature that does not exist yet. Media's unlimited outlets are not enforced (there are no outlet accounts), and personal vs. commercial use is a licence distinction, not a code gate. Custom metrics are real in one sense: any benchmark key in your feed JSON becomes a title in standings.

## Licence

Proprietary. Copyright (c) 2026 eliem08. All rights reserved. Use requires a paid plan or an active trial; see [LICENSE](LICENSE).
<!-- sell-kit:end -->

## What it does

- **Launch feed** (JSON): model, lab, date, benchmark scores
- **Box score** for any launch vs. the previous best on every benchmark
- **Records broken** detection and margin of victory
- **Standings**: for each benchmark, who holds the title, since when, and
  "days at #1" per lab across the season
- **Recap generator**: headline + play-by-play paragraph in a sports voice
- Ships with a small sample feed (illustrative numbers, not real results)

## Quickstart

```bash
pip install -e .
modelarena recap examples/launches.json "Nova-3"
modelarena standings examples/launches.json --as-of 2026-10-24
modelarena boxscore examples/launches.json "Nova-3"
```

## Run your own desk

Keep your own launch feed and publish from it. Every launch carries the link its numbers came from.

```bash
modelarena launch-add Nova-2 --lab "Orbit AI" --date 2026-03-02 --score SWE-bench=64.8 --source https://example.com/nova-2
modelarena story Nova-2          # headline, plays, box score and source
modelarena league                # title holders and days at number one
modelarena launch-remove Nova-2  # a retraction
modelarena export                # the feed as JSON, for syndication
```

The feed lives in `feed.json` (or `--store`, or `MODELARENA_STORE`).

### Don't miss a launch

```bash
modelarena discover --labs meta-llama,mistralai,Qwen,google --since 2026-11-01 --add-scored
```

- `discover` checks the public Hugging Face models API for new language models from the labs you follow that
  are not on the feed yet. It takes a few seconds even for several labs, so it suits a daily scheduled job.
- A model whose card publishes benchmark results goes straight onto the feed with `--add-scored`, sourced to its
  model page. That covers the card's `model-index` block and, when there is none, the comparison tables in the
  card itself.
  - The model's column or row is found by name: every word of the table's name must be in the model id, and a
    table where two columns fit equally is skipped.
  - Only rows naming a known benchmark are read. Tables under a "Base Model" heading are skipped for chat and
    instruct releases.
  - A benchmark with two different numbers in the same card is left out rather than guessed.
  - On real cards it read 27 scores for Qwen3-235B-A22B-Instruct-2507, 19 for DeepSeek-V3 (chat tables only),
    18 for Mistral-Small-3.1-24B-Instruct and 7 for phi-4. Each one checked against the card matched.
  - Tables written in HTML, and scores shown only as an image (as on the Qwen4 cards), are not read.
- Labs that publish only in a blog post or paper come back with a ready-to-run `launch-add` line, with lab, date
  and source filled in, so a person only types the scores.
- Models outside Hugging Face (closed APIs) still need `launch-add` by hand.

## Roadmap

- Score extraction from lab blogs and papers; leaderboards (LMArena, SWE-bench, ARC)
- Daily video recap (pairs with hyperframes) and push alerts ("BREAKING: new SOTA")
- Fantasy league: draft models, score points from benchmark wins
- Betting-style prediction markets on next launch (education only)

## Development

Zero runtime dependencies; Python 3.10+.

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python -m unittest discover -s tests -t .           # unit + CLI smoke tests
ruff check . && ruff format --check .               # lint + format
python -m pip wheel . --no-deps -w dist            # customer wheel, as in Quickstart
```

```
modelarena/core.py       domain logic (pure, importable, fully tested)
modelarena/__main__.py   CLI (`modelarena ...` / `python -m modelarena ...`)
tests/                unit tests + generated CLI smoke tests
examples/             sample inputs used by the docs and smoke tests
```

CI runs lint and tests on Ubuntu and Windows across Python 3.10, 3.12 and 3.13.
Design, data model, trade-offs and production path: **[ARCHITECTURE.md](ARCHITECTURE.md)**.

Part of the [agent-economy](https://github.com/eliem08/agent-economy) portfolio (idea #11).
