
import hashlib
import secrets

from services.supabase_client import get_supabase_client


ROOM_CODE_CHARACTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
MAX_PLAYERS_PER_ROOM = 2
VALID_DIFFICULTIES = {"easy", "medium", "hard"}


def _validate_player_name(player_name):
    if not isinstance(player_name, str):
        raise ValueError("Player name must be text.")

    player_name = player_name.strip()

    if not player_name:
        raise ValueError("Please enter your name.")

    if len(player_name) > 40:
        raise ValueError("Player name cannot exceed 40 characters.")

    return player_name


def _validate_difficulty(difficulty):
    difficulty = str(difficulty).strip().lower()

    if difficulty not in VALID_DIFFICULTIES:
        raise ValueError("Choose Easy, Medium, or Hard difficulty.")

    return difficulty


def _generate_room_code():
    return "".join(
        secrets.choice(ROOM_CODE_CHARACTERS)
        for _ in range(6)
    )


def _generate_player_token():
    return secrets.token_urlsafe(32)


def _hash_token(token):
    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


def create_room(player_name, difficulty="medium", auth_user_id=None):
    """
    Create a room and register its host.

    auth_user_id:
        Supabase Auth user ID for registered users.
        None for guest users.
    """

    player_name = _validate_player_name(player_name)
    difficulty = _validate_difficulty(difficulty)

    client = get_supabase_client()

    # Generate a unique room code.
    for _ in range(10):
        room_code = _generate_room_code()

        existing = (
            client.table("game_rooms")
            .select("id")
            .eq("room_code", room_code)
            .execute()
        )

        if not existing.data:
            break
    else:
        raise RuntimeError(
            "Could not generate a unique room code. Please try again."
        )

    # Create the room.
    room_result = (
        client.table("game_rooms")
        .insert({
            "room_code": room_code,
            "status": "waiting",
            "game_state": {
                "round_number": 1,
                "difficulty": difficulty
            }
        })
        .execute()
    )

    if not room_result.data:
        raise RuntimeError("Room creation failed.")

    room = room_result.data[0]
    room_id = room["id"]

    player_token = _generate_player_token()

    try:
        # Register the host.
        player_result = (
            client.table("room_players")
            .insert({
                "room_id": room_id,
                "player_name": player_name,
                "token_hash": _hash_token(player_token),
                "is_host": True,
                "auth_user_id": auth_user_id
            })
            .execute()
        )

        if not player_result.data:
            raise RuntimeError("Host registration failed.")

        player = player_result.data[0]

        return {
            "room_id": room_id,
            "room_code": room_code,
            "player_id": player["id"],
            "player_name": player_name,
            "token": player_token,
            "is_host": True,
            "difficulty": difficulty
        }

    except Exception:
        # Remove the room if host registration fails.
        client.table("game_rooms").delete().eq(
            "id", room_id
        ).execute()

        raise


def join_room(room_code, player_name, auth_user_id=None):
    """
    Join an existing waiting room.

    auth_user_id:
        Supabase Auth user ID for registered users.
        None for guest users.
    """

    player_name = _validate_player_name(player_name)

    if not isinstance(room_code, str):
        raise ValueError("Enter a valid room code.")

    room_code = room_code.strip().upper()

    if len(room_code) != 6:
        raise ValueError("Room code must contain six characters.")

    client = get_supabase_client()

    room_result = (
        client.table("game_rooms")
        .select("id, room_code, status, game_state")
        .eq("room_code", room_code)
        .execute()
    )

    if not room_result.data:
        raise ValueError("Room not found. Check the room code.")

    room = room_result.data[0]

    if room["status"] != "waiting":
        raise ValueError(
            "This room is no longer accepting players."
        )

    players_result = (
        client.table("room_players")
        .select("id")
        .eq("room_id", room["id"])
        .execute()
    )

    if len(players_result.data or []) >= MAX_PLAYERS_PER_ROOM:
        raise ValueError("This room is already full.")

    player_token = _generate_player_token()

    player_result = (
        client.table("room_players")
        .insert({
            "room_id": room["id"],
            "player_name": player_name,
            "token_hash": _hash_token(player_token),
            "is_host": False,
            "auth_user_id": auth_user_id
        })
        .execute()
    )

    if not player_result.data:
        raise RuntimeError("Could not join the room.")

    player = player_result.data[0]

    game_state = room.get("game_state") or {}
    difficulty = game_state.get("difficulty", "medium")

    if difficulty not in VALID_DIFFICULTIES:
        difficulty = "medium"

    return {
        "room_id": room["id"],
        "room_code": room["room_code"],
        "player_id": player["id"],
        "player_name": player_name,
        "token": player_token,
        "is_host": False,
        "difficulty": difficulty
    }


def get_player_room(room_code, player_token):
    """
    Verify a player's room access using the hashed private token.

    The raw token and secret character are never returned.
    """

    if not room_code or not player_token:
        return None

    client = get_supabase_client()

    room_result = (
        client.table("game_rooms")
        .select(
            "id, room_code, status, current_turn, winner_player_id, "
            "created_at, updated_at, expires_at, game_state"
        )
        .eq("room_code", room_code.strip().upper())
        .execute()
    )

    if not room_result.data:
        return None

    room = room_result.data[0]

    game_state = room.pop("game_state", None) or {}

    try:
        round_number = int(
            game_state.get("round_number", 1)
        )
    except (TypeError, ValueError):
        round_number = 1

    difficulty = game_state.get("difficulty", "medium")

    if difficulty not in VALID_DIFFICULTIES:
        difficulty = "medium"

    player_result = (
        client.table("room_players")
        .select(
            "id, player_name, is_host, is_ready, token_hash"
        )
        .eq("room_id", room["id"])
        .eq("token_hash", _hash_token(player_token))
        .execute()
    )

    if not player_result.data:
        return None

    player = player_result.data[0]

    # Never expose the stored token hash.
    player.pop("token_hash", None)

    players_result = (
        client.table("room_players")
        .select("id, player_name, is_host, is_ready")
        .eq("room_id", room["id"])
        .execute()
    )

    return {
        "room": room,
        "round_number": round_number,
        "difficulty": difficulty,
        "current_player": player,
        "players": players_result.data or []
    }
