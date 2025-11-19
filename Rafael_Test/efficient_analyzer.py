#!/usr/bin/env python3
"""
efficient_analyzer.py

Efficient two-phase analyzer:
1. EXTRACT phase: Process chunks once to extract structured data (price targets, drivers, risks)
2. QUERY phase: Run fast queries on cached data without additional LLM calls

Usage:
  # Phase 1: Extract data (run once, costs money)
  python3 Rafael_Test/efficient_analyzer.py extract \
    --chunks Rafael_Test/outputs/apple_2025_chunks.jsonl \
    --cache Rafael_Test/outputs/apple_cache.json

  # Phase 2: Query data (instant, free)
  python3 Rafael_Test/efficient_analyzer.py query \
    --cache Rafael_Test/outputs/apple_cache.json

  # Or do both in one command
  python3 Rafael_Test/efficient_analyzer.py analyze \
    --chunks Rafael_Test/outputs/apple_2025_chunks.jsonl \
    --cache Rafael_Test/outputs/apple_cache.json
"""

import argparse
import json
import os
import re
from pathlib import Path
from collections import defaultdict
from datetime import datetime
from typing import Dict, List, Any, Optional
import statistics

from openai import OpenAI


EXTRACTION_SYSTEM_PROMPT = """You are a precise data extractor for financial analyst reports.
Extract ONLY factual information from the provided text. Return structured JSON only."""

EXTRACTION_USER_PROMPT = """Extract the following from this analyst report chunk:

1. Price Targets (if mentioned):
   - Base case target
   - Bull case target  
   - Bear case target
   - Current price (if mentioned)
   - Currency

2. Upside Drivers (positive factors mentioned)

3. Downside Risks (negative factors, risks, concerns)

4. Valuation Methods mentioned (DCF, multiples, P/E, etc.)

5. Date/Time references (quarters, years, "next year", etc.)

Return STRICTLY this JSON format:
{{
  "price_targets": {{
    "base": <number or null>,
    "bull": <number or null>,
    "bear": <number or null>,
    "current": <number or null>,
    "currency": "<string or null>"
  }},
  "upside_drivers": [<list of brief strings>],
  "downside_risks": [<list of brief strings>],
  "valuation_methods": [<list of methods>],
  "time_references": [<list of time mentions>],
  "has_relevant_info": <true/false>
}}

If no relevant information found, return: {{"has_relevant_info": false}}

TEXT:
{text}"""


def load_chunks(chunks_path: Path) -> List[Dict]:
    """Load chunks from JSONL file."""
    chunks = []
    with chunks_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                chunks.append(json.loads(line))
    return chunks


