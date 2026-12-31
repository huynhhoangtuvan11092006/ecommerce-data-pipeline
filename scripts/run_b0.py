"""Run the local B0 pipeline and optionally verify an identical-input replay."""
import argparse
import hashlib
import subprocess
import sys

from scripts.run_dbt import ROOT, run_dbt
from src.load_raw import load_raw
from src.warehouse import warehouse_engine

REPORTS = ("revenue_trends", "customer_analytics", "top_products",
           "seller_performance", "logistics_performance", "customer_segments")


def report_snapshot() -> dict[str, str]:
    result = {}
    with warehouse_engine("reader").connect() as conn:
        for name in REPORTS:
            digest = hashlib.sha256()
            with conn.execution_options(stream_results=True).exec_driver_sql(
                f"SELECT to_jsonb(r)::text AS data FROM reporting.{name} r ORDER BY data"
            ) as rows:
                for row in rows:
                    digest.update((row.data + "\n").encode())
            result[name] = digest.hexdigest()
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-replay", action="store_true",
                        help="Compare all five existing reports before and after the reload")
    args = parser.parse_args()
    before = report_snapshot() if args.verify_replay else None
    batch, counts = load_raw()
    print(f"Committed {batch}: {sum(counts.values()):,} rows", flush=True)
    if run_dbt(["build"]):
        raise SystemExit("dbt build failed")
    if before is not None:
        after = report_snapshot()
        changed = [name for name in REPORTS if before[name] != after[name]]
        if changed:
            raise SystemExit(f"Changed reports: {changed}")
        print(f"Replay matched all {len(REPORTS)} reports.", flush=True)
    subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests/integration",
                    "-p", "test_reporting_views.py"], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
