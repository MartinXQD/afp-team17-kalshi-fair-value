# Input contract and units

The only example input in this checkout is synthetic.csv. Each example is one binary settlement. Probabilities and quote levels range from 0 to 1, depth counts contracts, and the first bid and ask describe the next update.

## Private inputs

Pass the project directory and the local production archive as separate arguments. The authorized team needs the exact Dec 15 snapshot, including the original Team 17 group ZIP, the Week 1 code and results, the project syllabus and memos, and the Light scripts, reports, versioned exports and raw edge files. The production folder must contain the existing processed manifest and active cleaned shards. The input inventory uses the original filenames in src/snapshot.py. A sorted content digest is independent of the private paths. Use only a trusted copy of the fixed group archive. The replay executes its reviewed phase2.py against its four compact Parquets.

|Field|Meaning|
|---|---|
|open_ns, close_ns, settled_ns|Official UTC open, close and published result times in nanoseconds|
|source_ns, receive_ns, strike_ns|Index observation, local receipt, and live strike receipt|
|archive_sha256, line_number|Private source identity and deterministic ordering within ties|
|best_bid_e8, best_ask_e8|YES price multiplied by 100 million|
|bid_size_e8, ask_size_e8|Displayed size multiplied by 100 million|
|sequence_status, connection_id, snapshot_receive_ns|Normalized continuity evidence|
|market, market_plus|Last valid-as-of midpoint at decision and one second later, with no rollback|
|settlement, strike, muD, sdD|USD levels or USD standard deviation|
|day, seconds|UTC open date and seconds before actual close|
|total, predictable, n|Scheduled rows, usable model rows and the comparison count in that table|
|delta_ll, delta_brier|Model minus market unless explicitly a before/after comparison|
|mid, realistic, cross|USD per eligible expiry, including zero decisions. Suffixes total and per_fill change the denominator.|
|mode, grid|First valid, literal first, depth-first or delayed entry, and debit precision in dollars|

Blank fields denote unavailable or inapplicable quantities. Read a scaled pilot row against its own market columns or scaled_common.csv. The 48 eligible pilot expiries are a subset of the 96 listed for the day. The 20 horizons are alternative policies. Never sum their counts or profits.
