"""
FastAPI application entry point.

load_dotenv() is called FIRST, before any backend module (which read env at
import time) is imported.
"""
import os
import re
from contextlib import asynccontextmanager
from datetime import datetime

from dotenv import load_dotenv

load_dotenv()  # must run before backend modules read environment variables

from fastapi import Depends, FastAPI, HTTPException, Query, Request  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.responses import FileResponse, RedirectResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402
from fastapi.templating import Jinja2Templates  # noqa: E402
from jinja2 import Environment, FileSystemLoader, select_autoescape  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from .database import Base, SessionLocal, engine, get_db  # noqa: E402
from .models import Vehicle  # noqa: E402
from .routes import admin, bookings, inquiries, orders  # noqa: E402
from .seed_data import sync_vehicles  # noqa: E402

# ─────────────────────────────────────────────────────────────
#  Paths & constants
# ─────────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
STATIC_DIR = os.path.join(BASE_DIR, "static")
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")

ASSET_VERSION = "23"  # bump to cache-bust CSS/JS

MAKES = ["Audi", "Volkswagen", "Volvo", "Mazda", "Kia", "Hyundai",
         "Skoda", "Seat", "Renault", "Peugeot", "Citroen", "Suzuki"]
BODY_TYPES = ["Hatchback", "SUV", "Sedan", "Coupe", "Van"]

# ─────────────────────────────────────────────────────────────
#  Business config (env-driven, exposed to every template)
# ─────────────────────────────────────────────────────────────
def _clean(value: str, fallback: str = "") -> str:
    """Treat unfilled <PLACEHOLDER> values as empty so templates can fall back."""
    value = (value or "").strip()
    if not value or (value.startswith("<") and value.endswith(">")):
        return fallback
    return value


BUSINESS = {
    "name": _clean(os.getenv("BUSINESS_NAME"), "Used Car Store"),
    "email": _clean(os.getenv("BUSINESS_EMAIL"), "sales@usedcarstore.co.uk"),
    "phone": _clean(os.getenv("OWNER_PHONE"), "0330 123 4567"),
    "address": _clean(os.getenv("BUSINESS_ADDRESS"), "47 Park Royal Road, London NW10 7LQ"),
}

# Owner contact: WhatsApp + Telegram. Build intl digit strings for wa.me / t.me.
def _intl_digits(value: str) -> str:
    d = re.sub(r"\D", "", value or "")
    return ("44" + d[1:]) if d.startswith("0") else d

BUSINESS["whatsapp"] = _intl_digits(BUSINESS["phone"])
BUSINESS["telegram_display"] = _clean(os.getenv("OWNER_TELEGRAM"), "")
BUSINESS["telegram"] = _intl_digits(BUSINESS["telegram_display"])


# ─────────────────────────────────────────────────────────────
#  Finance helper (exposed to templates)
# ─────────────────────────────────────────────────────────────
def est_monthly(price: float, down: float = 0.0, apr: float = 9.9, term: int = 60) -> float:
    """Standard amortization estimate for the 'as low as $X/mo' line."""
    principal = max(float(price) - float(down), 0.0)
    if principal <= 0:
        return 0.0
    r = (apr / 100.0) / 12.0
    if r == 0:
        return principal / term
    factor = (1 + r) ** term
    return principal * r * factor / (factor - 1)


# ─────────────────────────────────────────────────────────────
#  Jinja templates  (cache_size=0 + new TemplateResponse signature)
# ─────────────────────────────────────────────────────────────
jinja_env = Environment(
    loader=FileSystemLoader(TEMPLATES_DIR),
    autoescape=select_autoescape(["html", "xml"]),
    cache_size=0,
)
templates = Jinja2Templates(env=jinja_env)
templates.env.globals.update(
    BUSINESS=BUSINESS,
    MAKES=MAKES,
    BODY_TYPES=BODY_TYPES,
    asset_v=ASSET_VERSION,
    current_year=datetime.utcnow().year,
    est_monthly=est_monthly,
)


