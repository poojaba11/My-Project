import hashlib
import hmac
import re
import secrets
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import email_utils

DB_PATH = Path(__file__).resolve().parent / "smart_agri.db"
EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def _get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create users, sessions, activities, and user_settings tables if they do not exist."""
    with _get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                expires_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS activities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                action_type TEXT NOT NULL,
                details TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS user_settings (
                user_id INTEGER PRIMARY KEY,
                default_city TEXT NOT NULL DEFAULT 'Ahmedabad',
                preferred_lang TEXT NOT NULL DEFAULT 'en',
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS password_resets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                token_hash TEXT NOT NULL UNIQUE,
                expires_at TEXT NOT NULL,
                used INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            )
            """
        )
        conn.commit()


def hash_password(password: str) -> str:
    """Hash password with PBKDF2-HMAC-SHA256 and a random 16-byte salt."""
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000)
    return f"{salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored salt$hash string."""
    try:
        salt_hex, digest_hex = stored_hash.split("$", 1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
        candidate = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000)
        return hmac.compare_digest(candidate, expected)
    except Exception:
        return False


def validate_email(email: str) -> bool:
    return bool(EMAIL_REGEX.fullmatch(email.strip()))


def register_user(full_name: str, email: str, password: str, confirm_password: str) -> Tuple[bool, str]:
    """Validate and register a new user in SQLite. Returns (ok, message_key)."""
    init_db()
    clean_name = full_name.strip()
    clean_email = email.strip().lower()

    if not clean_name or not clean_email or not password or not confirm_password:
        return False, "err_fill_fields"
    if len(clean_name) < 2:
        return False, "err_short_name"
    if not validate_email(clean_email):
        return False, "err_invalid_email"
    if len(password) < 6:
        return False, "err_short_password"
    if password != confirm_password:
        return False, "err_password_mismatch"

    pwd_hash = hash_password(password)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        with _get_connection() as conn:
            existing = conn.execute(
                "SELECT id FROM users WHERE LOWER(email) = ?", (clean_email,)
            ).fetchone()
            if existing:
                return False, "err_duplicate_email"

            cur = conn.execute(
                "INSERT INTO users (full_name, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
                (clean_name, clean_email, pwd_hash, now),
            )
            conn.execute(
                "INSERT OR IGNORE INTO user_settings (user_id, default_city, preferred_lang) VALUES (?, 'Ahmedabad', 'en')",
                (cur.lastrowid,),
            )
            conn.commit()
        return True, "msg_register_success"
    except sqlite3.IntegrityError:
        return False, "err_duplicate_email"


def authenticate_user(email: str, password: str) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    """Authenticate user by email and password. Returns (ok, message_key, user_dict)."""
    init_db()
    clean_email = email.strip().lower()

    if not clean_email or not password:
        return False, "err_fill_fields", None
    if not validate_email(clean_email):
        return False, "err_invalid_email", None

    with _get_connection() as conn:
        row = conn.execute(
            "SELECT id, full_name, email, password_hash, created_at FROM users WHERE LOWER(email) = ?",
            (clean_email,),
        ).fetchone()

    if not row or not verify_password(password, row["password_hash"]):
        return False, "err_invalid_credentials", None

    user = {
        "id": row["id"],
        "full_name": row["full_name"],
        "email": row["email"],
        "created_at": row["created_at"],
    }
    return True, "msg_login_success", user


