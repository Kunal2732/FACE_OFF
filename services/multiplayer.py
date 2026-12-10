
import hashlib
import secrets
from datetime import datetime, timezone

from services.supabase_client import get_supabase_client
from game.character_manager import load_characters
from game.game_logic import filter_characters, evaluate_question
from game.question_manager import get_question_by_id


# ==================================================
# CONSTANTS
# ==================================================

STARTING_GUESS_LIVES = 3


# ==================================================
# HELPERS
# ==================================================

def _load_characters():
    return load_characters()


def _normalize_id(value):
    if value is None:
        return None

    try:
        return int(value)
    except (TypeError, ValueError):
        return value


def _find_character(character_id, characters=None):
    if characters is None:
        characters = _load_characters()

    target_id = _normalize_id(character_id)

    return next(
        (
            character for character in characters
            if _normalize_id(character.get("id")) == target_id
        ),
        None,
    )


def _hash_token(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _utc_now():
    return datetime.now(timezone.utc).isoformat()


def _calculate_duration(started_at, completed_at):
    try:
        start = datetime.fromisoformat(
            started_at.replace("Z", "+00:00")
        )
        end = datetime.fromisoformat(
            completed_at.replace("Z", "+00:00")
        )

        return max(0, int((end - start).total_seconds()))

    except (TypeError, ValueError, AttributeError):
        return 0


def _get_player_context(
    room_code,
    player_token,
    require_two_players=True,
):
    """Authenticate a player and load their room information."""

    if not room_code or not player_token:
        raise ValueError("Room code and player token are required.")

    client = get_supabase_client()

    room_result = (
        client.table("game_rooms")
        .select(
            "id, room_code, status, current_turn, "
            "winner_player_id, game_state, created_at"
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
            "secret_character_id, auth_user_id, joined_at"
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
        .select(
            "id, player_name, is_host, is_ready, "
            "auth_user_id, joined_at"
        )
        .eq("room_id", room["id"])
        .execute()
    )

    players = players_result.data or []

    # Keep the host as player 1.
    players.sort(
        key=lambda item: (
            not bool(item.get("is_host")),
            item.get("joined_at") or "",
        )
    )

    if len(players) > 2:
        raise ValueError("This room contains too many players.")

    if require_two_players and len(players) != 2:
        raise ValueError("This match requires exactly two players.")

    opponent = next(
        (
            item for item in players
            if item["id"] != player["id"]
        ),
        None,
    )

    if require_two_players and opponent is None:
        raise ValueError("Opponent not found.")

    if opponent is not None:
        opponent_secret_result = (
            client.table("room_players")
            .select("secret_character_id")
            .eq("id", opponent["id"])
            .execute()
        )

        if not opponent_secret_result.data:
            raise ValueError(
                "Opponent information could not be found."
            )

        opponent["secret_character_id"] = (
            opponent_secret_result.data[0]["secret_character_id"]
        )

    return client, room, player, opponent, players


def _get_allowed_difficulties(difficulty):
    difficulty = str(difficulty or "medium").lower()

    allowed = {
        "easy": {"easy"},
        "medium": {"easy", "medium"},
        "hard": {"easy", "medium", "hard"},
    }

    return allowed.get(difficulty, allowed["medium"])


# ==================================================
# COMPLETED MATCH RECORDING
# ==================================================

def _record_completed_match(
    client,
    room,
    players,
    winner_player_id,
    state,
):
    """
    Record one completed match per room and round.

    The unique database index on (room_id, round_number)
    prevents duplicate records when this function is retried.
    """

    if len(players) != 2:
        raise ValueError(
            "Exactly two players are required to record a match."
        )

    winner = next(
        (
            item for item in players
            if item["id"] == winner_player_id
        ),
        None,
    )

    if winner is None:
        raise ValueError("The winning player could not be identified.")

    ordered_players = sorted(
        players,
        key=lambda item: (
            not bool(item.get("is_host")),
            item.get("joined_at") or "",
        ),
    )

    player1 = ordered_players[0]
    player2 = ordered_players[1]

    completed_at = _utc_now()

    round_number = int(state.get("round_number", 1))

    started_at = (
        state.get("match_started_at")
        or room.get("created_at")
        or completed_at
    )

    duration_seconds = _calculate_duration(
        started_at,
        completed_at,
    )

    difficulty = str(
        state.get("difficulty", "medium")
    ).lower()

    if difficulty not in ("easy", "medium", "hard"):
        difficulty = "medium"

    match_record = {
        "room_id": room["id"],
        "round_number": round_number,
        "difficulty": difficulty,

        "player1_id": player1["id"],
        "player2_id": player2["id"],

        "player1_auth_user_id": player1.get("auth_user_id"),
        "player2_auth_user_id": player2.get("auth_user_id"),

        "player1_name": player1["player_name"],
        "player2_name": player2["player_name"],

        "winner_player_id": winner["id"],
        "winner_auth_user_id": winner.get("auth_user_id"),

        "started_at": started_at,
        "completed_at": completed_at,
        "duration_seconds": duration_seconds,
    }

    (
        client.table("game_matches")
        .upsert(
            match_record,
            on_conflict="room_id,round_number",
            ignore_duplicates=True,
        )
        .execute()
    )


# ==================================================
# LEAVE ROOM
# ==================================================

def leave_room(room_code, player_token):
    """End an active room when a player leaves."""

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
            "message": "The match was already completed.",
        }

    if room["status"] == "abandoned":
        return {
            "success": True,
            "status": "abandoned",
            "message": "This room has already been closed.",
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
            "updated_at": _utc_now(),
        })
        .eq("id", room["id"])
        .execute()
    )

    if not result.data:
        raise RuntimeError("Could not close the room.")

    return {
        "success": True,
        "status": "abandoned",
        "message": "You left the room. The match has ended.",
    }


