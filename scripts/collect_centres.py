"""Rebuilds data/centres.csv from brands' own service-centre pages.

    python scripts/collect_centres.py

Only Maharashtra and Goa for now. Each source is a brand's official site or
the locator the brand links to from its support page. Rows keep the page they
came from and the date they were pulled.
"""
import csv
import datetime
import html
import json
import re
import subprocess
import sys
import time
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "centres.csv"
STATES = {"maharashtra", "mh", "goa"}
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
TODAY = datetime.date.today().isoformat()
FIELDS = ["brand", "categories", "name", "address", "pincode", "lat", "lon", "phone", "source_url", "checked_on", "verified"]


def get(url):
    # Several of these sites stall Python's TLS client but answer curl fine.
    for attempt in range(3):
        out = subprocess.run(["curl", "-s", "-L", "-m", "60", "-A", UA, url], capture_output=True, text=True)
        if out.returncode == 0 and out.stdout:
            return out.stdout
        time.sleep(3)
    raise RuntimeError(f"could not fetch {url}")


def clean(s):
    return re.sub(r"\s+", " ", html.unescape(s or "")).strip(" ,")


def pin_in(s):
    m = re.search(r"\b([1-9]\d{2})\s?(\d{3})\b", s or "")
    return m.group(1) + m.group(2) if m else ""


def row(brand, categories, name, address, pincode, lat, lon, phone, url):
    return {"brand": brand, "categories": categories, "name": clean(name), "address": clean(address),
            "pincode": pincode, "lat": lat, "lon": lon, "phone": clean(phone), "source_url": url,
            "checked_on": TODAY, "verified": "yes"}


def philips():
    url = "https://www.philips.co.in/c-s/support/service-locator"
    s = get(url).replace('\\"', '"').replace("\\\\", "\\")
    seen = {}
    for m in re.finditer(r'"address":\{', s):
        start = s.rfind('{"', 0, m.start())
        # Walk out to the object that holds "address"
        depth, i = 0, m.start()
        while i > 0:
            i -= 1
            if s[i] == "}":
                depth += 1
            elif s[i] == "{":
                if depth == 0:
                    break
                depth -= 1
        depth, j = 0, i
        while j < len(s):
            if s[j] == "{":
                depth += 1
            elif s[j] == "}":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        try:
            o = json.loads(s[i:j + 1])
        except ValueError:
            continue
        a = o["address"]
        if (a.get("state") or "").lower() in STATES:
            seen[o["uid"]] = row("philips", "trimmer;shaver;hair dryer;epilator;toothbrush;breast pump;sterilizer",
                                 o["general"]["name"], a["address1"], pin_in(a.get("zipcode")) or pin_in(a["address1"]),
                                 a.get("latitude", ""), a.get("longitude", ""), o.get("contact", {}).get("phonenumber", ""), url)
    return list(seen.values())


def panasonic():
    url = "https://store.in.panasonic.com/service-centers"
    b = get(url)
    rows = []
    for m in re.finditer(r'<div class="(Maharashtra|Goa) contact-block">(.*?)</div>\s*</div>', b, re.S):
        block = m.group(2)
        name = re.search(r'contact-title">([^<]*)<', block)
        addr = re.search(r'contact-address">.*?class="value">([^<]*)<', block, re.S)
        phone = re.search(r'href="tel:([^"]*)"', block)
        address = addr.group(1) if addr else ""
        rows.append(row("panasonic", "", name.group(1) if name else "", address, pin_in(address), "", "",
                        phone.group(1) if phone else "", url))
    return rows


def samsung():
    base = "https://servicecenter.samsungdigitalservicecenter.com/ce/location/"
    rows = {}
    for state in ("maharashtra", "goa"):
        for page in range(1, 40):
            b = get(f"{base}{state}?page={page}")
            boxes = b.split('<div class="store-info-box">')[1:]
            new = 0
            for box in boxes:
                link = re.search(r'outlet-name">.*?<a href="([^"]+)"[^>]*>\s*([^<]+?)\s*</a>', box, re.S)
                if not link or link.group(1) in rows:
                    continue
                addr = re.search(r'outlet-address">.*?<div class="info-text">(.*?)</div>', box, re.S)
                address = clean(re.sub(r"<[^>]+>", " ", addr.group(1))) if addr else ""
                lat = re.search(r'outlet-latitude" value="([^"]*)"', box)
                lon = re.search(r'outlet-longitude" value="([^"]*)"', box)
                phone = re.search(r'href="tel:([^"]*)"', box)
                rows[link.group(1)] = row("samsung", "tv;refrigerator;washing machine;air conditioner;microwave",
                                          link.group(2), address, pin_in(address),
                                          lat.group(1) if lat else "", lon.group(1) if lon else "",
                                          phone.group(1) if phone else "", link.group(1))
                new += 1
            if not new:
                break
    return list(rows.values())


def vguard():
    page = "https://www.vguard.in/home/dealer-service-network"
    rows = []
    for state_id in ("22", "12"):  # Maharashtra, Goa on V-Guard's own list
        d = json.loads(get(f"https://www.vguard.in/index.php/client/search_locations/service_centers?page_id=1&state_id={state_id}&city_id=&searchkey=").strip())
        for m in d.get("map_data") or []:
            address = ", ".join(x for x in (clean(m["address1"]), clean(m["address2"]), clean(m.get("district"))) if x)
            rows.append(row("v-guard", "", m["service_provider_name"], address, pin_in(m["pincode"]),
                            m.get("lat", ""), m.get("long", ""), m["phone_no"], page))
    return rows


def kent():
    url = "https://www.kent.co.in/pages/branch-locator"
    t = clean(re.sub(r"<[^>]+>", " ", re.sub(r"<script[\s\S]*?<\/script>", " ", get(url))))
    rows = []
    for part in t.split("Kent RO Systems Ltd")[1:]:
        m = re.match(r"\.?\s*(.{10,200}?(?:Mumbai|Pune|Nagpur|Nashik|Goa|Panaji|Thane)[^–]*?)\s*–\s*(\d{6})", part)
        if m:
            rows.append(row("kent", "water purifier", "Kent RO Systems Ltd branch", m.group(1).replace(",br>", " "),
                            m.group(2), "", "", "", url))
    unique = {(r["address"], r["pincode"]): r for r in rows}
    return list(unique.values())


def main():
    rows = []
    for source in (philips, panasonic, samsung, vguard, kent):
        got = source()
        print(f"{source.__name__}: {len(got)}", file=sys.stderr)
        rows += got
    rows = [r for r in rows if r["pincode"]]
    rows.sort(key=lambda r: (r["brand"], r["pincode"], r["name"]))
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} rows -> {OUT}", file=sys.stderr)


if __name__ == "__main__":
    main()
