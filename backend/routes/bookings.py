"""POST /api/bookings — a test-drive booking or general info request."""
from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Booking
from ..schemas import BookingCreate, BookingOut
from ..services.email import send_booking_email

router = APIRouter(prefix="/api", tags=["bookings"])


@router.post("/bookings", response_model=BookingOut, status_code=201)
def create_booking(
    payload: BookingCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    booking = Booking(
        first_name=payload.first_name.strip(),
        last_name=payload.last_name.strip(),
        phone=payload.phone.strip(),
        email=payload.email.strip(),
        service=payload.service or "Test Drive",
        vehicle_interest=payload.vehicle_interest or "",
        preferred_date=payload.preferred_date or "",
        details=payload.details or "",
        status="pending",
    )
    db.add(booking)
    db.commit()
    db.refresh(booking)

    background_tasks.add_task(send_booking_email, booking)
    return booking
