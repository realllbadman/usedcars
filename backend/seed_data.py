"""
seed_data.py — the single source of truth for the vehicle catalog.

Edit MODELS / VARIANTS below, restart the app, and `sync_vehicles(db)`
(called from the FastAPI lifespan) will upsert the catalog into the DB:
new slugs are inserted, existing slugs are updated in place, and slugs that
no longer appear in the catalog are removed.

Scope (UK market):
  • Makes: Citroen, Renault, Skoda, Mazda, Peugeot, Audi, Hyundai,
           Volkswagen, Seat, Suzuki, Kia, Volvo
  • Years: 2012 – 2018 (within each make's stated range)
  • Prices: from £1,000 upward, none exceeding £15,000
"""
import hashlib
import re

from .models import Vehicle

# ─────────────────────────────────────────────────────────────
#  Image resolution
# ─────────────────────────────────────────────────────────────
# Exterior color name -> palette key (matches generated SVG filenames).
_COLOR_KEYS = {
    "Pearl White": "white", "Glacier White": "white", "Polar White": "white",
    "Brilliant Silver": "silver", "Aluminium Silver": "silver", "Moondust Silver": "silver",
    "Midnight Black": "black", "Perla Nera Black": "black", "Pearl Black": "black",
    "Magnetic Gray": "gray", "Platinum Gray": "gray", "Storm Grey": "gray",
    "Kinetic Blue": "blue", "Vertigo Blue": "blue", "Deep Blue Pearl": "blue",
    "Race Red": "red", "Ultimate Red": "red", "Flame Red": "red",
}


def _color_key(name: str) -> str:
    return _COLOR_KEYS.get(name, "silver")


def _img(body_type: str, exterior_color: str) -> list:
    """Resolve a vehicle to a gallery of image paths (first = main shot)."""
    body = body_type.strip().lower()
    color = _color_key(exterior_color)
    return [
        f"/static/images/car-{body}-{color}.svg",
        "/static/images/interior.svg",
        "/static/images/dashboard.svg",
        "/static/images/wheel.svg",
    ]


