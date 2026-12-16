# NBA Settlement System — live API rebuild
Mattingly Siegel | portfolio demonstration

A read-only reconciliation system for NBA full-game spread and total contracts. Unlike the original portfolio project, the data is actually retrieved from public APIs; no random or simulated markets are inserted.

## Run on Windows
Extract the archive, open the project folder, type `cmd` in File Explorer's address bar and press Enter.

```bat
py -m pip install -r requirements.txt
py sync.py
py app.py
```

Open http://localhost:8080. The first sync can take up to a minute. Refresh data manually or wait five minutes for automated updates. Stop with Ctrl+C. The SQLite DB is generated locally, and the app listens on localhost only. Running sync.py is optional; app.py refreshes automatically.

## Data pipeline
1. ESPN's public-facing scoreboard JSON endpoint retrieves the current Eastern calendar day plus two prior days. Only explicitly final scores are graded. ESPN's endpoint is not a supported official developer API, so availability and format may change.
2. Kalshi's documented, unauthenticated public market endpoint retrieves real NBA spread and total contract records, with retry and cursor pagination. No credentials or trading permissions are needed.
3. Normalize team abbreviations and use exact series, game date and away/home team ordering to associate market event tickers with scoreboard games.
4. Read market threshold and contract title/rule; calculate a separate YES/NO result using the final score (strictly greater than threshold). The pipeline flags unknown rules, non-binary outcomes and unmatched data instead of fabricating a result. Kalshi's reported result is authoritative; this is an independent audit, not official settlement or betting execution.
5. Store current game and market rows, timestamped contract retrievals and sync report in SQLite. /api/data exposes the records to the dashboard.
6. Flask serves the dashboard; APScheduler refreshes every five minutes while the process is running.

The earlier version's simulated closing line has been replaced by a contract-level audit: multiple distinct thresholds are real contracts, not a single sportsbook-style closing spread. Quotes are not used to recommend any wager. No wallet, trading or placement functionality is included.

## Optional BALLDONTLIE cross-check
The games endpoint requires an API key. Obtain a new free key directly from the provider (revoke the old one that was committed previously). In Windows cmd:
```bat
set BALLDONTLIE_API_KEY=your_new_key
py app.py
```
This adds a final-score comparison when both providers identify the game. Never commit API keys. The optional BDL connector has not been verified using a live authenticated request. ESPN is still the main source.

## Tests
```bat
py -m unittest -v test_settlement
```
Initial live verification: December 16, 2026. Actual live data changes over time. Use this as a local portfolio demo, not a production exchange system. Cancellations/postponements and fair-price settlements require rule-aware manual review. Game dates are based on ESPN start time in Eastern time; rescheduled markets with a different original event date may not match. The recent date window is intentionally limited to three days. No long-term history reconstruction or historical cutoff endpoints are included. Some rules or titles will require review. Existing records can still be shown after a provider outage, with contract fetch timestamps and sync error indicators. No separate offline demo data is inserted here; the previous demo archive is separate.

## Files
- providers.py: HTTP clients, game normalization, optional BDL client
- settlement.py: contract matching and independent outcome calculation
- sync.py: orchestrates ingestion and records provider errors
- db.py: SQLite persistence
- app.py: local server, scheduler and JSON routes
- templates/index.html: dashboard
- test_settlement.py: tests for matching, grades and pagination

## API references
- https://docs.kalshi.com/getting_started/quick_start_market_data
- https://docs.kalshi.com/api-reference/market/get-markets
- https://docs.balldontlie.io/
