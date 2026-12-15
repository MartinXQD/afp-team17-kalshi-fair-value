# Team 17 | Syllabus map
Status as of 15 December 2026 UTC. Owners below are proposed roles. The team still needs to assign names.

|Requirement|Evidence / state|Open issue and next step|Proposed lead|
|---|---|---|---|
|2.2 Workspace|E01 Isolated Git project and experiment register|Verify access with mentor. Drive and Silkcodex sync remain with team.|Coordinator|
|2.2 Capture|E02 Read-only local snapshots|Check clock logs and reconnect history. No deployment here.|Capture|
|2.3 Expiry unit, causal signals, timing|E03, E04 Pilot rerun and lag diagnostics|Enforce receive times, one row per expiry per horizon. Separate quote response from fills.|Evaluation|
|2.3 Fees, three lines, no invented mids|E05 Week 1 log, E08 event replay|Verify historical series schedule and precision. Exclude unilateral states.|Evaluation|
|2.3 Scoring, coverage and gates|E03, E06, E09 Paired scores and intervals|Carry all trials, report filter losses and avoid pooling horizons.|Research|
|2.3 Final test|E01 Reserved|Log forecasts prospectively in Week 4 only.|Evaluation|
|4 Market and curve baselines|E03 Midpoint reproduced, E07 ladder audit|Check compatible contracts and tails before fitting a curve.|Pricing|
|4 Model family|E03 A-D and E04 diagnostic variants|Separate intraday adjustment, t tails, volatility prior, flow and calibration.|Research|
|4 Book backtest and validation reserve|E08 Conditional execution, E01 split|Reconcile cash against event log. Keep latest week out of model work.|Evaluation|
|4 Dec 16 and Dec 20|E10 Check-in prepared|Resolve baseline and execution limits before the written update.|Coordinator|
|5 Single changes and walk-forward|E06 Frozen transfer plan|Gap one expiry, use published labels, compare loss and crossing on identical samples.|Research|
|5 Robustness and search count|E09 Expiry and block intervals|Add time cells, adjacent settings and double slippage on enough days.|Evaluation|
|5 Reproduction and freeze|E10 Tests and release record|Check raw replay parity, tag on Dec 26 only after review. Dec 27 report pending.|Engineering|

## Project map

- capture/ describes source timing and quality controls.
- data/ contains the input dictionary and synthetic examples.
- src/ contains the evaluation and replay programs.
- tests/ covers timing, settlement, simulation and inference.
- research/ holds aggregate evidence and charts.
- docs/ holds this map, protocol, check-in and evidence report.

Outside Git, the original project contains recorder/, processing/, research_processing/, team17_light/ and week1_research/. The audit keeps private inputs, per-expiry logs, QA renders and release packages separate.
