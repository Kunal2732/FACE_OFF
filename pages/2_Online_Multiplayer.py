
import base64
import html
from pathlib import Path
from st_clickable_images import clickable_images
import streamlit as st

from game.character_manager import load_characters, get_character_image
from game.question_manager import (
    load_questions,
    get_available_questions,
    get_question_categories,
)
from game.ai_opponent import get_suggested_questions

from services.auth_manager import get_current_user, get_profile

from services.room_manager import (
    create_room,
    join_room,
    get_player_room,
)

from services.multiplayer import (
    set_player_ready,
    get_match_state,
    ask_question,
    answer_question,
    make_guess,
    leave_room,
    request_rematch,
)


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Online Multiplayer | FACE OFF!",
    page_icon="🎭",
    layout="wide",
)

SESSION_KEY = "faceoff_online_session"

characters = load_characters()
questions = load_questions()


# ==================================================
# RESPONSIVE STYLING
# ==================================================

st.html("""
<style>

.stMainBlockContainer {
    padding-top: 1.5rem;
    padding-bottom: 2rem;
}

.online-character-card {
    width: 100%;
    min-width: 0;
    overflow: hidden;
    box-sizing: border-box;
    border: 1px solid rgba(128,128,128,0.3);
    border-radius: 12px;
    padding: 6px;
    background: var(--secondary-background-color);
    text-align: center;
}

.online-character-card img {
    display: block;
    width: 100%;
    aspect-ratio: 1 / 1;
    object-fit: contain;
    border-radius: 8px;
}

.online-character-name {
    color: var(--text-color);
    font-size: 13px;
    font-weight: 700;
    padding: 5px 2px 2px;
    overflow-wrap: anywhere;
}

.online-character-attributes {
    display: none;
}

.online-image-placeholder {
    width: 100%;
    aspect-ratio: 1 / 1;
    display: flex;
    align-items: center;
    justify-content: center;
    background: var(--background-color);
    color: var(--text-color);
    opacity: 0.65;
    font-size: 0.8rem;
    border-radius: 8px;
}

/* ACTUAL CHARACTER GRID */

.online-character-grid {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 10px;
    width: 100%;
    box-sizing: border-box;
}

@media (max-width: 900px) {
    .stMainBlockContainer {
        padding-left: 1.2rem;
        padding-right: 1.2rem;
    }

    .online-character-grid {
        gap: 8px;
    }

    .online-character-card {
        padding: 5px;
    }
}

@media (max-width: 640px) {
    .stMainBlockContainer {
        padding-top: 1rem;
        padding-left: 0.75rem;
        padding-right: 0.75rem;
    }

    .online-character-grid {
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 7px;
    }

    .online-character-card {
        padding: 4px;
        border-radius: 9px;
    }

    .online-character-name {
        font-size: 11px;
        padding: 4px 1px;
    }

    .stButton > button,
    .stFormSubmitButton > button {
        min-height: 2.8rem;
        font-size: 0.85rem;
        white-space: normal;
    }

    [data-testid="stMetricLabel"] {
        font-size: 0.75rem;
    }

    [data-testid="stMetricValue"] {
        font-size: 1.35rem;
    }
}

@media (max-width: 380px) {
    .online-character-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 7px;
    }

    .online-character-name {
        font-size: 11px;
    }
}

.stButton > button,
.stFormSubmitButton > button {
    min-height: 2.6rem;
    white-space: normal;
    overflow-wrap: anywhere;
}

[data-testid="stMetric"] {
    min-width: 0;
    overflow-wrap: anywhere;
}

</style>
""")


# ==================================================
# REGISTERED USER IDENTITY
# ==================================================

current_user = get_current_user()

auth_user_id = None
registered_player_name = None

if current_user:
    auth_user_id = str(current_user.id)

    profile = get_profile(auth_user_id) or {}

    registered_player_name = (
        profile.get("display_name")
        or profile.get("username")
        or (current_user.email or "").split("@")[0]
        or "Player"
    )

    registered_player_name = str(
        registered_player_name
    ).strip()[:40]

    if not registered_player_name:
        registered_player_name = "Player"


# ==================================================
# CHARACTER HELPERS
# ==================================================

