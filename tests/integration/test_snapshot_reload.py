"""Synthetic fixtures only. All writes target session-local temporary tables."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from uuid import uuid4

from sqlalchemy import MetaData, Table, select
from sqlalchemy.exc import IntegrityError

from src.load_raw import FILES, replace_snapshot
from src.warehouse import warehouse_engine


class SnapshotTest(TestCase):
    def test_reload_and_rollback(self):
        with TemporaryDirectory() as folder, warehouse_engine().connect() as conn:
            directory = Path(folder)
            metadata = MetaData(schema="pg_temp")
            tables = []
            values = ["00123", "NA", "", "  text  ", "a, b\nc"]
            with conn.begin():
                for name, filename in FILES.items():
                    conn.exec_driver_sql(
                        f"CREATE TEMP TABLE {name} (LIKE raw.{name} INCLUDING DEFAULTS)"
                    )
                    source = Table(name, MetaData(), schema="raw", autoload_with=conn)
                    table = source.to_metadata(metadata, schema="pg_temp")
                    tables.append(table)
                    header = list(table.c.keys())[:-3]
                    with (directory / filename).open("w", newline="", encoding="utf-8") as f:
                        writer = csv.writer(f)
                        writer.writerow(header)
                        writer.writerow((values + ["x"] * len(header))[:len(header)])
                conn.exec_driver_sql(
                    "ALTER TABLE pg_temp.orders ADD CHECK (order_id <> 'fail')"
                )
            for _ in range(2):
                batch = uuid4()
                with conn.begin():
                    counts = replace_snapshot(conn, directory, tables, batch)
                    self.assertEqual(counts, dict.fromkeys(FILES, 1))
                    row = conn.execute(select(tables[0])).one()
                    self.assertEqual(list(row[:-3]), values)
                    self.assertEqual(row[-3:-1], (FILES["customers"], batch))
                    self.assertIsNotNone(row[-1])

            path = directory / FILES["orders"]
            path.write_text(path.read_text().replace("00123", "fail"))
            with self.assertRaises(IntegrityError), conn.begin():
                replace_snapshot(conn, directory, tables, uuid4())
            for table in tables:
                self.assertEqual(conn.execute(select(table.c._load_id)).scalar_one(), batch)

