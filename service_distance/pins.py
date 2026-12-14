"""PIN code to a rough centre point, from the Department of Posts directory on data.gov.in.

Each PIN covers several post offices. We take the median of their coordinates
and drop offices that sit far from it; the directory has a fair number of
swapped or zero coordinates.
"""
import json
import os
import statistics
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

RESOURCE = "https://api.data.gov.in/resource/5c2f62fe-5afa-4119-a499-fec9d604d5bd"
# data.gov.in's published sample key works for low volume; set your own for real use.
SAMPLE_KEY = "579b464db66ec23bdd000001cdd3946e44ce4aad7209ff7b23ac571b"
CACHE = Path(__file__).resolve().parent.parent / "data" / "pins_cache.json"

# India's bounding box, loosely
LAT_RANGE = (6.0, 37.5)
LON_RANGE = (68.0, 97.5)
MAX_SPREAD_DEG = 0.5  # about 50 km


def fetch_offices(pin: str) -> list[dict]:
    params = {
        "api-key": os.environ.get("DATA_GOV_IN_API_KEY", SAMPLE_KEY),
        "format": "json",
        "limit": "100",
        "filters[pincode]": pin,
    }
    url = RESOURCE + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "service-distance/0.1"})
    # api.data.gov.in drops roughly one TLS handshake in five; a second try nearly always works.
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)["records"]
        except (urllib.error.URLError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(2)


def centroid(offices: list[dict]) -> tuple[float, float] | None:
    pts = []
    for o in offices:
        try:
            lat, lon = float(o["latitude"]), float(o["longitude"])
        except (KeyError, TypeError, ValueError):
            continue
        if LAT_RANGE[0] <= lat <= LAT_RANGE[1] and LON_RANGE[0] <= lon <= LON_RANGE[1]:
            pts.append((lat, lon))
    if not pts:
        return None
    mlat = statistics.median(p[0] for p in pts)
    mlon = statistics.median(p[1] for p in pts)
    near = [p for p in pts if abs(p[0] - mlat) < MAX_SPREAD_DEG and abs(p[1] - mlon) < MAX_SPREAD_DEG]
    if not near:
        # Two offices far apart and nothing to break the tie: the PIN is unreliable either way.
        return (round(mlat, 5), round(mlon, 5))
    return (round(statistics.mean(p[0] for p in near), 5), round(statistics.mean(p[1] for p in near), 5))


class PinLocator:
    def __init__(self, cache_path: Path = CACHE, fetch=fetch_offices):
        self.cache_path = cache_path
        self.fetch = fetch
        self.cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}

    def locate(self, pin: str) -> tuple[float, float] | None:
        if pin in self.cache:
            hit = self.cache[pin]
            return tuple(hit) if hit else None
        point = centroid(self.fetch(pin))
        self.cache[pin] = list(point) if point else None
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        self.cache_path.write_text(json.dumps(self.cache, indent=1, sort_keys=True))
        return point
