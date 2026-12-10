
import streamlit as st
from supabase import create_client, Client


# --------------------------------------------------
# SERVER CLIENT
# Uses the Secret API key.
# Keep this client server-side only.
# --------------------------------------------------

@st.cache_resource
def get_supabase_client() -> Client:
    try:
        supabase_url = st.secrets["SUPABASE_URL"]
        supabase_key = st.secrets["SUPABASE_KEY"]

        return create_client(supabase_url, supabase_key)

    except KeyError as error:
        raise RuntimeError(
            f"Missing Supabase secret: {error}"
        ) from error

    except Exception as error:
        raise RuntimeError(
            f"Could not connect to Supabase: {error}"
        ) from error


# --------------------------------------------------
# AUTHENTICATION CLIENT
# Uses the Publishable key.
#
# IMPORTANT:
# Do not cache this with st.cache_resource.
# Each Streamlit session must have its own auth client.
# --------------------------------------------------

def get_auth_client() -> Client:
    try:
        if "faceoff_auth_client" not in st.session_state:

            supabase_url = st.secrets["SUPABASE_URL"]
            publishable_key = st.secrets[
                "SUPABASE_PUBLISHABLE_KEY"
            ]

            st.session_state["faceoff_auth_client"] = (
                create_client(
                    supabase_url,
                    publishable_key
                )
            )

        return st.session_state["faceoff_auth_client"]

    except KeyError as error:
        raise RuntimeError(
            f"Missing authentication secret: {error}"
        ) from error

    except Exception as error:
        raise RuntimeError(
            f"Could not initialize authentication: {error}"
        ) from error


# --------------------------------------------------
# CONNECTION TEST
# --------------------------------------------------

def test_supabase_connection():
    client = get_supabase_client()

    result = (
        client.table("game_rooms")
        .select("id", count="exact")
        .limit(1)
        .execute()
    )

    return result
