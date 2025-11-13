#!/usr/bin/env python3
"""
Chunk Morgan Stanley reports folder-by-folder (with progress).

Example with 1 file:
    python chunk_ms_reports.py \
    --file "../../data/raw/Uber/some_report.pdf" \
    --ticker UBER

Example with a folder:
    python chunk_ms_reports.py \
    --in "../../data/raw/Uber" \
    --ticker UBER

Outputs to data/chunks/<ticker>_chunks.jsonl by default.
Outputs one JSONL with metadata: doc_id, chunk_id, year, ticker, text, etc.
"""

import os
import re
import json
import argparse
from pathlib import Path
from typing import List, Dict, Any, Tuple

import fitz  # PyMuPDF
import tiktoken
from tqdm import tqdm

# ---- Token packing targets ----
TARGET_TOKENS = 1000
OVERLAP_TOKENS = 140
MODEL_ENCODING = "cl100k_base"

# ---- Boilerplate to strip (case-insensitive) ----
BOILERPLATE_PATTERNS = [
    r"^morgan stanley does and seeks to do business.*",
    r"^for analyst certification and other important disclosures.*",
    r"^important disclosures.*",
    r"^this report is intended for.*",
    r"^please see additional important information.*",
    r"^©?\s?\d{4}\s?morgan stanley.*",
    r"^mailto:.*",
    r"^https?://.*",
]

# ---- Common section headers (start new section on match) ----
SECTION_HEADER_PATTERNS = [
    r"^key takeaways$",
    r"^what'?s changed$",
    r"^other .* call outs$",
    r"^valuation methodology and risks$",
    r"^risk reward.*$",
    r"^engines running.*$",
    r"^video: .*",
    r"^5 keys .* analyst.*$",
    r"^foodpanda.*$",
]

EXHIBIT_PATTERN = r"^exhibit\s+\d+.*"
YEAR_RE = re.compile(r"\b(20\d{2}|’\d{2}|'\d{2})\b")


# ----------------- Helpers -----------------
def tokenize_count(enc, s: str) -> int:
    return len(enc.encode(s))


def paragraphs(text: str) -> List[str]:
    return [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]


def pack_paragraphs(enc, paras: List[str], max_tokens: int) -> List[str]:
    chunks, cur, cur_tok = [], [], 0
    for p in paras:
        ptok = tokenize_count(enc, p)
        if ptok > max_tokens:
            # hard-split a giant paragraph
            text = p
            while text:
                lo, hi = 1, len(text)
                while lo < hi:
                    mid = (lo + hi) // 2
                    if tokenize_count(enc, text[:mid]) <= max_tokens:
                        lo = mid + 1
                    else:
                        hi = mid
                cut = hi - 1
                chunks.append(text[:cut])
                text = text[cut:]
            continue
        if cur_tok + ptok <= max_tokens:
            cur.append(p); cur_tok += ptok
        else:
            if cur: chunks.append("\n\n".join(cur))
            cur, cur_tok = [p], ptok
    if cur: chunks.append("\n\n".join(cur))
    return chunks


def add_overlap(enc, chunks: List[str], overlap_tokens: int) -> List[str]:
    if overlap_tokens <= 0 or len(chunks) < 2:
        return chunks
    out = [chunks[0]]
    for i in range(1, len(chunks)):
        prev_ids = enc.encode(chunks[i-1])
        tail_text = enc.decode(prev_ids[-overlap_tokens:])
        out.append(tail_text + "\n" + chunks[i])
    return out


def find_years(s: str) -> List[int]:
    years = set()
    for m in YEAR_RE.finditer(s):
        token = m.group(0).strip("’'")
        if len(token) == 2:  # '24 → 2024
            token = "20" + token
        if token.isdigit():
            y = int(token)
            if 2000 <= y <= 2099:
                years.add(y)
    return sorted(years)


def strip_boilerplate(text: str) -> str:
    cleaned = []
    for line in text.splitlines():
        L = line.strip()
        if not L:
            cleaned.append("")
            continue
        if any(re.search(pat, L, re.I) for pat in BOILERPLATE_PATTERNS):
            continue
        cleaned.append(L)
    return "\n".join(cleaned)


def split_into_sections(text: str) -> List[Dict[str, Any]]:
    lines = [ln.strip() for ln in text.splitlines()]
    idxs = []
    for i, ln in enumerate(lines):
        for pat in SECTION_HEADER_PATTERNS:
            if re.match(pat, ln, re.I):
                idxs.append((i, ln))
                break
    if not idxs:
        return [{"header": "Body", "body": "\n".join(lines)}]

    idxs.sort(key=lambda x: x[0])
    sections = []
    for j, (start_idx, header) in enumerate(idxs):
        end_idx = idxs[j+1][0] if j+1 < len(idxs) else len(lines)
        body = "\n".join(lines[start_idx+1:end_idx]).strip()
        sections.append({"header": header, "body": body})
    return sections


