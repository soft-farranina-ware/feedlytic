"""
modules/theme.py
================
Dynamic, role-based CSS injection and Plotly chart theming for Feedlytic.

Roles
-----
  'Guest'    – Neutral Professional (Blue accent)  – shown on the login page
  'Owner'    – Dark Gold accent
  'Employee' – Dark Teal Blue accent
"""

import streamlit as st


# ─────────────────────────────────────────────────────────────────────────────
# Theme Palette Registry
# ─────────────────────────────────────────────────────────────────────────────

_PALETTES = {
    "Guest": {
        "primary_accent":  "#7393B3",   # Professional Blue
        "hover_accent":    "#E8C84A",
        "colorway": [
            "#4A90E2", "#357ABD", "#5BA3F5", "#2C6FAC",
            "#78B4F0", "#1A4F80", "#A8CEFA", "#0D3A64",
        ],
    },
    "Owner": {
        "primary_accent":  "#D4AF37",   # Metallic Gold
        "hover_accent":    "#F3E5AB",
        "colorway": [
            "#D4AF37", "#F3E5AB", "#C49B2A", "#E8C84A",
            "#A8811F", "#F7E98E", "#8A6A18", "#FAEEC0",
        ],
    },
    "Employee": {
        "primary_accent":  "#00ADB5",   # Vibrant Teal
        "hover_accent":    "#00FFF5",
        "colorway": [
            "#00ADB5", "#00FFF5", "#008B92", "#33C7CE",
            "#006F75", "#66DCDF", "#004D52", "#99EBED",
        ],
    },
}

# Universal light-mode main base with dark sidebar
_BASE = {
    "bg_color":       "#F5F5F5",   # Off-white main background
    "surface_color":  "#FFFFFF",   # White cards/surfaces
    "primary_text":   "#121212",   # Dark text for main area
    "muted_text":     "#666666",   # Muted text
    "border_color":   "#E0E0E0",   # Light borders
    
    # Specific colors for the sidebar
    "sidebar_text":   "#FFFFFF",
}


# ─────────────────────────────────────────────────────────────────────────────
# CSS Injection
# ─────────────────────────────────────────────────────────────────────────────

