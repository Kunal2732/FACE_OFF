
import json
from pathlib import Path

from game.portrait_generator import (
    generate_portrait,
    generate_all_portraits,
)


ROOT_DIR = Path(__file__).resolve().parent.parent
CHARACTERS_FILE = ROOT_DIR / "data" / "characters.json"
CHARACTERS_DIR = ROOT_DIR / "assets" / "characters"


def _normalise_character(character):
    """Clean and standardise character attributes."""
    character = dict(character)

    # Fix older JSON values such as the string "null".
    hair_colour = character.get("hair_color")

    if (
        hair_colour is None
        or str(hair_colour).strip().lower() in ("", "null", "none")
    ):
        character["hair_color"] = None
    else:
        character["hair_color"] = str(hair_colour).strip().title()

    character["traits"] = list(
        dict.fromkeys(character.get("traits") or [])
    )

    character["hair_style_tags"] = list(
        dict.fromkeys(character.get("hair_style_tags") or [])
    )

    character["description"] = str(
        character.get("description", "")
    ).strip()

    character["name"] = str(
        character.get("name", "")
    ).strip()

    return character


def validate_characters(characters):
    """Validate the complete character collection."""
    if not isinstance(characters, list) or not characters:
        raise ValueError("Character data must be a non-empty list.")

    seen_ids = set()
    seen_names = set()

    for character in characters:
        if not isinstance(character, dict):
            raise ValueError("Every character must be a JSON object.")

        required_fields = ("id", "name", "description", "image")

        for field in required_fields:
            if not character.get(field):
                raise ValueError(
                    f"Character is missing required field: {field}"
                )

        character_id = character["id"]

        if isinstance(character_id, bool) or not isinstance(
            character_id, int
        ):
            raise ValueError(
                f"Invalid character ID: {character_id}"
            )

        if character_id in seen_ids:
            raise ValueError(
                f"Duplicate character ID: {character_id}"
            )

        seen_ids.add(character_id)

        name = character["name"].strip().casefold()

        if name in seen_names:
            raise ValueError(
                f"Duplicate character name: {character['name']}"
            )

        seen_names.add(name)

        image_name = character["image"]

        if (
            not isinstance(image_name, str)
            or Path(image_name).name != image_name
            or not image_name.lower().endswith(".svg")
        ):
            raise ValueError(
                f"Invalid portrait filename for {character['name']}"
            )

    return True


def load_characters():
    """Load, normalise and validate all character records."""
    if not CHARACTERS_FILE.exists():
        raise FileNotFoundError(
            f"Character file not found: {CHARACTERS_FILE}"
        )

    try:
        with CHARACTERS_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)

    except json.JSONDecodeError as error:
        raise ValueError(
            f"Invalid characters.json: {error}"
        ) from error

    if not isinstance(data, dict):
        raise ValueError(
            "characters.json must contain a JSON object."
        )

    characters = data.get("characters")

    if not isinstance(characters, list):
        raise ValueError(
            "characters.json must contain a 'characters' list."
        )

    characters = [
        _normalise_character(character)
        for character in characters
    ]

    validate_characters(characters)

    return characters


def get_character_by_id(character_id):
    """Find a character using its stable ID."""
    for character in load_characters():
        if character["id"] == character_id:
            return character

    return None


def get_character_image(character):
    """Return the SVG portrait path for a character."""
    image_path = CHARACTERS_DIR / character["image"]

    if image_path.exists():
        return image_path

    # Generate only the missing portrait.
    CHARACTERS_DIR.mkdir(parents=True, exist_ok=True)

    svg = generate_portrait(character)
    image_path.write_text(svg, encoding="utf-8")

    return image_path


def regenerate_all_character_images():
    """Regenerate every portrait from the current character data."""
    characters = load_characters()

    return generate_all_portraits(
        characters,
        CHARACTERS_DIR,
    )
