
"""Authentication and player-profile management for FACE OFF!."""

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


# ==================================================
# SESSION HELPERS
# ==================================================

def _save_current_session(client):
    """Persist the latest session, including refreshed tokens."""

    try:
        session = client.auth.get_session()

        if session:
            save_auth_session(session)

        return session

    except Exception:
        return None


# ==================================================
# REGISTRATION
# ==================================================

def register_user(email, password, username, display_name):

    client = get_auth_client()

    email = email.strip().lower()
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
        "email": email,
        "password": password,
        "options": {
            "data": {
                "username": username,
                "full_name": display_name,
            }
        },
    })

    if response.session:
        save_auth_session(response.session)

    return response


# ==================================================
# EMAIL LOGIN
# ==================================================

def login_user(email, password):

    client = get_auth_client()

    response = client.auth.sign_in_with_password({
        "email": email.strip().lower(),
        "password": password,
    })

    if not response.session:
        raise RuntimeError(
            "Supabase login succeeded without returning a session."
        )

    save_auth_session(response.session)

    return response


# ==================================================
# GOOGLE LOGIN
# ==================================================

def is_google_logged_in():

    try:
        return bool(st.user.is_logged_in)

    except Exception:
        return False


def sync_google_user():

    if not is_google_logged_in():
        return None

    client = get_auth_client()

    try:
        id_token = st.user.tokens.get("id")

    except Exception:
        id_token = None

    if not id_token:
        raise RuntimeError(
            "Google ID token is unavailable."
        )

    google_subject = getattr(
        st.user,
        "sub",
        None,
    )

    previous_subject = st.session_state.get(
        GOOGLE_SUBJECT_KEY
    )

    # A new Google identity needs to be exchanged with Supabase.
    if previous_subject != google_subject:

        response = client.auth.sign_in_with_id_token({
            "provider": "google",
            "token": id_token,
        })

        if not response.session:
            raise RuntimeError(
                "Google login did not return a Supabase session."
            )

        save_auth_session(response.session)

        st.session_state[GOOGLE_SUBJECT_KEY] = google_subject

        return response.user

    # Existing Google identity: use the current Supabase session.
    try:

        session = client.auth.get_session()

        if session:

            user_response = client.auth.get_user()

            if user_response and user_response.user:

                save_auth_session(
                    client.auth.get_session()
                )

                return user_response.user

    except Exception:
        pass

    # If the local Supabase session is missing or invalid,
    # exchange the Google token again.
    response = client.auth.sign_in_with_id_token({
        "provider": "google",
        "token": id_token,
    })

    if not response.session:
        raise RuntimeError(
            "Could not restore the Google authentication session."
        )

    save_auth_session(response.session)

    st.session_state[GOOGLE_SUBJECT_KEY] = google_subject

    return response.user


# ==================================================
# GET CURRENT USER
# ==================================================

def get_current_user():
    """
    Get the authenticated user.

    1. Check Google authentication.
    2. Check the current in-memory Supabase session.
    3. Save any refreshed or rotated tokens.
    4. If no valid in-memory session exists, restore from cookie.
    """

    if is_google_logged_in():

        try:
            return sync_google_user()

        except Exception:
            # Fall through to the saved Supabase session.
            pass

    client = get_auth_client()

    # First check the session already held by this Streamlit session.
    try:

        session = client.auth.get_session()

        if session:

            user_response = client.auth.get_user()

            if user_response and user_response.user:

                # get_session() may return a refreshed session.
                # Persist its latest token pair.
                latest_session = client.auth.get_session()

                if latest_session:
                    save_auth_session(latest_session)

                return user_response.user

    except Exception:
        pass

    # No valid in-memory session: restore from browser cookie.
    return restore_auth_session()


# ==================================================
# SIGN OUT
# ==================================================

def sign_out():

    client = None

    try:
        client = get_auth_client()

    except Exception:
        pass

    if client:

        try:
            client.auth.sign_out()

        except Exception:
            pass

    # Remove only authentication-related session values.
    st.session_state.pop(AUTH_CLIENT_KEY, None)
    st.session_state.pop(GOOGLE_SUBJECT_KEY, None)

    clear_auth_session()


# ==================================================
# GET PLAYER PROFILE
# ==================================================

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


# ==================================================
# UPDATE PLAYER PROFILE
# ==================================================

def update_profile(
    user_id,
    username,
    display_name,
    avatar_url=None,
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
            "avatar_url": (avatar_url or "").strip() or None,
        })
        .eq("id", user_id)
        .execute()
    )

    if not response.data:
        raise RuntimeError(
            "Profile was not updated."
        )

    return response.data


# ==================================================
# MATCH STATISTICS
# ==================================================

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
        1
        for match in matches
        if match.get("winner_auth_user_id") == user_id
    )

    losses = total_matches - wins

    win_rate = (
        round(wins / total_matches * 100, 1)
        if total_matches
        else 0
    )

    return {
        "matches": total_matches,
        "wins": wins,
        "losses": losses,
        "win_rate": win_rate,
    }
