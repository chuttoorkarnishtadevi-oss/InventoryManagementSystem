"""Shared password hashing helpers for Craft Stock.

Keep this module independent of Tkinter and Flask so both interfaces use
exactly the same password hashing and verification implementation.
"""

import hashlib
import hmac
import secrets


def hash_password(password):
    """Return a salted scrypt password hash suitable for database storage."""
    if not isinstance(password, str) or not password:
        raise ValueError("Password is required.")

    salt = secrets.token_bytes(16)
    password_hash = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=2**14,
        r=8,
        p=1,
    )
    return f"scrypt${salt.hex()}${password_hash.hex()}"


def verify_password(password, stored_hash):
    """Safely verify a plain password against a stored scrypt hash."""
    try:
        if not isinstance(password, str) or not isinstance(stored_hash, str):
            return False

        algorithm, salt_hex, hash_hex = stored_hash.split("$")
        if algorithm != "scrypt":
            return False

        salt = bytes.fromhex(salt_hex)
        expected_hash = bytes.fromhex(hash_hex)
        actual_hash = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=2**14,
            r=8,
            p=1,
        )
        return hmac.compare_digest(actual_hash, expected_hash)
    except (ValueError, TypeError):
        return False