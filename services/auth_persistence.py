
"""Encrypted browser-cookie persistence for FACE OFF! authentication."""

import hashlib
import json

import streamlit as st
import extra_streamlit_components as stx

from cryptography.fernet import Fernet, InvalidToken


COOKIE_NAME = "faceoff_auth_session"
COOKIE_MANAGER_KEY = "faceoff_auth_cookie_manager"
COOKIE_MAX_AGE = 60 * 60 * 24 * 30

COOKIE_FINGERPRINT_KEY = "faceoff_auth_cookie_fingerprint"


def _get_cookie_manager():
    return stx.CookieManager(key=COOKIE_MANAGER_KEY)


def _get_fernet():
    try:
        key = st.secrets["AUTH_COOKIE_ENCRYPTION_KEY"]

        if isinstance(key, str):
            key = key.encode("utf-8")

        return Fernet(key)

    except Exception as error:
        raise RuntimeError(
            "AUTH_COOKIE_ENCRYPTION_KEY is missing or invalid "
            "in your Streamlit secrets."
        ) from error


def _session_to_dict(session):
    if not session:
        return None

    access_token = getattr(session, "access_token", None)
    refresh_token = getattr(session, "refresh_token", None)

    if not access_token or not refresh_token:
        return None

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
    }


def _session_fingerprint(session_data):
    if not session_data:
        return None

    raw = (
        session_data["access_token"]
        + "|"
        + session_data["refresh_token"]
    )

    return hashlib.sha256(
        raw.encode("utf-8")
    ).hexdigest()


def save_auth_session(session):
    """
    Save the latest Supabase session in an encrypted browser cookie.

    Avoid rewriting the cookie when neither token has changed.
    """

    session_data = _session_to_dict(session)

    if not session_data:
        return False

    fingerprint = _session_fingerprint(session_data)

    if (
        st.session_state.get(COOKIE_FINGERPRINT_KEY)
        == fingerprint
    ):
        return True

    encrypted = _get_fernet().encrypt(
        json.dumps(
            session_data,
            separators=(",", ":"),
        ).encode("utf-8")
    ).decode("utf-8")

    manager = _get_cookie_manager()

    manager.set(
        cookie=COOKIE_NAME,
        val=encrypted,
        key=f"faceoff_save_auth_{fingerprint[:16]}",
        path="/",
        max_age=COOKIE_MAX_AGE,
        secure=True,
        same_site="lax",
    )

    st.session_state[COOKIE_FINGERPRINT_KEY] = fingerprint

    return True


def restore_auth_session():
    """
    Restore the Supabase session from the encrypted browser cookie.

    Supabase may refresh an expired access token while restoring.
    If it does, the new token pair is saved back to the cookie.
    """

    try:
        encrypted = st.context.cookies.get(COOKIE_NAME)

        if not encrypted:
            return None

        decrypted = _get_fernet().decrypt(
            encrypted.encode("utf-8")
        )

        session_data = json.loads(
            decrypted.decode("utf-8")
        )

        if not isinstance(session_data, dict):
            raise ValueError("Invalid authentication cookie data.")

        access_token = session_data.get("access_token")
        refresh_token = session_data.get("refresh_token")

        if not access_token or not refresh_token:
            raise ValueError("Authentication cookie is incomplete.")

        from services.supabase_client import get_auth_client

        client = get_auth_client()

        # set_session refreshes the session if its access token
        # has expired and the refresh token is still valid.
        client.auth.set_session(
            access_token,
            refresh_token,
        )

        current_session = client.auth.get_session()

        if not current_session:
            raise ValueError("Supabase did not restore the session.")

        user_response = client.auth.get_user()

        if not user_response or not user_response.user:
            raise ValueError("Supabase could not verify the user.")

        # Save the latest pair, including any rotated refresh token.
        save_auth_session(current_session)

        return user_response.user

    except (InvalidToken, ValueError, TypeError, json.JSONDecodeError):
        clear_auth_session()
        return None

    except Exception:
        return None


def clear_auth_session():
    """Delete only the FACE OFF authentication cookie."""

    st.session_state.pop(COOKIE_FINGERPRINT_KEY, None)

    try:
        manager = _get_cookie_manager()

        manager.delete(
            cookie=COOKIE_NAME,
            key="faceoff_delete_auth_cookie",
        )

    except Exception:
        pass