def load_css(role: str = "Guest") -> None:
    """
    Inject role-specific CSS variables and component styles into the
    Streamlit app.  Call this once at the top of every page render,
    *after* st.set_page_config().

    Parameters
    ----------
    role : str
        One of 'Guest', 'Owner', or 'Employee'.
    """
    palette = _PALETTES.get(role, _PALETTES["Guest"])
    b = _BASE          # shorthand
    p = palette        # shorthand

    css = f"""
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&display=swap');

/* ── CSS Custom Properties (theme tokens) ─────────────────────────── */
:root {{
    --bg-color:         {b['bg_color']};
    --surface-color:    {b['surface_color']};
    --primary-text:     {b['primary_text']};
    --muted-text:       {b['muted_text']};
    --border-color:     {b['border_color']};
    --sidebar-bg:       var(--primary-accent);
    --sidebar-text:     {b['sidebar_text']};
    --sidebar-border:   var(--primary-accent);
    --primary-accent:   {p['primary_accent']};
    --hover-accent:     {p['hover_accent']};
}}

/* ── Global Reset & Font ──────────────────────────────────────────── */
*, *::before, *::after {{ box-sizing: border-box; }}

html, body, [class*="css"] {{
    font-family: 'Inter', sans-serif !important;
    color: var(--primary-text) !important;
}}

/* ── App Background ────────────────────────────────────────────────── */
.stApp,
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
.main {{
    background-color: var(--bg-color) !important;
}}

/* ── Sidebar ───────────────────────────────────────────────────────── */
section[data-testid="stSidebar"],
[data-testid="stSidebarNav"] {{
    background-color: var(--sidebar-bg) !important;
    border-right: 1px solid var(--sidebar-border) !important;
}}
section[data-testid="stSidebar"] * {{
    color: var(--sidebar-text) !important;
}}
section[data-testid="stSidebar"] hr {{
    border-color: var(--sidebar-border) !important;
}}
/* Make sidebar inner block use flex so logout spacer works */
section[data-testid="stSidebar"] > div:first-child {{
    display: flex !important;
    flex-direction: column !important;
    height: 100% !important;
    min-height: 100vh !important;
}}
section[data-testid="stSidebar"] > div:first-child > div {{
    display: flex !important;
    flex-direction: column !important;
    flex: 1 1 auto !important;
}}

/* ── Hide the Close button inside the sidebar ── */
section[data-testid="stSidebar"] button[aria-label="Close sidebar"],
section[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"],
section[data-testid="stSidebar"] [data-testid="stSidebarNavToggle"],
button[data-testid="stSidebarNavToggle"],
button[aria-label="Close sidebar"] {{
    display: none !important;
}}

/* ── Open Button (Expand) — Highlighted with Accent Color ── */
button[data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"],
button[aria-label="Open sidebar"] {{
    width: 52px !important;
    height: 52px !important;
    min-width: 52px !important;
    min-height: 52px !important;
    border-radius: 12px !important;
    background: var(--primary-accent) !important; /* Uses the specific role accent color */
    border: none !important;
    transition: transform 0.15s ease !important;
    box-shadow: 0 4px 12px rgba(0,0,0,0.15) !important;
}}
button[data-testid="stSidebarCollapsedControl"]:hover,
[data-testid="collapsedControl"]:hover,
button[aria-label="Open sidebar"]:hover {{
    transform: scale(1.05) !important;
}}
button[data-testid="stSidebarCollapsedControl"] svg,
[data-testid="collapsedControl"] svg,
button[aria-label="Open sidebar"] svg {{
    width: 26px !important;
    height: 26px !important;
    fill: #FFFFFF !important;
    color: #FFFFFF !important;
}}


/* ── Sidebar nav tile/plate items ───────────────────────────────────── */
.nav-tile-btn {{
    display: flex;
    align-items: center;
    gap: 0.75rem;
    width: 100%;
    padding: 0.7rem 1rem;
    margin-bottom: 0.35rem;
    border-radius: 10px;
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(255,255,255,0.07);
    cursor: pointer;
    font-family: 'Inter', sans-serif;
    font-size: 0.92rem;
    font-weight: 500;
    color: var(--sidebar-text);
    text-align: left;
    transition: background 0.18s ease, border-color 0.18s ease,
                transform 0.12s ease, box-shadow 0.18s ease;
    letter-spacing: 0.01em;
    box-sizing: border-box;
}}
.nav-tile-btn:hover {{
    background: rgba(255,255,255,0.10);
    border-color: rgba(255,255,255,0.15);
    transform: translateX(2px);
    box-shadow: 0 2px 12px rgba(0,0,0,0.25);
}}
.nav-tile-btn.active {{
    background: rgba(0,0,0,0.15) !important;
    border-color: rgba(0,0,0,0.2) !important;
    color: #FFFFFF !important;
    font-weight: 700 !important;
    box-shadow: 0 4px 16px rgba(0,0,0,0.1);
}}
.nav-tile-btn .nav-icon {{
    font-size: 1.15rem;
    flex-shrink: 0;
    line-height: 1;
}}

/* Remove streamlit button default styling for nav tile containers */
div[data-testid="stSidebar"] .nav-tile-form-btn button {{
    background: transparent !important;
    border: none !important;
    padding: 0 !important;
    width: 100% !important;
    display: block !important;
}}

/* ── Logout pinned at bottom ────────────────────────────────────────── */
.nav-logout-btn {{
    display: flex;
    align-items: center;
    gap: 0.75rem;
    width: 100%;
    padding: 0.7rem 1rem;
    border-radius: 10px;
    background: rgba(248,113,113,0.10);
    border: 1px solid rgba(248,113,113,0.25);
    cursor: pointer;
    font-family: 'Inter', sans-serif;
    font-size: 0.92rem;
    font-weight: 600;
    color: #F87171;
    text-align: left;
    transition: background 0.18s ease, transform 0.12s ease, box-shadow 0.18s ease;
    box-sizing: border-box;
}}
.nav-logout-btn:hover {{
    background: rgba(248,113,113,0.22);
    transform: translateX(2px);
    box-shadow: 0 2px 12px rgba(248,113,113,0.2);
}}
.nav-logout-btn .nav-icon {{
    font-size: 1.15rem;
    flex-shrink: 0;
    line-height: 1;
}}


/* ── Main Content Block ─────────────────────────────────────────────── */
.main .block-container {{
    padding: 2rem 2.5rem 2rem 2.5rem;
    max-width: 1200px;
}}

/* ── Cards / Containers ─────────────────────────────────────────────── */
.feed-card,
[data-testid="stVerticalBlock"] > div[data-testid="element-container"] > div.stMarkdown > div {{
    border-radius: 8px;
}}
.feed-card {{
    background: var(--surface-color);
    border-radius: 8px;
    padding: 1.5rem 2rem;
    box-shadow: 0 4px 24px rgba(0, 0, 0, 0.35);
    border: 1px solid var(--border-color);
    margin-bottom: 1rem;
}}

/* ── Buttons ───────────────────────────────────────────────────────── */
.stButton > button {{
    background-color: var(--primary-accent) !important;
    color: #121212 !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: 700 !important;
    font-family: 'Inter', sans-serif !important;
    transition: background-color 0.2s ease, transform 0.15s ease,
                box-shadow 0.2s ease !important;
    padding: 0.5rem 1.2rem !important;
}}
.stButton > button:hover {{
    background-color: var(--hover-accent) !important;
    color: #121212 !important;
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.4) !important;
}}
/* Secondary / outline buttons keep a border */
.stButton > button[kind="secondary"] {{
    background-color: transparent !important;
    color: var(--primary-accent) !important;
    border: 1px solid var(--primary-accent) !important;
}}
.stButton > button[kind="secondary"]:hover {{
    background-color: var(--primary-accent) !important;
    color: #121212 !important;
}}

/* ── Form Submit Buttons (inside forms) ─────────────────────────────── */
[data-testid="stFormSubmitButton"] > button {{
    background-color: var(--primary-accent) !important;
    color: #121212 !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: 700 !important;
    transition: background-color 0.2s ease, transform 0.15s ease !important;
}}
[data-testid="stFormSubmitButton"] > button:hover {{
    background-color: var(--hover-accent) !important;
    transform: translateY(-2px) !important;
}}

/* ── Text Inputs & Textareas ─────────────────────────────────────────── */
.stTextInput > div > div,
.stTextArea > div > div,
.stNumberInput > div > div {{
    background-color: var(--surface-color) !important;
    border: 1px solid var(--border-color) !important;
    border-radius: 8px !important;
    transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
    overflow: hidden !important;
}}
.stTextInput > div > div:focus-within,
.stTextArea > div > div:focus-within,
.stNumberInput > div > div:focus-within {{
    border-color: var(--primary-accent) !important;
    box-shadow: 0 0 0 3px color-mix(in srgb, var(--primary-accent) 18%, transparent) !important;
}}
.stTextInput > div > div input,
.stTextArea > div > div textarea,
.stNumberInput > div > div input {{
    background-color: transparent !important;
    color: var(--primary-text) !important;
    border: none !important;
    outline: none !important;
    box-shadow: none !important;
}}
/* Eye icon for password / clear input button */
.stTextInput > div > div div[role="button"] {{
    background-color: #F3F4F6 !important;
    color: #6B7280 !important;
}}
/* Placeholder text */
::placeholder {{
    color: #9CA3AF !important;
    opacity: 1 !important;
}}
/* Input labels */
.stTextInput label,
.stTextArea label,
.stNumberInput label,
.stSelectbox label,
.stRadio label,
.stMultiSelect label {{
    color: var(--muted-text) !important;
    font-weight: 500 !important;
}}

/* ── Selectbox ───────────────────────────────────────────────────────── */
.stSelectbox > div > div {{
    background-color: var(--surface-color) !important;
    border: 1px solid var(--border-color) !important;
    border-radius: 8px !important;
    color: var(--primary-text) !important;
}}
.stSelectbox > div > div:focus-within {{
    border-color: var(--primary-accent) !important;
}}
/* Dropdown options */
[data-baseweb="popover"] ul {{
    background-color: var(--surface-color) !important;
    border: 1px solid var(--border-color) !important;
}}
[data-baseweb="popover"] ul li {{
    color: var(--primary-text) !important;
}}
[data-baseweb="popover"] ul li:hover,
[data-baseweb="option"][aria-selected="true"] {{
    background-color: var(--primary-accent) !important;
    color: #121212 !important;
}}

/* ── DataFrames / Tables ─────────────────────────────────────────────── */
[data-testid="stDataFrame"],
[data-testid="stDataFrame"] > div {{
    background-color: transparent !important;
    border-radius: 10px !important;
    overflow: hidden;
    border: 1px solid var(--border-color) !important;
}}
/* Table header cells */
[data-testid="stDataFrame"] th,
.stDataFrame [class*="headerCell"] {{
    background-color: var(--surface-color) !important;
    color: var(--primary-accent) !important;
    border-bottom: 1px solid var(--border-color) !important;
    font-weight: 700 !important;
}}
/* Table body cells */
[data-testid="stDataFrame"] td,
.stDataFrame [class*="cell"] {{
    background-color: transparent !important;
    color: var(--primary-text) !important;
    border-color: var(--border-color) !important;
}}
[data-testid="stDataFrame"] tr:hover td {{
    background-color: rgba(255, 255, 255, 0.03) !important;
}}

/* ── Metric Cards ─────────────────────────────────────────────────────── */
[data-testid="metric-container"] {{
    background: var(--surface-color) !important;
    border-radius: 10px !important;
    padding: 1rem 1.2rem !important;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3) !important;
    border: 1px solid var(--border-color) !important;
}}
/* Metric label */
[data-testid="metric-container"] [data-testid="stMetricLabel"] {{
    color: var(--muted-text) !important;
    font-size: 0.78rem !important;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}}
/* Metric value */
[data-testid="metric-container"] [data-testid="stMetricValue"] {{
    color: var(--primary-text) !important;
    font-weight: 800 !important;
}}
/* Delta — positive */
[data-testid="metric-container"] [data-testid="stMetricDelta"] [class*="positive"] {{
    color: #4ADE80 !important;  /* bright green – readable on dark surface */
}}
/* Delta — negative */
[data-testid="metric-container"] [data-testid="stMetricDelta"] [class*="negative"] {{
    color: #F87171 !important;  /* bright red – readable on dark surface */
}}
/* Delta arrow icons */
[data-testid="stMetricDelta"] svg {{
    fill: currentColor !important;
}}

/* ── Tabs ──────────────────────────────────────────────────────────── */
.stTabs [data-baseweb="tab-list"] {{
    background-color: var(--surface-color) !important;
    border-bottom: 1px solid var(--border-color) !important;
    border-radius: 8px 8px 0 0 !important;
    gap: 0.25rem;
    padding: 0.25rem 0.5rem 0;
}}
.stTabs [data-baseweb="tab"] {{
    background: transparent !important;
    color: var(--muted-text) !important;
    font-weight: 600 !important;
    border-radius: 6px 6px 0 0 !important;
    border: none !important;
    padding: 0.5rem 1rem !important;
    transition: color 0.2s ease !important;
}}
.stTabs [data-baseweb="tab"]:hover {{
    color: var(--primary-text) !important;
    background: rgba(255,255,255,0.05) !important;
}}
.stTabs [aria-selected="true"] {{
    color: var(--primary-accent) !important;
    border-bottom: 2px solid var(--primary-accent) !important;
    background: transparent !important;
}}

/* ── Alerts & Info Boxes ─────────────────────────────────────────────── */
[data-testid="stAlert"] {{
    border-radius: 10px !important;
    border-left: 4px solid var(--primary-accent) !important;
    background-color: var(--surface-color) !important;
    color: var(--primary-text) !important;
}}

/* ── File Uploader ─────────────────────────────────────────────────── */
[data-testid="stFileUploader"] {{
    border: 2px dashed var(--primary-accent) !important;
    border-radius: 12px !important;
    background: var(--surface-color) !important;
    padding: 1rem !important;
}}
[data-testid="stFileUploader"] label {{
    color: var(--muted-text) !important;
}}
/* Dropzone inner area — must be explicit white/surface, NOT transparent,
   otherwise the browser renders a dark default underneath */
[data-testid="stFileUploadDropzone"],
[data-testid="stFileUploadDropzone"] > section,
[data-testid="stFileUploadDropzone"] > div {{
    background-color: var(--surface-color) !important;
    color: var(--primary-text) !important;
}}
[data-testid="stFileUploadDropzone"] span,
[data-testid="stFileUploadDropzone"] p {{
    color: var(--primary-text) !important;
}}
[data-testid="stFileUploadDropzone"] small,
[data-testid="stFileUploadDropzone"] [data-testid="stFileUploaderDropzoneInstructions"] small {{
    color: var(--muted-text) !important;
}}
/* Upload icon */
[data-testid="stFileUploadDropzone"] svg {{
    fill: var(--primary-accent) !important;
    color: var(--primary-accent) !important;
}}

/* ── Expander ──────────────────────────────────────────────────────── */
details {{
    background: var(--surface-color) !important;
    border: 1px solid var(--border-color) !important;
    border-radius: 8px !important;
}}
details summary {{
    color: var(--primary-accent) !important;
    font-weight: 600 !important;
    padding: 0.5rem 0.75rem;
}}

/* ── Dividers ──────────────────────────────────────────────────────── */
hr {{
    border-color: var(--border-color) !important;
}}

/* ── Spinner ───────────────────────────────────────────────────────── */
[data-testid="stSpinner"] > div {{
    border-top-color: var(--primary-accent) !important;
}}

/* ── Scrollbar ─────────────────────────────────────────────────────── */
::-webkit-scrollbar {{ width: 6px; height: 6px; }}
::-webkit-scrollbar-track {{ background: var(--bg-color); }}
::-webkit-scrollbar-thumb {{
    background: var(--border-color);
    border-radius: 4px;
}}
::-webkit-scrollbar-thumb:hover {{
    background: var(--primary-accent);
}}

/* ── Markdown headings inside main content ───────────────────────── */
.main h1, .main h2, .main h3 {{
    color: var(--primary-text) !important;
}}
p, span, li, label {{
    color: var(--primary-text);
}}

/* ── Radio buttons ─────────────────────────────────────────────────── */
.stRadio > div > label {{
    color: var(--primary-text) !important;
}}
"""

    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# Plotly Chart Theming
