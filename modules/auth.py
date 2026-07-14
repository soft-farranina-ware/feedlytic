import re
import hashlib
import streamlit as st
from database.db_connection import execute_query, generate_business_id, generate_user_id


# ─────────────────────────────────────────────────────────────────────────────
# Utility helpers
# ─────────────────────────────────────────────────────────────────────────────

def hash_password(password: str) -> str:
    """Return a SHA-256 hex digest of the given password."""
    return hashlib.sha256(password.encode()).hexdigest()


def is_logged_in() -> bool:
    return st.session_state.get("logged_in", False)


def get_current_user():
    return st.session_state.get("user", None)


def logout():
    for key in ["logged_in", "user", "role", "userID", "businessID", "name"]:
        st.session_state.pop(key, None)
    st.rerun()


def _is_valid_email(email: str) -> bool:
    """Basic email format check: must contain '@' and a '.' after '@'."""
    pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    return bool(re.match(pattern, email.strip()))


def _is_valid_full_name(name: str) -> bool:
    """Full name must have at least two words (first + last name)."""
    return len(name.strip().split()) >= 2


def _is_valid_password(password: str) -> bool:
    """Password: min 8 chars, at least one letter, at least one digit."""
    if len(password) < 8:
        return False
    return any(c.isalpha() for c in password) and any(c.isdigit() for c in password)


# ─────────────────────────────────────────────────────────────────────────────
# Login  (by UserID + password)
# ─────────────────────────────────────────────────────────────────────────────

def show_login():
    st.markdown("""
        <div style='text-align:center; margin-bottom: 1.5rem;'>
            <h2 style='color:var(--primary-accent,#4A90E2); font-weight:800; letter-spacing:-1px;'>Welcome back 👋</h2>
            <p style='color:var(--muted-text,#4B5563);'>Sign in with your <strong>User ID</strong> and password</p>
        </div>
    """, unsafe_allow_html=True)

    # Hint box
    st.markdown("""
        <div style='background:rgba(74,144,226,0.10);border:1px solid rgba(74,144,226,0.3);
                    border-radius:8px;padding:0.65rem 1rem;margin-bottom:1rem;font-size:0.85rem;
                    color:var(--primary-text,#111827);'>
            🔑 &nbsp;Your User ID was shown after you registered.<br>
            &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Format: <code>OWN-001</code> (Owner) &nbsp;|&nbsp; <code>EMP-001</code> (Employee)
        </div>
    """, unsafe_allow_html=True)

    with st.form("login_form"):
        user_id_input = st.text_input("🪪 User ID", placeholder="e.g. OWN-001 or EMP-001")
        password      = st.text_input("🔒 Password", type="password", placeholder="Your password")
        submitted     = st.form_submit_button("Sign In", use_container_width=True)

    if submitted:
        uid = user_id_input.strip().upper()
        if not uid or not password:
            st.error("⚠️ Please fill in both User ID and Password.")
            return

        rows = execute_query(
            """
            SELECT u.*, b.businessName
            FROM User u
            LEFT JOIN Business b ON u.businessID = b.businessID
            WHERE u.userID = %s AND u.password = %s
            """,
            (uid, hash_password(password)),
            fetch=True
        )
        if rows:
            user = rows[0]
            st.session_state["logged_in"]  = True
            st.session_state["user"]       = user
            st.session_state["role"]       = user["role"]
            st.session_state["userID"]     = user["userID"]
            st.session_state["businessID"] = user["businessID"]
            st.session_state["name"]       = user["name"]
            st.success(f"✅ Welcome, {user['name']}!")
            st.rerun()
        else:
            st.error("❌ Invalid User ID or Password. Please check and try again.")


# ─────────────────────────────────────────────────────────────────────────────
# Sign-up success popup  (shown as a modal over the sign-up form)
# ─────────────────────────────────────────────────────────────────────────────