# ─────────────────────────────────────────────────────────────
#  Real photos (per vehicle)
# ─────────────────────────────────────────────────────────────
# Map a vehicle slug -> list of LOCAL filenames living in static/images/photos/.
# Download + optimize them first with:  python3 tools/fetch_photo.py <slug> <url>
# Leave a vehicle out (or give it []) and it falls back to the body-style
# silhouette, so the card still renders while you source a real photo.
#   e.g.  "2017-volkswagen-golf-gt-midnight-black": ["2017-volkswagen-golf-gt-midnight-black-1.jpg"],
PHOTO_DIR = "/static/images/photos"
PHOTOS = {
    "2015-volkswagen-golf-match-platinum-gray": ["2015-volkswagen-golf-match-platinum-gray-1.jpg"],
    "2016-citroen-c1-flair-kinetic-blue": ["2016-citroen-c1-flair-kinetic-blue-1.jpg"],
    "2014-mazda-2-se-l-brilliant-silver": ["2014-mazda-2-se-l-brilliant-silver-1.jpg"],
    "2014-renault-megane-dynamique-midnight-black": ["2014-renault-megane-dynamique-midnight-black-1.jpg"],
    "2017-skoda-fabia-monte-carlo-flame-red": ["2017-skoda-fabia-monte-carlo-flame-red-1.jpg"],
    "2015-skoda-octavia-se-brilliant-silver": ["2015-skoda-octavia-se-brilliant-silver-1.jpg"],
    "2018-skoda-octavia-se-l-glacier-white": ["2018-skoda-octavia-se-l-glacier-white-1.jpg"],
    "2017-mazda-2-sport-nav-brilliant-silver": ["2017-mazda-2-sport-nav-brilliant-silver-1.jpg"],
    "2015-peugeot-308-active-glacier-white": ["2015-peugeot-308-active-glacier-white-1.jpg"],
    "2015-volkswagen-up-high-up-flame-red": ["2015-volkswagen-up-high-up-flame-red-1.jpg"],
    "2016-seat-leon-se-dynamic-glacier-white": ["2016-seat-leon-se-dynamic-glacier-white-1.jpg"],
    "2015-kia-ceed-2-brilliant-silver": ["2015-kia-ceed-2-brilliant-silver-1.jpg"],
    "2016-volvo-v40-r-design-midnight-black": ["2016-volvo-v40-r-design-midnight-black-1.jpg"],
    "2015-citroen-c3-feel-glacier-white":              ["2015-citroen-c3-feel-glacier-white-1.jpg"],
    "2015-hyundai-i10-se-flame-red":                   ["2015-hyundai-i10-se-flame-red-1.jpg"],
    "2017-peugeot-208-allure-brilliant-silver":        ["2017-peugeot-208-allure-brilliant-silver-1.jpg"],
    # Sourced from Wikimedia Commons (CC BY-SA 4.0). Each was opened and checked by
    # eye for correct make/model/generation/body; the listing colour was set to match
    # the photo. Keep attribution if you publish these (or swap for your own VIN shots).
    "2016-kia-sportage-2-crdi-platinum-gray":          ["2016-kia-sportage-2-crdi-platinum-gray-1.jpg"],
    "2016-audi-a1-s-line-ultimate-red":                ["2016-audi-a1-s-line-ultimate-red-1.jpg"],
    "2018-skoda-karoq-se-technology-aluminium-silver": ["2018-skoda-karoq-se-technology-aluminium-silver-1.jpg"],
    "2018-seat-arona-fr-flame-red":                    ["2018-seat-arona-fr-flame-red-1.jpg"],
    "2017-seat-ibiza-fr-vertigo-blue":                 ["2017-seat-ibiza-fr-vertigo-blue-1.jpg"],
    "2017-suzuki-swift-sz-t-flame-red":                ["2017-suzuki-swift-sz-t-flame-red-1.jpg"],
    "2016-suzuki-vitara-sz-t-platinum-gray":           ["2016-suzuki-vitara-sz-t-platinum-gray-1.jpg"],
    "2018-citroen-c3-aircross-flair-kinetic-blue":     ["2018-citroen-c3-aircross-flair-kinetic-blue-1.jpg"],
    "2018-renault-captur-gt-line-flame-red":           ["2018-renault-captur-gt-line-flame-red-1.jpg"],
    "2016-mazda-cx-5-sport-nav-storm-grey":            ["2016-mazda-cx-5-sport-nav-storm-grey-1.jpg"],
    "2017-volvo-xc60-r-design-glacier-white":          ["2017-volvo-xc60-r-design-glacier-white-1.jpg"],
    "2016-volkswagen-tiguan-se-nav-glacier-white":     ["2016-volkswagen-tiguan-se-nav-glacier-white-1.jpg"],
    "2016-peugeot-2008-allure-platinum-gray":          ["2016-peugeot-2008-allure-platinum-gray-1.jpg"],
    "2012-renault-clio-dynamique-flame-red": ["2012-renault-clio-dynamique-flame-red-1.jpg"],
    "2013-volvo-v40-se-glacier-white": ["2013-volvo-v40-se-glacier-white-1.jpg"],
    "2014-citroen-c1-feel-kinetic-blue": ["2014-citroen-c1-feel-kinetic-blue-1.jpg"],
    "2014-skoda-fabia-se-kinetic-blue": ["2014-skoda-fabia-se-kinetic-blue-1.jpg"],
    "2015-renault-captur-dynamique-midnight-black": ["2015-renault-captur-dynamique-midnight-black-1.jpg"],
    "2015-seat-ibiza-se-storm-grey": ["2015-seat-ibiza-se-storm-grey-1.jpg"],
    "2016-citroen-berlingo-feel-kinetic-blue": ["2016-citroen-berlingo-feel-kinetic-blue-1.jpg"],
    "2016-kia-rio-2-flame-red": ["2016-kia-rio-2-flame-red-1.jpg"],
    "2017-hyundai-i10-premium-flame-red": ["2017-hyundai-i10-premium-flame-red-1.jpg"],
    "2017-hyundai-tucson-se-nav-platinum-gray": ["2017-hyundai-tucson-se-nav-platinum-gray-1.jpg"],
    "2017-kia-picanto-3-glacier-white": ["2017-kia-picanto-3-glacier-white-1.jpg"],
    "2017-mazda-mx-5-sport-nav-ultimate-red": ["2017-mazda-mx-5-sport-nav-ultimate-red-1.jpg"],
    "2017-volkswagen-polo-se-storm-grey": ["2017-volkswagen-polo-se-storm-grey-1.jpg"],
    "2018-citroen-c3-flair-kinetic-blue": ["2018-citroen-c3-flair-kinetic-blue-1.jpg"],
    "2018-suzuki-ignis-sz-t-polar-white": ["2018-suzuki-ignis-sz-t-polar-white-1.jpg"],
    "2014-audi-a1-sport-glacier-white": ["2014-audi-a1-sport-glacier-white-1.jpg"],
    "2014-kia-picanto-2-brilliant-silver": ["2014-kia-picanto-2-brilliant-silver-1.jpg"],
    "2014-peugeot-208-active-pearl-white": ["2014-peugeot-208-active-pearl-white-1.jpg"],
    "2014-volkswagen-polo-se-flame-red": ["2014-volkswagen-polo-se-flame-red-1.jpg"],
    "2014-volvo-s60-se-lux-storm-grey": ["2014-volvo-s60-se-lux-storm-grey-1.jpg"],
    "2014-volvo-xc60-se-lux-glacier-white": ["2014-volvo-xc60-se-lux-glacier-white-1.jpg"],
    "2015-audi-a3-se-technik-storm-grey": ["2015-audi-a3-se-technik-storm-grey-1.jpg"],
    "2015-audi-tt-tfsi-sport-kinetic-blue": ["2015-audi-tt-tfsi-sport-kinetic-blue-1.jpg"],
    "2015-mazda-3-se-l-nav-storm-grey": ["2015-mazda-3-se-l-nav-storm-grey-1.jpg"],
    "2015-renault-scenic-dynamique-aluminium-silver": ["2015-renault-scenic-dynamique-aluminium-silver-1.jpg"],
    "2016-audi-a4-s-line-flame-red": ["2016-audi-a4-s-line-flame-red-1.jpg"],
    "2016-audi-q3-s-line-glacier-white": ["2016-audi-q3-s-line-glacier-white-1.jpg"],
    "2016-hyundai-i20-se-glacier-white": ["2016-hyundai-i20-se-glacier-white-1.jpg"],
    "2016-renault-clio-dynamique-s-flame-red": ["2016-renault-clio-dynamique-s-flame-red-1.jpg"],
    "2017-audi-a3-s-line-flame-red": ["2017-audi-a3-s-line-flame-red-1.jpg"],
    "2017-mazda-3-sport-black-storm-grey": ["2017-mazda-3-sport-black-storm-grey-1.jpg"],
    "2017-volkswagen-golf-gt-turmeric-yellow": ["2017-volkswagen-golf-gt-turmeric-yellow-1.jpg"],
}