# ─────────────────────────────────────────────────────────────
#  Lifespan: create tables + idempotent migrations + seed sync
# ─────────────────────────────────────────────────────────────
def _run_migrations() -> None:
    """Lightweight idempotent ALTER TABLE migrations for later columns."""
    statements = [
        "ALTER TABLE vehicles ADD COLUMN badge VARCHAR DEFAULT ''",
        "ALTER TABLE vehicles ADD COLUMN condition VARCHAR DEFAULT 'Used'",
        "ALTER TABLE inquiries ADD COLUMN payment_method VARCHAR DEFAULT 'Cash'",
        "ALTER TABLE inquiries ADD COLUMN best_time VARCHAR DEFAULT ''",
        "ALTER TABLE bookings ADD COLUMN preferred_date VARCHAR DEFAULT ''",
    ]
    with engine.begin() as conn:
        for stmt in statements:
            try:
                conn.execute(text(stmt))
            except Exception:
                pass  # column already exists — safe to ignore


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    _run_migrations()
    db = SessionLocal()
    try:
        count = sync_vehicles(db)
        print(f"[startup] Catalog synced: {count} vehicles.")
    finally:
        db.close()
    yield


app = FastAPI(title=f"{BUSINESS['name']} — Inventory", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

app.include_router(orders.router)
app.include_router(inquiries.router)
app.include_router(bookings.router)
app.include_router(admin.router)


# ─────────────────────────────────────────────────────────────
#  Helpers
# ─────────────────────────────────────────────────────────────
def _interleave_by_make(vehicles: list) -> list:
    """Round-robin vehicles across makes so one make doesn't clump."""
    buckets = {m: [] for m in MAKES}
    extras = []
    for v in vehicles:
        if v.make in buckets:
            buckets[v.make].append(v)
        else:
            extras.append(v)
    result = []
    i = 0
    while True:
        added = False
        for m in MAKES:
            if i < len(buckets[m]):
                result.append(buckets[m][i])
                added = True
        if not added:
            break
        i += 1
    return result + extras


# ─────────────────────────────────────────────────────────────
#  Page routes
# ─────────────────────────────────────────────────────────────
@app.get("/")
def home(request: Request, db: Session = Depends(get_db)):
    available = db.query(Vehicle).filter(Vehicle.available == 1)
    total = available.count()

    make_counts = {m: available.filter(Vehicle.make == m).count() for m in MAKES}
    body_counts = {
        b: db.query(Vehicle).filter(Vehicle.available == 1, Vehicle.body_type == b).count()
        for b in BODY_TYPES
    }
    body_counts = {b: c for b, c in body_counts.items() if c > 0}

    # Pick one real photo per body type for the "Shop by Body Type" cards
    # (falls back to the silhouette if that body type has no photo yet).
    body_photo = {}
    for b in body_counts:
        for v in db.query(Vehicle).filter(Vehicle.available == 1, Vehicle.body_type == b).all():
            imgs = v.images or []
            if imgs and imgs[0].startswith("/static/images/photos/"):
                body_photo[b] = imgs[0]
                break
        body_photo.setdefault(b, f"/static/images/car-{b.lower()}-blue.svg")

    # Featured = a badge-forward mix, interleaved across makes.
    pool = db.query(Vehicle).filter(Vehicle.available == 1).all()
    badged = [v for v in pool if v.badge]
    rest = [v for v in pool if not v.badge]
    featured = _interleave_by_make(badged) + _interleave_by_make(rest)
    featured = featured[:8]

    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "total": total,
            "make_counts": make_counts,
            "body_counts": body_counts,
            "body_photo": body_photo,
            "featured": featured,
            "years": "2012–2018",
        },
    )


