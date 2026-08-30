import csv
import html
import re
import sys
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

import requests


# ============================================================
# AI ENGINEER DEMO
# 5-Source Fresh AI Jobs Collector
# ============================================================

OUTPUT_FILE = Path("data/raw/fresh_jobs.csv")

HEADERS = {
    "User-Agent": "AI-Engineer-Demo/1.0"
}

FRESHNESS_HOURS = 24


# ============================================================
# DATE NORMALIZATION
# ============================================================

def normalize_date(value):
    """
    Convert different date formats used by job APIs/RSS feeds
    into timezone-aware UTC datetime.
    """

    if value is None:
        return None

    if isinstance(value, (int, float)):
        try:
            # Unix timestamp
            return datetime.fromtimestamp(value, tz=timezone.utc)
        except Exception:
            return None

    value = str(value).strip()

    if not value:
        return None

    # ISO date formats
    iso_value = value.replace("Z", "+00:00")

    try:
        dt = datetime.fromisoformat(iso_value)

        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)

        return dt.astimezone(timezone.utc)

    except Exception:
        pass

    # RFC / RSS dates
    try:
        dt = parsedate_to_datetime(value)

        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)

        return dt.astimezone(timezone.utc)

    except Exception:
        pass

    # Common formats
    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
        "%d-%m-%Y",
        "%m/%d/%Y",
        "%Y/%m/%d",
    ]

    for fmt in formats:
        try:
            dt = datetime.strptime(value, fmt)
            return dt.replace(tzinfo=timezone.utc)
        except Exception:
            continue

    return None


# ============================================================
# AI JOB DETECTION
# ============================================================

AI_KEYWORDS = [
    "artificial intelligence",
    "artificial-intelligence",
    "machine learning",
    "machine-learning",
    "ml engineer",
    "ai engineer",
    "ai developer",
    "ai scientist",
    "ai researcher",
    "ai research",
    "ai product",
    "ai platform",
    "ai security",
    "ai agent",
    "ai agents",
    "agentic",
    "generative ai",
    "genai",
    "llm",
    "large language model",
    "deep learning",
    "computer vision",
    "natural language processing",
    "nlp",
    "reinforcement learning",
    "data scientist",
    "data science",
    "mlops",
    "prompt engineer",
]


def is_ai_job(job):
    text = " ".join([
        str(job.get("title", "")),
        str(job.get("description", "")),
        str(job.get("category", "")),
    ]).lower()

    return any(keyword in text for keyword in AI_KEYWORDS)


# ============================================================
# HELPERS
# ============================================================

def safe_get(url):
    try:
        response = requests.get(
            url,
            headers=HEADERS,
            timeout=30
        )

        print(f"HTTP {response.status_code}: {url}")

        if response.status_code != 200:
            return None

        return response

    except Exception as exc:
        print(f"Request failed: {exc}")
        return None


def clean_text(value):
    if value is None:
        return ""

    value = html.unescape(str(value))

    value = re.sub(r"<[^>]+>", " ", value)

    value = re.sub(r"\s+", " ", value)

    return value.strip()


def choose_date(*values):
    """
    Try multiple possible date fields.
    """

    for value in values:
        dt = normalize_date(value)

        if dt:
            return dt

    return None


# ============================================================
# SOURCE 1 — HIMALAYAS
# ============================================================

def fetch_himalayas():
    print("\nSOURCE 1/5: Himalayas")

    url = "https://himalayas.app/jobs/api?limit=20"

    response = safe_get(url)

    if response is None:
        return []

    try:
        data = response.json()
    except Exception:
        return []

    records = data.get("jobs", [])

    jobs = []

    for item in records:

        title = (
            item.get("title")
            or item.get("name")
            or ""
        )

        description = (
            item.get("description")
            or item.get("excerpt")
            or ""
        )

        date_value = choose_date(
            item.get("pubDate"),
            item.get("publishedAt"),
            item.get("datePosted"),
            item.get("createdAt"),
            item.get("updatedAt"),
        )

        job = {
            "source": "Himalayas",
            "title": clean_text(title),
            "company": clean_text(
                item.get("companyName")
                or item.get("company")
                or ""
            ),
            "location": clean_text(
                item.get("location")
                or ""
            ),
            "url": item.get("applicationLink")
            or item.get("url")
            or "",
            "description": clean_text(description),
            "date": date_value.isoformat() if date_value else "",
        }

        if is_ai_job(job):
            jobs.append(job)

    print(f"AI candidates: {len(jobs)}")

    return jobs


