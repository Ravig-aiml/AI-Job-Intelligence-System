import csv
import re
from pathlib import Path
from datetime import datetime, timezone


INPUT_FILE = Path("data/processed/relevant_ai_jobs.csv")
OUTPUT_FILE = Path("data/processed/ranked_ai_jobs.csv")


# ============================================================
# AI ENGINEER DEMO
# JOB RANKING ENGINE
# ============================================================

print("=" * 60)
print("AI ENGINEER DEMO")
print("AI Job Ranking Engine")
print("=" * 60)


def normalize(text):
    """Convert text into simple lowercase searchable text."""
    text = str(text or "").lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def parse_date(value):
    """Convert ISO date into UTC datetime."""
    if not value:
        return None

    try:
        value = value.strip()

        if value.endswith("Z"):
            value = value[:-1] + "+00:00"

        dt = datetime.fromisoformat(value)

        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)

        return dt.astimezone(timezone.utc)

    except Exception:
        return None


def freshness_score(date_value):
    """
    Newer jobs receive a higher score.
    Maximum = 20 points.
    """

    dt = parse_date(date_value)

    if dt is None:
        return 0

    now = datetime.now(timezone.utc)

    age_hours = (
        now - dt
    ).total_seconds() / 3600

    if age_hours < 2:
        return 20

    if age_hours < 6:
        return 18

    if age_hours < 12:
        return 15

    if age_hours < 18:
        return 12

    if age_hours < 24:
        return 10

    return 5


def technical_score(job):
    """
    Score technical AI/ML relevance.
    Maximum = 30 points.
    """

    title = normalize(job.get("title"))
    description = normalize(job.get("description"))

    score = 0

    # Very strong technical signals
    strong_terms = [
        "machine learning",
        "ml engineer",
        "ai engineer",
        "artificial intelligence engineer",
        "deep learning",
        "llm engineer",
        "generative ai",
        "computer vision",
        "natural language processing",
        "nlp engineer",
        "mlops",
        "ai agent",
        "ai agents",
        "agentic ai",
    ]

    for term in strong_terms:

        if term in title:
            score += 8

        elif term in description:
            score += 3

    # Supporting technical skills
    technical_terms = [
        "python",
        "pytorch",
        "tensorflow",
        "scikit-learn",
        "hugging face",
        "transformers",
        "cuda",
        "model training",
        "model inference",
        "model deployment",
        "fine-tuning",
        "embeddings",
        "rag",
        "vector database",
        "reinforcement learning",
    ]

    found = 0

    for term in technical_terms:

        if term in description or term in title:
            found += 1

    score += min(found * 2, 14)

    return min(score, 30)


def experience_score(job):
    """
    Estimate suitability for students/new graduates.
    Maximum = 20 points.
    """

    title = normalize(job.get("title"))
    description = normalize(job.get("description"))

    combined = f"{title} {description}"

    score = 0

    # Positive signals
    positive_terms = [
        "new grad",
        "new graduate",
        "graduate",
        "entry level",
        "entry-level",
        "junior",
        "intern",
        "internship",
        "early career",
        "campus",
        "university",
    ]

    for term in positive_terms:

        if term in combined:
            score += 5

    # Seniority penalties
    senior_terms = [
        "senior",
        "staff",
        "principal",
        "director",
        "vice president",
        "vp ",
        "head of",
        "lead",
    ]

    for term in senior_terms:

        if term in title:
            score -= 6

    return max(0, min(score, 20))


def role_quality_score(job):
    """
    Score the quality of the actual AI/technical role.
    Maximum = 15 points.
    """

    title = normalize(job.get("title"))
    description = normalize(job.get("description"))

    score = 0

    technical_roles = [
        "engineer",
        "developer",
        "scientist",
        "researcher",
        "architect",
        "machine learning",
        "data scientist",
        "ai engineer",
        "software engineer",
    ]

    for term in technical_roles:

        if term in title:
            score += 5

    # Technical responsibility signals
    responsibility_terms = [
        "develop",
        "build",
        "design",
        "train",
        "deploy",
        "evaluate",
        "models",
        "machine learning",
        "artificial intelligence",
        "data science",
    ]

    found = 0

    for term in responsibility_terms:

        if term in description:
            found += 1

    score += min(found, 5)

    return min(score, 15)