def get_character_attributes(character):

    attributes = []

    hair_color = character.get("hair_color")
    hair_length = character.get("hair_length")
    hairstyle = character.get("hairstyle")

    if hair_color:
        attributes.append(f"Hair colour: {hair_color}")

    if hair_length:
        attributes.append(f"Hair length: {hair_length}")

    if hairstyle:
        attributes.append(
            f"Hairstyle: {str(hairstyle).replace('_', ' ').title()}"
        )

    for trait in character.get("traits", []):
        attributes.append(
            str(trait).replace("_", " ").title()
        )

    for tag in character.get("hair_style_tags", []):
        label = str(tag).replace("_", " ").title()

        if not any(
            label.lower() in item.lower()
            for item in attributes
        ):
            attributes.append(label)

    return attributes


def get_character_image_html(character):

    image_path = get_character_image(character)

    safe_name = html.escape(
        str(character.get("name", "Unknown"))
    )

    if image_path:
        image_file = Path(image_path)

        if image_file.exists():
            image_bytes = image_file.read_bytes()

            image_base64 = base64.b64encode(
                image_bytes
            ).decode("utf-8")

            image_html = f"""
                <img
                    src="data:image/svg+xml;base64,{image_base64}"
                    alt="{safe_name}"
                    loading="lazy"
                >
            """
        else:
            image_html = """
                <div class="online-image-placeholder">
                    Portrait unavailable
                </div>
            """
    else:
        image_html = """
            <div class="online-image-placeholder">
                Portrait unavailable
            </div>
        """

    attributes = get_character_attributes(character)

    safe_attributes = html.escape(
        " • ".join(attributes[:5])
    )

    return f"""
        <div class="online-character-card">
            {image_html}

            <div class="online-character-name">
                {safe_name}
            </div>

            <div class="online-character-attributes">
                {safe_attributes}
            </div>
        </div>
    """


def render_character_preview(character):

    if character:
        st.html(get_character_image_html(character))


def render_character_details(character):

    if not character:
        return

    st.markdown(f"**{character['name']}**")

    st.write(character.get("description", ""))

    attributes = get_character_attributes(character)

    if attributes:
        st.caption("Character attributes")
        st.write(" · ".join(attributes))


def render_character_board(
    candidates,
    round_number,
    selected_guess_key,
):
    """
    Display a responsive, clickable character board.
    Uses the same clickable-images component as Single Player.
    """

    if not candidates:
        st.warning("No possible characters remain.")
        return

    st.caption(
        "Click a character portrait to select it as your guess."
    )

    image_paths = []
    character_names = []

    for character in candidates:
        image_path = get_character_image(character)

        if not image_path:
            continue

        image_bytes = Path(image_path).read_bytes()

        image_base64 = base64.b64encode(
            image_bytes
        ).decode("utf-8")

        safe_name = html.escape(
            str(character["name"])
        )

        card_svg = f"""
        <svg xmlns="http://www.w3.org/2000/svg"
             xmlns:xlink="http://www.w3.org/1999/xlink"
             width="160"
             height="150"
             viewBox="0 0 160 150">

            <rect
                x="1"
                y="1"
                width="158"
                height="148"
                rx="10"
                fill="#eeeeee"
                stroke="#999999"
                stroke-width="1"
            />

            <image
                href="data:image/svg+xml;base64,{image_base64}"
                xlink:href="data:image/svg+xml;base64,{image_base64}"
                x="8"
                y="4"
                width="144"
                height="112"
                preserveAspectRatio="xMidYMid meet"
            />

            <text
                x="80"
                y="132"
                text-anchor="middle"
                font-family="Arial, sans-serif"
                font-size="11"
                font-weight="bold"
                fill="#222222">
                {safe_name}
            </text>

            <text
                x="80"
                y="144"
                text-anchor="middle"
                font-family="Arial, sans-serif"
                font-size="8"
                fill="#555555">
                Click to guess
            </text>

        </svg>
        """

        card_base64 = base64.b64encode(
            card_svg.encode("utf-8")
        ).decode("utf-8")

        image_paths.append(
            f"data:image/svg+xml;base64,{card_base64}"
        )

        character_names.append(character["name"])

    if not image_paths:
        st.warning("No character portraits could be loaded.")
        return

    candidate_signature = "_".join(
        str(character["id"])
        for character in candidates
    )

    board_version_key = (
        f"online_board_click_version_{round_number}"
    )

    board_version = st.session_state.get(
        board_version_key,
        0,
    )

    clicked_index = clickable_images(
        paths=image_paths,
        titles=character_names,
        div_style={
            "display": "flex",
            "flex-wrap": "wrap",
            "justify-content": "center",
            "align-items": "center",
            "gap": "8px",
            "width": "100%",
        },
        img_style={
            "width": "18%",
            "min-width": "75px",
            "max-width": "160px",
            "height": "150px",
            "object-fit": "contain",
            "cursor": "pointer",
            "border-radius": "10px",
            "margin": "3px",
        },
        key=(
            f"online_clickable_board_"
            f"{round_number}_"
            f"{candidate_signature}_"
            f"{board_version}"
        ),
    )

    if (
        isinstance(clicked_index, int)
        and 0 <= clicked_index < len(image_paths)
    ):
        selected_character = candidates[
            clicked_index
        ]

        st.session_state[selected_guess_key] = (
            selected_character["id"]
        )

        # Clear the previous click result.
        st.session_state[board_version_key] = (
            board_version + 1
        )

        st.rerun(scope="fragment")


