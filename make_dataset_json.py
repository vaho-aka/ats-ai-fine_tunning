import json
from pathlib import Path

# Paths (adjust if needed)
EXTRACTED_FILE = Path("data/extracted.jsonl")
OFFERS_FILE = Path("data/job_offers.jsonl")
OUTPUT_FILE = Path("data.json")


def load_jsonl(path: Path):
    """Load a .jsonl file (one JSON object per line)."""
    data = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            data.append(json.loads(line))
    return data


def build_dataset():
    print("📌 Loading extracted resumes…")
    resumes = load_jsonl(EXTRACTED_FILE)

    print("📌 Loading job offers…")
    offers_list = load_jsonl(OFFERS_FILE)

    # Convert job_offers.jsonl to a dict for fast lookup
    offers_dict = {item["pdf_name"]: item["offers"] for item in offers_list}

    dataset = []
    current_id = 1

    print("📌 Building dataset.json…")

    for resume in resumes:
        pdf_name = resume["pdf_name"]

        if pdf_name not in offers_dict:
            print(f"⚠ WARNING: No offers found for {pdf_name}, skipping.")
            continue

        for job_offer in offers_dict[pdf_name]:
            item = {
                "id": current_id,
                "resume_text": resume["resume_experience"],
                "competences": resume["competences"],
                "job_description": job_offer["description"],
                "competences_requises": job_offer["competences_requises"],
                "score": None,  # to be filled manually in React UI
                "type": job_offer["type"]
            }
            dataset.append(item)
            current_id += 1

    # Save dataset.json (UTF-8 with BOM to support accents)
    with OUTPUT_FILE.open("w", encoding="utf-8-sig") as f:
        json.dump(dataset, f, indent=2, ensure_ascii=False)

    print(f"✅ Done! Saved {len(dataset)} items to {OUTPUT_FILE}")


if __name__ == "__main__":
    build_dataset()
