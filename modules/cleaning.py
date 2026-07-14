import pandas as pd
import re


# ─────────────────────────────────────────────────────────────────────────────
# Expanded aspect keyword lists  (Fix 6)
# ─────────────────────────────────────────────────────────────────────────────

ASPECT_KEYWORDS = {
    "Pricing": [
        'price', 'cost', 'expensive', 'cheap', 'value', 'rm', 'harga',
        'mahal', 'murah', 'discount', 'diskaun', 'bayar', 'payment',
        'refund', 'charge', 'fee', 'rate', 'afford', 'worth', 'money',
        'ringgit', 'sen', 'promo', 'offer', 'deal', 'jimat', 'saving',
        'savings', 'budget', 'overcharge', 'overpriced', 'costly',
    ],
    "Delivery": [
        'delivery', 'rider', 'late', 'arrival', 'package', 'spilled',
        'lambat', 'penghantaran', 'shipping', 'courier', 'hantar',
        'sampai', 'tiba', 'delay', 'delayed', 'tracking', 'parcel',
        'pickup', 'dispatch', 'sent', 'receive', 'received', 'transit',
        'logistics', 'ship', 'shipment', 'deliver', 'drop', 'collect',
    ],
    "Staff": [
        'staff', 'service', 'rude', 'friendly', 'waiter', 'attitude',
        'pekerja', 'layanan', 'cashier', 'server', 'worker', 'employee',
        'helpfull', 'helpful', 'assist', 'respond', 'response',
        'reply', 'communication', 'professional', 'unprofessional',
        'manner', 'behaviour', 'behavior', 'smile', 'greeting',
        'welcome', 'ignore', 'ignored', 'slow', 'fast', 'efficient',
        'pelayan', 'kakitangan', 'crew', 'manager', 'supervisor',
    ],
}


# Keywords used to identify the feedback text column by header name
_FEEDBACK_HEADER_KEYWORDS = [
    "feedback", "review", "comment", "opinion", "text",
    "response", "remark", "note", "message", "description",
    "ulasan", "komen", "maklum", "balas",          # Malay equivalents
]


def detect_feedback_column(df: pd.DataFrame) -> str | None:
    """
    Hybrid auto-detection of the feedback text column.

    Strategy (three tiers):
    1. Keyword match – check if any column header contains a known
       feedback-related word (e.g. 'feedback', 'review', 'comment').
    2. Text-length fallback – among all object-dtype columns, pick the
       one with the longest average string length.
    3. Return None – only when the CSV has zero object-dtype columns,
       which triggers the emergency manual-select UI in upload.py.
    """
    # ── Tier 1: keyword scan on column headers ──────────────────────────────
    for col in df.columns:
        col_lower = col.strip().lower().replace(" ", "_")
        for kw in _FEEDBACK_HEADER_KEYWORDS:
            if kw in col_lower:
                return col          # Return original (un-normalised) name

    # ── Tier 2: longest average text length among object columns ────────────
    text_candidates = {}
    for col in df.columns:
        if df[col].dtype == object:
            avg_len = df[col].dropna().astype(str).apply(len).mean()
            if avg_len and avg_len > 0:
                text_candidates[col] = avg_len

    if text_candidates:
        return max(text_candidates, key=text_candidates.get)

    # ── Tier 3: give up – caller will show manual selector ──────────────────
    return None


def clean_dataframe(df: pd.DataFrame, feedback_col: str) -> pd.DataFrame:
    """
    Perform data cleaning steps:
    - Lowercase all column names
    - Drop rows where feedback column is null/empty
    - Strip whitespace from text column
    - Remove duplicate rows based on feedback column
    - Reset index
    """
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    feedback_col = feedback_col.strip().lower().replace(" ", "_")

    df = df.dropna(subset=[feedback_col])
    df[feedback_col] = df[feedback_col].astype(str).str.strip()
    df = df[df[feedback_col] != ""]
    df = df.drop_duplicates(subset=[feedback_col])
    df = df.reset_index(drop=True)
    return df, feedback_col


def detect_aspect(text: str) -> str:
    """
    Return the aspect category for a given feedback text.

    Strategy (Fix 6):
    - Tokenise text by word boundaries (case-insensitive)
    - Count keyword matches per aspect
    - Return the aspect with the highest match count
    - If tie or all zero → 'General'
    """
    text_lower = str(text).lower()
    scores: dict[str, int] = {}

    for aspect, keywords in ASPECT_KEYWORDS.items():
        count = 0
        for kw in keywords:
            # whole-word match so "rm" doesn't fire inside "firmware"
            if re.search(r'\b' + re.escape(kw) + r'\b', text_lower):
                count += 1
        scores[aspect] = count

    best_aspect = max(scores, key=scores.get)
    if scores[best_aspect] == 0:
        return "General"
    return best_aspect