# ==================================================
# PLAYER READY AND GAME START
# ==================================================

def set_player_ready(room_code, player_token, secret_character_id):
    """
    Save a player's secret character.

    One player can select a character while waiting.
    The game starts only when both players are ready.
    Both players may choose the same character.

    Every new round starts with 3 guess lives per player.
    """

    client, room, player, opponent, players = (
        _get_player_context(
            room_code,
            player_token,
            require_two_players=False,
        )
    )

    if room["status"] != "waiting":
        raise ValueError("This room is no longer waiting.")

    characters = _load_characters()

    selected_character = _find_character(
        secret_character_id,
        characters,
    )

    if selected_character is None:
        raise ValueError("Invalid secret character.")

    result = (
        client.table("room_players")
        .update({
            "secret_character_id": selected_character["id"],
            "is_ready": True,
        })
        .eq("id", player["id"])
        .execute()
    )

    if not result.data:
        raise RuntimeError(
            "Could not save your character selection."
        )

    updated_players = (
        client.table("room_players")
        .select(
            "id, player_name, is_host, is_ready, "
            "secret_character_id, auth_user_id, joined_at"
        )
        .eq("room_id", room["id"])
        .execute()
    ).data or []

    if len(updated_players) > 2:
        raise RuntimeError("The room contains too many players.")

    if len(updated_players) < 2:
        return {
            "status": "waiting",
            "message": (
                "Your character is saved. "
                "Waiting for your opponent."
            ),
            "your_turn": False,
        }

    all_ready = all(
        item["is_ready"]
        and item["secret_character_id"] is not None
        for item in updated_players
    )

    if not all_ready:
        return {
            "status": "waiting",
            "message": "You are ready. Waiting for your opponent.",
            "your_turn": False,
        }

    initial_candidates = [
        character["id"] for character in characters
    ]

    previous_state = room.get("game_state") or {}

    difficulty = str(
        previous_state.get("difficulty", "medium")
    ).lower()

    if difficulty not in ("easy", "medium", "hard"):
        difficulty = "medium"

    game_state = {
        "round_number": int(
            previous_state.get("round_number", 1)
        ),
        "round_progress": 0,
        "turn_number": 1,
        "pending_question": None,
        "difficulty": difficulty,
        "match_started_at": _utc_now(),

        # Each player gets their own 3 guess lives.
        "guess_lives": {
            item["id"]: STARTING_GUESS_LIVES
            for item in updated_players
        },

        "used_questions": {
            item["id"]: []
            for item in updated_players
        },

        "candidate_ids": {
            item["id"]: initial_candidates.copy()
            for item in updated_players
        },

        "last_action": "The match has started.",
    }

    first_player = secrets.choice(updated_players)

    # Only one request can change a waiting room into a playing room.
    start_result = (
        client.table("game_rooms")
        .update({
            "status": "playing",
            "current_turn": first_player["id"],
            "winner_player_id": None,
            "game_state": game_state,
            "updated_at": _utc_now(),
        })
        .eq("id", room["id"])
        .eq("status", "waiting")
        .execute()
    )

    if not start_result.data:
        refreshed = (
            client.table("game_rooms")
            .select("status")
            .eq("id", room["id"])
            .execute()
        )

        if refreshed.data and refreshed.data[0]["status"] == "playing":
            return {
                "status": "playing",
                "message": "The match has started!",
                "your_turn": False,
            }

        raise RuntimeError("Could not start the match.")

    return {
        "status": "playing",
        "message": "Both players are ready. The match has started!",
        "your_turn": first_player["id"] == player["id"],
    }


