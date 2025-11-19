#!/usr/bin/env python3
"""
Extract contributor/firm, analysts, ratings, price targets, and valuation info from mixed AAPL PDFs (local).

Usage:
  export OPENAI_API_KEY="sk-..."
  python extract_apple_analysts_local.py \
    --in_dir "/Users/joshuata/Desktop/ECON-RESEARCH-LLM/Multiple Contributors Apple" \
    --out_dir "/Users/joshuata/Desktop/ECON-RESEARCH-LLM/outputs" \
    --model gpt-4o-mini
"""

import os, re, glob, json, argparse
from pathlib import Path
from datetime import datetime
import fitz  # PyMuPDF
import pandas as pd
import matplotlib.pyplot as plt
from openai import OpenAI
from tqdm import tqdm

# --- Heuristics / regex ---
FN_DATE = re.compile(r'(^|/)(\d{4})-(\d{2})-(\d{2})[-_ ]')
PT_HINTS = re.compile(r'(price\s*target|PT\b|base\s*case|bull|bear|upside|downside|rating|overweight|equal-?weight|buy|hold|sell)', re.IGNORECASE)
AAPL_HINTS = re.compile(r'\b(Apple|AAPL)\b', re.IGNORECASE)

SYSTEM = (
"You are a meticulous equity research report parser. Extract **only** facts explicitly present in the text. "
"Target company is Apple (AAPL). Return strict JSON (no commentary). If data is absent, use null."
)

USER_TMPL = """You will receive snippets from an equity research report about Apple (AAPL).
Extract **only** what the report explicitly states.

Return JSON with **exact** keys:
{{
  "ticker": "AAPL",
  "report_date": "{report_date}",
  "firm": null,
  "lead_analysts": [],
  "other_contributors": [],
  "rating": null,                  // e.g., Overweight, Equal-weight, Buy, Hold, Sell, Neutral
  "base_price_target": null,       // number
  "bull_price_target": null,       // number
  "bear_price_target": null,       // number
  "valuation_methods": [],         // e.g., DCF, EV/EBITDA, SOTP, P/E
  "key_themes": [],                // short phrases; e.g., iPhone cycle, Services growth, margins
  "snippets": []                   // 2-4 short text snippets supporting numbers/claims
}}

Rules:
- Do NOT invent numbers or firms. If ambiguous, leave null.
- If multiple numbers are present, prefer clearly labeled (base/bull/bear). Otherwise, choose the most clearly stated price target as base.
- Analysts: list names as they appear; 'First Last' per person when possible.
- Firm: the bank/brokerage/publisher named on the report.
- Keep answers concise; JSON only.

TEXT:
---
{text}
---"""

def infer_date(path: str) -> datetime|None:
    m = FN_DATE.search(path)
    if m:
        try:
            return datetime(int(m.group(2)), int(m.group(3)), int(m.group(4)))
        except:
            pass
    try:
        return datetime.fromtimestamp(Path(path).stat().st_mtime)
    except:
        return None

def page_texts(pdf_path: str) -> list[str]:
    doc = fitz.open(pdf_path)
    texts = []
    for i in range(len(doc)):
        t = doc[i].get_text("text") or ""
        if not t.strip(): 
            continue
        # Prefer pages mentioning PT/rating/AAPL to cut tokens
        if PT_HINTS.search(t) or AAPL_HINTS.search(t) or i < 2:
            texts.append(t)
    return texts or [(doc[0].get_text("text") or "")]

def compact_text(pages: list[str], max_chars: int = 16000) -> str:
    joined = "\n\n".join(pages)
    joined = re.sub(r'\s+', ' ', joined).strip()
    return joined[:max_chars]

def to_float_or_none(x):
    try:
        v = float(str(x).replace('$','').replace(',','').strip())
        if v <= 0 or v > 100000:  # sanity
            return None
        return v
    except:
        return None

