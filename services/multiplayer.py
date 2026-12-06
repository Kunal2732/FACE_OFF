
import hashlib
import secrets

from datetime import datetime, timezone

from services.supabase_client import get_supabase_client
from game.character_manager import load_characters
from game.game_logic import filter_characters
from game.question_manager import get_question_by_id


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def _load_characters():
    """Use the same character loader throughout FACE OFF!."""
    return load_characters()


def _normalize_id(value):
    """Normalize numeric character IDs for safe comparison."""
    if value is None:
        return None

    try:
        return int(value)
    except (TypeError, ValueError):
        return value


def _find_character(character_id, characters=None):
    """Find a character using its ID."""
    if characters is None:
        characters = _load_characters()

    target_id = _normalize_id(character_id)

    return next(
        (
            character for character in characters
            if _normalize_id(character.get("id")) == target_id
        ),
        None
    )


def _hash_token(token):
    """Hash a player's private access token."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _utc_now():
    """Return the current UTC timestamp."""
    return datetime.now(timezone.utc).isoformat()


def _get_player_context(room_code, player_token):
    """
    Verify the player's token and retrieve their room.

    Secret character IDs are used internally only.
    They are never returned in the public player list.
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

    players_result = (
        client.table("room_players")
        .select("id, player_name, is_host, is_ready")
        .eq("room_id", room["id"])
        .execute()
    )

    players = players_result.data or []

    if len(players) != 2:
        raise ValueError("This match requires exactly two players.")

    opponent = next(
        (item for item in players if item["id"] != player["id"]),
        None
    )

    if opponent is None:
        raise ValueError("Opponent not found.")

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
# LEAVE ROOM
# --------------------------------------------------

def leave_room(room_code, player_token):
    """
    End a room when an authenticated player leaves.

    A completed match is never overwritten.
    """

    if not room_code or not player_token:
        raise ValueError("Room code and player token are required.")

    client = get_supabase_client()

    room_result = (
        client.table("game_rooms")
        .select("id, room_code, status, game_state")
        .eq("room_code", room_code.strip().upper())
        .execute()
    )

    if not room_result.data:
        raise ValueError("Room not found.")

    room = room_result.data[0]

    player_result = (
        client.table("room_players")
        .select("id, player_name")
        .eq("room_id", room["id"])
        .eq("token_hash", _hash_token(player_token))
        .execute()
    )

    if not player_result.data:
        raise ValueError("Invalid player access token.")

    player = player_result.data[0]

    if room["status"] == "completed":
        return {
            "success": True,
            "status": "completed",
            "message": "The match was already completed."
        }

    if room["status"] == "abandoned":
        return {
            "success": True,
            "status": "abandoned",
            "message": "This room has already been closed."
        }

    state = room.get("game_state") or {}

    state["last_action"] = (
        f'{player["player_name"]} left the room. '
        "The match has ended."
    )

    result = (
        client.table("game_rooms")
        .update({
            "status": "abandoned",
            "game_state": state,
            "updated_at": _utc_now()
        })
        .eq("id", room["id"])
        .execute()
    )

    if not result.data:
        raise RuntimeError("Could not close the room.")

    return {
        "success": True,
        "status": "abandoned",
        "message": "You left the room. The match has ended."
    }


# --------------------------------------------------
# PLAYER READY AND GAME START
# --------------------------------------------------

