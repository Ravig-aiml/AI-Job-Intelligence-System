import csv
import re
from pathlib import Path


INPUT_FILE = Path("data/processed/relevant_ai_jobs.csv")
OUTPUT_FILE = Path("data/processed/ranked_ai_jobs.csv")


print("=" * 60)
print("AI ENGINEER DEMO")
print("Improved AI Job Ranking Engine")
print("=" * 60)


# ============================================================
# SCORE HELPERS
# ============================================================

def text(job):
    parts = [
        job.get("title", ""),
        job.get("description", ""),
        job.get("company", ""),
    ]

    return " ".join(str(x or "") for x in parts).lower()


def contains_any(value, words):
    return any(word in value for word in words)


# ============================================================
# TECHNICAL RELEVANCE
# Maximum: 35 points
# ============================================================

def technical_score(job):

    title = str(job.get("title", "")).lower()
    full = text(job)

    score = 0

    # Strong AI/ML title matches
    if "machine learning" in title:
        score += 18

    if "artificial intelligence" in title:
        score += 18

    if "ai engineer" in title:
        score += 20

    if "machine learning engineer" in title:
        score += 20

    if "ml engineer" in title:
        score += 20

    # Strong technical areas
    if "llm" in full:
        score += 7

    if "generative ai" in full:
        score += 7

    if "deep learning" in full:
        score += 6

    if "computer vision" in full:
        score += 6

    if "natural language processing" in full or "nlp" in full:
        score += 6

    if "pytorch" in full:
        score += 4

    if "tensorflow" in full:
        score += 4

    if "transformers" in full:
        score += 4

    if "python" in full:
        score += 3

    if "hugging face" in full:
        score += 4

    if "ai agent" in full or "agentic ai" in full:
        score += 7

    if "reinforcement learning" in full:
        score += 5

    if "data science" in title:
        score += 10

    if "data scientist" in title:
        score += 10

    # Software engineering + AI
    if "software engineer" in title:

        if contains_any(
            full,
            [
                "machine learning",
                "artificial intelligence",
                "ai ",
                "llm",
                "generative ai",
                "ai agent",
                "machine learning platform",
            ],
        ):
            score += 12

    return min(score, 35)


# ============================================================
# EXPERIENCE / STUDENT SUITABILITY
# Maximum: 25 points
# ============================================================

def experience_score(job):

    title = str(job.get("title", "")).lower()
    full = text(job)

    score = 0

    # Strong positive signals
    if "new grad" in title:
        score += 25

    elif "new graduate" in title:
        score += 25

    elif "graduate" in title:
        score += 18

    elif "entry level" in title:
        score += 22

    elif "entry-level" in title:
        score += 22

    elif "intern" in title:
        score += 25

    elif "internship" in title:
        score += 25

    elif "junior" in title:
        score += 18

    elif "associate" in title:
        score += 12

    # Early career phrases in description
    if "0-2 years" in full:
        score += 10

    if "0–2 years" in full:
        score += 10

    if "0-1 years" in full:
        score += 10

    if "recent graduate" in full:
        score += 12

    if "early career" in full:
        score += 8

    # Experience penalties
    if "senior" in title:
        score -= 15

    if "sr." in title:
        score -= 15

    if "staff" in title:
        score -= 20

    if "principal" in title:
        score -= 22

    if "lead" in title:
        score -= 18

    if "director" in title:
        score -= 25

    if "head of" in title:
        score -= 25

    if "vp" in title:
        score -= 25

    if "vice president" in title:
        score -= 25

    # Years of experience
    experience_patterns = [
        r"(\d+)\+?\s*years?\s+of\s+experience",
        r"(\d+)\+?\s*years?\s+experience",
    ]

    for pattern in experience_patterns:

        matches = re.findall(
            pattern,
            full
        )

        if matches:

            try:
                years = max(
                    int(x)
                    for x in matches
                )

                if years >= 7:
                    score -= 20

                elif years >= 5:
                    score -= 15

                elif years >= 3:
                    score -= 8

            except ValueError:
                pass

            break

    return max(0, min(score, 25))


# ============================================================
# ROLE QUALITY
# Maximum: 20 points
# ============================================================

def role_quality_score(job):

    title = str(job.get("title", "")).lower()

    score = 0

    # Highly relevant technical roles
    if "ai engineer" in title:
        score += 20

    elif "machine learning engineer" in title:
        score += 20

    elif "ml engineer" in title:
        score += 20

    elif "software engineer" in title:
        score += 17

    elif "data scientist" in title:
        score += 16

    elif "data engineer" in title:
        score += 13

    elif "research scientist" in title:
        score += 15

    elif "research engineer" in title:
        score += 16

    elif "ai researcher" in title:
        score += 18

    else:
        score += 5

    # Non-technical/business roles
    business_roles = [
        "marketing",
        "sales",
        "account executive",
        "business development",
        "customer success",
        "finance",
        "financial operations",
        "communications",
        "hr ",
        "human resources",
        "recruiter",
        "operations manager",
        "program manager",
        "product marketing",
    ]

    if contains_any(title, business_roles):
        score -= 12

    return max(0, min(score, 20))


