import streamlit as st
import sys
import os
from streamlit_option_menu import option_menu
import streamlit.components.v1 as components

# ── Path setup ────────────────────────────────────────────────────────────────
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ── Page config (MUST be first Streamlit call) ────────────────────────────────
st.set_page_config(
    page_title="Feedlytic – SME Feedback Analytics",
    page_icon="🔮",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Imports ───────────────────────────────────────────────────────────────────
from database.db_connection import init_database
from modules.auth import show_login, show_signup, is_logged_in, logout, show_profile_page
from modules.upload import show_upload_page
from modules.dashboard import show_employee_dashboard, show_owner_dashboard
from modules.insights import show_insights_page
from modules.report import show_report_page, show_owner_reports_page, get_unread_report_count
from modules.theme import load_css, get_active_role


# ─────────────────────────────────────────────────────────────────────────────
# Dynamic role-based CSS injection
# ─────────────────────────────────────────────────────────────────────────────

if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False

_active_role = get_active_role()
load_css(_active_role)

# Bootstrap Icons CDN loaded in parent page (needed for logout ::before icon)
st.markdown(
    '<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.8.0/font/bootstrap-icons.css">',
    unsafe_allow_html=True
)

# JS injected via components.html to transparentise option_menu iframes
# (option_menu renders inside an iframe; parent CSS cannot reach inside it)
_SIDEBAR_IFRAME_FIX_JS = """<script>
(function(){
    function fix(){
        try{
            var s = window.parent.document.querySelector('[data-testid="stSidebar"]');
            if(!s) return;
            s.querySelectorAll('iframe').forEach(function(f){
                try{
                    var d = f.contentDocument || f.contentWindow.document;
                    if(d && d.body){
                        d.body.style.setProperty('background','transparent','important');
                        d.body.style.setProperty('background-color','transparent','important');
                    }
                    if(d && d.documentElement){
                        d.documentElement.style.setProperty('background','transparent','important');
                        d.documentElement.style.setProperty('background-color','transparent','important');
                    }
                }catch(e){}
            });
        }catch(e){}
    }
    fix();
    [100,400,1000,2500].forEach(function(t){ setTimeout(fix,t); });
    try{
        new MutationObserver(fix).observe(
            window.parent.document.body, {childList:true, subtree:true}
        );
    }catch(e){}
})();
</script>"""


def _fix_sidebar_iframe_bg():
    """Renders a 0-height JS component that makes sidebar iframes transparent."""
    components.html(_SIDEBAR_IFRAME_FIX_JS, height=0, scrolling=False)

# ── Global sidebar CSS: hamburger + logout styling ───────────────────────────────
st.markdown("""
<style>
/* ── Logout tile styling ── */
div[data-testid="stSidebar"] div.logout-tile-wrap div[data-testid="stButton"] > button,
div[data-testid="stSidebar"] div.logout-tile-wrap div.stButton > button {
    background: rgba(248,113,113,0.12) !important;
    border: 1px solid rgba(248,113,113,0.35) !important;
    color: #F87171 !important;
    font-weight: 600 !important;
    margin-bottom: 0 !important;
    border-radius: 10px !important;
    font-size: 0.93rem !important;
    padding: 0.68rem 1rem !important;
    text-align: left !important;
    justify-content: flex-start !important;
    width: 100% !important;
    transition: background 0.18s ease, border-color 0.18s ease,
                transform 0.12s ease, box-shadow 0.18s ease !important;
}
div[data-testid="stSidebar"] div.logout-tile-wrap div[data-testid="stButton"] > button:hover,
div[data-testid="stSidebar"] div.logout-tile-wrap div.stButton > button:hover {
    background: rgba(248,113,113,0.24) !important;
    border-color: rgba(248,113,113,0.55) !important;
    color: #F87171 !important;
    transform: translateX(3px) !important;
    box-shadow: 0 2px 14px rgba(248,113,113,0.25) !important;
}

/* ── Logout icon injected via Bootstrap Icons ::before (font is loaded by option_menu CDN) ── */
div[data-testid="stSidebar"] div.logout-tile-wrap + div[data-testid="element-container"] div[data-testid="stButton"] > button::before,
div[data-testid="stSidebar"] div.logout-tile-wrap + div[data-testid="element-container"] div.stButton > button::before {
    content: "\f1f9";
    font-family: "bootstrap-icons" !important;
    font-size: 1rem;
    margin-right: 0.45rem;
    vertical-align: -0.1em;
    line-height: 1;
}

/* ── Strip ALL black/default backgrounds from option_menu wrappers ── */
div[data-testid="stSidebar"] .nav,
div[data-testid="stSidebar"] .nav-pills,
div[data-testid="stSidebar"] ul.nav,
div[data-testid="stSidebar"] [class*="st-emotion-cache"]:has(ul.nav),
div[data-testid="stSidebar"] [class*="st-emotion-cache"] > ul {
    background: transparent !important;
    background-color: transparent !important;
}
div[data-testid="stSidebar"] div[data-testid="stVerticalBlock"] > div[class*="st-emotion-cache"] {
    background: transparent !important;
    background-color: transparent !important;
    box-shadow: none !important;
}

/* ── Sidebar bottom spacer for logout ── */
[data-testid="stSidebarUserContent"] {
    position: static !important;
    padding-bottom: 6rem !important;
    padding-top: 1rem !important;
}
section[data-testid="stSidebar"] > div:first-child > div:first-child {
    padding-top: 1rem !important;
}

/* ── Hamburger / collapse button ── */
button[data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"] button,
header button[aria-label="Open sidebar"],
header button[aria-label="Close sidebar"] {
    width: 48px !important;
    height: 48px !important;
    min-width: 48px !important;
    min-height: 48px !important;
    border-radius: 12px !important;
    background: rgba(255,255,255,0.08) !important;
    border: 1px solid rgba(255,255,255,0.13) !important;
    transition: background 0.2s ease, transform 0.15s ease !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
}
button[data-testid="stSidebarCollapsedControl"]:hover,
[data-testid="collapsedControl"] button:hover,
header button[aria-label="Open sidebar"]:hover,
header button[aria-label="Close sidebar"]:hover {
    background: rgba(255,255,255,0.16) !important;
    transform: scale(1.07) !important;
}

/* ── Hide the Close button inside the sidebar ── */
section[data-testid="stSidebar"] button[aria-label="Close sidebar"] {
    display: none !important;
}

/* ── Logout confirmation dialog — centred on screen ── */
[data-testid="stDialog"] > div {
    top: 50% !important;
    left: 50% !important;
    transform: translate(-50%, -50%) !important;
    position: fixed !important;
    margin: 0 !important;
}
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# Database initialisation
# ─────────────────────────────────────────────────────────────────────────────

@st.cache_resource
def _init_db():
    return init_database()


db_ok = _init_db()


# ─────────────────────────────────────────────────────────────────────────────
# Logout confirmation dialog
# ─────────────────────────────────────────────────────────────────────────────

@st.dialog("🚪 Confirm Logout")
def _logout_confirm_dialog():
    st.markdown(
        "<p style='font-size:1rem;color:#111827;margin:0 0 1.25rem;'>"
        "Are you sure you want to log out?</p>",
        unsafe_allow_html=True,
    )
    col_yes, col_no = st.columns(2)
    with col_yes:
        if st.button("✅ Confirm Logout", key="dlg_confirm_logout", use_container_width=True, type="primary"):
            logout()
    with col_no:
        if st.button("✖ Cancel", key="dlg_cancel_logout", use_container_width=True):
            # st.rerun() exits the dialog context and re-renders the full app,
            # which effectively closes the @st.dialog without logging out.
            st.rerun()


# ─────────────────────────────────────────────────────────────────────────────
# Sidebar brand (plain-text user info — NO card/box)
# ─────────────────────────────────────────────────────────────────────────────

def _render_sidebar_brand(name: str = None, subtitle: str = None):
    role = get_active_role()
    from modules.theme import _PALETTES
    accent = _PALETTES.get(role, _PALETTES["Guest"])["primary_accent"]

    user_html = ""
    if name:
        user_html = f"""
        <div style='margin-top:0.25rem; text-align:center;'>
            <div style='font-size:1.05rem; font-weight:700; color:{accent};
                        line-height:1.3;'>{name}</div>
            <div style='font-size:0.8rem; font-weight:400; color:#4B5563;
                        margin-top:2px;'>{subtitle or ""}</div>
        </div>"""

    # ── Logo image ──────────────────────────────────────────────────────────
    import base64
    def _get_base64_image(image_path):
        try:
            with open(image_path, "rb") as img_file:
                return base64.b64encode(img_file.read()).decode()
        except Exception:
            return ""

    if role == "Owner":
        logo_filename = "FEEDLYTIC LOGO 2.png.png"
    elif role == "Employee":
        logo_filename = "FEEDLYTIC LOGO 3.png.png"
    else:
        logo_filename = "FEEDLYTIC LOGO.png.png"

    logo_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", logo_filename)
    logo_b64 = _get_base64_image(logo_path)
    
    st.sidebar.markdown(f"""
        <div style='text-align:center; padding: 0.5rem 0 0.2rem; margin-top: -3.5rem;'>
            <img src="data:image/png;base64,{logo_b64}" style="width: 200px; display: block; margin: 0 auto;" />
        </div>
    """, unsafe_allow_html=True)

    if user_html:
        st.sidebar.markdown(user_html, unsafe_allow_html=True)

    st.sidebar.markdown("<hr style='margin:0.85rem 0 0.9rem; border-color:#E5E7EB;'/>", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# Logout tile helper (red-styled)
# ─────────────────────────────────────────────────────────────────────────────

def _logout_tile(btn_key: str) -> bool:
    """
    Logout button using st.button() — only returns True on an actual user click,
    never on passive reruns triggered by menu navigation.
    The ⏻ character (U+23FB Power Symbol) provides a professional icon.
    Red styling is applied via the .logout-tile-wrap CSS class.
    """
    st.sidebar.markdown(
        '<div class="logout-tile-wrap" style="display:none;"></div>',
        unsafe_allow_html=True,
    )
    return st.sidebar.button(
        "\u23fb  Logout",   # ⏻ U+23FB POWER SYMBOL — not an emoji, universally available
        key=btn_key,
        use_container_width=True,
    )


# ─────────────────────────────────────────────────────────────────────────────
# Auth page
# ─────────────────────────────────────────────────────────────────────────────

def _show_auth_page():
    import base64
    def _get_base64_image(image_path):
        try:
            with open(image_path, "rb") as img_file:
                return base64.b64encode(img_file.read()).decode()
        except Exception:
            return ""

    base_dir = os.path.dirname(os.path.abspath(__file__))
    bg_path = os.path.join(base_dir, "assets", "FEEDLYTIC BG.jpg.jpg")
    logo_path = os.path.join(base_dir, "assets", "FEEDLYTIC LOGO 1.png.png")
    
    bg_b64 = _get_base64_image(bg_path)
    logo_b64 = _get_base64_image(logo_path)

    st.markdown(f"""
        <style>
        [data-testid="stSidebar"],
        [data-testid="collapsedControl"],
        header {{
            display: none !important;
        }}
        .stApp {{
            background-color: #F9FAFB !important;
        }}
        [data-testid="stMainBlockContainer"], 
        [data-testid="stAppViewBlockContainer"],
        .block-container {{
            max-width: 50vw !important;
            width: 50vw !important;
            margin-left: 50vw !important;
            min-height: 100vh !important;
            display: flex !important;
            flex-direction: column !important;
            justify-content: center !important;
            padding: 2rem 5% !important;
            padding-top: 0 !important;
        }}
        div[data-testid="stForm"] {{
            max-height: 55vh !important;
            overflow-y: auto !important;
            padding-right: 0.5rem !important;
        }}
        div[data-testid="stForm"]::-webkit-scrollbar {{
            width: 6px;
        }}
        div[data-testid="stForm"]::-webkit-scrollbar-track {{
            background: transparent;
        }}
        div[data-testid="stForm"]::-webkit-scrollbar-thumb {{
            background-color: #CBD5E1;
            border-radius: 4px;
        }}
        </style>
        <div style="
            position: fixed;
            top: 0;
            left: 0;
            width: 50%;
            height: 100vh;
            background-image: url('data:image/jpeg;base64,{bg_b64}');
            background-size: cover;
            background-position: center;
            z-index: 1000;
            display: flex;
            align-items: center;
            justify-content: center;
            box-shadow: inset -10px 0 30px rgba(0,0,0,0.1);
        ">
            <img src="data:image/png;base64,{logo_b64}" style="max-width: 65%; max-height: 65%; object-fit: contain; filter: drop-shadow(0 8px 24px rgba(0,0,0,0.3));" />
        </div>
    """, unsafe_allow_html=True)

    st.markdown("<div style='max-width: 450px; margin: 0 auto; width: 100%;'>", unsafe_allow_html=True)

    if st.query_params.get("tab") == "signin":
        st.session_state["auth_tab"] = "🔑 Sign In"
        st.query_params.clear()

    if "auth_tab" not in st.session_state:
        st.session_state["auth_tab"] = "🔑 Sign In"

    st.markdown("""
        <style>
        div[data-testid="stHorizontalBlock"] > div[data-testid="stRadio"] > div {
            display: flex; gap: 0; border-bottom: 2px solid #E5E7EB; justify-content: center;
        }
        div[data-testid="stRadio"] label {
            padding: 0.6rem 1.6rem; cursor: pointer;
            color: #4B5563; font-weight: 600; font-size: 1rem;
            border-bottom: 3px solid transparent; margin-bottom: -2px;
            transition: color .15s;
        }
        div[data-testid="stRadio"] label:has(input:checked) {
            color: var(--primary-accent, #4A90E2) !important;
            border-bottom: 3px solid var(--primary-accent, #4A90E2) !important;
        }
        div[data-testid="stRadio"] label:hover { color: #111827; }
        div[data-testid="stRadio"] input[type="radio"] { display: none; }
        </style>
    """, unsafe_allow_html=True)

    active_tab = st.radio(
        "auth_tab_nav",
        ["🔑 Sign In", "✍️ Sign Up"],
        index=0 if st.session_state["auth_tab"] == "🔑 Sign In" else 1,
        horizontal=True,
        label_visibility="collapsed",
        key="auth_tab",
    )

    st.markdown("<div style='height:1.5rem'></div>", unsafe_allow_html=True)

    if active_tab == "🔑 Sign In":
        show_login()
    else:
        show_signup()

    st.markdown("</div>", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# Employee app
# ─────────────────────────────────────────────────────────────────────────────

def _show_employee_app():
    name = st.session_state.get("name", "Employee")
    _render_sidebar_brand(name=name, subtitle="Employee")
    _fix_sidebar_iframe_bg()   # JS fix: make option_menu iframes transparent

    if "emp_nav" not in st.session_state or not isinstance(st.session_state["emp_nav"], int):
        st.session_state["emp_nav"] = 0  # index into the labels list

    _EMP_LABELS = ["Analytics Dashboard", "Upload Data", "Generate Report", "My Profile"]
    _EMP_KEYS   = ["dashboard", "upload", "report", "profile"]

    with st.sidebar:
        selected = option_menu(
            menu_title=None,
            options=_EMP_LABELS,
            icons=["bar-chart-line", "cloud-upload", "file-earmark-text", "person"],
            default_index=st.session_state["emp_nav"],
            styles={
                "container":         {"padding": "0", "background-color": "transparent"},
                "icon":              {"font-size": "1.1rem"},
                "nav-link":          {
                    "font-size":     "1.05rem",
                    "font-weight":   "500",
                    "color":         "rgba(255,255,255,0.85)",
                    "padding":       "0.8rem 1rem",
                    "border-radius": "10px",
                    "margin-bottom": "0.2rem",
                    "--hover-color": "rgba(255,255,255,0.11)",
                },
                "nav-link-selected": {
                    "background-color": "rgba(255,255,255,0.18)",
                    "font-weight":      "700",
                    "color":            "#FFFFFF",
                    "padding":          "0.8rem 1rem",
                    "border-left":      "4px solid #FFFFFF",
                    "box-shadow":       "0 6px 24px rgba(0,0,0,0.45), 0 2px 8px rgba(0,0,0,0.3)",
                    "transform":        "translateY(-2px)",
                },
            },
        )

    new_idx = _EMP_LABELS.index(selected)
    if new_idx != st.session_state["emp_nav"]:
        st.session_state["emp_nav"] = new_idx
        st.rerun()

    # ── Pinned logout ────────────────────────────────────────────────────────
    st.sidebar.markdown(
        "<div style='flex:1 1 auto;min-height:1rem;'></div>"
        "<hr style='border-color:rgba(255,255,255,0.25);margin:0.5rem 0;'>",
        unsafe_allow_html=True,
    )
    if _logout_tile("_nav_logout_emp"):
        _logout_confirm_dialog()

    # ── Page routing ───────────────────────────────────────────────────────
    nav = _EMP_KEYS[st.session_state["emp_nav"]]
    if nav == "dashboard":
        show_employee_dashboard()
    elif nav == "upload":
        show_upload_page()
    elif nav == "report":
        show_report_page()
    elif nav == "profile":
        show_profile_page()


# ─────────────────────────────────────────────────────────────────────────────
# Owner app
# ─────────────────────────────────────────────────────────────────────────────

def _show_owner_app():
    name   = st.session_state.get("name", "Owner")
    biz_id = st.session_state.get("businessID", "—")
    _fix_sidebar_iframe_bg()   # JS fix: make option_menu iframes transparent

    try:
        from database.db_connection import execute_query
        rows = execute_query(
            "SELECT businessName FROM Business WHERE businessID = %s",
            (biz_id,), fetch=True
        )
        biz_name = rows[0]["businessName"] if rows else f"#{biz_id}"
    except Exception:
        biz_name = f"#{biz_id}"

    _render_sidebar_brand(name=name, subtitle=biz_name)

    if "owner_nav" not in st.session_state or not isinstance(st.session_state["owner_nav"], int):
        st.session_state["owner_nav"] = 0  # index

    unread = get_unread_report_count(biz_id)
    report_label = f"Report ({unread} new)" if unread > 0 else "Report"

    _OWNER_LABELS = ["Dashboard", "AI Insights", report_label, "My Profile"]
    _OWNER_KEYS   = ["dashboard", "insights", "reports", "profile"]

    with st.sidebar:
        selected = option_menu(
            menu_title=None,
            options=_OWNER_LABELS,
            icons=["house", "lightbulb", "file-earmark-text", "person"],
            default_index=st.session_state["owner_nav"],
            styles={
                "container":         {"padding": "0", "background-color": "transparent"},
                "icon":              {"font-size": "1.1rem"},
                "nav-link":          {
                    "font-size":     "1.05rem",
                    "font-weight":   "500",
                    "color":         "rgba(255,255,255,0.85)",
                    "padding":       "0.8rem 1rem",
                    "border-radius": "10px",
                    "margin-bottom": "0.2rem",
                    "--hover-color": "rgba(255,255,255,0.11)",
                },
                "nav-link-selected": {
                    "background-color": "rgba(255,255,255,0.18)",
                    "font-weight":      "700",
                    "color":            "#FFFFFF",
                    "padding":          "0.8rem 1rem",
                    "border-left":      "4px solid #FFFFFF",
                    "box-shadow":       "0 6px 24px rgba(0,0,0,0.45), 0 2px 8px rgba(0,0,0,0.3)",
                    "transform":        "translateY(-2px)",
                },
            },
        )

    new_idx = _OWNER_LABELS.index(selected)
    if new_idx != st.session_state["owner_nav"]:
        st.session_state["owner_nav"] = new_idx
        st.rerun()

    # ── Pinned logout ─────────────────────────────────────────────────────
    st.sidebar.markdown(
        "<div style='flex:1 1 auto;min-height:1rem;'></div>"
        "<hr style='border-color:rgba(255,255,255,0.25);margin:0.5rem 0;'>",
        unsafe_allow_html=True,
    )
    if _logout_tile("_nav_logout_own"):
        _logout_confirm_dialog()

    # ── Page routing ───────────────────────────────────────────────────────
    nav = _OWNER_KEYS[st.session_state["owner_nav"]]
    if nav == "dashboard":
        show_owner_dashboard()
    elif nav == "insights":
        show_insights_page()
    elif nav == "reports":
        show_owner_reports_page()
    elif nav == "profile":
        show_profile_page()


# ─────────────────────────────────────────────────────────────────────────────
# Main router
# ─────────────────────────────────────────────────────────────────────────────

def main():
    if not db_ok:
        st.error(
            "❌ **Database connection failed.**\n\n"
            "Please ensure XAMPP MySQL is running and the credentials are correct.\n"
            "- Host: localhost\n- User: root\n- Password: (empty)\n- Database: feedlytic_db"
        )
        st.stop()

    if not is_logged_in():
        _show_auth_page()
    else:
        role = st.session_state.get("role", "Employee")
        if role == "Owner":
            _show_owner_app()
        else:
            _show_employee_app()


if __name__ == "__main__":
    main()
