#!/usr/bin/env python3
"""
rafael_analyzer.py

Simple script for Professor La Porta to test prompts on a set of
pre-chunked analyst reports.

Usage (from project root):

  python3 Rafael_Test/rafael_analyzer.py \
    --chunks "Rafael_Test/outputs/rafael_chunks.jsonl" \
    --out_md "Rafael_Test/outputs/rafael_results.md"

The script will then ask you to type a question/prompt.
"""

import argparse
import json
import os
from pathlib import Path
from collections import defaultdict

from openai import OpenAI


SYSTEM_PROMPT = """You are a helpful research assistant for a finance professor.
You analyze equity analyst reports and answer questions ONLY using the provided text.
Be concise and focus on economically meaningful content (valuation, risks, upside/downside, etc.)."""

NO_INFO_TOKEN = "NO_RELEVANT_INFO"


def load_chunks(chunks_path: Path):
    """Load chunk records from a JSONL file."""
    chunks = []
    with chunks_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            chunks.append(rec)
    return chunks


def ask_llm_about_chunk(client, model: str, doc_id: str, chunk_id: int,
                        prompt: str, text: str) -> str:
    """
    Ask the LLM about a single chunk.

    Returns the answer text, or NO_INFO_TOKEN if nothing relevant.
    """
    user_content = (
        f"Report: {doc_id}, chunk {chunk_id}\n\n"
        f"Professor's question:\n{prompt}\n\n"
        f"TEXT FROM REPORT:\n{text}\n\n"
        f"If this text does NOT contain information that helps answer the question, "
        f"reply with exactly '{NO_INFO_TOKEN}'. "
        f"Otherwise, provide a brief, precise answer using only this text."
    )

    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
        temperature=0.1,
    )

    answer = resp.choices[0].message.content.strip()
    return answer


def main():
    parser = argparse.ArgumentParser(
        description="Interactively ask prompts about chunked analyst reports."
    )
    parser.add_argument(
        "--chunks",
        required=True,
        help="Path to JSONL file with chunks (output of rafael_chunker.py)",
    )
    parser.add_argument(
        "--out_md",
        required=True,
        help="Output markdown file with answers",
    )
    parser.add_argument(
        "--model",
        default="gpt-4o-mini",
        help="OpenAI model name (default: gpt-4o-mini)",
    )

    args = parser.parse_args()
    chunks_path = Path(args.chunks)
    out_md_path = Path(args.out_md)
    out_md_path.parent.mkdir(parents=True, exist_ok=True)

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("ERROR: OPENAI_API_KEY not set in environment.")
        print("Please ask Josh to set this up.")
        return

    client = OpenAI(api_key=api_key)

    # Ask the professor for a question
    print("Enter the question or prompt you want to ask about these reports.")
    print("(Example: 'What are the main upside and downside drivers for Apple in these reports?')")
    user_prompt = input("> ").strip()
    if not user_prompt:
        print("No prompt entered. Exiting.")
        return

    # Load chunks
    print(f"\nLoading chunks from: {chunks_path}")
    chunks = load_chunks(chunks_path)
    if not chunks:
        print("No chunks found in the file. Exiting.")
        return

    # Group chunks by document
    chunks_by_doc = defaultdict(list)
    for rec in chunks:
        doc_id = rec.get("doc_id", "unknown_report")
        chunks_by_doc[doc_id].append(rec)

    print(f"Found {len(chunks_by_doc)} report(s) in the chunks file.")
    print("Querying the LLM... This may take a little time.\n")

    # Collect answers per document
    answers_by_doc = defaultdict(list)

    for doc_id, doc_chunks in chunks_by_doc.items():
        print(f"Analyzing report: {doc_id}  ({len(doc_chunks)} chunks)")
        for rec in doc_chunks:
            chunk_id = rec.get("chunk_id", 0)
            text = rec.get("text", "")

            if not text.strip():
                continue

            try:
                answer = ask_llm_about_chunk(
                    client=client,
                    model=args.model,
                    doc_id=doc_id,
                    chunk_id=chunk_id,
                    prompt=user_prompt,
                    text=text,
                )
            except Exception as e:
                print(f"  [Error on {doc_id} chunk {chunk_id}: {e}]")
                continue

            if answer and answer != NO_INFO_TOKEN:
                answers_by_doc[doc_id].append(answer)

    # Write markdown output
    with out_md_path.open("w", encoding="utf-8") as f:
        f.write(f"# Rafael Prompt Results\n\n")
        f.write(f"**Prompt:** {user_prompt}\n\n")
        f.write(f"Total reports analyzed: {len(chunks_by_doc)}\n\n")
        f.write("---\n\n")

        for doc_id, answers in answers_by_doc.items():
            f.write(f"## Report: {doc_id}\n\n")

            if not answers:
                f.write("_No relevant information found for this prompt in this report._\n\n")
                continue

            # Combine all chunk-level answers into one brief summary using the LLM
            combined_text = "\n".join(f"- {a}" for a in answers)

            try:
                summary_resp = client.chat.completions.create(
                    model=args.model,
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "You are summarizing answers that were extracted from different "
                                "parts of the SAME analyst report."
                            ),
                        },
                        {
                            "role": "user",
                            "content": (
                                f"Professor's original question:\n{user_prompt}\n\n"
                                f"Below are multiple notes extracted from different chunks of this report "
                                f"that are relevant to the question. Please write a short, coherent summary "
                                f"(1–2 paragraphs) that combines them:\n\n"
                                f"{combined_text}"
                            ),
                        },
                    ],
                    temperature=0.1,
                )
                summary = summary_resp.choices[0].message.content.strip()
            except Exception as e:
                summary = (
                    "Error while summarizing this report. Here are the raw notes:\n\n"
                    + combined_text
                    + f"\n\n(Error: {e})"
                )

            f.write(summary + "\n\n---\n\n")

    print(f"\n✅ Done. Results written to: {out_md_path}")


if __name__ == "__main__":
    main()
