
import json
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent
QUESTIONS_FILE = ROOT_DIR / "data" / "questions.json"


def load_questions():
    with QUESTIONS_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    return data.get("questions", [])


def get_question_by_id(question_id):
    for question in load_questions():
        if question["id"] == question_id:
            return question

    return None


def get_available_questions(used_question_ids):
    questions = load_questions()

    return [
        question
        for question in questions
        if question["id"] not in used_question_ids
    ]
