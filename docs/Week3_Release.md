# Week 3 | Rebuild and publication inventory

The original revision and the Week 2 raw-input checks remain available in their original entry points. Week 3 uses the same pricing and fee implementation. The historical data license limits the public example to fictional inputs. The two real replay commands require a separately authorized normalized snapshot produced by the local research adapter. Keep output outside the source tree. Do not disable Python assertions.

```sh
python -m unittest discover -s tests
python src/run.py demo
python src/w3_run.py "$SNAPSHOT" "$NEW_PRIVATE_FOLDER"
python src/w3_controls.py "$SNAPSHOT" "$NEW_PRIVATE_FOLDER" "$NEW_CONTROLS_CSV"
```

## Input contract

The offline adapter resolves current published core and book revisions, verifies the registry and content, aligns the official calendar by actual opening, checks complete settlements and reads indexed continuous windows. It holds a private manifest of algorithm and input hashes. Local extraction, credentials and storage configuration are excluded from this release. This public command rebuilds from the normalized stage. A raw rebuild requires the team's local archive and processing environment.

The snapshot is a JSON object with config and a days array. Each day has day (UTC ISO date), schedule and file references named cohort, hz1, hz5, windows and events. References contain path and sha256. The program verifies the bytes against the trusted manifest. Files must be local. Windows and events can both be absent for prediction-only work.

- Schedule entries hold ticker, open_ns, close_ns, settled_ns, floor_strike, expiration_value and result. The cohort JSON has a records array with the same key clocks, 60-fixing reconciliation status, last_fixing_rx and observed strike history. The signed-off receipt and publication clocks govern eligibility. The historical stage field retains the prior allocation. Use the new split for this release.
- Each index Parquet has signed 64-bit source_ns, receive_ns and cents in ascending source order. Gaps remain gaps. Windows carry contract, opening, closing, decision, horizon, latest quoted state, coverage and break_ns. Event Parquets contain receipt and exchange clocks, snapshot, sequence, connection, prices and sizes in units of 10⁻⁸, source position and status. See [book selection](../src/w3_replay.py) and [synthetic fixtures](../tests/test_week3.py).
- The config pins the four leads, original scale map, reference start, exclusion boundary, protection and cap clocks, fee rate, minimum advantage, delay and prior oracle. Exact lead multipliers and date boundaries are in the [evidence](Week3_Evidence_Report.md) and [protocol](Week3_Protocol.md). Use 1,796,601,600,000,000,000 ns for dec7_anchor_ns, 1,796,691,531,578,105,317 for first_new_close_exclusive, 1,797,552,000,000,000,000 for cap_ns and 1,798,416,000,000,000,000 for week4. The local adapter also verifies reserve_ns at 1,797,572,195,422,996,125, seven days before the earlier required-feed cutoff. This precedes the later all-feed buffer start by about 78 seconds. The midnight cap protects both. The reserve check may move the cap earlier. It cannot unlock new days.
- Compare rebuilt aggregates to Week3_Comparison.csv. The private register maps to the accepted rows of the release register. The published register adds review labels, parameter provenance, separate supplemental controls and rejected QA results for transparency. The walk file omits training clock detail. The public calibration CSV excludes bins below five observations. Daily cumulative series, tables and two standalone charts are aggregates.

## Publication boundary

The earlier [allowlist](allowlist.md) applies. Only the paths below change across the two new commits. The PDF files contain the other aggregate figures. No raw vendor data, real trade rows, individual forecasts, signals, keys, personal details, source mappings or licensed team code are distributed. Historical financial simulations do not establish live fills.

## Reviewed paths

- `README.md`
- `docs/Week3_Data_Quality_Report.md`
- `docs/Week3_Evidence_Report.md`
- `docs/Week3_Executive_Summary_EN.pdf`
- `docs/Week3_Protocol.md`
- `docs/Week3_Release.md`
- `docs/Week3_Research_Report_EN.pdf`
- `research/Week3_Comparison.csv`
- `research/Week3_Experiment_Register.csv`
- `research/week3_ablation.csv`
- `research/week3_calibration.csv`
- `research/week3_cash_contrasts.csv`
- `research/week3_cells.csv`
- `research/week3_clocks.csv`
- `research/week3_comparison.png`
- `research/week3_controls.csv`
- `research/week3_cumulative.png`
- `research/week3_curve_daily.csv`
- `research/week3_excluded.csv`
- `research/week3_gates.csv`
- `research/week3_influence.csv`
- `research/week3_quality.csv`
- `research/week3_split.csv`
- `research/week3_timing.csv`
- `research/week3_volatility_cuts.csv`
- `research/week3_walk.csv`
- `src/w3_controls.py`
- `src/w3_replay.py`
- `src/w3_run.py`
- `src/w3_stats.py`
- `tests/test_week3.py`
