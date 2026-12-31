import pandas as pd

from dataset_overview import REPORT_DIR
from foreign_key_analysis import RELATIONSHIPS, load_dataset

def analyze_cardinality(
    parent_df: pd.DataFrame,
    child_df: pd.DataFrame,
    parent_table: str,
    child_table: str,
    key: str,
) -> dict[str, str | int]:
    """Analyze the number of child records per parent."""

    parent_keys = parent_df[key]

    if parent_keys.isna().any() or not parent_keys.is_unique:
        raise ValueError(
            f"Invalid parent key: {parent_table}.{key}"
        )

    child_counts = child_df[key].value_counts()

    relationship_counts = child_counts.reindex(
        parent_keys,
        fill_value=0,
    )

    zero_children = int((relationship_counts == 0).sum())
    one_child = int((relationship_counts == 1).sum())
    multiple_children = int((relationship_counts > 1).sum())

    max_children = int(relationship_counts.max())

    return {
        "parent_table": parent_table,
        "child_table": child_table,
        "key": key,
        "total_parents": len(parent_df),
        "zero_children": zero_children,
        "one_child": one_child,
        "multiple_children": multiple_children,
        "max_children": max_children,
    }


def main() -> None:
    """Generate a cardinality analysis report."""

    datasets = {}
    results = []

    for child_table, key, parent_table in RELATIONSHIPS:
        print(f"Analyzing: {parent_table} -> {child_table}")

        if parent_table not in datasets:
            datasets[parent_table] = load_dataset(parent_table)

        if child_table not in datasets:
            datasets[child_table] = load_dataset(child_table)

        result = analyze_cardinality(
            parent_df=datasets[parent_table],
            child_df=datasets[child_table],
            parent_table=parent_table,
            child_table=child_table,
            key=key,
        )

        results.append(result)

    report_df = pd.DataFrame(results)

    print("\n=== Cardinality Analysis ===")
    print(report_df.to_string(index=False))

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    output_file = REPORT_DIR / "cardinality_analysis.csv"

    report_df.to_csv(output_file, index=False)

    print(f"\nReport saved to: {output_file}")


if __name__ == "__main__":
    main()