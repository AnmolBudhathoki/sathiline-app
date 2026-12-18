from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.interaction import Like, Match
from app.models.moderation import Block
from app.models.photo import Photo
from app.models.profile import Profile
from app.models.user import User
from app.schemas.interaction import LikeRequest, LikeRespondRequest
from app.services.geo import approx_distance_label, compute_match_score, haversine_km
from app.services.notifications import create_notification

router = APIRouter(tags=["Discovery & Matching"])


def _ordered_pair(u1: str, u2: str) -> tuple[str, str]:
    return (u1, u2) if u1 < u2 else (u2, u1)


@router.get("/api/discovery")
def get_discovery_feed(
    mode: str = Query("near", pattern="^(near|abroad)$"),
    radius_km: int | None = Query(default=None, ge=1, le=20000),
    intent: str | None = Query(default=None),
    min_age: int = Query(18, ge=18, le=80),
    max_age: int = Query(65, ge=18, le=80),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    my_profile = db.query(Profile).filter(Profile.user_id == current_user.id).first()
    my_lat = my_profile.lat if my_profile and my_profile.lat is not None else 26.6646
    my_lng = my_profile.lng if my_profile and my_profile.lng is not None else 87.2718

    # Exclude self, blocked users (both directions), and users already acted on
    blocked_out = {b.blocked_id for b in db.query(Block).filter(Block.blocker_id == current_user.id).all()}
    blocked_in = {b.blocker_id for b in db.query(Block).filter(Block.blocked_id == current_user.id).all()}
    acted_ids = {l.to_user_id for l in db.query(Like).filter(Like.from_user_id == current_user.id).all()}
    excluded = blocked_out | blocked_in | acted_ids | {current_user.id}

    candidates = (
        db.query(User, Profile)
        .join(Profile, User.id == Profile.user_id)
        .filter(
            User.is_active.is_(True),
            Profile.incognito.is_(False),
            Profile.age >= min_age,
            Profile.age <= max_age,
        )
        .all()
    )

    results = []
    for u, p in candidates:
        if u.id in excluded:
            continue
        if intent and intent != "All" and p.intent.lower() != intent.lower():
            continue

        dist = haversine_km(my_lat, my_lng, p.lat or 26.6646, p.lng or 87.2718)
        if mode == "near" and radius_km is not None and dist > radius_km:
            continue

        primary_photo = (
            db.query(Photo)
            .filter(Photo.user_id == u.id)
            .order_by(Photo.slot_order)
            .first()
        )
        results.append({
            "id": u.id,
            "name": p.display_name,
            "age": p.age,
            "gender": p.gender,
            "currentCity": p.current_city,
            "hometown": p.hometown,
            "distanceKm": round(dist, 1),
            "distanceLabel": approx_distance_label(dist),
            "intent": p.intent,
            "languages": p.languages,
            "match": compute_match_score(my_profile, p) if my_profile else 85,
            "is_verified": u.is_verified,
            "photo": primary_photo.storage_key if primary_photo else None,
            "blur_until_match": p.blur_until_match,
            "prompt1Title": p.prompt1_title,
            "prompt1Text": p.prompt1_text,
            "prompt2Title": p.prompt2_title,
            "prompt2Text": p.prompt2_text,
            "voice_intro_url": p.voice_intro_url,
        })

    results.sort(key=lambda x: x["distanceKm"])
    return {"profiles": results, "total": len(results)}


@router.post("/api/likes")
def create_like(
    payload: LikeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.to_user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot like yourself")

    target = db.query(User).filter(User.id == payload.to_user_id, User.is_active.is_(True)).first()
    if not target:
        raise HTTPException(status_code=404, detail="Target user not found")

    existing = (
        db.query(Like)
        .filter(Like.from_user_id == current_user.id, Like.to_user_id == payload.to_user_id)
        .first()
    )
    if existing:
        existing.action = payload.action
        existing.opener_text = payload.opener_text
        like = existing
    else:
        like = Like(
            from_user_id=current_user.id,
            to_user_id=payload.to_user_id,
            action=payload.action,
            status="pending" if payload.action in ("like", "wave") else "rejected",
            opener_text=payload.opener_text,
        )
        db.add(like)

    if payload.action in ("like", "wave"):
        create_notification(
            db,
            user_id=target.id,
            ntype="new_like",
            title="Someone liked your profile",
            payload={"from_user_id": current_user.id, "action": payload.action},
        )

    db.commit()
    db.refresh(like)
    return {
        "id": like.id,
        "to_user_id": like.to_user_id,
        "action": like.action,
        "status": like.status,
        "matched": False,
    }


@router.get("/api/likes/incoming")
def get_incoming_likes(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Like, User, Profile)
        .join(User, Like.from_user_id == User.id)
        .join(Profile, User.id == Profile.user_id)
        .filter(
            Like.to_user_id == current_user.id,
            Like.action.in_(["like", "wave"]),
            Like.status == "pending",
        )
        .order_by(Like.created_at.desc())
        .all()
    )
    items = []
    for like, u, p in rows:
        photo = db.query(Photo).filter(Photo.user_id == u.id).order_by(Photo.slot_order).first()
        items.append({
            "like_id": like.id,
            "user_id": u.id,
            "name": p.display_name,
            "age": p.age,
            "currentCity": p.current_city,
            "hometown": p.hometown,
            "is_verified": u.is_verified,
            "action": like.action,
            "opener_text": like.opener_text,
            "photo": photo.storage_key if photo else None,
        })
    return {"likes": items}


@router.get("/api/likes/sent")
def get_sent_likes(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Like, User, Profile)
        .join(User, Like.to_user_id == User.id)
        .join(Profile, User.id == Profile.user_id)
        .filter(Like.from_user_id == current_user.id, Like.action.in_(["like", "wave"]))
        .order_by(Like.created_at.desc())
        .all()
    )
    return {
        "likes": [
            {
                "like_id": like.id,
                "user_id": u.id,
                "name": p.display_name,
                "currentCity": p.current_city,
                "status": like.status,
                "action": like.action,
            }
            for like, u, p in rows
        ]
    }