def find_character(character_id):

    return next(
        (
            character for character in characters
            if str(character["id"]) == str(character_id)
        ),
        None,
    )


def render_guess_lives(lives):

    try:
        lives = int(lives)
    except (TypeError, ValueError):
        lives = 3

    lives = max(0, min(3, lives))

    hearts = "❤️" * lives + "🖤" * (3 - lives)

    st.markdown(f"### {hearts}")

    st.caption(
        f"{lives} of 3 guess lives remaining"
    )


# ==================================================
# SESSION HELPERS
# ==================================================

def save_room_session(room_details):

    st.session_state[SESSION_KEY] = {
        "room_code": room_details["room_code"],
        "token": room_details["token"],
        "player_id": room_details["player_id"],
        "player_name": room_details["player_name"],
        "is_host": room_details["is_host"],
    }


def clear_room_session():

    st.session_state.pop(SESSION_KEY, None)


def show_player_list(players):

    for player in players:

        ready_text = (
            "Ready" if player.get("is_ready")
            else "Not ready"
        )

        host_text = (
            " — Host" if player.get("is_host")
            else ""
        )

        st.write(
            f"**{player['player_name']}**"
            f"{host_text} — {ready_text}"
        )


def difficulty_label(value):

    return str(value).capitalize()


# ==================================================
# HEADER
# ==================================================

st.title("🌐 FACE OFF! — Online Multiplayer")

st.write(
    "Create a room or join a friend's room to play on separate devices."
)

if auth_user_id:
    st.caption(
        f"Logged in as **{registered_player_name}**. "
        "Your match results will be linked to your profile."
    )
else:
    st.caption(
        "Playing as a guest. Your match results will not be linked "
        "to a registered profile."
    )

st.divider()


# ==================================================
# CREATE / JOIN
# ==================================================

if SESSION_KEY not in st.session_state:

    create_tab, join_tab = st.tabs(
        ["Create a Room", "Join a Room"]
    )

    with create_tab:

        st.subheader("Create a New Room")

        with st.form("create_room_form"):

            if auth_user_id:
                st.info(
                    f"Your player name: **{registered_player_name}**"
                )
                host_name = registered_player_name
            else:
                host_name = st.text_input(
                    "Your Name",
                    max_chars=40,
                    placeholder="Enter your name",
                )

            room_difficulty = st.selectbox(
                "Game Difficulty",
                ["easy", "medium", "hard"],
                index=1,
                format_func=difficulty_label,
                help=(
                    "Easy: basic questions. Medium: basic and "
                    "attribute questions. Hard: all questions."
                ),
            )

            create_submitted = st.form_submit_button(
                "Create Room",
                type="primary",
                use_container_width=True,
            )

        if create_submitted:

            if not host_name.strip():
                st.error("Please enter your name.")
            else:
                try:
                    room_details = create_room(
                        host_name.strip(),
                        difficulty=room_difficulty,
                        auth_user_id=auth_user_id,
                    )

                    save_room_session(room_details)
                    st.rerun()

                except Exception as error:
                    st.error(
                        f"Could not create room: {error}"
                    )

    with join_tab:

        st.subheader("Join an Existing Room")

        with st.form("join_room_form"):

            if auth_user_id:
                st.info(
                    f"Your player name: **{registered_player_name}**"
                )
                guest_name = registered_player_name
            else:
                guest_name = st.text_input(
                    "Your Name",
                    max_chars=40,
                    placeholder="Enter your name",
                )

            room_code_input = st.text_input(
                "Room Code",
                max_chars=6,
                placeholder="Enter the 6-character room code",
            )

            join_submitted = st.form_submit_button(
                "Join Room",
                type="primary",
                use_container_width=True,
            )

        if join_submitted:

            if not guest_name.strip():
                st.error("Please enter your name.")

            elif not room_code_input.strip():
                st.error("Please enter the room code.")

            else:
                try:
                    room_details = join_room(
                        room_code_input.strip().upper(),
                        guest_name.strip(),
                        auth_user_id=auth_user_id,
                    )

                    save_room_session(room_details)
                    st.rerun()

                except Exception as error:
                    st.error(
                        f"Could not join the room: {error}"
                    )

    st.stop()


