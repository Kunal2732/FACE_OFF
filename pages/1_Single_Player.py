
import base64
import html
import streamlit as st

from game.character_manager import load_characters, get_character_image
from game.question_manager import load_questions
from game.game_logic import filter_characters, get_character_by_id
from game.game_state import start_new_game, finish_game, add_history
from game.ai_opponent import choose_best_question, computer_guess


st.set_page_config(
    page_title="Single Player | FACE OFF!",
    page_icon="🎭",
    layout="wide"
)

GAME_KEY = "faceoff_game"

characters = load_characters()
questions = load_questions()


# --------------------------------------------------
# CHARACTER IMAGE HELPERS
# --------------------------------------------------

def get_character_image_html(character, eliminated=False):
    """Build a portrait card using the character's actual image filename."""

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


def render_character_preview(character):
    if character is not None:
        st.html(get_character_image_html(character))


# --------------------------------------------------
# GAME FUNCTIONS
# --------------------------------------------------

def end_game(state, winner, message):
    finish_game(state, winner, message)


def start_game(user_secret_id):
    state = start_new_game(user_secret_id, characters)

    state["player_candidates"] = characters.copy()
    state["ai_candidates"] = characters.copy()
    state["player_questions_used"] = []
    state["ai_questions_used"] = []
    state["round"] = 1
    state["phase"] = "player_question"
    state["current_ai_question"] = None

    st.session_state[GAME_KEY] = state


def computer_turn(state):
    """The computer chooses a question about the player's secret."""

    if state["game_over"]:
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
        return

    selected_question = choose_best_question(
        state["ai_candidates"],
        questions,
        state["ai_questions_used"]
    )

    if selected_question is None:
        guessed_character = computer_guess(state["ai_candidates"])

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
                f"which was incorrect. You win!"
            )
        return

    state["current_ai_question"] = selected_question
    state["ai_questions_used"].append(selected_question["id"])
    state["phase"] = "ai_answer"

    add_history(
        state,
        f"Computer asks: {selected_question['question']}"
    )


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

    answer = (
        selected_question["trait"]
        in computer_character.get("traits", [])
    )

    state["player_candidates"] = filter_characters(
        state["player_candidates"],
        selected_question["trait"],
        answer
    )

    state["player_questions_used"].append(question_id)

    answer_text = "Yes" if answer else "No"

    add_history(
        state,
        f"You asked: {selected_question['question']} — "
        f"Computer answered: {answer_text}"
    )

    computer_turn(state)


def submit_computer_answer(answer):
    state = st.session_state[GAME_KEY]

    selected_question = state.get("current_ai_question")

    if selected_question is None:
        return

    # This updates the computer's hidden candidate board only.
    state["ai_candidates"] = filter_characters(
        state["ai_candidates"],
        selected_question["trait"],
        answer
    )

    answer_text = "Yes" if answer else "No"

    add_history(
        state,
        f"You answered the computer's question: {answer_text}"
    )

    state["current_ai_question"] = None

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

    if not state["ai_candidates"]:
        end_game(
            state,
            "Player",
            "The computer eliminated every candidate. You win!"
        )
        return

    state["round"] += 1
    state["phase"] = "player_question"


def make_player_guess(character_id):
    state = st.session_state[GAME_KEY]

    guessed_character = get_character_by_id(
        characters,
        character_id
    )

    if guessed_character is None:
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
            f"The computer wins!"
        )


def reset_game():
    if GAME_KEY in st.session_state:
        del st.session_state[GAME_KEY]


# --------------------------------------------------
# PAGE HEADER
# --------------------------------------------------

st.title("🎭 FACE OFF! — Single Player")
st.write("Find the computer's secret character before it finds yours.")
st.divider()


# --------------------------------------------------
# NEW GAME SCREEN
# --------------------------------------------------

