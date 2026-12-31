from pathlib import Path

import pandas as pd

from dataset_overview import RAW_DATA_DIR, REPORT_DIR


CANDIDATE_KEYS = {
    "olist_orders_dataset.csv": [
        ["order_id"],
    ],
    "olist_customers_dataset.csv": [
        ["customer_id"],
        ["customer_unique_id"],
    ],
    "olist_order_items_dataset.csv": [
        ["order_id"],
        ["order_id", "order_item_id"],
    ],
    "olist_order_payments_dataset.csv": [
        ["order_id"],
        ["order_id", "payment_sequential"],
    ],
    "olist_order_reviews_dataset.csv": [
        ["review_id"],
        ["review_id", "order_id"],
    ],
    "olist_products_dataset.csv": [
        ["product_id"],
    ],
    "olist_sellers_dataset.csv": [
        ["seller_id"],
    ],
    "olist_geolocation_dataset.csv": [
        ["geolocation_zip_code_prefix"],
    ],
    "product_category_name_translation.csv": [
        ["product_category_name"],
    ],
}


def check_primary_key(
    df: pd.DataFrame,
    file_name: str,
    key_columns: list[str],
) -> dict[str, str | int | bool]:
    """Check uniqueness and nullability of a candidate key."""

    total_rows = len(df)

    null_count = int(
        df[key_columns].isna().any(axis=1).sum()
    )

    duplicate_count = int(
        df.duplicated(subset=key_columns).sum()
    )

    is_valid_key = (
        total_rows > 0
        and null_count == 0
        and duplicate_count == 0
    )

    return {
        "file_name": file_name,
        "key_columns": ", ".join(key_columns),
        "total_rows": total_rows,
        "null_count": null_count,
        "duplicate_count": duplicate_count,
        "is_valid_key": is_valid_key,
    }



def main() -> None:
    """Analyze candidate primary keys across datasets."""

    results = []

    for file_name, candidate_keys in CANDIDATE_KEYS.items():
        print(f"Analyzing: {file_name}")

        file_path: Path = RAW_DATA_DIR / file_name

        df = pd.read_csv(file_path)

        for key_columns in candidate_keys:
            result = check_primary_key(
                df,
                file_name,
                key_columns,
            )

            results.append(result)

    report_df = pd.DataFrame(results)

    print("\n=== Primary Key Analysis ===")
    print(report_df.to_string(index=False))

    valid_keys = report_df[report_df["is_valid_key"]]

    print("\n=== Summary ===")
    print(f"Total candidate keys: {len(report_df)}")
    print(f"Valid candidates: {len(valid_keys)}")
    print(f"Invalid candidates: {len(report_df) - len(valid_keys)}")

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    output_file = REPORT_DIR / "primary_key_analysis.csv"

    report_df.to_csv(output_file, index=False)

    print(f"\nReport saved to: {output_file}")


if __name__ == "__main__":
    main()