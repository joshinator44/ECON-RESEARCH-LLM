#!/usr/bin/env python3
"""
Analyze chunked MS reports with OpenAI, focusing on a target year (2024) and ticker.

Usage:
  export OPENAI_API_KEY="sk-..."
  python analyze_chunks_openai.py \
    --chunks ../../data/chunks/uber_chunks_2024.jsonl \
    --year 2024 \
    --ticker UBER \
    --out_md ../../outputs/uber_2024_analysis.md \
    --out_csv ../../outputs/uber_2024_report_summaries.csv
"""

import os
import json
import argparse
from pathlib import Path
from collections import defaultdict
from typing import List, Dict, Any, Tuple

import pandas as pd
from tqdm import tqdm
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()  # optional; harmless if no .env present


SYSTEM_CHUNK = (
    "You are a careful financial analyst. Extract only Morgan Stanley's views for the requested year. "
    "Be specific and avoid speculation."
)

PROMPT_CHUNK = """Report: {doc_id} | Section: {section}
Focus strictly on analyst views relevant to the year {year}.
From the text below, extract (bullets, concise):
• Stance in {year} (bullish/neutral/bearish)
• Key drivers (demand, take rate, incentives, margins, macro, regulation, competition, unit economics)
• Any {year} metrics/forecasts (growth %, margin %, revenue/EBITDA targets)
• Risks flagged for {year}
• PT/rating changes tied to {year} (if any)

Return 3–6 bullets. If no {year}-specific content, say exactly: "No {year}-specific content in this chunk."

---
{text}
---"""

SYSTEM_REPORT = "You produce a crisp synthesis of Morgan Stanley's 20XX view for a single report. Deduplicate and be precise."

PROMPT_REPORT = """Combine the chunk bullets into one report-level summary for {ticker} in {year}.
Return these sections (short, specific):
1) Stance for {year}
2) Key drivers/themes for {year}
3) {year} metrics/targets (if stated)
4) {year} risks
5) PT/rating info tied to {year} (if present)

Chunks:
---
{bullets}
---"""

SYSTEM_ALL = "You write a precise synthesis for a professor reviewing analyst views across reports."

PROMPT_ALL = """Based on the report-level {year} summaries below, answer:

**What were Morgan Stanley analysts thinking about {ticker} in {year} and why?**

Be specific. Cite repeated themes, concrete drivers, and any metrics that appear multiple times.
Note any disagreements or evolution across the year. Keep to 6–10 bullets.

---
{content}
---"""


def load_chunks(path: Path, year: int, ticker: str) -> List[Dict[str, Any]]:
    data = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            if rec.get("ticker") != ticker:
                continue
            yrs = set(rec.get("years_mentioned") or [])
            # keep if the chunk mentions the year, or always keep and let the model filter:
            if year in yrs or True:
                data.append(rec)
    return data


def group_by_doc(chunks: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    docs = defaultdict(list)
    for ch in chunks:
        docs[ch["doc_id"]].append(ch)
    # sort within doc by position
    for k in docs.keys():
        docs[k] = sorted(docs[k], key=lambda x: x.get("position_in_doc", 0))
    return docs


def ask_openai(client: OpenAI, model: str, system: str, user: str) -> str:
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        temperature=0.2,
    )
    return resp.choices[0].message.content.strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chunks", required=True, help="JSONL emitted by chunker")
    ap.add_argument("--year", type=int, default=2024)
    ap.add_argument("--ticker", default="UBER")
    ap.add_argument("--out_md", default="analysis.md")
    ap.add_argument("--out_csv", default="report_summaries.csv")
    ap.add_argument("--model", default="gpt-4o-mini")
    args = ap.parse_args()

    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    chunks = load_chunks(Path(args.chunks), args.year, args.ticker)
    if not chunks:
        print("No chunks loaded.")
        return

    docs = group_by_doc(chunks)

    report_rows = []
    report_md_sections = []

    for doc_id, chs in tqdm(docs.items(), desc="Analyzing docs"):
        chunk_bullets = []
        # Ask per chunk
        for ch in chs:
            user = PROMPT_CHUNK.format(
                doc_id=doc_id,
                section=ch.get("section", ""),
                year=args.year,
                text=ch["text"],
            )
            try:
                ans = ask_openai(client, args.model, SYSTEM_CHUNK, user)
            except Exception as e:
                ans = f"[error: {e}]"
            chunk_bullets.append(ans)

        # Roll up to report-level
        usable = [x for x in chunk_bullets if f"No {args.year}-specific content" not in x]
        if not usable:
            report_summary = f"{doc_id} → No {args.year}-specific content found."
        else:
            user_report = PROMPT_REPORT.format(
                ticker=args.ticker, year=args.year, bullets="\n\n".join(usable)
            )
            report_summary = ask_openai(client, args.model, SYSTEM_REPORT, user_report)

        report_rows.append({
            "doc_id": doc_id,
            "ticker": args.ticker,
            "year": args.year,
            "summary": report_summary
        })
        report_md_sections.append(f"### {doc_id}\n\n{report_summary}\n")

    # Overall synthesis
    all_content = "\n".join(report_md_sections)
    overall = ask_openai(
        client, args.model, SYSTEM_ALL,
        PROMPT_ALL.format(year=args.year, ticker=args.ticker, content=all_content)
    )

    # Write outputs
    with open(args.out_md, "w", encoding="utf-8") as f:
        f.write(f"# {args.ticker} – Morgan Stanley Analyst Views ({args.year})\n\n")
        f.write("## Overall synthesis\n\n")
        f.write(overall + "\n\n")
        f.write("## Per-report summaries\n\n")
        f.write(all_content)

    pd.DataFrame(report_rows).to_csv(args.out_csv, index=False)

    print(f"✅ Wrote Markdown → {args.out_md}")
    print(f"✅ Wrote CSV      → {args.out_csv}")


if __name__ == "__main__":
    main()
