"""SMTP email helper for sending secure password reset links."""

from email.message import EmailMessage
import os
from pathlib import Path
import smtplib
from typing import Tuple

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent / ".env")
except ImportError:
    pass


def get_app_base_url() -> str:
    return os.getenv("APP_BASE_URL", "http://localhost:8502").rstrip("/")


def is_smtp_configured() -> bool:
    host = os.getenv("SMTP_HOST", "").strip()
    user = os.getenv("SMTP_USER", "").strip()
    password = os.getenv("SMTP_PASSWORD", "").strip()
    return bool(host and user and password)


def send_password_reset_email(recipient_email: str, reset_link: str) -> Tuple[bool, str]:
    """Send a password reset email via SMTP. Returns (ok, error_key)."""
    host = os.getenv("SMTP_HOST", "").strip()
    port_str = os.getenv("SMTP_PORT", "587").strip()
    user = os.getenv("SMTP_USER", "").strip()
    password = os.getenv("SMTP_PASSWORD", "").strip()
    sender = os.getenv("SMTP_FROM", user).strip() or user

    if not host or not user or not password:
        return False, "err_smtp_not_configured"

    try:
        port = int(port_str)
    except ValueError:
        port = 587

    msg = EmailMessage()
    msg["Subject"] = "Smart Agri Portal – Password Reset Request"
    msg["From"] = sender
    msg["To"] = recipient_email
    msg.set_content(
        f"Hello,\n\n"
        f"We received a request to reset your Smart Agri Portal password.\n"
        f"Click the secure link below to set a new password (valid for 15 minutes, single-use):\n\n"
        f"{reset_link}\n\n"
        f"If you did not request this, you can safely ignore this email.\n\n"
        f"– Smart Agri Portal Team"
    )

    try:
        if port == 465:
            with smtplib.SMTP_SSL(host, port, timeout=12) as server:
                server.login(user, password)
                server.send_message(msg)
        else:
            with smtplib.SMTP(host, port, timeout=12) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(user, password)
                server.send_message(msg)
        return True, ""
    except Exception:
        return False, "err_smtp_send_failed"
