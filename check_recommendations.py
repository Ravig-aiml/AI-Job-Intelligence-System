import csv

path = "data/processed/ai_job_recommendations.csv"

with open(path, "r", encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

print("=" * 60)
print("RECOMMENDATION FILE CHECK")
print("=" * 60)

print(f"Rows: {len(rows)}")
print()

for row in rows:
    print(
        f"#{row['recommendation_rank']} | "
        f"{row['final_score']}/100 | "
        f"{row['title']} | "
        f"{row['company']} | "
        f"{row['recommendation']}"
    )

print()
print("=" * 60)
print("CHECK COMPLETED")
print("=" * 60)
