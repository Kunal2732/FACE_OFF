
import base64
import html
import streamlit as st

from game.character_manager import (
    load_characters,
    get_character_image
)


st.set_page_config(
    page_title="Character Gallery | FACE OFF!",
    page_icon="🎭",
    layout="wide"
)

st.title("🎭 Character Gallery")
st.write("Meet all the characters in FACE OFF!")

st.divider()

characters = load_characters()

search = st.text_input(
    "🔍 Search characters",
    placeholder="Enter a character name..."
)

filtered_characters = [
    character
    for character in characters
    if search.lower() in character["name"].lower()
]

st.caption(
    f"Showing {len(filtered_characters)} of {len(characters)} characters"
)

if not filtered_characters:
    st.info("No characters found. Try another name.")

else:
    columns = st.columns(4)

    for index, character in enumerate(filtered_characters):
        with columns[index % 4]:
            image_path = get_character_image(character)

            image_bytes = image_path.read_bytes()
            image_base64 = base64.b64encode(
                image_bytes
            ).decode("utf-8")

            safe_name = html.escape(character["name"])
            safe_description = html.escape(
                character["description"]
            )

            st.markdown(
                f"""
                <div style="
                    background: #F3F6FC;
                    border: 1px solid #DCE4F2;
                    border-radius: 16px;
                    padding: 12px;
                    margin-bottom: 20px;
                    text-align: center;
                ">
                    <img
                        src="data:image/svg+xml;base64,{image_base64}"
                        style="
                            width: 100%;
                            max-width: 260px;
                            border-radius: 12px;
                        "
                    >
                    <h3 style="
                        color: #243B60;
                        margin: 10px 0 5px 0;
                    ">{safe_name}</h3>
                    <p style="
                        color: #526176;
                        font-size: 13px;
                        min-height: 48px;
                    ">{safe_description}</p>
                </div>
                """,
                unsafe_allow_html=True
            )

st.divider()

st.caption(
    "FACE OFF! — Every face has a secret. Can you find it?"
)
