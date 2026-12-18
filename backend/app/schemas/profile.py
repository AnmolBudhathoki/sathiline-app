from pydantic import BaseModel, Field


class ProfileUpdateRequest(BaseModel):
    display_name: str | None = Field(default=None, min_length=2, max_length=120)
    age: int | None = Field(default=None, ge=18, le=80)
    gender: str | None = Field(default=None, max_length=32)
    bio: str | None = Field(default=None, max_length=500)
    current_city: str | None = Field(default=None, max_length=100)
    hometown: str | None = Field(default=None, max_length=100)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    intent: str | None = Field(default=None, max_length=40)
    languages: str | None = Field(default=None, max_length=80)
    relocation_pref: str | None = Field(default=None, max_length=80)
    weekend_vibe: str | None = Field(default=None, max_length=100)
    prompt1_title: str | None = Field(default=None, max_length=80)
    prompt1_text: str | None = Field(default=None, max_length=240)
    prompt2_title: str | None = Field(default=None, max_length=80)
    prompt2_text: str | None = Field(default=None, max_length=240)
    blur_until_match: bool | None = None
    hide_exact_distance: bool | None = None
    incognito: bool | None = None


class PreferencesUpdateRequest(BaseModel):
    interested_in: str | None = Field(default=None, max_length=32)
    min_age: int | None = Field(default=None, ge=18, le=80)
    max_age: int | None = Field(default=None, ge=18, le=80)
    max_distance_km: int | None = Field(default=None, ge=1, le=20000)
    intent_filter: str | None = Field(default=None, max_length=32)
    open_to_ldr: bool | None = None
    hide_from_contacts: bool | None = None
    hide_from_hometown: bool | None = None


class PhotoCropRequest(BaseModel):
    zoom: float = Field(ge=1.0, le=3.2)
    tx: float = Field(ge=-500, le=500)
    ty: float = Field(ge=-500, le=500)


class VerifyProfileRequest(BaseModel):
    face_match_score: int = Field(ge=0, le=100)
