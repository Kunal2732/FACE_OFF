
import re
import streamlit as st

from services.supabase_client import get_auth_client
from services.auth_persistence import (
    save_auth_session,
    restore_auth_session,
    clear_auth_session,
)


AUTH_CLIENT_KEY = "faceoff_auth_client"
GOOGLE_SUBJECT_KEY = "faceoff_google_subject"


def register_user(email, password, username, display_name):
    client = get_auth_client()

    username = username.strip().lower()
    display_name = display_name.strip()

    if not re.fullmatch(r"[a-z0-9_]{3,20}", username):
        raise ValueError(
            "Username must contain 3–20 lowercase letters, "
            "numbers or underscores."
        )

    if not display_name or len(display_name) > 40:
        raise ValueError(
            "Display name must contain 1–40 characters."
        )

    if len(password) < 8:
        raise ValueError(
            "Password must contain at least 8 characters."
        )

    response = client.auth.sign_up({
        "email": email.strip().lower(),
        "password": password,
        "options": {
            "data": {
                "username": username,
                "full_name": display_name
            }
        }
    })

    if response.session:
        save_auth_session(response.session)

    return response


def login_user(email, password):
    client = get_auth_client()

    response = client.auth.sign_in_with_password({
        "email": email.strip().lower(),
        "password": password
    })

    if response.session:
        save_auth_session(response.session)

    return response


def is_google_logged_in():
    try:
        return bool(st.user.is_logged_in)
    except Exception:
        return False


def sync_google_user():
    if not is_google_logged_in():
        return None

    client = get_auth_client()
    id_token = st.user.tokens.get("id")

    if not id_token:
        raise RuntimeError(
            "Google ID token is unavailable."
        )

    google_subject = getattr(st.user, "sub", None)

    previous_subject = st.session_state.get(
        GOOGLE_SUBJECT_KEY
    )

    if previous_subject != google_subject:
        response = client.auth.sign_in_with_id_token({
            "provider": "google",
            "token": id_token
        })

        if response.session:
            save_auth_session(response.session)

        st.session_state[GOOGLE_SUBJECT_KEY] = google_subject

        return response.user

    try:
        return client.auth.get_user().user
    except Exception:
        response = client.auth.sign_in_with_id_token({
            "provider": "google",
            "token": id_token
        })

        if response.session:
            save_auth_session(response.session)

        return response.user


def get_current_user():
    if is_google_logged_in():
        try:
            return sync_google_user()
        except Exception:
            return None

    client = get_auth_client()

    try:
        response = client.auth.get_user()

        if response.user:
            return response.user

    except Exception:
        pass

    return restore_auth_session()


def sign_out():
    try:
        client = get_auth_client()
        client.auth.sign_out()
    except Exception:
        pass

    st.session_state.pop(AUTH_CLIENT_KEY, None)
    st.session_state.pop(GOOGLE_SUBJECT_KEY, None)

    try:
        clear_auth_session()
    except Exception:
        # Supabase logout has already been attempted.
        # Do not interrupt the logout flow because of
        # a browser cookie deletion issue.
        pass

def get_profile(user_id):
    client = get_auth_client()

    response = (
        client.table("profiles")
        .select(
            "id, username, display_name, avatar_url, "
            "created_at, updated_at"
        )
        .eq("id", user_id)
        .limit(1)
        .execute()
    )

    return response.data[0] if response.data else None


def update_profile(
    user_id,
    username,
    display_name,
    avatar_url=None
):
    username = username.strip().lower()
    display_name = display_name.strip()

    if not re.fullmatch(r"[a-z0-9_]{3,20}", username):
        raise ValueError(
            "Username must contain 3–20 lowercase letters, "
            "numbers or underscores."
        )

    if not display_name or len(display_name) > 40:
        raise ValueError(
            "Display name must contain 1–40 characters."
        )

    client = get_auth_client()

    response = (
        client.table("profiles")
        .update({
            "username": username,
            "display_name": display_name,
            "avatar_url": (avatar_url or "").strip() or None
        })
        .eq("id", user_id)
        .execute()
    )

    if not response.data:
        raise RuntimeError("Profile was not updated.")

    return response.data


def get_match_statistics(user_id):
    client = get_auth_client()

    response = (
        client.table("game_matches")
        .select(
            "id, winner_auth_user_id, difficulty, completed_at"
        )
        .execute()
    )

    matches = response.data or []

    total_matches = len(matches)

    wins = sum(
        1 for match in matches
        if match.get("winner_auth_user_id") == user_id
    )

    losses = total_matches - wins

    return {
        "matches": total_matches,
        "wins": wins,
        "losses": losses,
        "win_rate": round(
            wins / total_matches * 100, 1
        ) if total_matches else 0
    }
