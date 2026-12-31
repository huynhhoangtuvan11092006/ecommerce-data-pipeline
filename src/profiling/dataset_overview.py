from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]

RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
REPORT_DIR = PROJECT_ROOT / "docs" / "profiling"


def get_csv_files(directory: Path) -> list[Path]:
    """Find all CSV files in the specified directory."""

    csv_files = sorted(directory.glob("*.csv"))

    if not csv_files:
        raise FileNotFoundError(
            f"No CSV files found in {directory}"
        )

    return csv_files


def profile_csv(file_path: Path) -> dict[str, str | int | float]:
    """Collect basic statistics for a CSV file."""

    df = pd.read_csv(file_path)

    total_rows, total_columns = df.shape

    file_size_bytes = file_path.stat().st_size
    file_size_mib = file_size_bytes / (1024 ** 2)

    return {
        "file_name": file_path.name,
        "total_rows": total_rows,
        "total_columns": total_columns,
        "file_size_bytes": file_size_bytes,
        "file_size_mib": round(file_size_mib, 3),
    }


def main() -> None:
    """Generate an overview report for all CSV datasets."""

    csv_files = get_csv_files(RAW_DATA_DIR)

    print(f"Found {len(csv_files)} CSV files.")

    results = []

    for file_path in csv_files:
        print(f"Processing: {file_path.name}")

        statistics = profile_csv(file_path)

        results.append(statistics)

    overview_df = pd.DataFrame(results)

    print("\n=== Dataset Overview ===")
    print(overview_df.to_string(index=False))

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    output_file = REPORT_DIR / "dataset_overview.csv"

    overview_df.to_csv(output_file, index=False)

    print(f"\nReport saved to: {output_file}")


if __name__ == "__main__":
    main()