# ==================================================
# ROOM DETAILS
# ==================================================

session = st.session_state[SESSION_KEY]

room_code = session["room_code"]
player_token = session["token"]

st.subheader("Your Online Room")

room_col1, room_col2 = st.columns([2, 1])

with room_col1:
    st.markdown("**Room Code**")
    st.code(room_code)

with room_col2:
    st.markdown("**Your Name**")
    st.write(session["player_name"])


# ==================================================
# REFRESH / LEAVE
# ==================================================

refresh_col, leave_col = st.columns(2)

with refresh_col:

    if st.button(
        "🔄 Refresh Now",
        use_container_width=True,
    ):
        st.rerun()

with leave_col:

    if st.button(
        "Leave This Room",
        use_container_width=True,
    ):
        try:
            leave_room(room_code, player_token)
            clear_room_session()
            st.rerun()

        except Exception as error:
            st.error(
                f"Could not leave the room: {error}"
            )


# ==================================================
# AUTOMATIC REFRESH
# ==================================================

auto_refresh = st.toggle(
    "Automatically refresh room and game",
    value=True,
    key="online_auto_refresh",
)

if auto_refresh:
    st.caption(
        "Game updates automatically approximately every 3 seconds."
    )
else:
    st.caption("Automatic updates are paused.")


# ==================================================
# ROOM CONTENT
# ==================================================

