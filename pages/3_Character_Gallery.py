
import base64
import html
from pathlib import Path

import streamlit as st

from game.character_manager import load_characters, get_character_image


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Character Gallery | FACE OFF!",
    page_icon="🎭",
    layout="wide"
)


# --------------------------------------------------
# LOAD CHARACTERS
# --------------------------------------------------

characters = load_characters()


# --------------------------------------------------
# SESSION STATE AND RESET
# --------------------------------------------------

DEFAULT_FILTERS = {
    "gallery_search": "",
    "gallery_hair_color": "All Colours",
    "gallery_hair_length": "All Lengths",
    "gallery_trait": "All Features",
}

for key, default_value in DEFAULT_FILTERS.items():
    if key not in st.session_state:
        st.session_state[key] = default_value


def reset_gallery_filters():
    for key, value in DEFAULT_FILTERS.items():
        st.session_state[key] = value


# --------------------------------------------------
# CHARACTER ATTRIBUTES
# --------------------------------------------------

def format_attribute(value):

    if value is None:
        return ""

    value = str(value).strip()

    if not value or value.lower() == "null":
        return ""

    return value.replace("_", " ").title()


def get_character_attributes(character):

    attributes = []

    hair_color = character.get("hair_color")
    hair_length = character.get("hair_length")
    hairstyle = character.get("hairstyle")

    if hair_color:
        attributes.append(
            f"Hair: {format_attribute(hair_color)}"
        )

    if hair_length:
        attributes.append(
            f"Length: {format_attribute(hair_length)}"
        )

    if hairstyle:
        attributes.append(
            f"Style: {format_attribute(hairstyle)}"
        )

    traits = character.get("traits") or []
    style_tags = character.get("hair_style_tags") or []

    combined_traits = list(
        dict.fromkeys(traits + style_tags)
    )

    for trait in combined_traits:

        formatted = format_attribute(trait)

        if formatted and formatted not in attributes:
            attributes.append(formatted)

    return attributes


def get_searchable_text(character):

    searchable_values = [
        character.get("name", ""),
        character.get("description", ""),
        character.get("hair_color", ""),
        character.get("hair_length", ""),
        character.get("hairstyle", ""),
    ]

    searchable_values.extend(
        character.get("traits") or []
    )

    searchable_values.extend(
        character.get("hair_style_tags") or []
    )

    return " ".join(
        str(value).replace("_", " ")
        for value in searchable_values
        if value is not None
    ).lower()


# --------------------------------------------------
# CHARACTER CARD HTML
# --------------------------------------------------

def build_character_card_html(character):

    name = html.escape(
        str(character.get("name", "Unknown"))
    )

    description = html.escape(
        str(
            character.get(
                "description",
                "No description available."
            )
        )
    )

    image_path = get_character_image(character)

    if image_path:

        image_file = Path(image_path)

        if image_file.exists():

            image_data = base64.b64encode(
                image_file.read_bytes()
            ).decode("utf-8")

            image_html = f"""
                <img
                    src="data:image/svg+xml;base64,{image_data}"
                    class="character-image"
                    alt="{name}"
                    loading="lazy"
                />
            """

        else:

            image_html = """
                <div class="image-placeholder">
                    Portrait unavailable
                </div>
            """

    else:

        image_html = """
            <div class="image-placeholder">
                Portrait unavailable
            </div>
        """

    attributes = get_character_attributes(character)

    attribute_html = "".join(
        f"""
        <span class="attribute-tag">
            {html.escape(attribute)}
        </span>
        """
        for attribute in attributes
    )

    return f"""
        <div class="character-card">

            <div class="portrait-container">
                {image_html}
            </div>

            <div class="character-info">

                <div class="character-name">
                    {name}
                </div>

                <div class="character-description">
                    {description}
                </div>

                <div class="attribute-container">
                    {attribute_html}
                </div>

            </div>

        </div>
    """


# --------------------------------------------------
# PAGE STYLING
# --------------------------------------------------