# ==================================================
# ASK QUESTION
# ==================================================

def ask_question(room_code, player_token, question_id):
    """Ask a predefined Yes/No question."""

    client, room, player, opponent, players = (
        _get_player_context(room_code, player_token)
    )

    if room["status"] != "playing":
        raise ValueError("The match is not active.")

    if room["current_turn"] != player["id"]:
        raise ValueError("It is not your turn.")

    state = room.get("game_state") or {}

    if state.get("pending_question"):
        raise ValueError(
            "A question is already waiting for an answer."
        )

    question = get_question_by_id(question_id)

    if question is None:
        raise ValueError(
            "Invalid question. Only predefined questions are allowed."
        )

    difficulty = str(
        state.get("difficulty", "medium")
    ).lower()

    question_difficulty = str(
        question.get("difficulty", "easy")
    ).lower()

    if question_difficulty not in _get_allowed_difficulties(difficulty):
        raise ValueError(
            "This question is not available at the room's difficulty level."
        )

    question_id = question["id"]

    used_questions = state.setdefault(
        "used_questions", {}
    ).setdefault(player["id"], [])

    if any(
        _normalize_id(item) == _normalize_id(question_id)
        for item in used_questions
    ):
        raise ValueError("You have already asked this question.")

    pending = {
        "question_id": question_id,
        "question_text": question["question"],
        "question": question,
        "asked_by": player["id"],
        "answerer": opponent["id"],
    }

    used_questions.append(question_id)

    action_result = (
        client.table("game_actions")
        .insert({
            "room_id": room["id"],
            "player_id": player["id"],
            "action_type": "ask_question",
            "question_id": question_id,
        })
        .execute()
    )

    if not action_result.data:
        raise RuntimeError("Could not save the question action.")

    state["pending_question"] = pending
    state["last_action"] = (
        f'{player["player_name"]} asked a question.'
    )

    update_result = (
        client.table("game_rooms")
        .update({
            "game_state": state,
            "updated_at": _utc_now(),
        })
        .eq("id", room["id"])
        .eq("status", "playing")
        .execute()
    )

    if not update_result.data:
        raise RuntimeError(
            "Could not update the room with your question."
        )

    return {
        "success": True,
        "question": question["question"],
        "message": "Question sent. Waiting for your opponent's answer.",
    }


# ==================================================
# ANSWER QUESTION
# ==================================================

