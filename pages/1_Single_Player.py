
import base64
import html
import streamlit as st

from st_clickable_images import clickable_images

from game.character_manager import load_characters, get_character_image
from game.question_manager import (
    load_questions,
    get_available_questions,
    get_question_categories
)
from game.game_logic import (
    filter_characters,
    get_character_by_id,
    evaluate_question
)
from game.game_state import start_new_game, finish_game, add_history
from game.ai_opponent import (
    choose_best_question,
    get_suggested_questions,
    computer_guess
)


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Single Player | FACE OFF!",
    page_icon="🎭",
    layout="wide"
)

GAME_KEY = "faceoff_game"
SELECTED_GUESS_KEY = "faceoff_selected_guess"
BOARD_VERSION_KEY = "faceoff_board_click_version"

characters = load_characters()
questions = load_questions()


# ==================================================
# CHARACTER HELPERS
# ==================================================

def get_character_image_html(character):
    image_path = get_character_image(character)
    image_bytes = image_path.read_bytes()
    image_base64 = base64.b64encode(image_bytes).decode("utf-8")
    safe_name = html.escape(character["name"])

    return f"""
    <div style="
        border:1px solid rgba(128,128,128,0.25);
        border-radius:12px;
        padding:7px;
        background:var(--secondary-background-color);
        text-align:center;
    ">
        <img
            src="data:image/svg+xml;base64,{image_base64}"
            alt="{safe_name}"
            style="width:100%;display:block;border-radius:9px;"
        >
        <div style="
            color:var(--text-color);
            font-size:14px;
            font-weight:650;
            padding:7px 2px 2px;
            overflow-wrap:anywhere;
        ">{safe_name}</div>
    </div>
    """


def render_character_preview(character):
    if character:
        st.html(get_character_image_html(character))


def get_character_attributes(character):
    attributes = []

    if character.get("hair_color"):
        attributes.append(
            f"Hair colour: {character['hair_color']}"
        )

    if character.get("hair_length"):
        attributes.append(
            f"Hair length: {character['hair_length']}"
        )

    if character.get("hairstyle"):
        attributes.append(
            f"Hairstyle: {character['hairstyle']}"
        )

    traits = character.get("traits", [])

    if traits:
        readable_traits = [
            trait.replace("_", " ").title()
            for trait in traits
        ]

        attributes.append(
            "Features: " + ", ".join(readable_traits)
        )

    return attributes


def render_character_details(character):
    st.write(character.get("description", ""))

    for attribute in get_character_attributes(character):
        st.caption(attribute)


# ==================================================
# CLICKABLE CHARACTER BOARD
# ==================================================

def render_character_board(candidates):
    """
    Display a responsive clickable character board.

    The component returns the index of the clicked image.
    The selected character ID is stored in session state.
    """

    if not candidates:
        st.warning("No possible characters remain.")
        return

    image_paths = []
    character_names = []

    for character in candidates:

        image_path = get_character_image(character)
        image_bytes = image_path.read_bytes()

        image_base64 = base64.b64encode(
            image_bytes
        ).decode("utf-8")

        safe_name = html.escape(character["name"])

        # Create a wrapper SVG with the character name below
        # the original portrait.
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

    # Keep the component key stable during normal reruns.
    # Change it only after a click to clear the old click result.
    board_version = st.session_state.get(
        BOARD_VERSION_KEY,
        0
    )

    candidate_signature = "_".join(
        str(character["id"])
        for character in candidates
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
            f"faceoff_clickable_board_"
            f"{candidate_signature}_{board_version}"
        )
    )

    # The component returns -1 when no image has been clicked.
    if (
        isinstance(clicked_index, int)
        and 0 <= clicked_index < len(candidates)
    ):

        selected_character_id = candidates[clicked_index]["id"]

        st.session_state[SELECTED_GUESS_KEY] = (
            selected_character_id
        )

        # Change the component key so its previous click
        # is not repeated on the next Streamlit rerun.
        st.session_state[BOARD_VERSION_KEY] = (
            board_version + 1
        )

        st.rerun()


# ==================================================
# GAME SETUP
# ==================================================

def start_game(user_secret_id, difficulty):

    state = start_new_game(
        user_secret_id,
        characters
    )

    state["player_candidates"] = characters.copy()
    state["ai_candidates"] = characters.copy()

    state["player_questions_used"] = []
    state["ai_questions_used"] = []

    state["difficulty"] = difficulty
    state["round"] = 1
    state["phase"] = "player_question"
    state["current_ai_question"] = None

    st.session_state[GAME_KEY] = state

    st.session_state.pop(
        SELECTED_GUESS_KEY,
        None
    )

    st.session_state[BOARD_VERSION_KEY] = 0


