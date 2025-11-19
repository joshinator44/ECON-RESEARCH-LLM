
"""
rafael_chunker.py

Simple script to convert a folder of PDF reports into text chunks
that can be analyzed by an LLM.

Usage (from project root):

  python3 Rafael_Test/rafael_chunker.py \
    --pdf_dir "/path/to/reports" \
    --out "Rafael_Test/outputs/rafael_chunks.jsonl"
"""

import argparse
import json
from pathlib import Path
import re

import fitz  # PyMuPDF


def extract_text_from_pdf(pdf_path: Path) -> str:
    """Extract raw text from a PDF file."""
    doc = fitz.open(pdf_path)
    texts = []
    for page in doc:
        t = page.get_text("text") or ""
        texts.append(t)
    doc.close()
    full_text = "\n\n".join(texts)

    # Collapse excessive whitespace
    full_text = re.sub(r"\s+", " ", full_text)
    return full_text.strip()


def simple_chunk_text(text: str, max_words: int = 220, overlap: int = 40):
    """
    Split text into overlapping chunks by word count.

    max_words: number of words per chunk
    overlap: words of overlap between consecutive chunks
    """
    words = text.split()
    if not words:
        return []

    chunks = []
    step = max_words - overlap
    if step <= 0:
        step = max_words  # avoid weird edge case

    start = 0
    while start < len(words):
        end = start + max_words
        chunk_words = words[start:end]
        chunk_text = " ".join(chunk_words).strip()
        if chunk_text:
            chunks.append(chunk_text)
        start += step

    return chunks


def main():
    parser = argparse.ArgumentParser(
        description="Chunk a folder of PDF analyst reports into JSONL text chunks."
    )
    parser.add_argument("--pdf_dir", required=True,
                        help="Folder containing PDF reports")
    parser.add_argument("--out", required=True,
                        help="Output JSONL file for chunks")

    args = parser.parse_args()
    pdf_dir = Path(args.pdf_dir)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    pdf_files = sorted(pdf_dir.glob("*.pdf"))
    if not pdf_files:
        print(f"No PDF files found in: {pdf_dir}")
        return

    print(f"Found {len(pdf_files)} PDF(s) in {pdf_dir}")
    print(f"Writing chunks to: {out_path}")

    with out_path.open("w", encoding="utf-8") as out_f:
        for pdf in pdf_files:
            print(f"Processing: {pdf.name}")
            text = extract_text_from_pdf(pdf)
            chunks = simple_chunk_text(text, max_words=220, overlap=40)

            for idx, chunk in enumerate(chunks):
                rec = {
                    "doc_id": pdf.name,
                    "pdf_path": str(pdf),
                    "chunk_id": idx,
                    "text": chunk,
                }
                out_f.write(json.dumps(rec) + "\n")

    print("✅ Done. Chunks written to:", out_path)


if __name__ == "__main__":
    main()
