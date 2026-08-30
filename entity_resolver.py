import json
import re
from pathlib import Path
from rapidfuzz.fuzz import ratio


INPUT_FILE = Path(
    "data/processed/extracted_papers.json"
)

OUTPUT_FILE = Path(
    "data/processed/resolved_papers.json"
)

SIMILARITY_THRESHOLD = 90


def normalize_text(text: str) -> str:
    """
    Normalize text for comparison.
    """

    if not text:
        return ""

    text = text.lower()

    text = re.sub(
        r"[^a-z0-9\s]",
        " ",
        text
    )

    text = " ".join(
        text.split()
    )

    return text


def are_same_entity(
    first: dict,
    second: dict,
) -> bool:
    """
    Determine whether two paper records
    represent the same research paper.
    """

    # --------------------------------------------------------
    # Strong match: same paper ID
    # --------------------------------------------------------

    first_id = first.get(
        "paper_id",
        ""
    ).strip()

    second_id = second.get(
        "paper_id",
        ""
    ).strip()

    if first_id and second_id:

        if first_id == second_id:
            return True

    # --------------------------------------------------------
    # Secondary match: highly similar titles
    # --------------------------------------------------------

    first_title = normalize_text(
        first.get("title", "")
    )

    second_title = normalize_text(
        second.get("title", "")
    )

    if not first_title or not second_title:
        return False

    similarity = ratio(
        first_title,
        second_title
    )

    return similarity >= SIMILARITY_THRESHOLD


def resolve_entities(
    papers: list[dict],
) -> list[dict]:
    """
    Remove duplicate research-paper records.
    """

    resolved = []

    for paper in papers:

        duplicate = False

        for existing in resolved:

            if are_same_entity(
                paper,
                existing
            ):
                duplicate = True
                break

        if not duplicate:
            resolved.append(paper)

    return resolved


def load_papers() -> list[dict]:
    """
    Load extracted research papers.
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
    Save resolved records.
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


def main() -> None:

    print("=" * 60)
    print("AI ENGINEER DEMO")
    print("Entity Resolution")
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
    # Resolve duplicates
    # --------------------------------------------------------

    resolved_papers = resolve_entities(
        papers
    )

    duplicates_removed = (
        len(papers)
        - len(resolved_papers)
    )

    # --------------------------------------------------------
    # Add resolution metadata
    # --------------------------------------------------------

    for paper in resolved_papers:

        paper[
            "entity_resolution_status"
        ] = "resolved"

    # --------------------------------------------------------
    # Save
    # --------------------------------------------------------

    save_papers(
        resolved_papers
    )

    print()
    print(
        f"Final records: "
        f"{len(resolved_papers)}"
    )

    print(
        f"Duplicates removed: "
        f"{duplicates_removed}"
    )

    print()
    print(
        f"Output: {OUTPUT_FILE}"
    )

    print()
    print(
        "Entity resolution completed successfully."
    )


if __name__ == "__main__":
    main()