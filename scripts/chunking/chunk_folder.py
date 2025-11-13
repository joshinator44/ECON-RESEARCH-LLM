#!/usr/bin/env python3
"""
Chunk every PDF in a folder into small, overlapping pieces.
Writes one JSONL per folder (default: <ticker>_chunks.jsonl).

Each chunk line includes:
- doc_id: filename
- publish_date: parsed from filename prefix like YYYY-MM-DD if present
- ticker: from --ticker
- text: chunk text
- chunk_id: sequential id per doc
- page_hint: carried from "[PAGE N]" markers to help later prompts
"""

import os, re, json, argparse
from pathlib import Path
import fitz  # PyMuPDF

def chunk_text(text: str, max_chars=1200, overlap=200):
    chunks = []
    start = 0
    L = len(text)
    while start < L:
        end = min(L, start + max_chars)
        chunks.append(text[start:end])
        start += max_chars - overlap
    return chunks

def pdf_to_text_with_pages(pdf_path: Path) -> str:
    doc = fitz.open(pdf_path)
    pieces = []
    for i, page in enumerate(doc):
        t = page.get_text("text") or ""
        # normalize whitespace; retain page marker so we can cite it later
        t = re.sub(r"[ \t]+", " ", t)
        pieces.append(f"[PAGE {i+1}]\n{t}\n")
    return "\n".join(pieces)

def parse_date_from_name(name: str) -> str:
    m = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", name)
    return m.group(1) if m else ""

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in_dir", required=True, help="Folder containing PDFs")
    ap.add_argument("--ticker", required=True, help="Ticker label to store")
    ap.add_argument("--out", default=None, help="Output JSONL path (default: <ticker>_chunks.jsonl)")
    ap.add_argument("--max_chars", type=int, default=1200)
    ap.add_argument("--overlap", type=int, default=200)
    args = ap.parse_args()

    in_dir = Path(args.in_dir).expanduser()
    assert in_dir.exists(), f"Input dir not found: {in_dir}"

    # Default output to data/chunks directory
    if args.out:
        out_path = Path(args.out)
    else:
        chunks_dir = Path(__file__).parent.parent.parent / "data" / "chunks"
        chunks_dir.mkdir(parents=True, exist_ok=True)
        out_path = chunks_dir / f"{args.ticker}_chunks.jsonl"
    count_docs = 0
    count_chunks = 0

    with open(out_path, "w", encoding="utf-8") as out_f:
        for pdf in sorted(in_dir.glob("*.pdf")):
            count_docs += 1
            full = pdf_to_text_with_pages(pdf)
            date = parse_date_from_name(pdf.name)
            chunks = chunk_text(full, max_chars=args.max_chars, overlap=args.overlap)
            for j, ch in enumerate(chunks, 1):
                # crude page hint to help later prompts (grab first "[PAGE N]" in this window)
                m = re.search(r"\[PAGE (\d+)\]", ch)
                page_hint = int(m.group(1)) if m else None
                rec = {
                    "doc_id": pdf.name,
                    "publish_date": date,
                    "ticker": args.ticker,
                    "chunk_id": j,
                    "page_hint": page_hint,
                    "text": ch
                }
                out_f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                count_chunks += 1

    print(f"✅ Processed {count_docs} PDFs, wrote {count_chunks} chunks → {out_path}")

if __name__ == "__main__":
    main()
