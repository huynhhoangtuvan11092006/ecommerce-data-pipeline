"""Full snapshot loader for the nine Olist raw tables."""
import csv
from pathlib import Path
from uuid import UUID, uuid4

import pandas as pd
from sqlalchemy import Connection, MetaData, Table, func, select

from src.warehouse import warehouse_engine

RAW_DIR = Path(__file__).resolve().parents[1] / "data/raw"
FILES = {
    name: f"olist_{name}_dataset.csv"
    for name in ("customers", "orders", "order_items", "order_payments",
                 "order_reviews", "products", "sellers", "geolocation")
}
FILES["category_translation"] = "product_category_name_translation.csv"


def validate_csv(path: Path, columns: list[str]) -> int:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        if next(reader, None) != columns:
            raise ValueError(f"{path.name}: unexpected header")
        count = 0
        for count, row in enumerate(reader, 1):
            if len(row) != len(columns) or any("\x00" in value for value in row):
                raise ValueError(f"{path.name}: invalid record {count}")
        if not count:
            raise ValueError(f"{path.name}: no records")
        return count


def insert_csv(conn: Connection, table: Table, path: Path, load_id: UUID) -> None:
    with pd.read_csv(path, dtype=str, na_filter=False, encoding="utf-8-sig",
                     chunksize=5000, skip_blank_lines=False) as chunks:
        for frame in chunks:
            frame["_source_file"] = path.name
            frame["_load_id"] = load_id
            conn.execute(table.insert(), frame.to_dict(orient="records"))


def replace_snapshot(conn: Connection, directory: Path, tables: list[Table],
                     load_id: UUID) -> dict[str, int]:
    """Caller owns the transaction. TRUNCATE locks all targets until commit."""
    counts = {}
    for table in tables:
        columns = [c.name for c in table.columns if not c.name.startswith("_")]
        counts[table.name] = validate_csv(directory / FILES[table.name], columns)

    format_table = conn.dialect.identifier_preparer.format_table
    conn.exec_driver_sql("TRUNCATE TABLE " + ", ".join(map(format_table, tables)))
    for table in tables:
        path = directory / FILES[table.name]
        insert_csv(conn, table, path, load_id)
        total, current = conn.execute(select(
            func.count(), func.count().filter(table.c._load_id == load_id)
        ).select_from(table)).one()
        if total != counts[table.name] or current != total:
            raise RuntimeError(f"{table.name}: load verification failed")
    return counts


def load_raw(directory: Path = RAW_DIR) -> tuple[UUID, dict[str, int]]:
    load_id = uuid4()
    metadata = MetaData(schema="raw")
    with warehouse_engine("loader").begin() as conn:
        tables = [Table(name, metadata, autoload_with=conn) for name in FILES]
        counts = replace_snapshot(conn, directory, tables, load_id)
    return load_id, counts


if __name__ == "__main__":
    batch, results = load_raw()
    print(f"Committed load {batch}")
    for name, count in results.items():
        print(f"{name}: {count:,}")