st.html("""
<style>

    /* PAGE HEADER */

    .gallery-hero {
        text-align: center;
        padding: 15px 0 25px;
    }

    .gallery-title {
        font-size: 2.5rem;
        font-weight: 800;
        margin-bottom: 8px;
        background: linear-gradient(90deg, #8b5cf6, #ec4899);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }

    .gallery-subtitle {
        color: var(--text-color);
        opacity: 0.75;
        font-size: 1rem;
    }


    /* CHARACTER GRID */

    .character-grid {
        display: grid;
        grid-template-columns:
            repeat(4, minmax(0, 1fr));
        gap: 18px;
        width: 100%;
        align-items: stretch;
    }


    /* CHARACTER CARD */

    .character-card {
        min-width: 0;
        height: 100%;
        overflow: hidden;
        border: 1px solid var(--secondary-background-color);
        border-radius: 15px;
        background: var(--secondary-background-color);
        display: flex;
        flex-direction: column;
        transition:
            transform 0.2s ease,
            border-color 0.2s ease;
    }

    .character-card:hover {
        transform: translateY(-3px);
        border-color: rgba(150, 140, 255, 0.65);
    }


    /* PORTRAIT */

    .portrait-container {
        width: 100%;
        aspect-ratio: 1 / 1;
        overflow: hidden;
        display: flex;
        align-items: center;
        justify-content: center;
        background: var(--background-color);
        flex-shrink: 0;
    }

    .character-image {
        width: 100%;
        height: 100%;
        object-fit: contain;
        display: block;
    }

    .image-placeholder {
        padding: 20px 10px;
        text-align: center;
        opacity: 0.6;
        font-size: 0.8rem;
    }


    /* CHARACTER INFORMATION */

    .character-info {
        padding: 13px;
        display: flex;
        flex-direction: column;
        flex-grow: 1;
    }

    .character-name {
        font-size: 1.05rem;
        font-weight: 750;
        margin-bottom: 7px;
        color: var(--text-color);
        overflow-wrap: anywhere;
    }

    .character-description {
        font-size: 0.82rem;
        line-height: 1.45;
        color: var(--text-color);
        opacity: 0.8;
        margin-bottom: 12px;
        overflow-wrap: anywhere;
        flex-grow: 1;
    }


    /* ATTRIBUTE TAGS */

    .attribute-container {
        display: flex;
        flex-wrap: wrap;
        gap: 5px;
        margin-top: auto;
    }

    .attribute-tag {
        font-size: 0.68rem;
        line-height: 1.3;
        padding: 4px 7px;
        border-radius: 20px;
        background: var(--background-color);
        border: 1px solid var(--border-color, #88888844);
        color: var(--text-color);
        overflow-wrap: anywhere;
    }


    /* LARGE DESKTOP */

    @media (min-width: 1500px) {

        .character-grid {
            grid-template-columns:
                repeat(5, minmax(0, 1fr));
            gap: 20px;
        }

    }


    /* TABLETS */

    @media (max-width: 1100px) {

        .character-grid {
            grid-template-columns:
                repeat(3, minmax(0, 1fr));
            gap: 14px;
        }

        .character-info {
            padding: 11px;
        }

    }


    /* MOBILE */

    @media (max-width: 640px) {

        .gallery-hero {
            padding: 10px 0 18px;
        }

        .gallery-title {
            font-size: 1.9rem;
        }

        .gallery-subtitle {
            font-size: 0.85rem;
            padding: 0 8px;
        }

        .character-grid {
            grid-template-columns:
                repeat(2, minmax(0, 1fr));
            gap: 10px;
        }

        .character-card {
            border-radius: 11px;
        }

        .character-info {
            padding: 9px;
        }

        .character-name {
            font-size: 0.9rem;
            margin-bottom: 5px;
        }

        .character-description {
            font-size: 0.74rem;
            line-height: 1.4;
            margin-bottom: 9px;
        }

        .attribute-container {
            gap: 4px;
        }

        .attribute-tag {
            font-size: 0.61rem;
            padding: 3px 5px;
        }

    }


    /* VERY NARROW PHONES */

    @media (max-width: 340px) {

        .character-grid {
            grid-template-columns:
                repeat(2, minmax(0, 1fr));
            gap: 7px;
        }

        .character-info {
            padding: 7px;
        }

        .character-name {
            font-size: 0.82rem;
        }

        .character-description {
            font-size: 0.69rem;
        }

        .attribute-tag {
            font-size: 0.57rem;
            padding: 2px 4px;
        }

    }

</style>
""")


