import math

CITY_COORDS = {
    "Itahari": (26.6646, 87.2718),
    "Biratnagar": (26.4525, 87.2718),
    "Dharan": (26.8065, 87.2846),
    "Kathmandu": (27.7172, 85.3240),
    "Pokhara": (28.2096, 83.9856),
    "Sydney": (-33.8688, 151.2093),
    "Melbourne": (-37.8136, 144.9631),
    "London": (51.5072, -0.1276),
}


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lng = math.radians(lng2 - lng1)
    a = (
        math.sin(d_lat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(d_lng / 2) ** 2
    )
    return r * (2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)))


def approx_distance_label(km: float) -> str:
    if km < 1:
        return "Under 1 km away"
    if km < 10:
        return f"~{round(km)} km away"
    if km < 100:
        return f"~{round(km / 5) * 5} km away"
    return f"~{round(km / 50) * 50} km away"


def compute_match_score(user_profile, other_profile) -> int:
    score = 72
    if user_profile.intent == other_profile.intent:
        score += 10
    if user_profile.relocation_pref == other_profile.relocation_pref:
        score += 6
    if user_profile.weekend_vibe == other_profile.weekend_vibe:
        score += 5
    if user_profile.hometown.lower() == other_profile.hometown.lower():
        score += 4
    return min(98, score)
