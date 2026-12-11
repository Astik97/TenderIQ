import os
import secrets
import smtplib
import ssl
from pathlib import Path
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr
from dotenv import load_dotenv
import redis
from backend.utils.redis_client import get_redis_client

# Always load .env from the project root (A:\tender_comparison_system\.env)
BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")

OTP_TTL_SECONDS = 300       # 5 minutes
RESEND_COOLDOWN_SECONDS = 60
MAX_OTP_ATTEMPTS = 5


def clean_env(key: str, default: str = "") -> str:
    value = os.getenv(key, default)
    return value.strip().strip('"').strip("'") if value else default


def generate_otp() -> str:
    """Generate a cryptographically secure 6-digit numeric OTP."""
    return f"{secrets.randbelow(1000000):06d}"


def can_send_otp(email: str) -> tuple[bool, int]:
    """Check whether an OTP can be sent to this email (60s cooldown)."""
    try:
        r = get_redis_client()
        ttl = r.ttl(f"otp_cooldown:{email}")
        if ttl and ttl > 0:
            return False, ttl
        return True, 0
    except redis.RedisError:
        return True, 0


def store_otp(email: str, purpose: str, otp: str) -> tuple[bool, str]:
    """Store OTP, reset attempt count, and set a 60-second resend cooldown in Redis."""
    try:
        r = get_redis_client()
        r.setex(f"otp:{purpose}:{email}", OTP_TTL_SECONDS, otp)
        r.setex(f"otp_attempts:{purpose}:{email}", OTP_TTL_SECONDS, 0)
        r.setex(f"otp_cooldown:{email}", RESEND_COOLDOWN_SECONDS, "1")
        return True, "OTP stored."
    except redis.RedisError as e:
        print(f"[OTP Service] Redis error: {e}")
        return False, "Cache service unavailable. Please ensure the Redis server is running."


def verify_otp(email: str, purpose: str, submitted_otp: str) -> tuple[bool, str]:
    """Validate submitted OTP against Redis and delete on success or max retries."""
    try:
        r = get_redis_client()
        otp_key = f"otp:{purpose}:{email}"
        attempts_key = f"otp_attempts:{purpose}:{email}"

        saved_otp = r.get(otp_key)
        if not saved_otp:
            return False, "OTP has expired or was not found. Please request a new code."

        attempts = int(r.get(attempts_key) or 0)
        if attempts >= MAX_OTP_ATTEMPTS:
            r.delete(otp_key, attempts_key)
            return False, "Maximum verification attempts exceeded. Please request a new OTP."

        if not secrets.compare_digest(str(saved_otp), submitted_otp.strip()):
            r.incr(attempts_key)
            remaining = MAX_OTP_ATTEMPTS - (attempts + 1)
            return False, f"Invalid OTP. {remaining} attempt(s) remaining."

        r.delete(otp_key, attempts_key, f"otp_cooldown:{email}")
        return True, "OTP verified successfully."

    except redis.RedisError as e:
        print(f"[OTP Service] Redis verification error: {e}")
        return False, "Cache service unavailable. Please ensure the Redis server is running."


def send_otp_email(recipient_email: str, otp: str, purpose: str = "Verification") -> bool:
    """Send the 6-digit OTP strictly via SMTP to the recipient's email."""
    smtp_host = clean_env("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(clean_env("SMTP_PORT", "587"))
    smtp_user = clean_env("SMTP_USER")
    smtp_pass = clean_env("SMTP_PASS").replace(" ", "")
    sender_name = clean_env("SMTP_SENDER_NAME", "TenderIQ")

    if not smtp_user or not smtp_pass:
        print("[OTP Service] SMTP_USER or SMTP_PASS is missing in .env. Email not sent.")
        return False

    msg = MIMEMultipart("alternative")
    msg["From"] = formataddr((sender_name, smtp_user))
    msg["To"] = recipient_email
    msg["Subject"] = f"Your {purpose} Code"

    plain_body = (
        f"Hello,\n\n"
        f"Your TenderIQ {purpose} code is: {otp}\n\n"
        f"This code is valid for 5 minutes. If you did not request this, please ignore this email."
    )

    html_body = f"""
    <div style="font-family: 'Segoe UI', Arial, sans-serif; max-width: 480px; margin: 0 auto; padding: 24px; border: 1px solid #e2e8f0; border-radius: 10px;">
        <h2 style="color: #0d47a1; margin: 0 0 6px 0;">TenderIQ</h2>
        <p style="color: #64748b; font-size: 13px; margin: 0 0 20px 0;">AI-Assisted Tender Comparison &amp; Analysis Platform</p>
        <p style="color: #1e293b; font-size: 15px;">Your <strong>{purpose}</strong> code is:</p>
        <div style="background-color: #f1f5f9; border-radius: 8px; padding: 14px; text-align: center; margin: 16px 0;">
            <span style="font-size: 28px; font-weight: 700; letter-spacing: 8px; color: #0d47a1;">{otp}</span>
        </div>
        <p style="color: #64748b; font-size: 13px; margin: 0;">This code expires in <strong>5 minutes</strong>. Do not share it with anyone.</p>
    </div>
    """

    msg.attach(MIMEText(plain_body, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    context = ssl.create_default_context()

    try:
        if smtp_port == 465:
            with smtplib.SMTP_SSL(smtp_host, smtp_port, context=context, timeout=15) as server:
                server.login(smtp_user, smtp_pass)
                server.send_message(msg)
        else:
            with smtplib.SMTP(smtp_host, smtp_port, timeout=15) as server:
                server.ehlo()
                server.starttls(context=context)
                server.ehlo()
                server.login(smtp_user, smtp_pass)
                server.send_message(msg)
        return True
    except Exception as e:
        print(f"[OTP Service] Email delivery failed ({smtp_host}:{smtp_port}): {repr(e)}")
        return False
    