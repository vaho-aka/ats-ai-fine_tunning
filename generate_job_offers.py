import os
import json
import time
import re
from pathlib import Path
from dotenv import load_dotenv
import google.generativeai as genai

# Load environment
load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

BASE_DIR = Path(__file__).resolve().parent
EXTRACTED_FILE = BASE_DIR / "data" / "extracted.jsonl"
OUTPUT_FILE = BASE_DIR / "data" / "job_offers.jsonl"


#  UTILITIES

def load_jsonl(path: Path):
    """Yield each JSON line."""
    if not path.exists():
        return []
    with open(path, "r", encoding="utf8") as f:
        for line in f:
            yield json.loads(line)


def safe_append_jsonl(obj: dict):
    with open(OUTPUT_FILE, "a", encoding="utf8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def extract_json_str(raw: str) -> str:
    """Extract valid JSON array from Gemini output."""
    cleaned = raw.replace("```json", "").replace("```", "").strip()
    match = re.search(r"(\[.*\])", cleaned, flags=re.DOTALL)

    if not match:
        raise ValueError(f"No JSON array detected:\n{raw}")

    json_str = match.group(1)
    end = json_str.rfind("]")
    return json_str[: end + 1]


def already_generated(pdf_name: str) -> bool:
    """Check if job offers for this resume PDF already exist."""
    if not OUTPUT_FILE.exists():
        return False
    with open(OUTPUT_FILE, "r", encoding="utf8") as f:
        for line in f:
            data = json.loads(line)
            if data.get("pdf_name") == pdf_name:
                return True
    return False


# PROMPT

def job_offer_generation_prompt(resume_text: str, competences: list):
    comp = ", ".join(competences)

    return f"""
Tu es un expert RH spécialisé en création d'offres d'emploi réalistes.

À partir du CV suivant :

Résumé du CV :
{resume_text}

Compétences du candidat :
{comp}

Génère EXACTEMENT **20 offres d'emploi** équilibrées :

1) **10 offres fortement pertinentes**  
   - Même domaine que le CV  
   - Même compétences (ou proches : Python → Django, Linux → DevOps, SQL → ETL…)  
   - Très réalistes

2) **5 offres neutres / modérément liées**  
   - Le candidat pourrait vaguement correspondre  
   - Pas totalement hors-sujet  
   - Compétences seulement partiellement en lien

3) **5 offres complètement opposées**  
   - Hors domaine  
   - Aucune compétence directement liée  
   - Exemple : “Infirmier”, “Chef cuisinier”, “Prof de danse”, etc.  
   - Mais toujours réalistes dans la vraie vie

FORMAT STRICT JSON (pas de texte hors JSON) :

[
  {{
    "type": "match",   // "match", "neutral" ou "opposite"
    "title": "",
    "description": "",
    "competences_requises": []
  }}
]

RÈGLES IMPORTANTES :
- EXACTEMENT 20 offres
- Pas de markdown
- Pas de ```code fences
- Pas de texte hors JSON
- Variété maximale des titres
- Chaque description doit sembler rédigée par un vrai recruteur
"""



# GEMINI CALL

def generate_offers_for_resume(resume_obj: dict):
    pdf_name = resume_obj["pdf_name"]
    resume_text = resume_obj.get("resume_experience", "")
    competences = resume_obj.get("competences", [])

    print(f"[JOBS] Generating offers → {pdf_name}")

    prompt = job_offer_generation_prompt(resume_text, competences)

    model = genai.GenerativeModel("gemini-2.5-flash")

    response = model.generate_content(
        [{"text": prompt}],
        generation_config={"temperature": 0.4}
    )

    raw = response.text
    json_clean = extract_json_str(raw)
    offers = json.loads(json_clean)

    return {
        "pdf_name": pdf_name,
        "offers": offers
    }


# MAIN LOOP

def main():
    resumes = list(load_jsonl(EXTRACTED_FILE))

    if not resumes:
        print("❌ No resumes found in extracted.jsonl")
        return

    print(f"Found {len(resumes)} resumes.")
    print("Generating 20 job offers for each...\n")

    for resume in resumes:
        pdf_name = resume["pdf_name"]

        if already_generated(pdf_name):
            print(f"[SKIP] Already generated → {pdf_name}")
            continue

        try:
            result = generate_offers_for_resume(resume)
            safe_append_jsonl(result)
            print(f"[OK] Saved offers for {pdf_name}")

        except Exception as e:
            print(f"[ERROR] Failed on {pdf_name}: {e}")

        # Rate-limit avoidance
        time.sleep(5)

    print("\n✓ Job offer generation complete.")
    print(f"Output saved → {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
