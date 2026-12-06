
import base64
import html
import streamlit as st

from game.character_manager import load_characters, get_character_image
from game.question_manager import load_questions

from services.room_manager import (
    create_room,
    join_room,
    get_player_room
)

from services.multiplayer import (
    set_player_ready,
    get_match_state,
    ask_question,
    answer_question,
    make_guess,
    leave_room,
    request_rematch
)


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Online Multiplayer | FACE OFF!",
    page_icon="🎭",
    layout="wide"
)

SESSION_KEY = "faceoff_online_session"

characters = load_characters()
questions = load_questions()


# --------------------------------------------------
# CHARACTER IMAGE HELPERS
# --------------------------------------------------

def get_character_image_html(character, eliminated=False):

    image_path = get_character_image(character)
    image_bytes = image_path.read_bytes()
    image_base64 = base64.b64encode(image_bytes).decode("utf-8")

    safe_name = html.escape(character["name"])

    cross_html = ""

    if eliminated:
        cross_html = """
        <div style="
            position: absolute;
            inset: 0;
            display: flex;
            align-items: center;
            justify-content: center;
            background: rgba(0, 0, 0, 0.22);
            border-radius: 10px;
            pointer-events: none;
        ">
            <span style="
                color: #ff3030;
                font-size: 90px;
                line-height: 1;
                font-weight: 900;
                text-shadow: 0 2px 8px rgba(0, 0, 0, 0.7);
            ">✕</span>
        </div>
        """

    return f"""
    <div style="
        position: relative;
        overflow: hidden;
        border: 1px solid rgba(128, 128, 128, 0.35);
        border-radius: 14px;
        padding: 9px;
        margin-bottom: 10px;
        background: var(--secondary-background-color);
        text-align: center;
    ">
        <div style="position: relative;">
            <img
                src="data:image/svg+xml;base64,{image_base64}"
                alt="{safe_name}"
                style="
                    width: 100%;
                    display: block;
                    border-radius: 10px;
                "
            >
            {cross_html}
        </div>

        <div style="
            color: var(--text-color);
            font-size: 15px;
            font-weight: 650;
            padding: 9px 2px 3px 2px;
            overflow-wrap: anywhere;
        ">{safe_name}</div>
    </div>
    """


def render_character_preview(character):

    if character:
        st.html(get_character_image_html(character))


def render_character_board(all_characters, candidates):

    candidate_ids = {
        character["id"] for character in candidates
    }

    columns = st.columns(5)

    for index, character in enumerate(all_characters):

        eliminated = character["id"] not in candidate_ids

        with columns[index % 5]:
            st.html(
                get_character_image_html(character, eliminated)
            )


# --------------------------------------------------
# SESSION HELPERS
# --------------------------------------------------

def save_room_session(room_details):

    st.session_state[SESSION_KEY] = {
        "room_code": room_details["room_code"],
        "token": room_details["token"],
        "player_id": room_details["player_id"],
        "player_name": room_details["player_name"],
        "is_host": room_details["is_host"]
    }


def clear_room_session():

    if SESSION_KEY in st.session_state:
        del st.session_state[SESSION_KEY]


def show_player_list(players):

    for player in players:

        ready_text = (
            "Ready" if player.get("is_ready") else "Not ready"
        )

        host_text = " — Host" if player.get("is_host") else ""

        st.write(
            f"**{player['player_name']}**{host_text} — {ready_text}"
        )


# --------------------------------------------------
# PAGE HEADER
# --------------------------------------------------

st.title("🌐 FACE OFF! — Online Multiplayer")

st.write(
    "Create a room or join a friend's room to play on separate devices."
)

st.divider()


# --------------------------------------------------
# CREATE / JOIN ROOM
# --------------------------------------------------

