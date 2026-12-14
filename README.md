# Service Distance

In small-town India the question that decides which mixer, geyser or air fryer to buy is often whether the brand has an authorised service centre you can actually reach. When I picked an air fryer for my mother in Kopargaon, I went for one with knobs and no screen because I wanted it easy to use and still working in ten years. Whether anyone nearby could fix it was the next question, and no shopping site answers it before checkout.

Service Distance is a Fetch.ai agent that answers it. Send a brand, an appliance and your PIN code:

```
> Philips air fryer 423601
Philips air fryer near PIN 423601:
Far: repairs will mean couriering it or waiting for a pickup.
- Sample: Philips authorised centre, Nashik Road, Station Road, Nashik Road (422101), about 81 km by road. (sample row, not checked)
- Sample: Philips authorised centre, Ahmednagar, Savedi Road, Ahmednagar (414001), about 124 km by road. (sample row, not checked)
- Sample: Philips authorised centre, Pune Camp, MG Road, Pune (411001), about 217 km by road. (sample row, not checked)
```

More examples are in `demo/transcript.txt`.

## How it works

1. A PIN code becomes a point on the map using the India Post pincode directory on data.gov.in. A PIN covers several post offices, so the agent takes the median of their coordinates and throws out offices that sit more than about 50 km off. The directory has swapped and zero coordinates in it, and this handles both. Results are cached in `data/pins_cache.json`.
2. Centres come from `data/centres.csv`: brand, the appliances they repair, address, PIN, phone, where the row came from and when it was checked.
3. Straight-line distance times 1.3 gives a rough road distance. Centres past 250 km are dropped.
4. The verdict: up to 15 km is easy, up to 60 km is doable, anything further is far.

The agent speaks Fetch.ai's standard chat protocol, so ASI:One and other agents can call it in plain text. Agents that prefer structure can send a `ServiceQuery(pincode, brand, category)` and get a `ServiceAnswer` back.

## The centre data is a sample

Every row in `data/centres.csv` right now is made up to exercise the code. The towns and PIN codes are real, the centre names are not, and each reply says "sample row, not checked". Brand locators (Philips, Havells and others) sit behind JavaScript widgets, and I haven't scraped them yet. To add a real centre, fill in `source_url` and `checked_on` and set `verified` to `yes`.

## Running it

```
pip install -r requirements.txt
python -m pytest -q                                          # 23 tests, one starts two agents locally
AGENT_SEED="any long phrase" python ask.py "havells geyser 423601"   # one question, no account needed
```

`ask.py` runs the agent and a small client together in a uAgents Bureau and prints the reply.

To put it on Agentverse:

```
AGENT_SEED="a long private phrase you keep" MAILBOX=1 python agent.py
```

Then open the Agent Inspector link it prints, sign in to Agentverse, and connect the mailbox. Keep the seed. It is the agent's identity, and a new seed means a new address.

`DATA_GOV_IN_API_KEY` sets your own data.gov.in key. Without it the code uses the public sample key from data.gov.in, which is rate limited.

## Limits

- Road distance is a straight line times 1.3. It's fine for a verdict, not for directions.
- Some brands send technicians to your home instead of asking you to walk in. The CSV doesn't record that yet.
- The pincode API drops about one TLS handshake in five, so fetches retry up to three times.
