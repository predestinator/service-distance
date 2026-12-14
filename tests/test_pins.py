import json

import pytest

from service_distance import pins


def office(lat, lon):
    return {"latitude": str(lat), "longitude": str(lon)}


def test_centroid_drops_swapped_and_far_coordinates():
    offices = [office(19.90, 74.45), office(19.92, 74.47), office(19.91, 74.46),
               office(74.46, 19.91),   # lat/lon swapped, outside India
               office(0, 0),
               office("NA", "NA"),
               office(21.5, 74.46)]   # inside India but 180 km off
    lat, lon = pins.centroid(offices)
    assert lat == pytest.approx(19.91, abs=0.01)
    assert lon == pytest.approx(74.46, abs=0.01)


def test_two_far_apart_offices_give_their_midpoint():
    assert pins.centroid([office(19.0, 74.0), office(20.2, 75.2)]) == (19.6, 74.6)


def test_centroid_of_nothing_usable_is_none():
    assert pins.centroid([office("NA", ""), office(0, 0)]) is None


def test_locator_hits_the_network_once_per_pin(tmp_path):
    calls = []

    def fake_fetch(pin):
        calls.append(pin)
        return [office(19.9, 74.45)]

    cache = tmp_path / "cache.json"
    loc = pins.PinLocator(cache, fake_fetch)
    assert loc.locate("423601") == (19.9, 74.45)
    assert loc.locate("423601") == (19.9, 74.45)
    assert calls == ["423601"]
    assert pins.PinLocator(cache, fake_fetch).locate("423601") == (19.9, 74.45)
    assert calls == ["423601"]
    assert json.loads(cache.read_text()) == {"423601": [19.9, 74.45]}


def test_unknown_pin_is_cached_as_none(tmp_path):
    loc = pins.PinLocator(tmp_path / "c.json", lambda pin: [])
    assert loc.locate("999999") is None
    assert loc.cache == {"999999": None}
