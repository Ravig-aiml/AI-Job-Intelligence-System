import asyncio
import csv
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai


# ============================================================
# Configuration
# ============================================================

load_dotenv()

INPUT_FILE = Path(
    "data/raw/research_papers.csv"
)

OUTPUT_FILE = Path(
    "data/processed/extracted_papers.json"
)

GEMINI_API_KEY = os.getenv(
    "GEMINI_API_KEY"
)

MODEL_NAME = os.getenv(
    "GEMINI_MODEL",
    "gemini-2.5-flash"
)

MAX_TEXT_LENGTH = 6000
MAX_RETRIES = 4
INITIAL_RETRY_DELAY = 2


# ============================================================
# Gemini client
# ============================================================

if GEMINI_API_KEY:
    client = genai.Client(
        api_key=GEMINI_API_KEY
    )
else:
    client = None


# ============================================================
# Text utilities
# ============================================================

def clean_text(value: str) -> str:
    """Clean unnecessary whitespace."""

    if not value:
        return ""

    return " ".join(
        str(value).split()
    )


def truncate_text(
    text: str,
    max_length: int = MAX_TEXT_LENGTH
) -> str:
    """Limit text size."""

    if not text:
        return ""

    if len(text) <= max_length:
        return text

    return text[:max_length]


# ============================================================
# Normal extraction
# ============================================================

def deterministic_extract(
    row: dict
) -> dict:
    """
    Extract fields directly from the source record.
    """

    return {
        "paper_id": clean_text(
            row.get("paper_id", "")
        ),

        "title": clean_text(
            row.get("title", "")
        ),

        "authors": clean_text(
            row.get("authors", "")
        ),

        "abstract": clean_text(
            row.get("abstract", "")
        ),

        "published": clean_text(
            row.get("published", "")
        ),

        "updated": clean_text(
            row.get("updated", "")
        ),

        "source": clean_text(
            row.get("source", "")
        ),

        "source_url": clean_text(
            row.get("source_url", "")
        ),

        "collected_at": clean_text(
            row.get("collected_at", "")
        ),

        "extraction_status": "deterministic",

        "llm_fallback_used": False,
    }


# ============================================================
# Prepare Gemini prompt
# ============================================================

def create_llm_prompt(
    row: dict,
    compact: bool = False
) -> str:
    """
    Create a structured extraction prompt.
    """

    title = truncate_text(
        clean_text(
            row.get("title", "")
        ),
        2000
    )

    authors = truncate_text(
        clean_text(
            row.get("authors", "")
        ),
        2000
    )

    abstract_limit = 1000 if compact else MAX_TEXT_LENGTH

    abstract = truncate_text(
        clean_text(
            row.get("abstract", "")
        ),
        abstract_limit
    )

    published = clean_text(
        row.get("published", "")
    )

    updated = clean_text(
        row.get("updated", "")
    )

    source_url = clean_text(
        row.get("source_url", "")
    )

    return f"""
You are a research-data extraction assistant.

Extract and normalize the following research paper information.

Return ONLY valid JSON.

Required JSON fields:

{{
  "title": "...",
  "authors": "...",
  "abstract": "...",
  "published": "...",
  "updated": "...",
  "source_url": "..."
}}

Rules:
- Do not invent information.
- Preserve the original meaning.
- If a field is unavailable, use an empty string.
- Keep the abstract concise but faithful.
- Return JSON only.

TITLE:
{title}

AUTHORS:
{authors}

ABSTRACT:
{abstract}

PUBLISHED:
{published}

UPDATED:
{updated}

SOURCE URL:
{source_url}
""".strip()


# ============================================================
# Parse Gemini response
# ============================================================

def parse_llm_response(
    response
) -> dict:
    """
    Convert Gemini response into a Python dictionary.
    """

    text = getattr(
        response,
        "text",
        ""
    )

    if not text:
        raise ValueError(
            "Gemini returned an empty response."
        )

    text = text.strip()

    # Remove Markdown JSON fences if present
    if text.startswith("```"):
        lines = text.splitlines()

        if lines:
            lines = lines[1:]

        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]

        text = "\n".join(lines).strip()

    try:
        result = json.loads(text)

    except json.JSONDecodeError as exc:

        raise ValueError(
            "Gemini returned invalid JSON."
        ) from exc

    if not isinstance(result, dict):

        raise ValueError(
            "Gemini response is not a JSON object."
        )

    return result


# ============================================================
# Gemini call with 413 / 429 handling
# ============================================================

