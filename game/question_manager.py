
import json
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent
QUESTIONS_FILE = ROOT_DIR / "data" / "questions.json"

VALID_DIFFICULTIES = ("easy", "medium", "hard")


def load_questions():
    """Load and validate the question bank."""

    if not QUESTIONS_FILE.exists():
        raise FileNotFoundError(
            f"Question data file not found: {QUESTIONS_FILE}"
        )

    with QUESTIONS_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    questions = data.get("questions", [])

    if not isinstance(questions, list) or not questions:
        raise ValueError("No questions were found in questions.json.")

    seen_ids = set()

    for question in questions:
        if not isinstance(question, dict):
            raise ValueError("Every question must be a JSON object.")

        if "id" not in question:
            raise ValueError("A question is missing its ID.")

        question_id = str(question["id"])

        if question_id in seen_ids:
            raise ValueError(
                f"Duplicate question ID found: {question_id}"
            )

        seen_ids.add(question_id)

        if not question.get("question"):
            raise ValueError(
                f"Question {question_id} has no question text."
            )

        if not question.get("category"):
            raise ValueError(
                f"Question {question_id} has no category."
            )

        difficulty = question.get("difficulty", "easy")

        if difficulty not in VALID_DIFFICULTIES:
            raise ValueError(
                f"Invalid difficulty '{difficulty}' "
                f"for question {question_id}."
            )

        if not question.get("trait") and not question.get("field"):
            raise ValueError(
                f"Question {question_id} needs a trait or field."
            )

    return questions


def get_question_by_id(question_id):
    """Find a question using its ID."""

    target_id = str(question_id)

    for question in load_questions():
        if str(question.get("id")) == target_id:
            return question

    return None


def get_available_questions(
    used_question_ids=None,
    difficulty=None,
    category=None
):
    """
    Return unused questions.

    Difficulty access:
        Easy   -> Easy questions
        Medium -> Easy + Medium questions
        Hard   -> Easy + Medium + Hard questions

    Category is optional.
    """

    questions = load_questions()

    used_ids = {
        str(question_id)
        for question_id in (used_question_ids or [])
    }

    if difficulty is not None:
        difficulty = str(difficulty).lower()

        difficulty_levels = {
            "easy": ["easy"],
            "medium": ["easy", "medium"],
            "hard": ["easy", "medium", "hard"]
        }

        if difficulty not in difficulty_levels:
            raise ValueError(
                "Difficulty must be Easy, Medium or Hard."
            )

        allowed_levels = difficulty_levels[difficulty]
    else:
        allowed_levels = list(VALID_DIFFICULTIES)

    available = []

    for question in questions:

        if str(question["id"]) in used_ids:
            continue

        if question.get("difficulty", "easy") not in allowed_levels:
            continue

        if category and question.get("category") != category:
            continue

        available.append(question)

    return available


def get_question_categories():
    """Return all unique question categories."""

    return sorted({
        question.get("category")
        for question in load_questions()
        if question.get("category")
    })


def get_questions_by_category(category):
    """Return all questions belonging to a category."""

    return [
        question
        for question in load_questions()
        if question.get("category") == category
    ]
