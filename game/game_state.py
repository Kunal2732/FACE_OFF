
import random


def start_new_game(user_secret_id, characters):
    """Create a fresh game with two independently selected secrets."""

    if len(characters) < 2:
        raise ValueError("At least two characters are required.")

    computer_secret = random.choice(characters)

    return {
        "game_started": True,
        "game_over": False,
        "winner": None,

        "user_secret_id": user_secret_id,
        "computer_secret_id": computer_secret["id"],

        "player_candidates": characters.copy(),
        "ai_candidates": characters.copy(),

        "player_questions_used": [],
        "ai_questions_used": [],

        "round": 1,
        "phase": "player_question",

        "current_ai_question": None,
        "history": []
    }


def finish_game(state, winner, message):
    state["game_over"] = True
    state["winner"] = winner
    state["history"].append(message)


def add_history(state, message):
    state["history"].append(message)
