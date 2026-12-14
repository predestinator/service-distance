import pytest

from service_distance import centres
from service_distance.answer import answer, nearest, parse, verdict
from service_distance.pins import PinLocator

BRANDS = {"philips", "prestige", "havells", "bajaj", "kent"}


@pytest.fixture
def offline_pins():
    # data/pins_cache.json holds every PIN used here, so nothing goes to the network.
    def no_network(pin):
        raise AssertionError(f"tried to fetch {pin}")
    return PinLocator(fetch=no_network)


@pytest.fixture
def all_centres():
    return centres.load()


@pytest.mark.parametrize("text,expected", [
    ("Philips air fryer 423601", ("423601", "philips", "air fryer")),
    ("is there a havells geyser service near 403001?", ("403001", "havells", "water heater")),
    ("kent RO, pin 400001", ("400001", "kent", "water purifier")),
    ("prestige cooker", (None, "prestige", "pressure cooker")),
    ("phone 9028289006 philips", (None, "philips", None)),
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
    assert "No authorised service centre" in text


def test_sample_rows_are_flagged(all_centres, offline_pins):
    text = answer("bajaj fan 403001", all_centres, offline_pins)
    assert "Margao" in text.splitlines()[2]
    assert "(sample row, not checked)" in text


def test_asks_for_missing_pieces(all_centres, offline_pins):
    assert "6-digit PIN" in answer("philips air fryer", all_centres, offline_pins)
    assert answer("air fryer 423601", all_centres, offline_pins).startswith("Which brand?")
