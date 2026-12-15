# Capture handoff

The operational recorder stays outside this repository. A direct stream provides receive-clock BRTI at 1 and 5 Hz, market lifecycle messages, sequenced book states and a separate trade tape. Only WebSocket inputs can inform a signal. Settlement references are evaluation labels. A missing subscription interval stays missing even when REST later supplies trades.

Use the immutable manifest of active processed shards. Source digests plus line numbers identify events. The audit samples raw files only at archive boundaries, then reads relevant normalized book and market partitions in batches. It does not rebuild the exchange feed. Retain original exchange timestamps, receive nanoseconds, connection, sequence status, snapshot time and displayed sizes. Recorder clock offset is not independently certified here.

The previous recorder had blind spots around contract changes. The changeover at 18:52:26 UTC on Dec 5 also interrupted the index. Exclude discontinuous feature grids. No backfill can create a historical executable quote. The sampled Light exports support diagnostic comparisons only.