def _images_for(slug: str, body_type: str, exterior_color: str) -> list:
    """Real photos for this slug if we have them, else the silhouette fallback."""
    files = PHOTOS.get(slug)
    if files:
        return [f"{PHOTO_DIR}/{f}" for f in files]
    return _img(body_type, exterior_color)


# ─────────────────────────────────────────────────────────────
#  Catalog definition (UK lineup)
# ─────────────────────────────────────────────────────────────
# Per-model base spec. Variants below override year/trim/price/etc.
MODELS = {
    # ── Citroen ──
    "Citroen C1":          dict(make="Citroen", model="C1",          body_type="Hatchback", doors=5, engine="1.0L PureTech",    fuel_type="Petrol", drivetrain="FWD", transmission="Manual"),
    "Citroen C3":          dict(make="Citroen", model="C3",          body_type="Hatchback", doors=5, engine="1.2L PureTech",    fuel_type="Petrol", drivetrain="FWD", transmission="Manual"),
    "Citroen C3 Aircross": dict(make="Citroen", model="C3 Aircross", body_type="SUV",       doors=5, engine="1.2L PureTech",    fuel_type="Petrol", drivetrain="FWD", transmission="Manual"),
    "Citroen Berlingo":    dict(make="Citroen", model="Berlingo",    body_type="Van",       doors=5, engine="1.6L BlueHDi",     fuel_type="Diesel", drivetrain="FWD", transmission="Manual"),
    # ── Renault ──
    "Renault Clio":        dict(make="Renault", model="Clio",        body_type="Hatchback", doors=5, engine="0.9L TCe",         fuel_type="Petrol", drivetrain="FWD", transmission="Manual"),
    "Renault Captur":      dict(make="Renault", model="Captur",      body_type="SUV",       doors=5, engine="0.9L TCe",         fuel_type="Petrol", drivetrain="FWD", transmission="Manual"),
    "Renault Megane":      dict(make="Renault", model="Megane",      body_type="Hatchback", doors=5, engine="1.5L dCi",         fuel_type="Diesel", drivetrain="FWD", transmission="Manual"),
    "Renault Scenic":      dict(make="Renault", model="Scenic",      body_type="Van",       doors=5, engine="1.5L dCi",         fuel_type="Diesel", drivetrain="FWD", transmission="Manual"),
    # ── Skoda ──
    "Skoda Fabia":         dict(make="Skoda", model="Fabia",         body_type="Hatchback", doors=5, engine="1.0L TSI",         fuel_type="Petrol", drivetrain="FWD", transmission="Manual"),
    "Skoda Octavia":       dict(make="Skoda", model="Octavia",       body_type="Sedan",     doors=5, engine="1.6L TDI",         fuel_type="Diesel", drivetrain="FWD", transmission="Manual"),
    "Skoda Karoq":         dict(make="Skoda", model="Karoq",         body_type="SUV",       doors=5, engine="1.5L TSI",         fuel_type="Petrol", drivetrain="FWD", transmission="Automatic"),
    # ── Mazda ──
    "Mazda 2":             dict(make="Mazda", model="2",             body_type="Hatchback", doors=5, engine="1.5L SkyActiv-G",  fuel_type="Petrol", drivetrain="FWD", transmission="Manual"),
    "Mazda 3":             dict(make="Mazda", model="3",             body_type="Hatchback", doors=5, engine="2.0L SkyActiv-G",  fuel_type="Petrol", drivetrain="FWD", transmission="Manual"),
    "Mazda CX-5":          dict(make="Mazda", model="CX-5",          body_type="SUV",       doors=5, engine="2.2L SkyActiv-D",  fuel_type="Diesel", drivetrain="AWD", transmission="Automatic"),
    "Mazda MX-5":          dict(make="Mazda", model="MX-5",          body_type="Coupe",     doors=2, engine="2.0L SkyActiv-G",  fuel_type="Petrol", drivetrain="RWD", transmission="Manual"),
    # ── Peugeot ──
    "Peugeot 208":         dict(make="Peugeot", model="208",         body_type="Hatchback", doors=5, engine="1.2L PureTech",    fuel_type="Petrol", drivetrain="FWD", transmission="Manual"),
    "Peugeot 2008":        dict(make="Peugeot", model="2008",        body_type="SUV",       doors=5, engine="1.2L PureTech",    fuel_type="Petrol", drivetrain="FWD", transmission="Manual"),
    "Peugeot 308":         dict(make="Peugeot", model="308",         body_type="Hatchback", doors=5, engine="1.6L BlueHDi",     fuel_type="Diesel", drivetrain="FWD", transmission="Manual"),
    # ── Audi ──
    "Audi A1":             dict(make="Audi", model="A1",             body_type="Hatchback", doors=3, engine="1.4L TFSI",        fuel_type="Petrol", drivetrain="FWD", transmission="Manual"),
    "Audi A3":             dict(make="Audi", model="A3",             body_type="Hatchback", doors=5, engine="1.6L TDI",         fuel_type="Diesel", drivetrain="FWD", transmission="Manual"),
    "Audi A4":             dict(make="Audi", model="A4",             body_type="Sedan",     doors=4, engine="2.0L TDI",         fuel_type="Diesel", drivetrain="FWD", transmission="Automatic"),
    "Audi Q3":             dict(make="Audi", model="Q3",             body_type="SUV",       doors=5, engine="2.0L TDI quattro", fuel_type="Diesel", drivetrain="AWD", transmission="Automatic"),
    "Audi TT":             dict(make="Audi", model="TT",             body_type="Coupe",     doors=2, engine="2.0L TFSI",        fuel_type="Petrol", drivetrain="FWD", transmission="Automatic"),
    # ── Hyundai ──
    "Hyundai i10":         dict(make="Hyundai", model="i10",         body_type="Hatchback", doors=5, engine="1.0L",             fuel_type="Petrol", drivetrain="FWD", transmission="Manual"),
    "Hyundai i20":         dict(make="Hyundai", model="i20",         body_type="Hatchback", doors=5, engine="1.2L",             fuel_type="Petrol", drivetrain="FWD", transmission="Manual"),
    "Hyundai Tucson":      dict(make="Hyundai", model="Tucson",      body_type="SUV",       doors=5, engine="1.7L CRDi",        fuel_type="Diesel", drivetrain="FWD", transmission="Manual"),
    # ── Volkswagen ──
    "Volkswagen Polo":     dict(make="Volkswagen", model="Polo",     body_type="Hatchback", doors=5, engine="1.0L TSI",         fuel_type="Petrol", drivetrain="FWD", transmission="Manual"),
    "Volkswagen Golf":     dict(make="Volkswagen", model="Golf",     body_type="Hatchback", doors=5, engine="1.6L TDI",         fuel_type="Diesel", drivetrain="FWD", transmission="Manual"),
    "Volkswagen Tiguan":   dict(make="Volkswagen", model="Tiguan",   body_type="SUV",       doors=5, engine="2.0L TDI",         fuel_type="Diesel", drivetrain="AWD", transmission="Automatic"),
    "Volkswagen Up":       dict(make="Volkswagen", model="Up",       body_type="Hatchback", doors=3, engine="1.0L",             fuel_type="Petrol", drivetrain="FWD", transmission="Manual"),
    # ── SEAT ──
    "Seat Ibiza":          dict(make="Seat", model="Ibiza",          body_type="Hatchback", doors=5, engine="1.0L TSI",         fuel_type="Petrol", drivetrain="FWD", transmission="Manual"),
    "Seat Leon":           dict(make="Seat", model="Leon",           body_type="Hatchback", doors=5, engine="1.6L TDI",         fuel_type="Diesel", drivetrain="FWD", transmission="Manual"),
    "Seat Arona":          dict(make="Seat", model="Arona",          body_type="SUV",       doors=5, engine="1.0L TSI",         fuel_type="Petrol", drivetrain="FWD", transmission="Manual"),
    # ── Suzuki ──
    "Suzuki Swift":        dict(make="Suzuki", model="Swift",        body_type="Hatchback", doors=5, engine="1.2L Dualjet",     fuel_type="Petrol", drivetrain="FWD", transmission="Manual"),
    "Suzuki Vitara":       dict(make="Suzuki", model="Vitara",       body_type="SUV",       doors=5, engine="1.6L",             fuel_type="Petrol", drivetrain="FWD", transmission="Manual"),
    "Suzuki Ignis":        dict(make="Suzuki", model="Ignis",        body_type="SUV",       doors=5, engine="1.2L Dualjet",     fuel_type="Petrol", drivetrain="FWD", transmission="Manual"),
    # ── Kia ──
    "Kia Picanto":         dict(make="Kia", model="Picanto",         body_type="Hatchback", doors=5, engine="1.0L",             fuel_type="Petrol", drivetrain="FWD", transmission="Manual"),
    "Kia Rio":             dict(make="Kia", model="Rio",             body_type="Hatchback", doors=5, engine="1.2L",             fuel_type="Petrol", drivetrain="FWD", transmission="Manual"),
    "Kia Sportage":        dict(make="Kia", model="Sportage",        body_type="SUV",       doors=5, engine="1.7L CRDi",        fuel_type="Diesel", drivetrain="FWD", transmission="Manual"),
    "Kia Ceed":            dict(make="Kia", model="Ceed",            body_type="Hatchback", doors=5, engine="1.6L CRDi",        fuel_type="Diesel", drivetrain="FWD", transmission="Manual"),
    # ── Volvo ──
    "Volvo V40":           dict(make="Volvo", model="V40",           body_type="Hatchback", doors=5, engine="2.0L D2",          fuel_type="Diesel", drivetrain="FWD", transmission="Manual"),
    "Volvo S60":           dict(make="Volvo", model="S60",           body_type="Sedan",     doors=4, engine="2.0L D4",          fuel_type="Diesel", drivetrain="FWD", transmission="Automatic"),
    "Volvo XC60":          dict(make="Volvo", model="XC60",          body_type="SUV",       doors=5, engine="2.0L D4",          fuel_type="Diesel", drivetrain="AWD", transmission="Automatic"),
}