@st.dialog("Registration Successful", width="small")
def _show_success_popup(user_id: str, biz_id: str = None, biz_name: str = None):
    """Modal dialog that shows the user's new credentials after sign-up."""
    
    st.success(" Your account has been created!")
    st.warning("⚠️ Save these credentials now — you won't see them again.")
    st.divider()

    st.markdown("**🪶 Your User ID** *(use this to log in)*")
    st.code(user_id, language=None)

    if biz_id:
        st.markdown("**🏢 Your Business ID** *(share this with your employees)*")
        st.code(biz_id, language=None)
        st.caption(
            "📋 Employees need this Business ID when registering "
            "to join your business."
        )

    if biz_name:
        st.info(f"✅ You have successfully joined **{biz_name}**.")

    st.divider()
    if st.button("✅ Got it! Go to Sign In", use_container_width=True, type="primary"):
        # Use query params to signal the tab choice across the rerun,
        # since session_state flags can't switch st.tabs directly.
        st.query_params["tab"] = "signin"
        st.rerun()


# ─────────────────────────────────────────────────────────────────────────────
# Signup
# ─────────────────────────────────────────────────────────────────────────────

def show_signup():
    # ── Show credentials popup if user just registered ──────────────────────────────
    if "signup_result" in st.session_state:
        data = st.session_state.pop("signup_result")
        _show_success_popup(**data)

    st.markdown("""
        <div style='text-align:center; margin-bottom: 1.5rem;'>
            <h2 style='color:var(--primary-accent,#4A90E2); font-weight:800; letter-spacing:-1px;'>Create your account ✨</h2>
            <p style='color:var(--muted-text,#4B5563);'>Join Feedlytic and start analysing your customer feedback</p>
        </div>
    """, unsafe_allow_html=True)

    role_choice = st.radio(
        "I am a:",
        ["Owner (New Business)", "Employee (Join existing business)"],
        horizontal=True
    )
    is_owner = role_choice.startswith("Owner")

    with st.form("signup_form"):
        name     = st.text_input("👤 Full Name",  placeholder="Ahmad bin Ali")
        email    = st.text_input("📧 Email",       placeholder="you@example.com")
        password = st.text_input("🔒 Password",   type="password",
                                  placeholder="Min. 8 chars, include letters & numbers")
        confirm  = st.text_input("🔒 Confirm Password", type="password",
                                  placeholder="Repeat your password")

        if is_owner:
            st.markdown("---")
            st.markdown("**🏢 Business Details**")
            biz_name     = st.text_input("Business Name",
                                          placeholder="My Awesome Shop")
            biz_industry = st.selectbox("Industry Type", [
                "F&B / Restaurant", "Retail", "E-commerce", "Logistics",
                "Healthcare", "Education", "Beauty & Wellness", "Other"
            ])
            biz_location = st.text_input("Business Location",
                                          placeholder="Kuala Lumpur, Malaysia")
        else:
            st.markdown("---")
            st.markdown("**🔗 Join a Business**")
            biz_id_input = st.text_input(
                "Business ID (given by your Owner)",
                placeholder="e.g. BIZ-001"
            )

        submitted = st.form_submit_button("Create Account", use_container_width=True)

    if not submitted:
        return

    # ── Validation ────────────────────────────────────────────────────────────────────
    errors = []

    # Full name — required + at least two words
    if not name.strip():
        errors.append("👤 Full Name is required.")
    elif not _is_valid_full_name(name):
        errors.append("👤 Full Name must include at least a first and last name (e.g. Ahmad Ali).")

    # Email — required + valid format
    if not email.strip():
        errors.append("📧 Email is required.")
    elif not _is_valid_email(email):
        errors.append("📧 Email must be a valid format (e.g. user@example.com).")

    # Password — required + min 8 chars + letter + digit
    if not password:
        errors.append("🔒 Password is required.")
    elif not _is_valid_password(password):
        errors.append(
            "🔒 Password must be at least 8 characters long and contain "
            "at least one letter and one number."
        )

    # Confirm password
    if not confirm:
        errors.append("🔒 Please confirm your password.")
    elif password and confirm and password != confirm:
        errors.append("🔒 Passwords do not match.")

    # Role-specific fields
    biz_db_row = None  # cached DB result for employee path
    if is_owner:
        if not biz_name.strip():
            errors.append("🏢 Business Name is required.")
    else:
        bid = biz_id_input.strip().upper()
        if not bid:
            errors.append("🔗 Business ID is required.")
        else:
            biz_db_row = execute_query(
                "SELECT businessID, businessName FROM Business WHERE businessID = %s",
                (bid,),
                fetch=True
            )
            if not biz_db_row:
                errors.append(
                    f"🔗 Business ID '{bid}' does not exist. "
                    "Please verify the ID with your Owner."
                )

    if errors:
        for err in errors:
            st.error(f"⚠️ {err}")
        return

    # ── Duplicate email check ──────────────────────────────────────────────────────────
    existing = execute_query(
        "SELECT userID FROM User WHERE email = %s",
        (email.strip(),),
        fetch=True
    )
    if existing:
        st.error("❌ An account with this email already exists.")
        return

    hashed = hash_password(password)

    # ── Owner path ───────────────────────────────────────────────────────────────────
    if is_owner:
        biz_id  = generate_business_id()
        user_id = generate_user_id("Owner")

        execute_query(
            "INSERT INTO Business (businessID, businessName, industryType, businessLocation) "
            "VALUES (%s, %s, %s, %s)",
            (biz_id, biz_name.strip(), biz_industry, biz_location.strip())
        )
        execute_query(
            "INSERT INTO User (userID, businessID, email, name, password, role) "
            "VALUES (%s, %s, %s, %s, %s, 'Owner')",
            (user_id, biz_id, email.strip(), name.strip(), hashed)
        )

        # Store credentials and rerun → dialog shows on next render
        st.session_state["signup_result"] = {"user_id": user_id, "biz_id": biz_id}
        st.rerun()

    # ── Employee path ──────────────────────────────────────────────────────────
    else:
        bid     = biz_id_input.strip().upper()
        biz_row = biz_db_row[0]  # already fetched and validated above

        user_id = generate_user_id("Employee")
        execute_query(
            "INSERT INTO User (userID, businessID, email, name, password, role) "
            "VALUES (%s, %s, %s, %s, %s, 'Employee')",
            (user_id, bid, email.strip(), name.strip(), hashed)
        )

        # Store credentials and rerun → dialog shows on next render
        st.session_state["signup_result"] = {
            "user_id":  user_id,
            "biz_name": biz_row["businessName"]
        }
        st.rerun()


