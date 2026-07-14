import json
import re
import streamlit as st
from groq import Groq
from modules.analysis import get_analysis_for_business, get_sentiment_summary

GROQ_API_KEY = "Your API Key Here"
MODEL_ID     = "llama-3.1-8b-instant"

# ── Updated prompt: asks the LLM for structured JSON output ──────────────────
PROMPT_TEMPLATE = """Act as a business consultant for a Malaysian SME. Based on this customer feedback analysis:

{data_summary}

Return EXACTLY 3 actionable recommendations as a JSON array and nothing else — no prose before or after.
Each element must have these four keys:
  "title"    – a short 3-5 word action phrase
  "detail"   – 1-2 sentences explaining the recommendation
  "aspect"   – one of: "Pricing", "Delivery", "Staff", "General"
  "priority" – one of: "High", "Medium", "Low"

Example format (do not copy the content, only the structure):
[
  {{"title": "Lower Delivery Fees", "detail": "Offer free shipping above RM50 to reduce cart abandonment.", "aspect": "Delivery", "priority": "High"}},
  {{"title": "Train Frontline Staff", "detail": "Run monthly service workshops to improve customer interactions.", "aspect": "Staff", "priority": "Medium"}},
  {{"title": "Review Price Points", "detail": "Benchmark prices against competitors quarterly.", "aspect": "Pricing", "priority": "Low"}}
]"""


# ── Hardcoded fallback cards (used when the API is unavailable) ───────────────
_FALLBACK_RECS = [
    {
        "title":    "Address Service Quality",
        "detail":   "Focus on the most common negative feedback themes around service quality and delivery times.",
        "aspect":   "Delivery",
        "priority": "High",
    },
    {
        "title":    "Review Pricing Strategy",
        "detail":   "Reassess your pricing based on customer price-sensitivity signals in recent feedback.",
        "aspect":   "Pricing",
        "priority": "Medium",
    },
    {
        "title":    "Invest in Staff Training",
        "detail":   "Run targeted workshops to improve customer-facing interactions and attitude.",
        "aspect":   "Staff",
        "priority": "Low",
    },
]

# ── Per-aspect visual configuration ──────────────────────────────────────────
# Colours are harmonised with the palette already used in theme.py
# (Owner gold → purple accent, Employee teal → teal, Guest blue → blue).
_ASPECT_STYLE = {
    "Pricing":  {"border": "#7C3AED", "bg": "#F5F3FF", "icon": "💰"},
    "Delivery": {"border": "#3B82F6", "bg": "#EFF6FF", "icon": "🚚"},
    "Staff":    {"border": "#00ADB5", "bg": "#F0FDFA", "icon": "🧑‍💼"},
    "General":  {"border": "#6B7280", "bg": "#F9FAFB", "icon": "📝"},
}

_PRIORITY_STYLE = {
    "High":   {"bg": "#FEE2E2", "color": "#B91C1C", "label": "🔴 High"},
    "Medium": {"bg": "#FEF3C7", "color": "#92400E", "label": "🟡 Medium"},
    "Low":    {"bg": "#D1FAE5", "color": "#065F46", "label": "🟢 Low"},
}


def _build_summary(df) -> str:
    """Build the plain-text data summary that is sent to the LLM. Unchanged."""
    if df.empty:
        return "No data available."
    summary = get_sentiment_summary(df)
    total = sum(summary.values())
    aspect_counts = df.groupby(["aspect", "sentiment"]).size().reset_index(name="count")
    lines = [
        f"Total feedback: {total}",
        f"Positive: {summary['Positive']} ({round(summary['Positive']/total*100,1) if total else 0}%)",
        f"Negative: {summary['Negative']} ({round(summary['Negative']/total*100,1) if total else 0}%)",
        f"Neutral:  {summary['Neutral']} ({round(summary['Neutral']/total*100,1) if total else 0}%)",
        "",
        "Breakdown by aspect:",
    ]
    for _, row in aspect_counts.iterrows():
        lines.append(f"  {row['aspect']} – {row['sentiment']}: {row['count']}")

    # Add sample negative feedback for extra context
    neg_samples = df[df["sentiment"] == "Negative"]["cleanedText"].dropna().head(5).tolist()
    if neg_samples:
        lines.append("\nSample negative feedback:")
        for i, s in enumerate(neg_samples, 1):
            lines.append(f"  {i}. {s}")
    return "\n".join(lines)


def _parse_recommendations(raw_text: str):
    """
    Safely parse a JSON array of recommendation objects from the LLM response.

    Strips markdown code fences (```json ... ```) if present, then attempts
    json.loads(). Returns a list of dicts on success, or None on any failure
    — callers must handle the None case gracefully.
    """
    cleaned = re.sub(r"```(?:json)?\s*", "", raw_text).strip()
    # Also strip trailing fence
    cleaned = cleaned.rstrip("`").strip()
    try:
        data = json.loads(cleaned)
        if isinstance(data, list) and len(data) > 0:
            return data
    except (json.JSONDecodeError, ValueError):
        pass
    return None


