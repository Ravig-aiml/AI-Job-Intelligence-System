import asyncio
import csv
import ssl
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

import aiohttp
import certifi


# ============================================================
# Configuration
# ============================================================

ARXIV_API = "https://export.arxiv.org/api/query"

OUTPUT_FILE = Path(
    "data/raw/research_papers.csv"
)

CHECKPOINT_FILE = Path(
    "data/raw/research_checkpoint.txt"
)

SEARCH_QUERY = "cat:cs.AI"

# Smaller requests are friendlier to arXiv.
PAGE_SIZE = 50

# 20 pages × 50 = 1,000 requested records.
TARGET_PAPERS = 1000

# Minimum delay between successful requests.
REQUEST_DELAY_SECONDS = 8

# Retry settings.
MAX_RETRIES = 6

REQUEST_TIMEOUT_SECONDS = 90


ATOM_NS = {
    "atom": "http://www.w3.org/2005/Atom"
}


# ============================================================
# SSL
# ============================================================

def create_ssl_context():

    return ssl.create_default_context(
        cafile=certifi.where()
    )


# ============================================================
# Checkpoint
# ============================================================

def load_checkpoint():

    if not CHECKPOINT_FILE.exists():
        return 0

    try:

        value = CHECKPOINT_FILE.read_text(
            encoding="utf-8"
        ).strip()

        return int(value)

    except (ValueError, OSError):

        return 0


def save_checkpoint(start):

    CHECKPOINT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    CHECKPOINT_FILE.write_text(
        str(start),
        encoding="utf-8"
    )


# ============================================================
# Fetch one arXiv page
# ============================================================

async def fetch_page(
    session,
    start,
    max_results
):

    params = {
        "search_query": SEARCH_QUERY,
        "start": start,
        "max_results": max_results,
        "sortBy": "submittedDate",
        "sortOrder": "descending",
    }

    ssl_context = create_ssl_context()

    retry_delay = 10

    for attempt in range(
        1,
        MAX_RETRIES + 1
    ):

        try:

            async with session.get(
                ARXIV_API,
                params=params,
                timeout=aiohttp.ClientTimeout(
                    total=REQUEST_TIMEOUT_SECONDS
                ),
                ssl=ssl_context,
            ) as response:

                # --------------------------------------------
                # Rate limited
                # --------------------------------------------

                if response.status == 429:

                    retry_after = response.headers.get(
                        "Retry-After"
                    )

                    if retry_after:

                        try:
                            wait_time = int(
                                retry_after
                            )

                        except ValueError:

                            wait_time = retry_delay

                    else:

                        wait_time = retry_delay

                    print()
                    print(
                        "arXiv rate limit (429)."
                    )

                    print(
                        f"Waiting {wait_time} seconds..."
                    )

                    await asyncio.sleep(
                        wait_time
                    )

                    retry_delay = min(
                        retry_delay * 2,
                        120
                    )

                    continue

                # --------------------------------------------
                # Temporary server errors
                # --------------------------------------------

                if response.status in {
                    500,
                    502,
                    503,
                    504,
                }:

                    print()
                    print(
                        f"Temporary arXiv error "
                        f"HTTP {response.status}."
                    )

                    print(
                        f"Retrying in "
                        f"{retry_delay} seconds..."
                    )

                    await asyncio.sleep(
                        retry_delay
                    )

                    retry_delay = min(
                        retry_delay * 2,
                        120
                    )

                    continue

                response.raise_for_status()

                return await response.text()

        except asyncio.TimeoutError:

            print()
            print(
                f"Request timed out "
                f"(attempt {attempt}/{MAX_RETRIES})."
            )

            if attempt < MAX_RETRIES:

                print(
                    f"Retrying in "
                    f"{retry_delay} seconds..."
                )

                await asyncio.sleep(
                    retry_delay
                )

                retry_delay = min(
                    retry_delay * 2,
                    120
                )

            else:

                raise

        except aiohttp.ClientError as error:

            print()
            print(
                f"Network error "
                f"(attempt {attempt}/{MAX_RETRIES}):"
            )

            print(error)

            if attempt < MAX_RETRIES:

                print(
                    f"Retrying in "
                    f"{retry_delay} seconds..."
                )

                await asyncio.sleep(
                    retry_delay
                )

                retry_delay = min(
                    retry_delay * 2,
                    120
                )

            else:

                raise


# ============================================================
# Parse arXiv XML
# ============================================================

def parse_papers(xml_text):

    root = ET.fromstring(
        xml_text
    )

    papers = []

    entries = root.findall(
        "atom:entry",
        ATOM_NS
    )

    for entry in entries:

        paper_id = entry.findtext(
            "atom:id",
            default="",
            namespaces=ATOM_NS,
        ).strip()

        title = entry.findtext(
            "atom:title",
            default="",
            namespaces=ATOM_NS,
        )

        abstract = entry.findtext(
            "atom:summary",
            default="",
            namespaces=ATOM_NS,
        )

        published = entry.findtext(
            "atom:published",
            default="",
            namespaces=ATOM_NS,
        )

        updated = entry.findtext(
            "atom:updated",
            default="",
            namespaces=ATOM_NS,
        )

        authors = []

        for author in entry.findall(
            "atom:author",
            ATOM_NS
        ):

            name = author.findtext(
                "atom:name",
                default="",
                namespaces=ATOM_NS,
            )

            if name:

                authors.append(
                    name.strip()
                )

        if not paper_id or not title:

            continue

        paper = {

            "paper_id": paper_id,

            "title": " ".join(
                title.split()
            ),

            "authors": "; ".join(
                authors
            ),

            "abstract": " ".join(
                abstract.split()
            ),

            "published": published.strip(),

            "updated": updated.strip(),

            "source": "arXiv",

            "source_url": paper_id,

            "collected_at": datetime.now(
                timezone.utc
            ).isoformat(),
        }

        papers.append(
            paper
        )

    return papers


