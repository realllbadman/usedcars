#!/usr/bin/env python3
"""
Bulk-source candidate photos from Wikimedia Commons for every vehicle that
doesn't yet have one. Saves to static/images/photos/_cand-<slug>-1.jpg (staging)
so nothing goes live until it's been eyeballed and promoted. Logs to /tmp/bulk.log.
Run:  python3 tools/bulk_fetch.py
"""
import json, subprocess, urllib.parse, time, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_photo import fetch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from backend.seed_data import build_catalog, PHOTOS

UA = "Mozilla/5.0 (X11; Linux x86_64) Chrome/124.0 Safari/537.36"
BAD = ("interior", "engine", "dashboard", "rear", "badge", "wheel", "boot", "spy",
       "prototype", "concept", "cutaway", "gauge", "wrc", "rally", "race", "racing",
       "motorsport", "livery", "police", "taxi", "ambulance", "cross", "fire",
       "drift", "tuning", "modified", "camou", "wrap", "snow", "crash", "seat (",
       "review", "detail", "logo", "emblem")


def best(q, model):
    u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": q, "gsrnamespace": "6", "gsrlimit": "15",
        "prop": "imageinfo", "iiprop": "url|mime|size", "iiurlwidth": "1280"})
    try:
        d = json.loads(subprocess.run(["curl", "-sS", "--max-time", "30", "-A", UA, u],
                                      capture_output=True, text=True).stdout or "{}")
    except Exception:
        return None
    cands = []
    mk = model.lower().split()[0]
    for p in ((d.get("query") or {}).get("pages") or {}).values():
        ii = (p.get("imageinfo") or [{}])[0]
        t = (p.get("title") or "").lower()
        if ii.get("mime") not in ("image/jpeg", "image/png"): continue
        if any(b in t for b in BAD): continue
        if (ii.get("width") or 0) < 1100: continue
        if not ii.get("thumburl"): continue
        score = (ii["width"], 1 if mk in t else 0)
        cands.append((score, ii["thumburl"]))
    cands.sort(reverse=True)
    return cands[0][1] if cands else None


def main():
    rows = build_catalog()
    todo = [v for v in rows if not PHOTOS.get(v["slug"])]
    log = open("/tmp/bulk.log", "w")
    def out(s):
        log.write(s + "\n"); log.flush(); print(s)
    out(f"== {len(todo)} vehicles to source ==")
    for v in todo:
        slug = v["slug"]
        q = f'{v["make"]} {v["model"]} {v["year"]}'
        url = best(q, v["make"] + " " + v["model"])
        if not url:
            out(f"NONE  {slug}"); time.sleep(3); continue
        res, err = fetch("_cand-" + slug, url)
        out(("OK    " if res else "SKIP  ") + slug + ("" if res else "  :: " + err))
        time.sleep(6)
    out("== done ==")


if __name__ == "__main__":
    main()
