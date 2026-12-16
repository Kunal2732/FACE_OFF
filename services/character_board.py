
"""Shared responsive clickable character board for FACE OFF!."""

import base64
import hashlib
import html
from pathlib import Path

import streamlit as st
from st_click_detector import click_detector

from game.character_manager import get_character_image


def _get_image_html(character):
    """Return an embedded portrait or a fallback placeholder."""

    image_path = get_character_image(character)

    if not image_path:
        return """
            <div class="faceoff-board-placeholder">
                Portrait unavailable
            </div>
        """

    image_path = Path(image_path)

    if not image_path.exists():
        return """
            <div class="faceoff-board-placeholder">
                Portrait unavailable
            </div>
        """

    image_bytes = image_path.read_bytes()
    encoded = base64.b64encode(image_bytes).decode("utf-8")

    mime_types = {
        ".svg": "image/svg+xml",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
    }

    mime_type = mime_types.get(
        image_path.suffix.lower(),
        "image/svg+xml",
    )

    safe_alt = html.escape(
        str(character.get("name", "Character")),
        quote=True,
    )

    return f"""
        <img
            class="faceoff-board-image"
            src="data:{mime_type};base64,{encoded}"
            alt="{safe_alt}"
        >
    """


def render_clickable_character_board(
    candidates,
    selected_guess_key,
    component_key,
    board_version_key,
    rerun_scope="app",
):
    """Render a responsive clickable character board."""

    if not candidates:
        st.warning("No possible characters remain.")
        return

    cards = []
    character_lookup = {}

    for character in candidates:
        character_id = str(character["id"])
        click_id = f"faceoff_character_{character_id}"

        character_lookup[click_id] = character

        safe_name = html.escape(
            str(character.get("name", "Unknown")),
            quote=True,
        )

        image_html = _get_image_html(character)

        cards.append(
            f"""
            <a
                class="faceoff-board-link"
                href="#"
                id="{html.escape(click_id, quote=True)}"
                title="Select {safe_name}"
            >
                <div class="faceoff-board-card">
                    {image_html}

                    <div class="faceoff-board-name">
                        {safe_name}
                    </div>

                    <div class="faceoff-board-hint">
                        Click to guess
                    </div>
                </div>
            </a>
            """
        )

    board_html = """
    <style>
    * {
        box-sizing: border-box;
    }

    .faceoff-board-grid {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(135px, 1fr));
        gap: 12px;
        width: 100%;
        padding: 4px 0;
    }

    .faceoff-board-link {
        display: block;
        width: 100%;
        min-width: 0;
        color: inherit;
        text-decoration: none !important;
        outline: none;
    }

    .faceoff-board-card {
        width: 100%;
        min-width: 0;
        height: 100%;
        overflow: hidden;
        padding: 7px;
        border: 1px solid rgba(128, 128, 128, 0.30);
        border-radius: 12px;
        background: var(--secondary-background-color, #f0f2f6);
        text-align: center;
        transition: transform 0.15s ease,
                    border-color 0.15s ease,
                    box-shadow 0.15s ease;
    }

    .faceoff-board-link:hover .faceoff-board-card {
        transform: translateY(-3px);
        border-color: #4b91e2;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.12);
    }

    .faceoff-board-image {
        display: block;
        width: 100%;
        height: 125px;
        object-fit: contain;
        border-radius: 8px;
    }

    .faceoff-board-placeholder {
        display: flex;
        align-items: center;
        justify-content: center;
        width: 100%;
        height: 125px;
        border-radius: 8px;
        background: var(--background-color, #ffffff);
        color: var(--text-color, #262730);
        font-size: 12px;
    }

    .faceoff-board-name {
        padding: 7px 2px 2px;
        color: var(--text-color, #262730);
        font-size: 13px;
        font-weight: 700;
        overflow-wrap: anywhere;
    }

    .faceoff-board-hint {
        padding: 2px 2px 3px;
        color: var(--text-color, #262730);
        opacity: 0.65;
        font-size: 10px;
    }

    @media (max-width: 640px) {
        .faceoff-board-grid {
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 8px;
        }

        .faceoff-board-card {
            padding: 5px;
            border-radius: 9px;
        }

        .faceoff-board-image,
        .faceoff-board-placeholder {
            height: 105px;
        }

        .faceoff-board-name {
            font-size: 11px;
            padding-top: 5px;
        }

        .faceoff-board-hint {
            font-size: 9px;
        }
    }

    @media (max-width: 380px) {
        .faceoff-board-grid {
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 8px;
        }

        .faceoff-board-image,
        .faceoff-board-placeholder {
            height: 115px;
        }
    }
    </style>

    <div class="faceoff-board-grid">
    """ + "".join(cards) + """
    </div>
    """

    # Generate a different component identity whenever the candidate
    # list changes. This forces a fresh frontend instance instead of
    # updating the existing st-click-detector instance.
    candidate_ids = sorted(
        str(character["id"]) for character in candidates
    )

    candidate_signature = hashlib.sha256(
        "|".join(candidate_ids).encode("utf-8")
    ).hexdigest()[:12]

    board_version = st.session_state.get(
        board_version_key,
        0,
    )

    component_instance_key = (
        f"{component_key}_{candidate_signature}_{board_version}"
    )

    clicked_id = click_detector(
        board_html,
        key=component_instance_key,
    )

    if clicked_id in character_lookup:
        selected_character = character_lookup[clicked_id]

        st.session_state[selected_guess_key] = (
            selected_character["id"]
        )

        # Increment the version to clear the previous click result.
        st.session_state[board_version_key] = (
            board_version + 1
        )

        st.rerun(scope=rerun_scope)
