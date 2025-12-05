import json
import csv
from pathlib import Path

# CONFIG
DATA_DIR = Path("data")
EXTRACTED_FILE = DATA_DIR / "extracted.jsonl"
OFFERS_FILE = DATA_DIR / "job_offers.jsonl"
OUTPUT_CSV = DATA_DIR / "training_pairs.csv"

# HELPERS

def load_jsonl(path: Path):
    """Load a .jsonl file where each line is a JSON object."""
    items = {}

    if not path.exists():
        raise FileNotFoundError(f"❌ Missing JSONL file: {path}")

    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue

            obj = json.loads(line.strip())
            pdf_name = obj.get("pdf_name")

            if not pdf_name:
                print("⚠ Missing pdf_name in:", obj)
                continue

            items[pdf_name] = obj

    return items

# LOAD DATA

print("📥 Loading extracted resume data…")
resume_data = load_jsonl(EXTRACTED_FILE)

print("📥 Loading job offers…")
offers_data = load_jsonl(OFFERS_FILE)

# BUILD TRAINING ROWS

rows = []

for pdf_name, resume_entry in resume_data.items():

    if pdf_name not in offers_data:
        print(f"⚠ WARNING: No job offers found for PDF: {pdf_name}")
        continue

    resume_text = (
        resume_entry.get('resume_experience', '').strip()  + " " +
    " ".join(resume_entry.get("competences", []))
    ).strip()

    offers_list = offers_data[pdf_name].get("offers", [])

    for off in offers_list:
        job_text = (
            f"{off.get('description', '').strip()} "
            + " ".join(off.get('competences_requises', []))
        ).strip()

        rows.append({
            "pdf_name": pdf_name,
            "resume_text": resume_text,
            "job_description": job_text,
            "score": "",  # You will manually fill this
            "label": off.get("type", "")  # Optional: type = match / neutral / opposite
        })

# WRITE CSV

print(f"📝 Writing CSV → {OUTPUT_CSV}")

with OUTPUT_CSV.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["pdf_name", "resume_text", "job_description", "score", "label"]
    )
    writer.writeheader()
    writer.writerows(rows)

print("\n✅ CSV successfully created!")
print(f"📄 Total training rows: {len(rows)}")
print(f"📁 File saved at: {OUTPUT_CSV}")
