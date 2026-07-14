import pandas as pd
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from database.db_connection import execute_query
from modules.cleaning import detect_aspect

_analyzer = SentimentIntensityAnalyzer()

# ─────────────────────────────────────────────────────────────────────────────
# Custom Lexicon Injection
# ─────────────────────────────────────────────────────────────────────────────
custom_words = {
    # Malay Negative
    "lambat": -2.0,
    "mahal": -2.0,
    "teruk": -3.0,
    "kotor": -2.5,
    "bising": -1.5,
    "rosak": -2.5,
    "hampa": -2.0,

    # Malay Positive
    "sedap": 2.5,
    "terbaik": 3.0,
    "bagus": 2.0,
    "cepat": 2.0,
    "mesra": 2.0,
    "bersih": 2.0,
    "murah": 1.5,

    # English Context Fixes
    "spilled": -2.0,
    "squashed": -2.0,
    "expensive": -2.0,
    "costly": -2.0,
    "rip-off": -3.0,
    "average": 0.0,
    "okay": 0.5,
}

# Update VADER's internal dictionary with our new words
_analyzer.lexicon.update(custom_words)

# ─────────────────────────────────────────────────────────────────────────────
# Sentiment classification
# ─────────────────────────────────────────────────────────────────────────────
def classify_sentiment(compound: float) -> str:
    # Stricter thresholds to prevent mild words from triggering too easily
    if compound >= 0.15:
        return "Positive"
    elif compound <= -0.15:
        return "Negative"
    return "Neutral"


# ─────────────────────────────────────────────────────────────────────────────
# Main analysis runner
# ─────────────────────────────────────────────────────────────────────────────

def run_analysis(df: pd.DataFrame, feedback_col: str, file_id: int) -> bool:
    """
    Run VADER sentiment + aspect detection on every row of df and
    persist results in the AnalysisResult table.
    Returns True on success, False on error.
    """
    try:
        records = []
        for _, row in df.iterrows():
            raw_text = str(row[feedback_col])
            cleaned_text = raw_text.strip()
            scores = _analyzer.polarity_scores(cleaned_text)
            sentiment = classify_sentiment(scores["compound"])
            aspect = detect_aspect(cleaned_text)
            records.append((file_id, raw_text, cleaned_text, sentiment, aspect))

        # Bulk insert
        import mysql.connector
        from database.db_connection import get_connection
        conn = get_connection()
        if not conn:
            return False
        cursor = conn.cursor()
        cursor.executemany(
            "INSERT INTO AnalysisResult (fileID, rawText, cleanedText, sentiment, aspect) VALUES (%s, %s, %s, %s, %s)",
            records
        )
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        import streamlit as st
        st.error(f"❌ Analysis error: {e}")
        return False


# ─────────────────────────────────────────────────────────────────────────────
# Fetch helpers for dashboard / report
# ─────────────────────────────────────────────────────────────────────────────

def get_analysis_for_user(user_id: int) -> pd.DataFrame:
    """Return all AnalysisResult rows belonging to a user's uploaded files."""
    rows = execute_query(
        """
        SELECT ar.*, ff.fileName, ff.uploadDate
        FROM AnalysisResult ar
        JOIN FeedbackFile ff ON ar.fileID = ff.fileID
        WHERE ff.userID = %s
        """,
        (user_id,),
        fetch=True
    )
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows)


def get_analysis_for_business(business_id: int) -> pd.DataFrame:
    """Return all AnalysisResult rows for every employee in a business."""
    rows = execute_query(
        """
        SELECT ar.*, ff.fileName, ff.uploadDate, u.name AS employeeName
        FROM AnalysisResult ar
        JOIN FeedbackFile ff ON ar.fileID = ff.fileID
        JOIN User u ON ff.userID = u.userID
        WHERE u.businessID = %s
        """,
        (business_id,),
        fetch=True
    )
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows)


def get_sentiment_summary(df: pd.DataFrame) -> dict:
    """Return counts of each sentiment label."""
    if df.empty or "sentiment" not in df.columns:
        return {"Positive": 0, "Negative": 0, "Neutral": 0}
    counts = df["sentiment"].value_counts().to_dict()
    return {
        "Positive": counts.get("Positive", 0),
        "Negative": counts.get("Negative", 0),
        "Neutral": counts.get("Neutral", 0),
    }


