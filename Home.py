
import json
from pathlib import Path

import streamlit as st


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="FACE OFF! | Guess Who?",
    page_icon="🎭",
    layout="wide",
    initial_sidebar_state="expanded"
)

ROOT_DIR = Path(__file__).resolve().parent
CHARACTERS_FILE = ROOT_DIR / "data" / "characters.json"
QUESTIONS_FILE = ROOT_DIR / "data" / "questions.json"


# --------------------------------------------------
# LOAD GAME INFORMATION
# --------------------------------------------------

def get_total_items(file_path, key):
    try:
        with file_path.open("r", encoding="utf-8") as file:
            data = json.load(file)
        return len(data.get(key, []))
    except (FileNotFoundError, json.JSONDecodeError, TypeError):
        return 0


total_characters = get_total_items(CHARACTERS_FILE, "characters")
total_questions = get_total_items(QUESTIONS_FILE, "questions")


# --------------------------------------------------
# CUSTOM CSS
# --------------------------------------------------

st.html("""
<style>

.stApp {
    background:
        radial-gradient(circle at 10% 5%,
        rgba(73, 91, 190, 0.20), transparent 32%),
        radial-gradient(circle at 90% 20%,
        rgba(160, 75, 190, 0.15), transparent 30%);
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1200px;
}

/* Hero */

.hero {
    text-align: center;
    padding: 55px 20px 40px;
}

.hero-label {
    display: inline-block;
    padding: 7px 16px;
    border: 1px solid rgba(150, 160, 255, 0.4);
    border-radius: 30px;
    background: rgba(100, 110, 220, 0.13);
    color: #aebaff;
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 2px;
    margin-bottom: 20px;
}

.hero-title {
    font-size: clamp(48px, 8vw, 82px);
    font-weight: 950;
    letter-spacing: 5px;
    line-height: 1.05;
    margin: 0;
    background: linear-gradient(100deg, #8da5ff, #d6a6ff, #ffb4d1);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.hero-tagline {
    font-size: 21px;
    font-weight: 600;
    margin-top: 17px;
    color: var(--text-color);
}

.hero-description {
    max-width: 650px;
    margin: 12px auto 0;
    font-size: 15px;
    line-height: 1.7;
    color: var(--text-color);
    opacity: 0.75;
}

/* Section headings */

.section-heading {
    font-size: 25px;
    font-weight: 800;
    margin-top: 25px;
    margin-bottom: 5px;
}

.section-subheading {
    color: var(--text-color);
    opacity: 0.7;
    font-size: 14px;
    margin-bottom: 20px;
}

/* Game cards */

.mode-card {
    min-height: 275px;
    padding: 27px;
    border-radius: 20px;
    border: 1px solid rgba(145, 155, 255, 0.25);
    background: linear-gradient(
        145deg,
        rgba(75, 91, 175, 0.20),
        rgba(105, 75, 150, 0.10)
    );
    box-shadow: 0 10px 35px rgba(0, 0, 0, 0.12);
    transition: transform 0.2s ease, border 0.2s ease;
}

.mode-card:hover {
    transform: translateY(-4px);
    border: 1px solid rgba(160, 170, 255, 0.65);
}

.mode-icon {
    font-size: 43px;
    margin-bottom: 14px;
}

.mode-title {
    font-size: 24px;
    font-weight: 800;
    margin-bottom: 10px;
    color: var(--text-color);
}

.mode-description {
    font-size: 14px;
    line-height: 1.7;
    min-height: 70px;
    color: var(--text-color);
    opacity: 0.75;
}

.mode-tag {
    display: inline-block;
    margin-top: 12px;
    padding: 5px 11px;
    border-radius: 20px;
    background: rgba(130, 145, 255, 0.15);
    color: #aebaff;
    font-size: 11px;
    font-weight: 750;
    letter-spacing: 1px;
}

/* How to play */

.step-card {
    padding: 18px;
    min-height: 145px;
    border-radius: 15px;
    border: 1px solid rgba(145, 155, 255, 0.18);
    background: rgba(120, 130, 180, 0.07);
}

.step-number {
    font-size: 13px;
    font-weight: 800;
    color: #aebaff;
    letter-spacing: 1px;
}

.step-title {
    font-size: 16px;
    font-weight: 750;
    margin-top: 8px;
    margin-bottom: 5px;
}

.step-description {
    font-size: 13px;
    line-height: 1.5;
    opacity: 0.7;
}

/* Statistics */

.stat-card {
    text-align: center;
    padding: 18px 10px;
    border-radius: 15px;
    border: 1px solid rgba(145, 155, 255, 0.2);
    background: rgba(120, 130, 180, 0.07);
}

.stat-number {
    font-size: 28px;
    font-weight: 850;
    color: #aebaff;
}

.stat-label {
    font-size: 12px;
    opacity: 0.7;
    margin-top: 4px;
}

/* Buttons */

div.stButton > button {
    width: 100%;
    min-height: 48px;
    border-radius: 12px;
    font-weight: 750;
    border: 1px solid rgba(145, 155, 255, 0.45);
    transition: all 0.2s ease;
}

div.stButton > button:hover {
    border-color: #aebaff;
    transform: translateY(-2px);
}

/* Footer */

.footer {
    text-align: center;
    padding: 30px 10px 10px;
    font-size: 13px;
    opacity: 0.55;
}

</style>
""")


