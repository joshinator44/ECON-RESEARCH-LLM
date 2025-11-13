import json
import os
from openai import OpenAI

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def run_prompt(chunks_file, year=2024):
    summaries = []
    with open(chunks_file, "r") as f:
        for line in f:
            chunk = json.loads(line)["text"]
            prompt = f"""
You are analyzing Morgan Stanley analyst reports.
Focus on Uber in the year {year}.
From the following chunk, extract what analysts were thinking or feeling (sentiment, expectations, risks, drivers).
If irrelevant, return 'No relevant info'.

Chunk:
{chunk}
"""
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                temperature=0
            )
            summaries.append(response.choices[0].message.content.strip())

    # Combine into one overall summary
    combined_prompt = f"""
You are summarizing analyst sentiment about Uber in {year}.
Here are the chunk-level notes:

{summaries}

Write a concise, clear summary (bullet points).
"""
    final = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": combined_prompt}],
        temperature=0
    )
    return final.choices[0].message.content.strip()

if __name__ == "__main__":
    from pathlib import Path
    chunks_path = Path(__file__).parent.parent.parent / "data" / "chunks" / "uber_chunks.jsonl"
    result = run_prompt(str(chunks_path), year=2024)
    print("=== Analyst Summary for Uber (2024) ===")
    print(result)
