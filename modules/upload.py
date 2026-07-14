import streamlit as st
import pandas as pd
from datetime import datetime
import streamlit.components.v1 as components
from database.db_connection import execute_query
from modules.cleaning import detect_feedback_column, clean_dataframe, _FEEDBACK_HEADER_KEYWORDS
from modules.analysis import run_analysis


# ─────────────────────────────────────────────────────────────────────────────
# JS helper: override the dropzone inline background set by config.toml
# secondaryBackgroundColor (#1E1E1E) is injected as an *inline* React style,
# which CSS `!important` cannot beat.  Direct JS on element.style is the only
# reliable fix without changing config.toml (which would affect code blocks).
# ─────────────────────────────────────────────────────────────────────────────

_DROPZONE_FIX_JS = """
<script>
(function () {
    var BG   = "#FFFFFF";          /* surface-color match */
    var TEXT = "#121212";          /* primary-text match  */
    var SELECTORS = [
        '[data-testid="stFileUploadDropzone"]',
        '[data-testid="stFileUploader"]'
    ];

    function patchDropzone() {
        SELECTORS.forEach(function (sel) {
            var els = window.parent.document.querySelectorAll(sel);
            els.forEach(function (el) {
                el.style.setProperty("background-color", BG, "important");
                el.style.setProperty("color", TEXT, "important");
                /* Also patch every child element that may have inherited dark bg */
                el.querySelectorAll("*").forEach(function (child) {
                    var cs = window.parent.getComputedStyle(child);
                    /* Only override elements that Streamlit painted dark */
                    if (cs.backgroundColor === "rgb(30, 30, 30)" ||
                        cs.backgroundColor === "rgba(30, 30, 30, 1)") {
                        child.style.setProperty("background-color", BG, "important");
                        child.style.setProperty("color", TEXT, "important");
                    }
                });
            });
        });
    }

    /* Run immediately and after short delays to catch React hydration */
    [0, 100, 300, 700, 1500].forEach(function (t) { setTimeout(patchDropzone, t); });

    /* MutationObserver keeps the fix alive after every re-render */
    try {
        new MutationObserver(patchDropzone).observe(
            window.parent.document.body,
            { childList: true, subtree: true, attributes: true }
        );
    } catch (e) {}
})();
</script>
"""


# ─────────────────────────────────────────────────────────────────────────────
# Upload page
# ─────────────────────────────────────────────────────────────────────────────

def show_upload_page():
    st.markdown("""
        <h2 style='color:#7C3AED; font-weight:800;'>Upload Feedback Data</h2>
        <p style='color:#6B7280;'>Upload a CSV file containing customer feedback to begin analysis.</p>
    """, unsafe_allow_html=True)

    user_id = st.session_state.get("userID")

    # ── Upload form ────────────────────────────────────────────────────────────
    uploaded_file = st.file_uploader(
        "Choose a CSV or Excel file", type=["csv", "xlsx", "xls"],
        help="The system will auto-detect the feedback text column."
    )

    # Patch the dropzone background via JS (config.toml secondaryBackgroundColor
    # is applied as an inline React style; CSS !important cannot override it).
    components.html(_DROPZONE_FIX_JS, height=0, scrolling=False)

    if uploaded_file is not None:
        try:
            fname = uploaded_file.name.lower()
            if fname.endswith(".csv"):
                df_raw = pd.read_csv(uploaded_file)
            elif fname.endswith(".xlsx") or fname.endswith(".xls"):
                df_raw = pd.read_excel(uploaded_file)
            else:
                st.error("\u274c Unsupported file type. Please upload a CSV, XLSX, or XLS file.")
                return
        except Exception as e:
            st.error(
                f"\u274c Could not read the file. Error: {e}\n\n"
                "**What you can try:**\n"
                "- Make sure the file is not corrupted or completely empty.\n"
                "- For CSV files: open in Excel and re-save as *CSV UTF-8*.\n"
                "- For Excel files: ensure the file is a valid `.xlsx` or `.xls` workbook."
            )
            st.info(
                "\U0001f4e6 **Missing Excel engine?** If you see an error about `openpyxl`, "
                "run this command in your terminal to install it:\n\n"
                "```\npip install openpyxl\n```"
            )
            return

        # ── Guard: empty file ──────────────────────────────────────────────────
        if df_raw.empty or len(df_raw.columns) == 0:
            st.error(
                "\u274c The uploaded file is empty or has no readable columns.\n\n"
                "**What you can try:**\n"
                "- Make sure your CSV has a header row (column names in the first row).\n"
                "- The column that contains customer feedback text should have a clear "
                "header name such as **`feedback`**, **`review`**, **`comment`**, "
                "or **`text`**.\n"
                "- Example: rename your column header from *Column1* to *feedback* "
                "and re-upload."
            )
            return

        # ── Tier 1 & 2: auto-detect feedback column ────────────────────────────
        feedback_col = detect_feedback_column(df_raw)

        # ── Tier 3: emergency manual selector ─────────────────────────────────
        if feedback_col is None:
            st.warning(
                "\u26a0\ufe0f We couldn\'t automatically detect the feedback text column in your CSV.\n\n"
                "**Please select the correct column below:**"
            )
            object_cols = [c for c in df_raw.columns if df_raw[c].dtype == object]
            all_cols = object_cols if object_cols else list(df_raw.columns)

            feedback_col = st.selectbox(
                "\U0001f4cb Which column contains the customer feedback text?",
                options=all_cols,
                help="Pick the column that holds the free-text customer feedback.",
                key="manual_feedback_col"
            )
            st.caption(
                f"\U0001f4a1 **Tip:** To avoid this in the future, rename your column header to one "
                f"of these keywords: {', '.join(f'`{k}`' for k in _FEEDBACK_HEADER_KEYWORDS[:6])}."
            )

            if feedback_col is None:
                return
        else:
            st.info(f"\U0001f50d Auto-detected feedback column: **`{feedback_col}`**")

        # ── Clean data (normalises column names & returns updated col name) ────
        df_clean, feedback_col = clean_dataframe(df_raw.copy(), feedback_col)

        col1, col2, col3 = st.columns(3)
        col1.metric("\U0001f4dd Raw Rows", len(df_raw))
        col2.metric("\u2705 After Cleaning", len(df_clean))
        col3.metric("\U0001f5d1\ufe0f Removed", len(df_raw) - len(df_clean))

        st.markdown("#### \U0001f440 Preview of Cleaned Data")
        st.dataframe(df_clean.head(10), use_container_width=True)

        # ── Confirm & Save ─────────────────────────────────────────────────────
        st.markdown("---")
        if st.button("\U0001f680 Run Analysis & Save", type="primary", use_container_width=True):
            with st.spinner("Saving file record\u2026"):
                file_id = execute_query(
                    "INSERT INTO FeedbackFile (userID, fileName, uploadDate, status) VALUES (%s, %s, %s, %s)",
                    (user_id, uploaded_file.name, datetime.now(), "processed")
                )

            if file_id is None:
                st.error("\u274c Failed to save file record to database.")
                return

            # feedback_col is the *cleaned/normalised* name – matches df_clean columns
            with st.spinner("Running sentiment & aspect analysis\u2026"):
                success = run_analysis(df_clean, feedback_col, file_id)

            if success:
                st.success(f"\u2705 Analysis complete! {len(df_clean)} rows processed.")
                st.balloons()
            else:
                st.error("\u274c Analysis failed. Check the database connection.")

    # ── Existing uploads ───────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("### Your Uploaded Files")
    _show_uploaded_files(user_id)


