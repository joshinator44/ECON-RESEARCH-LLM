import fitz  # PyMuPDF
import sys
import json
import re
from pathlib import Path

def chunk_text(text, max_chars=1200, overlap=200):
    """Split text into overlapping chunks."""
    chunks = []
    start = 0
    while start < len(text):
        end = min(len(text), start + max_chars)
        chunk = text[start:end]
        chunks.append(chunk)
        start += max_chars - overlap
    return chunks

def pdf_to_chunks(pdf_path, out_path):
    doc = fitz.open(pdf_path)
    all_text = []
    for i, page in enumerate(doc):
        t = page.get_text("text")
        t = re.sub(r"\s+", " ", t)  # collapse whitespace
        all_text.append(f"[PAGE {i+1}] {t}")
    full_text = "\n".join(all_text)

    chunks = chunk_text(full_text)

    with open(out_path, "w") as f:
        for i, chunk in enumerate(chunks, 1):
            record = {"chunk_id": i, "text": chunk}
            f.write(json.dumps(record) + "\n")

    print(f"✅ Wrote {len(chunks)} chunks to {out_path}")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python simple_chunker.py input.pdf output.jsonl")
        sys.exit(1)
    pdf_to_chunks(sys.argv[1], sys.argv[2])

