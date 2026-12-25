# KXBTC15M fair value near settlement

**AFP Team 17 · Week 3 · 25 December 2026**

The Week 2 advantage did not hold on a larger sample. At 30 seconds to expiry the fixed model trailed the market on both probability scores. Its 79 simulated fills lost **$2.3570 after fees**. Daily walk-forward calibration improved the point estimates but still lost $1.5164. **Defer the model freeze.**

[Two-page summary](docs/Week3_Executive_Summary_EN.pdf) · [Research report](docs/Week3_Research_Report_EN.pdf) · [Evidence](docs/Week3_Evidence_Report.md) · [Data quality](docs/Week3_Data_Quality_Report.md) · [Comparison](research/Week3_Comparison.csv) · [Experiment register](research/Week3_Experiment_Register.csv)

![Week 2 versus Week 3 fixed log loss gap and net per eligible expiry with paired intervals](research/week3_comparison.png)

## Research Question

After conditioning on already received index readings, can a settlement model improve on a fresh two-sided midpoint and still earn a positive net return when it crosses the spread?

## Week 3 Validation Results

|Fixed T−30 rule|Dec 7 historical reference|Dec 8–17 development|
|---|---:|---:|
|Scheduled in study|96|941|
|Predictable / paired|96 / 15|940 / 239|
|Signals / simulated fills|5 / 5|88 / 79|
|Model / market log loss|0.12336 / 0.14778|0.17600 / 0.16068|
|Model / market Brier|0.04481 / 0.04814|0.04671 / 0.04510|
|Crossing total after fees|+$0.1959|−$2.3570|
|Net per eligible expiry|+$0.01306|−$0.00986|

## Model vs Market

Lower losses are better. All rows share the same 239 closing events. Each trading policy stands alone.

|Version|Log loss|Brier|Fills|Net USD|
|---|---:|---:|---:|---:|
|Kalshi midpoint|**0.16068**|**0.04510**|—|—|
|A · Terminal|0.32385|0.09330|222|−0.7986|
|B · Future average|0.25413|0.07491|181|−1.1275|
|C · Known fixings|0.17726|0.04891|81|−0.4034|
|D · Fast update|0.17472|0.04791|72|−0.7193|
|D_scaled · Fixed width|0.17600|0.04671|79|−2.3570|
|EWMA · Week 1|0.17585|0.04891|70|−0.8012|
|D_walk · Daily width|0.16947|0.04664|72|−1.5164|

## Statistical Evidence

[Predeclared gates](research/week3_gates.csv) pass on settlement agreement (941/941), paired count (239 ≥ 80), fills (79 ≥ 25) and the old oracle check. All three inferential tests fail.

|Fixed rule|Estimate|95% paired interval|Advancement requirement|
|---|---:|---:|---|
|Log loss minus market|+0.01532|[−0.00542, +0.04078]|Upper bound below zero|
|Brier minus market|+0.00161|[−0.00239, +0.00587]|Upper bound below zero|
|Net USD per eligible expiry|−0.00986|[−0.03371, +0.01186]|Lower bound above zero|

The [protocol](docs/Week3_Protocol.md) prescribes 10,000 paired expiry draws with seed 612. Circular eight-expiry blocks give the same decision. The daily walk uses published past outcomes, a one-expiry embargo and a single width change. Its crossing mean is −$0.00634 per eligible expiry with 95% limits of −$0.02683 and +$0.01523.

## Settlement Mechanism

The outcome compares the half-up rounded average of the final 60 one-second BRTI fixings with the official strike. Equality pays YES. Every observation has a source clock and a distinct receipt clock.

## Model Framework

C conditions on the observed sum and the covariance of remaining fixings. D adds a visible 5 Hz observation with a fractional variance-time correction. The original scale comes from 6 December. Across 940 forecasts, D lowers price CRPS by $0.1834 relative to C. The frozen adjustment produces only 82.98% coverage for nominal 90% intervals. See [model contrasts](research/week3_ablation.csv), [timing](research/week3_timing.csv) and [daily fits](research/week3_walk.csv).

## Data Coverage

Latest local receipt was 25 December 05:37:53 UTC. Complete Light deliveries end on the 24th. Of 944 openings on 8–17 December, three previously studied closes were excluded. One history gap and 701 further one-sided decisions leave 239 comparisons. [Daily inventory](research/week3_quality.csv) · [Time split](research/week3_split.csv). The suffix from 18 December is unscored.

