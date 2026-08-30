"""
Personalized Job Ranking Engine
--------------------------------
Combines the existing AI job score with the
candidate-job compatibility score.
"""


def calculate_personalized_score(
    original_ai_score,
    candidate_match_score,
):
    """
    Calculate final personalized job score.

    Weighting:
        60% = original AI job relevance
        40% = candidate compatibility
    """

    try:
        original_ai_score = float(original_ai_score)
    except (TypeError, ValueError):
        original_ai_score = 0.0

    try:
        candidate_match_score = float(candidate_match_score)
    except (TypeError, ValueError):
        candidate_match_score = 0.0

    original_ai_score = max(
        0,
        min(100, original_ai_score)
    )

    candidate_match_score = max(
        0,
        min(100, candidate_match_score)
    )

    personalized_score = (
        original_ai_score * 0.60
        + candidate_match_score * 0.40
    )

    return round(
        personalized_score,
        1
    )


def get_match_level(score):
    """
    Convert personalized score into a human-readable level.
    """

    score = float(score)

    if score >= 85:
        return "EXCELLENT MATCH"

    if score >= 70:
        return "STRONG MATCH"

    if score >= 55:
        return "GOOD MATCH"

    if score >= 40:
        return "MODERATE MATCH"

    return "LOW PRIORITY"


def rank_personalized_jobs(jobs):
    """
    Add personalized final scores and rank jobs.

    Expected columns:
        final_score
        candidate_match_score
    """

    if jobs is None or len(jobs) == 0:
        return jobs

    ranked_jobs = jobs.copy()

    # --------------------------------------------------------
    # Calculate personalized final score
    # --------------------------------------------------------

    ranked_jobs[
        "personalized_score"
    ] = ranked_jobs.apply(
        lambda row: calculate_personalized_score(
            row.get("final_score", 0),
            row.get("candidate_match_score", 0),
        ),
        axis=1,
    )

    # --------------------------------------------------------
    # Determine match level
    # --------------------------------------------------------

    ranked_jobs[
        "personalized_match"
    ] = ranked_jobs[
        "personalized_score"
    ].apply(
        get_match_level
    )

    # --------------------------------------------------------
    # Rank
    # --------------------------------------------------------

    ranked_jobs = ranked_jobs.sort_values(
        by=[
            "personalized_score",
            "candidate_match_score",
            "final_score",
        ],
        ascending=False,
    ).reset_index(
        drop=True
    )

    # --------------------------------------------------------
    # Create new personalized rank
    # --------------------------------------------------------

    ranked_jobs[
        "personalized_rank"
    ] = (
        ranked_jobs.index + 1
    )

    return ranked_jobs