def get_analysis_for_file(file_id: int) -> dict:
    """
    Retrieve aggregated sentiment data for a specific uploaded file (report).

    Queries the AnalysisResult table filtered by the given fileID, joined with
    FeedbackFile to confirm the file exists. Returns a dictionary containing:

      - total_reviews   (int)  : total number of feedback rows for this file
      - positive_count  (int)  : number of Positive rows
      - negative_count  (int)  : number of Negative rows
      - neutral_count   (int)  : number of Neutral rows
      - positive_pct    (float): percentage of Positive reviews (0–100)
      - negative_pct    (float): percentage of Negative reviews (0–100)
      - neutral_pct     (float): percentage of Neutral reviews  (0–100)
      - aspect_breakdown (dict): nested dict keyed by aspect name
                                 (Pricing, Delivery, Staff) with per-sentiment
                                 counts and totals, e.g.
                                 {
                                   "Pricing": {
                                       "Positive": 3, "Negative": 1,
                                       "Neutral": 2, "total": 6
                                   },
                                   ...
                                 }
      - file_name       (str)  : fileName from FeedbackFile for this fileID
      - file_id         (int)  : the fileID passed in

    Returns an empty dict if the fileID does not exist or no results are found.
    """
    TARGET_ASPECTS = ["Pricing", "Delivery", "Staff"]

    rows = execute_query(
        """
        SELECT ar.sentiment,
               ar.aspect,
               ff.fileName
        FROM   AnalysisResult ar
        JOIN   FeedbackFile   ff ON ar.fileID = ff.fileID
        WHERE  ar.fileID = %s
        """,
        (file_id,),
        fetch=True,
    )

    if not rows:
        print(f"[DEBUG get_analysis_for_file] fileID={file_id} → NO ROWS RETURNED")
        return {}

    # ── Aggregate totals ──────────────────────────────────────────────────────
    total     = len(rows)
    pos_count = sum(1 for r in rows if r["sentiment"] == "Positive")
    neg_count = sum(1 for r in rows if r["sentiment"] == "Negative")
    neu_count = sum(1 for r in rows if r["sentiment"] == "Neutral")

    pos_pct = round(pos_count / total * 100, 1) if total else 0.0
    neg_pct = round(neg_count / total * 100, 1) if total else 0.0
    neu_pct = round(neu_count / total * 100, 1) if total else 0.0

    # ── Aspect breakdown (Pricing, Delivery, Staff only) ─────────────────────
    aspect_breakdown = {
        asp: {"Positive": 0, "Negative": 0, "Neutral": 0, "total": 0}
        for asp in TARGET_ASPECTS
    }

    for r in rows:
        asp = r["aspect"]
        if asp in aspect_breakdown:
            sentiment = r["sentiment"]
            # Only count recognised sentiment labels; never touch the "total" key via this guard
            if sentiment in ("Positive", "Negative", "Neutral"):
                aspect_breakdown[asp][sentiment] += 1
                aspect_breakdown[asp]["total"] += 1

    # ── Debug: print raw values to terminal ──────────────────────────────────
    print(f"\n[DEBUG get_analysis_for_file] ─── fileID={file_id} | fileName={rows[0]['fileName']} ───")
    print(f"  Total rows returned by query : {total}")
    print(f"  Positive count               : {pos_count}  ({pos_pct}%)")
    print(f"  Negative count               : {neg_count}  ({neg_pct}%)")
    print(f"  Neutral  count               : {neu_count}  ({neu_pct}%)")
    for asp in TARGET_ASPECTS:
        ab = aspect_breakdown[asp]
        asp_total = ab['Positive'] + ab['Negative'] + ab['Neutral']
        neg_asp_pct = round(ab['Negative'] / asp_total * 100, 1) if asp_total else 0.0
        print(f"  {asp:<10} → Pos={ab['Positive']} Neg={ab['Negative']} Neu={ab['Neutral']} "
              f"total={asp_total}  Neg%={neg_asp_pct}%")
    print(f"[DEBUG get_analysis_for_file] ───────────────────────────────────────────")

    # ── Return structured result ──────────────────────────────────────────────
    return {
        "file_id":         file_id,
        "file_name":       rows[0]["fileName"],
        "total_reviews":   total,
        "positive_count":  pos_count,
        "negative_count":  neg_count,
        "neutral_count":   neu_count,
        "positive_pct":    pos_pct,
        "negative_pct":    neg_pct,
        "neutral_pct":     neu_pct,
        "aspect_breakdown": aspect_breakdown,
    }
