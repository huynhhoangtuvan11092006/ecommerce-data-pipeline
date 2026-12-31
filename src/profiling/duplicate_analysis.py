from pathlib import Path

import pandas as pd

from dataset_overview import (
    RAW_DATA_DIR,
    REPORT_DIR,
    get_csv_files,
)

def analyze_duplicates(
    file_path: Path,
) -> dict[str, str | int | float | None]:
    """Analyze duplicate records in a CSV file."""

    df = pd.read_csv(file_path)

    total_rows = len(df)

    duplicate_count = int(df.duplicated().sum())

    duplicate_group_rows = int(
        df.duplicated(keep=False).sum()
    )

    unique_rows = total_rows - duplicate_count

    if total_rows > 0:
        duplicate_percentage = round(
            duplicate_count / total_rows * 100,
            2,
        )
    else:
        duplicate_percentage = None

    return {
        "file_name": file_path.name,
        "total_rows": total_rows,
        "unique_rows": unique_rows,
        "duplicate_count": duplicate_count,
        "duplicate_group_rows": duplicate_group_rows,
        "duplicate_percentage": duplicate_percentage,
    }

def main() -> None:
    """Generate a duplicate analysis report."""

    csv_files = get_csv_files(RAW_DATA_DIR)

    results = []

    for file_path in csv_files:
        print(f"Analyzing: {file_path.name}")

        statistics = analyze_duplicates(file_path)

        results.append(statistics)

    report_df = pd.DataFrame(results)

    report_df = report_df.sort_values(
        by="duplicate_percentage",
        ascending=False,
        ignore_index=True,
    )

    print("\n=== Duplicate Analysis ===")
    print(report_df.to_string(index=False))

    duplicate_df = report_df[
        report_df["duplicate_count"] > 0
    ]

    print("\n=== Summary ===")
    print(f"Total datasets: {len(report_df)}")
    print(f"Datasets with duplicates: {len(duplicate_df)}")

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    output_file = REPORT_DIR / "duplicate_analysis.csv"

    report_df.to_csv(output_file, index=False)

    print(f"\nReport saved to: {output_file}")


if __name__ == "__main__":
    main()


