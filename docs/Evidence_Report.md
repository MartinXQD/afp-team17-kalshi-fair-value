# KXBTC15M | Week 2 evidence report

AFP Team 17 · 16 December check-in · Dec 15 00:17:13 UTC   /   Dec 14 16:17:13 Los Angeles   /   2026

## E01   /   DESIGN | What the evidence supports

Team 17 is testing whether known index fixings improve a 15-minute Bitcoin contract forecast relative to Kalshi. The clearest gain over the terminal model came from including the observed part of the closing minute. Only 15 of 96 expiries on the one follow-up day had a two-sided midpoint at T-30. The strategy does not clear its advancement screen.

### Three records with overlapping expiries

| Study | Window, UTC | Evidence unit | Status |
|---|---|---|---|
| Week 1 | Dec 5-10 | 509/511 complete | Rebuilt settlements |
| Week 1 screen | Dec 7-8 | 16 pairs / 5 fills | Old log reconciled |
| Team pilot | Dec 6 | 23/96 paired | Original rerun |
| Fixed transfer | Dec 7 | 15/96 paired | New model replay |

All dates are in 2026 and grouped by UTC open. A midnight close belongs to the prior open day. The pilot includes 95 Week 1 training contracts and the one embargoed contract. All 96 Dec 7 openings were in the old 99-expiry Week 1 holdout. Neither day is blind. Do not add these counts.

### Boundary and prior exposure

Local capture runs from Dec 5 to 2026-12-15 00:17:13.727676210 UTC (2026-12-14 16:17:13.727676210 Los Angeles). The last common source time was 00:13:34.226027535 UTC on Dec 15. With no newer seven-day boundary in the old protocol, we reserved Dec 8 00:17:13.727676210 UTC onward. The last development close is Dec 8 00:00 UTC. This also protects seven full days measured from the earlier common endpoint.

The earlier Week 1 study scored through Dec 8 and checked settlement into Dec 10. We consulted prior aggregates and labels for reconciliation. No new forecasts were scored in the reserved week. Dec 5 is a partial control, Dec 6 is the calibration experiment and Dec 7 is the sole later development day. Week 4 remains prospective.

### Audit trail

The Dec 16 check-in is ready for discussion. The Dec 20 written update remains open. The companion outline assigns proposed roles for syllabus sections 2.2, 2.3, 4 and 5. No collaboration or cloud workspace changes are implied.

