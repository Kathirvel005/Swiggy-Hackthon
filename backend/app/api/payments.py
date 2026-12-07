"""Payment creation, backend verification, and status retrieval endpoints."""

import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.ai import Notification
from app.models.order import Order, Payment, PaymentAllocation
from app.models.user import User
from app.schemas.order import CreatePaymentRequest, PaymentOut, VerifyPaymentRequest
from app.services.group_service import ensure_group_member
from app.services.payment_service import create_payment_intent, verify_payment_signature

router = APIRouter(prefix="/api/payments", tags=["Payments"])


@router.post("/create", response_model=PaymentOut, status_code=status.HTTP_201_CREATED)
def create_payment(
    payload: CreatePaymentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = db.query(Order).filter(Order.id == payload.order_id).first()
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    ensure_group_member(db, order.group_id, current_user)

    if payload.allocation_id:
        alloc = (
            db.query(PaymentAllocation)
            .filter(
                PaymentAllocation.id == payload.allocation_id,
                PaymentAllocation.order_id == order.id,
            )
            .first()
        )
        if not alloc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment allocation not found")
        if alloc.user_id != current_user.id and current_user.role != "platform_admin":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot pay another member's allocation unless admin")
        amount = alloc.final_amount
    else:
        # Pay user's pending allocation or full remaining order if group pay
        my_alloc = (
            db.query(PaymentAllocation)
            .filter(
                PaymentAllocation.order_id == order.id,
                PaymentAllocation.user_id == current_user.id,
            )
            .first()
        )
        if my_alloc and my_alloc.status != "paid":
            alloc = my_alloc
            amount = my_alloc.final_amount
        else:
            alloc = None
            pending_allocs = (
                db.query(PaymentAllocation)
                .filter(
                    PaymentAllocation.order_id == order.id,
                    PaymentAllocation.status != "paid",
                )
                .all()
            )
            if not pending_allocs:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="All allocations are already paid")
            amount = sum(a.final_amount for a in pending_allocs)

    intent = create_payment_intent(amount, payload.method, f"{order.order_number}-{current_user.id[:6]}")
    payment = Payment(
        order_id=order.id,
        user_id=current_user.id,
        amount=amount,
        currency="INR",
        method=payload.method,
        status="processing",
        provider_order_id=str(intent["provider_order_id"]),
        is_simulated=bool(intent["is_simulated"]),
        metadata_json={
            "allocation_id": alloc.id if alloc else None,
            "mode_label": intent["mode_label"],
            "razorpay_key_id": intent["razorpay_key_id"],
            "amount_paise": intent["amount_paise"],
        },
    )
    db.add(payment)
    db.flush()

    if alloc:
        alloc.payment_id = payment.id
        alloc.status = "processing"

    db.commit()
    db.refresh(payment)
    return PaymentOut.model_validate(payment)


@router.post("/verify", response_model=PaymentOut)
def verify_payment(
    payload: VerifyPaymentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    payment = db.query(Payment).filter(Payment.id == payload.payment_id).first()
    if not payment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment record not found")

    order = db.query(Order).filter(Order.id == payment.order_id).first()
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    ensure_group_member(db, order.group_id, current_user)

    if payment.provider_order_id != payload.provider_order_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Order reference mismatch")

    ok, verified_status = verify_payment_signature(
        method=payment.method,
        provider_order_id=payload.provider_order_id,
        provider_payment_id=payload.provider_payment_id,
        provider_signature=payload.provider_signature,
        simulate_outcome=payload.simulate_outcome,
    )

    payment.provider_payment_id = payload.provider_payment_id or f"sim_pay_{secrets.token_hex(5)}"
    payment.provider_signature = payload.provider_signature
    payment.status = verified_status if ok else "failed"

    alloc_id = (payment.metadata_json or {}).get("allocation_id")
    if alloc_id:
        alloc = db.query(PaymentAllocation).filter(PaymentAllocation.id == alloc_id).first()
        if alloc:
            alloc.status = payment.status
            alloc.payment_id = payment.id
    else:
        db.query(PaymentAllocation).filter(
            PaymentAllocation.order_id == order.id,
            PaymentAllocation.status != "paid",
        ).update({"status": payment.status, "payment_id": payment.id})

    db.add(
        Notification(
            user_id=current_user.id,
            group_id=order.group_id,
            title=f"Payment {payment.status.title()}",
            message=f"Payment of ₹{payment.amount} for {order.order_number} is {payment.status} ({'Simulated' if payment.is_simulated else 'Razorpay Test'}).",
            type="payment",
            link_url=f"/orders?orderId={order.id}",
        )
    )
    db.commit()
    db.refresh(payment)
    return PaymentOut.model_validate(payment)


@router.get("/{payment_id}", response_model=PaymentOut)
def get_payment(
    payment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if not payment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment not found")
    order = db.query(Order).filter(Order.id == payment.order_id).first()
    if order:
        ensure_group_member(db, order.group_id, current_user)
    return PaymentOut.model_validate(payment)