if SESSION_KEY not in st.session_state:

    create_tab, join_tab = st.tabs(
        ["Create a Room", "Join a Room"]
    )

    with create_tab:

        st.subheader("Create a New Room")

        with st.form("create_room_form"):

            host_name = st.text_input(
                "Your Name",
                max_chars=40,
                placeholder="Enter your name"
            )

            create_submitted = st.form_submit_button(
                "Create Room",
                type="primary",
                use_container_width=True
            )

        if create_submitted:

            if not host_name.strip():
                st.error("Please enter your name.")

            else:
                try:
                    room_details = create_room(host_name.strip())
                    save_room_session(room_details)
                    st.rerun()

                except Exception as error:
                    st.error(f"Could not create room: {error}")

    with join_tab:

        st.subheader("Join an Existing Room")

        with st.form("join_room_form"):

            guest_name = st.text_input(
                "Your Name",
                max_chars=40,
                placeholder="Enter your name"
            )

            room_code_input = st.text_input(
                "Room Code",
                max_chars=6,
                placeholder="Enter the 6-character room code"
            )

            join_submitted = st.form_submit_button(
                "Join Room",
                type="primary",
                use_container_width=True
            )

        if join_submitted:

            if not guest_name.strip():
                st.error("Please enter your name.")

            elif not room_code_input.strip():
                st.error("Please enter the room code.")

            else:
                try:
                    room_details = join_room(
                        room_code_input.strip(),
                        guest_name.strip()
                    )

                    save_room_session(room_details)
                    st.rerun()

                except Exception as error:
                    st.error(f"Could not join room: {error}")

    st.stop()


# --------------------------------------------------
# ROOM DETAILS
# --------------------------------------------------

session = st.session_state[SESSION_KEY]

room_code = session["room_code"]

st.subheader("Your Online Room")

room_col1, room_col2 = st.columns([2, 1])

with room_col1:
    st.markdown("**Room Code**")
    st.code(room_code)

with room_col2:
    st.markdown("**Your Name**")
    st.write(session["player_name"])


# --------------------------------------------------
# REFRESH AND LEAVE BUTTONS
# --------------------------------------------------

refresh_col, leave_col = st.columns(2)

with refresh_col:

    if st.button("🔄 Refresh Now", use_container_width=True):
        st.rerun()

with leave_col:

    if st.button("Leave This Room", use_container_width=True):

        try:
            leave_room(
                room_code,
                st.session_state[SESSION_KEY]["token"]
            )

            clear_room_session()
            st.rerun()

        except Exception as error:
            st.error(f"Could not leave the room: {error}")


# --------------------------------------------------
# AUTOMATIC REFRESH
# --------------------------------------------------

auto_refresh = st.toggle(
    "Automatically refresh room and game",
    value=True,
    key="online_auto_refresh"
)

if auto_refresh:
    st.caption(
        "Game updates automatically approximately every 3 seconds."
    )
else:
    st.caption("Automatic updates are paused.")


# --------------------------------------------------
# ROOM AND GAME DISPLAY
# --------------------------------------------------

