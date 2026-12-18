BASE_PREMIUM_NPR = 199

PROMO_CODES = {
    "SATHI50": {"discount": 50, "perk": "Rs. 50 off your first month"},
    "GOLD10": {"discount": 20, "perk": "Rs. 20 off + 3 bonus Speed Room passes"},
    "FREEWEEK": {"discount": 199, "perk": "100% off first month + 1 week bonus"},
}

MERCHANT_DETAILS = {
    "esewa": {
        "name": "eSewa",
        "account_name": "SathiLine Nepal",
        "account_label": "eSewa ID",
        "account_number": "9800000000",
    },
    "khalti": {
        "name": "Khalti",
        "account_name": "SathiLine Nepal",
        "account_label": "Khalti ID",
        "account_number": "9800000000",
    },
    "bank": {
        "name": "Bank Transfer",
        "bank_name": "Global IME Bank",
        "account_name": "SathiLine Nepal",
        "account_label": "Account Number",
        "account_number": "0000000000000000",
    },
}


def evaluate_promo(code: str | None) -> tuple[str | None, int, str]:
    if not code:
        return None, 0, ""
    clean = code.strip().upper()
    entry = PROMO_CODES.get(clean)
    if not entry:
        return clean, 0, ""
    return clean, entry["discount"], entry["perk"]