# ─────────────────────────────────────────────────────────────────────────────
# Manage Profile
# ─────────────────────────────────────────────────────────────────────────────

def show_profile_page():
    st.markdown("""
        <h2 style='color:var(--primary-accent,#4A90E2);font-weight:800;'>Manage Profile</h2>
        <p style='color:var(--muted-text,#4B5563);'>Update your name or change your password.</p>
    """, unsafe_allow_html=True)

    user_id      = st.session_state.get("userID")
    current_name = st.session_state.get("name", "")

    # Show IDs
    st.markdown(f"""
        <div style='background:#FFFFFF;border:1px solid #E5E7EB;border-radius:8px;
                    padding:0.75rem 1rem;margin-bottom:1rem;display:flex;gap:2rem;'>
            <div>
                <div style='font-size:0.72rem;color:#4B5563;text-transform:uppercase;
                            letter-spacing:.08em;'>Your User ID</div>
                <div style='font-size:1.1rem;font-weight:800;
                            color:var(--primary-accent,#4A90E2);'>{user_id}</div>
            </div>
            <div>
                <div style='font-size:0.72rem;color:#4B5563;text-transform:uppercase;
                            letter-spacing:.08em;'>Role</div>
                <div style='font-size:1.1rem;font-weight:700;color:#111827;'>
                    {st.session_state.get('role','—')}
                </div>
            </div>
        </div>
    """, unsafe_allow_html=True)

    # ── Update Name ────────────────────────────────────────────────────────────
    st.markdown("#### Update Name")
    with st.form("profile_name_form"):
        new_name  = st.text_input("Full Name", value=current_name,
                                   placeholder="Your full name")
        save_name = st.form_submit_button("💾 Save Name", use_container_width=True)

    if save_name:
        if not new_name.strip():
            st.error("Name cannot be empty.")
        else:
            execute_query(
                "UPDATE User SET name = %s WHERE userID = %s",
                (new_name.strip(), user_id)
            )
            st.session_state["name"] = new_name.strip()
            st.success("✅ Name updated successfully!")

    st.markdown("---")

    # ── Update Email ───────────────────────────────────────────────────────────
    st.markdown("#### Update Email")

    # Fetch the current email from the database (source of truth)
    _email_row = execute_query(
        "SELECT email FROM User WHERE userID = %s",
        (user_id,), fetch=True
    )
    current_email = _email_row[0]["email"] if _email_row else ""

    with st.form("profile_email_form"):
        new_email  = st.text_input("New Email Address", value=current_email,
                                    placeholder="you@example.com")
        save_email = st.form_submit_button("📧 Save Email", use_container_width=True)

    if save_email:
        new_email = new_email.strip()
        if not new_email:
            st.error("⚠️ Email cannot be empty.")
        elif not _is_valid_email(new_email):
            st.error("⚠️ Please enter a valid email address (e.g. user@example.com).")
        elif new_email == current_email:
            st.info("ℹ️ That is already your current email — no changes were made.")
        else:
            # Check for duplicate email across other users
            duplicate = execute_query(
                "SELECT userID FROM User WHERE email = %s AND userID != %s",
                (new_email, user_id), fetch=True
            )
            if duplicate:
                st.error("❌ This email is already in use by another account.")
            else:
                execute_query(
                    "UPDATE User SET email = %s WHERE userID = %s",
                    (new_email, user_id)
                )
                # Keep session_state in sync if email is stored there
                if "user" in st.session_state and isinstance(st.session_state["user"], dict):
                    st.session_state["user"]["email"] = new_email
                st.success("✅ Email updated successfully!")

    st.markdown("---")

    # ── Change Password ────────────────────────────────────────────────────────
    st.markdown("#### Change Password")
    with st.form("profile_password_form"):
        current_pw = st.text_input("Current Password", type="password",
                                    placeholder="Enter current password")
        new_pw     = st.text_input("New Password",     type="password",
                                    placeholder="Min. 8 characters")
        confirm_pw = st.text_input("Confirm New Password", type="password",
                                    placeholder="Repeat new password")
        save_pw    = st.form_submit_button("🔑 Update Password", use_container_width=True)

    if save_pw:
        errors = []
        if not all([current_pw, new_pw, confirm_pw]):
            errors.append("Please fill in all password fields.")
        elif len(new_pw) < 8:
            errors.append("New password must be at least 8 characters.")
        elif new_pw != confirm_pw:
            errors.append("New passwords do not match.")

        if errors:
            for err in errors:
                st.error(f"⚠️ {err}")
        else:
            hashed_current = hash_password(current_pw)
            row = execute_query(
                "SELECT userID FROM User WHERE userID = %s AND password = %s",
                (user_id, hashed_current), fetch=True
            )
            if not row:
                st.error("❌ Current password is incorrect.")
            else:
                execute_query(
                    "UPDATE User SET password = %s WHERE userID = %s",
                    (hash_password(new_pw), user_id)
                )
                st.success("✅ Password updated successfully!")
