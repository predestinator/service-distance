import json
import shutil
import subprocess
from pathlib import Path

import pytest

from service_distance import centres
from service_distance.answer import nearest, parse, verdict
from service_distance.pins import PinLocator

ROOT = Path(__file__).resolve().parent.parent
QUERIES = ["samsung fridge 423601", "philips trimmer 403001", "v-guard geyser 422605", "panasonic ac 413709",
           "kent ro 411001", "samsung tv 403601", "vguard 400029"]

NODE = """
import { lookup } from "./web/logic.js";
import { readFileSync } from "node:fs";
const C = JSON.parse(readFileSync("web/centres.json")), P = JSON.parse(readFileSync("web/pins.json"));
const out = {};
for (const q of JSON.parse(process.argv[1])) {
  const r = lookup(q, C, P);
  out[q] = r.error ? { error: r.error } : { verdict: r.verdict.text, names: r.matches.map((m) => m.centre.name), km: r.matches.map((m) => Math.round(m.roadKm)) };
}
console.log(JSON.stringify(out));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_static_page_gives_the_same_answers_as_the_agent():
    got = json.loads(subprocess.run(["node", "--input-type=module", "-e", NODE, json.dumps(QUERIES)],
                                    cwd=ROOT, capture_output=True, text=True, check=True).stdout)
    real, pins = centres.load(), PinLocator(fetch=lambda pin: [])
    for q in QUERIES:
        query = parse(q, {c.brand for c in real})
        _, matches = nearest(query, real, pins)
        assert got[q]["verdict"] == verdict(matches[0].road_km if matches else None), q
        assert got[q]["names"] == [m.centre.name for m in matches], q
        assert got[q]["km"] == [round(m.road_km) for m in matches], q
