
import json
import hashlib
import secrets

from datetime import datetime, timezone
from pathlib import Path

from services.supabase_client import get_supabase_client
from game.game_logic import filter_characters
from game.question_manager import get_question_by_id


ROOT_DIR = Path(__file__).resolve().parent.parent
CHARACTERS_FILE = ROOT_DIR / "data" / "characters.json"


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def _load_characters():
    """Load all original FACE OFF! characters."""

    with CHARACTERS_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    return data.get("characters", [])


def _hash_token(token):
    """Hash a player's private access token."""

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


def _utc_now():
    """Return the current UTC timestamp."""

    return datetime.now(timezone.utc).isoformat()


def _get_player_context(room_code, player_token):
    """
    Verify a player's access token and retrieve their room.

    Secret character IDs are retrieved internally only.
    They are never included in the public player list.
    """

    if not room_code or not player_token:
        raise ValueError("Room code and player token are required.")

    client = get_supabase_client()

    room_result = (
        client.table("game_rooms")
        .select(
            "id, room_code, status, current_turn, "
            "winner_player_id, game_state"
        )
        .eq("room_code", room_code.strip().upper())
        .execute()
    )

    if not room_result.data:
        raise ValueError("Room not found.")

    room = room_result.data[0]

    player_result = (
        client.table("room_players")
        .select(
            "id, player_name, is_host, is_ready, "
            "secret_character_id"
        )
        .eq("room_id", room["id"])
        .eq("token_hash", _hash_token(player_token))
        .execute()
    )

    if not player_result.data:
        raise ValueError("Invalid player access token.")

    player = player_result.data[0]

    # Fetch public player information only.
    players_result = (
        client.table("room_players")
        .select("id, player_name, is_host, is_ready")
        .eq("room_id", room["id"])
        .execute()
    )

    players = players_result.data

    if len(players) != 2:
        raise ValueError("This match requires exactly two players.")

    opponent = next(
        (
            item for item in players
            if item["id"] != player["id"]
        ),
        None
    )

    if opponent is None:
        raise ValueError("Opponent not found.")

    # Retrieve opponent's secret separately for internal game logic.
    opponent_secret_result = (
        client.table("room_players")
        .select("secret_character_id")
        .eq("id", opponent["id"])
        .execute()
    )

    if not opponent_secret_result.data:
        raise ValueError("Opponent information could not be found.")

    opponent["secret_character_id"] = (
        opponent_secret_result.data[0]["secret_character_id"]
    )

    return client, room, player, opponent, players


# --------------------------------------------------
# PLAYER READY AND GAME START
# --------------------------------------------------

def set_player_ready(room_code, player_token, secret_character_id):
    """
    Select a secret character and mark the player ready.

    The game starts automatically when both players are ready.
    """

    client, room, player, opponent, players = (
        _get_player_context(room_code, player_token)
    )

    if room["status"] != "waiting":
        raise ValueError("This room is no longer waiting.")

    characters = _load_characters()

    valid_ids = {
        character["id"] for character in characters
    }

    if secret_character_id not in valid_ids:
        raise ValueError("Invalid secret character.")

    result = (
        client.table("room_players")
        .update({
            "secret_character_id": secret_character_id,
            "is_ready": True
        })
        .eq("id", player["id"])
        .execute()
    )

    if not result.data:
        raise RuntimeError("Could not save your character selection.")

    # Refresh readiness and private character selections.
    updated_players = (
        client.table("room_players")
        .select("id, is_ready, secret_character_id")
        .eq("room_id", room["id"])
        .execute()
    ).data

    if len(updated_players) != 2:
        raise RuntimeError("The room must contain two players.")

    all_ready = all(
        item["is_ready"] and item["secret_character_id"] is not None
        for item in updated_players
    )

    if all_ready:

        # Every player initially considers all characters possible.
        initial_candidates = [
            character["id"] for character in characters
        ]

        game_state = {
            "turn_number": 1,
            "pending_question": None,

            # Each player can ask each predefined question once.
            "used_questions": {
                item["id"]: []
                for item in updated_players
            },

            # Candidates represent the opponent's secret character.
            "candidate_ids": {
                item["id"]: initial_candidates.copy()
                for item in updated_players
            },

            "last_action": "The match has started."
        }

        # Randomly select the first player.
        first_player = secrets.choice(updated_players)

        client.table("game_rooms").update({
            "status": "playing",
            "current_turn": first_player["id"],
            "game_state": game_state,
            "updated_at": _utc_now()
        }).eq("id", room["id"]).execute()

        return {
            "status": "playing",
            "message": "Both players are ready. The match has started!",
            "your_turn": first_player["id"] == player["id"]
        }

    return {
        "status": "waiting",
        "message": "You are ready. Waiting for your opponent.",
        "your_turn": False
    }


