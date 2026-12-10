
import json

import streamlit as st
import extra_streamlit_components as stx

from cryptography.fernet import Fernet, InvalidToken


COOKIE_NAME = "faceoff_auth_session"
COOKIE_MANAGER_KEY = "faceoff_auth_cookie_manager"
COOKIE_MAX_AGE = 60 * 60 * 24 * 30


def _get_cookie_manager():
    return stx.CookieManager(key=COOKIE_MANAGER_KEY)


def _get_fernet():
    try:
        key = st.secrets["AUTH_COOKIE_ENCRYPTION_KEY"]
        return Fernet(key.encode("utf-8"))
    except Exception as error:
        raise RuntimeError(
            "Invalid AUTH_COOKIE_ENCRYPTION_KEY in secrets.toml."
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
        "refresh_token": refresh_token
    }


def save_auth_session(session):
    session_data = _session_to_dict(session)

    if not session_data:
        return False

    encrypted = _get_fernet().encrypt(
        json.dumps(session_data).encode("utf-8")
    ).decode("utf-8")

    manager = _get_cookie_manager()

    manager.set(
        COOKIE_NAME,
        encrypted,
        key="faceoff_save_auth_cookie",
        path="/",
        max_age=COOKIE_MAX_AGE,
        secure=True,
        same_site="lax"
    )

    return True


def restore_auth_session():
    try:
        encrypted = st.context.cookies.get(COOKIE_NAME)

        if not encrypted:
            return None

        session_data = json.loads(
            _get_fernet().decrypt(
                encrypted.encode("utf-8")
            ).decode("utf-8")
        )

        access_token = session_data.get("access_token")
        refresh_token = session_data.get("refresh_token")

        if not access_token or not refresh_token:
            raise ValueError("Incomplete authentication session.")

        from services.supabase_client import get_auth_client

        client = get_auth_client()

        client.auth.set_session(
            access_token,
            refresh_token
        )

        user_response = client.auth.get_user()
        current_session = client.auth.get_session()

        # Only rewrite the cookie if Supabase actually
        # rotated or changed one of the tokens.
        if current_session:
            current_data = _session_to_dict(current_session)

            if (
                current_data
                and current_data != {
                    "access_token": access_token,
                    "refresh_token": refresh_token
                }
            ):
                save_auth_session(current_session)

        return user_response.user

    except (InvalidToken, ValueError, TypeError, json.JSONDecodeError):
        clear_auth_session()
        return None

    except Exception:
        return None


def clear_auth_session():
    manager = _get_cookie_manager()

    manager.delete(
        COOKIE_NAME,
        key="faceoff_delete_auth_cookie"
    )
