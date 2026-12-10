
def normalize_id(value):
    """Normalize numeric IDs so 1 and '1' can be compared safely."""
    if value is None:
        return None

    try:
        return int(value)
    except (TypeError, ValueError):
        return value


def get_character_by_id(characters, character_id):
    """Find a character using its ID."""
    target_id = normalize_id(character_id)

    for character in characters:
        if normalize_id(character.get("id")) == target_id:
            return character

    return None


def get_character_names(characters):
    """Return a list of character names."""
    return [
        character.get("name", "Unknown")
        for character in characters
    ]


def evaluate_question(character, question):
    """
    Evaluate a question against one character.

    Supports the existing Boolean trait format:
        {"trait": "glasses"}

    Also supports detailed attributes:
        {
            "field": "hair_color",
            "operator": "equals",
            "value": "Indigo"
        }

    Supported operators:
        equals
        not_equals
        contains
        is_true
        is_false
    """

    if not isinstance(character, dict):
        return False

    if not isinstance(question, dict):
        return False

    # Backward compatibility with the existing question format.
    trait = question.get("trait")

    if trait:
        return trait in character.get("traits", [])

    field = question.get("field")

    if not field:
        return False

    actual_value = character.get(field)

    operator = question.get("operator", "equals")
    expected_value = question.get("value")

    if operator == "equals":
        return actual_value == expected_value

    if operator == "not_equals":
        return actual_value != expected_value

    if operator == "contains":
        if isinstance(actual_value, list):
            return expected_value in actual_value

        if isinstance(actual_value, str):
            return (
                str(expected_value).lower()
                in actual_value.lower()
            )

        return False

    if operator == "is_true":
        return actual_value is True

    if operator == "is_false":
        return actual_value is False

    return False


def filter_characters(characters, trait, answer):
    """
    Filter characters using a question or a legacy trait.

    Existing usage remains supported:
        filter_characters(characters, "glasses", True)

    New usage:
        filter_characters(characters, question, True)
    """

    if isinstance(trait, dict):
        question = trait
    else:
        question = {"trait": trait}

    return [
        character
        for character in characters
        if evaluate_question(character, question) == answer
    ]


def get_question_split(candidates, question):
    """Return the Yes and No candidate counts for a question."""

    yes_count = sum(
        evaluate_question(character, question)
        for character in candidates
    )

    no_count = len(candidates) - yes_count

    return yes_count, no_count
