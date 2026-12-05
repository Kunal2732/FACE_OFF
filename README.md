# 🎭 FACE OFF! – The Ultimate Face-Deduction Game

> Every face has a secret. Can you find it?

[![Live Demo](https://img.shields.io/badge/Play%20Game-Live%20Demo-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://face-off-game.streamlit.app/)
[![GitHub Repository](https://img.shields.io/badge/GitHub-Source%20Code-181717?style=for-the-badge&logo=github)](https://github.com/Kunal2732/FACE_OFF)

## 🌐 Live Demo

**Play FACE OFF! online:**

### [🎮 Launch FACE OFF!](https://face-off-game.streamlit.app/)

**GitHub Repository:** [Kunal2732/FACE_OFF](https://github.com/Kunal2732/FACE_OFF)

FACE OFF! is an interactive character deduction game developed using Python and Streamlit. Inspired by the classic Guess Who? concept, the game challenges players to identify an opponent's secret character by asking predefined Yes/No questions, analysing answers, and eliminating characters that do not match.

The application features two game modes: Single Player against a computer opponent and Online Multiplayer against another player.

---

## 🎮 Game Modes

### 🧠 1. Single Player

Challenge the computer in a battle of deduction.

- Select your own secret character.
- Play against a computer-controlled opponent.
- Ask predefined Yes/No questions.
- Answer the computer's questions.
- Automatically eliminate characters based on answers.
- Computer selects questions using a deduction algorithm.
- Make guesses to identify the computer's secret character.
- View the result when the match ends.

### 🌐 2. Online Multiplayer

Play against another person using an online game room.

- Create a private game room.
- Join an existing room using a room code.
- Play with another person on a separate device.
- Select secret characters independently.
- Take turns asking and answering questions.
- Automatically eliminate characters based on answers.
- Automatically refresh multiplayer game information.
- Make guesses and determine the winner.

### 🎭 3. Character Gallery

Explore the collection of original FACE OFF! characters.

- 35 original characters.
- Individual SVG character portraits.
- Character names and visual features.
- Dedicated character gallery.

### 📜 4. Game History

View completed online match records and previous game results.

---

## ✨ Key Features

- Custom FACE OFF! home page.
- Single Player and Online Multiplayer modes.
- 35 original characters.
- 15 predefined Yes/No questions.
- Automatically generated SVG character portraits.
- Interactive character boards.
- Visual character elimination using red crosses.
- Computer opponent with a deduction algorithm.
- Online multiplayer powered by Supabase.
- Room creation and joining through room codes.
- Player-specific access tokens.
- Automatic multiplayer state updates.
- Game result and winner detection.
- Separate Character Gallery and Game History pages.
- Responsive web-based interface.

---

## 🕹️ How to Play

1. Open FACE OFF! and choose a game mode.
2. Select your secret character.
3. Ask your opponent a predefined Yes/No question.
4. Listen to the answer and eliminate characters that do not match.
5. Answer your opponent's questions honestly.
6. Use the remaining characters to make your guess.
7. Identify the correct secret character to win!

---

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| [Python](https://www.python.org/) | Main programming language |
| [Streamlit](https://streamlit.io/) | Web application and user interface |
| [Supabase](https://supabase.com/) | Online multiplayer database and backend |
| [PostgreSQL](https://www.postgresql.org/) | Database used by Supabase |
| JSON | Character and question data |
| HTML | Custom interface elements |
| CSS | Application styling |
| SVG | Original character illustrations |
| [Git](https://git-scm.com/) | Version control |
| [GitHub](https://github.com/) | Source code hosting |
| [Streamlit Community Cloud](https://share.streamlit.io/) | Application deployment |

---

## 🏗️ Project Structure

```text
FACE_OFF/
│
├── .streamlit/
│   └── config.toml
│
├── assets/
│   ├── characters/
│   │   └── 35 SVG character portraits
│   ├── logo.png
│   └── style.css
│
├── data/
│   ├── characters.json
│   └── questions.json
│
├── game/
│   ├── ai_opponent.py
│   ├── character_manager.py
│   ├── game_logic.py
│   ├── game_state.py
│   ├── portrait_generator.py
│   └── question_manager.py
│
├── pages/
│   ├── 1_Single_Player.py
│   ├── 2_Online_Multiplayer.py
│   ├── 3_Character_Gallery.py
│   └── 4_Game_History.py
│
├── services/
│   ├── history_manager.py
│   ├── multiplayer.py
│   ├── room_manager.py
│   └── supabase_client.py
│
├── Home.py
├── README.md
├── requirements.txt
└── .gitignore
```

### Main Components

| File | Responsibility |
|---|---|
| `Home.py` | Main landing page and navigation |
| `ai_opponent.py` | Computer opponent question and guess selection |
| `character_manager.py` | Loads characters and manages character information |
| `game_logic.py` | Filters possible characters |
| `game_state.py` | Manages Single Player game state |
| `portrait_generator.py` | Generates SVG character portraits |
| `question_manager.py` | Loads and manages predefined questions |
| `1_Single_Player.py` | Single Player interface |
| `2_Online_Multiplayer.py` | Online Multiplayer interface |
| `3_Character_Gallery.py` | Character collection |
| `4_Game_History.py` | Game history interface |
| `room_manager.py` | Creates and manages multiplayer rooms |
| `multiplayer.py` | Multiplayer game logic |
| `history_manager.py` | Manages game history |
| `supabase_client.py` | Connects the application to Supabase |

---

## ⚙️ Installation and Setup

### Prerequisites

- Python 3.10 or later.
- Git.
- Visual Studio Code or another code editor.
- A Supabase account for Online Multiplayer.

### 1. Clone the Repository

```bash
git clone https://github.com/Kunal2732/FACE_OFF.git
```

### 2. Open the Project Folder

```bash
cd FACE_OFF
```

### 3. Create a Virtual Environment

```bash
python -m venv .venv
```

### 4. Activate the Virtual Environment

For Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure Supabase

Supabase is used for Online Multiplayer functionality.

1. Create a project at [Supabase](https://supabase.com/).
2. Set up the required database tables.
3. Obtain your project URL and server-side secret key.
4. Create a file named `secrets.toml` inside the `.streamlit` folder.

Add the following configuration:

```toml
SUPABASE_URL = "YOUR_SUPABASE_PROJECT_URL"
SUPABASE_KEY = "YOUR_SUPABASE_SERVER_SIDE_KEY"
```

Replace the placeholder values with your actual Supabase credentials.

**Important:** Never upload `secrets.toml` or your Supabase secret key to GitHub.

### 7. Run FACE OFF!

```bash
streamlit run Home.py
```

The application will open in your browser at:

[http://localhost:8501](http://localhost:8501)

---

## 📦 Requirements

The project uses the following direct Python dependencies:

```text
streamlit==1.68.0
supabase==2.34.1
python-dotenv==1.2.4
```

Install all dependencies using:

```bash
pip install -r requirements.txt
```

---

## 🗄️ Database Design

FACE OFF! uses [Supabase](https://supabase.com/) to manage online multiplayer data.

The application uses three main database tables:

| Table | Description |
|---|---|
| `game_rooms` | Stores room information and multiplayer game state |
| `room_players` | Stores player membership and player-specific information |
| `game_actions` | Stores questions, answers, guesses, and game actions |

### Database Security

- Row Level Security (RLS) is enabled on the database tables.
- Database access is handled through the server-side Supabase client.
- Player access tokens are hashed before storage.
- Players receive individual room access tokens.
- Opponents' secret character IDs are not included in the public match state.

---

## 🚀 Deployment

FACE OFF! is deployed using [Streamlit Community Cloud](https://share.streamlit.io/).

### Live Application

[https://face-off-game.streamlit.app/](https://face-off-game.streamlit.app/)

### Deployment Steps

1. Push the project to a GitHub repository.
2. Visit [Streamlit Community Cloud](https://share.streamlit.io/).
3. Sign in using your GitHub account.
4. Select the `Kunal2732/FACE_OFF` repository.
5. Select the `main` branch.
6. Choose `Home.py` as the main application file.
7. Configure the Supabase credentials in the application's Secrets settings.
8. Deploy the application.

### Streamlit Secrets Configuration

In the application's Advanced settings, add:

```toml
SUPABASE_URL = "YOUR_ACTUAL_SUPABASE_URL"
SUPABASE_KEY = "YOUR_ACTUAL_SUPABASE_SECRET_KEY"
```

The application requires correctly configured Supabase credentials and database tables for Online Multiplayer functionality.

---

## 🔐 Security and Configuration

The following files should remain private or excluded from GitHub:

- `.streamlit/secrets.toml`
- `.venv/`
- `__pycache__/`
- `.env` files

The `.gitignore` file prevents these files from being included in the repository.

Never expose Supabase server-side credentials in source code, screenshots, or public repositories.

---

## 🔮 Future Scope

Possible future improvements include:

- Additional original characters.
- More predefined questions.
- Improved computer opponent deduction.
- Player profiles and statistics.
- Multiplayer rematch functionality.
- Enhanced game history and match analytics.
- Additional visual themes and customisation.
- Improved multiplayer experience.

---

## 👨‍💻 Developer

**Kunal Goyal**

**Project Name:** FACE OFF! – The Ultimate Face-Deduction Game

**Project Category:** Interactive Web-Based Game

**Technologies:** Python, Streamlit, Supabase, PostgreSQL, HTML, CSS

**GitHub:** [Kunal2732](https://github.com/Kunal2732)

**Project Repository:** [FACE_OFF](https://github.com/Kunal2732/FACE_OFF)

**Live Application:** [Play FACE OFF!](https://face-off-game.streamlit.app/)

---

## 📄 License

This project is developed for educational and personal portfolio purposes.

---

**🎭 FACE OFF!**

*Every face has a secret. Can you find it?*

[Play Now](https://face-off-game.streamlit.app/) | [GitHub Repository](https://github.com/Kunal2732/FACE_OFF)