# ─────────────────────────────────────────────────────────────────────────────
# Delete confirmation dialog
# ─────────────────────────────────────────────────────────────────────────────

@st.dialog("🗑️ Confirm Delete")
def _confirm_delete_dialog(file_id: int, file_name: str):
    """Modal confirmation before permanently deleting a file and its analysis."""
    st.markdown(
        f"<p style='font-size:1rem;color:#111827;margin:0 0 0.5rem;'>"
        f"Are you sure you want to delete this file?</p>",
        unsafe_allow_html=True,
    )
    st.markdown(
        f"<div style='background:#FEF2F2;border:1px solid #FECACA;border-radius:8px;"
        f"padding:0.65rem 1rem;margin-bottom:1.25rem;'>"
        f"<span style='font-size:0.9rem;color:#991B1B;'>📄 <strong>{file_name}</strong></span><br>"
        f"<span style='font-size:0.8rem;color:#B91C1C;'>"
        f"This will permanently delete the file and all its analysis results."
        f"</span></div>",
        unsafe_allow_html=True,
    )

    col_confirm, col_cancel = st.columns(2)
    with col_confirm:
        if st.button(
            "🗑️ Delete",
            key="dlg_confirm_delete",
            use_container_width=True,
            type="primary",
        ):
            execute_query("DELETE FROM AnalysisResult WHERE fileID = %s", (file_id,))
            execute_query("DELETE FROM FeedbackFile WHERE fileID = %s", (file_id,))
            st.session_state.pop("_pending_delete_id",   None)
            st.session_state.pop("_pending_delete_name", None)
            st.rerun()
    with col_cancel:
        if st.button(
            "✖ Cancel",
            key="dlg_cancel_delete",
            use_container_width=True,
        ):
            st.session_state.pop("_pending_delete_id",   None)
            st.session_state.pop("_pending_delete_name", None)
            st.rerun()


def _show_uploaded_files(user_id: int):
    """Display uploaded files with delete-confirmation option."""
    rows = execute_query(
        "SELECT * FROM FeedbackFile WHERE userID = %s ORDER BY uploadDate DESC",
        (user_id,),
        fetch=True
    )
    if not rows:
        st.info("No files uploaded yet. Upload a CSV above to get started!")
        return

    # ── Trigger the dialog if a delete was just requested ─────────────────────
    if st.session_state.get("_pending_delete_id") is not None:
        _confirm_delete_dialog(
            file_id=st.session_state["_pending_delete_id"],
            file_name=st.session_state["_pending_delete_name"],
        )

    for row in rows:
        with st.container():
            col1, col2, col3, col4 = st.columns([3, 2, 1, 1])
            col1.markdown(f"**📄 {row['fileName']}**")
            col2.markdown(f"🕒 {row['uploadDate'].strftime('%d %b %Y, %H:%M')}" if row['uploadDate'] else "—")
            col3.markdown(f"<span style='color:#10B981;font-weight:600;'>✔ {row['status']}</span>", unsafe_allow_html=True)

            # Count results
            result_count = execute_query(
                "SELECT COUNT(*) as cnt FROM AnalysisResult WHERE fileID = %s",
                (row["fileID"],), fetch=True
            )
            cnt = result_count[0]["cnt"] if result_count else 0
            col3.caption(f"{cnt} feedback rows")

            if col4.button("🗑️ Delete", key=f"del_{row['fileID']}"):
                # Store the pending file details and rerun to open the dialog
                st.session_state["_pending_delete_id"]   = row["fileID"]
                st.session_state["_pending_delete_name"] = row["fileName"]
                st.rerun()
        st.divider()
