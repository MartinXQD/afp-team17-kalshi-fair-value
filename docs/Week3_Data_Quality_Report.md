# Week 3 data quality | KXBTC15M
**25 December 2026 • UTC open dates • local receipt clocks**

## What is actually available

The last packet across the four feeds arrived on 25 December at 05:37:53.277890602 UTC (24 December at 21:37:53.277890602 in Los Angeles). The shared upper edge is 05:36:31.879141527 UTC. A common end does not guarantee complete interior coverage. Kalshi and BRTI supply the model. Coinbase and Binance US only bound the inventory. The [clock table](../research/week3_clocks.csv) preserves integer nanoseconds.

|Layer|Source|Items|First UTC|Last UTC|First Los Angeles|Last Los Angeles|
|---|---|---|---|---|---|---|
|sealed|kalshi|80164|2026-12-05T06:42:23.522058072Z|2026-12-25T05:36:53.055611842Z|2026-12-04 22:42:23.522058072-08:00|2026-12-24 21:36:53.055611842-08:00|
|warehouse|kalshi|33828|2026-12-05T06:42:23.522058072Z|2026-12-08T01:01:57.979070959Z|2026-12-04 22:42:23.522058072-08:00|2026-12-07 17:01:57.979070959-08:00|
|sealed|brti|5747|2026-12-05T06:42:23.038388271Z|2026-12-25T05:36:35.422996125Z|2026-12-04 22:42:23.038388271-08:00|2026-12-24 21:36:35.422996125-08:00|
|warehouse|brti|1596|2026-12-05T06:42:23.038388271Z|2026-12-08T00:59:10.620878555Z|2026-12-04 22:42:23.038388271-08:00|2026-12-07 16:59:10.620878555-08:00|
|sealed|coinbase|5748|2026-12-05T06:42:23.224180540Z|2026-12-25T05:37:53.277890602Z|2026-12-04 22:42:23.224180540-08:00|2026-12-24 21:37:53.277890602-08:00|
|warehouse|coinbase|1623|2026-12-05T06:42:23.224180540Z|2026-12-08T01:02:52.480621480Z|2026-12-04 22:42:23.224180540-08:00|2026-12-07 17:02:52.480621480-08:00|
|sealed|binance_us|5747|2026-12-05T06:42:24.090908581Z|2026-12-25T05:36:31.879141527Z|2026-12-04 22:42:24.090908581-08:00|2026-12-24 21:36:31.879141527-08:00|
|warehouse|binance_us|813|2026-12-05T06:42:24.090908581Z|2026-12-08T00:58:51.578105316Z|2026-12-04 22:42:24.090908581-08:00|2026-12-07 16:58:51.578105316-08:00|
|specialist|brti|5|2026-12-05T06:42:23.038388271Z|2026-12-10T15:59:25.423419083Z|2026-12-04 22:42:23.038388271-08:00|2026-12-10 07:59:25.423419083-08:00|
|specialist|kalshi|60|2026-12-05T06:42:23.522058072Z|2026-12-10T16:01:20.159478032Z|2026-12-04 22:42:23.522058072-08:00|2026-12-10 08:01:20.159478032-08:00|

Sealed counts refer to files. Endpoint checks use reception fields inside archives. Kalshi and BRTI also use the Light inventory. No duplicate copies or overlapping ranges were detected there. The two auxiliary feeds were probed at the boundaries only. Warehouse and specialist counts refer to active partitions and batches. Only the local archive root was configured and available. No separate external archive contributed. Pilot and commissioning material was excluded.

## Daily reconciliation at T−30

|Dec UTC|LA open window¹|Core / BBO|Slots|Strike / value|YES / NO|Match|1 Hz|5 Hz|Late 1 / 5|Boundaries|2 sides / replay|2 sides %|Forecast / pair / fill|
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
|05|04–05|- / -|70|70 / 70|35 / 35|70|62254|311267|0 / 0|159|14 / 14|20.0|—|
|06|05–06|- / -|96|96 / 96|54 / 42|96|86400|432000|0 / 0|0|23 / 23|23.96|—|
|07|06–07|2 / 2|96|96 / 96|52 / 44|96|86400|432000|0 / 0|0|15 / 15|15.62|96 / 15 / 5|
|08|07–08|2 / 2|96|96 / 96|43 / 53|96|86400|432000|0 / 0|0|26 / 26|27.08|93 / 25 / 9|
|09|08–09|2 / 2|96|96 / 96|55 / 41|96|86397|431981|0 / 0|2|24 / 24|25.0|95 / 24 / 8|
|10|09–10|3 / 3|88|88 / 88|35 / 53|88|86385|431924|186 / 0|167|24 / 24|27.27|88 / 24 / 7|
|11|10–11|2 / 2|96|96 / 96|46 / 50|96|86400|432000|0 / 0|0|25 / 25|26.04|96 / 25 / 8|
|12|11–12|1 / 1|96|96 / 96|56 / 40|96|86397|431981|0 / 0|2|32 / 32|33.33|96 / 32 / 13|
|13|12–13|1 / 1|96|96 / 96|54 / 42|96|86400|432000|1 / 4|1|32 / 32|33.33|96 / 32 / 11|
|14|13–14|1 / 1|96|96 / 96|40 / 56|96|86400|432000|0 / 0|0|18 / 18|18.75|96 / 18 / 5|
|15|14–15|1 / 1|96|96 / 96|42 / 54|96|86400|432000|0 / 0|0|20 / 20|20.83|96 / 20 / 5|
|16|15–16|1 / 1|96|96 / 96|48 / 48|96|86400|432000|0 / 0|0|22 / 22|22.92|96 / 22 / 7|
|17|16–17|1 / 1|88|88 / 88|43 / 45|88|86393|431965|0 / 0|191|17 / 17|19.32|88 / 17 / 6|
|18|17–18|1 / 1|96|96 / 96|44 / 52|96|86400|432000|0 / 0|0|23 / 23|23.96|—|
|19|18–19|1 / 1|96|96 / 96|51 / 45|96|86400|432000|0 / 0|0|31 / 31|32.29|—|
|20|19–20|1 / 1|96|96 / 96|46 / 50|96|86400|432000|0 / 0|0|24 / 24|25.0|—|
|21|20–21|1 / 1|96|96 / 96|43 / 53|96|86400|432000|0 / 0|0|25 / 25|26.04|—|
|22|21–22|1 / 1|96|96 / 96|55 / 41|96|86400|432000|0 / 0|0|18 / 18|18.75|—|
|23|22–23|1 / 1|96|96 / 96|48 / 48|96|86400|432000|0 / 0|0|21 / 21|21.88|—|
|24|23–24|1 / 1|88|88 / 88|47 / 41|88|86398|431989|116 / 0|181|22 / 22|25.0|—|
|25|24–25|- / -|96|34 / 33|19 / 14|22|20196|100978|0 / 0|0|4 / 4|4.17|—|

