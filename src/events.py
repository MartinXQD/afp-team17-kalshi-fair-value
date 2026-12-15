"""Convert continuous book windows to deterministic signal and execution candidates."""

import duckdb
from snapshot import END, H, ready, save_cache
from pathlib import Path
import hashlib


def reduce_events(out, week):
    con = duckdb.connect(
        config={
            "threads": "2",
            "memory_limit": "2300MB",
            "temp_directory": str(out / "work"),
        }
    )
    files = sorted((out / "windows").glob("*.parquet"))
    con.read_parquet([str(p) for p in files]).create_view("q")
    ok = """quote_status='two_sided' and best_bid_e8>0 and best_ask_e8<100000000
    and best_bid_e8<best_ask_e8 and bid_size_e8>0 and ask_size_e8>0 and sequence_status='numbered'
    and snapshot_receive_ns<=receive_ns and connection_id is not null and coalesce(exchange_ns<=receive_ns,true)"""
    pack = """struct_pack(t:=receive_ns,e:=exchange_ns,b:=best_bid_e8,a:=best_ask_e8,bs:=bid_size_e8,
    az:=ask_size_e8,s:=quote_status,seq:=sequence_status,c:=connection_id,snap:=snapshot_receive_ns,
    sha:=archive_sha256,ln:=line_number,ok:=valid)"""
    sql = f"""with e as (select *, receive_ns-anchor as dt, ({ok}) as valid,
        row(receive_ns,archive_sha256,line_number) as ord from q where feed='KXBTC15M'),
        b as (select *,{pack} as item from e)
        select instrument,anchor,arg_max(item,ord) filter(dt<0) as pre,
          arg_max(item,ord) filter(dt<1000000000 and dt>=-1000000000) as plus,
          arg_min(item,ord) filter(dt>0 and dt<=2000000000) as literal,
          arg_min(item,ord) filter(dt>0 and dt<=2000000000 and valid) as eligible,
          arg_min(item,ord) filter(dt>250000000 and dt<=2000000000 and valid) as delay250,
          arg_min(item,ord) filter(dt>0 and dt<=2000000000 and valid and ask_size_e8>=100000000) as buy_yes,
          arg_min(item,ord) filter(dt>0 and dt<=2000000000 and valid and bid_size_e8>=100000000) as buy_no,
          min(receive_ns) filter(dt>0 and (sequence_status!='numbered' or quote_status not in ('two_sided','one_sided','empty'))) as break_ns,
          count(distinct connection_id) as connections,count(*) as events
          from b group by 1,2"""
    key = hashlib.sha256((sql + "".join(p.name for p in files)).encode()).hexdigest()
    f = out / "candidates.parquet"
    if not ready(f, key):
        tmp = f.with_suffix(".tmp")
        con.sql(sql).write_parquet(str(tmp), compression="zstd")
        save_cache(f, tmp, key)
    # Restrict external observations to tickers with contemporaneous creation terms.
    con.read_parquet(str(out / "markets.parquet")).create_view("m")
    sql2 = f"""with mm as (select instrument,receive_ns as listed,close_ns,feed as series,strike_e8,cap_e8,
      json_extract_string(payload,'$.msg.additional_metadata.strike_type') as inequality,
      json_extract_string(payload,'$.msg.additional_metadata.custom_strike.round_digits') as digits,
      json_extract_string(payload,'$.msg.additional_metadata.rules_primary') as rule
      from m where event_type='created' and feed in ('KXBTC','KXBTCD') and close_ns<={END}
      qualify row_number() over(partition by instrument order by receive_ns)=1),
    obs as (select instrument,anchor,receive_ns,({ok}) as good,best_bid_e8/1e8 as bid,best_ask_e8/1e8 as ask
        from q where feed!='KXBTC15M' and receive_ns<anchor
        qualify row_number() over(partition by instrument,anchor order by receive_ns desc,archive_sha256 desc,line_number desc)=1)
    select mm.*,seconds,close_ns-seconds*1000000000::bigint as decision_ns,obs.receive_ns,good,bid,ask
    from mm cross join unnest({list(H)}) as x(seconds) left join obs on mm.instrument=obs.instrument and obs.anchor=close_ns-seconds*1000000000::bigint
    where listed<close_ns-seconds*1000000000::bigint"""
    con.sql(sql2).write_parquet(str(out / "external.parquet"), compression="zstd")
    con.read_parquet(str(week / "research_trades.parquet")).create_view("trades")
    con.sql(f"""with t as (select instrument, receive_ns, trade_id, ((receive_ns+2000000000)//15000000000)*15000000000 as anchor from trades where receive_ns<{END})
    select instrument,anchor,count(distinct trade_id) as prints,max(receive_ns) as last_print
    from t where receive_ns>anchor and receive_ns<=anchor+2000000000 and anchor%900000000000>=600000000000 group by 1,2""").write_parquet(
        str(out / "prints.parquet")
    )
    con.close()


if __name__ == "__main__":
    import sys

    reduce_events(*map(Path, sys.argv[1:]))
