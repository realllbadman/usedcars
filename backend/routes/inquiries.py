"""POST /api/inquiries — a buyer reserves / makes an offer on a vehicle."""
from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Inquiry
from ..schemas import InquiryCreate, InquiryOut
from ..services.email import send_inquiry_email

router = APIRouter(prefix="/api", tags=["inquiries"])


@router.post("/inquiries", response_model=InquiryOut, status_code=201)
def create_inquiry(
    payload: InquiryCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    inquiry = Inquiry(
        first_name=payload.first_name.strip(),
        last_name=payload.last_name.strip(),
        phone=payload.phone.strip(),
        email=payload.email.strip(),
        vehicle_slug=payload.vehicle_slug or "",
        vehicle_name=payload.vehicle_name or "",
        offer_price=payload.offer_price,
        financing_interest=bool(payload.financing_interest),
        trade_in=payload.trade_in or "",
        contact_pref=payload.contact_pref or "Phone Call",
        best_time=payload.best_time or "",
        payment_method=payload.payment_method or "Cash",
        notes=payload.notes or "",
        status="pending",
    )
    db.add(inquiry)
    db.commit()
    db.refresh(inquiry)

    # Notify the dealer in the background so the buyer gets an instant response.
    background_tasks.add_task(send_inquiry_email, inquiry)
    return inquiry
