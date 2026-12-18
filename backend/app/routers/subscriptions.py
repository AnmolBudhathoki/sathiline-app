from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.subscription import Subscription
from app.models.user import User
from app.schemas.interaction import PromoRequest
from app.services.billing import BASE_PREMIUM_NPR, MERCHANT_DETAILS, evaluate_promo
from app.services.uploads import save_validated_image

router = APIRouter(prefix="/api/subscriptions", tags=["Subscriptions"])


@router.get("/plans")
def get_plans():
    return {
        "currency": "NPR",
        "base_amount": BASE_PREMIUM_NPR,
        "merchants": MERCHANT_DETAILS,
        "plans": [
            {"id": "basic", "name": "Basic", "price_npr": 0},
            {"id": "premium", "name": "Premium", "price_npr": BASE_PREMIUM_NPR},
        ],
    }


@router.post("/apply-promo")
def apply_promo(payload: PromoRequest):
    code, discount, perk = evaluate_promo(payload.code)
    if not perk:
        raise HTTPException(status_code=404, detail="Invalid promo code")
    return {
        "code": code,
        "discount_npr": discount,
        "perk": perk,
        "total_npr": max(0, BASE_PREMIUM_NPR - discount),
    }


@router.post("/checkout")
async def submit_checkout(
    payment_method: str = Form(...),
    promo_code: str | None = Form(default=None),
    receipt: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.is_verified:
        raise HTTPException(status_code=403, detail="Verify your profile first before upgrading")

    method = payment_method.strip().lower()
    if method not in MERCHANT_DETAILS:
        raise HTTPException(status_code=400, detail="Unsupported payment method")

    clean_code, discount, perk = evaluate_promo(promo_code)
    total = max(0, BASE_PREMIUM_NPR - discount)
    receipt_url = await save_validated_image(receipt, "receipts")

    sub = Subscription(
        user_id=current_user.id,
        plan="premium",
        status="pending",
        payment_method=method,
        promo_code=clean_code if perk else None,
        discount_npr=discount if perk else 0,
        amount_npr=total,
        receipt_url=receipt_url,
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)

    return {
        "id": sub.id,
        "status": sub.status,
        "amount_npr": sub.amount_npr,
        "receipt_url": sub.receipt_url,
        "detail": "Receipt submitted for admin review",
    }


@router.get("/me")
def get_my_subscriptions(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Subscription)
        .filter(Subscription.user_id == current_user.id)
        .order_by(Subscription.created_at.desc())
        .all()
    )
    return {
        "is_premium": current_user.is_premium,
        "subscriptions": [
            {
                "id": s.id,
                "plan": s.plan,
                "status": s.status,
                "payment_method": s.payment_method,
                "amount_npr": s.amount_npr,
                "created_at": s.created_at.isoformat(),
            }
            for s in rows
        ],
    }