def application_score(job):
    """
    Check whether a usable job URL exists.
    Maximum = 10 points.
    """

    url = str(job.get("url") or "").strip()

    if not url:
        return 0

    if url.startswith("http://") or url.startswith("https://"):
        return 10

    return 0


def calculate_rank(job):
    """
    Calculate the final ranking score.

    Total possible:
        Freshness       20
        Technical       30
        Experience      20
        Role quality    15
        Application     10
        AI relevance     5
        ------------------
        Maximum         100
    """

    freshness = freshness_score(
        job.get("date")
    )

    technical = technical_score(job)

    experience = experience_score(job)

    role_quality = role_quality_score(job)

    application = application_score(job)

    # Existing relevance score from previous stage
    try:
        relevance = float(
            job.get("ai_relevance_score") or 0
        )
    except Exception:
        relevance = 0

    relevance_points = min(
        max(relevance / 10, 0),
        5
    )

    final_score = (
        freshness
        + technical
        + experience
        + role_quality
        + application
        + relevance_points
    )

    return {
        "freshness_score": round(freshness, 2),
        "technical_score": round(technical, 2),
        "experience_score": round(experience, 2),
        "role_quality_score": round(role_quality, 2),
        "application_score": round(application, 2),
        "relevance_points": round(relevance_points, 2),
        "final_score": round(final_score, 2),
    }


def main():

    if not INPUT_FILE.exists():

        print()
        print("ERROR: Input file not found.")
        print(f"Expected: {INPUT_FILE}")
        print()
        print("Run the AI relevance filter first.")
        return

    # --------------------------------------------------------
    # Load data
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
    print(f"Relevant AI jobs loaded: {len(jobs)}")

    if not jobs:

        print("No jobs available for ranking.")
        return

    # --------------------------------------------------------
    # Calculate ranking
    # --------------------------------------------------------

    print()
    print("Calculating job ranking...")

    ranked_jobs = []

    for job in jobs:

        scores = calculate_rank(job)

        job.update({
            "freshness_score": scores["freshness_score"],
            "technical_score": scores["technical_score"],
            "experience_score": scores["experience_score"],
            "role_quality_score": scores["role_quality_score"],
            "application_score": scores["application_score"],
            "relevance_points": scores["relevance_points"],
            "final_score": scores["final_score"],
        })

        ranked_jobs.append(job)

    # --------------------------------------------------------
    # Sort highest score first
    # --------------------------------------------------------

    ranked_jobs.sort(
        key=lambda x: float(
            x.get("final_score", 0)
        ),
        reverse=True
    )

    # --------------------------------------------------------
    # Add rank
    # --------------------------------------------------------

    for index, job in enumerate(
        ranked_jobs,
        start=1
    ):
        job["rank"] = index

    # --------------------------------------------------------
    # Create output directory
    # --------------------------------------------------------

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # --------------------------------------------------------
    # Save ranked jobs
    # --------------------------------------------------------

    fields = [
        "rank",
        "source",
        "title",
        "company",
        "location",
        "url",
        "date",
        "description",
        "ai_relevance_score",
        "ai_relevance",
        "ai_relevance_reason",
        "freshness_score",
        "technical_score",
        "experience_score",
        "role_quality_score",
        "application_score",
        "relevance_points",
        "final_score",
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

        for job in ranked_jobs:
            writer.writerow(job)

    # --------------------------------------------------------
    # Display ranking
    # --------------------------------------------------------

    print()
    print("=" * 60)
    print("TOP AI JOBS")
    print("=" * 60)

    for job in ranked_jobs:

        print(
            f"#{job['rank']} | "
            f"Score: {job['final_score']} | "
            f"{job.get('title', '')} | "
            f"{job.get('source', '')}"
        )

    # --------------------------------------------------------
    # Final report
    # --------------------------------------------------------

    print()
    print("=" * 60)
    print("JOB RANKING COMPLETED")
    print("=" * 60)

    print(
        f"Jobs ranked: {len(ranked_jobs)}"
    )

    print(
        f"Highest score: "
        f"{ranked_jobs[0]['final_score']}"
    )

    print(
        f"Output: {OUTPUT_FILE}"
    )

    print("=" * 60)


if __name__ == "__main__":
    main()