def extract_structured_data(client: OpenAI, model: str, chunks: List[Dict]) -> Dict[str, Any]:
    """
    Extract structured data from all chunks using LLM.
    This is the expensive operation that runs once.
    """
    print("📊 Extracting structured data from chunks...")
    print(f"   Model: {model}")
    print(f"   Total chunks: {len(chunks)}\n")
    
    # Group by document
    chunks_by_doc = defaultdict(list)
    for chunk in chunks:
        doc_id = chunk.get("doc_id", "unknown")
        chunks_by_doc[doc_id].append(chunk)
    
    extracted_data = {
        "metadata": {
            "extraction_date": datetime.now().isoformat(),
            "model": model,
            "total_chunks": len(chunks),
            "total_documents": len(chunks_by_doc)
        },
        "documents": {}
    }
    
    for doc_idx, (doc_id, doc_chunks) in enumerate(chunks_by_doc.items(), 1):
        print(f"[{doc_idx}/{len(chunks_by_doc)}] Processing: {doc_id} ({len(doc_chunks)} chunks)")
        
        doc_data = {
            "doc_id": doc_id,
            "price_targets": {"base": [], "bull": [], "bear": [], "current": []},
            "upside_drivers": [],
            "downside_risks": [],
            "valuation_methods": [],
            "time_references": [],
            "chunk_count": len(doc_chunks)
        }
        
        for chunk in doc_chunks:
            text = chunk.get("text", "").strip()
            if not text or len(text) < 50:  # Skip very short chunks
                continue
            
            try:
                # Call LLM for extraction
                response = client.chat.completions.create(
                    model=model,
                    messages=[
                        {"role": "system", "content": EXTRACTION_SYSTEM_PROMPT},
                        {"role": "user", "content": EXTRACTION_USER_PROMPT.format(text=text)}
                    ],
                    temperature=0,
                    response_format={"type": "json_object"}
                )
                
                result = json.loads(response.choices[0].message.content)
                
                if not result.get("has_relevant_info", False):
                    continue
                
                # Aggregate price targets
                pt = result.get("price_targets", {})
                if pt.get("base"):
                    doc_data["price_targets"]["base"].append(float(pt["base"]))
                if pt.get("bull"):
                    doc_data["price_targets"]["bull"].append(float(pt["bull"]))
                if pt.get("bear"):
                    doc_data["price_targets"]["bear"].append(float(pt["bear"]))
                if pt.get("current"):
                    doc_data["price_targets"]["current"].append(float(pt["current"]))
                
                # Aggregate drivers and risks
                doc_data["upside_drivers"].extend(result.get("upside_drivers", []))
                doc_data["downside_risks"].extend(result.get("downside_risks", []))
                doc_data["valuation_methods"].extend(result.get("valuation_methods", []))
                doc_data["time_references"].extend(result.get("time_references", []))
                
            except Exception as e:
                print(f"   ⚠️  Error processing chunk: {e}")
                continue
        
        # Deduplicate and compute stats
        doc_data["upside_drivers"] = list(set(doc_data["upside_drivers"]))
        doc_data["downside_risks"] = list(set(doc_data["downside_risks"]))
        doc_data["valuation_methods"] = list(set(doc_data["valuation_methods"]))
        
        # Compute price target statistics
        for target_type in ["base", "bull", "bear", "current"]:
            values = doc_data["price_targets"][target_type]
            if values:
                doc_data["price_targets"][f"{target_type}_mean"] = statistics.mean(values)
                doc_data["price_targets"][f"{target_type}_min"] = min(values)
                doc_data["price_targets"][f"{target_type}_max"] = max(values)
        
        extracted_data["documents"][doc_id] = doc_data
        print(f"   ✓ Found {len(doc_data['price_targets']['base'])} base targets, "
              f"{len(doc_data['upside_drivers'])} drivers, {len(doc_data['downside_risks'])} risks")
    
    print(f"\n✅ Extraction complete!\n")
    return extracted_data


def save_cache(data: Dict, cache_path: Path):
    """Save extracted data to cache file."""
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    with cache_path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    print(f"💾 Cache saved to: {cache_path}")


def load_cache(cache_path: Path) -> Dict:
    """Load cached extracted data."""
    with cache_path.open("r", encoding="utf-8") as f:
        return json.load(f)


def query_upside_downside_ratio(data: Dict):
    """Query: Ratio of upside to downside"""
    print("\n📈 Upside to Downside Ratio\n")
    print("=" * 60)
    
    for doc_id, doc_data in data["documents"].items():
        print(f"\n📄 {doc_id}")
        
        upside_count = len(doc_data["upside_drivers"])
        downside_count = len(doc_data["downside_risks"])
        
        if downside_count > 0:
            ratio = upside_count / downside_count
            print(f"   Upside factors: {upside_count}")
            print(f"   Downside factors: {downside_count}")
            print(f"   Ratio: {ratio:.2f}")
        else:
            print(f"   Upside factors: {upside_count}")
            print(f"   Downside factors: {downside_count}")
            print(f"   Ratio: N/A (no downside risks found)")
        
        # Show bull vs bear targets if available
        pt = doc_data["price_targets"]
        if "bull_mean" in pt and "bear_mean" in pt:
            bull_bear_ratio = pt["bull_mean"] / pt["bear_mean"] if pt["bear_mean"] > 0 else None
            print(f"   Bull/Bear Price Ratio: {bull_bear_ratio:.2f}" if bull_bear_ratio else "   Bull/Bear Price Ratio: N/A")


