import os
import base64
import io
import csv
from pathlib import Path
from pdf2image import convert_from_bytes
import google.generativeai as genai
from dotenv import load_dotenv

import json
import re

load_dotenv()

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

DATASET_OUTPUT = "dataset.csv"
PDF_FOLDER = "data/pdfs"

MODEL = genai.GenerativeModel("gemini-2.5-flash")

def extract_json_str(raw: str) -> str:
    """Extract strongest JSON block from Gemini output safely."""

    # strip possible markdown wrappers
    cleaned = raw.replace("```json", "")
    cleaned = cleaned.replace("```", "")
    cleaned = cleaned.strip()

    # find first JSON object OR array
    match = re.search(r"(\{.*\}|\[.*\])", cleaned, flags=re.DOTALL)
    if not match:
        raise ValueError(f"NO JSON DETECTED:\n{raw}")

    json_str = match.group(1).strip()

    # sometimes Gemini appends garbage AFTER JSON -> strip trailing junk
    # find last closing brace/bracket
    brace_end = max(json_str.rfind("}"), json_str.rfind("]"))
    json_str = json_str[: brace_end + 1]

    return json_str



# --------------------------------------------------------
# prompt 1: extract resume core experience
# --------------------------------------------------------
def prompt_extract():
    return """
Tu es un expert RH.

Extrait le résumé de l'expérience professionnelle.
FORMAT STRICT JSON:
{
  "resume_experience": "",
  "competences": []
}
IMPORTANT:
- PAS de texte hors JSON
- PAS d’explication
"""


# --------------------------------------------------------
# prompt 2: generate 20 job offers
# --------------------------------------------------------
def prompt_generate_jobs(resume_text: str):
    return f"""
Tu es un expert en recrutement.

À partir du texte de CV suivant:

{resume_text}

Génère 20 offres d'emploi différentes,
dans ce format STRICT JSON:

[
  {{ "job_title": "", "job_description": "" }},
  ...
]

Règles:
- 7 offres fortement liées
- 7 moyennement liées
- 4 faiblement liées
- 2 totalement hors sujet
- Français
- PAS de texte hors JSON
"""


# --------------------------------------------------------
# prompt 3: score each pair automatically
# --------------------------------------------------------
def prompt_score(resume: str, job: str):
    return f"""
Tu es un expert RH.

RESUME:
{resume}

OFFRE:
{job}

Score la pertinence entre 0 et 100.

FORMAT STRICT JSON:
{{ "score": 0 }}

PAS de texte hors JSON
"""


# --------------------------------------------------------
def read_pdf_first_page(path: str):
    with open(path, "rb") as f:
        pages = convert_from_bytes(f.read(), dpi=150, fmt="png")
        buf = io.BytesIO()
        pages[0].save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")


# --------------------------------------------------------
def call_gemini(prompt, img=None):
    parts = [{"text": prompt}]
    if img:
        parts.append({"inline_data": {"mime_type": "image/png", "data": img}})
    return MODEL.generate_content(parts, generation_config={"temperature": 0}).text


# --------------------------------------------------------
def run():
    pdfs = [f for f in os.listdir(PDF_FOLDER) if f.endswith(".pdf")]

    with open(DATASET_OUTPUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["resume_text", "job_title", "job_description", "score"])

        for idx, pdf in enumerate(pdfs, start=1):
            print(f"\n[{idx}/{len(pdfs)}] extracting → {pdf}")

            b64 = read_pdf_first_page(os.path.join(PDF_FOLDER, pdf))

            extract_raw = call_gemini(prompt_extract(), b64)
            extract = json.loads( extract_json_str(extract_raw) )  # JSON is safe because Gemini forced strict

            resume_text = extract["resume_experience"]

            print(" → generating 20 offers…")
            jobs_raw = call_gemini(prompt_generate_jobs(resume_text))
            jobs = json.loads( extract_json_str(jobs_raw) )


            for j in jobs:
                score_raw = call_gemini(prompt_score(
                    resume_text,
                    j["job_description"]
                ))
                score = json.loads( extract_json_str(score_raw) )["score"]


                writer.writerow([
                    resume_text,
                    j["job_title"],
                    j["job_description"],
                    score
                ])

                print(f"   saved | {score}")


if __name__ == "__main__":
    run()
