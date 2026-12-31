from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from scripts.init_local_env import create_env


class LocalEnvTests(TestCase):
    def test_generated_password_and_existing_file_preserved(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".env.example").write_text("DW_PORT=55432\nPG_SETUP_PASSWORD=\n")
            create_env(root)
            first = (root / ".env").read_text()
            self.assertRegex(first, r"^DW_PORT=55432\nPG_SETUP_PASSWORD=[a-f0-9]{64}\n$")
            with self.assertRaises(FileExistsError):
                create_env(root)
            self.assertEqual(first, (root / ".env").read_text())