@st.fragment(run_every="3s" if auto_refresh else None)
def render_room_content():

    player_token = st.session_state[SESSION_KEY]["token"]

    # ----------------------------------------------
    # GET ROOM INFORMATION
    # ----------------------------------------------

    try:
        room_data = get_player_room(
            room_code,
            player_token
        )

    except Exception as error:
        st.error(f"Could not load room information: {error}")
        return

    if room_data is None:
        st.error("Room not found or access token is invalid.")
        return

    room = room_data["room"]
    current_player = room_data["current_player"]
    players = room_data["players"]
    round_number = room_data.get("round_number", 1)

    # ----------------------------------------------
    # ROOM CLOSED BY A PLAYER
    # ----------------------------------------------

    if room["status"] == "abandoned":

        st.divider()
        st.subheader("🚪 Match Ended")

        st.warning(
            "One of the players left the room. "
            "This match has been ended."
        )

        show_player_list(players)

        st.info(
            "You can leave this room using the button above."
        )

        return

    # ----------------------------------------------
    # WAITING ROOM
    # ----------------------------------------------

    if room["status"] == "waiting":

        st.subheader("⏳ Waiting Room")

        if round_number > 1:
            st.info(f"🔁 Rematch — Round {round_number}")

        st.write("Players in this room:")
        show_player_list(players)

        st.divider()

        if len(players) < 2:
            st.info(
                "Waiting for the second player. Share your room code."
            )

        if not current_player.get("is_ready", False):

            st.subheader("Choose Your Secret Character")

            st.write(
                "Select the character your opponent must identify."
            )

            selected_character_name = st.selectbox(
                "Select your character",
                [character["name"] for character in characters],
                key=f"online_secret_character_round_{round_number}"
            )

            selected_character = next(
                character for character in characters
                if character["name"] == selected_character_name
            )

            preview_col, description_col = st.columns([1, 2])

            with preview_col:
                render_character_preview(selected_character)

            with description_col:
                st.markdown("### Your secret character")
                st.write(selected_character["description"])
                st.warning(
                    "Your opponent cannot see your selection."
                )

            if st.button(
                "I'm Ready",
                type="primary",
                use_container_width=True,
                key=f"online_ready_round_{round_number}"
            ):

                try:
                    set_player_ready(
                        room_code,
                        player_token,
                        selected_character["id"]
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

    # ----------------------------------------------
    # CHECK ROOM STATUS
    # ----------------------------------------------

    if room["status"] not in ("playing", "completed"):

        st.warning(
            f"This room has an unexpected status: {room['status']}"
        )
        return

    # ----------------------------------------------
    # LOAD MATCH
    # ----------------------------------------------

    try:
        match = get_match_state(
            room_code,
            player_token
        )

    except Exception as error:
        st.error(f"Could not load match: {error}")
        return

    match_room = match["room"]
    match_players = match["players"]
    match_current_player = match["current_player"]

    current_player_id = match_current_player["id"]

    candidate_characters = match["candidate_characters"]
    pending_question = match["pending_question"]

    your_turn = match["your_turn"]
    turn_number = match["turn_number"]

    my_secret_character = match.get("my_secret_character")

    # ----------------------------------------------
    # MATCH HEADER
    # ----------------------------------------------

    if match_room["status"] == "completed":
        st.subheader("🏁 Match Completed")
    else:
        st.subheader("🎮 Match in Progress")

    st.caption(f"Round {match.get('round_number', 1)}")

    player_names = [
        player["player_name"] for player in match_players
    ]

    if len(player_names) == 2:
        st.write(
            f"**{player_names[0]}** vs **{player_names[1]}**"
        )

    status_col1, status_col2 = st.columns(2)

    with status_col1:
        st.metric("Turn", turn_number)

    with status_col2:
        st.metric(
            "Your remaining candidates",
            len(candidate_characters)
        )

    st.divider()

    # ----------------------------------------------
    # PRIVATE SECRET CHARACTER
    # ----------------------------------------------

    st.subheader("🔒 Your Secret Character")

    if my_secret_character:

        secret_col1, secret_col2 = st.columns([1, 2])

        with secret_col1:
            render_character_preview(my_secret_character)

        with secret_col2:

            st.markdown(
                f"### {my_secret_character['name']}"
            )

            st.write(
                "This is the character your opponent must identify."
            )

            st.success(
                "Only you can see this character."
            )

    else:

        st.warning(
            "Your selected character could not be loaded."
        )

        secret_error = match.get("secret_character_error")

        if secret_error:
            with st.expander("Character loading details"):
                st.code(secret_error)

    # ----------------------------------------------
    # MATCH COMPLETED AND REMATCH
    # ----------------------------------------------

    if match_room["status"] == "completed":

        st.divider()

        winner_id = match_room.get("winner_player_id")

        if winner_id == current_player_id:
            st.success("Congratulations! You won the match!")
        else:
            st.error("Your opponent won this match.")

        winner_name = next(
            (
                player["player_name"]
                for player in match_players
                if player["id"] == winner_id
            ),
            "Unknown"
        )

        st.write(f"**Winner:** {winner_name}")

        st.subheader("Your Final Character Board")

        render_character_board(
            characters,
            candidate_characters
        )

        # Rematch controls

        st.divider()
        st.subheader("🔁 Play Again")

        if match.get("rematch_requested_by_me"):

            st.success(
                "You have requested a rematch."
            )

            st.info(
                "Waiting for your opponent to agree. "
                "This page checks automatically."
            )

            if match.get("opponent_rematch_requested"):
                st.success(
                    "Both players have requested a rematch. "
                    "The room is being reset."
                )

        else:

            if match.get("opponent_rematch_requested"):
                st.success(
                    "Your opponent wants a rematch!"
                )

            st.write(
                "Request a rematch to play another round "
                "with the same opponent."
            )

            if st.button(
                "🔁 Request Rematch",
                type="primary",
                use_container_width=True,
                key=f"request_rematch_round_{match.get('round_number', 1)}"
            ):

                try:
                    result = request_rematch(
                        room_code,
                        player_token
                    )

                    if result.get("status") == "waiting":
                        st.success(
                            "Both players agreed! "
                            "Choose your secret character again."
                        )

                    else:
                        st.success(
                            "Rematch requested! "
                            "Waiting for your opponent."
                        )

                    st.rerun(scope="fragment")

                except Exception as error:
                    st.error(
                        f"Could not request rematch: {error}"
                    )

        return

    # ----------------------------------------------
    # QUESTION SECTION
    # ----------------------------------------------

    st.divider()

    if pending_question is not None:

        question_text = pending_question["question_text"]
        answerer_id = pending_question["answerer"]
        asker_id = pending_question["asked_by"]

        if answerer_id == current_player_id:

            st.subheader("❓ Your Opponent Asked a Question")

            st.info(f"**Question:** {question_text}")

            answer_choice = st.radio(
                "Choose your answer:",
                ["Yes", "No"],
                horizontal=True,
                key="online_question_answer"
            )

            if st.button(
                "Submit Answer",
                type="primary",
                use_container_width=True
            ):

                try:
                    answer_question(
                        room_code,
                        player_token,
                        answer_choice == "Yes"
                    )

                    st.success("Your answer was submitted.")
                    st.rerun(scope="fragment")

                except Exception as error:
                    st.error(
                        f"Could not submit answer: {error}"
                    )

        elif asker_id == current_player_id:

            st.subheader("⏳ Waiting for Your Opponent")

            st.info(f"You asked: **{question_text}**")

            st.caption(
                "You can still make a guess while waiting."
            )

        else:

            st.info("A question is waiting for an answer.")

    elif your_turn:

        st.subheader("Your Turn")

        selected_question = st.selectbox(
            "Choose a Yes/No question",
            questions,
            format_func=lambda question: question["question"],
            key=f"online_question_select_round_{match.get('round_number', 1)}"
        )

        if st.button(
            "Ask Opponent",
            type="primary",
            use_container_width=True
        ):

            try:
                ask_question(
                    room_code,
                    player_token,
                    selected_question["id"]
                )

                st.success("Your question was sent.")
                st.rerun(scope="fragment")

            except Exception as error:
                st.error(
                    f"Could not ask that question: {error}"
                )

    else:

        st.subheader("⏳ Opponent's Turn")

        st.info(
            "Your opponent is currently playing. "
            "You can still make a guess below."
        )

    # ----------------------------------------------
    # GUESS SECTION
    # ----------------------------------------------

    st.divider()

    st.subheader("🎯 Make Your Guess")

    st.caption(
        "Guess at any time, even while a question is pending."
    )

    if candidate_characters:

        candidate_names = [
            character["name"]
            for character in candidate_characters
        ]

        guessed_name = st.selectbox(
            "Who is your opponent's secret character?",
            candidate_names,
            key=f"online_guess_select_round_{match.get('round_number', 1)}"
        )

        guessed_character = next(
            character for character in candidate_characters
            if character["name"] == guessed_name
        )

        if st.button(
            "Submit Final Guess",
            type="primary",
            use_container_width=True
        ):

            try:
                result = make_guess(
                    room_code,
                    player_token,
                    guessed_character["id"]
                )

                if result["correct"]:
                    st.success("🎉 Correct guess! You won!")

                else:
                    st.error(
                        "Incorrect guess! That character has been eliminated."
                    )

                st.rerun(scope="fragment")

            except Exception as error:
                st.error(
                    f"Could not submit your guess: {error}"
                )

    else:

        st.warning("There are no remaining candidates.")

    # ----------------------------------------------
    # CHARACTER BOARD
    # ----------------------------------------------

    st.divider()

    st.subheader("Your Character Board")

    st.caption(
        "Red crosses show eliminated characters."
    )

    render_character_board(
        characters,
        candidate_characters
    )

    # ----------------------------------------------
    # LATEST ACTIVITY
    # ----------------------------------------------

    if match.get("last_action"):

        st.divider()

        with st.expander("Latest Game Activity"):
            st.write(match["last_action"])

    # ----------------------------------------------
    # PLAYER INFORMATION
    # ----------------------------------------------

    with st.expander("Player Information"):

        for player in match_players:

            st.write(
                f"**{player['player_name']}**"
                + (" — Host" if player.get("is_host") else "")
            )


# --------------------------------------------------
# RENDER PAGE
# --------------------------------------------------

render_room_content()
