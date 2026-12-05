
import random


def choose_best_question(candidates, questions, used_question_ids):
    """
    Choose an unused question that splits the remaining
    candidates as evenly as possible.
    """
    available = [
        question
        for question in questions
        if question["id"] not in used_question_ids
    ]

    if not candidates or not available:
        return None

    best_score = -1
    best_questions = []

    for question in available:
        trait = question["trait"]

        yes_count = sum(
            trait in character.get("traits", [])
            for character in candidates
        )

        no_count = len(candidates) - yes_count

        # A balanced split is more useful for deduction.
        score = min(yes_count, no_count)

        if score > best_score:
            best_score = score
            best_questions = [question]

        elif score == best_score:
            best_questions.append(question)

    return random.choice(best_questions)


def computer_guess(candidates):
    """
    Return a computer guess when it has one candidate.
    If multiple candidates remain and no questions are
    available, make a best-effort guess.
    """
    if not candidates:
        return None

    return random.choice(candidates)