# Variants: (year, trim, price, mileage, ext_color, int_color, badge, condition)
VARIANTS = {
    # ── Citroen (2014–2018, from £1,500) ──
    "Citroen C1": [
        (2014, "Feel",  2495, 72340, "Kinetic Blue",      "Black",    "Reduced",     "Used"),
        (2016, "Flair", 3995, 48210, "Kinetic Blue",         "Black",    "Low Miles",   "Used"),
    ],
    "Citroen C3": [
        (2015, "Feel",  4495, 66120, "Glacier White",     "Grey",     "",            "Used"),
        (2018, "Flair", 6995, 38940, "Kinetic Blue",    "Charcoal", "Low Miles",   "Certified"),
    ],
    "Citroen C3 Aircross": [
        (2018, "Flair", 8995, 42110, "Kinetic Blue", "Charcoal", "HPI Clear",   "Certified"),
    ],
    "Citroen Berlingo": [
        (2016, "Feel",  6495, 71230, "Kinetic Blue", "Grey",     "",            "Used"),
    ],
    # ── Renault (2012–2018, from £1,000) ──
    "Renault Clio": [
        (2012, "Dynamique",   1995, 98230, "Flame Red", "Charcoal", "Reduced",     "Used"),
        (2016, "Dynamique S", 5495, 52310, "Flame Red",        "Charcoal", "",            "Used"),
    ],
    "Renault Captur": [
        (2015, "Dynamique", 6495, 61240, "Midnight Black",   "Grey",     "",            "Used"),
        (2018, "GT Line",   9495, 39820, "Flame Red", "Charcoal", "Low Miles",   "Certified"),
    ],
    "Renault Megane": [
        (2014, "Dynamique", 3995, 78920, "Midnight Black",  "Charcoal", "",            "Used"),
    ],
    "Renault Scenic": [
        (2015, "Dynamique", 5995, 69210, "Aluminium Silver", "Grey",   "",            "Used"),
    ],
    # ── Skoda (2014–2018, from £1,500) ──
    "Skoda Fabia": [
        (2014, "SE",          3495, 71450, "Kinetic Blue",  "Charcoal", "",            "Used"),
        (2017, "Monte Carlo", 6495, 41230, "Flame Red",      "Black",    "Low Miles",   "Certified"),
    ],
    "Skoda Octavia": [
        (2015, "SE",   6495, 74320, "Brilliant Silver", "Charcoal", "",            "Used"),
        (2018, "SE L", 9995, 46210, "Glacier White",    "Beige",    "HPI Clear",   "Certified"),
    ],
    "Skoda Karoq": [
        (2018, "SE Technology", 12995, 38940, "Aluminium Silver", "Charcoal", "New Arrival", "Certified"),
    ],
    # ── Mazda (2013–2017, from £2,000) ──
    "Mazda 2": [
        (2014, "SE-L",      3995, 68210, "Brilliant Silver",     "Black",    "",            "Used"),
        (2017, "Sport Nav", 6495, 42310, "Brilliant Silver", "Black",    "Low Miles",   "Certified"),
    ],
    "Mazda 3": [
        (2015, "SE-L Nav",    5995, 61240, "Storm Grey", "Black",    "",            "Used"),
        (2017, "Sport Black", 8995, 44820, "Storm Grey",  "Black",    "HPI Clear",   "Certified"),
    ],
    "Mazda CX-5": [
        (2016, "Sport Nav", 9995, 57210, "Storm Grey", "Black",    "",            "Used"),
    ],
    "Mazda MX-5": [
        (2017, "Sport Nav", 12995, 34210, "Ultimate Red",    "Black",    "Low Miles",   "Certified"),
    ],
    # ── Peugeot (2014–2017, from £1,000) ──
    "Peugeot 208": [
        (2014, "Active", 3495, 72340, "Pearl White",   "Grey",     "Reduced",     "Used"),
        (2017, "Allure", 6495, 45210, "Brilliant Silver",  "Grey",     "Low Miles",   "Certified"),
    ],
    "Peugeot 2008": [
        (2016, "Allure", 6995, 52310, "Platinum Gray", "Grey",  "",            "Used"),
    ],
    "Peugeot 308": [
        (2015, "Active", 4995, 68920, "Glacier White",  "Grey",    "",            "Used"),
    ],
    # ── Audi (2014–2016, from £2,500) ──
    "Audi A1": [
        (2014, "Sport",  5995, 66210, "Glacier White", "Black",    "",            "Used"),
        (2016, "S line", 8495, 48310, "Ultimate Red",   "Black",    "Low Miles",   "Certified"),
    ],
    "Audi A3": [
        (2015, "SE Technik", 8995,  61240, "Storm Grey", "Black", "",          "Used"),
        (2017, "S line",     12495, 43820, "Flame Red",     "Black", "HPI Clear", "Certified"),
    ],
    "Audi A4": [
        (2016, "S line", 11995, 57210, "Flame Red", "Black",    "",            "Certified"),
    ],
    "Audi Q3": [
        (2016, "S line", 12995, 54310, "Glacier White", "Black",   "Low Miles",   "Certified"),
    ],
    "Audi TT": [
        (2015, "TFSI Sport", 13995, 42110, "Kinetic Blue",   "Black",   "HPI Clear",   "Certified"),
    ],
    # ── Hyundai (2015–2017, from £1,500) ──
    "Hyundai i10": [
        (2015, "SE",      4495, 58210, "Flame Red",   "Grey",    "",            "Used"),
        (2017, "Premium", 5995, 38940, "Flame Red",    "Charcoal","Low Miles",   "Certified"),
    ],
    "Hyundai i20": [
        (2016, "SE", 5995, 49210, "Glacier White", "Charcoal",  "",            "Used"),
    ],
    "Hyundai Tucson": [
        (2017, "SE Nav", 11995, 46820, "Platinum Gray", "Black",    "Low Miles",   "Certified"),
    ],
    # ── Volkswagen (2014–2017, from £1,500) ──
    "Volkswagen Polo": [
        (2014, "SE", 4995, 67210, "Flame Red",   "Charcoal",  "",            "Used"),
        (2017, "SE", 7995, 41230, "Storm Grey",  "Charcoal",  "Low Miles",   "Certified"),
    ],
    "Volkswagen Golf": [
        (2015, "Match", 7495,  62340, "Platinum Gray",  "Charcoal", "",          "Used"),
        (2017, "GT",    10995, 44210, "Turmeric Yellow", "Charcoal", "HPI Clear", "Certified"),
    ],
    "Volkswagen Tiguan": [
        (2016, "SE Nav", 12995, 52310, "Glacier White", "Black", "",          "Certified"),
    ],
    "Volkswagen Up": [
        (2015, "High Up", 4495, 51230, "Flame Red",    "Black",    "New Arrival", "Used"),
    ],
    # ── SEAT (Ibiza 2015 upward) ──
    "Seat Ibiza": [
        (2015, "SE", 4995, 63210, "Storm Grey",     "Charcoal",  "Reduced",     "Used"),
        (2017, "FR", 6995, 42310, "Vertigo Blue",  "Black",     "Low Miles",   "Certified"),
    ],
    "Seat Leon": [
        (2016, "SE Dynamic", 8495, 54820, "Glacier White", "Charcoal", "",      "Used"),
    ],
    "Seat Arona": [
        (2018, "FR", 10995, 38940, "Flame Red", "Black",   "New Arrival", "Certified"),
    ],
    # ── Suzuki (2014–2018, from £1,500) ──
    "Suzuki Swift": [
        (2017, "SZ-T", 6495, 41230, "Flame Red",        "Black",  "Low Miles",   "Certified"),
    ],
    "Suzuki Vitara": [
        (2016, "SZ-T", 7995, 49210, "Platinum Gray",  "Black",     "",            "Used"),
    ],
    "Suzuki Ignis": [
        (2018, "SZ-T", 8495, 36820, "Polar White",   "Black",     "Low Miles",   "Certified"),
    ],
    # ── Kia (2014–2017, from £1,000) ──
    "Kia Picanto": [
        (2014, "2", 3995, 58210, "Brilliant Silver",        "Black",     "",            "Used"),
        (2017, "3", 5495, 39940, "Glacier White", "Charcoal",  "Low Miles",   "Certified"),
    ],
    "Kia Rio": [
        (2016, "2", 5995, 47210, "Flame Red",  "Charcoal",     "",            "Used"),
    ],
    "Kia Sportage": [
        (2016, "2 CRDi", 9995, 57310, "Platinum Gray", "Black",   "HPI Clear",   "Certified"),
    ],
    "Kia Ceed": [
        (2015, "2", 5495, 62340, "Brilliant Silver", "Charcoal",     "",            "Used"),
    ],
    # ── Volvo (2013–2017, from £900) ──
    "Volvo V40": [
        (2013, "SE",        4995, 82310, "Glacier White", "Charcoal", "Reduced",   "Used"),
        (2016, "R-Design",  7995, 49210, "Midnight Black",   "Charcoal", "Low Miles", "Certified"),
    ],
    "Volvo S60": [
        (2014, "SE Lux", 5995, 71240, "Storm Grey", "Beige",  "",            "Used"),
    ],
    "Volvo XC60": [
        (2014, "SE Lux",   8995,  68210, "Glacier White",  "Beige",   "",          "Used"),
        (2017, "R-Design", 13995, 44820, "Glacier White", "Charcoal","HPI Clear", "Certified"),
    ],
}

