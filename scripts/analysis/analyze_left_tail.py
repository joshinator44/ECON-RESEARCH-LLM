#!/usr/bin/env python3
"""
Analyze a set of chunked reports (JSONL) to extract price targets and
identify left-tail (lowest) base targets, then summarize reasons.

Outputs:
- targets_<ticker>.csv : one row per report with parsed targets (base/bull/bear)
- left_tail_<ticker>.md : markdown summary of the left-tail reports & reasons
"""

import os, re, json, argparse, csv, math
from pathlib import Path
from collections import defaultdict
from statistics import quantiles

from openai import OpenAI

PT_KEYWORDS = re.compile(
    r"\b(price target|pt\b|target price|bear case|base case|bull case|valuation|dcf|multiple|ev\/|pe\b|p\/e)\b",
    re.I
)
RISK_KEYS = re.compile(r"\b(risk|downside|headwind|pressure|decline|slowdown|margin|competition|regulat|rate|discount)\b", re.I)

SYSTEM_PT = (
    "You extract structured price-target data from equity research text. "
    "If a price target is stated, output a strict JSON object with keys: "
    "{'has_target': bool, 'currency': str|null, 'horizon': str|null, 'rating': str|null, "
    "'base': float|null, 'bear': float|null, 'bull': float|null, "
    "'snippets': [{'type':'base|bear|bull|rating|horizon','text':'<<=15 words>>'} ...] }. "
    "Use numbers only (no currency symbols) for base/bear/bull. If multiple targets appear, prefer the most recent/explicit. "
    "If absent, set has_target=false and others null. Be concise and factual."
)

SYSTEM_WHY = (
    "You summarize *why* an analyst's price target is low (left-tail) using only the provided text. "
    "Return a Markdown bullet list covering: valuation method/channel (cash flows vs discount rate vs multiples), "
    "key risks/assumptions, time horizon, and 2-3 short supporting snippets (<=12 words each). "
    "Do not invent content."
)

