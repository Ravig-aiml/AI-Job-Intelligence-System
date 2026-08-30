import json
from datetime import datetime, timezone
from pathlib import Path


INPUT_FILE = Path(
    "data/processed/resolved_papers.json"
)

OUTPUT_FILE = Path(
    "data/processed/fresh_papers.json"
)


# Freshness limits in days
FRESH_DAYS = 90
AGING_DAYS = 365


def parse_date(date_text: str):
    """
    Convert an ISO date string into a datetime object.
    """

    if not date_text:
        return None

    try:
        # Handle timestamps ending with Z
        cleaned = date_text.strip()

        if cleaned.endswith("Z"):
            cleaned = cleaned[:-1] + "+00:00"

        date_value = datetime.fromisoformat(
            cleaned
        )

        # Make sure datetime is timezone-aware
        if date_value.tzinfo is None:
            date_value = date_value.replace(
                tzinfo=timezone.utc
            )

        return date_value

    except ValueError:
        return None


def calculate_age_days(date_value) -> int | None:
    """
    Calculate how many days old a record is.
    """

    if date_value is None:
        return None

    now = datetime.now(timezone.utc)

    difference = now - date_value

    return max(
        0,
        difference.days
    )


def get_freshness_status(age_days: int | None) -> str:
    """
    Convert age into a freshness category.
    """

    if age_days is None:
        return "unknown"

    if age_days <= FRESH_DAYS:
        return "fresh"

    if age_days <= AGING_DAYS:
        return "aging"

    return "stale"


def check_freshness(paper: dict) -> dict:
    """
    Add freshness information to one paper.
    """

    updated_date = parse_date(
        paper.get("updated", "")
    )

    published_date = parse_date(
        paper.get("published", "")
    )

    # Prefer updated date when available.
    reference_date = (
        updated_date
        or published_date
    )

    age_days = calculate_age_days(
        reference_date
    )

    status = get_freshness_status(
        age_days
    )

    result = dict(paper)

    result["freshness_status"] = status

    result["age_days"] = age_days

    result["freshness_reference_date"] = (
        reference_date.isoformat()
        if reference_date
        else None
    )

    return result


def load_papers() -> list[dict]:
    """
    Load resolved papers from JSON.
    """

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input file not found: {INPUT_FILE}"
        )

    with INPUT_FILE.open(
        "r",
        encoding="utf-8"
    ) as file:

        return json.load(file)


def save_papers(
    papers: list[dict]
) -> None:
    """
    Save freshness-checked papers.
    """

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with OUTPUT_FILE.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            papers,
            file,
            indent=2,
            ensure_ascii=False
        )


def print_summary(
    papers: list[dict]
) -> None:
    """
    Display freshness statistics.
    """

    fresh = 0
    aging = 0
    stale = 0
    unknown = 0

    for paper in papers:

        status = paper.get(
            "freshness_status"
        )

        if status == "fresh":
            fresh += 1

        elif status == "aging":
            aging += 1

        elif status == "stale":
            stale += 1

        else:
            unknown += 1

    print()
    print("Freshness summary:")
    print(
        f"Fresh  : {fresh}"
    )
    print(
        f"Aging  : {aging}"
    )
    print(
        f"Stale  : {stale}"
    )
    print(
        f"Unknown: {unknown}"
    )


def main() -> None:

    print("=" * 60)
    print("AI ENGINEER DEMO")
    print("Freshness Checker")
    print("=" * 60)

    print()
    print(
        f"Reading: {INPUT_FILE}"
    )

    papers = load_papers()

    print(
        f"Loaded {len(papers)} records."
    )

    # --------------------------------------------------------
    # Check freshness
    # --------------------------------------------------------

    checked_papers = []

    for paper in papers:

        checked = check_freshness(
            paper
        )

        checked_papers.append(
            checked
        )

    # --------------------------------------------------------
    # Save
    # --------------------------------------------------------

    save_papers(
        checked_papers
    )

    print_summary(
        checked_papers
    )

    print()
    print(
        f"Output: {OUTPUT_FILE}"
    )

    print()
    print(
        "Freshness checking completed successfully."
    )


if __name__ == "__main__":

    main()