def load_pdf_text_with_progress(path: Path) -> tuple[str, dict]:
    """Extract text with a per-page progress bar."""
    doc = fitz.open(path)
    parts = []
    with tqdm(total=doc.page_count, desc=f"Pages {path.name}", leave=False) as pbar:
        for i, page in enumerate(doc):
            try:
                page_text = page.get_text("text") or ""
            except Exception:
                page_text = ""
            page_text = re.sub(r"[ \t]+", " ", page_text)
            parts.append(f"[PAGE {i+1}]\n{page_text}\n")
            pbar.update(1)
    full = "\n".join(parts)

    meta = {"doc_id": path.name, "title": "", "publish_date": "", "analysts": ""}
    try:
        first_text = doc[0].get_text("text") or ""
        m = re.search(r"(20\d{2}-\d{2}-\d{2})", path.name)
        if m: meta["publish_date"] = m.group(1)
        for line in [ln.strip() for ln in first_text.splitlines()]:
            if not line: continue
            if any(re.search(pat, line, re.I) for pat in BOILERPLATE_PATTERNS):
                continue
            meta["title"] = line
            break
    except Exception:
        pass
    return full, meta


def chunk_file(pdf_path: Path, ticker: str) -> List[Dict[str, Any]]:
    raw_text, meta = load_pdf_text_with_progress(pdf_path)
    cleaned = strip_boilerplate(raw_text)
    sections = split_into_sections(cleaned)
    enc = tiktoken.get_encoding(MODEL_ENCODING)

    all_chunks, pos = [], 0
    for sec in sections:
        packed = pack_paragraphs(enc, paragraphs(sec["body"]), TARGET_TOKENS)
        packed = add_overlap(enc, packed, OVERLAP_TOKENS)
        for piece in packed:
            all_chunks.append({
                "doc_id": meta.get("doc_id"),
                "publish_date": meta.get("publish_date"),
                "title": meta.get("title"),
                "ticker": ticker,
                "section": sec["header"],
                "position_in_doc": pos,
                "n_tokens": tokenize_count(enc, piece),
                "years_mentioned": find_years(piece),
                "has_exhibit": bool(re.search(EXHIBIT_PATTERN, piece, re.I)),
                "text": piece,
            })
            pos += 1
    return all_chunks


def iter_pdfs(in_dir: Path) -> List[Path]:
    return sorted([p for p in in_dir.glob("*.pdf")])


# ----------------- CLI -----------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", help="Single PDF to process (preferred for first test)")
    ap.add_argument("--in", dest="in_dir", help="Folder of PDFs")
    ap.add_argument("--out", dest="out_jsonl", help="Output JSONL (default: data/chunks/<ticker>_chunks.jsonl)")
    ap.add_argument("--ticker", default="UBER")
    args = ap.parse_args()
    
    # Set default output path if not provided
    if not args.out_jsonl:
        chunks_dir = Path(__file__).parent.parent.parent / "data" / "chunks"
        chunks_dir.mkdir(parents=True, exist_ok=True)
        args.out_jsonl = str(chunks_dir / f"{args.ticker}_chunks.jsonl")

    # Determine input set
    inputs: List[Path] = []
    if args.file:
        p = Path(args.file)
        if not p.exists():
            print(f"[ERROR] File not found: {p}")
            return
        inputs = [p]
    elif args.in_dir:
        d = Path(args.in_dir)
        if not d.exists():
            print(f"[ERROR] Directory not found: {d}")
            return
        inputs = iter_pdfs(d)
        if not inputs:
            print(f"[WARN] No PDFs in: {d}")
            return
    else:
        print("[ERROR] Provide either --file or --in <dir>")
        return

    # Process with outer progress over files
    with open(args.out_jsonl, "w", encoding="utf-8") as out_f:
        for pdf_path in tqdm(inputs, desc="Files", unit="file"):
            try:
                chunks = chunk_file(pdf_path, args.ticker)
                for ch in chunks:
                    out_f.write(json.dumps(ch, ensure_ascii=False) + "\n")
            except Exception as e:
                print(f"[WARN] Failed {pdf_path.name}: {e}")

    print(f"✅ Wrote chunks → {args.out_jsonl}")


if __name__ == "__main__":
    main()