# ============================================================
# SOURCE 2 — JOBICY
# ============================================================

def fetch_jobicy():
    print("\nSOURCE 2/5: Jobicy")

    url = "https://jobicy.com/api/v2/remote-jobs?count=100"

    response = safe_get(url)

    if response is None:
        return []

    try:
        data = response.json()
    except Exception:
        return []

    records = data.get("jobs", [])

    jobs = []

    for item in records:

        title = item.get("jobTitle") or ""

        description = (
            item.get("jobDescription")
            or item.get("description")
            or ""
        )

        # Jobicy uses pubDate
        date_value = choose_date(
            item.get("pubDate"),
            item.get("publishedAt"),
            item.get("datePosted"),
            item.get("date"),
            item.get("createdAt"),
        )

        job = {
            "source": "Jobicy",
            "title": clean_text(title),
            "company": clean_text(
                item.get("companyName")
                or item.get("company")
                or ""
            ),
            "location": clean_text(
                item.get("jobGeo")
                or item.get("location")
                or ""
            ),
            "url": item.get("url") or "",
            "description": clean_text(description),
            "date": date_value.isoformat() if date_value else "",
        }

        if is_ai_job(job):
            jobs.append(job)

    print(f"AI candidates: {len(jobs)}")

    return jobs


# ============================================================
# SOURCE 3 — REMOTE OK
# ============================================================

def fetch_remote_ok():
    print("\nSOURCE 3/5: Remote OK")

    url = "https://remoteok.com/api"

    response = safe_get(url)

    if response is None:
        return []

    try:
        data = response.json()
    except Exception:
        return []

    if not isinstance(data, list):
        return []

    jobs = []

    for item in data:

        if not isinstance(item, dict):
            continue

        title = item.get("position") or item.get("title") or ""

        description = item.get("description") or ""

        date_value = choose_date(
            item.get("date"),
            item.get("epoch"),
            item.get("published_at"),
            item.get("created_at"),
            item.get("updated_at"),
        )

        job = {
            "source": "Remote OK",
            "title": clean_text(title),
            "company": clean_text(
                item.get("company")
                or ""
            ),
            "location": clean_text(
                item.get("location")
                or ""
            ),
            "url": item.get("url")
            or item.get("apply")
            or "",
            "description": clean_text(description),
            "date": date_value.isoformat() if date_value else "",
        }

        if is_ai_job(job):
            jobs.append(job)

    print(f"AI candidates: {len(jobs)}")

    return jobs


# ============================================================
# SOURCE 4 — JOBSCOLLIDER
# ============================================================

def fetch_jobscollider():
    print("\nSOURCE 4/5: JobsCollider")

    url = (
        "https://jobscollider.com/api/search-jobs"
        "?query=artificial%20intelligence"
    )

    response = safe_get(url)

    if response is None:
        return []

    try:
        data = response.json()
    except Exception:
        return []

    if isinstance(data, dict):
        records = (
            data.get("jobs")
            or data.get("results")
            or data.get("data")
            or []
        )
    else:
        records = data

    jobs = []

    for item in records:

        if not isinstance(item, dict):
            continue

        title = (
            item.get("title")
            or item.get("job_title")
            or item.get("name")
            or ""
        )

        description = (
            item.get("description")
            or item.get("job_description")
            or ""
        )

        date_value = choose_date(
            item.get("date"),
            item.get("datePosted"),
            item.get("publishedAt"),
            item.get("published_at"),
            item.get("createdAt"),
            item.get("created_at"),
        )

        job = {
            "source": "JobsCollider",
            "title": clean_text(title),
            "company": clean_text(
                item.get("company")
                or item.get("companyName")
                or ""
            ),
            "location": clean_text(
                item.get("location")
                or ""
            ),
            "url": item.get("url")
            or item.get("job_url")
            or "",
            "description": clean_text(description),
            "date": date_value.isoformat() if date_value else "",
        }

        if is_ai_job(job):
            jobs.append(job)

    print(f"AI candidates: {len(jobs)}")

    return jobs


