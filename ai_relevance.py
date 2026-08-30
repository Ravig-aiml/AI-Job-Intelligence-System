import csv
import re
from pathlib import Path


INPUT_FILE = Path("data/raw/fresh_jobs.csv")
OUTPUT_FILE = Path("data/processed/relevant_ai_jobs.csv")


# ============================================================
# AI ENGINEER DEMO
# AI RELEVANCE FILTER
# ============================================================

print("=" * 60)
print("AI ENGINEER DEMO")
print("AI Relevance Filter")
print("=" * 60)


# Strong signals that the actual job is AI/ML focused
STRONG_KEYWORDS = [
    "ai engineer",
    "artificial intelligence engineer",
    "machine learning engineer",
    "ml engineer",
    "machine learning scientist",
    "ml scientist",
    "ai scientist",
    "ai researcher",
    "machine learning researcher",
    "machine learning",
    "deep learning",
    "computer vision",
    "natural language processing",
    "nlp engineer",
    "llm engineer",
    "large language model",
    "generative ai",
    "genai",
    "generative artificial intelligence",
    "reinforcement learning",
    "mlops",
    "ml platform",
    "machine learning platform",
    "ai platform",
    "ai agent",
    "ai agents",
    "agentic ai",
    "agentic systems",
    "ai model",
    "foundation model",
    "neural network",
    "deep neural",
    "transformer model",
]


# Supporting technical signals
SUPPORTING_KEYWORDS = [
    "pytorch",
    "tensorflow",
    "keras",
    "scikit-learn",
    "hugging face",
    "huggingface",
    "cuda",
    "computer vision",
    "nlp",
    "model training",
    "model inference",
    "model deployment",
    "model evaluation",
    "feature engineering",
    "data science",
    "data scientist",
    "predictive modeling",
    "recommendation system",
    "recommendation systems",
    "embeddings",
    "vector database",
    "rag",
    "retrieval augmented generation",
    "prompt engineering",
    "fine-tuning",
    "reinforcement learning",
]


# Roles that should normally NOT be classified as AI engineering
NON_AI_ROLE_PATTERNS = [
    "account executive",
    "account manager",
    "sales representative",
    "sales manager",
    "business development",
    "customer success",
    "customer support",
    "marketing manager",
    "marketing specialist",
    "content manager",
    "content writer",
    "social media",
    "recruiter",
    "recruiting",
    "human resources",
    "hr operations",
    "finance",
    "accounting",
    "legal",
    "lawyer",
    "operations manager",
    "program assistant",
    "administrative",
    "designer",
    "graphic designer",
    "paid social",
    "seo manager",
]


def normalize(text):
    """Normalize text for matching."""
    text = str(text or "").lower()

    text = text.replace("&", " and ")

    text = re.sub(r"[^a-z0-9+#.\- ]+", " ", text)

    text = re.sub(r"\s+", " ", text)

    return text.strip()


def contains_keyword(text, keyword):
    """Safe keyword matching."""
    keyword = normalize(keyword)

    if not keyword:
        return False

    return keyword in text


