"""GET /api/admin — list inquiries + bookings (HTTP Basic auth from .env)."""
import os
import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Booking, Inquiry, Order
from ..schemas import AdminResponse

router = APIRouter(prefix="/api", tags=["admin"])
security = HTTPBasic()


def _check_auth(credentials: HTTPBasicCredentials = Depends(security)) -> str:
    expected_user = os.getenv("ADMIN_USERNAME", "admin")
    expected_pass = os.getenv("ADMIN_PASSWORD", "admin")
    user_ok = secrets.compare_digest(credentials.username, expected_user)
    pass_ok = secrets.compare_digest(credentials.password, expected_pass)
    if not (user_ok and pass_ok):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid admin credentials",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username


@router.get("/admin", response_model=AdminResponse)
def admin_data(_: str = Depends(_check_auth), db: Session = Depends(get_db)):
    orders = db.query(Order).order_by(Order.created_at.desc()).all()
    inquiries = db.query(Inquiry).order_by(Inquiry.created_at.desc()).all()
    bookings = db.query(Booking).order_by(Booking.created_at.desc()).all()
    return {"orders": orders, "inquiries": inquiries, "bookings": bookings}
