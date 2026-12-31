from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from src.load_raw import validate_csv


class CsvValidation(TestCase):
    def test_logical_rows(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "fixture.csv"
            path.write_text('id,comment\n001,"a, b\nc"\n002,\n')
            self.assertEqual(validate_csv(path, ["id", "comment"]), 2)

    def test_reject_invalid_snapshot(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "fixture.csv"
            for data in ("b,a\n1,2", "a,b\n", "a,b\n1", "a,b\n1,2,3", "a,b\n1,\x00"):
                with self.subTest(data=data), self.assertRaises(ValueError):
                    path.write_text(data)
                    validate_csv(path, ["a", "b"])