# --------------------------------------------------
# ASK QUESTION
# --------------------------------------------------

def ask_question(room_code, player_token, question_id):
    """Ask one of the predefined FACE OFF! questions."""

    client, room, player, opponent, players = (
        _get_player_context(room_code, player_token)
    )

    if room["status"] != "playing":
        raise ValueError("The match is not active.")

    if room["current_turn"] != player["id"]:
        raise ValueError("It is not your turn.")

    state = room.get("game_state") or {}

    if state.get("pending_question"):
        raise ValueError("A question is already waiting for an answer.")

    # Find the selected predefined question.
    question = get_question_by_id(question_id)

    if question is None:
        raise ValueError(
            "Invalid question. Only predefined questions are allowed."
        )

    # Check whether this player has already used this question.
    used_questions = state.get("used_questions", {}).get(
        player["id"], []
    )

    if question_id in used_questions:
        raise ValueError("You have already asked this question.")

    # Make sure the question ID exists in the game state.
    state.setdefault("used_questions", {}).setdefault(
        player["id"], []
    )

    pending = {
        "question_id": question["id"],
        "question_text": question["question"],
        "trait": question["trait"],
        "asked_by": player["id"],
        "answerer": opponent["id"]
    }

    # Mark the question as used.
    state["used_questions"][player["id"]].append(question_id)

    # Record the question in the database.
    client.table("game_actions").insert({
        "room_id": room["id"],
        "player_id": player["id"],
        "action_type": "ask_question",
        "question_id": question["id"]
    }).execute()

    state["pending_question"] = pending

    state["last_action"] = (
        f'{player["player_name"]} asked a question.'
    )

    client.table("game_rooms").update({
        "game_state": state,
        "updated_at": _utc_now()
    }).eq("id", room["id"]).execute()

    return {
        "success": True,
        "question": question["question"],
        "message": "Question sent. Waiting for your opponent's answer."
    }


# --------------------------------------------------
# ANSWER QUESTION
# --------------------------------------------------

def answer_question(room_code, player_token, answer):
    """Answer the opponent's pending Yes/No question."""

    if not isinstance(answer, bool):
        raise ValueError("Answer must be Yes or No.")

    client, room, player, opponent, players = (
        _get_player_context(room_code, player_token)
    )

    if room["status"] != "playing":
        raise ValueError("The match is not active.")

    state = room.get("game_state") or {}

    pending = state.get("pending_question")

    if not pending:
        raise ValueError("There is no question waiting for an answer.")

    if pending["answerer"] != player["id"]:
        raise ValueError("You cannot answer this question.")

    question = get_question_by_id(pending["question_id"])

    if question is None:
        raise ValueError("The original question could not be found.")

    # Check the answer against this player's secret character.
    secret_id = player["secret_character_id"]

    characters = _load_characters()

    secret_character = next(
        (
            character for character in characters
            if character["id"] == secret_id
        ),
        None
    )

    if secret_character is None:
        raise RuntimeError("Your secret character is missing.")

    actual_answer = (
        question["trait"] in secret_character.get("traits", [])
    )

    if actual_answer != answer:
        raise ValueError(
            "Your answer does not match your secret character's traits."
        )

    asker_id = pending["asked_by"]

    candidate_ids = state.get("candidate_ids", {}).get(
        asker_id, []
    )

    current_candidates = [
        character for character in characters
        if character["id"] in candidate_ids
    ]

    # Eliminate candidates that do not match the answer.
    filtered = filter_characters(
        current_candidates,
        question["trait"],
        answer
    )

    if not filtered:
        raise ValueError(
            "This answer would eliminate every candidate. "
            "Please check the previous answers."
        )

    state["candidate_ids"][asker_id] = [
        character["id"] for character in filtered
    ]

    # Record the answer.
    client.table("game_actions").insert({
        "room_id": room["id"],
        "player_id": player["id"],
        "action_type": "answer_question",
        "question_id": question["id"],
        "answer": answer
    }).execute()

    state["pending_question"] = None

    state["turn_number"] = (
        state.get("turn_number", 1) + 1
    )

    state["last_action"] = (
        f'{player["player_name"]} answered '
        f'{"Yes" if answer else "No"}.'
    )

    # The person who answered gets the next turn.
    client.table("game_rooms").update({
        "current_turn": player["id"],
        "game_state": state,
        "updated_at": _utc_now()
    }).eq("id", room["id"]).execute()

    return {
        "success": True,
        "answer": answer,
        "remaining_candidates": len(filtered),
        "message": "Answer submitted successfully."
    }


