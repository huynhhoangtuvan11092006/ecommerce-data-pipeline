import pandas as pd

from dataset_overview import RAW_DATA_DIR, REPORT_DIR


def main() -> None:
    """Analyze missing delivery dates by order status."""

    orders_file = RAW_DATA_DIR / "olist_orders_dataset.csv"

    df = pd.read_csv(orders_file)

    # Identify missing delivery dates
    df["missing_delivery"] = (
        df["order_delivered_customer_date"].isna()
    )

    # Group orders by status
    summary = (
        df.groupby("order_status")
        .agg(
            total_orders=("order_id", "size"),
            missing_delivery_count=("missing_delivery", "sum"),
        )
        .reset_index()
    )

    # Calculate missing percentage
    summary["missing_percentage"] = (
        summary["missing_delivery_count"]
        / summary["total_orders"]
        * 100
    ).round(2)

    print("\n=== Missing Delivery Analysis ===")
    print(summary.to_string(index=False))

    # Identify suspicious delivered orders
    suspicious_orders = df[
        (df["order_status"] == "delivered")
        & (df["missing_delivery"])
    ]

    print("\n=== Suspicious Orders ===")
    print(f"Total: {len(suspicious_orders)}")

    print(
        suspicious_orders[
            [
                "order_id",
                "order_status",
                "order_delivered_customer_date",
            ]
        ].to_string(index=False)
    )

    # Export report
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    output_file = REPORT_DIR / "order_missing_analysis.csv"

    summary.to_csv(output_file, index=False)

    print(f"\nReport saved to: {output_file}")


if __name__ == "__main__":
    main()