from pathlib import Path

import pandas as pd

from dataset_overview import (
    RAW_DATA_DIR,
    REPORT_DIR,
    get_csv_files,
)


def analyze_missing_values(
    file_path: Path,
) -> list[dict[str, str | int | float | None]]:
    """Calculate missing value statistics for each column."""

    df = pd.read_csv(file_path)

    total_rows = len(df)

    missing_counts = df.isna().sum()

    results = []

    for column in df.columns:
        missing_count = int(missing_counts[column])

        non_null_count = total_rows - missing_count

        if total_rows > 0:
            missing_percentage = round(
                missing_count / total_rows * 100,
                2,
            )
        else:
            missing_percentage = None

        results.append(
            {
                "file_name": file_path.name,
                "column_name": column,
                "total_rows": total_rows,
                "non_null_count": non_null_count,
                "missing_count": missing_count,
                "missing_percentage": missing_percentage,
            }
        )

    return results


def main() -> None:
    """Generate a missing values report for all datasets."""

    csv_files = get_csv_files(RAW_DATA_DIR)

    all_results = []

    for file_path in csv_files:
        print(f"Analyzing: {file_path.name}")

        statistics = analyze_missing_values(file_path)

        all_results.extend(statistics)

    report_df = pd.DataFrame(all_results)

    # Sort columns by missing percentage
    report_df = report_df.sort_values(
        by=["missing_percentage", "missing_count"],
        ascending=False,
        ignore_index=True,
    )

    # Filter columns containing missing values
    missing_df = report_df[
        report_df["missing_count"] > 0
    ]

    print("\n=== Columns With Missing Values ===")

    print(missing_df.to_string(index=False))

    print("\n=== Summary ===")

    print(f"Total datasets: {len(csv_files)}")
    print(f"Total columns: {len(report_df)}")
    print(f"Columns with missing values: {len(missing_df)}")

    complete_columns = len(report_df) - len(missing_df)

    print(f"Columns without missing values: {complete_columns}")

    # Export the complete report
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    output_file = REPORT_DIR / "missing_values_analysis.csv"

    report_df.to_csv(output_file, index=False)

    print(f"\nReport saved to: {output_file}")


if __name__ == "__main__":
    main()