# Body-type feature blocks (merged with model-specific touches).
_BASE_FEATURES = {
    "Sedan": ["Bluetooth Hands-Free", "Reversing Camera", "Cruise Control", "Electric Windows",
              "Air Conditioning", "Keyless Entry", "DAB Radio", "Alloy Wheels"],
    "SUV": ["Elevated Driving Position", "Reversing Camera", "Roof Rails", "Bluetooth Hands-Free",
            "Cruise Control", "Climate Control", "Split-Folding Rear Seats", "Alloy Wheels"],
    "Truck": ["Tow Bar", "Load Liner", "Reversing Camera", "Bluetooth Hands-Free",
              "Cruise Control", "Electric Windows", "Alloy Wheels"],
    "Hatchback": ["Bluetooth Hands-Free", "Reversing Camera", "Touchscreen Infotainment",
                  "Cruise Control", "Air Conditioning", "Keyless Entry", "Split-Folding Rear Seats"],
    "Coupe": ["Sport-Tuned Suspension", "Bluetooth Hands-Free", "Reversing Camera",
              "Cruise Control", "Premium Audio", "Keyless Entry", "Alloy Wheels"],
    "Van": ["Sliding Side Doors", "Generous Boot Space", "Reversing Camera", "Bluetooth Hands-Free",
            "Cruise Control", "Rear Climate Control", "Electric Windows"],
}


