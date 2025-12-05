import json
import csv
import time
from pathlib import Path
from openai import OpenAI

# CONFIG

DEEPSEEK_API_KEY = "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"

client = OpenAI(
    api_key=DEEPSEEK_API_KEY,
    base_url="https://api.deepseek.com/v1"
)

MODEL = "deepseek/deepseek-chat-v3-0324:free"   # or "deepseek-reasoner"

DATASET_DIR = Path("data")

RESUME_FILE = DATASET_DIR / "extracted.jsonl"
OFFERS_FILE = DATASET_DIR / "job_offers.jsonl"
OUTPUT_CSV = DATASET_DIR / "training_pairs_scored.csv"

MAX_RETRIES = 5
RETRY_DELAY = 2


# UTILS

def load_jsonl(path: Path):
    items = {}
    if not path.exists():
        raise FileNotFoundError(f"❌ Missing file: {path}")

    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                obj = json.loads(line.strip())
                cv_id = obj.get("cv_id")
                if cv_id:
                    items[cv_id] = obj
                else:
                    print("⚠ Missing cv_id:", obj)
    return items


# DEEPSEEK BATCH SCORING

def score_resume_against_offers(resume_text, offers_list):
    """
    resume_text: string
    offers_list: list of 20 job offers
    """

    prompt = f"""
You are an expert in job matching.

Evaluate how well ONE RESUME matches MULTIPLE JOB OFFERS.

Return a score between 0 and 1 for EACH job offer.

0 = Not related  
1 = Perfect match

RULES:
- RETURN ONLY VALID JSON.
- NO text outside JSON.
- NO markdown.
- NO explanations.

FORMAT:
{{
  "scores": [
    {{"offer_index": 0, "score": 0.0}},
    {{"offer_index": 1, "score": 0.0}}
  ]
}}

Resume:
{resume_text}

Job Offers:
{json.dumps(offers_list, ensure_ascii=False)}
"""

    for attempt in range(MAX_RETRIES):
        try:
            response = client.chat.completions.create(
                model=MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0
            )
            return response.choices[0].message.content

        except Exception as e:
            print(f"⚠ DeepSeek error: {e}")
            if attempt < MAX_RETRIES - 1:
                print("⏳ Retrying in 2 seconds…")
                time.sleep(RETRY_DELAY)
            else:
                print("❌ Max retries reached — skipping this CV")
                return None


# MAIN EXECUTION

print("📥 Loading resume data…")
resume_data = load_jsonl(RESUME_FILE)

print("📥 Loading job offers…")
offers_data = load_jsonl(OFFERS_FILE)

rows = []
call_count = 0

for cv_id, resume_entry in resume_data.items():

    if cv_id not in offers_data:
        print(f"⚠ No job offers found for CV: {cv_id}")
        continue

    # Build full resume text
    competences_text = " ".join(resume_entry.get("competences", []))
    resume_text = (
        resume_entry.get("resume_experience", "").strip() + " " + competences_text
    ).strip()

    # Offers (20)
    offers_list = offers_data[cv_id].get("offers", [])

    print(f"\n🔄 Scoring CV → {cv_id}")
    call_count += 1

    result = score_resume_against_offers(resume_text, offers_list)
    if not result:
        continue

    try:
        result_json = json.loads(result)
    except Exception:
        print("❌ Invalid JSON received from DeepSeek:")
        print(result)
        continue

    scores = result_json.get("scores", [])

    # Pair each offer with its score
    for s in scores:
        index = s["offer_index"]
        score_val = s["score"]

        offer = offers_list[index]
        job_text = (
            offer.get("description", "").strip() + " " +
            " ".join(offer.get("competences_requises", []))
        ).strip()

        rows.append({
            "resume_text": resume_text,
            "job_description": job_text,
            "score": score_val,
            "label": offer.get("type", "")
        })


print(f"\n✅ Total DeepSeek Calls: {call_count}")


# WRITE FINAL CSV

print(f"📝 Writing CSV → {OUTPUT_CSV}")

with OUTPUT_CSV.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["resume_text", "job_description", "score", "label"]
    )
    writer.writeheader()
    writer.writerows(rows)

print(f"\n🎉 DONE — Scored dataset generated!")
print(f"📄 Total rows: {len(rows)}")
print(f"📁 Output: {OUTPUT_CSV}")