def answer_question(room_code, player_token, answer):
    """
    Validate the answer against the answering player's secret.

    The asking player's candidate list is updated.
    The answering player receives the next turn.

    A round completes after both players have answered
    one question each.

    Answering questions does not consume guess lives.
    """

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
        raise ValueError(
            "There is no question waiting for an answer."
        )

    if pending["answerer"] != player["id"]:
        raise ValueError("You cannot answer this question.")

    question = get_question_by_id(pending["question_id"])

    if question is None:
        raise ValueError("The original question could not be found.")

    characters = _load_characters()

    secret_character = _find_character(
        player["secret_character_id"],
        characters,
    )

    if secret_character is None:
        raise RuntimeError(
            "Your secret character could not be found. "
            f"Saved ID: {player['secret_character_id']}."
        )

    actual_answer = evaluate_question(secret_character, question)

    if actual_answer != answer:
        raise ValueError(
            "Your answer does not match your secret character's attributes."
        )

    asker_id = pending["asked_by"]

    candidate_ids = state.get(
        "candidate_ids", {}
    ).get(asker_id, [])

    normalized_ids = {
        _normalize_id(item) for item in candidate_ids
    }

    current_candidates = [
        character for character in characters
        if _normalize_id(character["id"]) in normalized_ids
    ]

    filtered = filter_characters(
        current_candidates,
        question,
        answer,
    )

    if not filtered:
        raise ValueError(
            "This answer would eliminate every candidate. "
            "Please check the previous answers."
        )

    state.setdefault("candidate_ids", {})[asker_id] = [
        character["id"] for character in filtered
    ]

    action_result = (
        client.table("game_actions")
        .insert({
            "room_id": room["id"],
            "player_id": player["id"],
            "action_type": "answer_question",
            "question_id": question["id"],
            "answer": answer,
        })
        .execute()
    )

    if not action_result.data:
        raise RuntimeError("Could not save the answer action.")

    state["pending_question"] = None

    state["turn_number"] = (
        int(state.get("turn_number", 1)) + 1
    )

    round_progress = state.get("round_progress")

    if round_progress is None:
        round_progress = (
            int(state.get("turn_number", 2)) - 2
        ) % 2

    round_progress = int(round_progress) + 1

    if round_progress >= 2:
        state["round_number"] = (
            int(state.get("round_number", 1)) + 1
        )
        round_progress = 0

    state["round_progress"] = round_progress

    state["last_action"] = (
        f'{player["player_name"]} answered '
        f'{"Yes" if answer else "No"}.'
    )

    update_result = (
        client.table("game_rooms")
        .update({
            "current_turn": player["id"],
            "game_state": state,
            "updated_at": _utc_now(),
        })
        .eq("id", room["id"])
        .eq("status", "playing")
        .execute()
    )

    if not update_result.data:
        raise RuntimeError(
            "Could not save the answer and update the turn."
        )

    return {
        "success": True,
        "answer": answer,
        "remaining_candidates": len(filtered),
        "round_number": state["round_number"],
        "turn_number": state["turn_number"],
        "message": "Answer submitted successfully.",
    }


# ==================================================
# MAKE GUESS
# ==================================================

