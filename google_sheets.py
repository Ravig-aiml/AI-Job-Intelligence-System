import json
import os
from pathlib import Path

import gspread
from google.oauth2.service_account import Credentials


# ============================================================
# Configuration
# ============================================================

INPUT_FILE = Path(
    "data/processed/fresh_papers.json"
)

CREDENTIALS_FILE = Path(
    "credentials/service_account.json"
)

SPREADSHEET_NAME = os.getenv(
    "GOOGLE_SHEET_NAME",
    "AI Engineer Demo - Research Papers"
)

WORKSHEET_NAME = os.getenv(
    "GOOGLE_WORKSHEET_NAME",
    "Research Papers"
)


# ============================================================
# Google API permissions
# ============================================================

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


# ============================================================
# Load processed data
# ============================================================

def load_papers() -> list[dict]:
    """Load freshness-checked papers from JSON."""

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input file not found: {INPUT_FILE}"
        )

    with INPUT_FILE.open(
        "r",
        encoding="utf-8"
    ) as file:
        return json.load(file)


# ============================================================
# Authenticate with Google
# ============================================================

def authenticate():
    """Authenticate using the Google service account."""

    if not CREDENTIALS_FILE.exists():
        raise FileNotFoundError(
            "\nGoogle service-account credentials were not found.\n"
            f"Expected file:\n{CREDENTIALS_FILE}\n"
        )

    credentials = Credentials.from_service_account_file(
        CREDENTIALS_FILE,
        scopes=SCOPES
    )

    client = gspread.authorize(
        credentials
    )

    return client


# ============================================================
# Convert JSON records into spreadsheet rows
# ============================================================

def prepare_rows(
    papers: list[dict]
) -> list[list]:
    """Convert paper records into Google Sheet rows."""

    headers = [
        "Title",
        "Authors",
        "Published",
        "Updated",
        "Category",
        "Abstract",
        "URL",
        "Entity ID",
        "Freshness Status",
        "Age Days",
    ]

    rows = [
        headers
    ]

    for paper in papers:

        authors = paper.get(
            "authors",
            ""
        )

        if isinstance(authors, list):
            authors = ", ".join(
                str(author)
                for author in authors
            )

        rows.append(
            [
                paper.get(
                    "title",
                    ""
                ),

                authors,

                paper.get(
                    "published",
                    ""
                ),

                paper.get(
                    "updated",
                    ""
                ),

                paper.get(
                    "category",
                    ""
                ),

                paper.get(
                    "abstract",
                    ""
                ),

                paper.get(
                    "source_url",
                    paper.get(
                        "url",
                        ""
                    )
                ),

                paper.get(
                    "entity_id",
                    paper.get(
                        "paper_id",
                        ""
                    )
                ),

                paper.get(
                    "freshness_status",
                    ""
                ),

                paper.get(
                    "age_days",
                    ""
                ),
            ]
        )

    return rows


# ============================================================
# Open existing spreadsheet or create it
# ============================================================

def get_spreadsheet(client):
    """Open the configured spreadsheet."""

    try:

        spreadsheet = client.open(
            SPREADSHEET_NAME
        )

        print(
            f"Opened spreadsheet: "
            f"{SPREADSHEET_NAME}"
        )

        return spreadsheet

    except gspread.SpreadsheetNotFound:

        print(
            f"Spreadsheet not found: "
            f"{SPREADSHEET_NAME}"
        )

        print(
            "Creating a new spreadsheet..."
        )

        spreadsheet = client.create(
            SPREADSHEET_NAME
        )

        print(
            "Spreadsheet created successfully."
        )

        return spreadsheet


# ============================================================
# Get or create worksheet
# ============================================================

def get_worksheet(spreadsheet):
    """Open the required worksheet."""

    try:

        worksheet = spreadsheet.worksheet(
            WORKSHEET_NAME
        )

        return worksheet

    except gspread.WorksheetNotFound:

        print(
            f"Worksheet '{WORKSHEET_NAME}' "
            f"not found."
        )

        print(
            "Creating worksheet..."
        )

        worksheet = spreadsheet.add_worksheet(
            title=WORKSHEET_NAME,
            rows=1000,
            cols=20
        )

        return worksheet


# ============================================================
# Upload data
# ============================================================

def upload_data(
    worksheet,
    rows: list[list]
) -> None:
    """Upload all rows to Google Sheets."""

    if not rows:
        print(
            "No data available to upload."
        )
        return

    # Clear existing worksheet data
    worksheet.clear()

    # Upload all rows
    worksheet.update(
        range_name="A1",
        values=rows
    )

    # Format header row
    worksheet.format(
        "A1:J1",
        {
            "textFormat": {
                "bold": True
            }
        }
    )

    print(
        f"Uploaded {len(rows) - 1} records."
    )


# ============================================================
# Main program
# ============================================================

def main():

    print("=" * 60)
    print("AI ENGINEER DEMO")
    print("Google Sheets Output")
    print("=" * 60)

    print()

    # --------------------------------------------------------
    # Load data
    # --------------------------------------------------------

    print(
        f"Reading: {INPUT_FILE}"
    )

    papers = load_papers()

    print(
        f"Loaded {len(papers)} records."
    )

    print()

    # --------------------------------------------------------
    # Prepare rows
    # --------------------------------------------------------

    print(
        "Preparing Google Sheets rows..."
    )

    rows = prepare_rows(
        papers
    )

    print(
        f"Prepared {len(rows) - 1} paper rows."
    )

    print()

    # --------------------------------------------------------
    # Authenticate
    # --------------------------------------------------------

    print(
        "Authenticating with Google..."
    )

    client = authenticate()

    print(
        "Authentication successful."
    )

    print()

    # --------------------------------------------------------
    # Open spreadsheet
    # --------------------------------------------------------

    spreadsheet = get_spreadsheet(
        client
    )

    # --------------------------------------------------------
    # Open worksheet
    # --------------------------------------------------------

    worksheet = get_worksheet(
        spreadsheet
    )

    print(
        f"Using worksheet: "
        f"{WORKSHEET_NAME}"
    )

    print()

    # --------------------------------------------------------
    # Upload
    # --------------------------------------------------------

    upload_data(
        worksheet,
        rows
    )

    print()

    print("=" * 60)
    print(
        "Google Sheets export completed successfully."
    )
    print("=" * 60)


# ============================================================
# Program entry point
# ============================================================

if __name__ == "__main__":
    main()