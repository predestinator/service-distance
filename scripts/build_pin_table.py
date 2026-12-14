"""Writes the static page's data: web/pins.json (one point per PIN code in
Maharashtra and Goa) and web/centres.json (data/centres.csv as JSON).

    python scripts/build_pin_table.py [pincode.csv]

The input is India Post's All India Pincode Directory as published on
data.gov.in. The live API caps the public key at a few requests, so this
reads the full CSV instead; by default a 2021 copy mirrored on GitHub.
That copy has some offices in the wrong town (Bhusawal H.O sits near Jalna),
so PIN codes already fetched from the live API in data/pins_cache.json win.
"""
import csv
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from service_distance.pins import centroid  # noqa: E402

MIRROR = "https://raw.githubusercontent.com/harshvardhaniimi/IndiaPIN/main/data-raw/pincode.csv"
OUT = ROOT / "web" / "pins.json"
STATES = {"MAHARASHTRA", "GOA"}


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp/pincode.csv")
    if not src.exists():
        subprocess.run(["curl", "-s", "-L", "-m", "300", "-o", str(src), MIRROR], check=True)
    offices = defaultdict(list)
    with open(src, newline="", encoding="utf8", errors="ignore") as f:
        for r in csv.DictReader(f):
            if r["StateName"] in STATES:
                offices[r["Pincode"]].append({"latitude": r["Latitude"], "longitude": r["Longitude"]})
    table = {pin: [round(p[0], 5), round(p[1], 5)] for pin, offs in sorted(offices.items()) if (p := centroid(offs))}
    live = json.loads((ROOT / "data" / "pins_cache.json").read_text())
    table.update({pin: [round(p[0], 5), round(p[1], 5)] for pin, p in live.items() if p})
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(dict(sorted(table.items())), separators=(",", ":")))
    print(f"{len(table)} PIN codes placed -> {OUT}", file=sys.stderr)

    with open(ROOT / "data" / "centres.csv", newline="") as f:
        centres = [
            {"brand": r["brand"], "categories": [c for c in r["categories"].split(";") if c], "name": r["name"],
             "address": r["address"], "pincode": r["pincode"], "phone": r["phone"],
             "point": [float(r["lat"]), float(r["lon"])] if r["lat"] else None,
             "source_url": r["source_url"], "checked_on": r["checked_on"], "verified": r["verified"] == "yes"}
            for r in csv.DictReader(f)
        ]
    (ROOT / "web" / "centres.json").write_text(json.dumps(centres, separators=(",", ":"), ensure_ascii=False))
    print(f"{len(centres)} centres -> web/centres.json", file=sys.stderr)


if __name__ == "__main__":
    main()
