
"""Supabase client setup for FACE OFF!."""

import streamlit as st

from supabase import create_client, Client


AUTH_CLIENT_KEY = "faceoff_auth_client"


# ==================================================
# SERVER CLIENT
# ==================================================

@st.cache_resource
def get_supabase_client() -> Client:
    """
    Shared server-side client.

    Used for database operations that do not depend on
    an individual player's authentication session.
    """

    try:

        supabase_url = st.secrets["SUPABASE_URL"]
        supabase_key = st.secrets["SUPABASE_KEY"]

        return create_client(
            supabase_url,
            supabase_key,
        )

    except KeyError as error:

        raise RuntimeError(
            f"Missing Supabase secret: {error}"
        ) from error

    except Exception as error:

        raise RuntimeError(
            f"Could not connect to Supabase: {error}"
        ) from error


# ==================================================
# AUTHENTICATION CLIENT
# ==================================================

def get_auth_client() -> Client:
    """
    Create one Supabase authentication client per
    Streamlit browser session.

    Do not decorate this function with st.cache_resource.
    Each player's authentication session must remain separate.
    """

    try:

        if AUTH_CLIENT_KEY not in st.session_state:

            supabase_url = st.secrets["SUPABASE_URL"]

            publishable_key = st.secrets[
                "SUPABASE_PUBLISHABLE_KEY"
            ]

            client = create_client(
                supabase_url,
                publishable_key,
            )

            st.session_state[AUTH_CLIENT_KEY] = client

        return st.session_state[AUTH_CLIENT_KEY]

    except KeyError as error:

        raise RuntimeError(
            f"Missing authentication secret: {error}"
        ) from error

    except Exception as error:

        raise RuntimeError(
            f"Could not initialize authentication: {error}"
        ) from error


# ==================================================
# CONNECTION TEST
# ==================================================

def test_supabase_connection():

    client = get_supabase_client()

    result = (
        client.table("game_rooms")
        .select("id", count="exact")
        .limit(1)
        .execute()
    )

    return result
