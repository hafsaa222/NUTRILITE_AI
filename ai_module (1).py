"""
ai_module.py — NutriLite AI core logic

Powered by Groq API (primary) with Google Gemini fallback.

Public functions:
    1. analyze(text)     -> nutrition info for a single food
    2. plan_week(prefs)  -> 7-day personalized meal plan

API KEYS (set in Hugging Face Space → Settings → Variables and secrets):
    GROQ_API_KEY    -> get from https://console.groq.com/keys   (recommended)
    GOOGLE_API_KEY  -> get from https://aistudio.google.com/app/apikey  (fallback)

At least ONE of the two keys must be set for AI features to work.
"""

import os
import json
import re
import requests

GROQ_API_KEY   = os.environ.get("GROQ_API_KEY", "").strip()
GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY", "").strip()

GROQ_URL    = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL  = "llama-3.3-70b-versatile"   # fast + high quality on Groq

GEMINI_MODEL = "gemini-2.0-flash"
GEMINI_URL = (
    f"https://generativelanguage.googleapis.com/v1beta/models/"
    f"{GEMINI_MODEL}:generateContent"
)


# ---------------------------------------------------------------------------
# Local nutrition fallback DB
# ---------------------------------------------------------------------------
NUTRITION_DB = {
    "pizza":            {"calories": 285, "protein": 12, "carbs": 36, "fat": 10},
    "chicken biryani":  {"calories": 290, "protein": 14, "carbs": 38, "fat": 9},
    "grilled chicken":  {"calories": 165, "protein": 31, "carbs": 0,  "fat": 4},
    "french fries":     {"calories": 312, "protein": 3,  "carbs": 41, "fat": 15},
    "salad":            {"calories": 80,  "protein": 3,  "carbs": 10, "fat": 3},
    "rice":             {"calories": 130, "protein": 3,  "carbs": 28, "fat": 0.3},
    "burger":           {"calories": 295, "protein": 17, "carbs": 24, "fat": 14},
    "pasta":            {"calories": 220, "protein": 8,  "carbs": 43, "fat": 1.3},
    "sushi":            {"calories": 150, "protein": 6,  "carbs": 30, "fat": 0.5},
    "apple":            {"calories": 52,  "protein": 0.3,"carbs": 14, "fat": 0.2},
}


# ---------------------------------------------------------------------------
# LLM helpers — Groq primary, Gemini fallback
# ---------------------------------------------------------------------------
def _groq_call(prompt: str, temperature: float = 0.4) -> str | None:
    if not GROQ_API_KEY:
        return None
    try:
        resp = requests.post(
            GROQ_URL,
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": GROQ_MODEL,
                "messages": [
                    {"role": "system",
                     "content": "You are a certified nutritionist. Always respond with valid JSON only — no prose, no markdown fences."},
                    {"role": "user", "content": prompt},
                ],
                "temperature": temperature,
                "response_format": {"type": "json_object"},
            },
            timeout=60,
        )
        if resp.status_code != 200:
            print(f"[Groq] HTTP {resp.status_code}: {resp.text[:200]}")
            return None
        return resp.json()["choices"][0]["message"]["content"]
    except Exception as e:
        print(f"[Groq] error: {e}")
        return None