def _slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")


def _make_vin(slug: str) -> str:
    """Deterministic 17-char pseudo-VIN derived from the slug (stable per car)."""
    alphabet = "ABCDEFGHJKLMNPRSTUVWXYZ0123456789"  # VIN excludes I, O, Q
    digest = hashlib.sha256(slug.encode()).hexdigest()
    out = []
    for i in range(17):
        out.append(alphabet[int(digest[i * 2: i * 2 + 2], 16) % len(alphabet)])
    return "".join(out)


def _normalize(base: dict, variant: tuple, index: int) -> dict:
    """Merge a model base + variant tuple into a complete Vehicle row dict."""
    year, trim, price, mileage, ext_color, int_color, badge, condition = variant
    make = base["make"]
    model = base["model"]
    body_type = base["body_type"]

    slug = _slugify(f"{year}-{make}-{model}-{trim}-{ext_color}")
    name = f"{year} {make} {model} {trim}".strip()

    features = list(_BASE_FEATURES.get(body_type, []))
    if condition == "Certified":
        features = ["Approved Used", "Multi-Point Inspection", "Warranty Eligible"] + features
    if mileage < 50000:
        features.append("Low Mileage")

    description = (
        f"This {condition.lower()} {year} {make} {model} {trim} pairs the dependable "
        f"{base['engine']} engine with a smooth {base['transmission'].lower()} gearbox and "
        f"{base['drivetrain']} drivetrain. Finished in {ext_color} over a {int_color} interior, "
        f"it shows {mileage:,} miles and carries an HPI-clear, full-service history. A practical, "
        f"budget-friendly {body_type.lower()} ready for finance, part-exchange, and UK-wide delivery."
    )

    return dict(
        slug=slug,
        make=make,
        model=model,
        year=year,
        trim=trim,
        body_type=body_type,
        price=float(price),
        mileage=int(mileage),
        transmission=base["transmission"],
        fuel_type=base["fuel_type"],
        drivetrain=base["drivetrain"],
        exterior_color=ext_color,
        interior_color=int_color,
        doors=base["doors"],
        engine=base["engine"],
        vin=_make_vin(slug),
        stock_number=f"UC{1000 + index}",
        condition=condition,
        description=description,
        features=features,
        images=_images_for(slug, body_type, ext_color),
        badge=badge,
        available=1,
    )


def build_catalog() -> list:
    """Produce the full normalized catalog (list of Vehicle row dicts)."""
    rows = []
    seen_slugs = set()
    index = 0
    for key, base in MODELS.items():
        for variant in VARIANTS.get(key, []):
            row = _normalize(base, variant, index)
            # Guarantee unique slugs even if two variants collide.
            slug = row["slug"]
            n = 2
            while slug in seen_slugs:
                slug = f"{row['slug']}-{n}"
                n += 1
            row["slug"] = slug
            seen_slugs.add(slug)
            rows.append(row)
            index += 1
    return rows


def sync_vehicles(db) -> int:
    """
    Upsert the catalog into the DB:
      • insert new slugs
      • update existing slugs in place
      • delete slugs no longer present in the catalog
    Returns the number of vehicles in the catalog after sync.
    """
    catalog = build_catalog()
    existing = {v.slug: v for v in db.query(Vehicle).all()}
    seen = set()

    for data in catalog:
        seen.add(data["slug"])
        v = existing.get(data["slug"])
        if v is None:
            db.add(Vehicle(**data))
        else:
            for field, value in data.items():
                setattr(v, field, value)

    for slug, v in existing.items():
        if slug not in seen:
            db.delete(v)

    db.commit()
    return len(catalog)
