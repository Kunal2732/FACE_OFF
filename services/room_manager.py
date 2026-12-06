
import hashlib
import secrets

from services.supabase_client import get_supabase_client


# Characters that are easy to distinguish when reading a room code.
ROOM_CODE_CHARACTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

MAX_PLAYERS_PER_ROOM = 2


def _validate_player_name(player_name):
    """Validate and normalize a player's display name."""

    if not isinstance(player_name, str):
        raise ValueError("Player name must be text.")

    player_name = player_name.strip()

    if not player_name:
        raise ValueError("Please enter your name.")

    if len(player_name) > 40:
        raise ValueError("Player name cannot exceed 40 characters.")

    return player_name


def _generate_room_code():
    """Generate a six-character room code."""

    return "".join(
        secrets.choice(ROOM_CODE_CHARACTERS)
        for _ in range(6)
    )


def _generate_player_token():
    """Generate a private, unpredictable player token."""

    return secrets.token_urlsafe(32)


def _hash_token(token):
    """Store only the SHA-256 hash of a player token."""

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


def create_room(player_name):
    """
    Create a new room and register its host.

    Returns the room code and the host's private token.
    """

    player_name = _validate_player_name(player_name)

    client = get_supabase_client()

    room_id = None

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

    room_result = (
        client.table("game_rooms")
        .insert({
            "room_code": room_code,
            "status": "waiting",
            "game_state": {}
        })
        .execute()
    )

    if not room_result.data:
        raise RuntimeError("Room creation failed.")

    room = room_result.data[0]
    room_id = room["id"]

    player_token = _generate_player_token()

    try:
        player_result = (
            client.table("room_players")
            .insert({
                "room_id": room_id,
                "player_name": player_name,
                "token_hash": _hash_token(player_token),
                "is_host": True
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
            "is_host": True
        }

    except Exception:
        client.table("game_rooms").delete().eq(
            "id", room_id
        ).execute()

        raise


def join_room(room_code, player_name):
    """
    Join an existing waiting room.

    A maximum of two players is allowed.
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
        .select("id, room_code, status")
        .eq("room_code", room_code)
        .execute()
    )

    if not room_result.data:
        raise ValueError("Room not found. Check the room code.")

    room = room_result.data[0]

    if room["status"] != "waiting":
        raise ValueError("This room is no longer accepting players.")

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
            "is_host": False
        })
        .execute()
    )

    if not player_result.data:
        raise RuntimeError("Could not join the room.")

    player = player_result.data[0]

    return {
        "room_id": room["id"],
        "room_code": room["room_code"],
        "player_id": player["id"],
        "player_name": player_name,
        "token": player_token,
        "is_host": False
    }


def get_player_room(room_code, player_token):
    """
    Verify a player's token and return safe room information.

    Secret character IDs and token hashes are not returned.
    """

    if not room_code or not player_token:
        return None

    client = get_supabase_client()

    room_result = (
        client.table("game_rooms")
        .select(
            "id, room_code, status, current_turn, "
            "winner_player_id, created_at, updated_at, "
            "expires_at, game_state"
        )
        .eq("room_code", room_code.strip().upper())
        .execute()
    )

    if not room_result.data:
        return None

    room = room_result.data[0]

    game_state = room.pop("game_state", None) or {}

    try:
        round_number = int(game_state.get("round_number", 1))
    except (TypeError, ValueError):
        round_number = 1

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

    # Never return the stored token hash.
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
        "current_player": player,
        "players": players_result.data or []
    }
