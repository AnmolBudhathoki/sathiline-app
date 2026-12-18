from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.photo import Photo
from app.models.preference import Preference
from app.models.profile import Profile
from app.models.user import User
from app.schemas.profile import (
    PhotoCropRequest,
    PreferencesUpdateRequest,
    ProfileUpdateRequest,
    VerifyProfileRequest,
)
from app.services.geo import CITY_COORDS
from app.services.uploads import save_validated_image

router = APIRouter(tags=["Profiles & Photos"])


def _serialize_profile(user: User, profile: Profile, photos: list[Photo]) -> dict:
    return {
        "user_id": user.id,
        "email": user.email,
        "is_verified": user.is_verified,
        "is_premium": user.is_premium,
        "display_name": profile.display_name,
        "age": profile.age,
        "gender": profile.gender,
        "bio": profile.bio,
        "current_city": profile.current_city,
        "hometown": profile.hometown,
        "lat": profile.lat,
        "lng": profile.lng,
        "intent": profile.intent,
        "languages": profile.languages,
        "relocation_pref": profile.relocation_pref,
        "weekend_vibe": profile.weekend_vibe,
        "prompt1_title": profile.prompt1_title,
        "prompt1_text": profile.prompt1_text,
        "prompt2_title": profile.prompt2_title,
        "prompt2_text": profile.prompt2_text,
        "voice_intro_url": profile.voice_intro_url,
        "blur_until_match": profile.blur_until_match,
        "hide_exact_distance": profile.hide_exact_distance,
        "incognito": profile.incognito,
        "face_match_score": profile.face_match_score,
        "photos": [
            {
                "id": p.id,
                "url": p.storage_key,
                "slot_order": p.slot_order,
                "is_primary": p.is_primary,
                "crop_zoom": p.crop_zoom,
                "crop_tx": p.crop_tx,
                "crop_ty": p.crop_ty,
            }
            for p in photos
        ],
    }


@router.get("/api/profiles/me")
def get_my_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(Profile).filter(Profile.user_id == current_user.id).first()
    if not profile:
        profile = Profile(user_id=current_user.id, display_name=current_user.email.split("@")[0])
        db.add(profile)
        db.commit()
        db.refresh(profile)
    photos = db.query(Photo).filter(Photo.user_id == current_user.id).order_by(Photo.slot_order).all()
    return _serialize_profile(current_user, profile, photos)


@router.put("/api/profiles/me")
def update_my_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.query(Profile).filter(Profile.user_id == current_user.id).first()
    if not profile:
        profile = Profile(user_id=current_user.id, display_name=current_user.email.split("@")[0])
        db.add(profile)

    updates = payload.model_dump(exclude_unset=True)
    for k, v in updates.items():
        setattr(profile, k, v)

    if "current_city" in updates and updates["current_city"] in CITY_COORDS:
        if "lat" not in updates and "lng" not in updates:
            profile.lat, profile.lng = CITY_COORDS[updates["current_city"]]

    db.commit()
    db.refresh(profile)
    photos = db.query(Photo).filter(Photo.user_id == current_user.id).order_by(Photo.slot_order).all()
    return _serialize_profile(current_user, profile, photos)


@router.post("/api/profiles/me/verify")
def verify_my_profile(
    payload: VerifyProfileRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.query(Profile).filter(Profile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    photo_count = db.query(Photo).filter(Photo.user_id == current_user.id).count()
    if photo_count < 1:
        raise HTTPException(status_code=400, detail="Upload at least 1 photo before verifying")

    profile.face_match_score = payload.face_match_score
    if payload.face_match_score >= 50:
        current_user.is_verified = True
        db.commit()
        return {"is_verified": True, "face_match_score": payload.face_match_score}

    db.commit()
    raise HTTPException(status_code=400, detail="Face match score below threshold (50%)")


@router.get("/api/preferences/me")
def get_my_preferences(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    pref = db.query(Preference).filter(Preference.user_id == current_user.id).first()
    if not pref:
        pref = Preference(user_id=current_user.id)
        db.add(pref)
        db.commit()
        db.refresh(pref)
    return {
        "interested_in": pref.interested_in,
        "min_age": pref.min_age,
        "max_age": pref.max_age,
        "max_distance_km": pref.max_distance_km,
        "intent_filter": pref.intent_filter,
        "open_to_ldr": pref.open_to_ldr,
        "hide_from_contacts": pref.hide_from_contacts,
        "hide_from_hometown": pref.hide_from_hometown,
    }


@router.put("/api/preferences/me")
def update_my_preferences(
    payload: PreferencesUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pref = db.query(Preference).filter(Preference.user_id == current_user.id).first()
    if not pref:
        pref = Preference(user_id=current_user.id)
        db.add(pref)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(pref, k, v)
    db.commit()
    db.refresh(pref)
    return get_my_preferences(current_user, db)


@router.post("/api/photos/upload")
async def upload_photo(
    slot_order: int = Form(0),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if slot_order < 0 or slot_order > 4:
        raise HTTPException(status_code=400, detail="slot_order must be between 0 and 4")

    url = await save_validated_image(file, "photos")
    existing = (
        db.query(Photo)
        .filter(Photo.user_id == current_user.id, Photo.slot_order == slot_order)
        .first()
    )
    if existing:
        existing.storage_key = url
        photo = existing
    else:
        photo = Photo(
            user_id=current_user.id,
            storage_key=url,
            slot_order=slot_order,
            is_primary=(slot_order == 0),
        )
        db.add(photo)

    db.commit()
    db.refresh(photo)
    return {"id": photo.id, "url": photo.storage_key, "slot_order": photo.slot_order, "is_primary": photo.is_primary}


@router.patch("/api/photos/{photo_id}/crop")
def update_photo_crop(
    photo_id: str,
    payload: PhotoCropRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    photo = db.query(Photo).filter(Photo.id == photo_id, Photo.user_id == current_user.id).first()
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found")
    photo.crop_zoom = payload.zoom
    photo.crop_tx = payload.tx
    photo.crop_ty = payload.ty
    db.commit()
    return {"id": photo.id, "crop_zoom": photo.crop_zoom, "crop_tx": photo.crop_tx, "crop_ty": photo.crop_ty}


@router.delete("/api/photos/{photo_id}")
def delete_photo(
    photo_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    photo = db.query(Photo).filter(Photo.id == photo_id, Photo.user_id == current_user.id).first()
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found")
    db.delete(photo)
    db.commit()
    return {"detail": "Photo deleted"}
