"""Compare the final replay state against all five original transactional CSVs."""
import json
import unittest
from datetime import timedelta

from src.batches import BATCHES, KEYS, START, read_batch, rows


class BatchParity(unittest.TestCase):
    def test_release(self):
        manifest = json.loads((BATCHES / "manifest.json").read_bytes())
        self.assertEqual(len(manifest), 786)
        final = {name: {} for name in KEYS}
        for index in range(len(manifest)):
            day = START + timedelta(days=index)
            _, groups = read_batch(day)
            for name, changes in groups.items():
                for row in changes:
                    identity = tuple(row[k] for k in KEYS[name])
                    final[name][identity] = row
        for name, keys in KEYS.items():
            for row in rows(name):
                identity = tuple(row[k] for k in keys)
                self.assertEqual(final[name].pop(identity), row)
            self.assertFalse(final[name])
