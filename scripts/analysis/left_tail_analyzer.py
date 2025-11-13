#!/usr/bin/env python3
"""
Extract left-tail market expectations and downside risks from analyst reports.
Focuses on bear case scenarios, downside price targets, and risk factors.

Usage:
  export OPENAI_API_KEY="sk-..."
  python left_tail_analyzer.py \
    --chunks ../../data/chunks/uber_chunks_2024.jsonl \
    --year 2024 \
    --ticker UBER \
    --out_json ../../outputs/uber_left_tail_2024.json \
    --out_csv ../../outputs/uber_left_tail_2024.csv
"""

import os
import json
import argparse
from pathlib import Path
from collections import defaultdict
from typing import List, Dict, Any, Optional
import re

import pandas as pd
from tqdm import tqdm
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()


# System prompts focused on extracting downside/risk information
SYSTEM_RISK_EXTRACTION = """You are a risk-focused financial analyst extracting ONLY downside scenarios, 
risks, and bear case expectations from Morgan Stanley reports. Focus on:
- Negative scenarios and worst-case outcomes
- Downside price targets or bear case valuations
- Risk factors and concerns
- Probability or severity of negative events
- Warning signs or red flags
Be precise with numbers and percentages when mentioned."""

PROMPT_EXTRACT_RISKS = """Report: {doc_id} | Section: {section} | Year: {year}

From the text below, extract ONLY downside/risk information for {ticker}:

1. DOWNSIDE PRICE TARGETS: Any bear case or downside price targets mentioned (with specific numbers)
2. KEY RISKS: Major risks or concerns (regulatory, competitive, operational, macro)
3. NEGATIVE SCENARIOS: Worst-case scenarios or negative outcomes described
4. PROBABILITY/SEVERITY: Any percentages or probabilities assigned to negative events
5. WARNING INDICATORS: Metrics or thresholds that would trigger concern
6. VALUATION RISKS: Concerns about valuation, multiple compression, or overvaluation

Return structured JSON with these exact keys (use null if not found):
{{
  "downside_targets": [{{price, context}}],
  "key_risks": [{{risk, severity, timeframe}}],
  "negative_scenarios": [{{scenario, impact, probability}}],
  "warning_indicators": [{{metric, threshold, implication}}],
  "valuation_concerns": [{{concern, rationale}}]
}}

If NO risk/downside content found, return: {{"no_content": true}}

TEXT:
---
{text}
---"""

SYSTEM_AGGREGATE = """You synthesize left-tail risks and downside scenarios across multiple analyst reports.
Focus on consensus concerns, outlier bear cases, and systematic risks."""

PROMPT_AGGREGATE_RISKS = """Synthesize the left-tail market expectations for {ticker} in {year} based on these risk extractions:

{risk_data}

Create a comprehensive risk profile with:
1. CONSENSUS DOWNSIDE TARGET: Most common bear case price target(s)
2. TAIL RISK SCENARIOS: The worst-case scenarios mentioned (with probabilities if given)
3. SYSTEMATIC RISKS: Risks mentioned across multiple reports
4. RISK RANKING: Order risks by frequency and severity
5. EARLY WARNING SIGNALS: Key metrics to watch for deterioration

Format as structured JSON for quantitative analysis."""


def extract_price_from_text(text: str) -> List[Dict[str, Any]]:
    """Extract price targets and numbers from text using regex."""
    prices = []
    
    # Pattern for price targets like $XX, XX price target, PT of XX
    patterns = [
        r'\$(\d+(?:\.\d+)?)',
        r'price target[^\d]*(\d+(?:\.\d+)?)',
        r'PT[^\d]*(\d+(?:\.\d+)?)',
        r'bear case[^\d]*\$?(\d+(?:\.\d+)?)',
        r'downside[^\d]*\$?(\d+(?:\.\d+)?)',
    ]
    
    for pattern in patterns:
        matches = re.finditer(pattern, text, re.IGNORECASE)
        for match in matches:
            try:
                price = float(match.group(1))
                if 0 < price < 10000:  # Sanity check for reasonable stock prices
                    # Get surrounding context (50 chars before and after)
                    start = max(0, match.start() - 50)
                    end = min(len(text), match.end() + 50)
                    context = text[start:end].strip()
                    prices.append({"price": price, "context": context})
            except (ValueError, IndexError):
                continue
    
    return prices


