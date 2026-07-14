import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from database.db_connection import execute_query
from modules.analysis import get_analysis_for_user, get_analysis_for_business, get_sentiment_summary, get_analysis_for_file
from modules.theme import apply_chart_theme, get_active_role

SENTIMENT_COLORS = {
    "Positive": "#34D399",   # soft mint green (pastel emerald)
    "Neutral":  "#FBBF24",   # soft amber (pastel yellow)
    "Negative": "#F87171",   # soft coral red (pastel rose)
}

ASPECT_ORDER = ["Pricing", "Delivery", "Staff", "General"]


# ─────────────────────────────────────────────────────────────────────────────
# Shared chart helpers
# ─────────────────────────────────────────────────────────────────────────────

def _pie_chart(df: pd.DataFrame):
    role = get_active_role()
    counts = df["sentiment"].value_counts().reset_index()
    counts.columns = ["Sentiment", "Count"]
    fig = px.pie(
        counts, names="Sentiment", values="Count",
        color="Sentiment",
        color_discrete_map=SENTIMENT_COLORS,
        hole=0.4,
        title="Overall Sentiment Breakdown"
    )
    fig.update_traces(textposition='inside', textinfo='percent+label')
    apply_chart_theme(fig, role)
    fig.update_layout(
        legend_title_text="Sentiment",
        margin=dict(t=50, b=10),
    )
    return fig


def _radar_chart(df: pd.DataFrame):
    role = get_active_role()
    aspects = ["Pricing", "Delivery", "Staff"]
    group = df.groupby(["aspect", "sentiment"]).size().reset_index(name="Count")
    
    radar_colors = {
        "Positive": "rgba(52, 211, 153, 1.0)",    # soft mint green
        "Negative": "rgba(248, 113, 113, 1.0)",   # soft coral red
        "Neutral":  "rgba(251, 191, 36, 1.0)"     # soft amber
    }
    fill_colors = {
        "Positive": "rgba(52, 211, 153, 0.3)",
        "Negative": "rgba(248, 113, 113, 0.3)",
        "Neutral":  "rgba(251, 191, 36, 0.3)"
    }
    
    fig = go.Figure()
    
    for sentiment in ["Positive", "Negative", "Neutral"]:
        r_values = []
        for a in aspects:
            match = group[(group["aspect"] == a) & (group["sentiment"] == sentiment)]
            if not match.empty:
                r_values.append(match["Count"].values[0])
            else:
                r_values.append(0)
        
        # Close the radar chart line
        r_values_closed = r_values + [r_values[0]]
        theta_closed = aspects + [aspects[0]]
        
        fig.add_trace(go.Scatterpolar(
            r=r_values_closed,
            theta=theta_closed,
            fill='toself',
            name=sentiment,
            line=dict(color=radar_colors[sentiment]),
            fillcolor=fill_colors[sentiment]
        ))
        
    apply_chart_theme(fig, role)
    
    fig.update_layout(
        title="Sentiment by Aspect",
        polar=dict(
            radialaxis=dict(
                visible=True,
                showticklabels=True,
                ticks='',
                showline=False,
                gridcolor="#D1D5DB"
            ),
            angularaxis=dict(
                tickfont=dict(size=12),
                gridcolor="#D1D5DB",
                linecolor="#D1D5DB"
            ),
            bgcolor='rgba(0,0,0,0)'
        ),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(t=50, b=10, l=10, r=10),
        legend_title_text="Sentiment",
    )
    
    # Restore sentiment-specific colours
    for trace in fig.data:
        sentiment = trace.name
        if sentiment in radar_colors:
            trace.line.color = radar_colors[sentiment]
            trace.fillcolor = fill_colors[sentiment]
            
    return fig