def _hash_reset_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def request_password_reset(email: str) -> Tuple[bool, str]:
    """Generate a single-use 15-min reset token, store its hash, and email the reset link."""
    init_db()
    clean_email = email.strip().lower()
    if not clean_email:
        return False, "err_fill_fields"
    if not validate_email(clean_email):
        return False, "err_invalid_email"

    if not email_utils.is_smtp_configured():
        return False, "err_smtp_not_configured"

    with _get_connection() as conn:
        row = conn.execute(
            "SELECT id FROM users WHERE LOWER(email) = ?",
            (clean_email,),
        ).fetchone()

        if not row:
            # Generic response: never reveal whether an email is registered
            return True, "msg_reset_email_generic"

        user_id = row["id"]
        raw_token = secrets.token_urlsafe(32)
        token_hash = _hash_reset_token(raw_token)
        now_dt = datetime.now()
        now_str = now_dt.strftime("%Y-%m-%d %H:%M:%S")
        expires_str = (now_dt + timedelta(minutes=15)).strftime("%Y-%m-%d %H:%M:%S")

        conn.execute("UPDATE password_resets SET used = 1 WHERE user_id = ? AND used = 0", (user_id,))
        conn.execute(
            "INSERT INTO password_resets (user_id, token_hash, expires_at, used, created_at) VALUES (?, ?, ?, 0, ?)",
            (user_id, token_hash, expires_str, now_str),
        )
        conn.commit()

    reset_link = f"{email_utils.get_app_base_url()}/?view=auth&page=reset&token={raw_token}"
    sent, err_key = email_utils.send_password_reset_email(clean_email, reset_link)
    if not sent:
        with _get_connection() as conn:
            conn.execute("DELETE FROM password_resets WHERE token_hash = ?", (token_hash,))
            conn.commit()
        return False, err_key

    return True, "msg_reset_email_generic"


def verify_reset_token(raw_token: str) -> Tuple[bool, str, Optional[int]]:
    """Validate a raw reset token against hashed DB records, expiry, and single-use flag."""
    init_db()
    if not raw_token or not raw_token.strip():
        return False, "err_reset_token_invalid", None

    token_hash = _hash_reset_token(raw_token.strip())
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with _get_connection() as conn:
        row = conn.execute(
            "SELECT user_id, expires_at, used FROM password_resets WHERE token_hash = ?",
            (token_hash,),
        ).fetchone()

    if not row:
        return False, "err_reset_token_invalid", None
    if int(row["used"]) == 1:
        return False, "err_reset_token_used", None
    if row["expires_at"] < now_str:
        return False, "err_reset_token_expired", None

    return True, "", int(row["user_id"])


def complete_password_reset(raw_token: str, new_password: str, confirm_password: str) -> Tuple[bool, str]:
    """Complete password reset using a valid single-use token."""
    init_db()
    if not new_password or not confirm_password:
        return False, "err_fill_fields"
    if len(new_password) < 6:
        return False, "err_short_password"
    if new_password != confirm_password:
        return False, "err_password_mismatch"

    ok, err_key, user_id = verify_reset_token(raw_token)
    if not ok or user_id is None:
        return False, err_key

    token_hash = _hash_reset_token(raw_token.strip())
    new_hash = hash_password(new_password)

    with _get_connection() as conn:
        conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (new_hash, user_id))
        conn.execute("UPDATE password_resets SET used = 1 WHERE token_hash = ?", (token_hash,))
        conn.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))
        conn.commit()

    return True, "msg_password_reset_success"


def update_user_profile(user_id: int, new_full_name: str) -> Tuple[bool, str]:
    """Update a user's full name."""
    init_db()
    clean_name = new_full_name.strip()
    if len(clean_name) < 2:
        return False, "err_short_name"
    with _get_connection() as conn:
        conn.execute("UPDATE users SET full_name = ? WHERE id = ?", (clean_name, user_id))
        conn.commit()
    return True, "msg_profile_updated"


def change_user_password(
    user_id: int, current_password: str, new_password: str, confirm_password: str
) -> Tuple[bool, str]:
    """Change password after verifying the user's current password."""
    init_db()
    if not current_password or not new_password or not confirm_password:
        return False, "err_fill_fields"
    if len(new_password) < 6:
        return False, "err_short_password"
    if new_password != confirm_password:
        return False, "err_password_mismatch"

    with _get_connection() as conn:
        row = conn.execute("SELECT password_hash FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row or not verify_password(current_password, row["password_hash"]):
            return False, "err_wrong_current_pwd"
        new_hash = hash_password(new_password)
        conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (new_hash, user_id))
        conn.commit()
    return True, "msg_password_changed"


