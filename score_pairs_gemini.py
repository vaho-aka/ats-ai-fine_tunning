import os
import json
import time
import re
from pathlib import Path
from dotenv import load_dotenv
import google.generativeai as genai

# ENV
load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

BASE_DIR = Path(__file__).resolve().parent

EXTRACTED_FILE = BASE_DIR / "data" / "extracted.jsonl"
OFFERS_FILE = BASE_DIR / "data" / "job_offers.jsonl"
SCORES_FILE = BASE_DIR / "data" / "scores.jsonl"


# HELPERS

def load_jsonl(path: Path):
    if not path.exists():
        return []
    with open(path, "r", encoding="utf8") as f:
        for line in f:
            yield json.loads(line)


def safe_append_jsonl(obj: dict):
    with open(SCORES_FILE, "a", encoding="utf8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def extract_json(raw: str) -> dict:
    """Extract a JSON block from Gemini output."""
    cleaned = raw.replace("```json", "").replace("```", "").strip()

    match = re.search(r"(\{.*\})", cleaned, flags=re.DOTALL)
    if not match:
        raise ValueError(f"[PARSE ERROR] No JSON object detected:\n{raw}")

    block = match.group(1)
    end = block.rfind("}")
    block = block[: end + 1]

    return json.loads(block)


def already_scored(pdf_name: str, title: str) -> bool:
    """Prevent scoring the same pair twice."""
    if not SCORES_FILE.exists():
        return False

    with open(SCORES_FILE, "r", encoding="utf8") as f:
        for line in f:
            data = json.loads(line)
            if data.get("pdf_name") == pdf_name and data.get("job_title") == title:
                return True
    return False


# GEMINI SCORING PROMPT

def scoring_prompt(resume_text: str, job_title: str, job_desc: str, job_type: str):
    return f"""
Tu es un expert en évaluation de compatibilité CV → Offre d'emploi.

Score la compatibilité entre :

===== CV =====
{resume_text}

===== OFFRE =====
Titre : {job_title}
Description : {job_desc}

Le type de l'offre est : "{job_type}"

Donne un score de compatibilité basé sur :
- l'adéquation des expériences
- la similarité des compétences
- la cohérence globale CV ↔ offre
- le type : "match" (haut score), "neutral" (score moyen), "opposite" (faible score)

FORMAT STRICT JSON UNIQUEMENT :

{{
  "score": 0,
  "explication": "expliquer brièvement le score attribué"
}}

RÈGLES IMPORTANTES :
- Pas de markdown
- Pas de ```code fences
- Score entre 0 et 100 en pourcentage
"""


# GEMINI CALL

def gemini_score(resume_text: str, job_offer: dict):
    prompt = scoring_prompt(
        resume_text=resume_text,
        job_title=job_offer["title"],
        job_desc=job_offer["description"],
        job_type=job_offer["type"]
    )

    model = genai.GenerativeModel("gemini-2.5-flash")

    response = model.generate_content(
        [{"text": prompt}],
        generation_config={"temperature": 0.1}
    )

    return extract_json(response.text)


# MAIN LOOP

def main():
    resumes = {item["pdf_name"]: item for item in load_jsonl(EXTRACTED_FILE)}
    offers = {item["pdf_name"]: item["offers"] for item in load_jsonl(OFFERS_FILE)}

    if not resumes:
        print("❌ No resumes found.")
        return

    if not offers:
        print("❌ No job offers found.")
        return

    print(f"Found {len(resumes)} resumes.")
    print(f"Found job offers for {len(offers)} resumes.\n")

    for pdf_name, resume_obj in resumes.items():
        if pdf_name not in offers:
            print(f"[SKIP] No offers for {pdf_name}")
            continue

        resume_text = resume_obj.get("resume_experience", "")

        for offer in offers[pdf_name]:
            title = offer["title"]

            # Skip duplicates
            if already_scored(pdf_name, title):
                print(f"[SKIP] Already scored → {pdf_name} | {title}")
                continue

            print(f"[SCORE] {pdf_name} → {title} (type={offer['type']})")

            try:
                scored = gemini_score(resume_text, offer)

                safe_append_jsonl({
                    "pdf_name": pdf_name,
                    "job_title": title,
                    "job_type": offer["type"],
                    "job_description": offer["description"],
                    "resume_experience": resume_text,
                    "score": scored["score"],
                    "explication": scored.get("explication", "")
                })

                print(f"[OK] Score saved → {scored['score']} %")

            except Exception as e:
                print(f"[ERROR] Scoring failed → {e}")

            # RATE LIMIT SAFE
            time.sleep(5)

    print("\n✓ Scoring Complete.")
    print(f"Saved to: {SCORES_FILE}")


if __name__ == "__main__":
    main()
