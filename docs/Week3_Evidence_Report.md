# Week 3 evidence | Fair value near the last fixing

**AFP Team 17 • KXBTC15M • historical development study • 25 December 2026**

The expanded evidence does not support a trading edge. On 239 common expiries the fixed model loses $2.3570 on 79 simulated purchases. The daily walk-forward rule loses $1.5164 on 72. Neither clears the three statistical gates. Keep D as the fixed research reference and examine the calibration issue before considering a tag. This analysis makes no investment recommendation.

## 1. Provenance and research order

The December 6 syllabus revision defines the one-change rule, an embargo of an expiry, both loss and full crossing as selection criteria, confidence intervals and independent streaming. The project literature review motivates proper probability scores, calibration, conditional settlement distributions and realistic transaction costs. The team pilot, Week 1 benchmark, [earlier evidence](Evidence_Report.md), [original protocol](protocol.md), release inventory and entry points were checked first. No third-party material is redistributed.

1. Remote main and the unmodified Week 2 checkout agreed at 48280f128e1694ab2440bb3df3f09dd8c500fb7a. Every file in both prior deliveries matched the corresponding repository bytes, 56 offline and 39 package files.
2. Historical manifests and their outputs were checked before rerunning 7 December from the archived input. T−30 produced 96 scheduled, 15 paired, five fills, fixed LL 0.1233618230 vs 0.1477838542, Brier 0.0448103799 vs 0.0481364333, $0.1959 after fees and $0.013060 per eligible expiry. The new adapter matched this independent calculation. These data were previously seen. The original 6 December split remains 47 fit / one gap / 48 check.
3. The inventory, calendar and immutable settings were recorded at 18:36:14 UTC on 25 December before new scores. The private evidence manifest has SHA-256 `01368b859d6b82653c7896289a68cf94e6c0242fce54a9fffbcf300b03ab3726`. See the [prospective specification](Week3_Protocol.md) and [allocation](../research/week3_split.csv). The inventory preceded final publication of the Execution partitions. A second normalized snapshot pins the exact files, algorithms and settings used for replay. Both remain private.
4. Roll the seven-day protection once using the actual latest reception. Protect 18 December 05:37:53.277890602 UTC onward plus the earlier portion of the 18th. Score closes through 18 December 00:00 UTC. The 8th through the 17th contain 944 openings. Three closes at 00:15, 00:30 and 00:45 on the 8th overlap earlier study. Keep 941. The 11–17 December subset excludes dates with prior settlement inspection. All of this is retrospective. Week 4 starts on 28 December and remains independent. No tag was created.
5. [Source inventory, revisions and gaps](Week3_Data_Quality_Report.md) reconcile the latest deliveries. Official opening, closing, publication and receipt clocks are integers in UTC nanoseconds. Local dates use Los Angeles time. One-sided quotes cannot be repaired with older observations. Continuous book events supply execution, while Light supplies inputs and an independent quote check. Single-model predictions survive unavailable market comparisons.

## 2. Locked model and a separate walk-forward assessment

The contract settles on the 60 one-second BRTI fixings in the half-open last minute. Check the arithmetic mean using integer cents and round half up. A tie pays YES. Require an official label and value, a live strike corroborated by the official strike, and the entire relevant observed prefix. Never interpolate a missing fixing. Use only ticks received strictly before the forecast. A usable 1 Hz anchor requires 301 contiguous levels, at most two seconds old. Dollar volatility is the RMS of their 300 changes.

With r readings remaining, x the last price and F the sum already fixed, C has mean (F + r x) / 60. Let s be the number of one-second steps to the final fixing. Its standard deviation is RMS times sqrt(sum of min(j,r)² over j = 1,…,s) / 60. This accounts for the shared shocks in future readings. A uses terminal variance and B prices the remaining average without the known sum. D replaces x for the remaining fraction with the last visible same-second fast tick. It subtracts the fractional elapsed time times (RMS × r / 60)² from variance. D_scaled keeps that mean.

|Seconds left|Frozen multiplier from 6 December|
|---:|---:|
|30|0.6533373153247347|
|60|1.0381404476348797|
|120|0.9960185417851056|
|300|0.9794144405236754|

The original A–D and scaled probabilities use the continuous strike. The inclusive cent lattice governs realized settlement. The preserved EWMA benchmark uses the half-cent probability boundary, opening verification and log-return volatility with a 60-second half-life, initialized on 300 changes after warmup or a gap. A separate set of half-cent diagnostics shows the impact of the boundary alone. A and B are binary comparators. Neither supplies the conditional distribution of the actual full-minute settlement. The midpoint supplies only a probability.

