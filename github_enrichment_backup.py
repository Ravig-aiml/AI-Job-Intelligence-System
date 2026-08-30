```python
import csv
import os
import re
import time
from pathlib import Path
from urllib.parse import urlparse

import requests
from dotenv import load_dotenv


INPUT_FILE = Path("data/raw/research_papers.csv")
OUTPUT_FILE = Path("data/processed/research_papers_enriched.csv")

GITHUB_API = "https://api.github.com"

load_dotenv()

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")

HEADERS = {
    "Accept": "application/vnd.github+json",
    "User-Agent": "AI-Engineer-Demo/1.0",
    "X-GitHub-Api-Version": "2026-03-10",
}

if GITHUB_TOKEN:
    HEADERS["Authorization"] = f"Bearer {GITHUB_TOKEN}"


def load_papers():
    with INPUT_FILE.open(
        "r",
        encoding="utf-8",
        newline=""
    ) as f:
        return list(csv.DictReader(f))


def extract_github_urls(text):
    if not text:
        return []

    pattern = (
        r"https?://(?:www\.)?github\.com/"
        r"[A-Za-z0-9_.-]+/"
        r"[A-Za-z0-9_.-]+"
    )

    return list(dict.fromkeys(
        re.findall(
            pattern,
            text,
            flags=re.IGNORECASE
        )
    ))


def clean_github_url(url):
    url = url.strip()

    url = url.rstrip(
        ".,;:!?)]}\"'"
    )

    url = url.removesuffix(".git")

    return url


def github_repo_parts(url):
    parsed = urlparse(url)

    parts = [
        p for p in parsed.path.split("/")
        if p
    ]

    if len(parts) < 2:
        return None

    owner = parts[0]
    repo = parts[1]

    return owner, repo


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

            if response.status_code == 404:
                return None

            if response.status_code in (
                403,
                429
            ):

                retry_after = (
                    response.headers.get(
                        "Retry-After"
                    )
                )

                if retry_after:
                    wait = int(retry_after)
                else:
                    wait = 5 * (attempt + 1)

                print(
                    f"GitHub rate limit response. "
                    f"Waiting {wait}s..."
                )

                time.sleep(wait)
                continue

            print(
                f"GitHub returned "
                f"{response.status_code} "
                f"for {url}"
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


def main():

    print("=" * 60)
    print("AI ENGINEER DEMO")
    print("Verified GitHub Enrichment")
    print("=" * 60)

    if GITHUB_TOKEN:
        print(
            "GitHub token loaded successfully."
        )
    else:
        print(
            "WARNING: GITHUB_TOKEN not found."
        )

    papers = load_papers()

    print(
        f"Loaded {len(papers)} research papers."
    )

    # --------------------------------------------------------
    # Find explicit GitHub URLs
    # --------------------------------------------------------

    candidates = []

    for paper in papers:

        text = (
            paper.get("abstract", "")
            + " "
            + paper.get("title", "")
        )

        urls = extract_github_urls(text)

        cleaned = [
            clean_github_url(url)
            for url in urls
        ]

        paper["_github_candidates"] = cleaned

        for url in cleaned:
            candidates.append(url)

    candidates = list(
        dict.fromkeys(candidates)
    )

    print(
        f"Explicit GitHub candidates found: "
        f"{len(candidates)}"
    )

    # --------------------------------------------------------
    # Verify repositories
    # --------------------------------------------------------

    verified = {}

    print()
    print(
        "Verifying GitHub repositories..."
    )

    for number, url in enumerate(
        candidates,
        start=1
    ):

        result = verify_repository(
            url
        )

        if result:

            verified[url] = result

            print(
                f"[{number}/{len(candidates)}] "
                f"VERIFIED: "
                f"{result['github_url']} "
                f"| Stars: "
                f"{result['github_stars']}"
            )

        else:

            print(
                f"[{number}/{len(candidates)}] "
                f"NOT VERIFIED: {url}"
            )

    # --------------------------------------------------------
    # Build final records
    # --------------------------------------------------------

    final_rows = []

    matched_papers = 0
    star_count_records = 0

    for paper in papers:

        candidates_for_paper = (
            paper.pop(
                "_github_candidates",
                []
            )
        )

        match = None
        matched_source = ""

        for candidate in candidates_for_paper:

            if candidate in verified:

                match = verified[candidate]
                matched_source = candidate
                break

        row = {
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

        if match:

            row["github_url"] = (
                match["github_url"]
            )

            row["github_stars"] = (
                match["github_stars"]
            )

            row["github_match_method"] = (
                "explicit_github_url_in_paper_abstract"
            )

            matched_papers += 1
            star_count_records += 1

        final_rows.append(row)

    # --------------------------------------------------------
    # Save
    # --------------------------------------------------------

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
        "github_url",
        "github_stars",
        "github_match_method",
    ]

    with OUTPUT_FILE.open(
        "w",
        encoding="utf-8",
        newline=""
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(final_rows)

    print()
    print("=" * 60)
    print("GitHub enrichment completed.")
    print("=" * 60)

    print(
        f"Total papers: {len(final_rows)}"
    )

    print(
        f"GitHub candidates: {len(candidates)}"
    )

    print(
        f"Verified repositories: "
        f"{matched_papers}"
    )

    print(
        f"Repositories with star counts: "
        f"{star_count_records}"
    )

    print(
        f"Output: {OUTPUT_FILE}"
    )

    print("=" * 60)


if __name__ == "__main__":
    main()
```
