"""SQLAlchemy ORM models: Vehicle, Inquiry, Booking."""
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, Text
from sqlalchemy.types import JSON

from .database import Base


class Vehicle(Base):
    __tablename__ = "vehicles"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String, unique=True, index=True, nullable=False)

    make = Column(String, index=True, nullable=False)
    model = Column(String, nullable=False)
    year = Column(Integer, index=True, nullable=False)
    trim = Column(String, default="")
    body_type = Column(String, index=True, nullable=False)  # Sedan/SUV/Truck/Hatchback/Coupe/Van

    price = Column(Float, index=True, nullable=False)
    mileage = Column(Integer, index=True, nullable=False)

    transmission = Column(String, default="Automatic")  # Automatic/Manual
    fuel_type = Column(String, default="Gas")            # Gas/Diesel/Hybrid
    drivetrain = Column(String, default="FWD")           # FWD/RWD/AWD/4WD

    exterior_color = Column(String, default="")
    interior_color = Column(String, default="")
    doors = Column(Integer, default=4)
    engine = Column(String, default="")
    vin = Column(String, default="")
    stock_number = Column(String, default="")
    condition = Column(String, default="Used")           # Used/Certified

    description = Column(Text, default="")
    features = Column(JSON, default=list)                 # list[str]
    images = Column(JSON, default=list)                   # list[str] (first = main)
    badge = Column(String, default="")                    # Reduced/Low Miles/New Arrival/Clean Title/Sold
    available = Column(Integer, default=1)                # 1 / 0


class Inquiry(Base):
    """A buyer expressing interest in a specific vehicle (reserve / offer / buy)."""
    __tablename__ = "inquiries"

    id = Column(Integer, primary_key=True, index=True)
    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)
    phone = Column(String, nullable=False)
    email = Column(String, nullable=False)

    vehicle_slug = Column(String, default="")
    vehicle_name = Column(String, default="")
    offer_price = Column(Float, nullable=True)
    financing_interest = Column(Boolean, default=False)
    trade_in = Column(Text, default="")
    contact_pref = Column(String, default="Phone Call")  # Phone Call/Text/Email
    best_time = Column(String, default="")
    payment_method = Column(String, default="Cash")      # Cash/Bank Transfer/Financing/Other
    notes = Column(Text, default="")

    status = Column(String, default="pending")
    created_at = Column(DateTime, default=datetime.utcnow)


class Booking(Base):
    """A test-drive or general info request."""
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True, index=True)
    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)
    phone = Column(String, nullable=False)
    email = Column(String, nullable=False)

    service = Column(String, default="Test Drive")
    vehicle_interest = Column(String, default="")
    preferred_date = Column(String, default="")
    details = Column(Text, default="")

    status = Column(String, default="pending")
    created_at = Column(DateTime, default=datetime.utcnow)


class Order(Base):
    """A buyer placing a purchase order for a specific vehicle (no online payment)."""
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    order_number = Column(String, unique=True, index=True, default="")

    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)
    phone = Column(String, nullable=False)
    email = Column(String, nullable=False)

    # Delivery address (when fulfillment == "Delivery")
    street = Column(String, default="")
    city = Column(String, default="")
    state = Column(String, default="")
    zip_code = Column(String, default="")

    vehicle_slug = Column(String, default="")
    vehicle_name = Column(String, default="")
    vehicle_price = Column(Float, nullable=True)

    purchase_type = Column(String, default="Full Purchase")   # Full Purchase / Reserve with Deposit
    deposit_amount = Column(Float, nullable=True)
    fulfillment = Column(String, default="Pickup")            # Delivery / Pickup
    payment_method = Column(String, default="Cash")           # Cash/Bank Transfer/Financing/Other
    financing_interest = Column(Boolean, default=False)
    trade_in = Column(Text, default="")
    notes = Column(Text, default="")

    status = Column(String, default="pending")
    created_at = Column(DateTime, default=datetime.utcnow)
