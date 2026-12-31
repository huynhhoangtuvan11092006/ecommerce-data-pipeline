"""Serial Olist replay with durable ingestion and atomic report publication."""
import argparse
import json
import os
from datetime import date, timedelta
from urllib.request import Request, urlopen
from uuid import uuid4

from dotenv import dotenv_values
from sqlalchemy import Connection, MetaData, Table, text
from sqlalchemy.dialects.postgresql import insert

from scripts.run_b0 import REPORTS
from scripts.run_dbt import run_dbt
from src.batches import KEYS, START, read_batch
from src.warehouse import ENV, warehouse_engine


def notify(message: str) -> None:
    config = {**dotenv_values(ENV), **os.environ}
    token, chat = config.get("TELEGRAM_BOT_TOKEN"), config.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        return
    try:
        body = json.dumps({"chat_id": chat, "text": message}).encode()
        request = Request(f"https://api.telegram.org/bot{token}/sendMessage", data=body,
                          headers={"Content-Type": "application/json"})
        with urlopen(request, timeout=8) as response:
            if not json.load(response).get("ok"):
                raise RuntimeError("Rejected notification")
    except Exception:
        print("Telegram delivery failed. Check the local alert log.", flush=True)


def next_day(conn: Connection) -> date:
    last = conn.exec_driver_sql("SELECT max(day) FROM daily_ops.batches WHERE status='published'").scalar()
    return last + timedelta(days=1) if last else START


def scheduled_day(conn: Connection, slot: date) -> date:
    anchor = conn.exec_driver_sql("""
        SELECT day,scheduled_for FROM daily_ops.batches
        WHERE scheduled_for IS NOT NULL ORDER BY day LIMIT 1
    """).first()
    return anchor.day + (slot - anchor.scheduled_for) if anchor else next_day(conn)


def ingest(conn: Connection, day: date, digest: str, groups: dict[str, list],
           slot: date | None = None) -> bool:
    existing = conn.execute(text("SELECT digest,status FROM daily_ops.batches WHERE day=:d"),
                            {"d": day}).first()
    if existing:
        if existing.digest != digest:
            raise ValueError("A committed batch cannot be replaced")
        return existing.status != "published"
    expected = next_day(conn)
    if day != expected:
        raise ValueError(f"Out of sequence. Expected {expected}, got {day}")
    conn.exec_driver_sql("DELETE FROM daily_ops.changed_orders")
    batch = uuid4()
    affected = set()
    for name, records in groups.items():
        if not records:
            continue
        table = Table(name, MetaData(schema="daily_raw"), autoload_with=conn)
        fields = {c.name for c in table.columns if not c.name.startswith("_")}
        for row in records:
            if row.keys() != fields:
                raise ValueError(f"Wrong columns for {name}")
            if "order_id" in row:
                affected.add(row["order_id"])
        stmt = insert(table)
        updates = {key: stmt.excluded[key] for key in fields | {"_load_id", "_loaded_at", "_source_file"}
                   if key not in KEYS[name]}
        conn.execute(stmt.on_conflict_do_update(index_elements=KEYS[name], set_=updates),
                     [dict(row, _source_file=f"{day}.json", _load_id=batch) for row in records])
    if groups["customers"]:
        affected.update(conn.execute(text("""
            SELECT order_id FROM daily_raw.orders JOIN daily_raw.customers USING (customer_id)
            WHERE daily_raw.customers._load_id=:batch
        """), {"batch": batch}).scalars())
    if affected:
        conn.execute(text("INSERT INTO daily_ops.changed_orders VALUES (:id)"),
                     [{"id": key} for key in affected])
    conn.execute(text("""INSERT INTO daily_ops.batches (day,digest,row_count,status,scheduled_for)
                         VALUES (:d,:digest,:n,'loaded',:slot)"""),
                 {"d": day, "digest": digest, "n": sum(map(len, groups.values())), "slot": slot})
    print(f"{day} loaded, {len(affected)} affected orders", flush=True)
    return True


def publish(conn: Connection, day: date) -> None:
    # Keep the previous release visible to readers until the entire transaction commits.
    for name in REPORTS:
        target = f"daily_published.{name}"
        source = f"daily_reporting.{name}"
        conn.exec_driver_sql(f"CREATE TABLE IF NOT EXISTS {target} AS TABLE {source} WITH NO DATA")
        conn.exec_driver_sql(f"DELETE FROM {target}")
        conn.exec_driver_sql(f"INSERT INTO {target} SELECT * FROM {source}")
    mismatch = conn.exec_driver_sql("""
        SELECT (SELECT count(*) FROM daily_raw.orders) <>
               (SELECT sum(total_orders) FROM daily_published.revenue_trends)
            OR (SELECT coalesce(sum(monetary),0) FROM daily_published.customer_segments) <>
               (SELECT coalesce(sum(revenue),0) FROM daily_published.customer_analytics)
    """).scalar_one()
    if mismatch is not False:
        raise ValueError("Report reconciliation failed")
    result = conn.execute(text("""UPDATE daily_ops.batches SET status='published',published_at=now()
                                  WHERE day=:day AND status='loaded'"""), {"day": day})
    if result.rowcount != 1:
        raise RuntimeError("Expected a single pending batch")


def run(day: date, scheduled: bool = False) -> None:
    stage = "connection"
    slot = day if scheduled else None
    try:
        with warehouse_engine("loader").connect() as conn:
            with conn.begin():
                if conn.exec_driver_sql("SELECT current_database()").scalar_one() != "ecommerce_dw":
                    raise ValueError("Expected ecommerce_dw")
                if not conn.exec_driver_sql("SELECT pg_try_advisory_lock(710311)").scalar_one():
                    raise RuntimeError("Daily replay is already running")
                stage = "freshness"
                if slot:
                    day = scheduled_day(conn, slot)
                digest, groups = read_batch(day)
                stage = "ingestion"
                if not ingest(conn, day, digest, groups, slot):
                    print(f"{day} already published, no changes")
                    return
            stage = "dbt"
            args = {"replay_date": day.isoformat(), "rfm_cutoff": (day + timedelta(days=1)).isoformat()}
            if run_dbt(["build", "--vars", json.dumps(args), "--target-path", "target/daily"]):
                raise RuntimeError("Daily dbt build failed")
            stage = "publish"
            with warehouse_engine("transformer").begin() as writer:
                publish(writer, day)
            print(f"{day} published", flush=True)
    except Exception as error:
        kind = type(error).__name__
        message = f"Olist daily batch {day} failed at {stage} ({kind})"
        print(message, flush=True)
        try:
            with warehouse_engine("loader").begin() as audit:
                audit.execute(text("""INSERT INTO daily_ops.alerts(day,stage,error_type)
                                      VALUES (:day,:stage,:kind)"""),
                              {"day": day, "stage": stage, "kind": kind})
        except Exception:
            print("Database alert log unavailable", flush=True)
        notify(message)
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("day", type=date.fromisoformat)
    parser.add_argument("--scheduled", action="store_true", help="Map an Airflow interval to historical data")
    args = parser.parse_args()
    run(args.day, args.scheduled)