The walk uses the RMS of past standardized D settlement errors separately for each lead, frozen for a UTC opening day. Require a complete 15-minute gap, official publication and final fixing receipt before the day, starting on 6 December. The first T−30 fit used 191 observations, the last used 1,046. The ten T−30 estimates span 0.74323 to 0.89292. [Forty fits](../research/week3_walk.csv) are separate from the fixed experiment. There is no model selection on the protected dates.

**Discarded trial.** An isolated implementation check allowed 5 December warmup observations into the walk. It produced 70 T−30 fills and −$1.5139. The date rule invalidates the full attempt. The corrected implementation enforces the original start and includes already studied 8 December expiries only in eligible subsequent training. A regression test and independent clock checks cover the correction. The frozen rule was unaffected. [Rejected outputs](../research/week3_excluded.csv) are excluded from decisions.

## 3. Matched scores and calibration

Mean loss uses natural logs with probabilities clipped to [0.001, 0.999] for LL only. Brier uses unaltered probabilities. Pair on the same closing event, model and midpoint both observed. Resample 10,000 times at the expiry level, seed 612, and take percentile limits. Repeat with circular blocks of eight sequential eligible expiries. Intervals are pointwise. Scores by time, cell, policy and horizon are dependent. No multiplicity-adjusted discovery is claimed.

|T−30, 239 common|LL|LL minus market, 95% CI|Brier|Brier gap, 95% CI|Daily SD of LL gap|
|---|---:|---|---:|---|---:|
|Midpoint|0.160684|—|0.045100|—|—|
|A|0.323846|[+0.10868, +0.20975]|0.093300|[+0.03273, +0.06279]|0.08005|
|B|0.254128|[+0.05105, +0.13249]|0.074913|[+0.01506, +0.04406]|0.06289|
|C|0.177258|[−0.00052, +0.03464]|0.048909|[−0.00107, +0.00842]|0.03110|
|D|0.174724|[−0.00256, +0.03173]|0.047912|[−0.00197, +0.00736]|0.02556|
|D_scaled|0.176002|[−0.00542, +0.04078]|0.046708|[−0.00239, +0.00587]|0.04607|
|EWMA|0.175849|[−0.00134, +0.03281]|0.048910|[−0.00093, +0.00833]|0.03267|
|D_walk|0.169466|[−0.00560, +0.02550]|0.046639|[−0.00259, +0.00544]|0.02495|

The SD gives equal weight to the ten daily paired means. A and B lose clearly. Market probabilities have the lowest average losses. For the remaining models both paired intervals cross zero. On all 940 forecasts the fixed rule's LL is 0.045496, illustrating why comparing the full panel with only 239 market quotes would be misleading. The binary calibration curve uses five fixed bins. [Bin estimates](../research/week3_calibration.csv) omit cells smaller than five in the public table. Sparse middle bins cannot establish reliable calibration.

|All 940, USD|CRPS|MAE|90% coverage|
|---|---:|---:|---:|
|C|3.4802|4.6619|92.87%|
|D|3.2968|4.4230|93.19%|
|D_scaled|3.2487|4.4230|82.98%|
|EWMA|3.4575|4.6619|91.91%|
|D_walk|3.2483|4.4230|89.36%|

- B minus A improves LL by 0.06972 on the 239. C minus B improves it by 0.07687 [0.03406, 0.11317] in magnitude. On all forecastable rows B beats A on 10/10 dates and C beats B on 8/10. C beats A on every date. Conditioning matters even though the market already incorporates much of this information.
- D minus C on 239 has ΔLL −0.00253 [−0.01079, +0.00572]. On 940, ΔCRPS is −$0.18340 [−0.26800, −0.11032]. Faster data help the price distribution. Binary improvement remains uncertain.
- Scaling D changes LL by +0.00128 and Brier by −0.00120 on the 239. It improves CRPS by $0.04802 on 940 while understating tail risk. The walk improves LL relative to fixed by 0.00654 with signed interval [−0.02616, +0.00955] and net by $0.00352 per eligible expiry [−0.01726, +0.02845]. Both point estimates meet the directional refinement criterion, with insufficient precision to replace the primary rule. See [paired changes](../research/week3_ablation.csv) and [economic contrasts](../research/week3_cash_contrasts.csv).
- [Timing comparisons](../research/week3_timing.csv) hold the original forecast fixed. On 221 common T−30 observations, fixed LL is 0.19026 versus 0.17362 now and 0.16787 one second later. No later quote enters the decision. [Supplemental controls](../research/week3_controls.csv) repeat inherited probability checks after the main run. A stale C input changes LL by +0.00884, five-second volatility by −0.00286 and t(5) by −0.00086. D price-only and clock-only shifts versus C are −0.00111 and −0.00126. All intervals span zero. The half-cent change for D_scaled is −0.000025.

