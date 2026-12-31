"""Split the historical Olist release into deterministic daily changes."""
import csv
import hashlib
import json
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from src.load_raw import FILES, RAW_DIR

BATCHES = RAW_DIR.parent / "batches"
START = date(2016, 9, 4)
KEYS = {
    "orders": ("order_id",),
    "customers": ("customer_id",),
    "order_items": ("order_id", "order_item_id"),
    "order_payments": ("order_id", "payment_sequential"),
    "order_reviews": ("order_id", "review_id"),
}
EVENTS = {
    "order_approved_at": "approved",
    "order_delivered_carrier_date": "shipped",
    "order_delivered_customer_date": "delivered",
}


def rows(name: str):
    with (RAW_DIR / FILES[name]).open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream, strict=True)


def versions(order: dict[str, str]):
    purchase = order["order_purchase_timestamp"][:10]
    days = sorted({purchase, *(order[k][:10] for k in EVENTS if order[k][:10] >= purchase)})
    for day in days:
        current = order.copy()
        state = "created"
        for key, status in EVENTS.items():
            if order[key][:10] > day:
                current[key] = ""
            elif order[key]:
                state = status
        if day != days[-1]:
            current["order_status"] = state
        yield day, current


def generate() -> None:
    if BATCHES.exists() and any(BATCHES.iterdir()):
        raise FileExistsError("Keep the existing release or move it before regenerating")
    with TemporaryDirectory(dir=BATCHES.parent) as work:
        folder = Path(work) / "release"
        folder.mkdir()
        purchases, customers, events = {}, {}, {}

        def emit(day, name, row):
            date.fromisoformat(day)
            events.setdefault(day, []).append([name, row])

        for row in rows("orders"):
            day = row["order_purchase_timestamp"][:10]
            purchases[row["order_id"]] = customers[row["customer_id"]] = day
            for when, version in versions(row):
                emit(when, "orders", version)
        for name in list(KEYS)[1:]:
            for row in rows(name):
                day = customers[row["customer_id"]] if name == "customers" else purchases[row["order_id"]]
                if name == "order_reviews":
                    day = max(day, row["review_creation_date"][:10], row["review_answer_timestamp"][:10])
                emit(day, name, row)
        if min(events) != START.isoformat() or len(purchases) != 99441:
            raise ValueError("Expected the original Olist release")
        manifest = {}
        day = START
        end = date.fromisoformat(max(events))
        while day <= end:
            key = day.isoformat()
            data = json.dumps({"day": key, "changes": events.pop(key, [])},
                              separators=(",", ":")).encode()
            (folder / f"{key}.json").write_bytes(data)
            manifest[key] = hashlib.sha256(data).hexdigest()
            day += timedelta(days=1)
        (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        # New files inherit the project directory permissions on Windows.
        BATCHES.mkdir(exist_ok=True)
        for key in [*manifest, "manifest"]:
            with (BATCHES / f"{key}.json").open("xb") as output:
                output.write((folder / f"{key}.json").read_bytes())
        print(f"Generated {len(manifest)} simulation days through {end}")


def read_batch(day: date, folder: Path = BATCHES) -> tuple[str, dict[str, list]]:
    key = day.isoformat()
    manifest = json.loads((folder / "manifest.json").read_bytes())
    data = (folder / f"{key}.json").read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if manifest.get(key) != digest:
        raise ValueError(f"Invalid batch checksum for {key}")
    batch = json.loads(data)
    if batch["day"] != key:
        raise ValueError(f"Expected batch date {key}")
    groups = {name: [] for name in KEYS}
    seen = set()
    for name, row in batch["changes"]:
        identity = tuple(row[k] for k in KEYS[name])
        if not all(v.strip() for v in identity) or (name, identity) in seen:
            raise ValueError(f"Invalid or duplicate {name} key")
        seen.add((name, identity))
        groups[name].append(row)
    return digest, groups


if __name__ == "__main__":
    generate()