def ask_llm(client, model, report_date_str, text):
    resp = client.chat.completions.create(
        model=model, temperature=0, response_format={"type":"json_object"},
        messages=[
            {"role":"system","content":SYSTEM},
            {"role":"user","content":USER_TMPL.format(report_date=report_date_str, text=text)}
        ],
    )
    content = resp.choices[0].message.content
    try:
        return json.loads(content)
    except:
        return {"parse_error": content}

def plot_targets(df: pd.DataFrame, out_png: str):
    if df.empty: return
    sdf = df.sort_values("report_date")
    plt.figure(figsize=(9,5))
    x = sdf["report_date"]
    if sdf["base_price_target"].notna().any(): plt.plot(x, sdf["base_price_target"], marker="o", label="Base")
    if sdf["bull_price_target"].notna().any(): plt.plot(x, sdf["bull_price_target"], marker="o", label="Bull")
    if sdf["bear_price_target"].notna().any(): plt.plot(x, sdf["bear_price_target"], marker="o", label="Bear")
    plt.title("AAPL – Price Targets Over Time (mixed contributors, 2025)")
    plt.xlabel("Report date")
    plt.ylabel("Price target ($)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(out_png, dpi=160)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in_dir", required=True)
    ap.add_argument("--out_dir", required=True)
    ap.add_argument("--model", default="gpt-4o-mini")
    args = ap.parse_args()

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise SystemExit("ERROR: OPENAI_API_KEY not set")
    client = OpenAI(api_key=api_key)

    pdfs = sorted(glob.glob(os.path.join(args.in_dir, "*.pdf")))
    if not pdfs:
        raise SystemExit(f"No PDFs found in {args.in_dir}")

    rows = []
    raw_records = []
    os.makedirs(args.out_dir, exist_ok=True)

    for pdf in tqdm(pdfs, desc="[AAPL] parsing"):
        date = infer_date(pdf) or datetime(2025,1,1)
        date_str = date.strftime("%Y-%m-%d")
        pages = page_texts(pdf)
        text = compact_text(pages)

        res = ask_llm(client, args.model, date_str, text)
        res["file"] = os.path.basename(pdf)

        # Normalize types
        res["report_date"] = pd.to_datetime(res.get("report_date", date_str), errors="coerce").date()
        res["base_price_target"] = to_float_or_none(res.get("base_price_target"))
        res["bull_price_target"] = to_float_or_none(res.get("bull_price_target"))
        res["bear_price_target"] = to_float_or_none(res.get("bear_price_target"))
        res["firm"] = (res.get("firm") or None)
        res["rating"] = (res.get("rating") or None)

        # Lists
        for k in ["lead_analysts","other_contributors","valuation_methods","key_themes","snippets"]:
            v = res.get(k)
            if not isinstance(v, list):
                res[k] = [v] if v else []

        raw_records.append(res)
        rows.append({
            "ticker": "AAPL",
            "report_date": res["report_date"],
            "file": res["file"],
            "firm": res["firm"],
            "lead_analysts": "; ".join(res["lead_analysts"]),
            "other_contributors": "; ".join(res["other_contributors"]),
            "rating": res["rating"],
            "base_price_target": res["base_price_target"],
            "bull_price_target": res["bull_price_target"],
            "bear_price_target": res["bear_price_target"],
            "valuation_methods": "; ".join(res["valuation_methods"]),
            "key_themes": "; ".join(res["key_themes"]),
        })

    df = pd.DataFrame(rows).sort_values("report_date")
    csv_path = os.path.join(args.out_dir, "aapl_mixed_2025_extracted.csv")
    df.to_csv(csv_path, index=False)

    json_path = os.path.join(args.out_dir, "aapl_mixed_2025_extracted.json")
    with open(json_path, "w") as f:
        json.dump(raw_records, f, indent=2, default=str)

    # Quick plot
    png_path = os.path.join(args.out_dir, "aapl_mixed_2025_targets.png")
    try:
        plot_targets(df, png_path)
    except Exception as e:
        print("Plot error:", e)

    print("Wrote:", csv_path)
    print("Wrote:", json_path)
    print("Wrote:", png_path)

if __name__ == "__main__":
    main()
