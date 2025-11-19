# Efficient Analyzer - Quick Start Guide

## Overview

The efficient analyzer uses a **two-phase approach**:
1. **EXTRACT** (expensive, run once): Process chunks with LLM to extract structured data
2. **QUERY** (free, instant): Run fast queries on cached data

This saves money and time by avoiding repeated LLM calls for the same data.

---

## Phase 1: Extract Data (Run Once)

This processes your chunks and costs money (LLM calls), but only needs to be done once:

```bash
cd /Users/joshuata/Desktop/ECON-RESEARCH-LLM

python3 Rafael_Test/efficient_analyzer.py extract \
  --chunks Rafael_Test/outputs/apple_2025_chunks.jsonl \
  --cache Rafael_Test/outputs/apple_cache.json \
  --model gpt-4o-mini
```

**What it does:**
- Reads all chunks from the JSONL file
- Calls LLM once per chunk to extract:
  - Price targets (base, bull, bear, current)
  - Upside drivers
  - Downside risks  
  - Valuation methods
  - Time references
- Saves structured data to cache file

**Cost estimate:** ~$0.10-0.50 per report depending on length

---

## Phase 2: Query Data (Instant & Free)

Once you have the cache, run queries instantly without LLM costs:

```bash
python3 Rafael_Test/efficient_analyzer.py query \
  --cache Rafael_Test/outputs/apple_cache.json
```

This opens an **interactive menu** with these options:

### Available Queries

**1. Upside/Downside Ratio**
- Shows ratio of upside drivers to downside risks
- Bull/Bear price target ratio
- Per report analysis

**2. Price Targets Over Time**
- Base, Bull, Bear case targets
- Min/max ranges
- Time frame references

**3. Lowest to Mean Ratio**
- Compares lowest target to average across all reports
- Shows how bearish the most pessimistic view is

**4. Case Distribution**
- Percentage of reports with base/bull/bear cases
- Helps understand data completeness

**5. Report Summary**
- Focused summary of specific report or all reports
- Price targets (base/bull/bear)
- Main upside drivers (top 5)
- Main downside risks (top 5)
- Valuation methods used

**6. All Queries**
- Runs all queries at once

---

## One-Step Mode (Both Phases)

If you want to extract and query in one command:

```bash
python3 Rafael_Test/efficient_analyzer.py analyze \
  --chunks Rafael_Test/outputs/apple_2025_chunks.jsonl \
  --cache Rafael_Test/outputs/apple_cache.json
```

This will:
1. Extract data (if cache doesn't exist or you want to refresh)
2. Open interactive query mode

---

## Example Usage Session

```bash
# First time: Extract data
$ python3 Rafael_Test/efficient_analyzer.py extract \
    --chunks Rafael_Test/outputs/apple_2025_chunks.jsonl \
    --cache Rafael_Test/outputs/apple_cache.json

📊 Extracting structured data from chunks...
   Model: gpt-4o-mini
   Total chunks: 45

[1/3] Processing: 2025-01-15-AAPL.pdf (15 chunks)
   ✓ Found 3 base targets, 5 drivers, 4 risks
[2/3] Processing: 2025-02-20-AAPL.pdf (18 chunks)
   ✓ Found 2 base targets, 6 drivers, 3 risks
[3/3] Processing: 2025-03-10-AAPL.pdf (12 chunks)
   ✓ Found 1 base targets, 4 drivers, 5 risks

✅ Extraction complete!
💾 Cache saved to: Rafael_Test/outputs/apple_cache.json

# Later: Run queries (instant, free)
$ python3 Rafael_Test/efficient_analyzer.py query \
    --cache Rafael_Test/outputs/apple_cache.json

📂 Loading cache from: Rafael_Test/outputs/apple_cache.json

✅ Cache loaded!
   Extracted: 2025-11-19T10:30:00
   Documents: 3
   Model: gpt-4o-mini

============================================================
🔍 INTERACTIVE QUERY MODE
============================================================

Available queries:
  1. Upside/downside ratio
  2. Price targets over time
  3. Lowest to mean ratio
  4. Case distribution (base/bull/bear)
  5. Report summary
  6. All queries
  q. Quit

------------------------------------------------------------

Enter choice (1-6 or q): 5
Enter document ID (or press Enter for all): 

📝 Report Summary
============================================================

📄 2025-01-15-AAPL.pdf
------------------------------------------------------------

💰 Price Targets:
   Base: $225.00
   Bull: $250.00
   Bear: $195.00

📈 Main Upside Drivers:
   • Strong iPhone 16 sales momentum
   • Services revenue growth acceleration
   • AI features driving upgrade cycle
   • Expanding margins in wearables
   • China market recovery

📉 Main Downside Risks:
   • Regulatory pressure in EU
   • Supply chain constraints
   • FX headwinds
   • Competitive pressure in China

🔬 Valuation Methods: DCF, P/E multiple, Sum-of-parts

[... more reports ...]

Enter choice (1-6 or q): q

👋 Goodbye!
```

---

## Tips

### Refresh Cache
If you add new chunks or want to re-extract with a different model:
```bash
# Just run extract again - it will overwrite the cache
python3 Rafael_Test/efficient_analyzer.py extract \
  --chunks Rafael_Test/outputs/new_chunks.jsonl \
  --cache Rafael_Test/outputs/apple_cache.json \
  --model gpt-4o  # Use better model
```

### Multiple Companies
Create separate caches for each company:
```bash
# Apple
python3 Rafael_Test/efficient_analyzer.py extract \
  --chunks Rafael_Test/outputs/apple_chunks.jsonl \
  --cache Rafael_Test/outputs/apple_cache.json

# AMD
python3 Rafael_Test/efficient_analyzer.py extract \
  --chunks data/chunks/amd_chunks.jsonl \
  --cache Rafael_Test/outputs/amd_cache.json

# Then query each separately
python3 Rafael_Test/efficient_analyzer.py query --cache Rafael_Test/outputs/apple_cache.json
python3 Rafael_Test/efficient_analyzer.py query --cache Rafael_Test/outputs/amd_cache.json
```

### Check Cache Contents
The cache is just JSON, so you can inspect it:
```bash
cat Rafael_Test/outputs/apple_cache.json | python3 -m json.tool | less
```

---

## Cost Comparison

### Old Way (rafael_analyzer.py)
- **Every query costs money**: Each question processes all chunks with LLM
- Example: 3 questions × 45 chunks = 135 LLM calls
- Cost: ~$0.50 per query session

### New Way (efficient_analyzer.py)
- **Extract once**: 45 LLM calls (one-time cost ~$0.20)
- **Query unlimited**: Free and instant
- Cost: ~$0.20 total, then free forever

**Savings:** 95%+ cost reduction for multiple queries!

---

## Advantages

✅ **Much cheaper** - Pay once, query unlimited times  
✅ **Much faster** - Queries run instantly  
✅ **Better for experimentation** - Try different analyses without cost  
✅ **Reproducible** - Same cache gives same results  
✅ **Offline capable** - Query without internet after extraction  
✅ **Structured data** - Easy to export, analyze, or visualize  

---

## Next Steps

After getting familiar with the tool, you can:

1. **Export data** - Cache is JSON, easy to load in Python/R for custom analysis
2. **Combine caches** - Merge multiple company caches for cross-company analysis
3. **Build dashboards** - Use the structured data for visualization
4. **Time series analysis** - Track metrics across multiple report dates
5. **Statistical analysis** - Run regressions on upside/downside factors vs. price targets

Happy analyzing! 🚀