def _render_rec_cards(recs: list) -> None:
    """
    Render a list of recommendation dicts as styled inline-HTML cards
    laid out side-by-side using st.columns().
    """
    cols = st.columns(len(recs))
    for col, rec in zip(cols, recs):
        aspect   = rec.get("aspect",   "General")
        priority = rec.get("priority", "Medium")
        title    = rec.get("title",    "Recommendation")
        detail   = rec.get("detail",   "")

        asp = _ASPECT_STYLE.get(aspect, _ASPECT_STYLE["General"])
        pri = _PRIORITY_STYLE.get(priority, _PRIORITY_STYLE["Medium"])

        card_html = f"""
        <div style="
            background:{asp['bg']};
            border-left:5px solid {asp['border']};
            border-radius:12px;
            padding:1.2rem 1.1rem 1.1rem 1.1rem;
            box-shadow:0 2px 12px rgba(0,0,0,0.07);
            height:100%;
        ">
            <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:0.65rem;">
                <span style="font-size:1.3rem;line-height:1;">{asp['icon']}</span>
                <span style="
                    background:{pri['bg']};
                    color:{pri['color']};
                    font-size:0.72rem;
                    font-weight:700;
                    padding:0.2rem 0.55rem;
                    border-radius:999px;
                    letter-spacing:0.03em;
                ">{pri['label']}</span>
            </div>
            <div style="
                font-size:0.7rem;
                font-weight:600;
                text-transform:uppercase;
                letter-spacing:0.07em;
                color:{asp['border']};
                margin-bottom:0.35rem;
            ">{aspect}</div>
            <div style="
                font-size:0.98rem;
                font-weight:700;
                color:#111827;
                margin-bottom:0.55rem;
                line-height:1.3;
            ">{title}</div>
            <div style="
                font-size:0.85rem;
                color:#4B5563;
                line-height:1.55;
            ">{detail}</div>
        </div>
        """
        col.markdown(card_html, unsafe_allow_html=True)


def show_insights_page():
    st.markdown("""
        <h2 style='color:#7C3AED;font-weight:800;'>AI Insights</h2>
        <p style='color:#6B7280;'>Powered by Groq &amp; LLaMA 3.1 — get actionable recommendations based on your customer feedback.</p>
    """, unsafe_allow_html=True)

    business_id = st.session_state.get("businessID")
    df = get_analysis_for_business(business_id)

    if df.empty:
        st.info("📭 No feedback data available. Ask employees to upload feedback data first.")
        return

    summary_text = _build_summary(df)

    # ── Transparency expander — kept exactly as before ────────────────────────
    with st.expander("Data Summary Sent to LLaMA 3.1"):
        st.code(summary_text, language="text")

    st.markdown("---")
    if st.button("✨ Generate AI Recommendations", type="primary", use_container_width=True):
        with st.spinner("🤖 Consulting Groq AI…"):
            try:
                client = Groq(api_key=GROQ_API_KEY)
                prompt = PROMPT_TEMPLATE.format(data_summary=summary_text)

                # ── Groq API call — unchanged ─────────────────────────────────
                response = client.chat.completions.create(
                    model=MODEL_ID,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.7,
                    max_tokens=1024,
                )
                insights_text = response.choices[0].message.content

                # ── Outer gradient wrapper (same visual style as before) ───────
                st.markdown("""
                    <div style='background:linear-gradient(135deg,#D4AF3711,#F59E0B11);
                                border:1px solid #D4AF3744;border-radius:16px;padding:1.5rem 2rem;
                                margin-top:1rem;'>
                        <div style='color:#92400E;font-weight:700;font-size:1.1rem;
                                    margin-bottom:1rem;'>✨ AI Recommendations (LLaMA 3.1)</div>
                """, unsafe_allow_html=True)

                # ── Try structured JSON; fall back to raw text ────────────────
                recs = _parse_recommendations(insights_text)
                if recs is not None:
                    _render_rec_cards(recs)
                else:
                    # Parsing failed — display raw LLM text exactly as before
                    st.markdown(insights_text)

                st.markdown("</div>", unsafe_allow_html=True)

            except Exception as e:
                st.warning(
                    "⚠️ AI Insights are currently unavailable. "
                    "Please check your Groq API key or internet connection.\n\n"
                    f"Error: {e}"
                )
                # ── Fallback cards — same visual treatment as live-AI cards ───
                st.markdown("""
                    <div style='background:linear-gradient(135deg,#FEF3C711,#F59E0B11);
                                border:1px solid #F59E0B44;border-radius:16px;padding:1.5rem 2rem;
                                margin-top:1rem;'>
                        <div style='color:#92400E;font-weight:700;font-size:1.1rem;
                                    margin-bottom:1rem;'>📋 Fallback Recommendations</div>
                """, unsafe_allow_html=True)
                _render_rec_cards(_FALLBACK_RECS)
                st.markdown("</div>", unsafe_allow_html=True)
