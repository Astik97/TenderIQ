import bcrypt
import pymysql

from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session
)

from backend.services.otp_service import (
    can_send_otp,
    generate_otp,
    send_otp_email,
    store_otp,
    verify_otp
)
from backend.utils.db import get_connection
from backend.utils.redis_client import (
    cache_user_profile,
    invalidate_user_profile
)

auth_bp = Blueprint("auth", __name__)


# =========================================================
# Home
# =========================================================

@auth_bp.route("/")
def home():
    return render_template("index.html")


# =========================================================
# Register
# =========================================================

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        if len(password) < 8:
            flash("Password must be at least 8 characters long.", "error")
            return redirect("/register")

        conn = None
        cursor = None

        try:
            conn = get_connection()
            cursor = conn.cursor(pymysql.cursors.DictCursor)

            cursor.execute(
                "SELECT id FROM users WHERE email = %s",
                (email,)
            )
            if cursor.fetchone():
                flash("Email already exists. Please use a different email.", "error")
                return redirect("/register")

            hashed_password = bcrypt.hashpw(
                password.encode("utf-8"),
                bcrypt.gensalt()
            ).decode("utf-8")

            cursor.execute(
                """
                INSERT INTO users
                (
                    username,
                    email,
                    password_hash,
                    is_verified,
                    two_factor_enabled
                )
                VALUES (%s, %s, %s, 0, 0)
                """,
                (username, email, hashed_password)
            )
            conn.commit()

            flash("Registration successful! Log in to verify your email via OTP.", "success")
            return redirect("/login")

        except Exception as e:
            if conn:
                conn.rollback()
            flash(f"Registration failed: {e}", "error")
            return redirect("/register")

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    return render_template("register.html")


# =========================================================
# Login (Step 1: Email & Password -> Trigger OTP)
# =========================================================

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        conn = None
        cursor = None

        try:
            conn = get_connection()
            cursor = conn.cursor(pymysql.cursors.DictCursor)

            cursor.execute(
                """
                SELECT id, username, email, password_hash, is_verified, two_factor_enabled
                FROM users
                WHERE email = %s
                """,
                (email,)
            )
            user = cursor.fetchone()

        except Exception as e:
            flash(f"Login error: {e}", "error")
            return redirect("/login")

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

        if user and bcrypt.checkpw(
            password.encode("utf-8"),
            user["password_hash"].encode("utf-8")
        ):
            # First-time login verification OR recurring two-step verification
            if not user["is_verified"] or user["two_factor_enabled"]:
                purpose = "first_login" if not user["is_verified"] else "2fa_login"
                label = (
                    "First-Time Account Verification"
                    if purpose == "first_login"
                    else "Two-Step Verification"
                )

                otp = generate_otp()
                stored, store_msg = store_otp(user["email"], purpose, otp)
                if not stored:
                    flash(store_msg, "error")
                    return redirect("/login")

                email_sent = send_otp_email(user["email"], otp, purpose=label)
                if not email_sent:
                    flash("Failed to send OTP email. Please try again later.", "error")
                    return redirect("/login")

                session["pending_user_id"] = user["id"]
                session["otp_email"] = user["email"]
                session["otp_purpose"] = purpose

                flash("A 6-digit OTP has been sent to your registered email.", "info")
                return redirect("/verify-otp")

            # Direct login only if already verified AND user manually disabled 2FA
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            cache_user_profile(
                user["id"],
                user["username"],
                user["email"],
                user["two_factor_enabled"]
            )

            flash(f"Welcome back, {user['username']}!", "success")
            return redirect("/dashboard")

        flash("Unable to login. Please check your email and password.", "error")

    return render_template("login.html")


# =========================================================
# Verify OTP (Step 2: Complete First Verification / 2FA)
# =========================================================

@auth_bp.route("/verify-otp", methods=["GET", "POST"])
def verify_otp_route():
    email = session.get("otp_email")
    purpose = session.get("otp_purpose")
    pending_user_id = session.get("pending_user_id")

    if not email or not purpose or not pending_user_id:
        flash("Verification session expired. Please log in again.", "error")
        return redirect("/login")

    if request.method == "GET":
        return render_template("verify_otp.html", email=email, purpose=purpose)

    submitted_otp = request.form.get("otp", "").strip()
    if not submitted_otp:
        flash("Please enter the 6-digit OTP.", "error")
        return redirect("/verify-otp")

    is_valid, message = verify_otp(email, purpose, submitted_otp)
    if not is_valid:
        flash(message, "error")
        return redirect("/verify-otp")

    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor(pymysql.cursors.DictCursor)

        # Activate verification and two-step verification on first login
        if purpose == "first_login":
            cursor.execute(
                """
                UPDATE users
                SET is_verified = 1, two_factor_enabled = 1
                WHERE id = %s
                """,
                (pending_user_id,)
            )
            conn.commit()

        cursor.execute(
            """
            SELECT id, username, email, two_factor_enabled
            FROM users
            WHERE id = %s
            """,
            (pending_user_id,)
        )
        user = cursor.fetchone()

        if not user:
            flash("User account not found.", "error")
            return redirect("/login")

        session.pop("pending_user_id", None)
        session.pop("otp_email", None)
        session.pop("otp_purpose", None)

        session["user_id"] = user["id"]
        session["username"] = user["username"]
        cache_user_profile(
            user["id"],
            user["username"],
            user["email"],
            user["two_factor_enabled"]
        )

        if purpose == "first_login":
            flash(
                "Email verified! Two-step verification is now active for future logins.",
                "success"
            )
        else:
            flash(f"Welcome back, {user['username']}!", "success")

        return redirect("/dashboard")

    except Exception as e:
        if conn:
            conn.rollback()
        flash(f"Verification failed: {e}", "error")
        return redirect("/login")

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# =========================================================
# Resend OTP
# =========================================================

@auth_bp.route("/resend-otp", methods=["POST"])
def resend_otp():
    email = session.get("otp_email")
    purpose = session.get("otp_purpose")

    if not email or not purpose:
        flash("Verification session expired. Please log in again.", "error")
        return redirect("/login")

    allowed, remaining = can_send_otp(email)
    if not allowed:
        flash(f"Please wait {remaining} second(s) before requesting a new OTP.", "warning")
        return redirect("/verify-otp")

    otp = generate_otp()
    stored, store_msg = store_otp(email, purpose, otp)
    if not stored:
        flash(store_msg, "error")
        return redirect("/verify-otp")

    send_otp_email(email, otp, purpose="Verification")
    flash("A new OTP has been sent to your email.", "info")
    return redirect("/verify-otp")


# =========================================================
# Toggle Two-Step Verification
# =========================================================

@auth_bp.route("/settings/toggle-2fa", methods=["POST"])
def toggle_2fa():
    if "user_id" not in session:
        flash("Please log in first.", "error")
        return redirect("/login")

    enable = 1 if request.form.get("enable_2fa") == "1" else 0
    user_id = session["user_id"]

    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE users SET two_factor_enabled = %s WHERE id = %s",
            (enable, user_id)
        )
        conn.commit()
        invalidate_user_profile(user_id)
        flash(
            f"Two-step verification {'enabled' if enable else 'disabled'}.",
            "success"
        )
    except Exception as e:
        if conn:
            conn.rollback()
        flash(f"Unable to update two-step verification: {e}", "error")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    return redirect("/dashboard")


# =========================================================
# Logout
# =========================================================

@auth_bp.route("/logout")
def logout():
    user_id = session.get("user_id")
    if user_id:
        invalidate_user_profile(user_id)
    session.clear()
    flash("Logged out successfully.", "success")
    return redirect("/login")
