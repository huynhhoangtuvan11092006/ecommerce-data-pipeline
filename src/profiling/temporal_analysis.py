"""Profile Olist order timestamps without changing the source CSV."""

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "data/raw/olist_orders_dataset.csv"
REPORT_DIR = ROOT / "docs/profiling"
FIELDS = {
    "purchase": "order_purchase_timestamp",
    "approval": "order_approved_at",
    "carrier": "order_delivered_carrier_date",
    "delivery": "order_delivered_customer_date",
    "estimate": "order_estimated_delivery_date",
}


def parse_dates(orders: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Separate missing source values from unparseable timestamps."""
    dates = pd.DataFrame(index=orders.index)
    rows = []
    for event, column in FIELDS.items():
        raw = orders[column].str.strip()
        missing = raw.isna() | raw.eq("")
        parsed = pd.to_datetime(raw, format="%Y-%m-%d %H:%M:%S", errors="coerce")
        dates[event] = parsed
        rows.append({
            "column": column,
            "earliest": parsed.min(),
            "latest": parsed.max(),
            "valid": parsed.count(),
            "missing": missing.sum(),
            "invalid": (~missing & parsed.isna()).sum(),
        })
    return dates, pd.DataFrame(rows)


def order_counts(purchase: pd.Series, frequency: str) -> pd.DataFrame:
    """Include calendar gaps between the first and last observed purchases."""
    valid = purchase.dropna()
    if valid.empty:
        raise ValueError("No valid purchase timestamps for calendar analysis.")
    periods = valid.dt.to_period(frequency)
    calendar = pd.period_range(periods.min(), periods.max(), freq=frequency)
    counts = periods.value_counts().reindex(calendar, fill_value=0)
    if counts.sum() != len(valid):
        raise ValueError("Calendar totals do not match dated orders.")
    return counts.rename_axis("period").reset_index(name="orders")


def check_sequence(dates: pd.DataFrame) -> pd.DataFrame:
    """Compare observed milestones. The estimate is a promise, not an event."""
    rows = []
    any_checked = pd.Series(False, index=dates.index)
    any_flagged = pd.Series(False, index=dates.index)
    for earlier, later in [
        ("purchase", "approval"),
        ("purchase", "carrier"),
        ("purchase", "delivery"),
        ("approval", "carrier"),
        ("approval", "delivery"),
        ("carrier", "delivery"),
    ]:
        comparable = dates[earlier].notna() & dates[later].notna()
        reversed_time = dates[later] < dates[earlier]
        any_checked |= comparable
        any_flagged |= comparable & reversed_time
        rows.append({
            "rule": f"{later}_before_{earlier}",
            "checked": comparable.sum(),
            "excluded": (~comparable).sum(),
            "flagged": (comparable & reversed_time).sum(),
        })
    rows.append({
        "rule": "any_sequence_violation",
        "checked": any_checked.sum(),
        "excluded": (~any_checked).sum(),
        "flagged": any_flagged.sum(),
    })
    return pd.DataFrame(rows)


def main() -> None:
    orders = pd.read_csv(SOURCE, dtype="string", keep_default_na=False)
    ids = orders["order_id"].str.strip()
    if ids.eq("").any() or not ids.is_unique:
        raise ValueError("Expected one row per non-empty order ID.")

    dates, overview = parse_dates(orders)
    daily = order_counts(dates["purchase"], "D")
    monthly = order_counts(dates["purchase"], "M")
    sequence = check_sequence(dates)

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    overview.to_csv(REPORT_DIR / "timestamp_overview.csv", index=False)
    daily.to_csv(REPORT_DIR / "daily_orders.csv", index=False)
    monthly.to_csv(REPORT_DIR / "monthly_orders.csv", index=False)
    sequence.to_csv(REPORT_DIR / "timestamp_checks.csv", index=False)

    print(overview.to_string(index=False))
    print(sequence.to_string(index=False))
    print("Peak day:", daily.nlargest(1, "orders").to_string(index=False))
    print("Peak month:", monthly.nlargest(1, "orders").to_string(index=False))


if __name__ == "__main__":
    main()
