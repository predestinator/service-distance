// Same rules as service_distance/answer.py, for the static page.
// tests/test_web_parity.py checks the two give the same answers.

export const ROAD_FACTOR = 1.3;
export const MAX_ROAD_KM = 250;
export const MAX_PIN_DRIFT_KM = 30;

const CATEGORY_WORDS = {
  "tv": "tv", "television": "tv", "fridge": "refrigerator", "refrigerator": "refrigerator",
  "washing machine": "washing machine", "washer": "washing machine", "ac": "air conditioner",
  "air conditioner": "air conditioner", "microwave": "microwave", "trimmer": "trimmer", "shaver": "shaver",
  "hair dryer": "hair dryer", "dryer": "hair dryer", "epilator": "epilator", "toothbrush": "toothbrush",
  "breast pump": "breast pump", "sterilizer": "sterilizer", "stabilizer": "stabilizer",
  "air fryer": "air fryer", "airfryer": "air fryer", "mixer": "mixer grinder", "grinder": "mixer grinder",
  "fan": "fan", "geyser": "water heater", "water heater": "water heater", "iron": "iron",
  "induction": "induction cooktop", "kettle": "kettle", "cooker": "pressure cooker",
  "purifier": "water purifier", "ro": "water purifier",
};

const escape = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const word = (w, text) => new RegExp(`\\b${escape(w)}\\b`).test(text);

export function parse(text, brands) {
  const t = text.toLowerCase();
  const pin = t.match(/\b([1-9]\d{5})\b/);
  const squashed = t.replaceAll("-", "");
  const brand = [...brands].sort((a, b) => b.length - a.length).find((b) => word(b.replaceAll("-", ""), squashed)) ?? null;
  const entry = Object.entries(CATEGORY_WORDS).sort((a, b) => b[0].length - a[0].length).find(([w]) => word(w, t));
  return { pincode: pin ? pin[1] : null, brand, category: entry ? entry[1] : null };
}

export function km(a, b) {
  const r = Math.PI / 180;
  const [lat1, lon1, lat2, lon2] = [a[0] * r, a[1] * r, b[0] * r, b[1] * r];
  const h = Math.sin((lat2 - lat1) / 2) ** 2 + Math.cos(lat1) * Math.cos(lat2) * Math.sin((lon2 - lon1) / 2) ** 2;
  return 2 * 6371 * Math.asin(Math.sqrt(h));
}

export function verdict(roadKm) {
  if (roadKm == null) return { level: "none", text: "No authorised service centre for this brand in our list. Expect to courier it, or buy a brand that has one near you." };
  if (roadKm <= 15) return { level: "easy", text: "Easy: an authorised centre is in your town." };
  if (roadKm <= 60) return { level: "doable", text: "Doable: a trip to the nearby city, or a technician visit if they cover your area." };
  return { level: "far", text: "Far: repairs will mean couriering it or waiting for a pickup." };
}

function locateCentre(c, pins) {
  const byPin = pins[c.pincode] ?? null;
  if (c.point && (!byPin || km(c.point, byPin) <= MAX_PIN_DRIFT_KM)) return c.point;
  return byPin;
}

const title = (s) => s.replace(/(^|[\s-])(\w)/g, (m, sep, ch) => sep + ch.toUpperCase());

// Returns { error } or { what, verdict, matches: [{ centre, roadKm }] }.
export function lookup(text, centres, pins) {
  const brands = new Set(centres.map((c) => c.brand));
  const q = parse(text, brands);
  if (!q.pincode) return { error: "Send a 6-digit PIN code with the brand, for example: Philips trimmer 403001" };
  if (!q.brand) return { error: `Which brand? I have service centres for: ${[...brands].map(title).sort().join(", ")}.` };
  const home = pins[q.pincode];
  if (!home) return { error: `I don't have PIN ${q.pincode}. This page covers Maharashtra and Goa.` };
  if (q.category && !centres.some((c) => c.brand === q.brand && (!c.categories.length || c.categories.includes(q.category)))) {
    return { error: `None of the ${title(q.brand)} centres I know of repair ${/^[aeiou]/.test(q.category) ? "an" : "a"} ${q.category}. I only have what the brand's own locator lists.` };
  }
  const matches = [];
  for (const c of centres) {
    if (c.brand !== q.brand) continue;
    if (q.category && c.categories.length && !c.categories.includes(q.category)) continue;
    const where = locateCentre(c, pins);
    if (!where) continue;
    const roadKm = km(home, where) * ROAD_FACTOR;
    if (roadKm <= MAX_ROAD_KM) matches.push({ centre: c, roadKm });
  }
  matches.sort((a, b) => a.roadKm - b.roadKm);
  const top = matches.slice(0, 3);
  const what = q.category ? `${title(q.brand)} ${q.category}` : title(q.brand);
  return { what, pincode: q.pincode, verdict: verdict(top.length ? top[0].roadKm : null), matches: top };
}
