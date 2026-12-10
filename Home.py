
import json
from pathlib import Path

import streamlit as st


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="FACE OFF! | Guess Who?",
    page_icon="🎭",
    layout="wide",
    initial_sidebar_state="expanded",
)

ROOT_DIR = Path(__file__).resolve().parent
CHARACTERS_FILE = ROOT_DIR / "data" / "characters.json"
QUESTIONS_FILE = ROOT_DIR / "data" / "questions.json"


# ==================================================
# GAME INFORMATION
# ==================================================

def get_total_items(file_path, key):
    try:
        with file_path.open("r", encoding="utf-8") as file:
            data = json.load(file)

        return len(data.get(key, []))

    except (FileNotFoundError, json.JSONDecodeError, TypeError):
        return 0


total_characters = get_total_items(
    CHARACTERS_FILE,
    "characters",
)

total_questions = get_total_items(
    QUESTIONS_FILE,
    "questions",
)


# ==================================================
# CUSTOM STYLING
# ==================================================

st.html("""
<style>

.stApp {
    background:
        radial-gradient(
            circle at 10% 5%,
            rgba(73, 91, 190, 0.17),
            transparent 32%
        ),
        radial-gradient(
            circle at 90% 15%,
            rgba(160, 75, 190, 0.13),
            transparent 30%
        );
}

.block-container {
    max-width: 1250px;
    padding-top: 2rem;
    padding-bottom: 2rem;
}

/* HERO */

.hero {
    text-align: center;
    padding: 55px 20px 45px;
}

.hero-label {
    display: inline-block;
    padding: 8px 17px;
    border: 1px solid rgba(150, 160, 255, 0.4);
    border-radius: 30px;
    background: rgba(100, 110, 220, 0.13);
    color: #aebaff;
    font-size: 12px;
    font-weight: 800;
    letter-spacing: 2px;
    margin-bottom: 22px;
}

.hero-title {
    font-size: clamp(48px, 9vw, 88px);
    font-weight: 950;
    letter-spacing: 5px;
    line-height: 1.05;
    margin: 0;
    background: linear-gradient(
        100deg,
        #8da5ff,
        #d6a6ff,
        #ffb4d1
    );
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.hero-tagline {
    font-size: clamp(17px, 3vw, 23px);
    font-weight: 700;
    margin-top: 18px;
    color: var(--text-color);
}

.hero-description {
    max-width: 680px;
    margin: 14px auto 0;
    font-size: 15px;
    line-height: 1.8;
    color: var(--text-color);
    opacity: 0.75;
}

/* SECTION HEADINGS */

.section-heading {
    font-size: 25px;
    font-weight: 850;
    margin-top: 15px;
    margin-bottom: 5px;
}

.section-subheading {
    color: var(--text-color);
    opacity: 0.7;
    font-size: 14px;
    margin-bottom: 22px;
}

/* GAME MODE CARDS */

.mode-card {
    min-height: 270px;
    padding: 26px;
    border-radius: 20px;
    border: 1px solid rgba(145, 155, 255, 0.25);
    background: linear-gradient(
        145deg,
        rgba(75, 91, 175, 0.19),
        rgba(105, 75, 150, 0.09)
    );
    box-shadow: 0 10px 35px rgba(0, 0, 0, 0.10);
    transition: transform 0.2s ease, border 0.2s ease;
}

.mode-card:hover {
    transform: translateY(-4px);
    border-color: rgba(160, 170, 255, 0.7);
}

.mode-icon {
    font-size: 42px;
    margin-bottom: 12px;
}

.mode-title {
    font-size: 23px;
    font-weight: 850;
    margin-bottom: 10px;
    color: var(--text-color);
}

.mode-description {
    font-size: 14px;
    line-height: 1.7;
    min-height: 75px;
    color: var(--text-color);
    opacity: 0.75;
}

.mode-tag {
    display: inline-block;
    margin-top: 12px;
    padding: 6px 11px;
    border-radius: 20px;
    background: rgba(130, 145, 255, 0.15);
    color: #aebaff;
    font-size: 10px;
    font-weight: 800;
    letter-spacing: 1px;
}

/* HOW TO PLAY */

.step-card {
    padding: 19px;
    min-height: 155px;
    border-radius: 16px;
    border: 1px solid rgba(145, 155, 255, 0.18);
    background: rgba(120, 130, 180, 0.07);
}

.step-number {
    font-size: 12px;
    font-weight: 850;
    color: #aebaff;
    letter-spacing: 1px;
}

.step-title {
    font-size: 16px;
    font-weight: 800;
    margin-top: 9px;
    margin-bottom: 7px;
}

.step-description {
    font-size: 13px;
    line-height: 1.6;
    opacity: 0.72;
}

/* DIFFICULTY CARDS */

.difficulty-card {
    padding: 20px;
    min-height: 155px;
    border-radius: 16px;
    border: 1px solid rgba(145, 155, 255, 0.2);
    background: rgba(120, 130, 180, 0.07);
}

.difficulty-name {
    font-size: 19px;
    font-weight: 850;
    margin-bottom: 9px;
}

.difficulty-description {
    font-size: 13px;
    line-height: 1.6;
    opacity: 0.75;
}

/* STATISTICS */

.stat-card {
    text-align: center;
    padding: 20px 10px;
    border-radius: 16px;
    border: 1px solid rgba(145, 155, 255, 0.2);
    background: rgba(120, 130, 180, 0.07);
}

.stat-number {
    font-size: 30px;
    font-weight: 900;
    color: #aebaff;
}

.stat-label {
    font-size: 11px;
    font-weight: 750;
    letter-spacing: 1px;
    opacity: 0.7;
    margin-top: 5px;
}

/* BUTTONS */

div.stButton > button {
    width: 100%;
    min-height: 48px;
    border-radius: 12px;
    font-weight: 800;
    border: 1px solid rgba(145, 155, 255, 0.4);
    transition: all 0.2s ease;
}

div.stButton > button:hover {
    border-color: #aebaff;
    transform: translateY(-2px);
}

/* FOOTER */

.footer {
    text-align: center;
    padding: 35px 10px 10px;
    font-size: 13px;
    line-height: 1.8;
    opacity: 0.6;
}

/* MOBILE */

@media (max-width: 640px) {

    .block-container {
        padding-top: 1rem;
        padding-left: 1rem;
        padding-right: 1rem;
    }

    .hero {
        padding: 35px 8px 30px;
    }

    .hero-title {
        letter-spacing: 2px;
    }

    .section-heading {
        font-size: 22px;
    }

    .mode-card {
        min-height: auto;
        padding: 21px;
    }

    .mode-description {
        min-height: auto;
    }

}

</style>
""")


