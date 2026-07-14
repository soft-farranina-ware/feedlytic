

import os
import streamlit as st
import pandas as pd
from datetime import datetime
from fpdf import FPDF
from database.db_connection import execute_query
from modules.analysis import get_analysis_for_user, get_sentiment_summary

# ── Constants ─────────────────────────────────────────────────────────────────
ASPECT_ORDER = ["Pricing", "Delivery", "Staff", "General"]

_HERE       = os.path.dirname(os.path.abspath(__file__))
_ASSETS_DIR = os.path.join(_HERE, "..", "assets")
_FONT_R     = os.path.join(_ASSETS_DIR, "DejaVuSans.ttf")
_FONT_B     = os.path.join(_ASSETS_DIR, "DejaVuSans-Bold.ttf")


# ─────────────────────────────────────────────────────────────────────────────
# PDF class
# ─────────────────────────────────────────────────────────────────────────────

class FeedlyticPDF(FPDF):
    PURPLE      = (124, 58,  237)
    INDIGO      = ( 79, 70,  229)
    DARK        = ( 30, 30,   30)
    GREY        = (107, 114, 128)
    LIGHT_GREY  = (200, 200, 200)
    WHITE       = (255, 255, 255)
    GREEN_FILL  = (209, 250, 229)
    RED_FILL    = (254, 202, 202)
    YELLOW_FILL = (254, 243, 199)
    PURPLE_FILL = (245, 243, 255)

    def __init__(self):
        super().__init__()
        self.add_font("DejaVu", "",  _FONT_R)
        self.add_font("DejaVu", "B", _FONT_B if os.path.exists(_FONT_B) else _FONT_R)
        self.add_font("DejaVu", "I", _FONT_R)

    def header(self):
        self.set_fill_color(*self.PURPLE)
        self.rect(0, 0, 210, 20, "F")
        self.set_font("DejaVu", "B", 14)
        self.set_text_color(*self.WHITE)
        self.set_y(5)
        self.cell(0, 10, "FEEDLYTIC  -  Feedback Analysis Report",
                  align="C", new_x="LMARGIN", new_y="NEXT")
        self.set_font("DejaVu", "", 8)
        self.set_text_color(*self.LIGHT_GREY)
        self.set_y(22)
        self.cell(0, 6, f"Generated: {datetime.now().strftime('%d %B %Y   %H:%M')}",
                  align="C", new_x="LMARGIN", new_y="NEXT")
        self.ln(4)

    def footer(self):
        self.set_y(-14)
        self.set_draw_color(*self.PURPLE)
        self.set_line_width(0.5)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(2)
        self.set_font("DejaVu", "I", 7)
        self.set_text_color(*self.GREY)
        self.cell(0, 6, f"Page {self.page_no()}  |  Confidential - Feedlytic Analytics",
                  align="C")

    def section_title(self, title: str):
        self.ln(3)
        self.set_font("DejaVu", "B", 12)
        self.set_text_color(*self.INDIGO)
        self.cell(0, 9, title, new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(*self.LIGHT_GREY)
        self.set_line_width(0.3)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(3)
        self.set_text_color(*self.DARK)

    def kv_row(self, key: str, value: str):
        self.set_font("DejaVu", "B", 10)
        self.set_text_color(55, 65, 81)
        self.cell(58, 8, key)
        self.set_font("DejaVu", "", 10)
        self.set_text_color(*self.DARK)
        self.cell(0, 8, str(value), new_x="LMARGIN", new_y="NEXT")

    def table_header(self, cols: list, widths: list):
        self.set_font("DejaVu", "B", 10)
        self.set_fill_color(*self.PURPLE)
        self.set_text_color(*self.WHITE)
        self.set_draw_color(*self.PURPLE)
        self.set_line_width(0.2)
        for col, w in zip(cols, widths):
            self.cell(w, 9, col, border=1, fill=True, align="C")
        self.ln()
        self.set_text_color(*self.DARK)
        self.set_draw_color(*self.LIGHT_GREY)

    def table_row(self, values: list, widths: list, fill: bool = False):
        self.set_font("DejaVu", "", 9)
        self.set_fill_color(*self.PURPLE_FILL)
        for val, w in zip(values, widths):
            self.cell(w, 8, str(val)[:60], border=1, fill=fill, align="C")
        self.ln()

    def feedback_row(self, text: str, sentiment: str, aspect: str):
        fill_map = {
            "Positive": self.GREEN_FILL,
            "Negative": self.RED_FILL,
            "Neutral":  self.YELLOW_FILL,
        }
        r, g, b = fill_map.get(sentiment, (240, 240, 240))
        self.set_fill_color(r, g, b)
        self.set_font("DejaVu", "", 8)
        self.set_draw_color(*self.LIGHT_GREY)
        self.cell(24, 7, sentiment, border=1, fill=True, align="C")
        self.cell(22, 7, aspect,    border=1, fill=True, align="C")
        truncated = text[:110] + "..." if len(text) > 110 else text
        self.cell(0,  7, truncated, border=1, fill=True,
                  new_x="LMARGIN", new_y="NEXT")


# ─────────────────────────────────────────────────────────────────────────────

def _generate_pdf(user_id: int, business_name: str, df: pd.DataFrame) -> bytes:
    summary = get_sentiment_summary(df)
    total   = len(df)
    pos_pct = round(summary["Positive"] / total * 100, 1) if total else 0
    neg_pct = round(summary["Negative"] / total * 100, 1) if total else 0
    neu_pct = round(summary["Neutral"]  / total * 100, 1) if total else 0

    pdf = FeedlyticPDF()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()
    pdf.set_font("DejaVu", "", 11)

    pdf.section_title("1.  Business Information")
    pdf.kv_row("Business Name:",           business_name)
    pdf.kv_row("Report Date:",             datetime.now().strftime("%d %B %Y"))
    pdf.kv_row("Total Feedback Analysed:", str(total))
    pdf.ln(4)

    pdf.section_title("2.  Sentiment Summary")
    pdf.table_header(["Category", "Count", "Percentage"], [70, 40, 70])
    for i, (cat, cnt, pct) in enumerate([
        ("Positive", summary["Positive"], f"{pos_pct}%"),
        ("Negative", summary["Negative"], f"{neg_pct}%"),
        ("Neutral",  summary["Neutral"],  f"{neu_pct}%"),
        ("Total",    total,               "100%"),
    ]):
        pdf.table_row([cat, cnt, pct], [70, 40, 70], fill=(i % 2 == 0))
    pdf.ln(6)

    pdf.section_title("3.  Aspect Breakdown")
    aspect_group = (
        df.groupby(["aspect", "sentiment"])
          .size()
          .reset_index(name="Count")
    )
    pdf.table_header(["Aspect", "Sentiment", "Count"], [65, 65, 40])
    for i, (_, row) in enumerate(aspect_group.iterrows()):
        pdf.table_row([row["aspect"], row["sentiment"], row["Count"]],
                      [65, 65, 40], fill=(i % 2 == 0))
    pdf.ln(6)

    pdf.section_title("4.  Top 5 Sample Feedback per Aspect")
    for aspect in ASPECT_ORDER:
        df_asp = df[df["aspect"] == aspect].head(5)
        if df_asp.empty:
            continue
        pdf.set_font("DejaVu", "B", 10)
        pdf.set_text_color(*FeedlyticPDF.INDIGO)
        pdf.cell(0, 8, f"   {aspect}", new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(*FeedlyticPDF.DARK)
        pdf.set_font("DejaVu", "B", 8)
        pdf.set_fill_color(230, 225, 255)
        pdf.set_draw_color(*FeedlyticPDF.LIGHT_GREY)
        pdf.cell(24, 7, "Sentiment", border=1, fill=True, align="C")
        pdf.cell(22, 7, "Aspect",    border=1, fill=True, align="C")
        pdf.cell(0,  7, "Feedback Text", border=1, fill=True,
                 new_x="LMARGIN", new_y="NEXT")
        for _, row in df_asp.iterrows():
            pdf.feedback_row(str(row["cleanedText"]), row["sentiment"], row["aspect"])
        pdf.ln(3)

    return bytes(pdf.output())


# ─────────────────────────────────────────────────────────────────────────────

@st.cache_data(show_spinner="Generating PDF report...")
def _build_pdf_bytes(user_id: int, business_name: str, df_json: str) -> bytes:
    """
    Streamlit-cached PDF generator.
    df is serialised to JSON so it can be hashed by the cache.
    Result is reused on every rerun — only rebuilt when inputs change.
    """
    import io
    df = pd.read_json(io.StringIO(df_json), orient="split")
    return _generate_pdf(user_id, business_name, df)


# ─────────────────────────────────────────────────────────────────────────────
# Employee — Generate Report page
# ─────────────────────────────────────────────────────────────────────────────

def show_report_page():
    st.markdown("""
        <h2 style='color:var(--primary-accent,#00ADB5);font-weight:800;'>
            Generate PDF Report
        </h2>
        <p style='color:var(--muted-text,#4B5563);'>
            Generate a professional feedback analysis report and share it with your Owner.
        </p>
    """, unsafe_allow_html=True)

    user_id     = st.session_state.get("userID")
    business_id = st.session_state.get("businessID")

    biz_rows = execute_query(
        "SELECT businessName FROM Business WHERE businessID = %s",
        (business_id,), fetch=True,
    )
    business_name = biz_rows[0]["businessName"] if biz_rows else "Unknown Business"

    df = get_analysis_for_user(user_id)
    if df.empty:
        st.info("📭 No analysis data found. Upload and analyse feedback data first.")
        return

    summary = get_sentiment_summary(df)
    total   = len(df)

    # Preview metrics
    st.markdown("#### Report Preview")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Feedback", total)
    c2.metric("Positive", f"{round(summary['Positive']/total*100,1) if total else 0}%")
    c3.metric("Negative", f"{round(summary['Negative']/total*100,1) if total else 0}%")
    c4.metric("Neutral",  f"{round(summary['Neutral'] /total*100,1) if total else 0}%")

    aspect_summary = (
        df.groupby("aspect")["sentiment"]
          .value_counts()
          .unstack(fill_value=0)
    )
    st.dataframe(aspect_summary, use_container_width=True)
    st.markdown("---")

    # ── Build PDF bytes via cache ─────────────────────────────────────────────
    try:
        pdf_bytes = _build_pdf_bytes(
            user_id,
            business_name,
            df.to_json(orient="split"),
        )
    except Exception as err:
        st.error(f"❌ PDF generation failed: {err}")
        return

    filename = (
        f"Feedlytic_Report_{business_name.replace(' ', '_')}_"
        f"{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
    )

    # ── Buttons ───────────────────────────────────────────────────────────────
    # IMPORTANT: st.download_button is at TOP LEVEL — never inside if st.button()
    col_a, col_b, col_c = st.columns([2, 2, 1])

    with col_a:
        st.download_button(
            label="📥 Download PDF Report",
            data=pdf_bytes,
            file_name=filename,
            mime="application/pdf",
            type="primary",
            use_container_width=True,
        )
        st.caption(f"Ready · {len(pdf_bytes) // 1024} KB")

    with col_b:
        if st.button("📤 Send Report to Owner", type="secondary",
                     use_container_width=True):
            execute_query(
                "INSERT INTO Report (userID, generatedDate, reportType, isRead) "
                "VALUES (%s, %s, %s, 0)",
                (user_id, datetime.now(), "Feedback Analysis PDF"),
            )
            st.success("✅ Report sent to your Owner's dashboard!")

    with col_c:
        if st.button("🔄 Refresh", use_container_width=True,
                     help="Rebuild PDF with latest data"):
            _build_pdf_bytes.clear()
            st.rerun()

    # Report history
    st.markdown("---")
    st.markdown("#### Report History")
    reports = execute_query(
        "SELECT reportID, generatedDate, reportType "
        "FROM Report WHERE userID = %s ORDER BY generatedDate DESC LIMIT 10",
        (user_id,), fetch=True,
    )
    if reports:
        st.dataframe(pd.DataFrame(reports), use_container_width=True)
    else:
        st.info("No reports submitted yet.")


# ─────────────────────────────────────────────────────────────────────────────
# Owner — Reports inbox
# ─────────────────────────────────────────────────────────────────────────────

def get_unread_report_count(business_id: str) -> int:
    result = execute_query(
        """
        SELECT COUNT(*) AS cnt
        FROM Report r
        JOIN User u ON r.userID = u.userID
        WHERE u.businessID = %s AND r.isRead = 0
        """,
        (business_id,), fetch=True,
    )
    return result[0]["cnt"] if result else 0


def show_owner_reports_page():
    business_id = st.session_state.get("businessID")

    st.markdown("""
        <h2 style='color:var(--primary-accent,#D4AF37);font-weight:800;'>
            Employee Reports
        </h2>
        <p style='color:var(--muted-text,#4B5563);'>
            View and download PDF reports submitted by your employees.
        </p>
    """, unsafe_allow_html=True)

    reports = execute_query(
        """
        SELECT r.reportID, r.userID, u.name AS employeeName,
               r.generatedDate, r.reportType, r.isRead
        FROM Report r
        JOIN User u ON r.userID = u.userID
        WHERE u.businessID = %s
        ORDER BY r.generatedDate DESC
        """,
        (business_id,), fetch=True,
    )

    if not reports:
        st.info("📭 No reports have been submitted by your employees yet.")
        return

    unread        = sum(1 for r in reports if r["isRead"] == 0)
    total_reports = len(reports)

    col_a, col_b, col_c = st.columns(3)
    col_a.metric("📬 Total Reports", total_reports)
    col_b.metric("🔔 Unread",        unread)
    col_c.metric("✅ Read",          total_reports - unread)
    st.markdown("---")

    for report in reports:
        is_new      = report["isRead"] == 0
        border_col  = "#D4AF37" if is_new else "#E5E7EB"
        badge       = "NEW"     if is_new else "Read"
        badge_col   = "#D4AF37" if is_new else "#4B5563"
        gen_date    = report["generatedDate"]
        date_str    = gen_date.strftime("%d %b %Y, %H:%M") if gen_date else "-"
        emp_name    = report["employeeName"]
        emp_id      = report["userID"]
        report_id   = report["reportID"]

        st.markdown(f"""
            <div style='background:#FFFFFF;border:1px solid {border_col};
                        border-left:4px solid {border_col};border-radius:8px;
                        padding:0.9rem 1.2rem;margin-bottom:0.5rem;'>
                <span style='font-size:0.7rem;font-weight:700;color:{badge_col};
                             text-transform:uppercase;letter-spacing:.1em;'>
                    {badge}
                </span>
                <div style='font-size:1rem;font-weight:700;color:#111827;margin-top:0.15rem;'>
                    {emp_name}
                    <span style='font-size:0.8rem;color:#4B5563;font-weight:400;'>
                        ({emp_id})
                    </span>
                </div>
                <div style='font-size:0.82rem;color:#4B5563;margin-top:0.1rem;'>
                    {date_str} | {report["reportType"]}
                </div>
            </div>
        """, unsafe_allow_html=True)

        _col1, col2, col3 = st.columns([2, 1, 1])

        with col2:
            # Use session state: Step 1 = generate, Step 2 = show download button
            _pdf_key = f"_owner_pdf_{report_id}"

            if _pdf_key not in st.session_state:
                # Step 1: Show generate button
                if st.button("📥 Generate PDF",
                             key=f"gen_{report_id}",
                             use_container_width=True):
                    df_emp = get_analysis_for_user(emp_id)
                    if df_emp.empty:
                        st.warning(f"No feedback data for {emp_name}.")
                    else:
                        biz_rows = execute_query(
                            "SELECT businessName FROM Business WHERE businessID = %s",
                            (business_id,), fetch=True,
                        )
                        biz_name = biz_rows[0]["businessName"] if biz_rows else "Unknown"
                        try:
                            st.session_state[_pdf_key] = _generate_pdf(
                                emp_id, biz_name, df_emp
                            )
                            if is_new:
                                execute_query(
                                    "UPDATE Report SET isRead = 1 WHERE reportID = %s",
                                    (report_id,),
                                )
                            st.rerun()
                        except Exception as err:
                            st.error(f"Failed: {err}")
            else:
                # Step 2: Show download button at top level (NOT nested)
                fname = (
                    f"Feedlytic_Report_{emp_name.replace(' ', '_')}_"
                    f"{datetime.now().strftime('%Y%m%d')}.pdf"
                )
                st.download_button(
                    label="⬇️ Download PDF",
                    data=st.session_state[_pdf_key],
                    file_name=fname,
                    mime="application/pdf",
                    key=f"dl_{report_id}",
                    use_container_width=True,
                )
                st.caption(f"{len(st.session_state[_pdf_key]) // 1024} KB")

        with col3:
            if is_new:
                if st.button("✅ Mark Read",
                             key=f"read_{report_id}",
                             use_container_width=True):
                    execute_query(
                        "UPDATE Report SET isRead = 1 WHERE reportID = %s",
                        (report_id,),
                    )
                    st.rerun()

        st.divider()
