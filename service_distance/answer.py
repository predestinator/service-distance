"""Turns "philips air fryer 423601" into a short answer."""
import re
from dataclasses import dataclass

from .centres import Centre, km_between
from .pins import PinLocator

# Road distance in small-town Maharashtra runs about 1.3x the straight line.
ROAD_FACTOR = 1.3
# Past this nobody is carrying a mixer in for repair; leave it out of the list.
MAX_ROAD_KM = 250

# Brand locators list a few centres with map pins in the wrong town. If a pin
# sits further than this from the centre's own PIN code, trust the PIN code.
MAX_PIN_DRIFT_KM = 30

CATEGORY_WORDS = {
    "tv": "tv",
    "television": "tv",
    "fridge": "refrigerator",
    "refrigerator": "refrigerator",
    "washing machine": "washing machine",
    "washer": "washing machine",
    "ac": "air conditioner",
    "air conditioner": "air conditioner",
    "microwave": "microwave",
    "trimmer": "trimmer",
    "shaver": "shaver",
    "hair dryer": "hair dryer",
    "dryer": "hair dryer",
    "epilator": "epilator",
    "toothbrush": "toothbrush",
    "breast pump": "breast pump",
    "sterilizer": "sterilizer",
    "stabilizer": "stabilizer",
    "air fryer": "air fryer",
    "airfryer": "air fryer",
    "mixer": "mixer grinder",
    "grinder": "mixer grinder",
    "fan": "fan",
    "geyser": "water heater",
    "water heater": "water heater",
    "iron": "iron",
    "induction": "induction cooktop",
    "kettle": "kettle",
    "cooker": "pressure cooker",
    "purifier": "water purifier",
    "ro": "water purifier",
}


@dataclass
class Query:
    pincode: str | None
    brand: str | None
    category: str | None


@dataclass
class Match:
    centre: Centre
    road_km: float


def parse(text: str, brands: set[str]) -> Query:
    t = text.lower()
    pin = re.search(r"\b([1-9]\d{5})\b", t)
    squashed = t.replace("-", "")
    brand = next((b for b in sorted(brands, key=len, reverse=True)
                  if re.search(rf"\b{re.escape(b.replace('-', ''))}\b", squashed)), None)
    category = None
    for word, cat in sorted(CATEGORY_WORDS.items(), key=lambda kv: -len(kv[0])):
        if re.search(rf"\b{re.escape(word)}\b", t):
            category = cat
            break
    return Query(pin.group(1) if pin else None, brand, category)


def article(noun: str) -> str:
    return "an" if noun[0] in "aeiou" else "a"


def verdict(road_km: float | None) -> str:
    if road_km is None:
        return "No authorised service centre for this brand in our list. Expect to courier it, or buy a brand that has one near you."
    if road_km <= 15:
        return "Easy: an authorised centre is in your town."
    if road_km <= 60:
        return "Doable: a trip to the nearby city, or a technician visit if they cover your area."
    return "Far: repairs will mean couriering it or waiting for a pickup."


def locate_centre(c: Centre, pins: PinLocator) -> tuple[float, float] | None:
    by_pin = pins.locate(c.pincode)
    if c.point and (by_pin is None or km_between(c.point, by_pin) <= MAX_PIN_DRIFT_KM):
        return c.point
    return by_pin


def nearest(q: Query, centres: list[Centre], pins: PinLocator, limit: int = 3) -> tuple[tuple[float, float] | None, list[Match]]:
    home = pins.locate(q.pincode)
    if home is None:
        return None, []
    matches = []
    for c in centres:
        if c.brand != q.brand:
            continue
        if q.category and c.categories and q.category not in c.categories:
            continue
        where = locate_centre(c, pins)
        if where is None:
            continue
        road_km = km_between(home, where) * ROAD_FACTOR
        if road_km <= MAX_ROAD_KM:
            matches.append(Match(c, road_km))
    matches.sort(key=lambda m: m.road_km)
    return home, matches[:limit]


def answer(text: str, centres: list[Centre], pins: PinLocator) -> str:
    q = parse(text, {c.brand for c in centres})
    if not q.pincode:
        return "Send a 6-digit PIN code with the brand, for example: Philips air fryer 423601"
    if not q.brand:
        known = ", ".join(sorted({c.brand.title() for c in centres}))
        return f"Which brand? I have service centres for: {known}."
    home, matches = nearest(q, centres, pins)
    if home is None:
        return f"I couldn't find PIN {q.pincode} in the India Post directory."
    what = f"{q.brand.title()} {q.category}" if q.category else q.brand.title()
    if q.category and not any(c.brand == q.brand and (not c.categories or q.category in c.categories) for c in centres):
        return f"None of the {q.brand.title()} centres I know of repair {article(q.category)} {q.category}. I only have what the brand's own locator lists."
    lines = [f"{what} near PIN {q.pincode}:", verdict(matches[0].road_km if matches else None)]
    for m in matches:
        c = m.centre
        flag = "" if c.verified else " (not confirmed with the brand)"
        phone = f" {c.phone}" if c.phone else ""
        lines.append(f"- {c.name}, {c.address} ({c.pincode}), about {m.road_km:.0f} km by road.{phone}{flag}")
        if c.verified:
            lines.append(f"  source: {c.source_url}, checked {c.checked_on}")
    return "\n".join(lines)
