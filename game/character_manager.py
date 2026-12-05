
import json
from pathlib import Path

from game.portrait_generator import generate_all_portraits


ROOT_DIR = Path(__file__).resolve().parent.parent
CHARACTERS_FILE = ROOT_DIR / "data" / "characters.json"
PORTRAITS_DIR = ROOT_DIR / "assets" / "characters"


def load_characters():
    """Load all characters from the JSON file."""
    if not CHARACTERS_FILE.exists():
        raise FileNotFoundError(
            f"Character data file not found: {CHARACTERS_FILE}"
        )

    with CHARACTERS_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    characters = data.get("characters", [])

    if not characters:
        raise ValueError("No characters were found in characters.json.")

    return characters


def create_portraits():
    """Generate SVG portraits for all characters."""
    characters = load_characters()

    return generate_all_portraits(
        characters,
        PORTRAITS_DIR
    )


def get_character_image(character):
    """Return the portrait path for a character."""
    image_path = PORTRAITS_DIR / character["image"]

    if not image_path.exists():
        create_portraits()

    return image_path


def get_character_by_id(character_id):
    """Find a character using its ID."""
    for character in load_characters():
        if character["id"] == character_id:
            return character

    return None


def get_character_by_name(name):
    """Find a character using its name."""
    for character in load_characters():
        if character["name"].lower() == name.lower():
            return character

    return None
