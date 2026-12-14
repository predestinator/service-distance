# Service Distance

In small-town India the question that decides which mixer, geyser or air fryer to buy is often whether the brand has an authorised service centre you can actually reach. When I picked an air fryer for my mother in Kopargaon, I went for one with knobs and no screen because I wanted it easy to use and still working in ten years. Whether anyone nearby could fix it was the next question, and no shopping site answers it before checkout.

Service Distance is a Fetch.ai agent that answers it. Send a brand, an appliance and your PIN code:

```
> samsung fridge 423601
Samsung refrigerator near PIN 423601:
Far: repairs will mean couriering it or waiting for a pickup.
- Authorised Samsung CE Service Center - Vibhuti NX, ... Indira Nagar Nashik - 422010 (422010), about 92 km by road. 180057267864
  source: https://servicecenter.samsungdigitalservicecenter.com/ce/...-472736/Home, checked 2026-12-14
...
```

More examples are in `demo/transcript.txt`. The same lookup runs as a static web page in `web/` (screenshot in `demo/static_page.png`).

## How it works

1. A PIN code becomes a point on the map using the India Post pincode directory on data.gov.in. A PIN covers several post offices, so the agent takes the median of their coordinates and throws out offices that sit more than about 50 km off. The directory has swapped and zero coordinates in it, and this handles both. Results are cached in `data/pins_cache.json`.
2. Centres come from `data/centres.csv`: brand, the appliances they repair, address, PIN, phone, where the row came from and when it was checked.
3. Straight-line distance times 1.3 gives a rough road distance. Centres past 250 km are dropped.
4. The verdict: up to 15 km is easy, up to 60 km is doable, anything further is far.

The agent speaks Fetch.ai's standard chat protocol, so ASI:One and other agents can call it in plain text. Agents that prefer structure can send a `ServiceQuery(pincode, brand, category)` and get a `ServiceAnswer` back.

## Where the centres come from

`data/centres.csv` has 210 centres in Maharashtra and Goa, pulled on 14 Dec 2026 by `scripts/collect_centres.py` from each brand's own pages:

| Brand | Rows | Source | What they repair |
| --- | --- | --- | --- |
| Samsung | 66 | servicecenter.samsungdigitalservicecenter.com, the locator samsung.com/in links to | TV, fridge, washing machine, AC, microwave |
| Philips | 61 | philips.co.in service locator (data embedded in the page) | Personal care and mother-and-child products only |
| Panasonic | 50 | store.in.panasonic.com/service-centers | All products (not broken down) |
| V-Guard | 30 | vguard.in dealer and service network (its JSON endpoint) | All products (not broken down) |
| Kent | 3 | kent.co.in branch locator | Water purifiers (branch offices) |

Each row keeps its source page and the date it was pulled. Rows from a brand's own page are marked `verified`; anything else would be flagged in every reply as "not confirmed with the brand". There are none of those right now.

Brands I tried and couldn't get yet: LG, Havells (its public locator lists dealers, not service centres), Crompton, Bajaj, Whirlpool, Prestige and Usha. Their locators load from scripts, sit behind bot checks, or only give a phone number. Many "Whirlpool service centre Mumbai" style sites that rank in search are not run by the brands, so they're left out on purpose.

Philips kitchen appliances (air fryers, mixers) are serviced separately and aren't in the Philips list, so the agent says it has no centre for them rather than sending someone to a shaver repair shop.

Some brands put the map pin for a centre in the wrong town. If a pin is more than 30 km from the centre's own PIN code, the agent goes by the PIN code.

## Running it

```
pip install -r requirements.txt
python -m pytest -q                                          # 33 tests, one starts two agents locally
AGENT_SEED="any long phrase" python ask.py "havells geyser 423601"   # one question, no account needed
```

`ask.py` runs the agent and a small client together in a uAgents Bureau and prints the reply.

To put it on Agentverse:

```
AGENT_SEED="a long private phrase you keep" MAILBOX=1 python agent.py
```

Then open the Agent Inspector link it prints, sign in to Agentverse, and connect the mailbox. Keep the seed. It is the agent's identity, and a new seed means a new address.

## The static page

`web/` is a plain HTML page that runs the same lookup in the browser on cached data. `web/logic.js` is a port of `service_distance/answer.py`, and a test checks they give the same answers. `web/pins.json` places all 1,672 PIN codes in Maharashtra and Goa. To rebuild both data files after a refresh:

```
python scripts/collect_centres.py
python scripts/build_pin_table.py
python -m http.server -d web 8000      # then open http://localhost:8000/#samsung%20tv%20403601
```

To put it on Cloudflare Pages, create a Pages project with `web` as the output directory and no build command, or run `npx wrangler pages deploy web --project-name service-distance`. That needs a Cloudflare login.

`DATA_GOV_IN_API_KEY` sets your own data.gov.in key. Without it the code uses the public sample key from data.gov.in, which is rate limited.

## Limits

- Road distance is a straight line times 1.3. It's fine for a verdict, not for directions.
- Some brands send technicians to your home instead of asking you to walk in. The CSV doesn't record that yet.
- The public data.gov.in key returns at most 10 post offices per PIN and runs out after a few dozen requests, so the static page's PIN table is built from the full directory file instead. That file is a 2021 copy, and PIN codes already fetched live override it.
- The pincode API drops about one TLS handshake in five, so fetches retry up to three times.