@router.post("/api/likes/{like_id}/respond")
def respond_to_like(
    like_id: str,
    payload: LikeRespondRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    like = (
        db.query(Like)
        .filter(Like.id == like_id, Like.to_user_id == current_user.id)
        .first()
    )
    if not like:
        raise HTTPException(status_code=404, detail="Like request not found")

    if payload.decision == "reject":
        like.status = "rejected"
        db.commit()
        return {"status": "rejected", "matched": False}

    # Require recipient verification before accepting a match
    if not current_user.is_verified:
        raise HTTPException(
            status_code=403,
            detail="Please verify your profile first before accepting matches",
        )

    like.status = "accepted"
    ua, ub = _ordered_pair(like.from_user_id, current_user.id)
    match = db.query(Match).filter(Match.user_a_id == ua, Match.user_b_id == ub).first()
    if not match:
        match = Match(user_a_id=ua, user_b_id=ub)
        db.add(match)
        db.flush()

    create_notification(
        db,
        user_id=like.from_user_id,
        ntype="new_match",
        title="It's a mutual match!",
        payload={"match_id": match.id, "peer_id": current_user.id},
    )
    db.commit()
    return {"status": "accepted", "matched": True, "match_id": match.id}


@router.get("/api/matches")
def get_matches(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    matches = (
        db.query(Match)
        .filter(
            Match.is_active.is_(True),
            ((Match.user_a_id == current_user.id) | (Match.user_b_id == current_user.id)),
        )
        .order_by(Match.created_at.desc())
        .all()
    )
    out = []
    for m in matches:
        peer_id = m.user_b_id if m.user_a_id == current_user.id else m.user_a_id
        u = db.query(User).filter(User.id == peer_id).first()
        p = db.query(Profile).filter(Profile.user_id == peer_id).first()
        if not u or not p:
            continue
        photo = db.query(Photo).filter(Photo.user_id == peer_id).order_by(Photo.slot_order).first()
        out.append({
            "match_id": m.id,
            "peer_id": peer_id,
            "name": p.display_name,
            "age": p.age,
            "currentCity": p.current_city,
            "hometown": p.hometown,
            "is_verified": u.is_verified,
            "photo_revealed": (m.photo_reveal_a and m.photo_reveal_b),
            "photo": photo.storage_key if photo else None,
        })
    return {"matches": out}
