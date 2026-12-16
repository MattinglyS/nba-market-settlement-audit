# NBA Market Settlement Audit

Developed by Mattingly Siegel

An automated reconciliation system that independently verifies NBA prediction market settlements using real-world sports data and exchange-reported results.

## Dashboard

![NBA Settlement Dashboard](dashboard.png)

## Business Objective

Manually reviewing hundreds of market settlements is time-consuming and introduces the potential for human error.

This system automates that process by retrieving data from independent sources, calculating contract outcomes, and identifying settlement discrepancies.

## Initial Live Verification

December 16, 2026:

| Metric | Result |
|---|---:|
| NBA games retrieved | 26 |
| Matched market contracts | 1,636 |
| Verified settlement outcomes | 830 |
| Settlement discrepancies | 0 |
| Unmatched games | 0 |

Results reflect the initial live verification run.

## Key Features

- Real NBA scores retrieved from ESPN
- Real market contracts retrieved from Kalshi
- Automated data synchronization every five minutes
- Independent spread and total contract calculations
- Settlement discrepancy detection
- Searchable contract-level audit dashboard
- Persistent SQLite database
- Automated unit testing

## How It Works

1. Retrieve NBA schedules and final scores.
2. Retrieve prediction market contracts from Kalshi.
3. Match contracts to corresponding NBA games.
4. Independently calculate contract outcomes.
5. Compare calculated results against exchange-reported settlements.
6. Flag discrepancies and display results.

## Technical Skills Demonstrated

- Python
- API integration and JSON processing
- SQL and database management
- Data reconciliation
- Workflow automation
- Flask web development
- Exception handling
- Automated testing
- Git version control

## Running Locally

```bash
py -m pip install -r requirements.txt
py app.py
```

Open http://localhost:8080 in your browser.

No API credentials are required for the current implementation.

## Testing

```bash
py -m unittest -v test_settlement
```

## Limitations

This is an independent, read-only portfolio project, not a production settlement system. ESPN's public scoreboard endpoint is unofficial and may change. Unsupported contract rules, cancellations and unusual settlements require further review. The system currently retrieves a rolling three-day window of games.