# ============================================================
# FRESHNESS
# Maximum: 10 points
# ============================================================

def freshness_score(job):

    date_value = str(
        job.get("date", "")
    )

    # All jobs reaching this stage are already
    # within the 24-hour freshness window.

    if not date_value:
        return 3

    # Fresh jobs get strong score
    return 10


# ============================================================
# APPLICATION QUALITY
# Maximum: 10 points
# ============================================================

def application_score(job):

    url = str(
        job.get("url", "")
    ).strip()

    if url.startswith("http"):
        return 10

    return 0


# ============================================================
# FINAL SCORE
# Maximum theoretical: 100
# ============================================================

def calculate_score(job):

    technical = technical_score(job)

    experience = experience_score(job)

    role_quality = role_quality_score(job)

    freshness = freshness_score(job)

    application = application_score(job)

    total = (
        technical
        + experience
        + role_quality
        + freshness
        + application
    )

    return {
        "technical_score": technical,
        "experience_score": experience,
        "role_quality_score": role_quality,
        "freshness_score": freshness,
        "application_score": application,
        "final_score": round(
            min(total, 100),
            1
        ),
    }


# ============================================================
# DUPLICATE REMOVAL
# ============================================================

def remove_duplicates(jobs):

    seen = set()

    unique = []

    for job in jobs:

        title = str(
            job.get("title", "")
        ).strip().lower()

        company = str(
            job.get("company", "")
        ).strip().lower()

        url = str(
            job.get("url", "")
        ).strip().lower()

        key = (
            url
            if url
            else f"{title}|{company}"
        )

        if key in seen:
            continue

        seen.add(key)
        unique.append(job)

    return unique


# ============================================================
# MAIN
# ============================================================

def main():

    if not INPUT_FILE.exists():

        print()
        print(
            "ERROR: Input file not found:"
        )
        print(INPUT_FILE)
        print()

        return

    # --------------------------------------------------------
    # Load relevant jobs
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
        f"Relevant jobs loaded: {len(jobs)}"
    )

    # --------------------------------------------------------
    # Remove duplicates
    # --------------------------------------------------------

    jobs = remove_duplicates(jobs)

    print(
        f"Unique jobs: {len(jobs)}"
    )

    # --------------------------------------------------------
    # Calculate scores
    # --------------------------------------------------------

    ranked_jobs = []

    for job in jobs:

        scores = calculate_score(job)

        result = dict(job)

        result.update(scores)

        ranked_jobs.append(result)

    # --------------------------------------------------------
    # Sort highest score first
    # --------------------------------------------------------

    ranked_jobs.sort(
        key=lambda x: float(
            x["final_score"]
        ),
        reverse=True
    )

    # --------------------------------------------------------
    # Assign ranks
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
    # Determine fields
    # --------------------------------------------------------

    if ranked_jobs:

        fields = list(
            ranked_jobs[0].keys()
        )

    else:

        fields = [
            "rank",
            "title",
            "company",
            "source",
            "location",
            "date",
            "url",
            "technical_score",
            "experience_score",
            "role_quality_score",
            "freshness_score",
            "application_score",
            "final_score",
        ]

    # --------------------------------------------------------
    # Save CSV
    # --------------------------------------------------------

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

        writer.writerows(
            ranked_jobs
        )

    # --------------------------------------------------------
    # Display results
    # --------------------------------------------------------

    print()
    print("=" * 60)
    print("RANKED AI JOBS")
    print("=" * 60)

    for job in ranked_jobs:

        print(
            f"#{job['rank']} | "
            f"{job['final_score']}/100 | "
            f"{job.get('title', '')}"
        )

        print(
            f"    Company: "
            f"{job.get('company', '')}"
        )

        print(
            f"    Technical: "
            f"{job['technical_score']} | "
            f"Experience: "
            f"{job['experience_score']} | "
            f"Role: "
            f"{job['role_quality_score']} | "
            f"Freshness: "
            f"{job['freshness_score']} | "
            f"Application: "
            f"{job['application_score']}"
        )

    # --------------------------------------------------------
    # Summary
    # --------------------------------------------------------

    print()
    print("=" * 60)
    print("JOB RANKING COMPLETED")
    print("=" * 60)

    print(
        f"Jobs ranked: {len(ranked_jobs)}"
    )

    if ranked_jobs:

        print(
            f"Highest score: "
            f"{ranked_jobs[0]['final_score']}"
        )

        print(
            f"Top job: "
            f"{ranked_jobs[0]['title']}"
        )

    print(
        f"Output: {OUTPUT_FILE}"
    )

    print("=" * 60)


if __name__ == "__main__":
    main()