## 4. Execution and cost reconciliation

The signal uses the last sequenced state strictly before decision, from a valid snapshot, strictly positive sizes, 0 < bid < ask < 1 and age at most two seconds. Buy YES at ask or NO at 1 − bid. Select the larger after-fee advantage of at least $0.01. The first valid two-sided update strictly later, within two seconds and before close, must be continuous on the same connection. One contract of immediate depth on the chosen side is required. No resizing or subsequent price selection. Hold to settlement. Zero out replayable non-trades. Exclude unavailable evidence as N/A. No cash flow is combined across models or leads.

[Official fee schedule](https://kalshi.com/docs/kalshi-fee-schedule.pdf), [series metadata](https://external-api.kalshi.com/trade-api/v2/series/KXBTC15M) and [historical changes](https://external-api.kalshi.com/trade-api/v2/series/fee_changes?series_ticker=KXBTC15M&show_historical=true) support the standard July 7 schedule, quadratic multiplier one and no returned series changes. The [rounding documentation](https://docs.kalshi.com/getting_started/fee_rounding) supports the modeled grid distinction. An empty response cannot certify a participant's historical statement. Assume a single direct taker fill, no rebates, no settlement fee. Decimal math rounds 0.07 p (1 − p) up to a microdollar and then the combined price and fee up to $0.0001. At $0.51 the direct fee is $0.0175. The alternate $0.01 grid charges $0.02. Costs are scenarios, with no account-specific claim.

|Model, 239 eligible|Signals|Fills|Depth misses|Gross|Fees|Net|Net / fill|Net / eligible|95% CI per eligible|Max DD|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
|A|226|222|4|−0.0900|0.7086|−0.7986|−0.00360|−0.00334|[−0.02737, +0.02361]|4.0240|
|B|185|181|4|−0.4660|0.6615|−1.1275|−0.00623|−0.00472|[−0.02800, +0.02104]|3.4612|
|C|85|81|4|+0.1810|0.5844|−0.4034|−0.00498|−0.00169|[−0.02387, +0.02335]|3.5939|
|D|78|72|6|−0.1850|0.5343|−0.7193|−0.00999|−0.00301|[−0.02523, +0.02147]|3.0290|
|D_scaled|88|79|9|−1.8630|0.4940|−2.3570|−0.02984|−0.00986|[−0.03371, +0.01186]|4.8798|
|EWMA|75|70|5|−0.2600|0.5412|−0.8012|−0.01145|−0.00335|[−0.02445, +0.02011]|3.4187|
|D_walk|79|72|7|−0.9940|0.5224|−1.5164|−0.02106|−0.00634|[−0.02683, +0.01523]|3.4710|

All cash entries are USD. Drawdown is the largest decline from any previous cumulative peak, including the initial zero, using each eligible expiry. [Daily cumulative totals](../research/week3_curve_daily.csv) are sampled at day end. Intraday drawdowns can be larger.

Price each fill at its contemporaneous midpoint, midpoint plus 75% of its half-spread and full crossing. Charge each scenario its own fee once. T−30 fixed totals are −$2.1208, −$2.2981 and −$2.3570. Double slippage adds one more observed half-spread as a separate implementation expense on the same fill, leaving fees unchanged, for −$2.5965. Gross loss precedes fees.

|Single change to fixed T−30|Fills|Full-crossing net USD|
|---|---:|---:|
|Literal first update|79|−2.3570|
|First sufficient depth|88|−1.4535|
|After 250 ms, same deadline|82|−0.2338|
|Cent debit grid|65|−3.0000|
|Half-cent threshold|99|−2.2918|
|1.5-cent threshold|69|−1.6762|

Delay changes the selected events and feasible fills. It cannot be interpreted as a predictable improvement. [Influence](../research/week3_influence.csv) shows four positive dates, leave-one-day-out totals −$3.9725 to −$0.7232, −$3.1042 without the best fill and −$4.5676 without the top three. Restricting to 11–17 December leaves 166 pairs, 55 fills, ΔLL +0.03205 and net −$3.9445.

## 5. Heterogeneity, alternatives and verdict

[Descriptive cells](../research/week3_cells.csv) use Los Angeles decision time. Daytime 08:00–20:00 has 133 pairs and −$1.2241 versus 106 and −$1.1329 at night. Weekdays have 181 and −$4.6767 versus weekends with 58 and +$2.3197. Above the [7 December RMS cut](../research/week3_volatility_cuts.csv) of $6.18077 there are 24 pairs and −$0.0608, versus 215 and −$2.2962 in the lower group. One missing warmup has no volatility bucket. These are separate partitions of the same panel. The weekend covers just two dates. Avoid treating it as a new rule.

|Frozen horizon|Pairs|Fills|LL fixed / market|Crossing total USD|Mean net 95% CI USD|
|---|---:|---:|---|---:|---|
|30|239|79|0.17600 / 0.16068|−2.3570|[−0.03371, +0.01186]|
|60|569|193|0.17753 / 0.17084|−4.9051|[−0.02313, +0.00925]|
|120|863|290|0.25335 / 0.24301|−3.3565|[−0.01738, +0.00778]|
|300|940|368|0.39190 / 0.39241|+1.9835|[−0.01204, +0.01599]|

**Hourly curves are N/A.** Both KXBTC and KXBTCD messages occur in archived 12:00–12:01 UTC spot checks on each expanded date. The [BTC terms](https://assets.kalshi.com/contract_terms/BTC.pdf) and [CRYPTO terms](https://assets.kalshi.com/contract_terms/CRYPTO.pdf) differ in their treatment of incomplete data. Matching exceptional settlement could not be established. The rule screen therefore stops before testing a spanning ladder. Presence alone establishes neither freshness nor tradability.

|Predeclared condition|Observed|Verdict|
|---|---|---|
|All complete settlements match|941 / 941|PASS|
|Prior outcome oracle lower bound > 0|+$0.0131875, historical diagnostic|PASS|
|At least 80 pairs and 25 fills|239 and 79|PASS / PASS|
|LL gap upper bound < 0|+0.040783|FAIL|
|Brier gap upper bound < 0|+0.005869|FAIL|
|Crossing lower bound > 0|−$0.033713|FAIL|
|Independent streaming evidence|Future dates|N/A|
|Reliable subgroup selection|Ten dates|INSUFFICIENT|

The eight-expiry block intervals for the three failed tests are [−0.00702, +0.04220], [−0.00270, +0.00632] and [−$0.03664, +$0.01460]. See the [full gates](../research/week3_gates.csv). A positive T−300 total cannot replace the locked T−30 test. Retain the fixed D benchmark, investigate width stability prospectively and keep the streaming exercise independent. The planned 26 December freeze remains subject to review.

## 6. Reproduction and audit trail

[Comparison](../research/Week3_Comparison.csv) contains the two historical samples separately. The [register](../research/Week3_Experiment_Register.csv) combines 1,966 primary, daily, intersection, sensitivity and benchmark rows with 80 supplemental probability controls and 22 rejected walk rows. These are reporting rows with repeated observations. Filter review to accepted, scope to expanded, horizon to 30 and mode to eligible for the primary economic panel. Common and ref_common require all applicable models and the midpoint. After_checks starts on 11 December. Empty metrics are undefined. Columns with all_ include predictable unpaired cases. Unsuffixed loss columns are paired. Cost columns ending in _total are sums and unsuffixed cost lines are means per eligible expiry. Suffixes _lo and _hi are 95% limits, with _block for blocks of eight.

The historical program, snapshot hashes and old outputs are intact. The local adapter verifies revisions and normalized snapshot inputs. The public engine verifies each referenced file before reading it. Replay needs private licensed data. Original archives, local program configuration, event logs and individual forecasts remain private. The demo tests use synthetic data.

Independent validation covered 4,148 expiry-lead decisions including the regression day, 40 fit cutoffs, 157,586 unique scenario keys and 1,826 aggregate cash and drawdown checks. The latter include 40,211 filled scenario rows that overlap across policies and leads. Every debit was recomputed, quantity and depth checked, and zero was distinguished from unavailable. Published results matched an independent checkout rebuild across 16 CSVs. A cached rerun matched 20 CSVs byte for byte. Repeating extraction reused 21 dates with zero source replays. The integrity check also preserved 231 pre-existing file digests.