def load_chunks(jsonl_path: Path):
    docs = defaultdict(list)
    with open(jsonl_path, "r", encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            docs[rec["doc_id"]].append(rec)
    return docs

def filter_chunks_for_pt(chunks):
    # keep chunks that have PT keywords; cap at first ~12 to control cost
    hits = [c for c in chunks if PT_KEYWORDS.search(c["text"])]
    return hits[:12] if len(hits) > 12 else hits

def filter_chunks_for_risk(chunks):
    hits = [c for c in chunks if RISK_KEYS.search(c["text"]) or PT_KEYWORDS.search(c["text"])]
    return hits[:12] if len(hits) > 12 else hits

def ask_json(client: OpenAI, model: str, system: str, user: str):
    resp = client.chat.completions.create(
        model=model,
        temperature=0,
        messages=[{"role": "system", "content": system},
                  {"role": "user", "content": user}],
    )
    txt = resp.choices[0].message.content.strip()
    # try to locate a JSON block
    m = re.search(r"\{.*\}", txt, re.S)
    return json.loads(m.group(0)) if m else {}

def build_ctx(chunks):
    ctx_parts = []
    for c in chunks:
        pg = f"(page {c['page_hint']}) " if c.get("page_hint") else ""
        ctx_parts.append(f"{pg}{c['text']}")
    return "\n---\n".join(ctx_parts)

def percentile_cut(values, p=0.2):
    if not values:
        return None
    if len(values) < 5:
        # with very small samples, just pick min + a small margin
        return sorted(values)[max(0, int(len(values)*p)-1)]
    # statistics.quantiles returns cut points; use p*100%
    q = quantiles(values, n=100)
    idx = max(0, min(98, int(p*100)-1))
    return q[idx]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chunks", required=True, help="JSONL created by chunk_folder.py")
    ap.add_argument("--ticker", required=True)
    ap.add_argument("--model", default="gpt-4o-mini")
    ap.add_argument("--left_tail_p", type=float, default=0.20, help="Bottom p (0.20=bottom 20%)")
    args = ap.parse_args()

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise SystemExit("OPENAI_API_KEY not set")

    client = OpenAI(api_key=api_key)
    docs = load_chunks(Path(args.chunks))

    # 1) Extract price targets per report
    rows = []
    for doc_id, chunks in docs.items():
        pt_chunks = filter_chunks_for_pt(chunks)
        if not pt_chunks:
            rows.append({"doc_id": doc_id, "base": None, "bear": None, "bull": None,
                         "currency": None, "horizon": None, "rating": None, "has_target": False})
            continue
        ctx = build_ctx(pt_chunks)
        prompt = f"From this report text, extract the price target details.\n\n{ctx}\n"
        try:
            js = ask_json(client, args.model, SYSTEM_PT, prompt)
        except Exception as e:
            js = {"has_target": False}

        rows.append({
            "doc_id": doc_id,
            "has_target": js.get("has_target"),
            "currency": js.get("currency"),
            "horizon": js.get("horizon"),
            "rating": js.get("rating"),
            "base": js.get("base"),
            "bear": js.get("bear"),
            "bull": js.get("bull"),
            "snippets": json.dumps(js.get("snippets", []), ensure_ascii=False)
        })

    # 2) Save targets CSV
    csv_path = Path(__file__).parent.parent.parent / "data" / f"targets_{args.ticker}.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["doc_id","has_target","currency","horizon","rating","base","bear","bull","snippets"])
        w.writeheader()
        for r in rows:
            w.writerow(r)
    print(f"✅ Wrote targets → {csv_path}")

    # 3) Compute left-tail set (by base target)
    bases = [r["base"] for r in rows if r.get("base") not in (None, "")]
    bases = [float(x) for x in bases if isinstance(x, (int, float)) or (isinstance(x,str) and re.match(r"^-?\d+(\.\d+)?$", x))]
    if not bases:
        print("⚠️ No base targets parsed; skipping left-tail summary.")
        return
    cutoff = percentile_cut(bases, p=args.left_tail_p)
    if cutoff is None:
        print("⚠️ Could not compute percentile cutoff; skipping left-tail.")
        return

    left_docs = set(r["doc_id"] for r in rows if r.get("base") not in (None,"") and float(r["base"]) <= cutoff)
    print(f"Left-tail cutoff (p={args.left_tail_p:.2f}) = {cutoff:.2f}; #left-tail docs = {len(left_docs)}")

    # 4) For left-tail docs, summarize "why" (risks/valuation channel/horizon) with snippets
    md_lines = [f"# Left-tail Analysis for {args.ticker}",
                f"- Cutoff (bottom {int(args.left_tail_p*100)}%): **{cutoff:.2f}**",
                ""]
    for doc_id in sorted(left_docs):
        risk_ctx = build_ctx(filter_chunks_for_risk(docs[doc_id]))
        q = (f"This report appears to be in the left-tail (low target) for {args.ticker}. "
             f"Summarize briefly why the price target is low, citing key risks, valuation channel, and horizon.\n\n{risk_ctx}\n")
        try:
            why_md = client.chat.completions.create(
                model=args.model,
                temperature=0,
                messages=[{"role":"system","content": SYSTEM_WHY},
                          {"role":"user","content": q}]
            ).choices[0].message.content.strip()
        except Exception as e:
            why_md = f"- (Error summarizing: {e})"

        base_row = next((r for r in rows if r["doc_id"]==doc_id), None)
        base_val = base_row["base"] if base_row else None
        md_lines += [
            f"## {doc_id}",
            f"- Parsed base target: **{base_val}**",
            "",
            why_md,
            ""
        ]

    md_path = Path(__file__).parent.parent.parent / "outputs" / f"left_tail_{args.ticker}.md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))
    print(f"✅ Wrote left-tail summary → {md_path}")

if __name__ == "__main__":
    main()
