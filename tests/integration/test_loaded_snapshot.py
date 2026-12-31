"""Read-only reconciliation after loading the complete local Olist snapshot."""
import csv
from unittest import TestCase

from sqlalchemy import MetaData, Table, func, select

from src.load_raw import FILES, RAW_DIR
from src.warehouse import warehouse_engine


class LoadedSnapshot(TestCase):
    def test_committed_snapshot(self):
        batches = set()
        total = 0
        metadata = MetaData(schema="raw")
        with warehouse_engine("transformer").connect() as conn:
            for name, filename in FILES.items():
                with self.subTest(table=name):
                    with (RAW_DIR / filename).open(encoding="utf-8-sig", newline="") as stream:
                        records = csv.reader(stream, strict=True)
                        next(records)
                        expected = sum(1 for _ in records)
                    table = Table(name, metadata, autoload_with=conn)
                    keys = [table.c._source_file, table.c._load_id, table.c._loaded_at]
                    source, batch, loaded_at, actual = conn.execute(
                        select(*keys, func.count()).group_by(*keys)
                    ).one()
                    self.assertEqual(source, filename)
                    self.assertGreater(expected, 0)
                    self.assertEqual(actual, expected)
                    batches.add((batch, loaded_at))
                    total += actual
                    print(f"{name}: CSV {expected:,}, PostgreSQL {actual:,}")
        self.assertEqual(len(batches), 1)
        print(f"Total: {total:,}, load ID: {batch}")