def _metric_cards(summary: dict, total: int):
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        # total = actual AnalysisResult row count (Fix 5)
        st.markdown(_metric_html("Total Feedback", str(total), "#111827"), unsafe_allow_html=True)
    with col2:
        pct = round(summary["Positive"] / total * 100, 1) if total else 0
        st.markdown(_metric_html("😊 Positive", f"{pct}%", "#34D399"), unsafe_allow_html=True)
    with col3:
        pct = round(summary["Negative"] / total * 100, 1) if total else 0
        st.markdown(_metric_html("😠 Negative", f"{pct}%", "#F87171"), unsafe_allow_html=True)
    with col4:
        pct = round(summary["Neutral"] / total * 100, 1) if total else 0
        st.markdown(_metric_html("😐 Neutral", f"{pct}%", "#FBBF24"), unsafe_allow_html=True)


def _metric_html(label, value, color):
    return f"""
    <div style="background:#FFFFFF;border-radius:10px;padding:1rem 1.2rem;
                box-shadow:0 4px 20px rgba(0,0,0,0.05);border-left:4px solid {color};
                border:1px solid #E5E7EB;border-left:4px solid {color};
                margin-bottom:0.5rem;">
      <div style="font-size:0.78rem;color:#4B5563;font-weight:600;text-transform:uppercase;
                  letter-spacing:.05em;">{label}</div>
      <div style="font-size:1.6rem;font-weight:800;color:{color};margin-top:2px;">{value}</div>
    </div>
    """


# ─────────────────────────────────────────────────────────────────────────────
# Employee Dashboard
# ─────────────────────────────────────────────────────────────────────────────

def show_employee_dashboard():
    st.markdown("""
        <h2 style='color:var(--primary-accent,#00ADB5);font-weight:800;'>Analytics Dashboard</h2>
        <p style='color:var(--muted-text,#4B5563);'>Your customer feedback analytics at a glance.</p>
    """, unsafe_allow_html=True)

    user_id = st.session_state.get("userID")
    df = get_analysis_for_user(user_id)

    if df.empty:
        st.info("📭 No analysis data found. Upload a CSV file first.")
        return

    summary = get_sentiment_summary(df)
    # Fix 5: total = number of AnalysisResult rows (each row = 1 feedback entry)
    total = len(df)
    _metric_cards(summary, total)

    st.markdown("---")
    col_l, col_r = st.columns(2)
    with col_l:
        st.plotly_chart(_pie_chart(df), use_container_width=True)
    with col_r:
        st.plotly_chart(_radar_chart(df), use_container_width=True, config={'displayModeBar': False})

    # ── Filter by aspect ──────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("#### Filter Feedback by Aspect")
    aspects = ["All"] + ASPECT_ORDER
    selected = st.selectbox("Select Aspect", aspects, key="emp_aspect_filter")

    filtered = df if selected == "All" else df[df["aspect"] == selected]

    st.markdown(f"**Showing {len(filtered)} feedback rows** for `{selected}`")
    if not filtered.empty:
        sample = filtered[["cleanedText", "sentiment", "aspect"]].rename(columns={
            "cleanedText": "Feedback",
            "sentiment": "Sentiment",
            "aspect": "Aspect"
        })
        st.dataframe(sample.head(20), use_container_width=True)

    # ── Recent uploads ─────────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("#### Recent Uploads")
    files = execute_query(
        "SELECT fileName, uploadDate, status FROM FeedbackFile WHERE userID = %s ORDER BY uploadDate DESC LIMIT 5",
        (user_id,), fetch=True
    )
    if files:
        st.dataframe(pd.DataFrame(files), use_container_width=True)
    else:
        st.info("No uploads yet.")


# ─────────────────────────────────────────────────────────────────────────────
# Owner Dashboard
# ─────────────────────────────────────────────────────────────────────────────