## Transaction Costs

The rule buys one unit on the first feasible two-sided event after a qualifying signal, with a strict two-second limit and a depth check on that event. The same fixed fills lose $2.1208 at midpoint, $2.2981 with 75% of the half-spread and $2.3570 at crossing, including each line's own fee. The [evidence report](docs/Week3_Evidence_Report.md) documents the fee assumptions, delay and double slippage.

![Separate cumulative day-end simulated net balances for seven policies](research/week3_cumulative.png)

## Week 2 Results

The prior 7 December calculation reproduced on the archived inputs. The original [two-page update](docs/Charlie_Week2_Update.pdf), [evidence PDF](docs/Evidence_Report.pdf), [readable evidence](docs/Evidence_Report.md), [research index](research/evidence_index.csv) and [Week 2 repository](https://github.com/MartinXQD/afp-team17-kalshi-fair-value/tree/48280f128e1694ab2440bb3df3f09dd8c500fb7a) remain available.

## Limitations

The comparison covers ten historical dates with substantial quote selection. Neither displayed liquidity nor modeled fees guarantee an actual fill. The hourly ladders lack established settlement equivalence. The 300-second positive total is an uncertain coverage diagnostic. No horizon or subgroup replaces the primary result.

## Next Steps

Retain D for stability checks, investigate calibration on separately approved data and keep the Week 4 streaming test independent. The release contains no formal freeze tag or live trading instructions.

## Reproducibility

The tests and fictional demo run offline with [pinned packages](requirements.lock). The [Week 3 input contract](docs/Week3_Release.md) describes private reconstruction. The historical pipeline keeps its original input checks.


Tested with Python 3.13.9 and the analysis packages in [requirements.lock](requirements.lock). Use an environment with those versions installed. Both commands below run offline with synthetic data.

```sh
python src/run.py demo
python -m unittest discover -s tests
```

The demo reports two synthetic fills. For licensed reconstruction define PROJECT, ARCHIVE and OUT as described in the [input contract](data/README.md). The working directory must be the repository root. The following command reruns the reviewed original pilot in isolation and rebuilds the study from the pinned processed snapshot.

```sh
python src/run.py real "$PROJECT" "$ARCHIVE" "$OUT"
```

A separate pilot-only command is `python src/pilot.py "$PROJECT" "$OUT"`. The full run checks a location-independent multiset of input hashes, can resume validated book shards, and writes private logs outside this checkout. Compare OUT/aggregate with the corresponding study tables here. The evidence index, figures and documents are release materials. The entry point rebuilds the underlying figures' numbers. A raw recorder rebuild requires separate team access.

## Week 1 and Week 2 archive

- [Syllabus and proposed owners](docs/outline.md), [prior lock](docs/protocol.md) and [capture restrictions](capture/README.md)
- [Snapshot](src/snapshot.py), [contract alignment](src/build.py), [pricing and fees](src/pricing.py), [event selection](src/events.py), [scoring](src/score.py), [reconciliation](src/checks.py) and [tests](tests/test_replay.py)
- [Coverage](research/coverage.csv), [settlement audit](research/settlement_audit.csv), [Light status](research/light_coverage.csv) and [external benchmark](research/benchmark_coverage.csv)
- [Scores](research/matched_scores.csv), [distribution measures](research/distribution_scores.csv), [timing](research/timing_scores.csv), [cost scenarios](research/three_cost_lines.csv) and [experiment register](research/experiment_register.csv)
- [Advancement checks](research/gates.csv) and [release policy](docs/allowlist.md)

## Attribution and limitations

The original Week 1 protocol and Week 1 benchmark belong to the Team 17 research record. The Team 17 group update supplied the single-day A-D design, basis, logistic, timing and scale studies. The audit adds an independent time-based replay and a frozen transfer. Original group code and vendor data stay with the team. See the [research sources](docs/Evidence_Report.md) and [fixed evaluation revision](https://github.com/MartinXQD/afp-team17-kalshi-fair-value/tree/c99b7cc370205280b71515040c9be35c85097cbe). No personal trading account was accessed. No live orders were submitted.
