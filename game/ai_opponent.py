
import random
import math

from game.game_logic import evaluate_question


# --------------------------------------------------
# DIFFICULTY SETTINGS
# --------------------------------------------------

DIFFICULTY_LEVELS = {
    "easy": ["easy"],
    "medium": ["easy", "medium"],
    "hard": ["easy", "medium", "hard"]
}


def _get_allowed_difficulties(difficulty):
    """
    Return the question difficulties allowed in a match.
    """

    if difficulty is None:
        return DIFFICULTY_LEVELS["hard"]

    return DIFFICULTY_LEVELS.get(
        str(difficulty).lower(),
        []
    )


# --------------------------------------------------
# QUESTION FILTERING
# --------------------------------------------------

def _get_available_questions(
    questions,
    used_question_ids,
    difficulty=None
):
    """
    Remove questions that have already been used
    or are not allowed at the selected difficulty.
    """

    used_ids = {
        str(question_id)
        for question_id in (used_question_ids or [])
    }

    allowed_difficulties = _get_allowed_difficulties(
        difficulty
    )

    available = []

    for question in questions or []:

        question_id = question.get("id")

        if question_id is None:
            continue

        if str(question_id) in used_ids:
            continue

        question_level = str(
            question.get("difficulty", "easy")
        ).lower()

        if question_level not in allowed_difficulties:
            continue

        available.append(question)

    return available


# --------------------------------------------------
# QUESTION RANKING
# --------------------------------------------------

def _rank_questions(candidates, questions):
    """
    Rank questions by how evenly they divide
    the remaining candidate characters.

    Higher scores indicate better-balanced questions.
    """

    if not candidates or not questions:
        return []

    ranked = []

    total = len(candidates)

    for question in questions:

        yes_count = sum(
            1
            for character in candidates
            if evaluate_question(character, question)
        )

        no_count = total - yes_count

        # The smaller group determines the score.
        score = min(yes_count, no_count)

        # Ignore questions that do not eliminate
        # any candidates.
        if score == 0:
            continue

        ranked.append({
            "question": question,
            "score": score,
            "yes_count": yes_count,
            "no_count": no_count,
            "balance_ratio": score / total
        })

    # Sort by balance, best first.
    ranked.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    # Randomize questions with identical scores.
    randomized = []
    index = 0

    while index < len(ranked):

        current_score = ranked[index]["score"]
        group = []

        while (
            index < len(ranked)
            and ranked[index]["score"] == current_score
        ):
            group.append(ranked[index])
            index += 1

        random.shuffle(group)
        randomized.extend(group)

    return randomized


# --------------------------------------------------
# SMART SUGGESTIONS
# --------------------------------------------------

def get_suggested_questions(
    candidates,
    questions,
    used_question_ids,
    difficulty=None,
    limit=3
):
    """
    Return the best available question suggestions.

    Selection rules:

    1. Prefer balanced questions.
    2. Exclude extremely rare questions when
       better-balanced alternatives exist.
    3. Avoid questions already used.
    4. Respect the selected difficulty.
    5. Return fewer than three rather than filling
       suggestions with useless or extremely rare clues.
    """

    if not candidates or not questions or limit <= 0:
        return []

    available = _get_available_questions(
        questions,
        used_question_ids,
        difficulty
    )

    ranked = _rank_questions(
        candidates,
        available
    )

    if not ranked:
        return []

    total = len(candidates)

    # A question should ideally split off at least
    # 15% of the remaining candidates.
    #
    # Example:
    # 35 candidates -> minimum group size of 6.
    # 20 candidates -> minimum group size of 3.
    # 5 candidates  -> minimum group size of 1.
    minimum_balanced_group = max(
        1,
        math.ceil(total * 0.15)
    )

    balanced_questions = [
        item
        for item in ranked
        if item["score"] >= minimum_balanced_group
    ]

    # If enough balanced questions exist, use only them.
    if len(balanced_questions) >= limit:
        selected = balanced_questions[:limit]

    else:
        # If fewer than three balanced questions exist,
        # use moderately useful questions as backups.
        #
        # Never use a 1-vs-many question merely to fill
        # an empty suggestion slot.
        selected = balanced_questions.copy()

        moderate_questions = [
            item
            for item in ranked
            if (
                item["score"] >= 2
                and item not in selected
            )
        ]

        for item in moderate_questions:
            if len(selected) >= limit:
                break

            selected.append(item)

    return [
        item["question"]
        for item in selected
    ]


# --------------------------------------------------
# COMPUTER QUESTION SELECTION
# --------------------------------------------------

def choose_best_question(
    candidates,
    questions,
    used_question_ids,
    difficulty=None
):
    """
    Choose the best question for the computer opponent.

    Uses the same balanced-question logic as the
    player's smart suggestions.
    """

    suggestions = get_suggested_questions(
        candidates=candidates,
        questions=questions,
        used_question_ids=used_question_ids,
        difficulty=difficulty,
        limit=1
    )

    if not suggestions:
        return None

    return suggestions[0]


# --------------------------------------------------
# COMPUTER CHARACTER GUESS
# --------------------------------------------------

def computer_guess(candidates):
    """
    Select a possible character for the computer's guess.

    Returns None when no candidates remain.
    """

    if not candidates:
        return None

    return random.choice(candidates)