# ============================================================
# SOURCE 5 — STARTUP JOBS RSS
# ============================================================

def fetch_startup_jobs():
    print("\nSOURCE 5/5: Startup Jobs")

    url = "https://startup.jobs/feeds/jobs?workplace=remote"

    response = safe_get(url)

    if response is None:
        return []

    xml = response.text

    items = re.findall(
        r"<item>(.*?)</item>",
        xml,
        flags=re.DOTALL | re.IGNORECASE
    )

    jobs = []

    for item in items:

        def extract(tag):
            match = re.search(
                rf"<{tag}[^>]*>(.*?)</{tag}>",
                item,
                flags=re.DOTALL | re.IGNORECASE
            )

            return match.group(1).strip() if match else ""

        title = clean_text(extract("title"))

        link = html.unescape(extract("link"))

        description = clean_text(
            extract("description")
        )

        pub_date = clean_text(
            extract("pubDate")
        )

        date_value = choose_date(pub_date)

        job = {
            "source": "Startup Jobs",
            "title": title,
            "company": "",
            "location": "",
            "url": link,
            "description": description,
            "date": date_value.isoformat() if date_value else "",
        }

        if is_ai_job(job):
            jobs.append(job)

    print(f"AI candidates: {len(jobs)}")

    return jobs


# ============================================================
# MAIN COLLECTION
# ============================================================

def main():

    print("=" * 60)
    print("AI ENGINEER DEMO")
    print("5-Source Fresh AI Jobs Collector")
    print("=" * 60)

    now = datetime.now(timezone.utc)

    cutoff = now.timestamp() - (
        FRESHNESS_HOURS * 60 * 60
    )

    print()
    print(f"Current UTC: {now.isoformat()}")
    print(
        f"24-hour cutoff: "
        f"{datetime.fromtimestamp(cutoff, timezone.utc).isoformat()}"
    )

    # --------------------------------------------------------
    # Fetch all sources
    # --------------------------------------------------------

    all_jobs = []

    all_jobs.extend(fetch_himalayas())
    all_jobs.extend(fetch_jobicy())
    all_jobs.extend(fetch_remote_ok())
    all_jobs.extend(fetch_jobscollider())
    all_jobs.extend(fetch_startup_jobs())

    print("\nApplying strict 24-hour freshness...")

    fresh_jobs = []

    stale_jobs = 0
    missing_dates = 0

    for job in all_jobs:

        date_value = normalize_date(
            job.get("date")
        )

        if date_value is None:
            missing_dates += 1
            continue

        if date_value.timestamp() >= cutoff:

            job["date"] = date_value.isoformat()

            fresh_jobs.append(job)

        else:
            stale_jobs += 1

    # --------------------------------------------------------
    # Remove duplicate jobs
    # --------------------------------------------------------

    unique = {}

    for job in fresh_jobs:

        key = (
            job.get("source", ""),
            job.get("url", ""),
            job.get("title", "").lower()
        )

        unique[key] = job

    fresh_jobs = list(unique.values())

    # Newest first
    fresh_jobs.sort(
        key=lambda x: normalize_date(x.get("date"))
        or datetime.min.replace(tzinfo=timezone.utc),
        reverse=True
    )

    # --------------------------------------------------------
    # Save CSV
    # --------------------------------------------------------

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    fields = [
        "source",
        "title",
        "company",
        "location",
        "url",
        "date",
        "description",
    ]

    with open(
        OUTPUT_FILE,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields
        )

        writer.writeheader()

        for job in fresh_jobs:
            writer.writerow({
                field: job.get(field, "")
                for field in fields
            })

    # --------------------------------------------------------
    # Final report
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print("JOB COLLECTION COMPLETED")
    print("=" * 60)

    print(f"AI candidate jobs: {len(all_jobs)}")
    print(f"Fresh jobs (<24h): {len(fresh_jobs)}")
    print(f"Stale jobs removed: {stale_jobs}")
    print(f"Missing/unparseable dates: {missing_dates}")

    print()
    print(f"Output: {OUTPUT_FILE}")

    print("=" * 60)


if __name__ == "__main__":
    main()