def set_player_ready(room_code, player_token, secret_character_id):
    """
    Select a secret character and mark the player ready.

    Both players may select the same character.
    The match starts when both players are ready.
    """

    client, room, player, opponent, players = (
        _get_player_context(room_code, player_token)
    )

    if room["status"] != "waiting":
        raise ValueError("This room is no longer waiting.")

    characters = _load_characters()

    selected_character = _find_character(
        secret_character_id,
        characters
    )

    if selected_character is None:
        raise ValueError("Invalid secret character.")

    saved_character_id = selected_character["id"]

    result = (
        client.table("room_players")
        .update({
            "secret_character_id": saved_character_id,
            "is_ready": True
        })
        .eq("id", player["id"])
        .execute()
    )

    if not result.data:
        raise RuntimeError("Could not save your character selection.")

    updated_players = (
        client.table("room_players")
        .select("id, is_ready, secret_character_id")
        .eq("room_id", room["id"])
        .execute()
    ).data or []

    if len(updated_players) != 2:
        raise RuntimeError("The room must contain two players.")

    all_ready = all(
        item["is_ready"] and item["secret_character_id"] is not None
        for item in updated_players
    )

    if all_ready:
        initial_candidates = [
            character["id"] for character in characters
        ]

        previous_state = room.get("game_state") or {}
        round_number = previous_state.get("round_number", 1)

        game_state = {
            "round_number": round_number,
            "turn_number": 1,
            "pending_question": None,

            "used_questions": {
                item["id"]: []
                for item in updated_players
            },

            "candidate_ids": {
                item["id"]: initial_candidates.copy()
                for item in updated_players
            },

            "last_action": "The match has started."
        }

        first_player = secrets.choice(updated_players)

        client.table("game_rooms").update({
            "status": "playing",
            "current_turn": first_player["id"],
            "winner_player_id": None,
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

    question = get_question_by_id(question_id)

    if question is None:
        raise ValueError(
            "Invalid question. Only predefined questions are allowed."
        )

    used_questions = state.get("used_questions", {}).get(
        player["id"], []
    )

    if question_id in used_questions:
        raise ValueError("You have already asked this question.")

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

    state["used_questions"][player["id"]].append(question_id)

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

    characters = _load_characters()

    secret_character = _find_character(
        player["secret_character_id"],
        characters
    )

    if secret_character is None:
        raise RuntimeError(
            "Your secret character could not be found. "
            f"Saved ID: {player['secret_character_id']}. "
            f"Available IDs: {[item.get('id') for item in characters]}"
        )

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

    normalized_ids = {
        _normalize_id(item) for item in candidate_ids
    }

    current_candidates = [
        character for character in characters
        if _normalize_id(character["id"]) in normalized_ids
    ]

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

    client.table("game_actions").insert({
        "room_id": room["id"],
        "player_id": player["id"],
        "action_type": "answer_question",
        "question_id": question["id"],
        "answer": answer
    }).execute()

    state["pending_question"] = None
    state["turn_number"] = state.get("turn_number", 1) + 1

    state["last_action"] = (
        f'{player["player_name"]} answered '
        f'{"Yes" if answer else "No"}.'
    )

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

    guessed_character = _find_character(
        guessed_character_id,
        characters
    )

    if guessed_character is None:
        raise ValueError("Invalid character selection.")

    guessed_id = _normalize_id(guessed_character["id"])

    candidate_ids = state.get("candidate_ids", {}).get(
        player["id"], []
    )

    normalized_candidates = {
        _normalize_id(item) for item in candidate_ids
    }

    if guessed_id not in normalized_candidates:
        raise ValueError(
            "That character is no longer a possible candidate."
        )

    opponent_secret_id = opponent["secret_character_id"]

    if opponent_secret_id is None:
        raise RuntimeError(
            "Opponent's secret character is not selected."
        )

    is_correct = (
        guessed_id == _normalize_id(opponent_secret_id)
    )

    client.table("game_actions").insert({
        "room_id": room["id"],
        "player_id": player["id"],
        "action_type": "guess",
        "guessed_character_id": guessed_character["id"]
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

    candidate_ids = [
        item for item in candidate_ids
        if _normalize_id(item) != guessed_id
    ]

    state.setdefault("candidate_ids", {})[player["id"]] = (
        candidate_ids
    )

    state["last_action"] = (
        f'{player["player_name"]} made an incorrect guess.'
    )

    # Keep pending question, current turn and turn number unchanged.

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
# REQUEST REMATCH
# --------------------------------------------------

def request_rematch(room_code, player_token):
    """
    Register a player's rematch request.

    The database function handles both requests atomically.
    When both players request, the same room is reset.
    """

    if not room_code or not player_token:
        raise ValueError("Room code and player token are required.")

    client = get_supabase_client()

    result = client.rpc(
        "faceoff_request_rematch",
        {
            "p_room_code": room_code.strip().upper(),
            "p_token_hash": _hash_token(player_token)
        }
    ).execute()

    response = result.data

    if isinstance(response, list) and response:
        response = response[0]

    if not isinstance(response, dict):
        raise RuntimeError("The rematch request returned an invalid response.")

    return response


# --------------------------------------------------
# GET MATCH STATE
# --------------------------------------------------

def get_match_state(room_code, player_token):
    """
    Return information visible to the authenticated player.

    The player's own secret character is returned.
    The opponent's secret character is never returned.
    """

    client, room, player, opponent, players = (
        _get_player_context(room_code, player_token)
    )

    state = room.get("game_state") or {}
    characters = _load_characters()

    candidate_ids = state.get("candidate_ids", {}).get(
        player["id"], []
    )

    normalized_candidates = {
        _normalize_id(item) for item in candidate_ids
    }

    my_candidates = [
        character for character in characters
        if _normalize_id(character["id"]) in normalized_candidates
    ]

    my_secret_character = _find_character(
        player["secret_character_id"],
        characters
    )

    secret_character_error = None

    if my_secret_character is None:
        secret_character_error = (
            "Your saved character could not be matched with the "
            "characters loaded by this application. "
            f"Saved ID: {player['secret_character_id']}. "
            f"Available IDs: "
            f"{[_normalize_id(item.get('id')) for item in characters]}"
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

    public_room = {
        "id": room["id"],
        "room_code": room["room_code"],
        "status": room["status"],
        "current_turn": room["current_turn"],
        "winner_player_id": room["winner_player_id"]
    }

    rematch_requests = state.get("rematch_requests", [])
    if not isinstance(rematch_requests, list):
        rematch_requests = []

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

        "my_secret_character": my_secret_character,
        "secret_character_error": secret_character_error,

        "your_turn": (
            room["current_turn"] == player["id"]
        ),

        "pending_question": state.get("pending_question"),
        "candidate_characters": my_candidates,
        "turn_number": state.get("turn_number", 0),
        "round_number": state.get("round_number", 1),
        "last_action": state.get("last_action"),
        "actions": actions_result.data or [],

        "rematch_requested_by_me": (
            player["id"] in rematch_requests
        ),

        "opponent_rematch_requested": (
            opponent["id"] in rematch_requests
        )
    }