@app.get("/inventory")
def inventory(
    request: Request,
    make: list[str] = Query(default=[]),
    body: list[str] = Query(default=[]),
    q: str = "",
    min_price: float | None = None,
    max_price: float | None = None,
    max_mileage: int | None = None,
    year: int | None = None,
    sort: str = "",
    db: Session = Depends(get_db),
):
    makes = [m for m in make if m]
    bodies = [b for b in body if b]

    def base_q():
        """Available inventory with the non-facet filters (q/price/mileage/year) applied."""
        qry = db.query(Vehicle).filter(Vehicle.available == 1)
        if year:
            qry = qry.filter(Vehicle.year == year)
        if min_price is not None:
            qry = qry.filter(Vehicle.price >= min_price)
        if max_price is not None:
            qry = qry.filter(Vehicle.price <= max_price)
        if max_mileage is not None:
            qry = qry.filter(Vehicle.mileage <= max_mileage)
        if q:
            like = f"%{q.strip()}%"
            qry = qry.filter(
                (Vehicle.make.ilike(like))
                | (Vehicle.model.ilike(like))
                | (Vehicle.trim.ilike(like))
                | (Vehicle.body_type.ilike(like))
            )
        return qry

    query = base_q()
    if makes:
        query = query.filter(Vehicle.make.in_(makes))
    if bodies:
        query = query.filter(Vehicle.body_type.in_(bodies))

    # Facet counts (how many vehicles each option would yield in the current context).
    def make_count(m):
        qc = base_q().filter(Vehicle.make == m)
        if bodies:
            qc = qc.filter(Vehicle.body_type.in_(bodies))
        return qc.count()

    def body_count(b):
        qc = base_q().filter(Vehicle.body_type == b)
        if makes:
            qc = qc.filter(Vehicle.make.in_(makes))
        return qc.count()

    make_facets = {m: make_count(m) for m in MAKES}
    body_facets = {b: body_count(b) for b in BODY_TYPES}

    sort_map = {
        "price_asc": Vehicle.price.asc(),
        "price_desc": Vehicle.price.desc(),
        "mileage": Vehicle.mileage.asc(),
        "year": Vehicle.year.desc(),
    }
    filters_active = any([makes, bodies, q, year, min_price is not None,
                          max_price is not None, max_mileage is not None, sort])

    if sort in sort_map:
        vehicles = query.order_by(sort_map[sort]).all()
    elif filters_active:
        vehicles = query.order_by(Vehicle.price.asc()).all()
    else:
        # Unfiltered default view: interleave makes so the grid feels mixed.
        vehicles = _interleave_by_make(query.all())

    return templates.TemplateResponse(
        request,
        "inventory.html",
        {
            "vehicles": vehicles,
            "count": len(vehicles),
            "make_facets": make_facets,
            "body_facets": body_facets,
            "f": {
                "make": makes, "body": bodies, "q": q,
                "min_price": min_price, "max_price": max_price,
                "max_mileage": max_mileage, "year": year, "sort": sort,
            },
        },
    )


@app.get("/vehicles/{slug}")
def vehicle_detail(request: Request, slug: str, db: Session = Depends(get_db)):
    vehicle = db.query(Vehicle).filter(Vehicle.slug == slug).first()
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    related = (
        db.query(Vehicle)
        .filter(
            Vehicle.id != vehicle.id,
            Vehicle.available == 1,
            (Vehicle.make == vehicle.make) | (Vehicle.body_type == vehicle.body_type),
        )
        .limit(4)
        .all()
    )
    return templates.TemplateResponse(
        request,
        "vehicle_detail.html",
        {"v": vehicle, "related": related, "monthly": est_monthly(vehicle.price)},
    )


@app.get("/order")
def order(request: Request, slug: str = "", db: Session = Depends(get_db)):
    vehicle = None
    if slug:
        vehicle = db.query(Vehicle).filter(Vehicle.slug == slug).first()
    # Default reservation deposit: $500, but never more than the vehicle price.
    default_deposit = int(min(500, vehicle.price)) if vehicle else 500
    return templates.TemplateResponse(
        request,
        "order.html",
        {
            "v": vehicle,
            "monthly": est_monthly(vehicle.price) if vehicle else 0,
            "default_deposit": default_deposit,
        },
    )


@app.get("/reserve")
def reserve_redirect(slug: str = ""):
    """Legacy path — the reserve flow is now the richer order flow."""
    target = f"/order?slug={slug}" if slug else "/order"
    return RedirectResponse(url=target)


@app.get("/financing")
def financing(request: Request, db: Session = Depends(get_db)):
    vehicles = db.query(Vehicle).filter(Vehicle.available == 1).order_by(Vehicle.price.asc()).all()
    return templates.TemplateResponse(request, "financing.html", {"vehicles": vehicles})


@app.get("/contact")
def contact(request: Request):
    return templates.TemplateResponse(request, "contact.html", {})


@app.get("/about")
def about():
    return FileResponse(os.path.join(FRONTEND_DIR, "about.html"))


@app.get("/admin")
def admin_page():
    return FileResponse(os.path.join(FRONTEND_DIR, "admin.html"))


@app.get("/api/config")
def public_config():
    """Public, non-sensitive business info for the standalone frontend pages."""
    return {"business": BUSINESS, "makes": MAKES, "body_types": BODY_TYPES}


@app.get("/favicon.ico")
def favicon():
    return RedirectResponse(url="/static/images/logo.svg")
