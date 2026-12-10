# 🎭 FACE OFF! – The Ultimate Face-Deduction Game

> Every face has a secret. Can you find it?

[![Live Demo](https://img.shields.io/badge/Play%20Game-Live%20Demo-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://face-off-game.streamlit.app/)
[![GitHub Repository](https://img.shields.io/badge/GitHub-Source%20Code-181717?style=for-the-badge&logo=github)](https://github.com/Kunal2732/FACE_OFF)

## 🌐 Live Demo

**Play FACE OFF! online:**

### [🎮 Launch FACE OFF!](https://face-off-game.streamlit.app/)

**GitHub Repository:** [Kunal2732/FACE_OFF](https://github.com/Kunal2732/FACE_OFF)

FACE OFF! is an interactive character-deduction game developed using Python and Streamlit. Inspired by the classic Guess Who? concept, the game challenges players to identify an opponent's secret character by asking predefined Yes/No questions, analysing answers, and eliminating characters that do not match.

The application offers two game modes: Single Player against a computer opponent and Online Multiplayer against another player.

It also features a character gallery, multiple difficulty levels, intelligent question suggestions, and automatically generated SVG character portraits.

---

## 🎮 Game Modes

### 🧠 1. Single Player

Challenge the computer in a battle of deduction.

- Select your own secret character.
- Play against a computer-controlled opponent.
- Choose from Easy, Medium, and Hard difficulty levels.
- Ask predefined Yes/No questions.
- Answer the computer's questions.
- Automatically eliminate characters based on answers.
- Receive three smart question suggestions based on the remaining candidates.
- Browse questions by category.
- Make guesses by selecting characters from the board.
- View the match result when the game ends.

### 🌐 2. Online Multiplayer

Play against another person using an online game room.

- Create a private game room.
- Join an existing room using a six-character room code.
- Play with another person on a separate device.
- Select secret characters independently.
- Choose a difficulty level when creating a room.
- Take turns asking and answering questions.
- Automatically eliminate characters based on answers.
- Automatically refresh multiplayer information approximately every three seconds.
- Make guesses at any time during the match.
- Request a rematch after a completed match.
- Keep the same room and players when starting a rematch.

### 🎭 3. Character Gallery

Explore the collection of original FACE OFF! characters.

- 35 original characters.
- Individual SVG character portraits.
- Character names and descriptions.
- Hair colour and hair length information.
- Hairstyle and visual feature information.
- Search characters by name, colour, hairstyle, or feature.
- Filter characters using available attributes.

---

## ✨ Key Features

- Custom FACE OFF! home page.
- Single Player and Online Multiplayer modes.
- 35 original characters.
- 36 predefined Yes/No questions.
- Easy, Medium, and Hard difficulty levels.
- Three smart question suggestions.
- Questions organised into categories.
- Intelligent computer opponent using a deduction algorithm.
- Automatically generated SVG character portraits.
- Character board with responsive layout.
- Eliminated characters disappear from the board.
- Character selection and guess confirmation.
- Hair colour support, including separate Blue and Indigo categories.
- Searchable and filterable Character Gallery.
- Online multiplayer powered by Supabase.
- Private room creation and joining through room codes.
- Player-specific access tokens.
- Automatic multiplayer state updates.
- Secret character privacy between players.
- Winner detection and rematch functionality.
- Responsive web-based interface.

---

## 🕹️ How to Play

1. Open FACE OFF! and choose a game mode.
2. Select a difficulty level when starting a game.
3. Select your secret character.
4. Ask your opponent a predefined Yes/No question.
5. Receive an answer and eliminate characters that do not match.
6. Use smart question suggestions or browse questions by category.
7. Answer your opponent's questions honestly.
8. Select a remaining character to make your guess.
9. Identify the correct secret character to win!

---

## 🎯 Difficulty Levels

FACE OFF! provides three difficulty levels.

| Difficulty | Available Questions |
|---|---|
| Easy | Easy questions |
| Medium | Easy and Medium questions |
| Hard | Easy, Medium, and Hard questions |

The difficulty level controls which questions are available during the match.

The computer opponent also uses a deduction algorithm to select useful questions based on the remaining candidate characters.

---

## 🧠 Smart Question Suggestions

The game provides three suggested questions to help players make better deductions.

The suggestions are selected using the remaining candidate characters and the available question data.

The system prioritises questions that divide the remaining candidates into useful groups, helping players eliminate characters more efficiently.

Players can also select questions manually from the available categories.

---

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| [Python](https://www.python.org/) | Main programming language |
| [Streamlit](https://streamlit.io/) | Web application and user interface |
| [Supabase](https://supabase.com/) | Online multiplayer backend and database |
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
│   └── 3_Character_Gallery.py
│
├── archive/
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
| `game/ai_opponent.py` | Computer opponent question suggestions and guesses |
| `game/character_manager.py` | Loads, validates, and manages character information |
| `game/game_logic.py` | Evaluates questions and filters possible characters |
| `game/game_state.py` | Manages Single Player game state |
| `game/portrait_generator.py` | Generates SVG character portraits |
| `game/question_manager.py` | Loads and manages predefined questions |
| `pages/1_Single_Player.py` | Single Player interface |
| `pages/2_Online_Multiplayer.py` | Online Multiplayer interface |
| `pages/3_Character_Gallery.py` | Character collection and filters |
| `services/room_manager.py` | Creates and manages multiplayer rooms |
| `services/multiplayer.py` | Multiplayer game logic |
| `services/supabase_client.py` | Connects the application to Supabase |
| `services/history_manager.py` | Supports game history operations |
| `archive/4_Game_History.py` | Archived Game History interface |

The archived Game History interface is not part of the application's current navigation.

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
3. Obtain your project URL and server-side key.
4. Create a file named `secrets.toml` inside the `.streamlit` folder.

Add the following configuration:

```toml
SUPABASE_URL = "YOUR_SUPABASE_PROJECT_URL"
SUPABASE_KEY = "YOUR_SUPABASE_SERVER_SIDE_KEY"
```

Replace the placeholder values with your actual Supabase credentials.

**Important:** Never upload `secrets.toml` or your Supabase server-side key to GitHub.

### 7. Run FACE OFF!

```bash
streamlit run Home.py
```

The application will open in your browser at:

[http://localhost:8501](http://localhost:8501)

**Note:** Single Player and Character Gallery can be used independently. Supabase credentials and the configured database are required for Online Multiplayer.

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
- Database operations are performed through the server-side Supabase client.
- Player access tokens are hashed before storage.
- Players receive individual room access tokens.
- Opponents' secret character IDs are not included in the public match state.

**Security note:** The current database setup does not have custom RLS policies configured. The application relies on its server-side database access. Never expose the server-side Supabase key in client-side code or public repositories.

---

## 🚀 Deployment

FACE OFF! is deployed using [Streamlit Community Cloud](https://share.streamlit.io/).

### Live Application

[https://face-off-game.streamlit.app/](https://face-off-game.streamlit.app/)

### Deployment Steps

1. Push the tested project code to GitHub.
2. Visit [Streamlit Community Cloud](https://share.streamlit.io/).
3. Sign in using your GitHub account.
4. Select the `Kunal2732/FACE_OFF` repository.
5. Select the deployment branch containing the finished version.
6. Choose `Home.py` as the main application file.
7. Configure the Supabase credentials in the application's Secrets settings.
8. Deploy the application.

### Streamlit Secrets Configuration

In the application's Advanced settings, add:

```toml
SUPABASE_URL = "YOUR_ACTUAL_SUPABASE_URL"
SUPABASE_KEY = "YOUR_ACTUAL_SUPABASE_SERVER_SIDE_KEY"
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

- Player profiles and registered accounts.
- Player statistics and achievements.
- Additional original characters and character packs.
- More predefined questions.
- Further improvements to computer opponent deduction.
- Interactive tutorials and onboarding.
- Additional visual themes and customisation.
- A dedicated Android application using Flutter.

---

## 👨‍💻 Developer

**Kunal Goyal**

**Project Name:** FACE OFF! – The Ultimate Face-Deduction Game

**Project Category:** Interactive Web-Based Game

**Technologies:** Python, Streamlit, Supabase, PostgreSQL, HTML, CSS, SVG

**GitHub:** [Kunal2732](https://github.com/Kunal2732)

**Project Repository:** [FACE_OFF](https://github.com/Kunal2732/FACE_OFF)

**Live Application:** [Play FACE OFF!](https://face-off-game.streamlit.app/)

---

## 📄 License

No open-source licence has currently been assigned to this project.

Unless otherwise stated, the source code and original project assets are reserved by their respective copyright holders. Public availability of this repository does not by itself grant permission to reuse, modify, or redistribute its contents.

---

**🎭 FACE OFF!**

*Every face has a secret. Can you find it?*

[Play Now](https://face-off-game.streamlit.app/) | [GitHub Repository](https://github.com/Kunal2732/FACE_OFF)