# --------------------------------------------------
# HERO SECTION
# --------------------------------------------------

st.html("""
<div class="hero">

    <div class="hero-label">
        THE ULTIMATE FACE-DEDUCTION GAME
    </div>

    <h1 class="hero-title">
        FACE OFF!
    </h1>

    <div class="hero-tagline">
        Every face has a secret. Can you find it?
    </div>

    <div class="hero-description">
        Ask clever questions, eliminate the wrong faces,
        and use your deduction skills to discover your
        opponent's mystery character before they discover yours.
    </div>

</div>
""")


# --------------------------------------------------
# GAME MODE SELECTION
# --------------------------------------------------

st.html("""
<div class="section-heading">
    Choose Your Game Mode
</div>

<div class="section-subheading">
    Pick how you want to play FACE OFF!
</div>
""")

single_col, multiplayer_col = st.columns(2, gap="large")


with single_col:

    st.html("""
    <div class="mode-card">

        <div class="mode-icon">🧠</div>

        <div class="mode-title">
            Single Player
        </div>

        <div class="mode-description">
            Challenge the computer in a battle of deduction.
            Ask questions, eliminate characters, answer the
            computer's questions, and make the winning guess.
        </div>

        <div class="mode-tag">
            PLAY AGAINST THE COMPUTER
        </div>

    </div>
    """)

    if st.button(
        "🎮  PLAY SINGLE PLAYER",
        key="home_single_player",
        type="primary",
        use_container_width=True
    ):
        st.switch_page("pages/1_Single_Player.py")


with multiplayer_col:

    st.html("""
    <div class="mode-card">

        <div class="mode-icon">🌐</div>

        <div class="mode-title">
            Online Multiplayer
        </div>

        <div class="mode-description">
            Challenge another player online.
            Create a room or join using a room code,
            choose your secret character, and compete
            to identify each other's character.
        </div>

        <div class="mode-tag">
            PLAY WITH A FRIEND ONLINE
        </div>

    </div>
    """)

    if st.button(
        "🌍  PLAY ONLINE",
        key="home_multiplayer",
        type="primary",
        use_container_width=True
    ):
        st.switch_page("pages/2_Online_Multiplayer.py")


# --------------------------------------------------
# HOW TO PLAY
# --------------------------------------------------

st.divider()

st.html("""
<div class="section-heading">
    How to Play
</div>

<div class="section-subheading">
    Four simple steps. One mystery character.
</div>
""")

steps = [
    (
        "STEP 01",
        "🎭 Choose a Character",
        "Select your secret character from the character collection."
    ),
    (
        "STEP 02",
        "❓ Ask Questions",
        "Ask predefined Yes/No questions to narrow down the possibilities."
    ),
    (
        "STEP 03",
        "❌ Eliminate Faces",
        "Cross out characters that do not match the answers."
    ),
    (
        "STEP 04",
        "🏆 Make Your Guess",
        "Identify your opponent's secret character and win the game."
    )
]

step_columns = st.columns(4, gap="medium")

for column, step in zip(step_columns, steps):

    with column:

        st.html(f"""
        <div class="step-card">

            <div class="step-number">
                {step[0]}
            </div>

            <div class="step-title">
                {step[1]}
            </div>

            <div class="step-description">
                {step[2]}
            </div>

        </div>
        """)


# --------------------------------------------------
# GAME INFORMATION
# --------------------------------------------------

st.divider()

st.html("""
<div class="section-heading">
    Inside FACE OFF!
</div>

<div class="section-subheading">
    Everything you need for a battle of deduction.
</div>
""")

stat1, stat2, stat3 = st.columns(3, gap="medium")


with stat1:
    st.html(f"""
    <div class="stat-card">
        <div class="stat-number">{total_characters}</div>
        <div class="stat-label">ORIGINAL CHARACTERS</div>
    </div>
    """)


with stat2:
    st.html(f"""
    <div class="stat-card">
        <div class="stat-number">{total_questions}</div>
        <div class="stat-label">PREDEFINED QUESTIONS</div>
    </div>
    """)


with stat3:
    st.html("""
    <div class="stat-card">
        <div class="stat-number">2</div>
        <div class="stat-label">WAYS TO PLAY</div>
    </div>
    """)


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.html("""
<div class="footer">

    <strong>FACE OFF!</strong><br>

    Every face has a secret. Can you find it?<br><br>

    Made for players who think one question ahead.

</div>
""")