[Design frozen before new scores   /   d9e50c2](https://github.com/MartinXQD/afp-team17-kalshi-fair-value/blob/d9e50c2e0d3aa9e4573c4e4e9f4059def64e6249/docs/protocol.md)

[Reproduction code   /   c99b7cc370205280b71515040c9be35c85097cbe](https://github.com/MartinXQD/afp-team17-kalshi-fair-value/tree/c99b7cc370205280b71515040c9be35c85097cbe)

## E02   /   INPUTS | Clocks, coverage and missing history

Production edges come from the first and final sealed archives, including the last three chunks per feed. Times below are on Dec 5 and Dec 15 UTC. The right column is Dec 14 in Los Angeles. They describe local receipt, not venue uptime.

| Source | Shards | First UTC | Last UTC | Last PST |
|---|---|---|---|---|
| brti | 2,803 | 06:42:23.038 | 00:13:34.226 | 16:13:34.226 |
| kalshi | 41,725 | 06:42:23.522 | 00:15:31.504 | 16:15:31.504 |
| coinbase | 2,804 | 06:42:23.224 | 00:17:13.727 | 16:17:13.727 |
| binance_us | 2,803 | 06:42:24.090 | 00:14:07.090 | 16:14:07.090 |

### Light exports and the validation reserve

The launcher calls team17_light/main.py, then inventory and delivery. Core and sampled BBO exports have independent revisions. We used their latest reports for quality only on reserved dates. The last run reached delivery. The archive configuration listed no external roots. No shared desktop folder was present.

| Open date | Revision C/B | 1 Hz | 5 Hz | Matched | T-30 pairs | Quality |
|---|---|---|---|---|---|---|
| 12-07 | 2/2 | 86,400 | 432,000 | 96 | 15 | PASS |
| 12-08 | 2/2 | 86,400 | 432,000 | 96 | 26 | PASS |
| 12-09 | 2/2 | 86,397 | 431,981 | 96 | 24 | WARNING |
| 12-10 | 3/3 | 86,385 | 431,924 | 88 | 24 | WARNING |
| 12-11 | 2/2 | 86,400 | 432,000 | 96 | 25 | PASS |
| 12-12 | 1/1 | 86,397 | 431,981 | 96 | 32 | WARNING |
| 12-13 | 1/1 | 86,400 | 432,000 | 96 | 32 | WARNING |
| 12-14 | 1/1 | 86,400 | 432,000 | 96 | 18 | PASS |
| 12-15 | -/- | 815 | 4,072 | 0 | N/A | INCOMPLETE |

Dec 6-14 contain nine whole UTC dates. Six have full 1 and 5 Hz counts. Dec 9, 10 and 12 have gaps. Dec 10 excluded eight maintenance slots and had 186 slow receipts over two seconds late. Dec 13 has full counts but one late slow and four late fast ticks. Dec 15 is partial. Its 72 official labels do not supply missing live prices.

### Development inputs

We streamed 2,622 active book shards and 501 market shards. Neither set contained duplicate file hashes or overlapping receive ranges within type. Event identity uses archive digest plus line. Development grids have no repeated timestamps or receipt reversals. The first index day has 62,254 slow and 311,267 fast observations. Independent NTP offset evidence remains unverified.

## E02   /   E03   /   ELIGIBILITY | Which expiries can be scored?

### Level 1   /   Official outcome and index

Summing integer cents on [T - 60s, T), adding 30 and dividing by 60 with integer truncation reproduces 509/509 complete outcomes, including 9 half-cent cases. YES includes equality, with 0 observed ties. We also reproduced 508 opening strikes among complete outcomes. Dec 10 closes at 16:00 and 16:15 UTC lack complete index windows in the Week 1 snapshot.

The official close fixes the window. Publication time is stored separately. Live metadata must precede the decision. A missing local tick does not prove a venue outage. The CRYPTO fallback addresses missing or incomplete exchange data, and a review may intervene. We exclude unverified outcomes. We never use a REST repair as historical signal input.

### Level 2   /   Latest prior quote, by UTC open date

| Date | Lead | Listed | Predictable | One-sided | Paired | 10-90% |
|---|---|---|---|---|---|---|
| Dec 5 | 30s | 70 | 69 | 55 | 14 | 1 |
| Dec 6 | 30s | 96 | 96 | 73 | 23 | 2 |
| Dec 7 | 30s | 96 | 96 | 81 | 15 | 2 |
| Dec 7 | 60s | 96 | 96 | 45 | 51 | 10 |
| Dec 7 | 120s | 96 | 96 | 7 | 89 | 21 |
| Dec 7 | 300s | 96 | 96 | 0 | 96 | 69 |

Each row counts one expiry once. Require positive depth on both sides and a noncrossed YES book within two seconds. Keep the latest state even if one-sided. No other quote filters removed a predictable expiry on these rows. Missing, stale, sequence and invalid counts are in coverage.csv. No backtracking to an earlier tradable midpoint.

### Level 3   /   Replayable update and trade tape

The legacy recorder missed the opening on 49 rollovers per the Week 1 audit. The Dec 5 changeover around 18:52 UTC also lost 205 prints. We excluded REST repairs. Local gaps interrupt variance warm-up. One Dec 5 contract lacks a live strike and 11 additional horizon rows fail warm-up. Dec 5 therefore contributes 69 predictable T-30 expiries.

Signal windows use numbered reconstructed book states, snapshot receipt and connection identity. All 15 Dec 7 paired T-30 windows have a later print within two seconds. Prints support market activity only. Liquidity at displayed depth cannot guarantee our place in a queue.

## E03   /   MODELS | From terminal price to the closing average

At decision d = T - h, take the latest 1 Hz observation received strictly before d. Call its value S and time t. Let K be the disclosed strike, L the sum of m known closing fixings, r = 60 - m and J the whole steps from t to T - 1 second. Estimate sigma as the RMS of 300 consecutive one-second USD changes. Exclude gaps and zero volatility.

### The four team models

Define w(j) = min(J - j + 1, r) for j = 1,...,J and W = sqrt(sum w(j)^2). Common price shocks enter several remaining fixings. Summing independent marginal variances would lose that covariance. Phi is the standard normal CDF.

| Model | Mean used | Forecast SD | YES probability |
|---|---|---|---|
| A   Terminal | S | sigma sqrt(J) | Phi((S - K) / SD) |
| B   Future only | S | sigma W / r | Phi((S - K) / SD) |
| C   Conditioned | (L + r S) / 60 | sigma W / 60 | Phi((mean - K) / SD) |
| D   Fast origin | (L + r F) / 60 | See below | Phi((mean - K) / SD) |

F is the last prior 5 Hz price within t's second. If it is delta seconds newer than S, D variance equals C variance minus delta times (r sigma / 60)^2. F changes only the origin and the first shock exposure. Every official fixing stays at 1 Hz. A-C remain available when F is unavailable.

### What changed between specifications

Original A-D use a continuous K. The cent variants replace it by K - 0.005 for a rounded, inclusive payoff. At T-30 on Dec 7 this moved D log loss by +0.00004. Week 1 EWMA uses squared log returns with a 60-second half-life, a 300-return initialization after gaps and a 0.000001 floor. Its USD scale is S times log volatility.

Only log loss clips probabilities, at [0.001, 0.999] in common scores and [0.0001, 0.9999] in Week 1. Log loss is minus the log probability assigned to the outcome. Brier is the squared raw probability error. Both are averaged by expiry. One market probability does not identify a distribution.

### Distribution calibration

Fit k = sqrt(mean(((settlement - mean D) / SD D)^2)) by horizon. Scale only D's SD. Gaussian CRPS equals SD times [z(2 Phi(z) - 1) + 2 phi(z) - 1/sqrt(pi)], with z the standardized error. Lower is better. Central 90% intervals use mean +/- 1.64485 SD.

## E03   /   E04   /   REPLICATION | What the original Dec 6 pilot found

We ran the team's unmodified phase2.py with its four compact Parquets. It calls phase1.py, model.py, intraday.py and timing.py. All 19 tables matched the supplied CSVs numerically. The pilot reference ZIP was used only for hash regression. We did not run the original full-ZIP extract. The separate clock-based replay matched all 1,920 A-D rows within 3e-13.

| T-30, Dec 6 | n | Log loss | Brier | LL minus mid | Paired 95% CI |
|---|---|---|---|---|---|
| A | 23 | 0.26944 | 0.07022 | +0.22877 | [+0.1663, +0.2945] |
| B | 23 | 0.17253 | 0.04463 | +0.13187 | [+0.0740, +0.1963] |
| C | 23 | 0.05931 | 0.01216 | +0.01864 | [+0.0057, +0.0339] |
| D | 23 | 0.04723 | 0.01073 | +0.00657 | [-0.0039, +0.0220] |
| market | 23 | 0.04066 | 0.00795 | +0.00000 | [+0.0000, +0.0000] |

### Fit 47, leave one out, check the next 48

The final training result was public before evaluation. At T-30, 41/48 distribution scores improved. CRPS changed from $3.78820 to $3.28578. Both point forecasts have MAE $4.035. At T-60 the scale hurt, from $16.37271 to $16.46690. The check segment has just 8 paired T-30 prices. Its scaled log loss of 0.00584 compares with 0.02589 on those same pairs.

### Extensions retained, including losses

At 60s, 25 matched checks gave log loss 0.09691 for the midpoint, 0.09528 for rolling penalized logistic calibration and 0.09729 for the hybrid. The penalty was 4 with one expiry omitted. These are auxiliary forecasts.

At 300s, 48 matched checks gave log loss 0.26491 for the midpoint, 0.30609 for rolling penalized logistic calibration and 0.30550 for the hybrid. The penalty was 4 with one expiry omitted. These are auxiliary forecasts.

Coinbase basis minus its trailing median shifted 30-second MAE by $-0.018 over 1,440 windows in 48 blocks, 95% interval [-0.265, +0.212]. The basis is a price difference, distinct from trade flow. At first 5-point disagreement, 45 expiries gave D minus market loss -0.00262, interval [-0.04526, +0.04496].

The pilot also separated price and clock changes, tracked +1s and +5s mids, checked 3 and 10 point gaps, and simulated a single contract. Follow-up snapshots cannot establish the first executable quote.

## E05   /   HISTORICAL CONTROL | The locked Week 1 test remains separate

The original market sample ended Dec 8 at 00:58:51.578105317 UTC. Training closes ended Dec 6 at 23:45. One expiry was omitted. The next 99 openings formed a chronological holdout. The 16 T-30 pairs are archived results. We recomputed settlements and the EWMA fill-log arithmetic. We did not rerun the old holdout prediction search.

### Original scoring convention

| Sample | Expiries | Mid LL | EWMA LL | Mid Brier | EWMA Brier |
|---|---|---|---|---|---|
| T-30 | 16 | 0.13883 | 0.09313 | 0.04513 | 0.02872 |
| Pooled | 99 | 0.34027 | 0.34312 | 0.11141 | 0.11412 |

The settlement EWMA improved log loss by 0.20879 versus the equal-volatility terminal approximation, 95% interval [+0.07089, +0.32061]. The market comparison is a separate question. Pooled scores weight observed horizons equally within expiry and then average expiries.

### Original threshold decisions

| Test | Bar | Week 1 | Status | Dec 7 scaled | Status |
|---|---|---|---|---|---|
| Comparable expiries | >= 80 | 16 | INSUFFICIENT | 15 | INSUFFICIENT |
| Full crossings | >= 25 | 5 | INSUFFICIENT | 5 | INSUFFICIENT |
| Lower LL gain | > 0 | -0.005257 | FAIL | +0.009260 | PASS |
| Lower Brier gain | > 0 | -0.000613 | FAIL | +0.000228 | PASS |
| Lower crossing USD | > 0 | -0.004825 | FAIL | +0.003093 | PASS |

Week 1 settlement passed. The non-realizable outcome oracle earned +7.61 cents per eligible expiry with a lower bound of +1.32 cents, so the ceiling passed. Neither screen advances. These are study thresholds. The Dec 7 checks are exploratory and reuse previously examined contracts.

### Accounting check

Week 1 totals for mid, modeled and crossing were $0.8802, $0.8740, $0.8719. Crossing was $0.17438 per fill or +5.45 cents per eligible expiry, interval [-0.48, +15.89]. The reported pooled crossing estimate was -0.84 cents. No pooled profit is treated as deployed capital.

The original bootstrap used 2,000 expiry draws, seed 217. Its reference score file reports market minus model. The new score files use model minus market. The gate above converts both to improvement.

## E06   /   TRANSFER | One subsequent day with fixed parameters

We held the Dec 6 multipliers fixed for every Dec 7 opening. The 1 Hz and 5 Hz clocks and the model inputs come from the archived live projection. All 1,920 strike timestamps and fast receipts agree with the latest Light panel. Its 1,559 available midpoints match the event reconstruction exactly.

### Distribution scoring across all 96 expiries

| Lead | Scale | D CRPS | Scaled CRPS | Change 95% CI | Better | MAE |
|---|---|---|---|---|---|---|
| 30s | 0.6533 | 4.861 | 4.782 | [-0.227, +0.077] | 62/96 | 6.59 |
| 60s | 1.0381 | 15.789 | 15.830 | [-0.008, +0.086] | 28/96 | 21.87 |
| 120s | 0.9960 | 33.631 | 33.627 | [-0.015, +0.007] | 60/96 | 46.16 |
| 300s | 0.9794 | 79.229 | 79.434 | [+0.088, +0.330] | 43/96 | 111.89 |

All CRPS, interval widths and mean absolute errors are in USD. At 30 seconds the change was -0.079 versus -0.502 in the pilot check. Width shrank from $34.23 to $22.36, but 90% coverage fell from 96.9% to 84.4%. The mean stayed fixed. We see undercoverage and weak evidence of an average CRPS gain.

### Paired forecasts at T-30

| Model | n | Log loss | Brier | LL difference 95% | Brier difference 95% |
|---|---|---|---|---|---|
| A | 15 | 0.32319 | 0.08649 | [-0.0687, +0.3414] | [-0.0586, +0.1036] |
| B | 15 | 0.20950 | 0.04843 | [-0.1832, +0.2280] | [-0.0983, +0.0650] |
| C | 15 | 0.10676 | 0.03192 | [-0.1374, +0.0142] | [-0.0503, +0.0015] |
| D | 15 | 0.12349 | 0.03938 | [-0.1014, +0.0252] | [-0.0351, +0.0081] |
| D_scaled | 15 | 0.12336 | 0.04481 | [-0.0436, -0.0093] | [-0.0086, -0.0002] |
| EWMA | 15 | 0.09952 | 0.03063 | [-0.1443, +0.0059] | [-0.0521, +0.0005] |
| market | 15 | 0.14778 | 0.04814 | - | - |

All 96 predictable outcomes gave scaled D loss 0.02012 and Brier 0.00700. Only the paired table permits a price comparison. On the 15 pairs, scaled D beat the midpoint by 0.02442 in log loss and 0.00333 in Brier. It had higher Brier than D and both losses exceeded C. Width calibration alone is not an established improvement.

### Precision and timing

Among 14 comparable now/+1s expiries, scaled D loss was 0.13210 now and 0.13246 when refreshed. Midpoint loss moved from 0.15823 to 0.16515. The frozen probability's loss is unchanged. Delaying C inputs by 1s raised loss from 0.10676 to 0.11668 on all 15 pairs.

## E07   /   EXTERNAL BENCHMARK | Why there is no three-way score

We joined KXBTCD thresholds and KXBTC ranges to actual KXBTC15M closes and decision times. Only prior creation metadata and fresh external two-sided quotes qualify. We excluded the target series. The external records identify the same BRTI minute and two decimals. Exact rule equivalence fails the conservative check below.

### Dec 7 overlap, out of 96 possible expiries per lead

| Lead | Series | On hour | Terms | Fresh | With mid | Max quotes | Spans target |
|---|---|---|---|---|---|---|---|
| 30s | KXBTCD | 24 | 24 | 7 | 1 | 1 | 0 |
| 30s | KXBTC | 24 | 24 | 12 | 1 | 2 | 0 |
| 60s | KXBTCD | 24 | 24 | 24 | 14 | 3 | 2 |
| 60s | KXBTC | 24 | 24 | 24 | 14 | 4 | 0 |
| 120s | KXBTCD | 24 | 24 | 24 | 22 | 4 | 9 |
| 120s | KXBTC | 24 | 24 | 24 | 22 | 6 | 0 |
| 300s | KXBTCD | 24 | 24 | 24 | 24 | 9 | 22 |
| 300s | KXBTC | 24 | 24 | 24 | 24 | 9 | 0 |

Fresh counts expiries with any qualifying external quote. With mid also requires a valid target midpoint. The last column counts bracketing threshold quotes or a complete range grid including tails before the exception-rule screen. At T-30 each series overlaps a target quote on just one expiry. No T-30 strike pair brackets the target.

### Eligibility before fitting

The BTC terms address absent data and a later availability provision. CRYPTO explicitly covers incomplete data as well. We could not establish identical exceptional handling, so no lead qualifies for an unconditional curve. Earlier creation records are also incomplete. At T-30 on Dec 6 we verified metadata for 23 threshold and 19 range expiries, each out of 24 hourly closes.

On cent prices, strictly above K means at least K plus one cent. Between includes both endpoints. For compatible contracts, project midpoint survival probabilities onto a decreasing sequence with inverse spread-squared weights. A lower strike bounds the target from above and a higher strike bounds it from below. Outside their span retain the trivial missing side, 0 or 1. No point extrapolation.

A range grid needs disjoint intervals and both tails. Weighted least squares must impose nonnegative masses summing to one. These routines are tested on synthetic inputs only. Request a decision on complete-data-only bounds. For any approved comparison require simultaneous quotes, then disclose any interior linear interpolation separately. Logistic calibration stays secondary.

## E08   /   EXECUTION | How the simulated trades were priced

Choose the larger of p minus the YES ask and 1 - p minus the NO ask after the corresponding taker fee. Require at least one cent of remaining edge. Buy one contract once per horizon and hold to settlement. The old rule selects the first future valid two-sided quote within two seconds, before close and on the same connection. Reject a break or insufficient size on the chosen side.

The literal first update cannot skip an invalid event. Depth-first can wait for enough displayed size within the same limit. The latency case requires strictly more than 250 ms. Each rule is separate. A failed signal or unfilled order contributes zero to its eligible denominator. Do not add profits across leads.

### T-30 costs in cents per eligible expiry, Dec 7

| Version | Signals | Fills | Mid | Modeled | Cross | Crossing 95% CI |
|---|---|---|---|---|---|---|
| A | 14 | 14 | +2.24 | +2.12 | +2.08 | [-5.46, +14.45] |
| B | 13 | 13 | +2.25 | +2.14 | +2.10 | [-5.44, +14.46] |
| C | 5 | 5 | +5.87 | +5.83 | +5.81 | [-0.49, +17.15] |
| D | 7 | 7 | +4.63 | +4.56 | +4.53 | [-3.11, +16.70] |
| D_scaled | 5 | 5 | +1.36 | +1.32 | +1.31 | [+0.31, +2.64] |
| EWMA | 5 | 5 | +5.87 | +5.83 | +5.81 | [-0.49, +17.15] |

Scaled D produced 5 simulated fills among 15 eligible expiries. At the same events, mid uses the chosen midpoint, modeled pays 75% of the half-spread beyond mid and full crossing pays the ask. Total crossing $0.1959 equals $0.03918 per fill or $0.01306 per eligible expiry. Both alternate first-quote rules gave +1.31 cents. The 250 ms case gave +0.99 cents.

### Fee evidence and scenario scope

Kalshi's July 7 schedule and Dec 10 series snapshot support quadratic multiplier one with no historical changes returned. For one purchase at P, round 0.07 P (1 - P) upward to a microdollar. Round the combined debit up to $0.0001 for the direct scenario. At $0.51 the fee is $0.0175. A one-cent grid instead gives $0.02 and changed the scaled screen to 4 fills, +1.00 cents per eligible expiry.

No personal membership was queried. These are modeled single-fill debits, with no maker rebates, no order-level accumulation across fills and no settlement fee. Hypothetical mid and modeled prices can be off tick. Historical prints do not guarantee execution. Use crossing for decisions.

## E09   /   ROBUSTNESS | The apparent gain depends on the sample

New comparisons resample complete expiry differences 10,000 times with seed 612. We report percentile 95% intervals and circular blocks of eight adjacent eligible expiries. Every horizon is separate. An expiry may appear in several diagnostics but never multiplies the evidence count.

### Scaled D against the midpoint, Dec 7

| Lead | Pairs | LL gap | Brier gap | Cross, cents | Crossing 95% CI |
|---|---|---|---|---|---|
| 30s | 15/96 | -0.02442 | -0.00333 | +1.31 | [+0.31, +2.64] |
| 60s | 51/96 | -0.00669 | +0.00206 | +1.92 | [-3.51, +8.54] |
| 120s | 89/96 | +0.00357 | +0.00387 | -1.97 | [-5.51, +1.96] |
| 300s | 96/96 | +0.01518 | +0.00584 | -2.33 | [-6.82, +1.81] |

The 30s signal was locked first. At 60s Brier deteriorated, at 120s and 300s both scores and the crossing mean were unfavorable. At T-30 the eight-expiry block intervals were [-0.03958, -0.01248] for loss, [-0.00643, -0.00074] for Brier and [+0.41, +2.20] cents for crossing. Block CRPS change was [-0.210, +0.057] USD.

### Daily sensitivity and influence

| Day | Version | Pairs | LL gap | Lag-one corr. | Leave-one-out range |
|---|---|---|---|---|---|
| Dec 5 | D | 14 | +0.01421 | -0.114 | [+0.00647, +0.01581] |
| Dec 6 | D | 23 | +0.00657 | -0.063 | [-0.00003, +0.00781] |
| Dec 7 | D | 15 | -0.02430 | -0.223 | [-0.03492, +0.00981] |
| Dec 6 | D_scaled | 8 | -0.02005 | -0.531 | [-0.02284, -0.01385] |
| Dec 7 | D_scaled | 15 | -0.02442 | -0.020 | [-0.02621, -0.01759] |

Raw D changes sign across days. Scaled D has one small pilot subset and one subsequent day. The lag statistic describes neighboring paired losses within each day. Between-day dependence and a day bootstrap cannot be estimated credibly from one transfer day. A favorable conditional interval cannot settle that uncertainty.

### Scope of the search

The experiment register retains 985 day, lead and version rows, including market comparisons. Core controls include five-second volatility, a t(5) CDF, stale inputs, cent boundaries, and isolated D price and variance changes. The latter two are mechanism checks. No adjustment for multiple comparisons was made. Exploratory rankings do not choose a new lead.

Time-of-day volatility, Deribit priors, constituent exchange order flow and moneyness-cell recalibration remain open. The pilot tested Coinbase basis and a market hybrid. Week 1 Kalshi Flow was a separate exploratory study. No deep network, paid feed or live order was used here.

## E10   /   REPRODUCTION | Audit trail and next decisions

Fresh checkout and cached replay produced identical tables and ledger. The local ledger contains 322,850 policy decisions, including repeated scenarios and no-trades. Across 4,625 cost configurations the maximum total discrepancy was $0.0000, with 0 cases of crossing above mid. The offline suite passed 16 tests. Private data stay outside Git.

### Evidence map

| ID | Evidence | Aggregate CSV stem | Entry |
|---|---|---|---|
| E01 | Design and overlap | settlement_audit | snapshot.py |
| E02 | Source quality | light_coverage | build.py |
| E03 | Pilot replication | reproduction_checks | pilot.py |
| E04 | Pilot extensions | pilot_rolling_scores | pilot.py |
| E05 | Week 1 screen | week1_log_check | checks.py |
| E06 | Fixed scale | distribution_scores | pricing.py |
| E07 | External curves | benchmark_coverage | checks.py |
| E08 | Event replay | three_cost_lines | events.py |
| E09 | Paired gates | gates | score.py |
| E10 | Integrity | log_reconciliation | run.py |

Use research/evidence_index.csv for row keys and the full command. The private run needs the original frozen snapshot. Reproduction begins with cleaned event partitions, archived live projections and the group package. Raw seven-feed rebuilding and independent proof of every upstream sequence are outside this check.

### Run from the repository root

```sh
python src/run.py demo
python -m unittest discover -s tests
python src/run.py real "$PROJECT" "$ARCHIVE" "$OUT"
```

PROJECT holds the original project, ARCHIVE the captured inputs and OUT a separate private folder. See data/README.md. Keep the results in OUT/aggregate and all expiry details in OUT. The original pilot can also run with python src/pilot.py "$PROJECT" "$OUT".

### Dec 20 and Week 3

Agree on the external benchmark scope before the written update. Expand the development sample as the seven-day window advances. Test one refinement at a time with published labels, a full expiry gap and double slippage. Review neighboring settings and time cells. Review the freeze on Dec 26 and keep the Dec 28 streaming test prospective.

## SOURCES   /   ATTRIBUTION | Sources and responsibilities

### Research lineage

The UCLA Anderson AFP Team 17 Week 1 direction memo, feasibility study and locked protocol supply the historical baseline. The group update archive supplies the A-D family and both rounds of exploratory analysis. It identifies Team 17, without an individual authorship or redistribution grant for the supplied code. Those files are not republished.

The Week 2 audit independently aligns events by ticker and receipt, carries fixed pilot parameters forward, checks the ladder terms and replays the cost rules. The group scripts are only executed locally against their checked inputs. The pilot reference bundle is a hash cross-check. These contributions should be cited separately.

### Reading and official records

Fóghnan Trading, Short-Horizon Forecasting of Kalshi Bitcoin Contracts, four-week syllabus, sections 2.2, 2.3, 4 and 5, and Literature Review v1.0. The review motivates testing short-lived volatility information against live prices. External findings are background. All performance numbers here come from Team 17 records or this replay.

[Kalshi fee schedule, effective July 7, 2026](https://kalshi.com/docs/kalshi-fee-schedule.pdf)

[Kalshi balance precision and trade fee rounding](https://docs.kalshi.com/getting_started/fee_rounding)

[Exchange series fee changes and historical query](https://docs.kalshi.com/api-reference/exchange/get-series-fee-changes)

[BTC terms for the hourly strikes and ranges](https://assets.kalshi.com/contract_terms/BTC.pdf)

[CRYPTO terms for the 15-minute series](https://assets.kalshi.com/contract_terms/CRYPTO.pdf)

[KXBTCD official series record](https://api.elections.kalshi.com/trade-api/v2/series/KXBTCD)

[KXBTC official series record](https://api.elections.kalshi.com/trade-api/v2/series/KXBTC)

[KXBTC15M official series record](https://api.elections.kalshi.com/trade-api/v2/series/KXBTC15M)

[Gneiting and Raftery (2007), Strictly Proper Scoring Rules, Prediction, and Estimation](https://doi.org/10.1198/016214506000001437)

### Release boundary

The linked code commit precedes the report commit. Its predecessor fixes the protocol and inventory digest. Aggregates and synthetic tests can travel with the reports. The private repository requires separate access. No raw archives, third-party papers, account identifiers or individual book observations are included.

[Private repository   /   MartinXQD/afp-team17-kalshi-fair-value](https://github.com/MartinXQD/afp-team17-kalshi-fair-value)

[Code revision   /   c99b7cc370205280b71515040c9be35c85097cbe](https://github.com/MartinXQD/afp-team17-kalshi-fair-value/tree/c99b7cc370205280b71515040c9be35c85097cbe)
