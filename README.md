# Used Car Store

A production-style used-car dealership website built with **FastAPI + SQLAlchemy + SQLite + Jinja2** and a server-rendered, vanilla-JS frontend. Inventory is limited to five makes (Nissan, Ford, Chevrolet, Toyota, Peugeot), model years **2015–2016**, priced **$2,500–$15,000**.

## Features

- **Home** — animated hero (count-up stats, parallax cards, brand marquee), featured vehicles, "why buy from us", financing CTA.
- **Inventory** — filterable/sortable grid (make, body type, price, mileage, year, search).
- **Vehicle detail** — image gallery (crossfade), spec table, features, financing estimate, related vehicles.
- **Order** — multi-step checkout to **place an order** for a vehicle: buy-it-now or reserve-with-deposit, pickup or nationwide delivery, payment method, trade-in, then review → generates an **order number** and confirmation (no online payment; the dealer finalizes) → emails the dealer.
- **Financing** — pre-approval application + live monthly-payment calculator.
- **Contact** — message / test-drive booking → emails the dealer.
- **Saved vehicles ("garage")** — heart-to-save, persisted in `localStorage`, slide-out drawer.
- **Admin dashboard** (`/admin`) — lists orders, inquiries & bookings (HTTP Basic auth from `.env`).
- **Motion & UI polish** — one-time page preloader, scroll-progress bar, scroll-reveal cascade, hero entrance/sweep + mouse spotlight & parallax, count-up stats, scrolling brand marquee, 3D card tilt, hover "View Details" overlays, image fade-in/skeleton shimmer, microinteractions (heart pop, count bump), aurora-lit CTA band, animated checkout stepper & success check. Vehicle cards show price **and an estimated monthly payment**. Everything is gated behind `prefers-reduced-motion`.
- **Email notifications** via Gmail SMTP (aiosmtplib, STARTTLS:587), sent with BackgroundTasks; degrades gracefully when SMTP isn't configured.
- Catalog is seeded from `backend/seed_data.py` and **upserted on every startup** — edit the data, restart, and the site updates.

## Tech stack

Python · FastAPI · Uvicorn · SQLAlchemy ORM · SQLite · Jinja2 (built with `cache_size=0`) · aiosmtplib · python-dotenv. Frontend is server-rendered Jinja + vanilla JS, fonts Poppins + Inter, with an EchoPark-style teal-on-navy theme.

## Project layout

```
backend/      FastAPI app, models, schemas, seed data, routes, email service
frontend/     standalone pages (about.html, admin.html)
templates/    Jinja templates (base, index, inventory, detail, order, financing, contact, _card)
static/       css/, js/, images/ (generated SVG artwork)
```

## Setup

1. **Install dependencies**

   ```bash
   python3 -m pip install -r requirements.txt
   ```

2. **Configure environment**

   ```bash
   cp .env.example .env
   ```

   Edit `.env` and fill in your business details. Key settings:

   | Variable | Purpose |
   |---|---|
   | `BUSINESS_NAME`, `BUSINESS_EMAIL`, `OWNER_EMAIL`, `OWNER_PHONE`, `BUSINESS_ADDRESS` | Shown across the site |
   | `PORT` | Server port (default `8003`) |
   | `DATABASE_URL` | SQLite path (default `sqlite:///cars.db`) |
   | `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` | Gmail SMTP for notifications (use a Gmail **App Password**; spaces are stripped) |
   | `ADMIN_USERNAME`, `ADMIN_PASSWORD` | Admin dashboard login |

   > Email is optional. If SMTP isn't configured, form submissions are still saved to the DB and shown in `/admin` — the email step is simply skipped.

3. **(Optional) regenerate placeholder artwork**

   ```bash
   python3 static/images/generate_placeholders.py
   ```

## Run

```bash
python3 -m uvicorn backend.main:app --host 0.0.0.0 --port 8003
```

The database (`cars.db`) is created and the catalog is seeded automatically on startup.

Then open:

- Storefront: <http://localhost:8003/>
- Inventory: <http://localhost:8003/inventory>
- Admin: <http://localhost:8003/admin>

## Editing the catalog

`backend/seed_data.py` is the single source of truth. Edit `MODELS` / `VARIANTS`, restart the server, and `sync_vehicles()` upserts the changes (insert new, update existing, remove deleted) — no manual DB migration needed.

## API

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/orders` | Place a vehicle order; returns an order number (emails dealer) |
| `POST` | `/api/inquiries` | Make an offer / request on a vehicle (emails dealer) |
| `POST` | `/api/bookings` | Test-drive / info / financing request (emails dealer) |
| `GET`  | `/api/admin` | List orders + inquiries + bookings (HTTP Basic auth) |
| `GET`  | `/api/config` | Public business info for standalone pages |

> The buyer-facing order page lives at `/order?slug=<vehicle-slug>` (the legacy `/reserve` path redirects here).
