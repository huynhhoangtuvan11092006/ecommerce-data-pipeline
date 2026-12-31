import hashlib
import json
import os
import unittest
from datetime import date, timedelta
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

from src.batches import START, read_batch, versions
from src.daily import notify, scheduled_day


class DailyTests(unittest.TestCase):
    def test_event_visibility(self):
        order = dict(order_purchase_timestamp="2016-09-04", order_approved_at="2016-09-04",
                     order_delivered_carrier_date="2016-09-05",
                     order_delivered_customer_date="2016-09-06", order_status="delivered")
        events = dict(versions(order))
        self.assertEqual([v["order_status"] for v in events.values()], ["approved", "shipped", "delivered"])
        self.assertEqual(events["2016-09-05"]["order_delivered_customer_date"], "")
        self.assertEqual(events["2016-09-06"], order)

    def test_batch_validation(self):
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            key = START.isoformat()
            path = folder / f"{key}.json"

            def save(day, changes):
                path.write_bytes(json.dumps(dict(day=day, changes=changes)).encode())
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                (folder / "manifest.json").write_bytes(json.dumps({key: digest}).encode())

            save(key, [])
            self.assertFalse(any(read_batch(START, folder)[1].values()))
            path.write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "checksum"):
                read_batch(START, folder)
            save("2016-09-05", [])
            with self.assertRaisesRegex(ValueError, "date"):
                read_batch(START, folder)
            save(key, [["orders", {"order_id": "a"}]] * 2)
            with self.assertRaisesRegex(ValueError, "duplicate"):
                read_batch(START, folder)

    def test_schedule_uses_anchor_on_retry(self):
        conn = Mock()
        slot = date(2026, 12, 1)
        conn.exec_driver_sql.return_value.first.return_value = SimpleNamespace(day=START, scheduled_for=slot)
        for offset in (0, 1, 1, 3):
            delta = timedelta(days=offset)
            self.assertEqual(scheduled_day(conn, slot + delta), START + delta)

    @patch("src.daily.dotenv_values", return_value={})
    @patch("src.daily.urlopen")
    def test_optional_telegram(self, send, config):
        with patch.dict(os.environ, {}, clear=True):
            notify("offline")
            send.assert_not_called()
            os.environ.update(TELEGRAM_BOT_TOKEN="fixture", TELEGRAM_CHAT_ID="123")
            send.return_value = BytesIO(b'{"ok":true}')
            notify("failure")
            self.assertEqual(json.loads(send.call_args.args[0].data), {"chat_id": "123", "text": "failure"})
            send.side_effect = OSError("fixture")
            with patch("builtins.print") as log:
                notify("failure")
                self.assertNotIn("fixture", str(log.call_args))