# ============================================================
# Load existing CSV
# ============================================================

def load_existing_papers():

    if not OUTPUT_FILE.exists():

        return []

    papers = []

    try:

        with OUTPUT_FILE.open(
            "r",
            newline="",
            encoding="utf-8"
        ) as file:

            reader = csv.DictReader(
                file
            )

            for row in reader:

                if row.get("paper_id"):

                    papers.append(
                        row
                    )

    except OSError as error:

        print(
            f"Could not read existing CSV: {error}"
        )

    return papers


# ============================================================
# Save CSV
# ============================================================

def save_csv(papers):

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    fieldnames = [

        "paper_id",
        "title",
        "authors",
        "abstract",
        "published",
        "updated",
        "source",
        "source_url",
        "collected_at",
    ]

    with OUTPUT_FILE.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()

        writer.writerows(
            papers
        )


# ============================================================
# Main collection
# ============================================================

async def collect_papers():

    existing = load_existing_papers()

    unique = {}

    for paper in existing:

        paper_id = paper.get(
            "paper_id"
        )

        if paper_id:

            unique[paper_id] = paper

    print()
    print(
        f"Existing papers found: "
        f"{len(unique)}"
    )

    # --------------------------------------------------------
    # Determine resume position
    # --------------------------------------------------------

    start = load_checkpoint()

    print(
        f"Checkpoint position: "
        f"{start}"
    )

    # --------------------------------------------------------
    # HTTP session
    # --------------------------------------------------------

    connector = aiohttp.TCPConnector(
        limit=2
    )

    async with aiohttp.ClientSession(
        connector=connector,
        headers={
            "User-Agent":
                "AI-Engineer-Demo/1.0 "
                "(research-data-collector)"
        }
    ) as session:

        while len(unique) < TARGET_PAPERS:

            print()
            print(
                "-" * 60
            )

            print(
                f"Requesting arXiv records "
                f"{start + 1}-"
                f"{start + PAGE_SIZE}"
            )

            try:

                xml_text = await fetch_page(
                    session,
                    start,
                    PAGE_SIZE
                )

                papers = parse_papers(
                    xml_text
                )

                print(
                    f"Received "
                    f"{len(papers)} papers."
                )

                if not papers:

                    print(
                        "No more papers returned."
                    )

                    break

                before = len(unique)

                for paper in papers:

                    paper_id = paper.get(
                        "paper_id"
                    )

                    if paper_id:

                        unique[
                            paper_id
                        ] = paper

                after = len(unique)

                print(
                    f"New unique papers: "
                    f"{after - before}"
                )

                print(
                    f"Total unique papers: "
                    f"{after}/{TARGET_PAPERS}"
                )

                # Save after every successful page.
                save_csv(
                    list(unique.values())
                )

                # Move checkpoint forward.
                start += PAGE_SIZE

                save_checkpoint(
                    start
                )

                if len(unique) >= TARGET_PAPERS:

                    break

                print(
                    f"Waiting "
                    f"{REQUEST_DELAY_SECONDS} "
                    f"seconds before next request..."
                )

                await asyncio.sleep(
                    REQUEST_DELAY_SECONDS
                )

            except (
                aiohttp.ClientError,
                asyncio.TimeoutError,
                ET.ParseError,
            ) as error:

                print()
                print(
                    "Collection stopped safely."
                )

                print(
                    f"Reason: {error}"
                )

                print()
                print(
                    "Your successfully collected "
                    "records are already saved."
                )

                break

    return list(
        unique.values()
    )


# ============================================================
# Program entry point
# ============================================================

async def main():

    print("=" * 60)

    print(
        "AI ENGINEER DEMO"
    )

    print(
        "Resumable Research Paper Collector"
    )

    print("=" * 60)

    print()

    print(
        "Source: arXiv"
    )

    print(
        f"Category: {SEARCH_QUERY}"
    )

    print(
        f"Page size: {PAGE_SIZE}"
    )

    print(
        f"Target: {TARGET_PAPERS}+ unique papers"
    )

    print(
        f"Request delay: "
        f"{REQUEST_DELAY_SECONDS}s"
    )

    papers = await collect_papers()

    print()
    print("=" * 60)

    print(
        "Research scraper completed."
    )

    print(
        f"Total unique papers: "
        f"{len(papers)}"
    )

    print(
        f"Required minimum: "
        f"{TARGET_PAPERS}"
    )

    if len(papers) >= TARGET_PAPERS:

        print(
            "STATUS: SUCCESS"
        )

    else:

        print(
            "STATUS: INCOMPLETE - "
            "resume later"
        )

    print("=" * 60)


if __name__ == "__main__":

    asyncio.run(
        main()
    )