def reset_game():

    st.session_state.pop(
        GAME_KEY,
        None
    )

    st.session_state.pop(
        SELECTED_GUESS_KEY,
        None
    )

    st.session_state[BOARD_VERSION_KEY] = 0


def end_game(state, winner, message):

    finish_game(
        state,
        winner,
        message
    )

    st.session_state.pop(
        SELECTED_GUESS_KEY,
        None
    )


# ==================================================
# COMPUTER TURN
# ==================================================

def computer_turn(state):

    if state["game_over"]:
        return

    if not state["ai_candidates"]:

        end_game(
            state,
            "Player",
            "The computer eliminated every candidate. You win!"
        )

        return

    if len(state["ai_candidates"]) == 1:

        guessed_character = state["ai_candidates"][0]

        if guessed_character["id"] == state["user_secret_id"]:

            end_game(
                state,
                "Computer",
                f"The computer correctly identified "
                f"{guessed_character['name']}!"
            )

        else:

            end_game(
                state,
                "Player",
                "The computer's final candidate was incorrect. You win!"
            )

        return

    selected_question = choose_best_question(
        state["ai_candidates"],
        questions,
        state["ai_questions_used"],
        difficulty=state["difficulty"]
    )

    if selected_question is None:

        guessed_character = computer_guess(
            state["ai_candidates"]
        )

        if guessed_character is None:

            end_game(
                state,
                "Player",
                "The computer could not make a guess. You win!"
            )

            return

        if guessed_character["id"] == state["user_secret_id"]:

            end_game(
                state,
                "Computer",
                f"The computer guessed correctly: "
                f"{guessed_character['name']}!"
            )

        else:

            end_game(
                state,
                "Player",
                f"The computer guessed {guessed_character['name']}, "
                "which was incorrect. You win!"
            )

        return

    state["current_ai_question"] = selected_question

    state["ai_questions_used"].append(
        selected_question["id"]
    )

    state["phase"] = "ai_answer"

    add_history(
        state,
        f"Computer asks: {selected_question['question']}"
    )


# ==================================================
# PLAYER ASKS COMPUTER
# ==================================================

def ask_computer_question(question_id):

    state = st.session_state[GAME_KEY]

    selected_question = next(
        (
            question for question in questions
            if question["id"] == question_id
        ),
        None
    )

    if selected_question is None:
        st.error("Question not found.")
        return

    if question_id in state["player_questions_used"]:
        st.warning("You have already asked this question.")
        return

    computer_character = get_character_by_id(
        characters,
        state["computer_secret_id"]
    )

    if computer_character is None:

        end_game(
            state,
            "Player",
            "The computer's secret character could not be loaded."
        )

        return

    answer = evaluate_question(
        computer_character,
        selected_question
    )

    state["player_candidates"] = filter_characters(
        state["player_candidates"],
        selected_question,
        answer
    )

    state["player_questions_used"].append(question_id)

    answer_text = "Yes" if answer else "No"

    add_history(
        state,
        f"You asked: {selected_question['question']} — "
        f"Computer answered: {answer_text}"
    )

    # Clear the selected guess if that character was eliminated.
    selected_id = st.session_state.get(
        SELECTED_GUESS_KEY
    )

    if selected_id is not None:

        remaining_ids = {
            character["id"]
            for character in state["player_candidates"]
        }

        if selected_id not in remaining_ids:

            st.session_state.pop(
                SELECTED_GUESS_KEY,
                None
            )

    computer_turn(state)


# ==================================================
# PLAYER ANSWERS COMPUTER
# ==================================================

def submit_computer_answer(answer):

    state = st.session_state[GAME_KEY]

    selected_question = state.get(
        "current_ai_question"
    )

    if selected_question is None:
        return

    player_secret = get_character_by_id(
        characters,
        state["user_secret_id"]
    )

    if player_secret is None:

        end_game(
            state,
            "Computer",
            "Your secret character could not be loaded."
        )

        return

    actual_answer = evaluate_question(
        player_secret,
        selected_question
    )

    if actual_answer != answer:

        st.error(
            "The selected answer does not match your secret character."
        )

        return

    state["ai_candidates"] = filter_characters(
        state["ai_candidates"],
        selected_question,
        answer
    )

    answer_text = "Yes" if answer else "No"

    add_history(
        state,
        f"You answered the computer's question: {answer_text}"
    )

    state["current_ai_question"] = None

    if not state["ai_candidates"]:

        end_game(
            state,
            "Player",
            "The computer eliminated every candidate. You win!"
        )

        return

    if len(state["ai_candidates"]) == 1:

        guessed_character = state["ai_candidates"][0]

        if guessed_character["id"] == state["user_secret_id"]:

            end_game(
                state,
                "Computer",
                f"The computer identified your character: "
                f"{guessed_character['name']}!"
            )

            return

    state["round"] += 1
    state["phase"] = "player_question"