if GAME_KEY not in st.session_state:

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
        st.write(selected_character["description"])
        st.info("Remember: do not reveal your character to the computer.")

        if st.button(
            "Start New Game",
            type="primary",
            use_container_width=True
        ):
            start_game(selected_character["id"])
            st.rerun()

    st.stop()


# --------------------------------------------------
# ACTIVE GAME
# --------------------------------------------------

state = st.session_state[GAME_KEY]

player_secret = get_character_by_id(
    characters,
    state["user_secret_id"]
)

computer_secret = get_character_by_id(
    characters,
    state["computer_secret_id"]
)


# --------------------------------------------------
# GAME OVER
# --------------------------------------------------

if state["game_over"]:

    st.subheader("🏁 Game Over")

    if state["winner"] == "Player":
        st.success("You won the game!")
    else:
        st.error("The computer won this game.")

    st.write(state["history"][-1] if state["history"] else "")

    result_col1, result_col2 = st.columns(2)

    with result_col1:
        st.markdown("### Your secret character")
        render_character_preview(player_secret)

    with result_col2:
        st.markdown("### Computer's secret character")
        render_character_preview(computer_secret)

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


# --------------------------------------------------
# GAME STATUS
# --------------------------------------------------

status_col1, status_col2 = st.columns(2)

with status_col1:
    st.metric("Round", state["round"])

with status_col2:
    st.metric(
        "Your remaining candidates",
        len(state["player_candidates"])
    )

st.divider()


# --------------------------------------------------
# YOUR SECRET CHARACTER
# --------------------------------------------------

st.subheader("🔒 Your Secret Character")

if player_secret:

    secret_col1, secret_col2 = st.columns([1, 2])

    with secret_col1:
        render_character_preview(player_secret)

    with secret_col2:
        st.markdown(f"### {player_secret['name']}")

        st.write(
            "This is the character the computer must identify."
        )

        st.success(
            "Your secret character is visible only on your screen."
        )

else:
    st.warning("Your secret character could not be loaded.")

st.divider()



# --------------------------------------------------
# PLAYER ACTIONS - NOW ABOVE THE BOARD
# --------------------------------------------------

if state["phase"] == "player_question":

    st.subheader("Your Turn — Ask a Question")

    available_questions = [
        question for question in questions
        if question["id"] not in state["player_questions_used"]
    ]

    if available_questions:

        selected_question = st.selectbox(
            "Choose a Yes/No question",
            available_questions,
            format_func=lambda question: question["question"],
            key="player_question_select"
        )

        if st.button(
            "Ask Computer",
            type="primary",
            use_container_width=True
        ):
            ask_computer_question(selected_question["id"])
            st.rerun()

    else:
        st.warning("You have used all available questions.")

    st.divider()
    st.subheader("Make Your Guess")

    candidate_names = [
        character["name"]
        for character in state["player_candidates"]
    ]

    if candidate_names:

        guessed_name = st.selectbox(
            "Who do you think the computer's character is?",
            candidate_names,
            key="player_guess_select"
        )

        guessed_character = next(
            character for character in state["player_candidates"]
            if character["name"] == guessed_name
        )

        if st.button(
            "Submit Final Guess",
            type="primary",
            use_container_width=True
        ):
            make_player_guess(guessed_character["id"])
            st.rerun()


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
        submit_computer_answer(answer_choice == "Yes")
        st.rerun()


st.divider()


# --------------------------------------------------
# CHARACTER BOARD - NOW BELOW THE ACTIONS
# --------------------------------------------------

st.subheader("Your Character Board")

st.caption(
    "Characters with a red cross have been eliminated. "
    "Your board shows possible characters belonging to the computer."
)

render_character_board(
    characters,
    state["player_candidates"]
)


# --------------------------------------------------
# GAME HISTORY
# --------------------------------------------------

with st.expander("📜 Game History"):
    if state["history"]:
        for entry in state["history"]:
            st.write("•", entry)
    else:
        st.write("No actions yet.")

st.divider()

if st.button("Restart Game"):
    reset_game()
    st.rerun()