def make_guess(room_code, player_token, guessed_character_id):
    """
    Guess at any time.

    Correct guess:
    - Immediately wins the match.

    Incorrect guess:
    - Removes the character from this player's candidates.
    - Consumes one guess life.
    - The third incorrect guess loses the match.
    - Preserves the pending question and current turn.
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
        characters,
    )

    if guessed_character is None:
        raise ValueError("Invalid character selection.")

    guessed_id = _normalize_id(guessed_character["id"])

    candidate_ids = state.get(
        "candidate_ids", {}
    ).get(player["id"], [])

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

    # --------------------------------------------------
    # CORRECT GUESS
    # --------------------------------------------------

    if is_correct:

        state["last_action"] = (
            f'{player["player_name"]} guessed correctly!'
        )

        completed_at = _utc_now()

        update_result = (
            client.table("game_rooms")
            .update({
                "status": "completed",
                "winner_player_id": player["id"],
                "game_state": state,
                "updated_at": completed_at,
            })
            .eq("id", room["id"])
            .eq("status", "playing")
            .execute()
        )

        if update_result.data:

            # Record the guess action.
            client.table("game_actions").insert({
                "room_id": room["id"],
                "player_id": player["id"],
                "action_type": "guess",
                "guessed_character_id": guessed_character["id"],
            }).execute()

            try:
                _record_completed_match(
                    client,
                    room,
                    players,
                    player["id"],
                    state,
                )
                recording_pending = False

            except Exception:
                recording_pending = True

            return {
                "correct": True,
                "game_over": True,
                "winner": player["player_name"],
                "lives_remaining": state.get(
                    "guess_lives", {}
                ).get(player["id"], STARTING_GUESS_LIVES),
                "recording_pending": recording_pending,
                "message": "Correct guess! You won the match!",
            }

        # Another request may have completed the match first.
        refreshed_room = (
            client.table("game_rooms")
            .select(
                "status, winner_player_id, game_state"
            )
            .eq("id", room["id"])
            .execute()
        )

        if not refreshed_room.data:
            raise RuntimeError(
                "Could not verify the completed match."
            )

        completed_room = refreshed_room.data[0]

        if completed_room["status"] == "completed":

            completed_state = (
                completed_room.get("game_state") or {}
            )

            _record_completed_match(
                client,
                room,
                players,
                completed_room["winner_player_id"],
                completed_state,
            )

            return {
                "correct": (
                    completed_room["winner_player_id"] == player["id"]
                ),
                "game_over": True,
                "winner": next(
                    (
                        item["player_name"]
                        for item in players
                        if item["id"] == completed_room["winner_player_id"]
                    ),
                    "Unknown",
                ),
                "message": "The match has already been completed.",
            }

        raise RuntimeError("Could not complete the match.")

    # --------------------------------------------------
    # INCORRECT GUESS — CONSUME ONE LIFE
    # --------------------------------------------------

    guess_lives = state.setdefault("guess_lives", {})

    # Backward compatibility for matches created before this update.
    for item in players:
        guess_lives.setdefault(
            item["id"],
            STARTING_GUESS_LIVES,
        )

    current_lives = int(
        guess_lives.get(player["id"], STARTING_GUESS_LIVES)
    )

    if current_lives <= 0:
        raise ValueError("You have no guess lives remaining.")

    remaining_lives = current_lives - 1
    guess_lives[player["id"]] = remaining_lives

    # Remove the incorrectly guessed character from this player's board.
    remaining_candidates = [
        item for item in candidate_ids
        if _normalize_id(item) != guessed_id
    ]

    state.setdefault("candidate_ids", {})[player["id"]] = (
        remaining_candidates
    )

    # Record the incorrect guess.
    action_result = (
        client.table("game_actions")
        .insert({
            "room_id": room["id"],
            "player_id": player["id"],
            "action_type": "guess",
            "guessed_character_id": guessed_character["id"],
        })
        .execute()
    )

    if not action_result.data:
        raise RuntimeError("Could not save the guess action.")

    # --------------------------------------------------
    # THIRD INCORRECT GUESS — PLAYER LOSES
    # --------------------------------------------------

    if remaining_lives == 0:

        winner_id = opponent["id"]

        state["last_action"] = (
            f'{player["player_name"]} ran out of guess lives. '
            f'{opponent["player_name"]} wins!'
        )

        completed_at = _utc_now()

        update_result = (
            client.table("game_rooms")
            .update({
                "status": "completed",
                "winner_player_id": winner_id,
                "game_state": state,
                "updated_at": completed_at,
            })
            .eq("id", room["id"])
            .eq("status", "playing")
            .execute()
        )

        if not update_result.data:

            refreshed_room = (
                client.table("game_rooms")
                .select("status, winner_player_id, game_state")
                .eq("id", room["id"])
                .execute()
            )

            if (
                refreshed_room.data
                and refreshed_room.data[0]["status"] == "completed"
            ):
                completed_room = refreshed_room.data[0]

                return {
                    "correct": False,
                    "game_over": True,
                    "winner": next(
                        (
                            item["player_name"]
                            for item in players
                            if item["id"] == completed_room["winner_player_id"]
                        ),
                        "Unknown",
                    ),
                    "message": "The match has already been completed.",
                }

            raise RuntimeError(
                "Could not complete the match after the final incorrect guess."
            )

        try:
            _record_completed_match(
                client,
                room,
                players,
                winner_id,
                state,
            )
            recording_pending = False

        except Exception:
            recording_pending = True

        return {
            "correct": False,
            "game_over": True,
            "winner": opponent["player_name"],
            "lives_remaining": 0,
            "remaining_candidates": len(remaining_candidates),
            "recording_pending": recording_pending,
            "message": (
                "You used all 3 guess lives! "
                f"{opponent['player_name']} wins the match."
            ),
        }

    # --------------------------------------------------
    # FIRST OR SECOND INCORRECT GUESS
    # --------------------------------------------------

    state["last_action"] = (
        f'{player["player_name"]} made an incorrect guess. '
        f'{remaining_lives} guess lives remaining.'
    )

    # Preserve pending_question, current_turn, turn_number,
    # and round_progress.
    update_result = (
        client.table("game_rooms")
        .update({
            "game_state": state,
            "updated_at": _utc_now(),
        })
        .eq("id", room["id"])
        .eq("status", "playing")
        .execute()
    )

    if not update_result.data:
        raise RuntimeError("Could not save the incorrect guess.")

    return {
        "correct": False,
        "game_over": False,
        "lives_remaining": remaining_lives,
        "remaining_candidates": len(remaining_candidates),
        "message": (
            f"Incorrect guess! You have "
            f"{remaining_lives} guess lives remaining."
        ),
    }


# ==================================================
# REQUEST REMATCH
# ==================================================

def request_rematch(room_code, player_token):
    """Register a rematch request through the existing database RPC."""

    if not room_code or not player_token:
        raise ValueError("Room code and player token are required.")

    client = get_supabase_client()

    room_result = (
        client.table("game_rooms")
        .select("id, game_state")
        .eq("room_code", room_code.strip().upper())
        .execute()
    )

    if not room_result.data:
        raise ValueError("Room not found.")

    previous_state = room_result.data[0].get("game_state") or {}
    previous_difficulty = previous_state.get("difficulty", "medium")

    result = client.rpc(
        "faceoff_request_rematch",
        {
            "p_room_code": room_code.strip().upper(),
            "p_token_hash": _hash_token(player_token),
        },
    ).execute()

    response = result.data

    if isinstance(response, list) and response:
        response = response[0]

    if not isinstance(response, dict):
        raise RuntimeError(
            "The rematch request returned an invalid response."
        )

    if response.get("status") == "waiting":
        refreshed_room = (
            client.table("game_rooms")
            .select("id, game_state")
            .eq("room_code", room_code.strip().upper())
            .execute()
        )

        if refreshed_room.data:
            new_state = (
                refreshed_room.data[0].get("game_state") or {}
            )

            new_state["difficulty"] = previous_difficulty
            new_state.setdefault("round_progress", 0)

            (
                client.table("game_rooms")
                .update({
                    "game_state": new_state,
                    "updated_at": _utc_now(),
                })
                .eq("id", refreshed_room.data[0]["id"])
                .execute()
            )

    return response


# ==================================================
# GET MATCH STATE
# ==================================================

def get_match_state(room_code, player_token):
    """
    Return only information visible to the current player.

    The opponent's secret character is never exposed.

    If a completed match has not yet been recorded,
    retry the recording using the unique room/round index.
    """

    client, room, player, opponent, players = (
        _get_player_context(room_code, player_token)
    )

    state = room.get("game_state") or {}

    if (
        room["status"] == "completed"
        and room.get("winner_player_id")
    ):
        _record_completed_match(
            client,
            room,
            players,
            room["winner_player_id"],
            state,
        )

    characters = _load_characters()

    candidate_ids = state.get(
        "candidate_ids", {}
    ).get(player["id"], [])

    normalized_candidates = {
        _normalize_id(item) for item in candidate_ids
    }

    my_candidates = [
        character for character in characters
        if _normalize_id(character["id"]) in normalized_candidates
    ]

    my_secret_character = _find_character(
        player["secret_character_id"],
        characters,
    )

    secret_character_error = None

    if my_secret_character is None:
        secret_character_error = (
            "Your saved character could not be matched with the "
            "characters loaded by this application. "
            f"Saved ID: {player['secret_character_id']}. "
            "Available IDs: "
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
        "winner_player_id": room["winner_player_id"],
    }

    rematch_requests = state.get("rematch_requests", [])

    if not isinstance(rematch_requests, list):
        rematch_requests = []

    difficulty = str(
        state.get("difficulty", "medium")
    ).lower()

    if difficulty not in ("easy", "medium", "hard"):
        difficulty = "medium"

    guess_lives = state.get("guess_lives", {})

    my_guess_lives = int(
        guess_lives.get(player["id"], STARTING_GUESS_LIVES)
    )

    opponent_guess_lives = (
        int(
            guess_lives.get(
                opponent["id"],
                STARTING_GUESS_LIVES,
            )
        )
        if opponent else STARTING_GUESS_LIVES
    )

    return {
        "room": public_room,
        "players": players,

        "current_player": {
            "id": player["id"],
            "player_name": player["player_name"],
            "is_host": player["is_host"],
        },

        "opponent": (
            {
                "id": opponent["id"],
                "player_name": opponent["player_name"],
            }
            if opponent else None
        ),

        "my_secret_character": my_secret_character,
        "secret_character_error": secret_character_error,

        "your_turn": (
            room["current_turn"] == player["id"]
        ),

        "pending_question": state.get("pending_question"),
        "candidate_characters": my_candidates,
        "turn_number": state.get("turn_number", 1),
        "round_number": state.get("round_number", 1),
        "difficulty": difficulty,
        "last_action": state.get("last_action"),
        "actions": actions_result.data or [],

        # Guess lives for the current player and opponent.
        "my_guess_lives": my_guess_lives,
        "opponent_guess_lives": opponent_guess_lives,

        "rematch_requested_by_me": (
            player["id"] in rematch_requests
        ),

        "opponent_rematch_requested": (
            opponent is not None
            and opponent["id"] in rematch_requests
        ),
    }
