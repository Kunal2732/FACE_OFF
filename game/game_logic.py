
def filter_characters(characters, trait, answer):
    """
    Return characters whose trait matches the answer.

    answer=True means Yes.
    answer=False means No.
    """
    return [
        character
        for character in characters
        if (trait in character.get("traits", [])) == answer
    ]


def get_character_by_id(characters, character_id):
    for character in characters:
        if character["id"] == character_id:
            return character
    return None


def get_character_names(characters):
    return [character["name"] for character in characters]
