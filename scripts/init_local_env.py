"""Create a local PostgreSQL setup password without printing or replacing it."""

from pathlib import Path
import secrets


def create_env(root: Path) -> None:
    template = (root / ".env.example").read_text(encoding="utf-8")
    lines = template.splitlines()
    index = lines.index("PG_SETUP_PASSWORD=")
    lines[index] += secrets.token_hex(32)
    with (root / ".env").open("x", encoding="utf-8") as output:
        output.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    try:
        create_env(Path(__file__).resolve().parents[1])
    except FileExistsError:
        print("Existing .env preserved.")
    else:
        print("Created local .env.")
