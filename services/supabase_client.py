
import streamlit as st
from supabase import create_client, Client


@st.cache_resource
def get_supabase_client() -> Client:
    """
    Creates and caches the Supabase connection.
    Credentials are read from Streamlit secrets.
    """

    try:
        supabase_url = st.secrets["SUPABASE_URL"]
        supabase_key = st.secrets["SUPABASE_KEY"]

        client = create_client(
            supabase_url,
            supabase_key
        )

        return client

    except KeyError as error:
        raise RuntimeError(
            f"Missing Supabase secret: {error}"
        ) from error

    except Exception as error:
        raise RuntimeError(
            f"Could not connect to Supabase: {error}"
        ) from error


def test_supabase_connection():
    """
    Checks whether the Supabase database is reachable.
    """

    client = get_supabase_client()

    # A count query checks database access without
    # inserting or changing any records.
    result = (
        client.table("game_rooms")
        .select("id", count="exact")
        .limit(1)
        .execute()
    )

    return result