def query_price_targets_over_time(data: Dict):
    """Query: Price targets over time"""
    print("\n📊 Price Targets Summary\n")
    print("=" * 60)
    
    for doc_id, doc_data in data["documents"].items():
        print(f"\n📄 {doc_id}")
        pt = doc_data["price_targets"]
        
        if "base_mean" in pt:
            print(f"   Base Case:   ${pt['base_mean']:.2f}")
            if pt["base"]:
                print(f"                (min: ${pt['base_min']:.2f}, max: ${pt['base_max']:.2f})")
        
        if "bull_mean" in pt:
            print(f"   Bull Case:   ${pt['bull_mean']:.2f}")
        
        if "bear_mean" in pt:
            print(f"   Bear Case:   ${pt['bear_mean']:.2f}")
        
        if "current_mean" in pt:
            print(f"   Current:     ${pt['current_mean']:.2f}")
        
        # Time references
        if doc_data["time_references"]:
            print(f"   Time frame:  {', '.join(set(doc_data['time_references']))}")


def query_lowest_to_mean_ratio(data: Dict):
    """Query: Ratio of lowest to mean"""
    print("\n📉 Lowest to Mean Price Target Ratio\n")
    print("=" * 60)
    
    all_base_targets = []
    for doc_data in data["documents"].values():
        all_base_targets.extend(doc_data["price_targets"]["base"])
    
    if all_base_targets:
        mean_target = statistics.mean(all_base_targets)
        min_target = min(all_base_targets)
        ratio = min_target / mean_target
        
        print(f"\nAcross all reports:")
        print(f"   Mean base target: ${mean_target:.2f}")
        print(f"   Lowest target:    ${min_target:.2f}")
        print(f"   Ratio:            {ratio:.2f} ({ratio*100:.1f}% of mean)")
    else:
        print("\n⚠️  No base price targets found in data")
    
    print("\nPer report:")
    for doc_id, doc_data in data["documents"].items():
        targets = doc_data["price_targets"]["base"]
        if targets:
            mean_val = statistics.mean(targets)
            min_val = min(targets)
            ratio = min_val / mean_val
            print(f"   {doc_id}: {ratio:.2f}")


def query_case_distribution(data: Dict):
    """Query: Fraction of reports with upside/downside/base cases"""
    print("\n📋 Case Distribution\n")
    print("=" * 60)
    
    total_docs = len(data["documents"])
    has_base = sum(1 for d in data["documents"].values() if d["price_targets"]["base"])
    has_bull = sum(1 for d in data["documents"].values() if d["price_targets"]["bull"])
    has_bear = sum(1 for d in data["documents"].values() if d["price_targets"]["bear"])
    
    print(f"\nTotal reports: {total_docs}")
    print(f"   With Base case: {has_base} ({has_base/total_docs*100:.1f}%)")
    print(f"   With Bull case: {has_bull} ({has_bull/total_docs*100:.1f}%)")
    print(f"   With Bear case: {has_bear} ({has_bear/total_docs*100:.1f}%)")