def parse_llm_json(response: str) -> Dict[str, Any]:
    """Safely parse JSON from LLM response."""
    try:
        # Try to extract JSON from response (LLM might add explanation)
        if '{' in response:
            json_start = response.index('{')
            json_end = response.rindex('}') + 1
            json_str = response[json_start:json_end]
            return json.loads(json_str)
    except (json.JSONDecodeError, ValueError) as e:
        # Fallback: try to extract key information manually
        return {"parse_error": str(e), "raw_response": response}
    return {}


def load_chunks(path: Path, year: int, ticker: str) -> List[Dict[str, Any]]:
    """Load and filter chunks for specific year and ticker."""
    data = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            if rec.get("ticker") != ticker:
                continue
            
            # Keep chunks that mention the year or contain risk-related keywords
            years = set(rec.get("years_mentioned") or [])
            text_lower = rec.get("text", "").lower()
            
            risk_keywords = ["risk", "downside", "bear", "concern", "warning", 
                           "threat", "negative", "decline", "fall", "drop",
                           "worst", "adverse", "unfavorable", "headwind"]
            
            if year in years or any(kw in text_lower for kw in risk_keywords):
                data.append(rec)
    
    return data


def analyze_chunk(client: OpenAI, model: str, chunk: Dict[str, Any], 
                  year: int, ticker: str) -> Dict[str, Any]:
    """Analyze a single chunk for risk information."""
    
    prompt = PROMPT_EXTRACT_RISKS.format(
        doc_id=chunk.get("doc_id", ""),
        section=chunk.get("section", ""),
        year=year,
        ticker=ticker,
        text=chunk.get("text", "")
    )
    
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_RISK_EXTRACTION},
                {"role": "user", "content": prompt}
            ],
            temperature=0.1,  # Low temperature for consistent extraction
            response_format={"type": "json_object"}  # Request JSON format
        )
        
        result = parse_llm_json(response.choices[0].message.content)
        
        # Also extract prices using regex as backup
        extracted_prices = extract_price_from_text(chunk.get("text", ""))
        if extracted_prices and "downside_targets" in result:
            result["extracted_prices"] = extracted_prices
            
        return result
        
    except Exception as e:
        return {"error": str(e), "chunk_id": chunk.get("position_in_doc")}


