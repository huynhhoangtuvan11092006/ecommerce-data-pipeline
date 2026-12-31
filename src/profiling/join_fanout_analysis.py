"""Compare product revenue and payments for delivered orders, in BRL."""

from decimal import Decimal
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
REPORT = ROOT / "docs" / "profiling" / "join_fanout_analysis.csv"


def compare_joins(
    orders: pd.DataFrame, items: pd.DataFrame, payments: pd.DataFrame
) -> pd.DataFrame:
    """Return one row per method, with errors relative to independent totals."""
    delivered = orders.loc[orders["order_status"] == "delivered", ["order_id"]]
    ids = delivered["order_id"]
    if ids.isna().any() or not ids.is_unique:
        raise ValueError("Delivered orders must have unique, non-null IDs.")

    # Reference: sum each source separately without joining the two children.
    revenue = items.loc[items["order_id"].isin(ids), "price"].sum()
    payment = payments.loc[payments["order_id"].isin(ids), "payment_value"].sum()

    # Experiment: each item is paired with every payment for the same order.
    direct = delivered.merge(items, on="order_id", how="left").merge(
        payments, on="order_id", how="left"
    )

    # Fix: reduce each child to one row per order before joining.
    item_totals = items.groupby("order_id", as_index=False)["price"].sum()
    payment_totals = payments.groupby("order_id", as_index=False)["payment_value"].sum()
    corrected = delivered.merge(
        item_totals, on="order_id", how="left", validate="one_to_one"
    ).merge(payment_totals, on="order_id", how="left", validate="one_to_one")

    if len(corrected) != len(delivered):
        raise ValueError("Delivered order count changed.")
    corrected_revenue = corrected["price"].sum()
    corrected_payment = corrected["payment_value"].sum()
    if corrected_revenue != revenue or corrected_payment != payment:
        raise ValueError("Pre-aggregated totals do not match source totals.")

    report = pd.DataFrame(
        [
            ("Reference", len(delivered), revenue, payment),
            ("Direct Join", len(direct), direct["price"].sum(), direct["payment_value"].sum()),
            ("Pre-aggregation", len(corrected), corrected_revenue, corrected_payment),
        ],
        columns=["method", "rows", "revenue", "payment"],
    )
    for metric in ["revenue", "payment"]:
        baseline = report.loc[0, metric]
        difference = report[metric] - baseline
        report[f"{metric}_difference"] = difference
        report[f"{metric}_error_pct"] = [
            round(delta * 100 / baseline, 2) if baseline else None for delta in difference
        ]
    return report


def main() -> None:
    orders = pd.read_csv(
        RAW / "olist_orders_dataset.csv", usecols=["order_id", "order_status"]
    )
    items = pd.read_csv(
        RAW / "olist_order_items_dataset.csv",
        usecols=["order_id", "price"],
        converters={"price": Decimal},
    )
    payments = pd.read_csv(
        RAW / "olist_order_payments_dataset.csv",
        usecols=["order_id", "payment_value"],
        converters={"payment_value": Decimal},
    )
    report = compare_joins(orders, items, payments)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    report.to_csv(REPORT, index=False)
    print(report.to_string(index=False))
    print(f"Reconciliation passed. Report saved to {REPORT}")


if __name__ == "__main__":
    main()