¹ Each December UTC open date corresponds to 16:00 PST on the previous date through 16:00 PST exclusive on the listed date. For example, the 8th opens at 16:00 on the 7th in Los Angeles. The end-of-day contract is grouped with its opening day. The [four-lead audit](../research/week3_quality.csv) gives the full local timestamps, missing ticks, latency, sequence diagnostics, decision-time strikes, exclusions and economic denominators.

- Slots follow the official calendar. The first date has only 70 captured expiries. The 10th, 17th and 24th have 88 each after maintenance. Strike and value count official fields. Model eligibility additionally requires a live strike before the decision. One opening on the 5th lacks this at T−30. Match requires 60/60 fixings, rounded settlement value and outcome agreement. Official aggregates are shown without disclosing prices or labels per contract.
- Core / BBO are delivery revisions. The 5th and 6th use active historical data. The latest complete Light open date is 24 December, revision 1 for both layers. The last source grid points are 23:59:59.000000000 and 23:59:59.800000000 UTC (15:59:59 and 15:59:59.8 PST). The 14 December core was reverified by content. Renewed scans for BBO on 10–14 December retained identical published outputs. No superseded revision was mixed in.
- The partial 25 December line combines the official schedule, Execution windows and preliminary Light diagnostics. The scan has 20,196 one-second and 100,978 fast readings through 05:36:35 and 05:36:35.4 UTC. There are 33 published results, 22 matched windows, 11 incomplete windows and 63 without official results. No finalized Light package exists for this date. The remainder of the UTC day is outside observed coverage. Its 74 uncovered T−30 decisions are unavailable.
- Two sides and replay use the full scheduled population before research exclusions. The percent divides two-sided quotes by scheduled slots. The final column applies the frozen sample definition. A dash means unscored. On the 8th, three previously seen expiries include one usable pair. The last seven full open days and the partial 25th received coverage checks only.

## Incident accounting

A full day has 86,400 and 432,000 expected ticks. Missing 1 Hz / 5 Hz counts on complete dates were 3 / 19 on the 9th, 15 / 76 on the 10th, 3 / 19 on the 12th, 7 / 35 on the 17th and 2 / 11 on the 24th. No interpolation was used. There were 303 / 4 delays above two seconds, including 186 / 0 on the 10th, 1 / 4 on the 13th and 116 / 0 on the 24th. No duplicates, conflicts, invalid ticks or receipt reversals were flagged on the normalized grids and partial scan. Light reported no index sequence breaks where measured. Blank pre-Light sequence fields are unavailable.

The book inventory contains 80,164 unique archives. Continuous data cover 26,747. Another 14,925 used existing replay results and 38,492 required replay. Across 21 open dates, 7,864 unique windows contain 27,395,614 events and 7,571 separate prior states. Rows use receipt order and source references. The audit found no adjacent ties in those windows. Boundary flags include 331 connection markers, 159 connection changes, 146 potential sequence or connection intervals and 67 archive gaps. Flags can overlap and do not count distinct failed trades. The window audit counted 2,323 one-sided and 297 uncovered decisions across all four leads. There were zero differences against available Light comparisons. Execution relies on the continuous states.

## Forecast versus replay

Of 944 scheduled openings on 8–17 December, three were previously studied. All 941 remaining settlements match. At T−30 a 9 December gap interrupted the 300-change history for one prediction. This window also lacked both quote sides. A further 701 predictable decisions lacked a two-sided book. The remaining 239 were replayable, 151 did not signal, nine failed the selected-side depth requirement and 79 filled. The 702 unavailable cases are N/A and excluded from the mean. The 160 eligible non-fills enter as zero. The first line below alone determines the decision.

|Seconds left|Scheduled|Predictable|Pairs / eligible|Signals|Fills|
|---:|---:|---:|---:|---:|---:|
|30|941|940|239|88|79|
|60|941|939|569|202|193|
|120|941|939|863|298|290|
|300|941|940|940|370|368|

The [experiment register](../research/Week3_Experiment_Register.csv) reports each model, date, timing and failed filter. Full-calendar quality counts do not reveal a protected-period forecast. Coverage differs materially by lead. A comparison restricted to two-sided states can represent a much harder subset of the settlement problem.
