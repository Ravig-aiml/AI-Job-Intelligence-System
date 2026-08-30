import csv
from pathlib import Path


INPUT_FILE = Path("data/processed/ranked_ai_jobs.csv")
OUTPUT_FILE = Path("data/processed/ai_job_recommendations.csv")


# ============================================================
# AI ENGINEER DEMO
# AI JOB RECOMMENDATION ENGINE
# ============================================================

print("=" * 60)
print("AI ENGINEER DEMO")
print("AI Job Recommendation Engine")
print("=" * 60)


def number(value):
    """Safely convert a value to float."""
    try:
        return float(value or 0)
    except (ValueError, TypeError):
        return 0.0


def build_reason(job):
    """
    Create a human-readable explanation for the recommendation.
    """

    reasons = []

    technical = number(job.get("technical_score"))
    freshness = number(job.get("freshness_score"))
    experience = number(job.get("experience_score"))
    role_quality = number(job.get("role_quality_score"))
    application = number(job.get("application_score"))

    title = str(job.get("title") or "").lower()

    # Technical strength
    if technical >= 25:
        reasons.append(
            "strong AI/ML technical relevance"
        )
    elif technical >= 15:
        reasons.append(
            "good technical AI/ML relevance"
        )
    else:
        reasons.append(
            "some AI/ML relevance"
        )

    # Freshness
    if freshness >= 18:
        reasons.append(
            "very recently posted"
        )
    elif freshness >= 12:
        reasons.append(
            "recently posted"
        )
    elif freshness >= 10:
        reasons.append(
            "posted within the freshness window"
        )

    # Entry-level suitability
    if experience >= 15:
        reasons.append(
            "good entry-level/new-graduate signals"
        )
    elif experience >= 8:
        reasons.append(
            "some early-career suitability"
        )

    # Role quality
    if role_quality >= 12:
        reasons.append(
            "strong technical role"
        )
    elif role_quality >= 7:
        reasons.append(
            "technical role"
        )

    # Application
    if application >= 10:
        reasons.append(
            "direct application link available"
        )

    # Special title signals
    if (
        "machine learning" in title
        or "ml " in title
        or "ai engineer" in title
        or "artificial intelligence" in title
    ):
        reasons.append(
            "title directly matches AI/ML"
        )

    if "new grad" in title:
        reasons.append(
            "explicitly targets new graduates"
        )

    if "intern" in title or "internship" in title:
        reasons.append(
            "internship opportunity"
        )

    return "; ".join(reasons)


def recommendation_level(score):
    """Convert score into an easy recommendation label."""

    if score >= 85:
        return "EXCELLENT MATCH"

    if score >= 75:
        return "STRONG MATCH"

    if score >= 65:
        return "GOOD MATCH"

    if score >= 50:
        return "POSSIBLE MATCH"

    return "LOW PRIORITY"


def main():

    # --------------------------------------------------------
    # Check input
    # --------------------------------------------------------

    if not INPUT_FILE.exists():

        print()
        print("ERROR: Ranked jobs file not found.")
        print(f"Expected: {INPUT_FILE}")
        print()
        print(
            "Run the job ranking engine first:"
        )
        print(
            "python src/processors/job_ranker.py"
        )

        return

    # --------------------------------------------------------
    # Load ranked jobs
    # --------------------------------------------------------

    with open(
        INPUT_FILE,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        jobs = list(
            csv.DictReader(file)
        )

    print()
    print(
        f"Ranked jobs loaded: {len(jobs)}"
    )

    if not jobs:

        print("No ranked jobs available.")
        return

    # --------------------------------------------------------
    # Generate recommendations
    # --------------------------------------------------------

    recommendations = []

    for job in jobs:

        score = number(
            job.get("final_score")
        )

        reason = build_reason(job)

        level = recommendation_level(
            score
        )

        recommendation = {
            "recommendation_rank":
                job.get("rank"),

            "title":
                job.get("title", ""),

            "company":
                job.get("company", ""),

            "source":
                job.get("source", ""),

            "location":
                job.get("location", ""),

            "date":
                job.get("date", ""),

            "final_score":
                round(score, 2),

            "recommendation":
                level,

            "why_recommended":
                reason,

            "technical_score":
                job.get("technical_score", 0),

            "freshness_score":
                job.get("freshness_score", 0),

            "experience_score":
                job.get("experience_score", 0),

            "role_quality_score":
                job.get("role_quality_score", 0),

            "application_score":
                job.get("application_score", 0),

            "url":
                job.get("url", ""),
        }

        recommendations.append(
            recommendation
        )

    # --------------------------------------------------------
    # Sort again by final score
    # --------------------------------------------------------

    recommendations.sort(
        key=lambda x: number(
            x["final_score"]
        ),
        reverse=True
    )

    # --------------------------------------------------------
    # Re-number recommendations
    # --------------------------------------------------------

    for index, job in enumerate(
        recommendations,
        start=1
    ):
        job["recommendation_rank"] = index

    # --------------------------------------------------------
    # Create output directory
    # --------------------------------------------------------

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # --------------------------------------------------------
    # Save recommendation file
    # --------------------------------------------------------

    fields = [
        "recommendation_rank",
        "title",
        "company",
        "source",
        "location",
        "date",
        "final_score",
        "recommendation",
        "why_recommended",
        "technical_score",
        "freshness_score",
        "experience_score",
        "role_quality_score",
        "application_score",
        "url",
    ]

    with open(
        OUTPUT_FILE,
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields,
            extrasaction="ignore"
        )

        writer.writeheader()

        for job in recommendations:

            writer.writerow(job)

    # --------------------------------------------------------
    # Display recommendations
    # --------------------------------------------------------

    print()
    print("=" * 60)
    print("TOP AI JOB RECOMMENDATIONS")
    print("=" * 60)

    for job in recommendations:

        print()
        print(
            f"#{job['recommendation_rank']} "
            f"| {job['final_score']}/100 "
            f"| {job['recommendation']}"
        )

        print(
            f"Job: {job['title']}"
        )

        if job["company"]:
            print(
                f"Company: {job['company']}"
            )

        print(
            f"Source: {job['source']}"
        )

        print(
            f"Why: {job['why_recommended']}"
        )

        if job["url"]:
            print(
                f"Apply: {job['url']}"
            )

    # --------------------------------------------------------
    # Final summary
    # --------------------------------------------------------

    print()
    print("=" * 60)
    print("RECOMMENDATION ENGINE COMPLETED")
    print("=" * 60)

    print(
        f"Recommendations generated: "
        f"{len(recommendations)}"
    )

    print(
        f"Top recommendation: "
        f"{recommendations[0]['title']}"
    )

    print(
        f"Top score: "
        f"{recommendations[0]['final_score']}/100"
    )

    print(
        f"Output: {OUTPUT_FILE}"
    )

    print("=" * 60)


if __name__ == "__main__":
    main()