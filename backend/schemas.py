"""Pydantic request/response schemas."""
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field


# ───────────────────────── Inquiries ─────────────────────────
class InquiryCreate(BaseModel):
    first_name: str = Field(..., min_length=1)
    last_name: str = Field(..., min_length=1)
    phone: str = Field(..., min_length=1)
    email: str = Field(..., min_length=3)
    vehicle_slug: Optional[str] = ""
    vehicle_name: Optional[str] = ""
    offer_price: Optional[float] = None
    financing_interest: bool = False
    trade_in: Optional[str] = ""
    contact_pref: Optional[str] = "Phone Call"
    best_time: Optional[str] = ""
    payment_method: Optional[str] = "Cash"
    notes: Optional[str] = ""


class InquiryOut(BaseModel):
    id: int
    first_name: str
    last_name: str
    phone: str
    email: str
    vehicle_slug: Optional[str] = ""
    vehicle_name: Optional[str] = ""
    offer_price: Optional[float] = None
    financing_interest: bool = False
    trade_in: Optional[str] = ""
    contact_pref: Optional[str] = ""
    best_time: Optional[str] = ""
    payment_method: Optional[str] = ""
    notes: Optional[str] = ""
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


# ───────────────────────── Bookings ─────────────────────────
class BookingCreate(BaseModel):
    first_name: str = Field(..., min_length=1)
    last_name: str = Field(..., min_length=1)
    phone: str = Field(..., min_length=1)
    email: str = Field(..., min_length=3)
    service: Optional[str] = "Test Drive"
    vehicle_interest: Optional[str] = ""
    preferred_date: Optional[str] = ""
    details: Optional[str] = ""


class BookingOut(BaseModel):
    id: int
    first_name: str
    last_name: str
    phone: str
    email: str
    service: str
    vehicle_interest: Optional[str] = ""
    preferred_date: Optional[str] = ""
    details: Optional[str] = ""
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


# ───────────────────────── Orders ─────────────────────────
class OrderCreate(BaseModel):
    first_name: str = Field(..., min_length=1)
    last_name: str = Field(..., min_length=1)
    phone: str = Field(..., min_length=1)
    email: str = Field(..., min_length=3)
    street: Optional[str] = ""
    city: Optional[str] = ""
    state: Optional[str] = ""
    zip_code: Optional[str] = ""
    vehicle_slug: Optional[str] = ""
    vehicle_name: Optional[str] = ""
    vehicle_price: Optional[float] = None
    purchase_type: Optional[str] = "Full Purchase"
    deposit_amount: Optional[float] = None
    fulfillment: Optional[str] = "Pickup"
    payment_method: Optional[str] = "Cash"
    financing_interest: bool = False
    trade_in: Optional[str] = ""
    notes: Optional[str] = ""


class OrderOut(BaseModel):
    id: int
    order_number: str
    first_name: str
    last_name: str
    phone: str
    email: str
    street: Optional[str] = ""
    city: Optional[str] = ""
    state: Optional[str] = ""
    zip_code: Optional[str] = ""
    vehicle_slug: Optional[str] = ""
    vehicle_name: Optional[str] = ""
    vehicle_price: Optional[float] = None
    purchase_type: str
    deposit_amount: Optional[float] = None
    fulfillment: str
    payment_method: str
    financing_interest: bool = False
    trade_in: Optional[str] = ""
    notes: Optional[str] = ""
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


# ───────────────────────── Vehicles ─────────────────────────
class VehicleOut(BaseModel):
    id: int
    slug: str
    make: str
    model: str
    year: int
    trim: Optional[str] = ""
    body_type: str
    price: float
    mileage: int
    transmission: str
    fuel_type: str
    drivetrain: str
    exterior_color: Optional[str] = ""
    interior_color: Optional[str] = ""
    doors: int
    engine: Optional[str] = ""
    vin: Optional[str] = ""
    stock_number: Optional[str] = ""
    condition: str
    description: Optional[str] = ""
    features: List[str] = []
    images: List[str] = []
    badge: Optional[str] = ""
    available: int

    class Config:
        from_attributes = True


class AdminResponse(BaseModel):
    orders: List[OrderOut]
    inquiries: List[InquiryOut]
    bookings: List[BookingOut]
