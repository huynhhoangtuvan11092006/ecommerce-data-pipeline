from pathlib import Path

import pandas as pd

from dataset_overview import (
    RAW_DATA_DIR,
    REPORT_DIR,
    get_csv_files,
)


def analyze_data_types(
    file_path: Path,
) -> list[dict[str, str]]:
    """Analyze inferred data types for each CSV column."""

    df = pd.read_csv(file_path)

    results = []

    for column in df.columns:
        data_type = str(df[column].dtype)

        non_null_values = df[column].dropna()

        if not non_null_values.empty:
            sample_value = str(non_null_values.iloc[0])
        else:
            sample_value = ""

        results.append(
            {
                "file_name": file_path.name,
                "column_name": column,
                "pandas_dtype": data_type,
                "sample_value": sample_value,
            }
        )

    return results


def main() -> None:
    """Generate a data type analysis report."""

    csv_files = get_csv_files(RAW_DATA_DIR)

    all_results = []

    for file_path in csv_files:
        print(f"Analyzing: {file_path.name}")

        column_statistics = analyze_data_types(file_path)

        all_results.extend(column_statistics)

    report_df = pd.DataFrame(all_results)

    print("\n=== Data Types Analysis ===")
    print(report_df.to_string(index=False))

    print("\n=== Summary ===")
    print(f"Total files: {len(csv_files)}")
    print(f"Total columns: {len(report_df)}")

    print("\n=== Data Type Distribution ===")

    dtype_counts = report_df["pandas_dtype"].value_counts()

    print(dtype_counts.to_string())

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    output_file = REPORT_DIR / "data_types_analysis.csv"

    report_df.to_csv(output_file, index=False)

    print(f"\nReport saved to: {output_file}")


if __name__ == "__main__":
    main()