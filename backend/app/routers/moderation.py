from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import get_current_admin, get_current_user
from app.database.session import get_db
from app.models.moderation import Block, Report
from app.models.subscription import Subscription
from app.models.user import User
from app.schemas.interaction import BlockRequest, ReportRequest, SubscriptionReviewRequest
from app.services.notifications import create_notification

router = APIRouter(tags=["Moderation & Admin"])


@router.post("/api/reports")
def create_report(
    payload: ReportRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.reported_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot report yourself")
    report = Report(
        reporter_id=current_user.id,
        reported_id=payload.reported_id,
        reason=payload.reason.strip(),
        details=payload.details,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return {"id": report.id, "status": report.status}


@router.post("/api/blocks")
def block_user(
    payload: BlockRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.blocked_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot block yourself")
    existing = (
        db.query(Block)
        .filter(Block.blocker_id == current_user.id, Block.blocked_id == payload.blocked_id)
        .first()
    )
    if not existing:
        db.add(Block(blocker_id=current_user.id, blocked_id=payload.blocked_id))
        db.commit()
    return {"detail": "User blocked"}


@router.get("/api/blocks")
def list_blocks(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Block).filter(Block.blocker_id == current_user.id).all()
    return {"blocked_ids": [b.blocked_id for b in rows]}


@router.delete("/api/blocks/{blocked_id}")
def unblock_user(
    blocked_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.query(Block)
        .filter(Block.blocker_id == current_user.id, Block.blocked_id == blocked_id)
        .first()
    )
    if row:
        db.delete(row)
        db.commit()
    return {"detail": "User unblocked"}


@router.get("/api/admin/reports")
def admin_list_reports(admin: User = Depends(get_current_admin), db: Session = Depends(get_db)):
    rows = db.query(Report).order_by(Report.created_at.desc()).limit(100).all()
    return {
        "reports": [
            {
                "id": r.id,
                "reporter_id": r.reporter_id,
                "reported_id": r.reported_id,
                "reason": r.reason,
                "details": r.details,
                "status": r.status,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]
    }


@router.get("/api/admin/subscriptions/pending")
def admin_pending_subscriptions(admin: User = Depends(get_current_admin), db: Session = Depends(get_db)):
    rows = db.query(Subscription).filter(Subscription.status == "pending").order_by(Subscription.created_at.asc()).all()
    return {
        "subscriptions": [
            {
                "id": s.id,
                "user_id": s.user_id,
                "payment_method": s.payment_method,
                "amount_npr": s.amount_npr,
                "promo_code": s.promo_code,
                "receipt_url": s.receipt_url,
                "created_at": s.created_at.isoformat(),
            }
            for s in rows
        ]
    }


@router.post("/api/admin/subscriptions/{sub_id}/review")
def admin_review_subscription(
    sub_id: str,
    payload: SubscriptionReviewRequest,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    sub = db.query(Subscription).filter(Subscription.id == sub_id).first()
    if not sub:
        raise HTTPException(status_code=404, detail="Subscription not found")

    sub.reviewed_by = admin.id
    user = db.query(User).filter(User.id == sub.user_id).first()
    if payload.decision == "approve":
        now = datetime.now(timezone.utc)
        sub.status = "active"
        sub.starts_at = now
        sub.ends_at = now + timedelta(days=30)
        if user:
            user.is_premium = True
            create_notification(db, user.id, "subscription_approved", "SathiLine Premium activated!")
    else:
        sub.status = "rejected"
        if user:
            create_notification(db, user.id, "subscription_rejected", "Payment receipt could not be verified.")

    db.commit()
    return {"id": sub.id, "status": sub.status}