# ─────────────────────────────────────────────────────────────────────────────

def apply_chart_theme(fig, role: str = "Guest"):
    """
    Apply the active role-based theme to a Plotly figure.

    Parameters
    ----------
    fig  : plotly.graph_objects.Figure
        The figure to update in-place.
    role : str
        One of 'Guest', 'Owner', or 'Employee'.

    Returns
    -------
    plotly.graph_objects.Figure
        The same figure (mutated), for easy chaining.
    """
    palette = _PALETTES.get(role, _PALETTES["Guest"])
    accent  = palette["primary_accent"]
    colorway = palette["colorway"]

    fig.update_layout(
        # Use Plotly's built-in white template as a base for light theme
        template="plotly_white",

        # Transparent backgrounds so the Streamlit light surface shows through
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",

        # Role-specific dominant color palette
        colorway=colorway,

        # Typography — Inter font, muted text colours
        font=dict(
            family="Inter, sans-serif",
            color="#666666",
            size=13,
        ),

        # Axes & grid lines
        xaxis=dict(
            showgrid=False,
            zeroline=False,
            linecolor="#E0E0E0",
            tickcolor="#E0E0E0",
            tickfont=dict(color="#666666"),
        ),
        yaxis=dict(
            gridcolor="#F0F0F0",
            zeroline=False,
            linecolor="#E0E0E0",
            tickcolor="#E0E0E0",
            tickfont=dict(color="#666666"),
        ),

        # Legend
        legend=dict(
            bgcolor="rgba(255,255,255,0.8)",
            bordercolor="#E0E0E0",
            borderwidth=1,
            font=dict(color="#121212"),
        ),

        # Title
        title_font=dict(
            family="Inter, sans-serif",
            color="#121212",
            size=15,
        ),

        # Margins
        margin=dict(t=50, b=30, l=30, r=20),
    )

    # Override the primary trace colour to the role accent
    # (works for bar, scatter, line – pie uses colorway automatically)
    fig.update_traces(
        marker_color=accent,
        selector=dict(type="bar"),
    )
    fig.update_traces(
        line_color=accent,
        selector=dict(type="scatter"),
    )

    return fig


# ─────────────────────────────────────────────────────────────────────────────
# Convenience helper – derive role from session state
# ─────────────────────────────────────────────────────────────────────────────

def get_active_role() -> str:
    """
    Return the active theme role derived from session state.

    - Not logged in           → 'Guest'
    - Logged in as 'Owner'    → 'Owner'
    - Logged in as 'Employee' → 'Employee'
    """
    if not st.session_state.get("logged_in", False):
        return "Guest"
    return st.session_state.get("role", "Employee")
