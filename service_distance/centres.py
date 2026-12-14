import csv
import math
from dataclasses import dataclass
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "centres.csv"


@dataclass
class Centre:
    brand: str
    categories: set[str]
    name: str
    address: str
    pincode: str
    phone: str
    source_url: str
    checked_on: str
    verified: bool
    point: tuple[float, float] | None = None


def _point(row: dict) -> tuple[float, float] | None:
    try:
        return float(row["lat"]), float(row["lon"])
    except (KeyError, TypeError, ValueError):
        return None


def load(path: Path = DATA) -> list[Centre]:
    with open(path, newline="") as f:
        return [
            Centre(
                brand=row["brand"].strip().lower(),
                categories={c.strip().lower() for c in row["categories"].split(";") if c.strip()},
                name=row["name"],
                address=row["address"],
                pincode=row["pincode"],
                phone=row["phone"],
                source_url=row["source_url"],
                checked_on=row["checked_on"],
                verified=row["verified"].strip().lower() == "yes",
                point=_point(row),
            )
            for row in csv.DictReader(f)
        ]


def km_between(a: tuple[float, float], b: tuple[float, float]) -> float:
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))
