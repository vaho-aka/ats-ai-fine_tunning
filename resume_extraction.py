import os
import json
import time
import base64
import io
import re
from pathlib import Path
from dotenv import load_dotenv
from pdf2image import convert_from_bytes
import google.generativeai as genai

# Load environment
load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

BASE_DIR = Path(__file__).resolve().parent
PDF_DIR = BASE_DIR / "data"
OUT_FILE = BASE_DIR / "data" / "extracted.jsonl"

# UTILITIES

def extract_json_str(raw: str) -> str:
    """Extract valid JSON object from Gemini output."""

    cleaned = raw.replace("```json", "").replace("```", "").strip()
    match = re.search(r"(\{.*\})", cleaned, flags=re.DOTALL)

    if not match:
        raise ValueError(f"[ERROR] No JSON detected:\n{raw}")

    json_str = match.group(1)
    end = json_str.rfind("}")
    return json_str[: end + 1]


def safe_append_jsonl(obj: dict):
    """Append a single item as JSON line."""

    with open(OUT_FILE, "a", encoding="utf8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def already_extracted(pdf_name: str) -> bool:
    if not OUT_FILE.exists():
        return False
    with open(OUT_FILE, "r", encoding="utf8") as f:
        for line in f:
            data = json.loads(line)
            if data.get("pdf_name") == pdf_name:
                return True
    return False


# GEMINI PROMPT

def resume_extract_prompt():
    return """

Tu es un expert en analyse de CV.

Analyse uniquement le contenu du CV fourni (image ci-jointe) et retourne EXCLUSIVEMENT le JSON suivant :

{
"competences": [],
"resume_experience": "resume de l'expérience professionnelle et académique en quelques phrases"
}

RÈGLES OBLIGATOIRES :
  - Ne génère que du JSON valide.
  - AUCUN texte avant ou après le JSON.
  - AUCUNE explication.
  - AUCUN markdown.
  - Aucune phrase hors du JSON.
  - Pas d’invention : utilise strictement les informations visibles dans le CV.
"""


# MAIN EXTRACTION

def extract_resume_from_pdf(pdf_path: Path):
    print(f"[EXTRACT] Processing → {pdf_path.name}")

    pdf_bytes = pdf_path.read_bytes()

    # Convert only FIRST PAGE → PNG
    images = convert_from_bytes(pdf_bytes, dpi=150, fmt="png")
    first_page = images[0]

    buf = io.BytesIO()
    first_page.save(buf, format="PNG")
    b64_image = base64.b64encode(buf.getvalue()).decode("utf-8")

    prompt = resume_extract_prompt()

    model = genai.GenerativeModel("gemini-2.5-flash")
    
    response = model.generate_content(
        [
            {"text": prompt},
            {"inline_data": {"mime_type": "image/png", "data": b64_image}}
        ],
        generation_config={"temperature": 0}
    )

    raw = response.text
    json_clean = extract_json_str(raw)
    data = json.loads(json_clean)

    # Add metadata
    data["pdf_name"] = pdf_path.name

    return data


# RATE-LIMIT SAFE LOOP

def main():
    pdf_files = list(PDF_DIR.glob("*.pdf"))  # limit to FIRST 20

    if not pdf_files:
        print("No PDFs found in /data/")
        return

    for pdf in pdf_files:
        if already_extracted(pdf.name):
            print(f"[SKIP] Already extracted → {pdf.name}")
            continue

        try:
            extracted = extract_resume_from_pdf(pdf)
            safe_append_jsonl(extracted)
            print(f"[OK] Saved → {pdf.name}")

        except Exception as e:
            print(f"[ERROR] Failed on {pdf.name}: {e}")

        # FREE-TIER SAFE DELAY
        time.sleep(5)

    print("\n✓ Extraction complete.")
    print(f"Output saved in → {OUT_FILE}")


if __name__ == "__main__":
    main()