def calculate_score(job):
    """
    Calculate AI relevance score.

    Higher score = stronger evidence that this is an actual
    AI/ML/Data technical role.
    """

    title = normalize(job.get("title", ""))
    description = normalize(job.get("description", ""))
    category = normalize(job.get("category", ""))

    combined = f"{title} {category} {description}"

    score = 0
    reasons = []

    # --------------------------------------------------------
    # Strong AI keywords
    # --------------------------------------------------------

    for keyword in STRONG_KEYWORDS:

        if contains_keyword(title, keyword):
            score += 8

            reasons.append(
                f"title:{keyword}"
            )

        elif contains_keyword(category, keyword):
            score += 6

            reasons.append(
                f"category:{keyword}"
            )

        elif contains_keyword(description, keyword):
            score += 3

            reasons.append(
                f"description:{keyword}"
            )

    # --------------------------------------------------------
    # Supporting technical keywords
    # --------------------------------------------------------

    supporting_found = set()

    for keyword in SUPPORTING_KEYWORDS:

        if contains_keyword(combined, keyword):

            supporting_found.add(keyword)

    score += min(
        len(supporting_found) * 2,
        14
    )

    for keyword in sorted(supporting_found):
        reasons.append(
            f"technical:{keyword}"
        )

    # --------------------------------------------------------
    # Strong title signals
    # --------------------------------------------------------

    ai_title_patterns = [
        "ai ",
        " ai",
        "machine learning",
        "ml engineer",
        "ml scientist",
        "data scientist",
        "data science",
        "deep learning",
        "computer vision",
        "nlp",
        "llm",
        "research scientist",
        "research engineer",
    ]

    title_signal = False

    for pattern in ai_title_patterns:

        if pattern in title:

            title_signal = True
            score += 10

            reasons.append(
                f"ai_title:{pattern.strip()}"
            )

            break

    # --------------------------------------------------------
    # Non-AI role penalty
    # --------------------------------------------------------

    non_ai_match = None

    for pattern in NON_AI_ROLE_PATTERNS:

        if pattern in title:

            non_ai_match = pattern
            score -= 20

            reasons.append(
                f"non_ai_title:{pattern}"
            )

            break

    # --------------------------------------------------------
    # Technical role bonus
    # --------------------------------------------------------

    technical_terms = [
        "engineer",
        "developer",
        "scientist",
        "researcher",
        "research engineer",
        "architect",
        "mlops",
        "machine learning",
    ]

    technical_title = any(
        term in title
        for term in technical_terms
    )

    if technical_title:
        score += 5
        reasons.append("technical_role_title")

    # --------------------------------------------------------
    # Final classification
    # --------------------------------------------------------

    # Very strong technical AI title
    if title_signal and technical_title and score >= 12:
        relevant = True

    # Strong overall evidence
    elif score >= 15:
        relevant = True

    else:
        relevant = False

    # Prevent obvious business/support roles from slipping through
    if non_ai_match and not technical_title:
        relevant = False

    return score, relevant, reasons


def main():

    if not INPUT_FILE.exists():

        print()
        print("ERROR:")
        print(f"Input file not found: {INPUT_FILE}")
        print()
        print("Run jobs.py first.")
        return

    # --------------------------------------------------------
    # Read fresh jobs
    # --------------------------------------------------------

    with open(
        INPUT_FILE,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        rows = list(
            csv.DictReader(file)
        )

    print()
    print(f"Fresh jobs loaded: {len(rows)}")

    relevant_jobs = []

    rejected = 0

    # --------------------------------------------------------
    # Score jobs
    # --------------------------------------------------------

    print()
    print("Evaluating AI relevance...")

    for index, job in enumerate(rows, start=1):

        score, relevant, reasons = calculate_score(job)

        job["ai_relevance_score"] = str(score)

        job["ai_relevance"] = (
            "RELEVANT"
            if relevant
            else "NOT_RELEVANT"
        )

        job["ai_relevance_reason"] = (
            "; ".join(reasons[:12])
        )

        if relevant:

            relevant_jobs.append(job)

            print(
                f"[{index}/{len(rows)}] "
                f"RELEVANT | "
                f"Score: {score:>3} | "
                f"{job.get('title', '')}"
            )

        else:

            rejected += 1

    # --------------------------------------------------------
    # Create output directory
    # --------------------------------------------------------

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # --------------------------------------------------------
    # Save results
    # --------------------------------------------------------

    fields = [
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

        for job in relevant_jobs:

            writer.writerow(job)

    # --------------------------------------------------------
    # Final report
    # --------------------------------------------------------

    print()
    print("=" * 60)
    print("AI RELEVANCE FILTER COMPLETED")
    print("=" * 60)

    print(
        f"Fresh jobs analyzed: {len(rows)}"
    )

    print(
        f"Relevant AI/ML jobs: {len(relevant_jobs)}"
    )

    print(
        f"Rejected jobs: {rejected}"
    )

    print(
        f"Output: {OUTPUT_FILE}"
    )

    print("=" * 60)


if __name__ == "__main__":
    main()