@st.fragment(run_every="3s" if auto_refresh else None)
def render_room_content():

    try:
        room_data = get_player_room(
            room_code,
            player_token,
        )

    except Exception as error:
        st.error(
            f"Could not load room information: {error}"
        )
        return

    if room_data is None:
        st.error(
            "Room not found or access token is invalid."
        )
        return

    room = room_data["room"]
    current_player = room_data["current_player"]
    players = room_data["players"]

    round_number = room_data.get("round_number", 1)
    difficulty = room_data.get("difficulty", "medium")

    # --------------------------------------------------
    # ABANDONED ROOM
    # --------------------------------------------------

    if room["status"] == "abandoned":

        st.divider()
        st.subheader("🚪 Match Ended")

        st.warning(
            "One of the players left the room. This match has ended."
        )

        show_player_list(players)

        st.info(
            "You can leave this room using the button above."
        )

        return

    # --------------------------------------------------
    # WAITING ROOM
    # --------------------------------------------------

    if room["status"] == "waiting":

        st.subheader("⏳ Waiting Room")

        if round_number > 1:
            st.info(
                f"🔁 Rematch — Round {round_number}"
            )

        st.metric(
            "Game Difficulty",
            difficulty_label(difficulty),
        )

        st.write("Players in this room:")
        show_player_list(players)

        if len(players) < 2:
            st.info(
                "Waiting for the second player. Share your room code."
            )

        st.divider()

        if not current_player.get("is_ready", False):

            st.subheader("Choose Your Secret Character")

            st.write(
                "Select the character your opponent must identify."
            )

            selected_name = st.selectbox(
                "Select your character",
                [character["name"] for character in characters],
                key=f"online_secret_round_{round_number}",
            )

            selected_character = next(
                character for character in characters
                if character["name"] == selected_name
            )

            preview_col, description_col = st.columns([1, 2])

            with preview_col:
                render_character_preview(selected_character)

            with description_col:
                render_character_details(selected_character)

                st.warning(
                    "Your opponent cannot see your selection."
                )

            if st.button(
                "I'm Ready",
                type="primary",
                use_container_width=True,
                key=f"online_ready_round_{round_number}",
            ):
                try:
                    set_player_ready(
                        room_code,
                        player_token,
                        selected_character["id"],
                    )

                    st.success("You are ready!")
                    st.rerun(scope="fragment")

                except Exception as error:
                    st.error(
                        f"Could not mark you ready: {error}"
                    )

        else:

            st.success("You are ready!")

            st.info(
                "Your secret character has been saved. "
                "Waiting for the other player."
            )

        return

    # --------------------------------------------------
    # VALIDATE ROOM STATUS
    # --------------------------------------------------

    if room["status"] not in ("playing", "completed"):

        st.warning(
            f"This room has an unexpected status: {room['status']}"
        )
        return

    # --------------------------------------------------
    # LOAD MATCH
    # --------------------------------------------------

    try:
        match = get_match_state(
            room_code,
            player_token,
        )

    except Exception as error:
        st.error(
            f"Could not load match: {error}"
        )
        return

    match_room = match["room"]
    match_players = match["players"]

    current_player_id = match["current_player"]["id"]

    candidates = match["candidate_characters"]
    pending = match["pending_question"]

    your_turn = match["your_turn"]
    turn_number = match["turn_number"]

    my_secret = match.get("my_secret_character")

    difficulty = match.get(
        "difficulty",
        difficulty,
    )

    round_number = match.get(
        "round_number",
        1,
    )

    my_lives = match.get("my_guess_lives", 3)
    opponent_lives = match.get("opponent_guess_lives", 3)

    selected_guess_key = (
        f"online_selected_guess_{round_number}"
    )

    guess_feedback_key = (
        f"online_guess_feedback_{round_number}"
    )

    # --------------------------------------------------
    # MATCH HEADER
    # --------------------------------------------------

    if match_room["status"] == "completed":
        st.subheader("🏁 Match Completed")
    else:
        st.subheader("🎮 Match in Progress")

    header_col1, header_col2, header_col3 = st.columns(3)

    with header_col1:
        st.metric("Round", round_number)

    with header_col2:
        st.metric("Turn", turn_number)

    with header_col3:
        st.metric("Remaining Candidates", len(candidates))

    st.caption(
        f"Difficulty: **{difficulty_label(difficulty)}**"
    )

    names = [
        player["player_name"]
        for player in match_players
    ]

    if len(names) == 2:
        st.write(
            f"**{names[0]}** vs **{names[1]}**"
        )

    # --------------------------------------------------
    # GUESS LIVES DISPLAY
    # --------------------------------------------------

    st.divider()
    st.subheader("❤️ Guess Lives")

    lives_col1, lives_col2 = st.columns(2)

    with lives_col1:
        st.markdown(
            f"**{match['current_player']['player_name']} — You**"
        )
        render_guess_lives(my_lives)

    with lives_col2:

        opponent_name = (
            match["opponent"]["player_name"]
            if match.get("opponent")
            else "Opponent"
        )

        st.markdown(f"**{opponent_name}**")
        render_guess_lives(opponent_lives)

    st.divider()

    # --------------------------------------------------
    # PRIVATE SECRET CHARACTER
    # --------------------------------------------------

    if match_room["status"] != "completed":

        with st.expander("🔒 View Your Secret Character"):

            if my_secret:

                secret_col1, secret_col2 = st.columns([1, 2])

                with secret_col1:
                    render_character_preview(my_secret)

                with secret_col2:
                    render_character_details(my_secret)

                    st.success(
                        "Only you can see this character."
                    )

            else:
                st.warning(
                    "Your selected character could not be loaded."
                )

            secret_error = match.get(
                "secret_character_error"
            )

            if secret_error:
                st.code(secret_error)

    # --------------------------------------------------
    # COMPLETED MATCH / REMATCH
    # --------------------------------------------------

    if match_room["status"] == "completed":

        st.divider()

        winner_id = match_room.get("winner_player_id")

        if winner_id == current_player_id:

            st.success("🏆 YOU WIN!")

            st.markdown(
                "### Congratulations! You identified your opponent's character."
            )

        else:

            st.error("🏁 OPPONENT WINS!")

            st.markdown(
                "### Better luck next time! You can challenge them again."
            )

        winner_name = next(
            (
                player["player_name"]
                for player in match_players
                if player["id"] == winner_id
            ),
            "Unknown",
        )

        st.caption(
            f"Winner: **{winner_name}**"
        )

        st.divider()
        st.subheader("🔁 Rematch")

        st.write(
            "Want to play another round? Request a rematch "
            "and challenge the same opponent again."
        )

        if match.get("rematch_requested_by_me"):

            st.success(
                "✅ Your rematch request has been sent."
            )

            if match.get("opponent_rematch_requested"):

                st.info(
                    "Both players have agreed! "
                    "The room is being reset for the next round."
                )

            else:

                st.warning(
                    "Waiting for your opponent to accept the rematch..."
                )

            st.button(
                "⏳ Waiting for Opponent",
                disabled=True,
                use_container_width=True,
                key=f"rematch_waiting_{round_number}",
            )

        else:

            if match.get("opponent_rematch_requested"):

                st.success(
                    "🎉 Your opponent wants a rematch! "
                    "Accept by requesting one too."
                )

            else:

                st.info(
                    "Your opponent is waiting for the match to finish. "
                    "Request a rematch to play again."
                )

            if st.button(
                "🔁 Request Rematch",
                type="primary",
                use_container_width=True,
                key=f"request_rematch_{round_number}",
            ):

                try:
                    result = request_rematch(
                        room_code,
                        player_token,
                    )

                    if result.get("status") == "waiting":

                        st.success(
                            "Both players agreed! "
                            "Choose your secret character for the next round."
                        )

                    else:

                        st.success(
                            "Rematch requested! Waiting for your opponent."
                        )

                    st.rerun(scope="fragment")

                except Exception as error:
                    st.error(
                        f"Could not request rematch: {error}"
                    )

        st.divider()

        st.caption(
            f"Room Code: {room_code} · Round {round_number} completed"
        )

        return

    # --------------------------------------------------
    # QUESTION SECTION
    # --------------------------------------------------

    st.divider()

    if pending is not None:

        question_text = pending["question_text"]
        answerer_id = pending["answerer"]
        asker_id = pending["asked_by"]

        if answerer_id == current_player_id:

            st.subheader(
                "❓ Your Opponent Asked a Question"
            )

            st.info(
                f"**Question:** {question_text}"
            )

            answer_choice = st.radio(
                "Choose your answer:",
                ["Yes", "No"],
                horizontal=True,
                key=f"online_answer_{round_number}_{turn_number}",
            )

            if st.button(
                "Submit Answer",
                type="primary",
                use_container_width=True,
                key=f"online_submit_answer_{round_number}_{turn_number}",
            ):

                try:
                    answer_question(
                        room_code,
                        player_token,
                        answer_choice == "Yes",
                    )

                    st.success(
                        "Your answer was submitted."
                    )

                    st.rerun(scope="fragment")

                except Exception as error:
                    st.error(
                        f"Could not submit your answer: {error}"
                    )

        elif asker_id == current_player_id:

            st.subheader(
                "⏳ Waiting for Your Opponent"
            )

            st.info(
                f"You asked: **{question_text}**"
            )

            st.caption(
                "You can still make a guess while waiting."
            )

    elif your_turn:

        st.subheader(
            "Your Turn — Ask a Question"
        )

        used_ids = [
            action["question_id"]
            for action in match.get("actions", [])
            if action.get("player_id") == current_player_id
            and action.get("action_type") == "ask_question"
            and action.get("question_id") is not None
        ]

        available_questions = get_available_questions(
            used_question_ids=used_ids,
            difficulty=difficulty,
        )

        categories = [
            "All Categories"
        ] + get_question_categories()

        category = st.selectbox(
            "Question Category",
            categories,
            key=f"online_category_{round_number}",
        )

        if category == "All Categories":
            category_questions = available_questions
        else:
            category_questions = [
                question
                for question in available_questions
                if question.get("category") == category
            ]

        suggestions = get_suggested_questions(
            candidates,
            questions,
            used_ids,
            difficulty=difficulty,
            limit=3,
        )

        if suggestions:

            st.markdown(
                "#### 💡 Smart Question Suggestions"
            )

            st.caption(
                "These suggestions are based on your remaining candidates."
            )

            suggestion_columns = st.columns(
                len(suggestions)
            )

            for index, question in enumerate(suggestions):

                with suggestion_columns[index]:

                    st.caption(
                        question.get("category", "General")
                    )

                    if st.button(
                        question["question"],
                        key=(
                            f"online_suggestion_{question['id']}_"
                            f"{round_number}_{turn_number}"
                        ),
                        use_container_width=True,
                    ):

                        try:
                            ask_question(
                                room_code,
                                player_token,
                                question["id"],
                            )

                            st.rerun(scope="fragment")

                        except Exception as error:
                            st.error(
                                f"Could not ask question: {error}"
                            )

        st.divider()

        st.markdown(
            "#### Choose Any Available Question"
        )

        if category_questions:

            selected_question = st.selectbox(
                "Predefined Yes/No Questions",
                category_questions,
                format_func=lambda question: question["question"],
                key=f"online_question_{round_number}_{category}",
            )

            if st.button(
                "Ask Opponent",
                type="primary",
                use_container_width=True,
                key=f"online_ask_{round_number}_{turn_number}",
            ):

                try:
                    ask_question(
                        room_code,
                        player_token,
                        selected_question["id"],
                    )

                    st.success(
                        "Your question was sent."
                    )

                    st.rerun(scope="fragment")

                except Exception as error:
                    st.error(
                        f"Could not ask that question: {error}"
                    )

        else:
            st.info(
                "No unused questions remain in this category."
            )

    else:

        st.subheader(
            "⏳ Opponent's Turn"
        )

        st.info(
            "Your opponent is currently playing. "
            "You can still make a guess below."
        )

    # --------------------------------------------------
    # GUESS SECTION
    # --------------------------------------------------

    st.divider()
    st.subheader("🎯 Make Your Guess")

    st.caption(
        "You can guess at any time, including while a question is pending."
    )

    if guess_feedback_key in st.session_state:

        feedback = st.session_state[guess_feedback_key]

        if feedback["correct"]:
            st.success(feedback["message"])
        else:
            st.error(feedback["message"])

    if candidates:

        candidate_ids = {
            str(character["id"])
            for character in candidates
        }

        selected_guess_id = st.session_state.get(
            selected_guess_key
        )

        if (
            selected_guess_id is not None
            and str(selected_guess_id) not in candidate_ids
        ):

            st.session_state.pop(
                selected_guess_key,
                None,
            )

            selected_guess_id = None

        if selected_guess_id is not None:

            guessed_character = find_character(
                selected_guess_id
            )

            if guessed_character is not None:

                st.markdown(
                    "#### Selected Character"
                )

                preview_col, details_col = st.columns([1, 2])

                with preview_col:
                    render_character_preview(guessed_character)

                with details_col:
                    render_character_details(guessed_character)

                confirm_col, cancel_col = st.columns(2)

                with confirm_col:

                    if st.button(
                        "Confirm Final Guess",
                        type="primary",
                        use_container_width=True,
                        key=f"online_confirm_guess_{round_number}",
                    ):

                        try:
                            result = make_guess(
                                room_code,
                                player_token,
                                guessed_character["id"],
                            )

                            st.session_state[guess_feedback_key] = {
                                "correct": result["correct"],
                                "message": result.get(
                                    "message",
                                    "Guess submitted.",
                                ),
                            }

                            st.session_state.pop(
                                selected_guess_key,
                                None,
                            )

                            st.rerun(scope="fragment")

                        except Exception as error:
                            st.error(
                                f"Could not submit your guess: {error}"
                            )

                with cancel_col:

                    if st.button(
                        "Cancel Selection",
                        use_container_width=True,
                        key=f"online_cancel_guess_{round_number}",
                    ):

                        st.session_state.pop(
                            selected_guess_key,
                            None,
                        )

                        st.rerun(scope="fragment")

        else:

            st.info(
                "Choose a character from the board below to prepare your guess."
            )

        st.divider()

        st.subheader("Your Character Board")

        st.caption(
            "Only characters that are still possible are displayed."
        )

        render_character_board(
            candidates,
            round_number,
            selected_guess_key,
        )

    else:

        st.warning(
            "There are no remaining candidates."
        )

    # --------------------------------------------------
    # LATEST ACTIVITY
    # --------------------------------------------------

    if match.get("last_action"):

        with st.expander("Latest Game Activity"):
            st.write(match["last_action"])

    with st.expander("Player Information"):

        for player in match_players:

            st.write(
                f"**{player['player_name']}**"
                + (
                    " — Host"
                    if player.get("is_host")
                    else ""
                )
            )


# ==================================================
# RENDER ROOM
# ==================================================

render_room_content()