# --------------------------------------------------
# MAKE GUESS
# --------------------------------------------------

def make_guess(room_code, player_token, guessed_character_id):
    """
    Guess the opponent's secret character at any time.

    An incorrect guess eliminates the selected character.
    It does not interrupt a pending question or change the turn.
    """

    client, room, player, opponent, players = (
        _get_player_context(room_code, player_token)
    )

    if room["status"] != "playing":
        raise ValueError("The match is not active.")

    state = room.get("game_state") or {}

    characters = _load_characters()

    guessed_character = next(
        (
            character for character in characters
            if character["id"] == guessed_character_id
        ),
        None
    )

    if guessed_character is None:
        raise ValueError("Invalid character selection.")

    candidate_ids = state.get("candidate_ids", {}).get(
        player["id"], []
    )

    if guessed_character_id not in candidate_ids:
        raise ValueError(
            "That character is no longer a possible candidate."
        )

    opponent_secret_id = opponent["secret_character_id"]

    if opponent_secret_id is None:
        raise RuntimeError(
            "Opponent's secret character is not selected."
        )

    is_correct = (
        guessed_character_id == opponent_secret_id
    )

    # Record the guess.
    client.table("game_actions").insert({
        "room_id": room["id"],
        "player_id": player["id"],
        "action_type": "guess",
        "guessed_character_id": guessed_character_id
    }).execute()

    if is_correct:

        state["last_action"] = (
            f'{player["player_name"]} guessed correctly!'
        )

        client.table("game_rooms").update({
            "status": "completed",
            "winner_player_id": player["id"],
            "game_state": state,
            "updated_at": _utc_now()
        }).eq("id", room["id"]).execute()

        return {
            "correct": True,
            "winner": player["player_name"],
            "message": "Correct guess! You won the match!"
        }

    # Wrong guesses eliminate only that character.
    candidate_ids = list(candidate_ids)
    candidate_ids.remove(guessed_character_id)

    state.setdefault("candidate_ids", {})[player["id"]] = candidate_ids

    state["last_action"] = (
        f'{player["player_name"]} made an incorrect guess.'
    )

    # IMPORTANT:
    # Do not clear pending_question.
    # Do not change current_turn.
    # Do not increment turn_number.
    #
    # The question and turn continue exactly as before the guess.

    client.table("game_rooms").update({
        "game_state": state,
        "updated_at": _utc_now()
    }).eq("id", room["id"]).execute()

    return {
        "correct": False,
        "remaining_candidates": len(candidate_ids),
        "message": (
            "Incorrect guess. The character has been eliminated. "
            "The current question and turn remain unchanged."
        )
    }


# --------------------------------------------------
# GET MATCH STATE
# --------------------------------------------------

def get_match_state(room_code, player_token):
    """
    Return information visible to the authenticated player.

    Each player receives:
    - Their own secret character.
    - Their own candidate list.
    - Public match information.

    The opponent's secret character is never returned.
    """

    client, room, player, opponent, players = (
        _get_player_context(room_code, player_token)
    )

    state = room.get("game_state") or {}

    candidate_ids = state.get("candidate_ids", {}).get(
        player["id"], []
    )

    characters = _load_characters()

    my_candidates = [
        character for character in characters
        if character["id"] in candidate_ids
    ]

    # Retrieve ONLY this authenticated player's own character.
    my_secret_character = next(
        (
            character for character in characters
            if character["id"] == player["secret_character_id"]
        ),
        None
    )

    actions_result = (
        client.table("game_actions")
        .select(
            "id, player_id, action_type, question_id, "
            "answer, guessed_character_id, created_at"
        )
        .eq("room_id", room["id"])
        .order("created_at")
        .execute()
    )

    # Public room information only.
    public_room = {
        "id": room["id"],
        "room_code": room["room_code"],
        "status": room["status"],
        "current_turn": room["current_turn"],
        "winner_player_id": room["winner_player_id"]
    }

    return {
        "room": public_room,

        "players": players,

        "current_player": {
            "id": player["id"],
            "player_name": player["player_name"],
            "is_host": player["is_host"]
        },

        "opponent": {
            "id": opponent["id"],
            "player_name": opponent["player_name"]
        },

        # Private character visible only to this authenticated player.
        "my_secret_character": my_secret_character,

        "your_turn": (
            room["current_turn"] == player["id"]
        ),

        "pending_question": state.get("pending_question"),

        "candidate_characters": my_candidates,

        "turn_number": state.get("turn_number", 0),

        "last_action": state.get("last_action"),

        "actions": actions_result.data
    }
