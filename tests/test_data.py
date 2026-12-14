import csv
import re
from pathlib import Path

from service_distance.pins import PinLocator

DATA = Path(__file__).resolve().parent.parent / "data" / "centres.csv"
ROWS = list(csv.DictReader(open(DATA, newline="")))
# Maharashtra and Goa, generously
LAT, LON = (14.8, 22.2), (72.5, 81.0)


def test_every_row_says_where_it_came_from():
    for r in ROWS:
        assert r["verified"] in {"yes", "no"}
        assert re.fullmatch(r"[1-9]\d{5}", r["pincode"]), r
        if r["verified"] == "yes":
            assert r["source_url"].startswith("https://"), r
            assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["checked_on"]), r


def test_at_least_five_brands_and_both_states():
    assert len({r["brand"] for r in ROWS}) >= 5
    pins = {r["pincode"][:2] for r in ROWS}
    assert "40" in pins and any(p in pins for p in ("41", "42", "43", "44"))
    assert any(r["pincode"].startswith("403") for r in ROWS)  # Goa


def test_map_pins_are_in_maharashtra_or_goa():
    for r in ROWS:
        if r["lat"]:
            assert LAT[0] <= float(r["lat"]) <= LAT[1] and LON[0] <= float(r["lon"]) <= LON[1], r


def test_every_pin_code_is_in_the_cache():
    cache = PinLocator().cache
    assert {r["pincode"] for r in ROWS} <= set(cache)
