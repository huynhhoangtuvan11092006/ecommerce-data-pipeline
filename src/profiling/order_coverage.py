"""Count orders without child records by status using independent lookups."""

from decimal import Decimal
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw"


def summarize_coverage(orders: pd.DataFrame, items: pd.DataFrame,
                       payments: pd.DataFrame, reviews: pd.DataFrame) -> pd.DataFrame:
    """Return one row per status. Missing child flags can overlap."""
    ids = orders["order_id"]
    if ids.isna().any() or not ids.is_unique:
        raise ValueError("Expected one row per non-null order ID.")
    flags = pd.DataFrame({"order_status": orders["order_status"], "orders": 1})
    flags["without_items"] = ~ids.isin(items["order_id"])
    flags["without_payments"] = ~ids.isin(payments["order_id"])
    flags["without_reviews"] = ~ids.isin(reviews["order_id"])
    totals = items.groupby("order_id")["price"].sum()
    flags["item_value_without_payment_brl"] = (
        ids.map(totals).where(flags["without_payments"], Decimal("0.00"))
    )
    return flags.groupby("order_status", dropna=False, as_index=False).sum()


def main() -> None:
    orders = pd.read_csv(RAW / "olist_orders_dataset.csv", usecols=["order_id", "order_status"])
    items = pd.read_csv(RAW / "olist_order_items_dataset.csv",
                        usecols=["order_id", "price"], converters={"price": Decimal})
    payments = pd.read_csv(RAW / "olist_order_payments_dataset.csv", usecols=["order_id"])
    reviews = pd.read_csv(RAW / "olist_order_reviews_dataset.csv", usecols=["order_id"])
    report = summarize_coverage(orders, items, payments, reviews)
    output = ROOT / "docs/profiling/order_coverage.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    report.to_csv(output, index=False)
    print(report.to_string(index=False))


if __name__ == "__main__":
    main()