# ==================================================
# PLAYER GUESS
# ==================================================

def make_player_guess(character_id):

    state = st.session_state[GAME_KEY]

    guessed_character = get_character_by_id(
        characters,
        character_id
    )

    if guessed_character is None:
        return

    remaining_ids = {
        character["id"]
        for character in state["player_candidates"]
    }

    if character_id not in remaining_ids:

        st.warning(
            "That character is no longer a possible candidate."
        )

        st.session_state.pop(
            SELECTED_GUESS_KEY,
            None
        )

        return

    if character_id == state["computer_secret_id"]:

        end_game(
            state,
            "Player",
            f"Correct! You identified {guessed_character['name']}!"
        )

    else:

        end_game(
            state,
            "Computer",
            f"Your guess, {guessed_character['name']}, was incorrect. "
            "The computer wins!"
        )


# ==================================================
# PAGE HEADER
# ==================================================

st.title("🎭 FACE OFF! — Single Player")

st.write(
    "Find the computer's secret character before it finds yours."
)

st.divider()


# ==================================================
# NEW GAME SCREEN
# ==================================================

if GAME_KEY not in st.session_state:

    st.subheader("Start a New Game")

    difficulty = st.selectbox(
        "Choose Difficulty",
        ["easy", "medium", "hard"],
        format_func=lambda value: value.capitalize(),
        index=1,
        help=(
            "Easy uses basic questions. Medium adds more attributes. "
            "Hard includes all available questions."
        ),
        key="single_player_difficulty"
    )

    st.divider()

    st.subheader("Choose Your Secret Character")

    st.write(
        "Choose the character the computer must identify. "
        "Keep your choice secret!"
    )

    selected_character_name = st.selectbox(
        "Select your character",
        [character["name"] for character in characters],
        key="single_player_secret"
    )

    selected_character = next(
        character for character in characters
        if character["name"] == selected_character_name
    )

    preview_col, details_col = st.columns([1, 2])

    with preview_col:
        render_character_preview(selected_character)

    with details_col:

        st.markdown("### Your secret character")

        render_character_details(
            selected_character
        )

        st.info(
            "Remember: do not reveal your character to the computer."
        )

        if st.button(
            "Start New Game",
            type="primary",
            use_container_width=True
        ):

            start_game(
                selected_character["id"],
                difficulty
            )

            st.rerun()

    st.stop()


# ==================================================
# ACTIVE GAME
# ==================================================

state = st.session_state[GAME_KEY]

player_secret = get_character_by_id(
    characters,
    state["user_secret_id"]
)

computer_secret = get_character_by_id(
    characters,
    state["computer_secret_id"]
)


# ==================================================
# GAME OVER
# ==================================================

if state["game_over"]:

    st.subheader("🏁 Game Over")

    if state["winner"] == "Player":
        st.success("You won the game!")

    else:
        st.error("The computer won this game.")

    st.write(
        state["history"][-1] if state["history"] else ""
    )

    result_col1, result_col2 = st.columns(2)

    with result_col1:

        st.markdown("### Your secret character")

        render_character_preview(
            player_secret
        )

        if player_secret:
            render_character_details(player_secret)

    with result_col2:

        st.markdown("### Computer's secret character")

        render_character_preview(
            computer_secret
        )

        if computer_secret:
            render_character_details(computer_secret)

    if st.button(
        "Play Again",
        type="primary",
        use_container_width=True
    ):

        reset_game()
        st.rerun()

    with st.expander("Game History"):

        for entry in state["history"]:
            st.write("•", entry)

    st.stop()


# ==================================================
# GAME STATUS
# ==================================================

status_col1, status_col2, status_col3 = st.columns(3)

with status_col1:
    st.metric("Round", state["round"])

with status_col2:
    st.metric(
        "Your remaining candidates",
        len(state["player_candidates"])
    )

with status_col3:
    st.metric(
        "Difficulty",
        state["difficulty"].capitalize()
    )

st.divider()


# ==================================================
# YOUR SECRET CHARACTER
# ==================================================

with st.expander("🔒 View Your Secret Character"):

    if player_secret:

        secret_col1, secret_col2 = st.columns([1, 2])

        with secret_col1:
            render_character_preview(player_secret)

        with secret_col2:

            st.markdown(
                f"### {player_secret['name']}"
            )

            render_character_details(
                player_secret
            )

            st.success(
                "Your secret character is visible only on your screen."
            )

    else:
        st.warning("Your secret character could not be loaded.")


st.divider()


# ==================================================
# PLAYER ACTIONS
# ==================================================