# --------------------------------------------------
# PAGE HEADER
# --------------------------------------------------

st.html("""
<div class="gallery-hero">

    <div class="gallery-title">
        🎭 Character Gallery
    </div>

    <div class="gallery-subtitle">
        Meet all the characters of FACE OFF!
        Explore their appearances, hairstyles and features.
    </div>

</div>
""")


# --------------------------------------------------
# FILTER OPTIONS
# --------------------------------------------------

hair_colors = sorted({
    str(character.get("hair_color")).strip()
    for character in characters
    if character.get("hair_color")
    and str(character.get("hair_color")).lower() != "null"
})

hair_lengths = sorted({
    str(character.get("hair_length")).strip()
    for character in characters
    if character.get("hair_length")
    and str(character.get("hair_length")).lower() != "null"
})

all_features = set()

for character in characters:

    all_features.update(
        character.get("traits") or []
    )

    all_features.update(
        character.get("hair_style_tags") or []
    )

features = sorted({
    str(feature)
    for feature in all_features
    if feature
})


# --------------------------------------------------
# SEARCH AND RESET BUTTON
# --------------------------------------------------

st.subheader("Find a Character")

reset_column, search_column = st.columns(
    [1, 3],
    vertical_alignment="bottom"
)

with reset_column:

    st.button(
        "↻ Reset Filters",
        key="reset_gallery_filters",
        on_click=reset_gallery_filters,
        use_container_width=True
    )

with search_column:

    st.text_input(
        "Search characters",
        placeholder="Search by name, colour, hairstyle or feature...",
        key="gallery_search"
    )


# --------------------------------------------------
# FILTER DROPDOWNS
# --------------------------------------------------

filter_col1, filter_col2, filter_col3 = st.columns(3)

with filter_col1:

    st.selectbox(
        "Hair Colour",
        options=["All Colours"] + hair_colors,
        key="gallery_hair_color"
    )

with filter_col2:

    st.selectbox(
        "Hair Length",
        options=["All Lengths"] + hair_lengths,
        key="gallery_hair_length"
    )

with filter_col3:

    st.selectbox(
        "Character Feature",
        options=["All Features"] + features,
        format_func=lambda value: (
            value if value == "All Features"
            else format_attribute(value)
        ),
        key="gallery_trait"
    )


# --------------------------------------------------
# APPLY FILTERS
# --------------------------------------------------

search_query = (
    st.session_state["gallery_search"]
    .strip()
    .lower()
)

selected_color = st.session_state["gallery_hair_color"]
selected_length = st.session_state["gallery_hair_length"]
selected_feature = st.session_state["gallery_trait"]

filtered_characters = []

for character in characters:

    if search_query:

        if search_query not in get_searchable_text(character):
            continue

    if selected_color != "All Colours":

        if character.get("hair_color") != selected_color:
            continue

    if selected_length != "All Lengths":

        if character.get("hair_length") != selected_length:
            continue

    if selected_feature != "All Features":

        character_features = (
            (character.get("traits") or [])
            + (character.get("hair_style_tags") or [])
        )

        if selected_feature not in character_features:
            continue

    filtered_characters.append(character)


# --------------------------------------------------
# DISPLAY RESULTS
# --------------------------------------------------

st.divider()

st.markdown(
    f"**Showing {len(filtered_characters)} "
    f"of {len(characters)} characters**"
)

if not filtered_characters:

    st.info(
        "No characters match these filters. "
        "Try changing your search or resetting the filters."
    )

else:

    cards_html = "".join(
        build_character_card_html(character)
        for character in filtered_characters
    )

    st.html(
        f"""
        <div class="character-grid">
            {cards_html}
        </div>
        """
    )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "FACE OFF! — Every face has a secret. Can you find it?"
)
