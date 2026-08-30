import csv
import os
import re
import time
from pathlib import Path
from urllib.parse import urlparse

import requests
from dotenv import load_dotenv


# ============================================================
# CONFIGURATION
# ============================================================

INPUT_FILE = Path("data/raw/research_papers.csv")
OUTPUT_FILE = Path("data/processed/research_papers_enriched.csv")

GITHUB_API = "https://api.github.com"

load_dotenv()

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")

HEADERS = {
    "Accept": "application/vnd.github+json",
    "User-Agent": "AI-Engineer-Demo/1.0",
    "X-GitHub-Api-Version": "2022-11-28",
}

if GITHUB_TOKEN:
    HEADERS["Authorization"] = f"Bearer {GITHUB_TOKEN}"


# ============================================================
# LOAD PAPERS
# ============================================================

def load_papers():
    with INPUT_FILE.open(
        "r",
        encoding="utf-8",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


# ============================================================
# EXTRACT GITHUB URLS
# ============================================================

def extract_github_urls(text):
    if not text:
        return []

    pattern = (
        r"https?://(?:www\.)?github\.com/"
        r"[A-Za-z0-9_.-]+/"
        r"[A-Za-z0-9_.-]+"
    )

    matches = re.findall(
        pattern,
        text,
        flags=re.IGNORECASE
    )

    return list(dict.fromkeys(matches))


# ============================================================
# CLEAN GITHUB URL
# ============================================================

def clean_github_url(url):
    url = url.strip()

    while url and url[-1] in ".,;:!?)]}\"'":
        url = url[:-1]

    if url.endswith(".git"):
        url = url[:-4]

    return url


# ============================================================
# GET OWNER / REPOSITORY
# ============================================================

def github_repo_parts(url):
    parsed = urlparse(url)

    parts = [
        part
        for part in parsed.path.split("/")
        if part
    ]

    if len(parts) < 2:
        return None

    owner = parts[0]
    repo = parts[1]

    return owner, repo


# ============================================================
# VERIFY REPOSITORY THROUGH GITHUB API
# ============================================================

def verify_repository(url):

    parts = github_repo_parts(url)

    if not parts:
        return None

    owner, repo = parts

    api_url = (
        f"{GITHUB_API}/repos/"
        f"{owner}/{repo}"
    )

    for attempt in range(3):

        try:

            response = requests.get(
                api_url,
                headers=HEADERS,
                timeout=20
            )

            # ------------------------------------------------
            # Repository exists
            # ------------------------------------------------

            if response.status_code == 200:

                data = response.json()

                return {
                    "github_url": data.get(
                        "html_url",
                        url
                    ),
                    "github_stars": data.get(
                        "stargazers_count",
                        0
                    ),
                }

            # ------------------------------------------------
            # Repository does not exist
            # ------------------------------------------------

            if response.status_code == 404:
                return None

            # ------------------------------------------------
            # Rate limit
            # ------------------------------------------------

            if response.status_code in (403, 429):

                retry_after = response.headers.get(
                    "Retry-After"
                )

                if retry_after:

                    try:
                        wait_seconds = int(
                            retry_after
                        )
                    except ValueError:
                        wait_seconds = 5

                else:
                    wait_seconds = 5 * (attempt + 1)

                print(
                    f"Rate limit response. "
                    f"Waiting {wait_seconds} seconds..."
                )

                time.sleep(wait_seconds)

                continue

            # ------------------------------------------------
            # Other HTTP error
            # ------------------------------------------------

            print(
                f"GitHub HTTP {response.status_code}: "
                f"{url}"
            )

            return None

        except requests.RequestException as error:

            print(
                f"Network error for {url}: "
                f"{error}"
            )

            if attempt < 2:
                time.sleep(2)

    return None


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 60)
    print("AI ENGINEER DEMO")
    print("Verified GitHub Enrichment")
    print("=" * 60)

    # --------------------------------------------------------
    # Token status
    # --------------------------------------------------------

    if GITHUB_TOKEN:

        print(
            "GitHub token loaded successfully."
        )

    else:

        print(
            "WARNING: GITHUB_TOKEN not found."
        )

    # --------------------------------------------------------
    # Load papers
    # --------------------------------------------------------

    papers = load_papers()

    print(
        f"Loaded {len(papers)} research papers."
    )

    # --------------------------------------------------------
    # Find explicit GitHub URLs
    # --------------------------------------------------------

    paper_candidates = {}
    all_candidates = []

    print()
    print(
        "Searching existing paper data "
        "for explicit GitHub links..."
    )

    for paper in papers:

        paper_id = paper.get(
            "paper_id",
            ""
        )

        text = (
            paper.get("abstract", "")
            + " "
            + paper.get("title", "")
        )

        urls = extract_github_urls(text)

        urls = [
            clean_github_url(url)
            for url in urls
        ]

        urls = list(
            dict.fromkeys(urls)
        )

        paper_candidates[
            paper_id
        ] = urls

        all_candidates.extend(urls)

    all_candidates = list(
        dict.fromkeys(all_candidates)
    )

    print(
        f"Explicit GitHub candidates found: "
        f"{len(all_candidates)}"
    )

    # --------------------------------------------------------
    # Verify repositories
    # --------------------------------------------------------

    verified_repositories = {}

    print()
    print(
        "Verifying repositories through GitHub API..."
    )

    total_candidates = len(
        all_candidates
    )

    for index, url in enumerate(
        all_candidates,
        start=1
    ):

        result = verify_repository(
            url
        )

        if result:

            verified_repositories[
                url
            ] = result

            print(
                f"[{index}/{total_candidates}] "
                f"VERIFIED | "
                f"Stars: {result['github_stars']} | "
                f"{result['github_url']}"
            )

        else:

            print(
                f"[{index}/{total_candidates}] "
                f"NOT VERIFIED | "
                f"{url}"
            )

    # --------------------------------------------------------
    # Create final records
    # --------------------------------------------------------

    final_rows = []

    papers_with_github = 0

    for paper in papers:

        paper_id = paper.get(
            "paper_id",
            ""
        )

        candidates = paper_candidates.get(
            paper_id,
            []
        )

        matched_repository = None

        matched_candidate = ""

        for candidate in candidates:

            if candidate in verified_repositories:

                matched_repository = (
                    verified_repositories[
                        candidate
                    ]
                )

                matched_candidate = candidate

                break

        row = {
            "schemaVersion": "1.0",
            "recordType": "RESEARCH_PAPER",

            "paper_id": paper.get(
                "paper_id",
                ""
            ),

            "title": paper.get(
                "title",
                ""
            ),

            "authors": paper.get(
                "authors",
                ""
            ),

            "abstract": paper.get(
                "abstract",
                ""
            ),

            "published": paper.get(
                "published",
                ""
            ),

            "updated": paper.get(
                "updated",
                ""
            ),

            "source": paper.get(
                "source",
                ""
            ),

            "source_url": paper.get(
                "source_url",
                ""
            ),

            "collected_at": paper.get(
                "collected_at",
                ""
            ),

            "github_url": "",

            "github_stars": "",

            "github_match_method": "",
        }

        if matched_repository:

            row["github_url"] = (
                matched_repository[
                    "github_url"
                ]
            )

            row["github_stars"] = (
                matched_repository[
                    "github_stars"
                ]
            )

            row["github_match_method"] = (
                "explicit_github_url_in_arxiv_data"
            )

            papers_with_github += 1

        final_rows.append(row)

    # --------------------------------------------------------
    # Save output
    # --------------------------------------------------------

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    fieldnames = [
        "schemaVersion",
        "recordType",
        "paper_id",
        "title",
        "authors",
        "abstract",
        "published",
        "updated",
        "source",
        "source_url",
        "collected_at",
        "github_url",
        "github_stars",
        "github_match_method",
    ]

    with OUTPUT_FILE.open(
        "w",
        encoding="utf-8",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(
            final_rows
        )

    # --------------------------------------------------------
    # Final report
    # --------------------------------------------------------

    print()
    print("=" * 60)
    print("GitHub enrichment completed.")
    print("=" * 60)

    print(
        f"Total papers: {len(final_rows)}"
    )

    print(
        f"GitHub candidates: "
        f"{len(all_candidates)}"
    )

    print(
        f"Verified GitHub repositories: "
        f"{len(verified_repositories)}"
    )

    print(
        f"Papers with verified GitHub: "
        f"{papers_with_github}"
    )

    print(
        f"Output: {OUTPUT_FILE}"
    )

    print("=" * 60)


if __name__ == "__main__":
    main()