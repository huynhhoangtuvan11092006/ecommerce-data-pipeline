import base64
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from dotenv import dotenv_values

from scripts.init_airflow_env import FERNET, init_airflow_env
from scripts.init_local_env import create_env


class AirflowSettings(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        template = Path(__file__).resolve().parents[2] / ".env.example"
        (self.root / ".env.example").write_bytes(template.read_bytes())
        self.path = self.root / ".env"

    def test_existing_settings_and_replay(self):
        self.path.write_text("DW_PORT=55432\nAIRFLOW_UI_PORT=18080\nAIRFLOW_META_PASSWORD=keep")
        init_airflow_env(self.root)
        values = dotenv_values(self.path)
        self.assertEqual(values["DW_PORT"], "55432")
        self.assertEqual(values["AIRFLOW_UI_PORT"], "18080")
        self.assertEqual(values["AIRFLOW_META_PASSWORD"], "keep")
        before = self.path.read_bytes()
        self.assertEqual(init_airflow_env(self.root), 0)
        self.assertEqual(before, self.path.read_bytes())

    def test_fresh_install(self):
        with self.assertRaises(FileNotFoundError):
            init_airflow_env(self.root)
        create_env(self.root)
        init_airflow_env(self.root)
        values = dotenv_values(self.path)
        self.assertEqual(values["AIRFLOW_META_DATABASE"], "airflow_meta")
        self.assertEqual(values["AIRFLOW__CORE__EXECUTOR"], "LocalExecutor")
        self.assertEqual(len(base64.urlsafe_b64decode(values[FERNET])), 32)
        keys = ["AIRFLOW_META_PASSWORD", "AIRFLOW__API__SECRET_KEY",
                "AIRFLOW__API_AUTH__JWT_SECRET"]
        self.assertEqual(len({values[key] for key in keys}), 3)
        for key in keys:
            self.assertRegex(values[key], "^[0-9a-f]{64}$")
            self.assertEqual(dotenv_values(self.root / ".env.example")[key], "")