# ==================================================
# HERO SECTION
# ==================================================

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
        Think carefully. Ask clever questions.
        Eliminate the impossible characters and discover
        your opponent's mystery character before they
        discover yours.
    </div>

</div>
""")


# ==================================================
# GAME MODE SELECTION
# ==================================================

st.html("""
<div class="section-heading">
    Choose Your Game Mode
</div>

<div class="section-subheading">
    How would you like to play today?
</div>
""")


single_col, multiplayer_col = st.columns(
    2,
    gap="large",
)


with single_col:

    st.html("""
    <div class="mode-card">

        <div class="mode-icon">🧠</div>

        <div class="mode-title">
            Single Player
        </div>

        <div class="mode-description">
            Challenge the computer in a battle of deduction.
            Ask questions, eliminate characters, answer
            the computer's questions, and make the winning guess.
        </div>

        <div class="mode-tag">
            PLAY AGAINST THE COMPUTER
        </div>

    </div>
    """)

    if st.button(
        "🎮 PLAY SINGLE PLAYER",
        key="home_single_player",
        type="primary",
        use_container_width=True,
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
            Challenge a friend online. Create a room or
            join with a room code, select your secret
            character, and compete to identify each other.
        </div>

        <div class="mode-tag">
            PLAY WITH A FRIEND ONLINE
        </div>

    </div>
    """)

    if st.button(
        "🌍 PLAY ONLINE",
        key="home_multiplayer",
        type="primary",
        use_container_width=True,
    ):
        st.switch_page("pages/2_Online_Multiplayer.py")


# ==================================================
# CHARACTER GALLERY
# ==================================================

st.divider()

gallery_col, gallery_text_col = st.columns(
    [1, 3],
    vertical_alignment="center",
)

with gallery_col:
    st.markdown("## 🎭 Character Gallery")

with gallery_text_col:
    st.write(
        "Meet all the mystery characters, explore their "
        "descriptions and attributes, and get familiar "
        "with the faces before starting a game."
    )

if st.button(
    "👀 EXPLORE CHARACTER GALLERY",
    key="home_gallery",
    use_container_width=True,
):
    st.switch_page("pages/3_Character_Gallery.py")


# ==================================================
# HOW TO PLAY
# ==================================================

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
        "Select your secret character. Keep it hidden from your opponent.",
    ),
    (
        "STEP 02",
        "❓ Ask Questions",
        "Use predefined Yes/No questions to narrow down the possibilities.",
    ),
    (
        "STEP 03",
        "🔍 Eliminate Faces",
        "Characters that do not match the answer disappear from your board.",
    ),
    (
        "STEP 04",
        "🏆 Make Your Guess",
        "Identify the secret character before your opponent identifies yours.",
    ),
]


step_columns = st.columns(
    4,
    gap="medium",
)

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


# ==================================================
# DIFFICULTY LEVELS
# ==================================================

st.divider()

st.html("""
<div class="section-heading">
    Choose Your Challenge
</div>

<div class="section-subheading">
    Three difficulty levels to test your deduction skills.
</div>
""")


easy_col, medium_col, hard_col = st.columns(
    3,
    gap="medium",
)


with easy_col:

    st.html("""
    <div class="difficulty-card">
        <div class="difficulty-name">🟢 Easy</div>
        <div class="difficulty-description">
            Start with basic questions about facial features
            and visible characteristics. Perfect for beginners.
        </div>
    </div>
    """)


with medium_col:

    st.html("""
    <div class="difficulty-card">
        <div class="difficulty-name">🟡 Medium</div>
        <div class="difficulty-description">
            Combine basic questions with additional
            character attributes for a greater challenge.
        </div>
    </div>
    """)


with hard_col:

    st.html("""
    <div class="difficulty-card">
        <div class="difficulty-name">🔴 Hard</div>
        <div class="difficulty-description">
            Unlock the complete question collection.
            Every useful clue matters.
        </div>
    </div>
    """)


# ==================================================
# GAME STATISTICS
# ==================================================

st.divider()

st.html("""
<div class="section-heading">
    Inside FACE OFF!
</div>

<div class="section-subheading">
    Explore the content available in the game.
</div>
""")


stat1, stat2, stat3 = st.columns(
    3,
    gap="medium",
)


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


# ==================================================
# FOOTER
# ==================================================

st.divider()

st.html("""
<div class="footer">

    <strong>🎭 FACE OFF!</strong><br>

    Every face has a secret. Can you find it?<br>

    Made for players who think one question ahead.

</div>
""")