def aggregate_risks(risk_extractions: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Aggregate risk information across all chunks."""
    
    aggregated = {
        "all_downside_targets": [],
        "risk_frequency": defaultdict(int),
        "all_scenarios": [],
        "all_warnings": [],
        "valuation_concerns": []
    }
    
    for extraction in risk_extractions:
        if "no_content" in extraction or "error" in extraction:
            continue
            
        # Collect downside targets
        if "downside_targets" in extraction and extraction["downside_targets"]:
            aggregated["all_downside_targets"].extend(extraction["downside_targets"])
        
        # Count risk frequencies
        if "key_risks" in extraction and extraction["key_risks"]:
            for risk in extraction["key_risks"]:
                if isinstance(risk, dict) and "risk" in risk:
                    aggregated["risk_frequency"][risk["risk"]] += 1
                    
        # Collect scenarios
        if "negative_scenarios" in extraction and extraction["negative_scenarios"]:
            aggregated["all_scenarios"].extend(extraction["negative_scenarios"])
            
        # Collect warning indicators
        if "warning_indicators" in extraction and extraction["warning_indicators"]:
            aggregated["all_warnings"].extend(extraction["warning_indicators"])
            
        # Collect valuation concerns
        if "valuation_concerns" in extraction and extraction["valuation_concerns"]:
            aggregated["valuation_concerns"].extend(extraction["valuation_concerns"])
    
    # Calculate statistics
    if aggregated["all_downside_targets"]:
        prices = []
        for target in aggregated["all_downside_targets"]:
            if isinstance(target, dict) and "price" in target:
                try:
                    prices.append(float(target["price"]))
                except (ValueError, TypeError):
                    continue
        
        if prices:
            aggregated["downside_stats"] = {
                "min_target": min(prices),
                "max_target": max(prices),
                "avg_target": sum(prices) / len(prices),
                "count": len(prices)
            }
    
    # Sort risks by frequency
    aggregated["top_risks"] = sorted(
        aggregated["risk_frequency"].items(), 
        key=lambda x: x[1], 
        reverse=True
    )[:10]
    
    return aggregated


def main():
    ap = argparse.ArgumentParser(description="Extract left-tail market expectations from analyst reports")
    ap.add_argument("--chunks", required=True, help="JSONL file with chunked reports")
    ap.add_argument("--year", type=int, default=2024, help="Year to focus on")
    ap.add_argument("--ticker", default="UBER", help="Stock ticker")
    ap.add_argument("--out_json", default="left_tail_analysis.json", help="Output JSON file")
    ap.add_argument("--out_csv", default="left_tail_summary.csv", help="Output CSV file")
    ap.add_argument("--model", default="gpt-4o-mini", help="OpenAI model to use")
    args = ap.parse_args()
    
    # Initialize OpenAI client
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("ERROR: OPENAI_API_KEY not set")
        return
        
    client = OpenAI(api_key=api_key)
    
    # Load chunks
    print(f"Loading chunks from {args.chunks}...")
    chunks = load_chunks(Path(args.chunks), args.year, args.ticker)
    print(f"Loaded {len(chunks)} relevant chunks")
    
    if not chunks:
        print("No chunks found for specified criteria")
        return
    
    # Group by document
    docs = defaultdict(list)
    for chunk in chunks:
        docs[chunk.get("doc_id", "unknown")].append(chunk)
    
    # Analyze chunks
    all_extractions = []
    doc_summaries = []
    
    for doc_id, doc_chunks in tqdm(docs.items(), desc="Analyzing documents"):
        doc_risks = []
        
        for chunk in tqdm(doc_chunks, desc=f"  {doc_id[:30]}...", leave=False):
            extraction = analyze_chunk(client, args.model, chunk, args.year, args.ticker)
            if extraction and "no_content" not in extraction:
                extraction["doc_id"] = doc_id
                extraction["section"] = chunk.get("section", "")
                all_extractions.append(extraction)
                doc_risks.append(extraction)
        
        # Aggregate at document level
        if doc_risks:
            doc_aggregate = aggregate_risks(doc_risks)
            doc_aggregate["doc_id"] = doc_id
            doc_aggregate["ticker"] = args.ticker
            doc_aggregate["year"] = args.year
            doc_summaries.append(doc_aggregate)
    
    # Overall aggregation
    print("\nAggregating results...")
    overall = aggregate_risks(all_extractions)
    overall["ticker"] = args.ticker
    overall["year"] = args.year
    overall["num_documents"] = len(docs)
    overall["num_chunks_analyzed"] = len(all_extractions)
    
    # Prepare final output
    output = {
        "metadata": {
            "ticker": args.ticker,
            "year": args.year,
            "num_documents": len(docs),
            "num_chunks": len(chunks),
            "analysis_date": pd.Timestamp.now().isoformat()
        },
        "left_tail_summary": overall,
        "by_document": doc_summaries,
        "raw_extractions": all_extractions[:50]  # Include sample of raw extractions
    }
    
    # Write JSON output
    with open(args.out_json, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, default=str)
    print(f"✅ Wrote JSON → {args.out_json}")
    
    # Create CSV summary
    if overall.get("downside_stats"):
        csv_data = [{
            "ticker": args.ticker,
            "year": args.year,
            "min_downside_target": overall["downside_stats"]["min_target"],
            "avg_downside_target": overall["downside_stats"]["avg_target"],
            "max_downside_target": overall["downside_stats"]["max_target"],
            "num_targets_found": overall["downside_stats"]["count"],
            "top_risk_1": overall["top_risks"][0][0] if overall["top_risks"] else None,
            "top_risk_2": overall["top_risks"][1][0] if len(overall["top_risks"]) > 1 else None,
            "top_risk_3": overall["top_risks"][2][0] if len(overall["top_risks"]) > 2 else None,
            "num_documents": len(docs),
            "num_risk_mentions": len(all_extractions)
        }]
        
        pd.DataFrame(csv_data).to_csv(args.out_csv, index=False)
        print(f"✅ Wrote CSV → {args.out_csv}")
    
    # Print summary
    print("\n" + "="*60)
    print(f"LEFT-TAIL ANALYSIS SUMMARY: {args.ticker} ({args.year})")
    print("="*60)
    
    if overall.get("downside_stats"):
        stats = overall["downside_stats"]
        print(f"\n📉 DOWNSIDE PRICE TARGETS:")
        print(f"  Min:  ${stats['min_target']:.2f}")
        print(f"  Avg:  ${stats['avg_target']:.2f}")
        print(f"  Max:  ${stats['max_target']:.2f}")
        print(f"  Count: {stats['count']} targets found")
    
    if overall.get("top_risks"):
        print(f"\n⚠️ TOP RISKS (by frequency):")
        for i, (risk, count) in enumerate(overall["top_risks"][:5], 1):
            print(f"  {i}. {risk} (mentioned {count}x)")
    
    if overall.get("all_scenarios"):
        print(f"\n🔴 WORST-CASE SCENARIOS: {len(overall['all_scenarios'])} identified")
    
    print("\n" + "="*60)


if __name__ == "__main__":
    main()