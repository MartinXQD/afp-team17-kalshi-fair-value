# Can a settlement model beat the Kalshi midpoint?

**Team 17 · KXBTC15M · 16 December check-in**

Capture through 2026-12-15 00:17:13 UTC, or 2026-12-14 16:17:13 in Los Angeles. The Dec 20 written update is pending.

At T-30 the frozen width adjustment had lower average loss than the midpoint on the **15 of 96 expiries with paired quotes** on Dec 7, with log loss 0.12336 versus 0.14778. Its 5 simulated fills fell short of the 25-fill threshold. One previously studied follow-up day leaves an after-fee advantage unproven.

[Two-page update](docs/Charlie_Week2_Update.pdf) · [Evidence PDF](docs/Evidence_Report.pdf) · [Readable report](docs/Evidence_Report.md) · [Evidence index](research/evidence_index.csv)

![Log loss differences and paired intervals at four prespecified horizons](research/paired.png)

## Settlement model

![A through D and the frozen width adjustment](research/model_path.png)

The first 30 official fixings are already partly observable at T-30. Conditioning on them changed forecasts substantially. Replacing the final starting observation with a faster price helped on Dec 6 and hurt on Dec 7. The scale only changes uncertainty. It reduced mean distribution loss by $0.079 on Dec 7, with a 95% interval for the change of [-0.227, +0.077] USD. Nominal 90% bands covered 84.4%.

### Paired Dec 7 outcomes at T-30

|Version|Paired / available|Log loss|Brier|Simulated fills|Crossing cents per eligible expiry|
|---|---:|---:|---:|---:|---:|
|A    Terminal price|15/96|0.32319|0.08649|14|+2.08|
|B    Future average|15/96|0.20950|0.04843|13|+2.10|
|C    Include known fixings|15/96|0.10676|0.03192|5|+5.81|
|D    Refresh at 5 Hz|15/96|0.12349|0.03938|7|+4.53|
|D    Frozen width adjustment|15/96|0.12336|0.04481|5|+1.31|
|Kalshi midpoint|15/96|0.14778|0.04814|-|-|

The interval for scaled crossing was [+0.31, +2.64] cents. These are one-unit historical scenarios. Dec 7 was already in the Week 1 holdout. The latest seven days were reserved from new scoring, and the Week 4 forward run remains untouched. The hourly ladders failed the strict joint test for rule equivalence and availability. No three-way result is claimed.

## Reproduce the study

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

## Navigate and audit

- [Syllabus and proposed owners](docs/outline.md), [prior lock](docs/protocol.md) and [capture restrictions](capture/README.md)
- [Snapshot](src/snapshot.py), [contract alignment](src/build.py), [pricing and fees](src/pricing.py), [event selection](src/events.py), [scoring](src/score.py), [reconciliation](src/checks.py) and [tests](tests/test_replay.py)
- [Coverage](research/coverage.csv), [settlement audit](research/settlement_audit.csv), [Light status](research/light_coverage.csv) and [external benchmark](research/benchmark_coverage.csv)
- [Scores](research/matched_scores.csv), [distribution measures](research/distribution_scores.csv), [timing](research/timing_scores.csv), [cost scenarios](research/three_cost_lines.csv) and [experiment register](research/experiment_register.csv)
- [Advancement checks](research/gates.csv) and [release policy](docs/allowlist.md)

## Attribution and limitations

The original Week 1 protocol and Week 1 benchmark belong to the Team 17 research record. The Team 17 group update supplied the single-day A-D design, basis, logistic, timing and scale studies. The audit adds an independent time-based replay and a frozen transfer. Original group code and vendor data stay with the team. See the [research sources](docs/Evidence_Report.md) and [fixed evaluation revision](https://github.com/MartinXQD/afp-team17-kalshi-fair-value/tree/c99b7cc370205280b71515040c9be35c85097cbe). No personal trading account was accessed. No live orders were submitted.
