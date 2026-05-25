"""utils.py — Helper functions for NutriLite AI"""


def validate_text(text: str) -> tuple[bool, str]:
    if text is None:
        return False, "No text provided."
    cleaned = text.strip()
    if len(cleaned) == 0:
        return False, "Please enter a food name."
    if len(cleaned) > 120:
        return False, "Text is too long (max 120 characters)."
    return True, cleaned


def format_nutrition(nutrition: dict) -> dict:
    return {
        "food":     str(nutrition.get("food", "Unknown")).title(),
        "calories": round(float(nutrition.get("calories", 0)), 1),
        "protein":  round(float(nutrition.get("protein", 0)), 1),
        "carbs":    round(float(nutrition.get("carbs", 0)), 1),
        "fat":      round(float(nutrition.get("fat", 0)), 1),
    }


def format_error(message: str) -> dict:
    return {"error": True, "message": str(message)}