if state["phase"] == "player_question":

    st.subheader("Your Turn — Ask a Question")

    available_questions = get_available_questions(
        used_question_ids=state["player_questions_used"],
        difficulty=state["difficulty"]
    )

    if available_questions:

        categories = [
            "All Categories"
        ] + get_question_categories()

        selected_category = st.selectbox(
            "Question Category",
            categories,
            key="single_player_question_category"
        )

        if selected_category == "All Categories":

            category_questions = available_questions

        else:

            category_questions = [
                question
                for question in available_questions
                if question.get("category") == selected_category
            ]

        # SMART SUGGESTIONS

        suggestions = get_suggested_questions(
            state["player_candidates"],
            questions,
            state["player_questions_used"],
            difficulty=state["difficulty"],
            limit=3
        )

        if suggestions:

            st.markdown(
                "#### 💡 Smart Question Suggestions"
            )

            st.caption(
                "These questions are selected to help narrow down "
                "your remaining candidates."
            )

            suggestion_columns = st.columns(
                len(suggestions)
            )

            for index, question in enumerate(suggestions):

                with suggestion_columns[index]:

                    st.caption(
                        f"Suggestion {index + 1} · "
                        f"{question.get('category', 'General')}"
                    )

                    if st.button(
                        question["question"],
                        key=(
                            f"smart_question_{question['id']}_"
                            f"{state['round']}"
                        ),
                        use_container_width=True
                    ):

                        ask_computer_question(
                            question["id"]
                        )

                        st.rerun()

        st.divider()

        # MANUAL QUESTION SELECTION

        st.markdown(
            "#### Choose Any Available Question"
        )

        if category_questions:

            selected_question = st.selectbox(
                "Predefined Yes/No Questions",
                category_questions,
                format_func=lambda question: question["question"],
                key="player_question_select"
            )

            if st.button(
                "Ask Computer",
                type="primary",
                use_container_width=True
            ):

                ask_computer_question(
                    selected_question["id"]
                )

                st.rerun()

        else:

            st.info(
                "No unused questions are available in this category."
            )

    else:

        st.warning(
            "You have used all available questions for this difficulty."
        )


elif state["phase"] == "ai_answer":

    selected_question = state["current_ai_question"]

    st.subheader("🤖 Computer's Turn")

    st.info(
        f"**Computer asks:** {selected_question['question']}"
    )

    answer_choice = st.radio(
        "Choose your answer:",
        ["Yes", "No"],
        horizontal=True,
        key="computer_question_answer"
    )

    if st.button(
        "Submit Answer",
        type="primary",
        use_container_width=True
    ):

        submit_computer_answer(
            answer_choice == "Yes"
        )

        st.rerun()


st.divider()


# ==================================================
# SINGLE CLICKABLE CHARACTER BOARD
# ==================================================

st.subheader("🎭 Your Character Board")

st.caption(
    f"{len(state['player_candidates'])} possible characters remaining. "
    "Click a portrait to select it as your guess."
)

render_character_board(
    state["player_candidates"]
)


# ==================================================
# GUESS CONFIRMATION
# ==================================================

selected_guess_id = st.session_state.get(
    SELECTED_GUESS_KEY
)

remaining_ids = {
    character["id"]
    for character in state["player_candidates"]
}

if selected_guess_id not in remaining_ids:

    st.session_state.pop(
        SELECTED_GUESS_KEY,
        None
    )

    selected_guess_id = None


if selected_guess_id is not None:

    selected_character = get_character_by_id(
        characters,
        selected_guess_id
    )

    if selected_character:

        st.divider()

        st.subheader("🎯 Confirm Your Guess")

        confirm_col1, confirm_col2 = st.columns([1, 2])

        with confirm_col1:

            render_character_preview(
                selected_character
            )

        with confirm_col2:

            st.markdown(
                f"### {selected_character['name']}"
            )

            render_character_details(
                selected_character
            )

            st.warning(
                "Are you sure? An incorrect guess means the computer wins."
            )

            confirm_col, cancel_col = st.columns(2)

            with confirm_col:

                if st.button(
                    "Confirm Guess",
                    type="primary",
                    use_container_width=True
                ):

                    make_player_guess(
                        selected_guess_id
                    )

                    st.rerun()

            with cancel_col:

                if st.button(
                    "Cancel",
                    use_container_width=True
                ):

                    st.session_state.pop(
                        SELECTED_GUESS_KEY,
                        None
                    )

                    st.rerun()


# ==================================================
# GAME HISTORY
# ==================================================

st.divider()

with st.expander("📜 Game History"):

    if state["history"]:

        for entry in state["history"]:
            st.write("•", entry)

    else:

        st.write("No actions yet.")


# ==================================================
# RESTART
# ==================================================

if st.button("Restart Game"):

    reset_game()
    st.rerun()