def _gemini_call(prompt: str, temperature: float = 0.4) -> str | None:
    if not GOOGLE_API_KEY:
        return None
    try:
        resp = requests.post(
            GEMINI_URL,
            params={"key": GOOGLE_API_KEY},
            headers={"Content-Type": "application/json"},
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {
                    "temperature": temperature,
                    "responseMimeType": "application/json",
                },
            },
            timeout=60,
        )
        if resp.status_code != 200:
            print(f"[Gemini] HTTP {resp.status_code}: {resp.text[:200]}")
            return None
        return resp.json()["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        print(f"[Gemini] error: {e}")
        return None


def _ai_call(prompt: str, temperature: float = 0.4) -> tuple[str | None, str | None]:
    """Try Groq first, fall back to Gemini. Returns (text, provider)."""
    raw = _groq_call(prompt, temperature)
    if raw:
        return raw, "groq"
    raw = _gemini_call(prompt, temperature)
    if raw:
        return raw, "gemini"
    return None, None


def _extract_json(text: str):
    if not text:
        return None
    try:
        return json.loads(text)
    except Exception:
        pass
    match = re.search(r"(\{.*\}|\[.*\])", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except Exception:
            return None
    return None


def has_api_key() -> bool:
    return bool(GROQ_API_KEY or GOOGLE_API_KEY)


def active_provider() -> str:
    if GROQ_API_KEY:
        return "Groq (Llama 3.3 70B)"
    if GOOGLE_API_KEY:
        return "Google Gemini"
    return "Local DB only"


# ---------------------------------------------------------------------------
# Single food analysis
# ---------------------------------------------------------------------------
def _suggestions_for(nut: dict) -> list[str]:
    tips = []
    if nut["calories"] > 400:
        tips.append("⚖️ High in calories — pair with light sides or smaller portions.")
    if nut["protein"] >= 20:
        tips.append("💪 Excellent protein source — great for muscle recovery.")
    elif nut["protein"] < 5:
        tips.append("🥚 Low protein — add eggs, paneer, tofu, or chicken.")
    if nut["fat"] > 15:
        tips.append("🫒 High fat — balance with vegetables and lean protein.")
    if nut["carbs"] > 40:
        tips.append("🌾 Carb-heavy — pair with protein/fiber to slow digestion.")
    if not tips:
        tips.append("✨ Looks like a balanced choice!")
    tips.append("💧 Drink water — aim for 8 glasses daily.")
    return tips


def _health_score(nut: dict) -> int:
    score = 100
    if nut["calories"] > 500: score -= 25
    elif nut["calories"] > 300: score -= 10
    if nut["fat"] > 20: score -= 20
    elif nut["fat"] > 10: score -= 8
    if nut["protein"] >= 20: score += 10
    elif nut["protein"] < 5: score -= 5
    return max(0, min(100, score))


def analyze(text: str) -> dict:
    food = (text or "").strip().lower()
    if not food:
        return {"error": True, "message": "Please enter a food name."}

    source = "database"
    estimated = False
    nut = None

    prompt = (
        f'Provide nutrition for "{food}" (per typical serving, ~100g unless a '
        f'standard serving is more natural). Respond ONLY as JSON with keys: '
        f'food (string), calories (number, kcal), protein (g), carbs (g), fat (g).'
    )
    raw, provider = _ai_call(prompt, temperature=0.2)
    parsed = _extract_json(raw) if raw else None
    if isinstance(parsed, dict) and "calories" in parsed:
        try:
            nut = {
                "calories": float(parsed.get("calories", 0)),
                "protein":  float(parsed.get("protein",  0)),
                "carbs":    float(parsed.get("carbs",    0)),
                "fat":      float(parsed.get("fat",      0)),
            }
            food = str(parsed.get("food", food)).strip() or food
            source = provider or "ai"
        except Exception:
            nut = None

    if nut is None:
        if food in NUTRITION_DB:
            nut = dict(NUTRITION_DB[food])
        else:
            match = next((k for k in NUTRITION_DB if k in food or food in k), None)
            if match:
                nut = dict(NUTRITION_DB[match])
                food = match
            else:
                nut = {"calories": 200, "protein": 8, "carbs": 25, "fat": 7}
                estimated = True

    return {
        "food": food,
        "calories": nut["calories"],
        "protein":  nut["protein"],
        "carbs":    nut["carbs"],
        "fat":      nut["fat"],
        "health_score": _health_score(nut),
        "suggestions": _suggestions_for(nut),
        "source": source,
        "estimated": estimated,
    }


# ---------------------------------------------------------------------------
# Weekly meal planner
# ---------------------------------------------------------------------------
def plan_week(prefs: dict) -> dict:
    if not has_api_key():
        return {
            "error": True,
            "message": (
                "No AI key found. Add GROQ_API_KEY (recommended) or GOOGLE_API_KEY "
                "in Hugging Face Space → Settings → Variables and secrets. "
                "Get a free Groq key at https://console.groq.com/keys"
            ),
        }

    goal_map = {
        "weight_loss": "weight loss (calorie deficit, high protein, high fiber)",
        "weight_gain": "weight gain / muscle building (calorie surplus, high protein, complex carbs)",
        "maintain":    "weight maintenance (balanced macros)",
    }
    goal_desc = goal_map.get(prefs.get("goal", "maintain"), "balanced healthy eating")

    target_kcal = prefs.get("target_kcal") or (
        1700 if prefs.get("goal") == "weight_loss"
        else 2800 if prefs.get("goal") == "weight_gain"
        else 2200
    )

    prompt = f"""Build a personalized 7-day meal plan.

USER PROFILE:
- Goal: {goal_desc}
- Daily calorie target: ~{target_kcal} kcal
- Diet: {prefs.get('diet', 'no restriction')}
- Preferred cuisines: {prefs.get('cuisine') or 'any'}
- Allergies / avoid: {prefs.get('allergies') or 'none'}
- Likes: {prefs.get('likes') or 'none specified'}
- Dislikes: {prefs.get('dislikes') or 'none specified'}

REQUIREMENTS:
- Pick the BEST dishes that match the user's likes and cuisines.
- Respect allergies STRICTLY.
- Hit the calorie target each day (±150 kcal).
- 4 meals per day: breakfast, lunch, snack, dinner.
- Include rough kcal per meal.
- Add a short daily tip.

Respond ONLY as valid JSON in this exact shape:
{{
  "summary": "2-sentence overview of the plan",
  "daily_calories": {target_kcal},
  "days": [
    {{
      "day": "Monday",
      "breakfast": {{"meal": "...", "kcal": 0}},
      "lunch":     {{"meal": "...", "kcal": 0}},
      "snack":     {{"meal": "...", "kcal": 0}},
      "dinner":    {{"meal": "...", "kcal": 0}},
      "total_kcal": 0,
      "tip": "..."
    }}
  ],
  "grocery_list": ["item 1", "item 2"],
  "tips": ["overall tip 1", "overall tip 2", "overall tip 3"]
}}

Generate ALL 7 days: Monday, Tuesday, Wednesday, Thursday, Friday, Saturday, Sunday.
"""

    raw, provider = _ai_call(prompt, temperature=0.7)
    if not raw:
        return {
            "error": True,
            "message": (
                "Could not reach the AI provider. Check your GROQ_API_KEY / "
                "GOOGLE_API_KEY in Space secrets and try again."
            ),
        }

    plan = _extract_json(raw)
    if not isinstance(plan, dict) or "days" not in plan:
        return {
            "error": True,
            "message": "AI returned an unexpected response. Please try again.",
        }

    plan["_provider"] = provider
    return plan
