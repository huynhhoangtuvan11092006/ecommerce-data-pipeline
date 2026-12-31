import pandas as pd

from dataset_overview import RAW_DATA_DIR, REPORT_DIR


RELATIONSHIPS = [
    ("orders", "customer_id", "customers"),
    ("order_items", "order_id", "orders"),
    ("order_items", "product_id", "products"),
    ("order_items", "seller_id", "sellers"),
    ("order_payments", "order_id", "orders"),
    ("order_reviews", "order_id", "orders"),
    ("products", "product_category_name", "category_translation"),
]

def load_dataset(table_name: str) -> pd.DataFrame:
    """Load a dataset by its logical table name."""

    if table_name == "category_translation":
        file_name = "product_category_name_translation.csv"
    else:
        file_name = f"olist_{table_name}_dataset.csv"

    return pd.read_csv(RAW_DATA_DIR / file_name)

def check_foreign_key(
    child_df: pd.DataFrame,
    parent_df: pd.DataFrame,
    child_table: str,
    parent_table: str,
    key: str,
) -> dict[str, str | int | bool]:
    """Check foreign key references between two datasets."""

    child_keys = child_df[key]
    parent_keys = parent_df[key]

    null_count = int(child_keys.isna().sum())

    orphan_mask = (
        child_keys.notna()
        & ~child_keys.isin(parent_keys)
    )

    orphan_count = int(orphan_mask.sum())

    distinct_orphan_keys = int(
        child_keys[orphan_mask].nunique()
    )

    return {
        "child_table": child_table,
        "foreign_key": key,
        "parent_table": parent_table,
        "total_rows": len(child_df),
        "null_count": null_count,
        "orphan_count": orphan_count,
        "distinct_orphan_keys": distinct_orphan_keys,
        "all_non_null_keys_matched": orphan_count == 0,
    }


def main() -> None:
    """Generate a foreign key analysis report."""

    results = []

    datasets = {}

    for child_table, key, parent_table in RELATIONSHIPS:
        print(f"Checking: {child_table}.{key} -> {parent_table}")

        if child_table not in datasets:
            datasets[child_table] = load_dataset(child_table)

        if parent_table not in datasets:
            datasets[parent_table] = load_dataset(parent_table)

        result = check_foreign_key(
            child_df=datasets[child_table],
            parent_df=datasets[parent_table],
            child_table=child_table,
            parent_table=parent_table,
            key=key,
        )

        results.append(result)

    report_df = pd.DataFrame(results)

    print("\n=== Foreign Key Analysis ===")
    print(report_df.to_string(index=False))

    unmatched = report_df[
        report_df["orphan_count"] > 0
    ]

    print("\n=== Summary ===")
    print(f"Total relationships: {len(report_df)}")
    print(f"Relationships with orphan records: {len(unmatched)}")

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    output_file = REPORT_DIR / "foreign_key_analysis.csv"

    report_df.to_csv(output_file, index=False)

    print(f"\nReport saved to: {output_file}")


if __name__ == "__main__":
    main()