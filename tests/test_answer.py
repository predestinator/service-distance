from pathlib import Path

import pytest

from service_distance import centres
from service_distance.answer import answer, locate_centre, nearest, parse, verdict
from service_distance.pins import PinLocator

BRANDS = {"philips", "prestige", "havells", "bajaj", "kent", "v-guard"}
SAMPLE = Path(__file__).parent / "fixtures" / "centres_sample.csv"


@pytest.fixture
def offline_pins():
    # data/pins_cache.json holds every PIN used here, so nothing goes to the network.
    def no_network(pin):
        raise AssertionError(f"tried to fetch {pin}")
    return PinLocator(fetch=no_network)


@pytest.fixture
def all_centres():
    # Made-up centres in real towns; the logic tests shouldn't move when the real list is refreshed.
    return centres.load(SAMPLE)


@pytest.mark.parametrize("text,expected", [
    ("Philips air fryer 423601", ("423601", "philips", "air fryer")),
    ("is there a havells geyser service near 403001?", ("403001", "havells", "water heater")),
    ("kent RO, pin 400001", ("400001", "kent", "water purifier")),
    ("prestige cooker", (None, "prestige", "pressure cooker")),
    ("phone 9028289006 philips", (None, "philips", None)),
    ("vguard stabilizer 422605", ("422605", "v-guard", "stabilizer")),
    ("V-Guard fan 422605", ("422605", "v-guard", "fan")),
])
def test_parse(text, expected):
    q = parse(text, BRANDS)
    assert (q.pincode, q.brand, q.category) == expected


@pytest.mark.parametrize("km,start", [(4, "Easy"), (15, "Easy"), (40, "Doable"), (61, "Far"), (None, "No authorised")])
def test_verdict_bands(km, start):
    assert verdict(km).startswith(start)


def test_kopargaon_havells_is_in_town(all_centres, offline_pins):
    q = parse("havells fan 423601", BRANDS)
    _, matches = nearest(q, all_centres, offline_pins)
    assert matches[0].centre.pincode == "423601"
    assert matches[0].road_km < 15
    assert [m.road_km for m in matches] == sorted(m.road_km for m in matches)


def test_kopargaon_philips_is_far(all_centres, offline_pins):
    # Nashik Road is the nearest sample Philips centre, about 80 km by road.
    lines = answer("Philips air fryer 423601", all_centres, offline_pins).splitlines()
    assert lines[1].startswith("Far")
    assert "Nashik Road" in lines[2]
    assert "Pune" in lines[-1]


def test_centres_past_250_km_are_left_out(all_centres, offline_pins):
    text = answer("havells geyser 423601", all_centres, offline_pins)
    assert "Kopargaon" in text
    assert "Panaji" not in text


def test_shrirampur_prestige_is_in_town(all_centres, offline_pins):
    lines = answer("prestige cooker 413709", all_centres, offline_pins).splitlines()
    assert lines[1].startswith("Easy")
    assert "Shrirampur" in lines[2]


def test_category_filter_excludes_centres_that_do_not_fix_it(all_centres, offline_pins):
    q = parse("kent purifier 422605", BRANDS)
    _, matches = nearest(q, all_centres, offline_pins)
    assert {m.centre.pincode for m in matches} == {"400001", "411001"}


def test_brand_with_no_centre_for_that_appliance(all_centres, offline_pins):
    text = answer("prestige fan 423601", all_centres, offline_pins)
    assert text.startswith("None of the Prestige centres I know of repair a fan.")


def test_unconfirmed_rows_are_flagged(all_centres, offline_pins):
    text = answer("bajaj fan 403001", all_centres, offline_pins)
    assert "Margao" in text.splitlines()[2]
    assert "(not confirmed with the brand)" in text
    assert "source:" not in text


def test_asks_for_missing_pieces(all_centres, offline_pins):
    assert "6-digit PIN" in answer("philips air fryer", all_centres, offline_pins)
    assert answer("air fryer 423601", all_centres, offline_pins).startswith("Which brand?")


def test_map_pin_in_the_wrong_town_falls_back_to_pin_code(offline_pins):
    c = centres.Centre("x", set(), "X", "", "423601", "", "", "", True, point=(19.9, 74.46))
    assert locate_centre(c, offline_pins) == (19.9, 74.46)
    c.point = (18.52, 73.86)  # Pune, 200 km from Kopargaon
    assert locate_centre(c, offline_pins) == offline_pins.locate("423601")


def test_real_list_answers_from_the_brands_own_pages(offline_pins):
    real = centres.load()
    lines = answer("philips trimmer 403001", real, offline_pins).splitlines()
    assert lines[1].startswith("Easy")
    assert "Panaji" in lines[2]
    assert lines[3].strip() .startswith("source: https://www.philips.co.in/")
