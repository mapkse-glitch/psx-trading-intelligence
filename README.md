# PSX Trading Intelligence Dashboard

A personal Pakistan Stock Exchange dashboard: real imported market data, account
reporting, futures, technical analysis and reference records — in one single-page
web app. Live at <https://psx-trading-intelligence.vercel.app/>.

The dashboard shows only real imported data. Missing data is shown as missing,
never as zero and never estimated. Price limits used for lock analysis are
estimates from the previous close (the greater of 10% or PKR 1), not official
exchange limits.

## What it covers

**Views** (sidebar): Overview · Import Center · Top 5 · Account 91404 ·
Account 91269 · Futures · Technical Analysis · Market Explorer · Records ·
Market Performance · Reconciliation · Settings.

- **Overview** — latest session: KSE-100, volume, market value, breadth.
- **Import Center** — upload `2026.xlsx` / `INDEX.xlsx` (and earlier years),
  stage, preview, commit or discard batches. Committed batches are logged with
  new/duplicate/revision counts; a revised upload of an existing date updates
  the stored row and is recorded as a revision.
- **Top 5** — volume/trade register and trends.
- **Accounts 91404 and 91269** — kept strictly separate. Sell-side commission:
  price ≤ PKR 54 → PKR 0.0175/share; price > PKR 54 → 0.0325% of trade value.
  No commission on buys. Rates are fixed, not editable.
- **Futures** — comparison, annualised returns, last data, symbol/date summaries.
- **Technical Analysis** — core 36-ticker matrix (RSI, MACD, Bollinger, EMA,
  VWAP, ADX, pivots), 9-factor signals (BUY / SELL / SHORT SELL / HOLD), Stock
  Screener, Muse Forecast, Automated Analyst, Trading Ideas and Deep Dive.
  Signals are backtested and shown with their sample sizes; the dashboard makes
  no exact price predictions.
- **Market Explorer** — Quick View (historical ranges, close-confirmed
  breakouts, lock streaks and unusual price moves), Heat Map treemap (tile size
  = volume or value traded, colour = % change), Abnormal Behaviour (every
  symbol with a run of 3+ consecutive estimated upper or lower locks since
  1 Oct 2023, with base price, high since 1 Oct 2023, gain and fall from the
  high), Daily Summary, Symbol vs Index,
  Symbol Insights, Symbol Chart, High-Low analysis, Monthly Performance,
  Sector Performance Intelligence, Performance Comparison, Matching Rate.
- **Records** — eight tabs: List of New High · Upper Cap & Lower Cap · Top
  Symbol Volumes · Alphabetical Company Records · Company Name & Symbol
  Changes · Split Shares · Financials · 3-Year Financial Announcements. Search and year filters work as you
  type; Previous/Next controls are hidden when the results fit on one page.
- **Market Performance** — index and market statistics.
- **Reconciliation, Settings, backups and cloud sync** — data-quality checks,
  theme settings (dark is the default), backup/restore and snapshot sync.

## Reference data (built in, verified against PSX publications)

These datasets are baked into the app as static data files — no database or
API call is needed to read them:

- **Company Name & Symbol Changes** — 178 changes, 2004–2026
  (`psx_app/static/symbolChangesData1339.js`). Verified against PSX "Change of
  Security Name & Symbol" notices and the PSX Change of Name list; entries the
  PSX list does not confirm are marked Archive-only. 2001–2003: no changes
  found in the available records.
- **Split Shares** — 29 splits, 2014–2026, including 3 consolidations
  (`psx_app/static/shareSplitsData1339.js`). Verified against PSX "Change in
  the Face Value" notices (and share-reduction notices for consolidations),
  with pre/post-split session highs from the dashboard's own price data.
- **Financials (dividends)** — 1,412 cash dividends, Dec 2021 – Nov 2026
  (`psx_app/static/dividendsData1339.js`). Verified against the PSX daily
  Announcement Sheet and the price deduction on each ex-date. DPS is
  as-announced, not split-adjusted. The Dividend So Far (FY) column shows the
  dividend per share announced so far in the same financial year, with its
  yield. Coverage gaps (Jan–Oct 2025 announcements
  and three unread announcement sheets) are stated in the tab itself.