def query_report_summary(data: Dict, doc_id: Optional[str] = None):
    """Query: Summarize specific report or all reports"""
    print("\n📝 Report Summary\n")
    print("=" * 60)
    
    docs_to_summarize = data["documents"]
    if doc_id:
        if doc_id in data["documents"]:
            docs_to_summarize = {doc_id: data["documents"][doc_id]}
        else:
            print(f"⚠️  Report '{doc_id}' not found")
            return
    
    for doc_id, doc_data in docs_to_summarize.items():
        print(f"\n📄 {doc_id}")
        print("-" * 60)
        
        # Price Targets
        pt = doc_data["price_targets"]
        print("\n💰 Price Targets:")
        if "base_mean" in pt:
            print(f"   Base: ${pt['base_mean']:.2f}")
        if "bull_mean" in pt:
            print(f"   Bull: ${pt['bull_mean']:.2f}")
        if "bear_mean" in pt:
            print(f"   Bear: ${pt['bear_mean']:.2f}")
        
        # Upside Drivers
        if doc_data["upside_drivers"]:
            print("\n📈 Main Upside Drivers:")
            for driver in doc_data["upside_drivers"][:5]:  # Top 5
                print(f"   • {driver}")
        
        # Downside Risks
        if doc_data["downside_risks"]:
            print("\n📉 Main Downside Risks:")
            for risk in doc_data["downside_risks"][:5]:  # Top 5
                print(f"   • {risk}")
        
        # Valuation Methods
        if doc_data["valuation_methods"]:
            print(f"\n🔬 Valuation Methods: {', '.join(doc_data['valuation_methods'])}")
        
        print()


def interactive_query(data: Dict):
    """Interactive query mode"""
    print("\n" + "=" * 60)
    print("🔍 INTERACTIVE QUERY MODE")
    print("=" * 60)
    print("\nAvailable queries:")
    print("  1. Upside/downside ratio")
    print("  2. Price targets over time")
    print("  3. Lowest to mean ratio")
    print("  4. Case distribution (base/bull/bear)")
    print("  5. Report summary")
    print("  6. All queries")
    print("  q. Quit")
    
    while True:
        print("\n" + "-" * 60)
        choice = input("\nEnter choice (1-6 or q): ").strip().lower()
        
        if choice == "q":
            print("\n👋 Goodbye!")
            break
        elif choice == "1":
            query_upside_downside_ratio(data)
        elif choice == "2":
            query_price_targets_over_time(data)
        elif choice == "3":
            query_lowest_to_mean_ratio(data)
        elif choice == "4":
            query_case_distribution(data)
        elif choice == "5":
            doc_id = input("Enter document ID (or press Enter for all): ").strip()
            query_report_summary(data, doc_id if doc_id else None)
        elif choice == "6":
            query_upside_downside_ratio(data)
            query_price_targets_over_time(data)
            query_lowest_to_mean_ratio(data)
            query_case_distribution(data)
            query_report_summary(data)
        else:
            print("❌ Invalid choice")


def main():
    parser = argparse.ArgumentParser(description="Efficient two-phase analyzer")
    parser.add_argument("mode", choices=["extract", "query", "analyze"], 
                       help="extract: process chunks | query: run queries | analyze: both")
    parser.add_argument("--chunks", help="Path to chunks JSONL file")
    parser.add_argument("--cache", required=True, help="Path to cache JSON file")
    parser.add_argument("--model", default="gpt-4o-mini", help="OpenAI model for extraction")
    
    args = parser.parse_args()
    
    if args.mode in ["extract", "analyze"]:
        if not args.chunks:
            print("❌ --chunks required for extract/analyze mode")
            return
        
        # Load API key
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            print("❌ OPENAI_API_KEY not set")
            return
        
        client = OpenAI(api_key=api_key)
        
        # Load and extract
        print(f"📂 Loading chunks from: {args.chunks}")
        chunks = load_chunks(Path(args.chunks))
        
        extracted_data = extract_structured_data(client, args.model, chunks)
        save_cache(extracted_data, Path(args.cache))
    
    if args.mode in ["query", "analyze"]:
        # Load cache
        cache_path = Path(args.cache)
        if not cache_path.exists():
            print(f"❌ Cache file not found: {cache_path}")
            print("   Run with 'extract' or 'analyze' mode first")
            return
        
        print(f"📂 Loading cache from: {cache_path}")
        data = load_cache(cache_path)
        
        print(f"\n✅ Cache loaded!")
        print(f"   Extracted: {data['metadata']['extraction_date']}")
        print(f"   Documents: {data['metadata']['total_documents']}")
        print(f"   Model: {data['metadata']['model']}")
        
        # Interactive query
        interactive_query(data)


if __name__ == "__main__":
    main()
