"""Run once on the first two days of a new, isolated replay."""
from datetime import timedelta
from unittest.mock import patch

from sqlalchemy import text

from src.batches import START
from src.daily import REPORTS, publish, run
from src.warehouse import warehouse_engine


def snapshot():
    with warehouse_engine("reader").connect() as conn:
        return [conn.exec_driver_sql(
            f"SELECT to_jsonb(t)::text FROM daily_published.{name} t ORDER BY 1"
        ).all() for name in REPORTS]


def interrupt(conn, day):
    publish(conn, day)
    raise RuntimeError("Simulated interruption before commit")


def main():
    with patch("src.daily.notify") as alerts:
        run(START)
        before = snapshot()
        second = START + timedelta(days=1)
        with warehouse_engine("reader").connect() as conn:
            if conn.execute(text("SELECT max(day) FROM daily_ops.batches")).scalar() != START:
                raise ValueError("Expected a fresh simulation with only the first day loaded")
        for fail, stage in [(patch("src.daily.run_dbt", return_value=1), "dbt"),
                            (patch("src.daily.publish", side_effect=interrupt), "publish")]:
            with fail:
                try:
                    run(second)
                except RuntimeError:
                    assert stage in alerts.call_args.args[0]
                else:
                    raise AssertionError("Expected injected failure")
            assert snapshot() == before
        assert alerts.call_count == 2
        run(second)
        after = snapshot()
        assert after != before
        run(second)
        assert after == snapshot()
        with warehouse_engine("reader").connect() as conn:
            assert conn.exec_driver_sql("SELECT sum(total_orders) FROM daily_published.revenue_trends").scalar() == 2
        print("OK: failed build, interrupted publication, recovery and no-op replay")


if __name__ == "__main__":
    main()
