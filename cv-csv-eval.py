#!/usr/bin/env python3
import os
import sys
import csv
import re
import json
import requests
import glob

# ================== LLM REQUEST FUNCTION ==================
def llm_request(prompt: str) -> str:
    """Sends a text prompt to OpenRouter and returns the model's response content."""
    OPENROUTER_API_KEY = os.getenv(
        "OPENROUTER_API_KEY",
        "sk-or-v1-e46442fea31ca19aefae445cbb345a9cf663d8eeed4e6198647"
    )
    MODEL = "meta-llama/llama-4-scout:free"
    ENDPOINT = "https://openrouter.ai/api/v1/chat/completions"

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
    }

    try:
        response = requests.post(ENDPOINT, headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()
    except Exception as e:
        print(f"[LLM ERROR] Could not analyze resume: {e}")
        if response is not None:
            print("Response text:", response.text)
        return ""

# ================== TEXT CLEANING ==================
def clean_text(text: str) -> str:
    """Allow only letters, digits, spaces, and newlines."""
    text = re.sub(r"[^a-zA-Z0-9 \n]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

# ================== PARSING LLM OUTPUT ==================
def parse_scores(output: str):
    """
    Try to extract numeric scores from model output (JSON or CSV-style).
    Returns a dict with all 7 keys, defaulting to 0 if missing.
    """
    keys = [
        "career_objective_score",
        "academic_background_score",
        "professional_experience_score",
        "technical_skills_score",
        "soft_skills_score",
        "seminars_training_score",
        "awards_certifications_score"
    ]
    scores = {k: 0 for k in keys}

    # Case 1: JSON output
    try:
        data = json.loads(output)
        for k in scores:
            val = data.get(k) or data.get(k.replace("_score", ""), 0)
            if isinstance(val, (int, float, str)) and str(val).isdigit():
                scores[k] = int(val)
        return scores
    except json.JSONDecodeError:
        pass

    # Case 2: Comma or space-separated values
    nums = re.findall(r"\d+", output)
    for i, k in enumerate(keys):
        if i < len(nums):
            scores[k] = int(nums[i])

    return scores

# ================== MAIN LOGIC ==================
def main():
    if len(sys.argv) < 2:
        print("Usage: python3 score.py *.txt")
        sys.exit(1)

    output_file = "resume_scores.csv"

    # Define CSV header
    fieldnames = [
        "filename",
        "career_objective_score",
        "academic_background_score",
        "professional_experience_score",
        "technical_skills_score",
        "soft_skills_score",
        "seminars_training_score",
        "awards_certifications_score"
    ]

    with open(output_file, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()

        for pattern in sys.argv[1:]:
            for file_path in glob.glob(pattern):
                try:
                    base_name = os.path.splitext(os.path.basename(file_path))[0]
                    base_name = base_name.replace(" ", "-").replace("_", "-").lower()

                    print(f"[INFO] Processing {base_name}...")

                    with open(file_path, "r", encoding="utf-8") as f:
                        raw_text = f.read()

                    text = clean_text(raw_text)

                    prompt = f"""
                    Analyze the following resume text and grade each section (out of 10):

                    Resume Text:
                    {text}

                    Simply return a JSON with only integer scores (no explanation), in this order:
                    career_objective_score, academic_background_score, professional_experience_score, technical_skills_score, soft_skills_score, seminars_training_score, awards_certifications_score
                    """

                    result = llm_request(prompt)
                    print(f"[MODEL REPLY for {base_name}]:", result)

                    scores = parse_scores(result)
                    scores["filename"] = base_name

                    writer.writerow(scores)

                except Exception as e:
                    print(f"[ERROR] Failed to process {file_path}: {e}")

    print(f"\n[INFO] Processing complete. Results saved to {output_file}")

# ================== ENTRY POINT ==================
if __name__ == "__main__":
    main()
