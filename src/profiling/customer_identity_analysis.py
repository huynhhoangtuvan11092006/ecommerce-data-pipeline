import pandas as pd

from dataset_overview import REPORT_DIR
from foreign_key_analysis import load_dataset


def main() -> None:
    """Analyze customer identity and repeat purchases."""

    customers = load_dataset("customers")
    orders = load_dataset("orders")

    customer_orders = orders.merge(
        customers[["customer_id", "customer_unique_id"]],
        on="customer_id",
        how="left",
        validate="one_to_one",
    )

    total_orders = customer_orders["order_id"].nunique()

    total_customer_ids = (
        customer_orders["customer_id"].nunique()
    )

    total_unique_customers = (
        customer_orders["customer_unique_id"].nunique()
    )

    print("\n=== Customer Identity ===")
    print(f"Total orders: {total_orders:,}")
    print(f"Customer IDs: {total_customer_ids:,}")
    print(f"Unique customers: {total_unique_customers:,}")

    delivered_orders = customer_orders[
        customer_orders["order_status"] == "delivered"
    ]

    customer_summary = (
        delivered_orders.groupby("customer_unique_id")
        .agg(
            total_orders=("order_id", "nunique"),
        )
        .reset_index()
    )

    customer_summary["is_returning"] = (
        customer_summary["total_orders"] >= 2
    )

    total_customers = len(customer_summary)

    returning_customers = int(
        customer_summary["is_returning"].sum()
    )

    one_time_customers = total_customers - returning_customers

    returning_rate = (
        round(returning_customers / total_customers * 100, 2)
        if total_customers > 0
        else None
    )

    print("\n=== Customer Purchase Analysis ===")

    print(f"Total customers: {total_customers:,}")
    print(f"One-time customers: {one_time_customers:,}")
    print(f"Returning customers: {returning_customers:,}")

    if returning_rate is not None:
        print(f"Returning rate: {returning_rate:.2f}%")
    else:
        print("Returning rate: N/A")

    # Purchase frequency distribution
    frequency_report = (
        customer_summary.groupby("total_orders")
        .size()
        .reset_index(name="customer_count")
    )

    print("\n=== Purchase Frequency Distribution ===")
    print(frequency_report.to_string(index=False))

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    output_file = REPORT_DIR / "customer_identity_analysis.csv"

    frequency_report.to_csv(output_file, index=False)

    print(f"\nReport saved to: {output_file}")


if __name__ == "__main__":
    main()