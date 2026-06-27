"""POST /api/orders — a buyer places a purchase order for a vehicle (no online payment)."""
from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Order
from ..schemas import OrderCreate, OrderOut
from ..services.email import send_order_email

router = APIRouter(prefix="/api", tags=["orders"])


@router.post("/orders", response_model=OrderOut, status_code=201)
def create_order(
    payload: OrderCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    order = Order(
        first_name=payload.first_name.strip(),
        last_name=payload.last_name.strip(),
        phone=payload.phone.strip(),
        email=payload.email.strip(),
        street=payload.street or "",
        city=payload.city or "",
        state=payload.state or "",
        zip_code=payload.zip_code or "",
        vehicle_slug=payload.vehicle_slug or "",
        vehicle_name=payload.vehicle_name or "",
        vehicle_price=payload.vehicle_price,
        purchase_type=payload.purchase_type or "Full Purchase",
        deposit_amount=payload.deposit_amount,
        fulfillment=payload.fulfillment or "Pickup",
        payment_method=payload.payment_method or "Cash",
        financing_interest=bool(payload.financing_interest),
        trade_in=payload.trade_in or "",
        notes=payload.notes or "",
        status="pending",
    )
    db.add(order)
    # flush to assign the autoincrement id, then mint a friendly order number.
    db.flush()
    order.order_number = f"UCS-{1000 + order.id}"
    db.commit()
    db.refresh(order)

    # Notify the dealer in the background so the buyer gets an instant response.
    background_tasks.add_task(send_order_email, order)
    return order
