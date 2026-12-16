
"""Encrypted browser-cookie persistence for FACE OFF!."""

import hashlib
import json
import os
import zlib

from datetime import datetime, timedelta

import streamlit as st
import extra_streamlit_components as stx

from cryptography.fernet import Fernet, InvalidToken


COOKIE_DAYS = 30


def create_cookie_manager(key: str):
    return stx.CookieManager(key=key)


def _get_fernet():
    key = None

    try:
        key = st.secrets.get("AUTH_COOKIE_ENCRYPTION_KEY")
    except Exception:
        key = None

    if not key:
        key = os.getenv("AUTH_COOKIE_ENCRYPTION_KEY")

    if not key:
        raise RuntimeError(
            "AUTH_COOKIE_ENCRYPTION_KEY is missing. "
            "Use the same encryption key already configured "
            "for authentication persistence."
        )

    if isinstance(key, str):
        key = key.encode("utf-8")

    return Fernet(key)


def read_encrypted_cookie(cookie_name: str):
    """Read and decrypt a cookie, recording safe diagnostic information."""

    st.session_state.pop(
        "faceoff_cookie_read_debug",
        None,
    )

    try:
        encrypted_value = st.context.cookies.get(cookie_name)

    except Exception as error:
        st.session_state["faceoff_cookie_read_debug"] = (
            f"Cookie access failed: {type(error).__name__}"
        )
        return None

    if not encrypted_value:
        st.session_state["faceoff_cookie_read_debug"] = (
            "Cookie is not available in the current Streamlit request."
        )
        return None

    if not isinstance(encrypted_value, str):
        st.session_state["faceoff_cookie_read_debug"] = (
            "Cookie value is not a string."
        )
        return None

    try:
        fernet = _get_fernet()

    except Exception as error:
        st.session_state["faceoff_cookie_read_debug"] = (
            f"Encryption key error: {type(error).__name__}"
        )
        return None

    try:
        compressed = fernet.decrypt(
            encrypted_value.encode("utf-8")
        )

    except InvalidToken:
        st.session_state["faceoff_cookie_read_debug"] = (
            f"Fernet decryption failed. Cookie length: "
            f"{len(encrypted_value)} characters."
        )
        return None

    except Exception as error:
        st.session_state["faceoff_cookie_read_debug"] = (
            f"Decryption error: {type(error).__name__}"
        )
        return None

    try:
        raw = zlib.decompress(compressed)

    except Exception as error:
        st.session_state["faceoff_cookie_read_debug"] = (
            f"Decompression failed: {type(error).__name__}"
        )
        return None

    try:
        return json.loads(raw.decode("utf-8"))

    except Exception as error:
        st.session_state["faceoff_cookie_read_debug"] = (
            f"JSON parsing failed: {type(error).__name__}"
        )
        return None

def write_encrypted_cookie(
    cookie_manager,
    cookie_name: str,
    payload,
    max_length=3500,
):
    """Save a cookie only when its actual payload changes."""

    try:
        raw = json.dumps(
            payload,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode("utf-8")

        # A deterministic fingerprint of the unencrypted payload.
        payload_hash = hashlib.sha256(raw).hexdigest()

        # Remember the last successfully submitted payload during
        # this Streamlit browser session.
        session_hash_key = (
            f"_faceoff_cookie_payload_hash_{cookie_name}"
        )

        # Avoid repeatedly writing the same payload during reruns.
        if st.session_state.get(session_hash_key) == payload_hash:
            return True

        # Also check the actual browser cookie.
        existing_payload = read_encrypted_cookie(cookie_name)

        if existing_payload == payload:
            st.session_state[session_hash_key] = payload_hash
            return True

        compressed = zlib.compress(raw, level=9)

        encrypted = _get_fernet().encrypt(
            compressed
        ).decode("utf-8")

        if len(encrypted) > max_length:
            return False

        payload_key = hashlib.sha256(
            encrypted.encode("utf-8")
        ).hexdigest()[:16]

        cookie_manager.set(
            cookie=cookie_name,
            val=encrypted,
            expires_at=(
                datetime.now() + timedelta(days=COOKIE_DAYS)
            ),
            key=f"set_{cookie_name}_{payload_key}",
        )

        # Mark this payload as submitted so subsequent reruns
        # don't generate another encrypted cookie.
        st.session_state[session_hash_key] = payload_hash

        return True

    except Exception:
        return False


def delete_cookie(cookie_manager, cookie_name: str):
    """Delete a saved browser cookie."""

    session_hash_key = (
        f"_faceoff_cookie_payload_hash_{cookie_name}"
    )

    st.session_state.pop(session_hash_key, None)

    try:
        cookie_manager.delete(
            cookie=cookie_name,
            key=f"delete_{cookie_name}",
        )

    except TypeError:
        try:
            cookie_manager.delete(cookie=cookie_name)
        except Exception:
            pass

    except Exception:
        pass