def show_owner_dashboard():
    st.markdown("""
        <h2 style='color:var(--primary-accent,#D4AF37);font-weight:800;'>Owner Dashboard</h2>
        <p style='color:var(--muted-text,#4B5563);'>Monitor all employee feedback data for your business.</p>
    """, unsafe_allow_html=True)

    business_id = st.session_state.get("businessID")
    user_id = st.session_state.get("userID")

    # Overall business analytics
    df_all = get_analysis_for_business(business_id)
    if not df_all.empty:
        summary = get_sentiment_summary(df_all)
        # Fix 5: count actual AnalysisResult rows
        total = len(df_all)
        _metric_cards(summary, total)
        st.markdown("---")
        col_l, col_r = st.columns(2)
        with col_l:
            st.plotly_chart(_pie_chart(df_all), use_container_width=True, key="owner_biz_pie")
        with col_r:
            st.plotly_chart(_radar_chart(df_all), use_container_width=True, config={'displayModeBar': False}, key="owner_biz_bar")
    else:
        st.info("📭 No feedback data from any employee yet.")

    # ── Employee list ─────────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("#### Employees")
    employees = execute_query(
        "SELECT userID, name, email FROM User WHERE businessID = %s AND role = 'Employee'",
        (business_id,), fetch=True
    )
    if not employees:
        st.info("No employees linked to your business yet. Share your Business ID with them.")
        return

    selected_emp = st.selectbox(
        "Select an employee to view their data",
        options=employees,
        format_func=lambda e: f"{e['name']} ({e['email']})",
        key="owner_emp_select"
    )

    if selected_emp:
        emp_id = selected_emp["userID"]
        emp_name = selected_emp["name"]

        st.markdown(f"#### Data for **{emp_name}**")
        df_emp = get_analysis_for_user(emp_id)

        if df_emp.empty:
            st.info(f"{emp_name} has not uploaded any feedback data yet.")
        else:
            summary_e = get_sentiment_summary(df_emp)
            # Fix 5: count actual rows
            total_e = len(df_emp)
            _metric_cards(summary_e, total_e)
            col_l2, col_r2 = st.columns(2)
            with col_l2:
                st.plotly_chart(_pie_chart(df_emp), use_container_width=True, key="owner_emp_pie")
            with col_r2:
                st.plotly_chart(_radar_chart(df_emp), use_container_width=True, config={'displayModeBar': False}, key="owner_emp_bar")

            with st.expander("View Feedback Rows"):
                st.dataframe(
                    df_emp[["cleanedText", "sentiment", "aspect"]].rename(columns={
                        "cleanedText": "Feedback", "sentiment": "Sentiment", "aspect": "Aspect"
                    }),
                    use_container_width=True
                )

        # ── Remove employee – confirmation flow ────────────────────────────────
        st.markdown("---")

        # Inject button colour overrides scoped to this page
        st.markdown("""
        <style>
        /* Red ‘Remove’ trigger button */
        button[data-testid="baseButton-secondary"][kind="secondary"].remove-trigger,
        div[data-testid="stButton"] > button.remove-trigger {
            background: transparent;
            border: 1.5px solid #EF4444;
            color: #EF4444;
        }
        div[data-testid="stButton"]:has(button[key$="_remove"]) > button {
            background: transparent !important;
            border: 1.5px solid #EF4444 !important;
            color: #EF4444 !important;
        }
        /* Confirm button – green (safe, positive action) */
        div[data-testid="stButton"]:has(button[key$="_confirm"]) > button {
            background: #10B981 !important;
            border: 1.5px solid #10B981 !important;
            color: #111827 !important;
            font-weight: 700 !important;
        }
        div[data-testid="stButton"]:has(button[key$="_confirm"]) > button:active {
            background: #D4AF37 !important;
            border-color: #D4AF37 !important;
        }
        /* Cancel button – muted grey (neutral / safe exit) */
        div[data-testid="stButton"]:has(button[key$="_cancel"]) > button {
            background: #374151 !important;
            border: 1.5px solid #6B7280 !important;
            color: #D1D5DB !important;
            font-weight: 600 !important;
        }
        div[data-testid="stButton"]:has(button[key$="_cancel"]) > button:active {
            background: #D4AF37 !important;
            border-color: #D4AF37 !important;
            color: #1a1a1a !important;
        }
        </style>
        """, unsafe_allow_html=True)

        pending_key = f"confirm_remove_{emp_id}"

        if not st.session_state.get(pending_key, False):
            # Step 1 – show the Remove trigger (red outline)
            if st.button(
                f"Remove {emp_name} from Business",
                key=f"{emp_id}_remove",
                type="secondary",
            ):
                st.session_state[pending_key] = True
                st.rerun()
        else:
            # Step 2 – confirmation banner + Confirm / Cancel
            st.warning(
                f"⚠️ Are you sure you want to remove **{emp_name}** from your business? "
                "This will permanently delete their account and all associated data."
            )
            col_confirm, col_cancel, _ = st.columns([1, 1, 3])

            with col_confirm:
                if st.button("✅ Confirm", key=f"{emp_id}_confirm", type="primary"):
                    execute_query("DELETE FROM User WHERE userID = %s", (emp_id,))
                    st.session_state.pop(pending_key, None)
                    st.success(f"✅ {emp_name} has been removed from your business.")
                    st.rerun()

            with col_cancel:
                if st.button("✖️ Cancel", key=f"{emp_id}_cancel", type="secondary"):
                    st.session_state.pop(pending_key, None)
                    st.rerun()


    # ── Compare with another report ───────────────────────────────────────────
    st.markdown("")
    st.markdown("""
        <style>
        /* Owner-themed expander header */
        div[data-testid="stExpander"].compare-expander > details > summary {
            background: linear-gradient(90deg, rgba(212,175,55,0.10) 0%, rgba(212,175,55,0.04) 100%) !important;
            border: 1px solid rgba(212,175,55,0.35) !important;
            border-radius: 10px !important;
            color: #D4AF37 !important;
            font-weight: 700 !important;
            font-size: 1rem !important;
            padding: 0.75rem 1.1rem !important;
            transition: background 0.2s ease !important;
        }
        div[data-testid="stExpander"].compare-expander > details > summary:hover {
            background: linear-gradient(90deg, rgba(212,175,55,0.18) 0%, rgba(212,175,55,0.08) 100%) !important;
        }
        div[data-testid="stExpander"].compare-expander > details > summary svg {
            fill: #D4AF37 !important;
        }
        </style>
    """, unsafe_allow_html=True)

    # Fetch all FeedbackFile rows visible to this business
    _file_rows = execute_query(
        """
        SELECT ff.fileID, ff.fileName, ff.uploadDate, u.name AS employeeName
        FROM   FeedbackFile ff
        JOIN   User u ON ff.userID = u.userID
        WHERE  u.businessID = %s
        ORDER  BY ff.uploadDate DESC
        """,
        (business_id,),
        fetch=True,
    ) or []

    _file_options = [
        {"label": f"{r['fileName']}  ·  {r['employeeName']}  ({r['uploadDate'].strftime('%d %b %Y') if r['uploadDate'] else '—'})",
         "fileID": r["fileID"]}
        for r in _file_rows
    ]

    with st.expander("📊 Compare with another report", expanded=False):
        st.markdown(
            "<p style='color:#4B5563;font-size:0.9rem;margin-bottom:1rem;'>"
            "Select two reports to compare their sentiment data side by side."
            "</p>",
            unsafe_allow_html=True,
        )

        if not _file_options:
            st.info("📭 No uploaded feedback files found for this business yet.")
        else:
            _labels = [opt["label"] for opt in _file_options]

            col_old, col_new = st.columns(2)

            with col_old:
                st.markdown(
                    "<div style='font-size:0.82rem;font-weight:700;color:#D4AF37;"
                    "text-transform:uppercase;letter-spacing:.06em;margin-bottom:0.3rem;'>"
                    "Old Report</div>",
                    unsafe_allow_html=True,
                )
                old_idx = st.selectbox(
                    label="Old Report",
                    options=range(len(_file_options)),
                    format_func=lambda i: _labels[i],
                    key="compare_old_report",
                    label_visibility="collapsed",
                )

            with col_new:
                st.markdown(
                    "<div style='font-size:0.82rem;font-weight:700;color:#D4AF37;"
                    "text-transform:uppercase;letter-spacing:.06em;margin-bottom:0.3rem;'>"
                    "New Report</div>",
                    unsafe_allow_html=True,
                )
                new_idx = st.selectbox(
                    label="New Report",
                    options=range(len(_file_options)),
                    format_func=lambda i: _labels[i],
                    key="compare_new_report",
                    label_visibility="collapsed",
                    index=min(1, len(_file_options) - 1),
                )

            _old_file_id = _file_options[old_idx]["fileID"]
            _new_file_id = _file_options[new_idx]["fileID"]

            # ── Metric comparison ─────────────────────────────────────────────
            if _old_file_id == _new_file_id:
                st.warning("⚠️ Please select two different reports to compare.")
            else:
                _old_data = get_analysis_for_file(_old_file_id)
                _new_data = get_analysis_for_file(_new_file_id)

                # ── Debug: confirm which files were loaded ────────────────────
                print(f"\n[DEBUG compare] Old Report → fileID={_old_file_id}  "
                      f"data={'LOADED' if _old_data else 'EMPTY'}")
                print(f"[DEBUG compare] New Report → fileID={_new_file_id}  "
                      f"data={'LOADED' if _new_data else 'EMPTY'}")

                if not _old_data or not _new_data:
                    st.info("📭 Could not load data for one or both selected reports.")
                else:
                    st.markdown("---")
                    st.markdown(
                        "<div style='font-size:0.95rem;font-weight:700;color:#D4AF37;"
                        "margin-bottom:0.75rem;'>📊 Metric Comparison</div>",
                        unsafe_allow_html=True,
                    )

                    # ── Derive all percentages from raw counts ────────────────
                    # This avoids floating-point drift in any pre-stored pct keys
                    # and guarantees the denominator is always the correct total.

                    def _pct(count: int, total: int) -> float:
                        """Return count/total*100 rounded to 1 dp, or 0.0."""
                        return round(count / total * 100, 1) if total else 0.0

                    # Overall sentiment — computed from raw counts
                    _new_total = _new_data["total_reviews"]
                    _old_total = _old_data["total_reviews"]

                    _new_pos_pct = _pct(_new_data["positive_count"], _new_total)
                    _old_pos_pct = _pct(_old_data["positive_count"], _old_total)

                    _new_neg_pct = _pct(_new_data["negative_count"], _new_total)
                    _old_neg_pct = _pct(_old_data["negative_count"], _old_total)

                    # Aspect percentages — denominator is Positive+Negative+Neutral
                    # for THAT ASPECT ONLY, never the overall file total.
                    def _aspect_neg_pct(data: dict, aspect: str) -> float:
                        asp = data["aspect_breakdown"].get(aspect, {})
                        neg  = asp.get("Negative", 0)
                        pos  = asp.get("Positive", 0)
                        neu  = asp.get("Neutral",  0)
                        denom = pos + neg + neu      # per-aspect total only
                        return _pct(neg, denom)

                    _new_pricing_neg  = _aspect_neg_pct(_new_data, "Pricing")
                    _old_pricing_neg  = _aspect_neg_pct(_old_data, "Pricing")

                    _new_delivery_neg = _aspect_neg_pct(_new_data, "Delivery")
                    _old_delivery_neg = _aspect_neg_pct(_old_data, "Delivery")

                    _new_staff_neg    = _aspect_neg_pct(_new_data, "Staff")
                    _old_staff_neg    = _aspect_neg_pct(_old_data, "Staff")

                    # ── Debug: print every value before it reaches st.metric ──
                    print(f"\n[DEBUG compare] ═══ CALCULATED VALUES ═══")
                    print(f"  OLD file : fileID={_old_file_id}  total={_old_total}  "
                          f"pos={_old_pos_pct}%  neg={_old_neg_pct}%")
                    print(f"  NEW file : fileID={_new_file_id}  total={_new_total}  "
                          f"pos={_new_pos_pct}%  neg={_new_neg_pct}%")
                    print(f"  Deltas   : total={_new_total - _old_total}  "
                          f"pos={round(_new_pos_pct - _old_pos_pct, 1)}%  "
                          f"neg={round(_new_neg_pct - _old_neg_pct, 1)}%")
                    print(f"  Pricing  : OLD={_old_pricing_neg}%  NEW={_new_pricing_neg}%  "
                          f"delta={round(_new_pricing_neg - _old_pricing_neg, 1)}%")
                    print(f"  Delivery : OLD={_old_delivery_neg}%  NEW={_new_delivery_neg}%  "
                          f"delta={round(_new_delivery_neg - _old_delivery_neg, 1)}%")
                    print(f"  Staff    : OLD={_old_staff_neg}%  NEW={_new_staff_neg}%  "
                          f"delta={round(_new_staff_neg - _old_staff_neg, 1)}%")
                    print(f"[DEBUG compare] ═══════════════════════════")

                    # ── Overall metrics ───────────────────────────────────────
                    st.markdown(
                        "<div style='font-size:0.8rem;font-weight:600;color:#6B7280;"
                        "text-transform:uppercase;letter-spacing:.05em;"
                        "margin-bottom:0.4rem;'>Overall Sentiment</div>",
                        unsafe_allow_html=True,
                    )

                    _c2, _c3 = st.columns(2)

                    with _c2:
                        _pos_delta = round(_new_pos_pct - _old_pos_pct, 1)
                        st.metric(
                            label="Positive Sentiment %",
                            value=f"{_new_pos_pct}%",
                            delta=f"{_pos_delta:+.1f}%" if _pos_delta != 0 else None,
                        )

                    with _c3:
                        _neg_delta = round(_new_neg_pct - _old_neg_pct, 1)
                        st.metric(
                            label="Negative Sentiment %",
                            value=f"{_new_neg_pct}%",
                            delta=f"{_neg_delta:+.1f}%" if _neg_delta != 0 else None,
                            # Decrease = improvement → show green for negative delta
                            delta_color="inverse",
                        )

                    # ── Aspect breakdown metrics ──────────────────────────────
                    st.markdown(
                        "<div style='font-size:0.8rem;font-weight:600;color:#6B7280;"
                        "text-transform:uppercase;letter-spacing:.05em;"
                        "margin-top:1rem;margin-bottom:0.4rem;'>"
                        "<strong>Areas That Need Attention (% Negative Feedback)</strong>"
                        "</div>",
                        unsafe_allow_html=True,
                    )

                    _ca, _cb, _cc = st.columns(3)

                    with _ca:
                        _pricing_delta = round(_new_pricing_neg - _old_pricing_neg, 1)
                        st.metric(
                            label="Pricing — Negative %",
                            value=f"{_new_pricing_neg}%",
                            delta=f"{_pricing_delta:+.1f}%" if _pricing_delta != 0 else None,
                            # Decrease = improvement → show green for negative delta
                            delta_color="inverse",
                        )

                    with _cb:
                        _delivery_delta = round(_new_delivery_neg - _old_delivery_neg, 1)
                        st.metric(
                            label="Delivery — Negative %",
                            value=f"{_new_delivery_neg}%",
                            delta=f"{_delivery_delta:+.1f}%" if _delivery_delta != 0 else None,
                            # Decrease = improvement → show green for negative delta
                            delta_color="inverse",
                        )

                    with _cc:
                        _staff_delta = round(_new_staff_neg - _old_staff_neg, 1)
                        st.metric(
                            label="Staff — Negative %",
                            value=f"{_new_staff_neg}%",
                            delta=f"{_staff_delta:+.1f}%" if _staff_delta != 0 else None,
                            # Decrease = improvement → show green for negative delta
                            delta_color="inverse",
                        )
