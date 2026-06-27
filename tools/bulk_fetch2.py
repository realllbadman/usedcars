#!/usr/bin/env python3
"""Round 2: generation-coded Commons searches for vehicles still without a photo.
Stages to static/images/photos/_c2-<slug>-1.jpg. Logs to /tmp/bulk2.log."""
import json, subprocess, urllib.parse, time, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_photo import fetch
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from backend.seed_data import build_catalog, PHOTOS

UA = "Mozilla/5.0 (X11; Linux x86_64) Chrome/124.0 Safari/537.36"
BAD = ("interior", "engine", "dashboard", "rear", "badge", "wheel", "boot", "spy",
       "prototype", "concept", "cutaway", "gauge", "wrc", "rally", "rallycross",
       "race", "racing", "motorsport", "supercar", "tcr", "livery", "police",
       "taxi", "ambulance", "fire", "drift", "tuning", "modified", "lowered",
       "camou", "wrap", "snow", "crash", "museum", "classic", "vintage", "review",
       "logo", "emblem", "cupra", "vrs", "gti", "avant", "estate", "wagon",
       "convertible", "cabrio", "eos", "beetle", "picasso", "rs q", "abarth")

# Per-model generation-hinted base query (key = "<make> <model>").
Q = {
    "Citroen C1": "Citroen C1 mk2", "Citroen C3": "Citroen C3 hatchback 2014",
    "Renault Clio": "Renault Clio IV", "Renault Megane": "Renault Megane III hatchback",
    "Renault Scenic": "Renault Scenic III",
    "Skoda Fabia": "Skoda Fabia III", "Skoda Octavia": "Skoda Octavia III liftback",
    "Mazda 2": "Mazda Demio DJ", "Mazda 3": "Mazda 3 BM hatchback",
    "Peugeot 208": "Peugeot 208 5 door", "Peugeot 308": "Peugeot 308 T9",
    "Audi A1": "Audi A1 8X", "Audi A3": "Audi A3 Sportback 8V",
    "Audi A4": "Audi A4 B9 sedan", "Audi Q3": "Audi Q3 8U", "Audi TT": "Audi TT 8S",
    "Hyundai i10": "Hyundai i10 second generation", "Hyundai i20": "Hyundai i20 GB",
    "Volkswagen Polo": "Volkswagen Polo Mk5", "Volkswagen Golf": "Volkswagen Golf Mk7 5-door",
    "Volkswagen Up": "Volkswagen Up city car", "Seat Leon": "Seat Leon Mk3 hatchback",
    "Suzuki Swift": "Suzuki Swift 2013", "Kia Picanto": "Kia Picanto 2013",
    "Kia Ceed": "Kia Ceed JD", "Volvo S60": "Volvo S60 sedan", "Volvo V40": "Volvo V40",
}


def best(q, model_tok):
    u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": q, "gsrnamespace": "6", "gsrlimit": "18",
        "prop": "imageinfo", "iiprop": "url|mime|size", "iiurlwidth": "1280"})
    try:
        d = json.loads(subprocess.run(["curl", "-sS", "--max-time", "30", "-A", UA, u],
                                      capture_output=True, text=True).stdout or "{}")
    except Exception:
        return None
    cands = []
    for p in ((d.get("query") or {}).get("pages") or {}).values():
        ii = (p.get("imageinfo") or [{}])[0]
        t = (p.get("title") or "").lower()
        if ii.get("mime") not in ("image/jpeg", "image/png"): continue
        if any(b in t for b in BAD): continue
        if (ii.get("width") or 0) < 1100 or not ii.get("thumburl"): continue
        score = (1 if model_tok in t else 0, 1 if "front" in t else 0, ii["width"])
        cands.append((score, ii["thumburl"]))
    cands.sort(reverse=True)
    return cands[0][1] if cands else None


def main():
    rows = build_catalog()
    todo = [v for v in rows if not PHOTOS.get(v["slug"])]
    log = open("/tmp/bulk2.log", "w")
    def out(s): log.write(s + "\n"); log.flush(); print(s)
    out(f"== round 2: {len(todo)} vehicles ==")
    for v in todo:
        key = f'{v["make"]} {v["model"]}'
        q = Q.get(key, key) + f' {v["year"]}'
        tok = v["model"].lower().split()[0]
        url = best(q, tok)
        if not url:
            out("NONE  " + v["slug"]); time.sleep(3); continue
        res, err = fetch("_c2-" + v["slug"], url)
        out(("OK    " if res else "SKIP  ") + v["slug"])
        time.sleep(6)
    out("== done ==")


if __name__ == "__main__":
    main()