async def call_gemini_with_retry(
    row: dict
) -> dict:
    """
    Call Gemini with retry logic.

    429:
        Exponential backoff.

    413:
        Reduce the prompt size and retry.
    """

    if client is None:

        raise RuntimeError(
            "GEMINI_API_KEY is not configured."
        )

    compact = False
    delay = INITIAL_RETRY_DELAY

    for attempt in range(
        MAX_RETRIES
    ):

        prompt = create_llm_prompt(
            row,
            compact=compact
        )

        try:

            # Gemini SDK call is synchronous,
            # so run it in a worker thread.
            response = await asyncio.to_thread(
                client.models.generate_content,
                model=MODEL_NAME,
                contents=prompt
            )

            return parse_llm_response(
                response
            )

        except Exception as exc:

            error_text = str(
                exc
            ).lower()

            # ------------------------------------------------
            # 429 - rate limit
            # ------------------------------------------------

            if (
                "429" in error_text
                or "resource exhausted" in error_text
                or "rate limit" in error_text
            ):

                if attempt == MAX_RETRIES - 1:

                    raise RuntimeError(
                        "Gemini returned 429 "
                        "after maximum retries."
                    ) from exc

                print(
                    f"Gemini rate limit (429). "
                    f"Retrying in {delay} seconds..."
                )

                await asyncio.sleep(
                    delay
                )

                delay *= 2

                continue

            # ------------------------------------------------
            # 413 - payload too large
            # ------------------------------------------------

            if (
                "413" in error_text
                or "payload too large" in error_text
                or "request entity too large" in error_text
            ):

                if compact:

                    raise RuntimeError(
                        "Gemini returned 413 "
                        "even after reducing the payload."
                    ) from exc

                print(
                    "Gemini returned 413. "
                    "Reducing request size..."
                )

                compact = True

                continue

            # ------------------------------------------------
            # Other error
            # ------------------------------------------------

            raise RuntimeError(
                f"Gemini request failed: {exc}"
            ) from exc

    raise RuntimeError(
        "Gemini request failed."
    )


# ============================================================
# LLM fallback
# ============================================================

async def llm_fallback(
    row: dict
) -> dict:
    """
    Use Gemini when deterministic extraction
    is insufficient.
    """

    result = await call_gemini_with_retry(
        row
    )

    # Preserve source metadata
    result["paper_id"] = clean_text(
        row.get("paper_id", "")
    )

    result["source"] = clean_text(
        row.get("source", "")
    )

    result["collected_at"] = clean_text(
        row.get("collected_at", "")
    )

    result["extraction_status"] = (
        "llm_fallback"
    )

    result["llm_fallback_used"] = True

    return result


# ============================================================
# Process one paper
# ============================================================

async def process_record(
    row: dict
) -> dict:
    """
    Use deterministic extraction first.

    Use Gemini only when important data is missing.
    """

    result = deterministic_extract(
        row
    )

    title = result.get(
        "title",
        ""
    )

    abstract = result.get(
        "abstract",
        ""
    )

    # Normal extraction is sufficient
    if title and abstract:

        return result

    # Fallback required
    print(
        "Insufficient source data. "
        "Calling Gemini fallback..."
    )

    try:

        return await llm_fallback(
            row
        )

    except Exception as exc:

        print(
            f"LLM fallback failed: {exc}"
        )

        # Safe fallback:
        # preserve the original data
        result["extraction_status"] = (
            "deterministic_after_llm_failure"
        )

        result["llm_fallback_used"] = True

        result["llm_error"] = str(
            exc
        )

        return result


# ============================================================
# Load CSV
# ============================================================

def load_raw_papers() -> list[dict]:
    """Load research papers from CSV."""

    if not INPUT_FILE.exists():

        raise FileNotFoundError(
            f"Input file not found: {INPUT_FILE}"
        )

    with INPUT_FILE.open(
        "r",
        encoding="utf-8",
        newline=""
    ) as file:

        reader = csv.DictReader(
            file
        )

        return list(reader)


# ============================================================
# Save JSON
# ============================================================

def save_extracted_papers(
    papers: list[dict]
) -> None:
    """Save extracted records."""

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


# ============================================================
# Main
# ============================================================

async def main():

    print("=" * 60)
    print("AI ENGINEER DEMO")
    print("Gemini LLM Extraction + Fallback")
    print("=" * 60)

    print()

    # --------------------------------------------------------
    # API key check
    # --------------------------------------------------------

    if not GEMINI_API_KEY:

        print(
            "WARNING: GEMINI_API_KEY was not found."
        )

        print(
            "Check your .env file."
        )

        print()

    else:

        print(
            "Gemini API key loaded successfully."
        )

    print(
        f"Model: {MODEL_NAME}"
    )

    print()

    # --------------------------------------------------------
    # Load papers
    # --------------------------------------------------------

    print(
        f"Reading: {INPUT_FILE}"
    )

    raw_papers = load_raw_papers()

    print(
        f"Loaded {len(raw_papers)} raw papers."
    )

    print()

    # --------------------------------------------------------
    # Process papers
    # --------------------------------------------------------

    extracted_papers = []

    for index, row in enumerate(
        raw_papers,
        start=1
    ):

        result = await process_record(
            row
        )

        extracted_papers.append(
            result
        )

        print(
            f"Processed "
            f"{index}/{len(raw_papers)}"
        )

    # --------------------------------------------------------
    # Save
    # --------------------------------------------------------

    save_extracted_papers(
        extracted_papers
    )

    fallback_count = sum(
        1
        for paper in extracted_papers
        if paper.get(
            "llm_fallback_used",
            False
        )
    )

    successful_llm_count = sum(
        1
        for paper in extracted_papers
        if paper.get(
            "extraction_status"
        ) == "llm_fallback"
    )

    print()

    print(
        f"Saved {len(extracted_papers)} "
        f"structured records."
    )

    print(
        f"LLM fallback triggered: "
        f"{fallback_count}"
    )

    print(
        f"Successful Gemini fallbacks: "
        f"{successful_llm_count}"
    )

    print(
        f"Output: {OUTPUT_FILE}"
    )

    print()

    print(
        "Gemini extraction pipeline "
        "completed successfully."
    )


# ============================================================
# Program entry point
# ============================================================

if __name__ == "__main__":

    asyncio.run(
        main()
    )