def get_user_settings(user_id: int) -> Dict[str, str]:
    """Fetch user's saved settings (default_city, preferred_lang)."""
    init_db()
    with _get_connection() as conn:
        row = conn.execute(
            "SELECT default_city, preferred_lang FROM user_settings WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        if not row:
            conn.execute(
                "INSERT OR IGNORE INTO user_settings (user_id, default_city, preferred_lang) VALUES (?, 'Ahmedabad', 'en')",
                (user_id,),
            )
            conn.commit()
            return {"default_city": "Ahmedabad", "preferred_lang": "en"}
        return {"default_city": row["default_city"], "preferred_lang": row["preferred_lang"]}


def save_user_settings(user_id: int, default_city: str, preferred_lang: str) -> None:
    """Persist user's default city and preferred language."""
    init_db()
    city_clean = default_city.strip() or "Ahmedabad"
    lang_clean = preferred_lang if preferred_lang in {"en", "gu", "hi"} else "en"
    with _get_connection() as conn:
        conn.execute(
            """
            INSERT INTO user_settings (user_id, default_city, preferred_lang)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                default_city = excluded.default_city,
                preferred_lang = excluded.preferred_lang
            """,
            (user_id, city_clean, lang_clean),
        )
        conn.commit()


def create_session_token(user_id: int, days_valid: int = 7) -> str:
    """Create a persistent remember-me token in SQLite."""
    init_db()
    token = secrets.token_urlsafe(32)
    expires_at = (datetime.now() + timedelta(days=days_valid)).strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        conn.execute(
            "INSERT INTO sessions (token, user_id, expires_at) VALUES (?, ?, ?)",
            (token, user_id, expires_at),
        )
        conn.commit()
    return token


def get_user_by_token(token: str) -> Optional[Dict[str, Any]]:
    """Return user dict if token exists and is unexpired, else None."""
    if not token:
        return None
    init_db()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        row = conn.execute(
            """
            SELECT u.id, u.full_name, u.email, u.created_at, s.expires_at
            FROM sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.token = ?
            """,
            (token,),
        ).fetchone()
        if not row:
            return None
        if row["expires_at"] < now:
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
            conn.commit()
            return None
        return {
            "id": row["id"],
            "full_name": row["full_name"],
            "email": row["email"],
            "created_at": row["created_at"],
        }


def delete_session_token(token: Optional[str]) -> None:
    if not token:
        return
    init_db()
    with _get_connection() as conn:
        conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
        conn.commit()


def log_activity(user_id: int, action_type: str, details: str) -> None:
    """Record a real user action in SQLite for the dashboard and history feed."""
    init_db()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    with _get_connection() as conn:
        conn.execute(
            "INSERT INTO activities (user_id, action_type, details, created_at) VALUES (?, ?, ?, ?)",
            (user_id, action_type, details, now),
        )
        conn.commit()


def get_recent_activities(
    user_id: int, limit: int = 10, action_types: Optional[List[str]] = None
) -> List[Dict[str, Any]]:
    """Fetch recent activities for a user, optionally filtered by action_type."""
    init_db()
    with _get_connection() as conn:
        if action_types:
            placeholders = ",".join("?" for _ in action_types)
            rows = conn.execute(
                f"""
                SELECT id, action_type, details, created_at
                FROM activities
                WHERE user_id = ? AND action_type IN ({placeholders})
                ORDER BY id DESC
                LIMIT ?
                """,
                [user_id, *action_types, limit],
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT id, action_type, details, created_at
                FROM activities
                WHERE user_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
    return [dict(r) for r in rows]


def clear_activities(user_id: int) -> None:
    init_db()
    with _get_connection() as conn:
        conn.execute("DELETE FROM activities WHERE user_id = ?", (user_id,))
        conn.commit()


def get_activity_count(user_id: int) -> int:
    init_db()
    with _get_connection() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS cnt FROM activities WHERE user_id = ?", (user_id,)
        ).fetchone()
    return int(row["cnt"]) if row else 0