- **3-Year Financial Announcements** — every financial results announcement
  (quarterly, half-yearly, 9-month and annual), whether a dividend was paid
  or not, for the KSE-100 constituents as of 1 Oct 2026 plus 18 blue-chip
  companies outside the index, announcement years 2024–2026 (2,170
  announcements across 117 companies), with PBT, PAT, EPS and P/E. Revenue,
  Gross Profit and Operating Profit are not on the announcement sheet and
  show as Not available. Coverage gaps (four unread announcement sheets)
  are stated in the tab itself.

Wherever a symbol is searched, the app also shows its previous symbol
("Previously traded as …") and its splits, with a link to the full change
chain in Records.

## Running locally

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn psx_app.main:app --reload
```

Open <http://127.0.0.1:8000>. On first start with no local database, the app
hydrates from the bundled `latest_cloud_sync.db.gz` snapshot if present.

Data lives under `psx_data/` by default (`PSX_DATA_DIR` overrides it):
SQLite database at `psx_data/database/app.db`. PostgreSQL is supported
(`PSX_DATABASE_BACKEND=postgres` with `DATABASE_URL`); a Turso backend also
exists. Secrets and credentials are never committed — `.env` is git-ignored.

## Tests

```bash
python3 -m venv /tmp/psx-venv && /tmp/psx-venv/bin/pip install -r requirements.txt pytest
/tmp/psx-venv/bin/python -m pytest -q
```

The suite covers the import pipeline, accounts and commission, futures,
technical signals, the Records renderers and the static wiring. A small set
of failures is pre-existing on the baseline (stale version pins in old tests
and one obsolete commission test); no new failure is acceptable in a change
round.

## Deployment

`main` is the production branch. Pushing to `main` deploys automatically via
Vercel (see `vercel.json`; the app entry point is `psx_app.main:app`,
re-exported by root `main.py` and `api/index.py`). The version is a single
string in `psx_app/main.py` (mirrored in `psx_app/static/index.html` as the
`psx-build-version` meta tag and sidebar text); static files are cache-busted
with `?v=<version>` pins that are bumped only for files changed in that round.

**Backup rule — before every change:** create a GitHub backup branch from the
current `main` (named `backup/before-<round>-YYYYMMDD`) AND a ZIP snapshot of
the pre-change files. Changes ship as changed-files-only overlays, keeping
original relative paths.

## Project structure

```
main.py / api/index.py     App entry points (re-export psx_app.main:app)
vercel.json                Vercel config (region bom1, 300s function timeout)
psx_app/main.py            FastAPI app, routes, version string
psx_app/upgrade_routes.py  /api/v139/* routes (market, records, technical)
psx_app/config.py          Paths, tickers, database locations
psx_app/database/          SQLite / PostgreSQL / Turso backends, schema
psx_app/parsers/           Excel parsers: OHLCV, Top 5, trade log, detector
psx_app/services/          Business logic (accounts, futures, technical,
                           imports, records, heat map, forecasts, …)
psx_app/reference/         Bundled sector reference data
psx_app/static/            Frontend: index.html, styles.css, JS modules
psx_app/security.py        Request guards
tools/                     Ops CLIs: Postgres migration, isolated restore,
                           storage maintenance, snapshot staging, learning
.github/workflows/        Manual (workflow_dispatch) migration workflows
tests/                     pytest suite (see Tests above)
requirements.txt           Runtime + test dependencies
```

## Data sources

- Market and account data: the user's own Excel imports (KSE market files and
  trade logs) through the Import Center.
- Reference records: PSX notices and the PSX daily Announcement Sheet
  (`dps.psx.com.pk`), cross-checked against the dashboard's own price data
  (the ex-date price deduction is used to verify dividends; session highs
  verify splits).
