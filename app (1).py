"""
app.py — NutriLite AI (Streamlit UI)

Premium glass-morphism UI with animated aurora background.
Two features:
    1. Food Analysis (text)
    2. Weekly Meal Planner (weight loss / gain / maintain)

API KEYS — paste in Hugging Face Space → Settings → "Variables and secrets":
    GROQ_API_KEY    (recommended)  → https://console.groq.com/keys
    GOOGLE_API_KEY  (fallback)     → https://aistudio.google.com/app/apikey

The app reads them automatically via os.environ. No code edit required.
"""

import streamlit as st

from ai_module import analyze, plan_week, has_api_key, active_provider
from utils import validate_text, format_nutrition

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="NutriLite AI · Smart Nutrition",
    page_icon="🥗",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ---------------------------------------------------------------------------
# Aesthetic background + premium glass UI
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@500;700&display=swap');

        html, body, [class*="css"]  {
            font-family: 'Plus Jakarta Sans', -apple-system, sans-serif;
        }

        .stApp {
            background:
                radial-gradient(ellipse at 20% 0%, rgba(99, 102, 241, 0.35) 0%, transparent 50%),
                radial-gradient(ellipse at 80% 0%, rgba(236, 72, 153, 0.30) 0%, transparent 50%),
                radial-gradient(ellipse at 50% 100%, rgba(34, 197, 94, 0.30) 0%, transparent 50%),
                radial-gradient(ellipse at 0% 60%, rgba(14, 165, 233, 0.25) 0%, transparent 50%),
                linear-gradient(180deg, #0a0a1f 0%, #0f0f2e 50%, #0a0a1f 100%);
            background-attachment: fixed;
            color: #f1f5f9;
        }

        .stApp::before {
            content: '';
            position: fixed;
            top: -50%; left: -50%;
            width: 200%; height: 200%;
            background:
                radial-gradient(circle at 30% 30%, rgba(168, 85, 247, 0.15), transparent 40%),
                radial-gradient(circle at 70% 70%, rgba(34, 211, 238, 0.15), transparent 40%);
            animation: aurora 20s ease-in-out infinite;
            pointer-events: none;
            z-index: 0;
        }
        @keyframes aurora {
            0%, 100% { transform: rotate(0deg) scale(1); }
            50%      { transform: rotate(180deg) scale(1.2); }
        }

        .orb {
            position: fixed;
            font-size: 3rem;
            opacity: 0.12;
            pointer-events: none;
            z-index: 0;
            filter: blur(0.5px);
            animation: float 14s ease-in-out infinite;
        }
        .orb.o1 { top: 12%; left: 5%;  animation-delay: 0s; }
        .orb.o2 { top: 22%; right: 6%; animation-delay: 3s; font-size: 4rem; }
        .orb.o3 { bottom: 18%; left: 8%; animation-delay: 6s; font-size: 3.5rem; }
        .orb.o4 { bottom: 10%; right: 10%; animation-delay: 9s; }
        .orb.o5 { top: 50%; left: 50%; animation-delay: 4s; font-size: 2.5rem; }
        @keyframes float {
            0%, 100% { transform: translateY(0) translateX(0) rotate(0deg); }
            33%      { transform: translateY(-30px) translateX(15px) rotate(8deg); }
            66%      { transform: translateY(20px) translateX(-15px) rotate(-8deg); }
        }

        .block-container {
            background: rgba(15, 15, 35, 0.55);
            backdrop-filter: blur(24px) saturate(180%);
            -webkit-backdrop-filter: blur(24px) saturate(180%);
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 24px;
            padding: 2.5rem 2.5rem 3rem 2.5rem !important;
            margin-top: 2rem;
            box-shadow:
                0 20px 60px rgba(0, 0, 0, 0.4),
                inset 0 1px 0 rgba(255, 255, 255, 0.1);
            position: relative;
            z-index: 1;
            max-width: 820px !important;
        }

        .hero-title {
            font-family: 'Space Grotesk', sans-serif;
            font-size: 3rem;
            font-weight: 700;
            letter-spacing: -0.03em;
            margin: 0;
            background: linear-gradient(135deg, #a78bfa 0%, #ec4899 50%, #22d3ee 100%);
            background-size: 200% 200%;
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            animation: shimmer 6s ease infinite;
        }
        @keyframes shimmer {
            0%, 100% { background-position: 0% 50%; }
            50%      { background-position: 100% 50%; }
        }
        .hero-sub {
            color: #94a3b8;
            font-size: 1.05rem;
            margin: 0.4rem 0 1.8rem 0;
            font-weight: 400;
        }
        .badge-row { display: flex; gap: 0.5rem; flex-wrap: wrap; margin-bottom: 1.5rem; }
        .pill {
            display: inline-flex; align-items: center; gap: 0.4rem;
            padding: 0.35rem 0.85rem;
            background: rgba(255,255,255,0.06);
            border: 1px solid rgba(255,255,255,0.1);
            border-radius: 999px;
            font-size: 0.78rem;
            color: #cbd5e1;
            font-weight: 500;
        }
        .pill .dot {
            width: 6px; height: 6px; border-radius: 50%;
            background: #22c55e;
            box-shadow: 0 0 8px #22c55e;
        }

        /* === INPUTS — WHITE BACKGROUND, BLACK TEXT (high contrast) === */
        .stTextInput input,
        .stTextArea textarea,
        .stNumberInput input,
        [data-baseweb="input"] input,
        [data-baseweb="textarea"] textarea {
            background: #ffffff !important;
            color: #0f172a !important;
            border: 1px solid rgba(255,255,255,0.2) !important;
            border-radius: 12px !important;
            font-weight: 500 !important;
            caret-color: #0f172a !important;
        }
        .stTextInput input::placeholder,
        .stTextArea textarea::placeholder {
            color: #64748b !important;
            opacity: 1 !important;
        }
        .stTextInput input:focus,
        .stTextArea textarea:focus {
            border-color: #a78bfa !important;
            box-shadow: 0 0 0 3px rgba(167,139,250,0.25) !important;
        }

        /* Selectbox — keep readable */
        .stSelectbox [data-baseweb="select"] > div {
            background: #ffffff !important;
            color: #0f172a !important;
            border-radius: 12px !important;
        }
        .stSelectbox [data-baseweb="select"] * {
            color: #0f172a !important;
        }

        /* Labels above inputs */
        .stTextInput label, .stTextArea label,
        .stSelectbox label, .stNumberInput label,
        .stRadio label {
            color: #e2e8f0 !important;
            font-weight: 600 !important;
        }

        /* Tabs */
        .stTabs [data-baseweb="tab-list"] {
            gap: 0.5rem;
            background: rgba(255,255,255,0.04);
            padding: 0.3rem;
            border-radius: 12px;
            border: 1px solid rgba(255,255,255,0.08);
        }
        .stTabs [data-baseweb="tab"] {
            background: transparent;
            border-radius: 9px;
            color: #94a3b8;
            padding: 0.6rem 1.2rem;
            font-weight: 600;
        }
        .stTabs [aria-selected="true"] {
            background: linear-gradient(135deg, rgba(139,92,246,0.3), rgba(236,72,153,0.3)) !important;
            color: #fff !important;
        }

        .stButton button {
            background: rgba(255,255,255,0.06);
            border: 1px solid rgba(255,255,255,0.12);
            color: #e2e8f0;
            border-radius: 10px;
            font-weight: 500;
            transition: all 0.2s ease;
        }
        .stButton button:hover {
            background: rgba(255,255,255,0.12);
            border-color: rgba(255,255,255,0.25);
            transform: translateY(-1px);
        }
        .stButton button[kind="primary"] {
            background: linear-gradient(135deg, #8b5cf6 0%, #ec4899 100%);
            border: none;
            color: white;
            font-weight: 600;
            font-size: 1rem;
            padding: 0.75rem 1.5rem;
            box-shadow: 0 8px 24px rgba(139, 92, 246, 0.4);
        }
        .stButton button[kind="primary"]:hover {
            transform: translateY(-2px);
            box-shadow: 0 12px 32px rgba(139, 92, 246, 0.55);
        }

        .food-name {
            font-family: 'Space Grotesk', sans-serif;
            font-size: 1.6rem; font-weight: 700;
            color: #f1f5f9; margin: 1.5rem 0 0.5rem;
        }
        .score-card {
            padding: 1.5rem; border-radius: 18px; text-align: center;
            color: white; margin: 1rem 0 1.5rem;
            box-shadow: 0 10px 30px rgba(0,0,0,0.3);
            position: relative; overflow: hidden;
        }
        .score-num { font-size: 2.8rem; font-weight: 800; line-height: 1; }
        .score-label { font-size: 0.85rem; opacity: 0.9; letter-spacing: 0.1em;
                       text-transform: uppercase; margin-top: 0.25rem; }

        .macro-grid { display: grid; grid-template-columns: repeat(4, 1fr);
                      gap: 0.75rem; margin: 1rem 0; }
        .macro-card {
            background: rgba(255,255,255,0.05);
            border: 1px solid rgba(255,255,255,0.1);
            border-radius: 14px;
            padding: 1rem 0.5rem;
            text-align: center;
            transition: transform 0.2s;
        }
        .macro-card:hover { transform: translateY(-3px); border-color: rgba(255,255,255,0.2); }
        .macro-icon { font-size: 1.4rem; margin-bottom: 0.3rem; }
        .macro-value { font-size: 1.35rem; font-weight: 700; color: #fff;
                       font-family: 'Space Grotesk', sans-serif; }
        .macro-unit { font-size: 0.75rem; color: #94a3b8; font-weight: 500; }
        .macro-label { font-size: 0.7rem; color: #64748b;
                       text-transform: uppercase; letter-spacing: 0.08em;
                       margin-top: 0.25rem; }

        .tip-card {
            background: rgba(255,255,255,0.04);
            border-left: 3px solid #a78bfa;
            border-radius: 10px;
            padding: 0.85rem 1rem;
            margin-bottom: 0.5rem;
            color: #cbd5e1;
            font-size: 0.95rem;
        }

        /* Day card for meal plan */
        .day-card {
            background: linear-gradient(135deg, rgba(139,92,246,0.08), rgba(236,72,153,0.06));
            border: 1px solid rgba(255,255,255,0.1);
            border-radius: 16px;
            padding: 1.2rem 1.4rem;
            margin-bottom: 1rem;
        }
        .day-title {
            font-family: 'Space Grotesk', sans-serif;
            font-size: 1.25rem; font-weight: 700;
            color: #fff;
            display: flex; justify-content: space-between; align-items: center;
            margin-bottom: 0.8rem;
        }
        .day-kcal {
            font-size: 0.8rem; color: #a78bfa;
            background: rgba(167,139,250,0.15);
            padding: 0.25rem 0.7rem; border-radius: 999px;
            font-weight: 600;
        }
        .meal-row {
            display: flex; justify-content: space-between; gap: 1rem;
            padding: 0.55rem 0;
            border-bottom: 1px dashed rgba(255,255,255,0.07);
            color: #e2e8f0; font-size: 0.95rem;
        }
        .meal-row:last-of-type { border-bottom: none; }
        .meal-label {
            color: #94a3b8; font-weight: 600; font-size: 0.78rem;
            text-transform: uppercase; letter-spacing: 0.08em;
            min-width: 90px;
        }
        .meal-text { flex: 1; }
        .meal-kcal { color: #f59e0b; font-weight: 600; font-size: 0.85rem; }
        .day-tip {
            margin-top: 0.7rem;
            background: rgba(255,255,255,0.04);
            border-left: 3px solid #22d3ee;
            padding: 0.6rem 0.85rem;
            border-radius: 8px;
            font-size: 0.88rem;
            color: #cbd5e1;
        }

        .footer {
            text-align: center; color: #64748b; font-size: 0.8rem;
            margin-top: 2rem; padding-top: 1.5rem;
            border-top: 1px solid rgba(255,255,255,0.06);
        }

        #MainMenu, footer, header { visibility: hidden; }
    </style>

    <div class="orb o1">🥑</div>
    <div class="orb o2">🍅</div>
    <div class="orb o3">🥦</div>
    <div class="orb o4">🍓</div>
    <div class="orb o5">🍋</div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Hero
# ---------------------------------------------------------------------------
st.markdown('<h1 class="hero-title">NutriLite AI</h1>', unsafe_allow_html=True)
st.markdown(
    '<p class="hero-sub">Smart nutrition + personalized weekly meal plans, '
    'powered by AI.</p>',
    unsafe_allow_html=True,
)

provider_label = active_provider()
st.markdown(
    f'<div class="badge-row">'
    f'<span class="pill"><span class="dot"></span> Live</span>'
    f'<span class="pill">⚡ {provider_label}</span>'
    f'<span class="pill">📅 Weekly Planner</span>'
    f'<span class="pill">🔒 Private</span>'
    f'</div>',
    unsafe_allow_html=True,
)

if not has_api_key():
    st.warning(
        "⚠️ No AI key detected. Add **GROQ_API_KEY** (recommended) or "
        "**GOOGLE_API_KEY** in Hugging Face → Settings → *Variables and secrets*. "
        "Free Groq key: https://console.groq.com/keys"
    )

# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------
tab_food, tab_plan = st.tabs(["🍽️  Food Analysis", "📅  Weekly Meal Planner"])

# ===========================================================================
# TAB 1 — Food analysis
# ===========================================================================
SAMPLES = ["chicken biryani", "pizza", "grilled chicken", "french fries", "salad"]

with tab_food:
    st.caption("✨ Quick samples — tap to try")
    sample_cols = st.columns(len(SAMPLES))
    for col, sample in zip(sample_cols, SAMPLES):
        if col.button(sample, key=f"sample_{sample}", use_container_width=True):
            st.session_state["text_input"] = sample
            st.rerun()

    text_input = st.text_input(
        "Food name",
        key="text_input",
        placeholder="e.g., chicken biryani, sushi, avocado toast...",
        label_visibility="collapsed",
    )

    st.write("")
    analyze_btn = st.button("🔍  Analyze Nutrition", type="primary",
                            use_container_width=True, key="analyze_btn")

    def render_food_result(result: dict):
        pretty = format_nutrition(result)
        score = result["health_score"]

        if score >= 75:
            gradient = "linear-gradient(135deg, #10b981 0%, #059669 100%)"
            verdict = "Excellent"
        elif score >= 50:
            gradient = "linear-gradient(135deg, #f59e0b 0%, #f97316 100%)"
            verdict = "Moderate"
        else:
            gradient = "linear-gradient(135deg, #ef4444 0%, #dc2626 100%)"
            verdict = "Indulgent"

        st.markdown(f'<div class="food-name">🍽️ {pretty["food"]}</div>',
                    unsafe_allow_html=True)

        src = result.get("source", "")
        if src == "groq":
            st.caption("⚡ Analyzed by Groq (Llama 3.3 70B)")
        elif src == "gemini":
            st.caption("✨ Analyzed by Google Gemini")
        elif result.get("estimated"):
            st.caption("ℹ️ Estimated values (not in built-in DB)")
        else:
            st.caption("📊 From built-in nutrition database")

        st.markdown(
            f'<div class="score-card" style="background:{gradient};">'
            f'<div class="score-num">{score}<span style="font-size:1.2rem;opacity:0.7;">/100</span></div>'
            f'<div class="score-label">Health Score · {verdict}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            '<div class="macro-grid">'
            f'<div class="macro-card"><div class="macro-icon">🔥</div>'
            f'<div class="macro-value">{pretty["calories"]}<span class="macro-unit"> kcal</span></div>'
            f'<div class="macro-label">Calories</div></div>'
            f'<div class="macro-card"><div class="macro-icon">💪</div>'
            f'<div class="macro-value">{pretty["protein"]}<span class="macro-unit">g</span></div>'
            f'<div class="macro-label">Protein</div></div>'
            f'<div class="macro-card"><div class="macro-icon">🌾</div>'
            f'<div class="macro-value">{pretty["carbs"]}<span class="macro-unit">g</span></div>'
            f'<div class="macro-label">Carbs</div></div>'
            f'<div class="macro-card"><div class="macro-icon">🥑</div>'
            f'<div class="macro-value">{pretty["fat"]}<span class="macro-unit">g</span></div>'
            f'<div class="macro-label">Fat</div></div>'
            '</div>',
            unsafe_allow_html=True,
        )

        st.markdown("##### 💡 Smart Suggestions")
        for tip in result["suggestions"]:
            st.markdown(f'<div class="tip-card">{tip}</div>', unsafe_allow_html=True)

    if analyze_btn:
        if not (text_input and text_input.strip()):
            st.warning("⚠️  Please enter a food name.")
        else:
            ok, cleaned = validate_text(text_input)
            if not ok:
                st.error(cleaned)
            else:
                with st.spinner("🤖 Analyzing nutrition..."):
                    result = analyze(cleaned)
                if result.get("error"):
                    st.error(result.get("message", "Something went wrong."))
                else:
                    render_food_result(result)


# ===========================================================================
# TAB 2 — Weekly meal planner
# ===========================================================================
with tab_plan:
    st.markdown(
        "<p style='color:#cbd5e1; margin-top:0.5rem;'>"
        "Tell us your goals and preferences — our AI will build the best "
        "<b>7-day meal plan</b> for you."
        "</p>",
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns(2)
    with col1:
        goal_label = st.selectbox(
            "🎯 Goal",
            ["Weight Loss", "Weight Gain / Muscle", "Maintain Weight"],
            index=0,
        )
    with col2:
        diet = st.selectbox(
            "🥗 Diet preference",
            ["No restriction", "Vegetarian", "Vegan", "Eggetarian", "Non-vegetarian"],
            index=0,
        )

    col3, col4 = st.columns(2)
    with col3:
        cuisine = st.text_input(
            "🌍 Preferred cuisines",
            placeholder="e.g., Indian, Mediterranean, Italian",
        )
    with col4:
        target_kcal = st.number_input(
            "🔥 Daily kcal target (optional)",
            min_value=0, max_value=5000, value=0, step=50,
            help="Leave 0 to auto-pick based on goal.",
        )

    likes = st.text_input(
        "❤️ Foods you LOVE",
        placeholder="e.g., paneer, oats, eggs, chicken, dal, fruits",
    )
    dislikes = st.text_input(
        "🚫 Foods you DISLIKE",
        placeholder="e.g., mushrooms, seafood, bitter gourd",
    )
    allergies = st.text_input(
        "⚠️ Allergies / strict avoid",
        placeholder="e.g., peanuts, lactose, gluten",
    )

    st.write("")
    plan_btn = st.button("✨  Generate My 7-Day Plan",
                         type="primary", use_container_width=True, key="plan_btn")

    GOAL_KEY = {
        "Weight Loss": "weight_loss",
        "Weight Gain / Muscle": "weight_gain",
        "Maintain Weight": "maintain",
    }

    def render_plan(plan: dict):
        provider = plan.get("_provider")
        if provider == "groq":
            st.caption("⚡ Plan generated by Groq (Llama 3.3 70B)")
        elif provider == "gemini":
            st.caption("✨ Plan generated by Google Gemini")

        if plan.get("summary"):
            st.markdown(
                f'<div class="tip-card" style="border-left-color:#ec4899; '
                f'font-size:1rem; padding:1rem 1.2rem;">'
                f'📝 {plan["summary"]}</div>',
                unsafe_allow_html=True,
            )

        if plan.get("daily_calories"):
            st.markdown(
                f'<div class="score-card" style="background:linear-gradient(135deg,#8b5cf6,#ec4899);">'
                f'<div class="score-num">{int(plan["daily_calories"])}<span style="font-size:1.2rem;opacity:0.7;"> kcal</span></div>'
                f'<div class="score-label">Daily Target</div></div>',
                unsafe_allow_html=True,
            )

        for d in plan.get("days", []):
            day_name = d.get("day", "Day")
            total = d.get("total_kcal", "")
            total_html = f'<span class="day-kcal">{int(total)} kcal</span>' if total else ''
            rows = []
            for slot, icon in [("breakfast", "🌅"), ("lunch", "☀️"),
                               ("snack", "🥤"), ("dinner", "🌙")]:
                m = d.get(slot, {}) or {}
                meal = m.get("meal", "—")
                kcal = m.get("kcal", "")
                kcal_html = f'<span class="meal-kcal">{int(kcal)} kcal</span>' if kcal else ''
                rows.append(
                    f'<div class="meal-row">'
                    f'<span class="meal-label">{icon} {slot}</span>'
                    f'<span class="meal-text">{meal}</span>'
                    f'{kcal_html}</div>'
                )
            tip_html = (
                f'<div class="day-tip">💡 {d["tip"]}</div>' if d.get("tip") else ''
            )
            st.markdown(
                f'<div class="day-card">'
                f'<div class="day-title">{day_name}{total_html}</div>'
                f'{"".join(rows)}{tip_html}'
                f'</div>',
                unsafe_allow_html=True,
            )

        if plan.get("grocery_list"):
            st.markdown("##### 🛒 Grocery List")
            cols = st.columns(2)
            items = plan["grocery_list"]
            half = (len(items) + 1) // 2
            for col, group in zip(cols, [items[:half], items[half:]]):
                with col:
                    for it in group:
                        st.markdown(f'<div class="tip-card">• {it}</div>',
                                    unsafe_allow_html=True)

        if plan.get("tips"):
            st.markdown("##### 🌟 Overall Tips")
            for t in plan["tips"]:
                st.markdown(f'<div class="tip-card">{t}</div>',
                            unsafe_allow_html=True)

    if plan_btn:
        prefs = {
            "goal":        GOAL_KEY[goal_label],
            "diet":        diet,
            "cuisine":     cuisine,
            "allergies":   allergies,
            "likes":       likes,
            "dislikes":    dislikes,
            "target_kcal": int(target_kcal) if target_kcal else None,
        }
        with st.spinner("👨‍🍳 Crafting your personalized 7-day plan..."):
            plan = plan_week(prefs)
        if plan.get("error"):
            st.error(plan.get("message", "Could not generate plan."))
        else:
            render_plan(plan)


st.markdown(
    '<div class="footer">Built with Streamlit · Powered by Groq + Gemini<br>'
    'Educational use only — not medical advice.</div>',
    unsafe_allow_html=True,
)
