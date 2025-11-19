# Rafael Test - Efficient Analyzer

This folder contains tools for Professor La Porta to efficiently analyze analyst reports.

## Files in This Folder

- **`efficient_analyzer.py`** - Main script (two-phase: extract then query)
- **`QUICK_START.md`** - **START HERE** - Simple guide for running the analyzer
- **`EFFICIENT_ANALYZER_GUIDE.md`** - Detailed technical documentation
- **`rafael_chunker.py`** - Converts PDFs into chunks (already done for Apple)
- **`rafael_analyzer.py`** - Old script (slower, more expensive - use new one instead)
- **`outputs/`** - Folder with chunk files and cached data

## Quick Commands

### Extract Data (Run Once, Costs Money)
```bash
export OPENAI_API_KEY="your-key-here"

/usr/local/bin/python3 Rafael_Test/efficient_analyzer.py extract \
  --chunks Rafael_Test/outputs/apple_2025_chunks.jsonl \
  --cache Rafael_Test/outputs/apple_cache.json
```

### Query Data (Unlimited, Free)
```bash
/usr/local/bin/python3 Rafael_Test/efficient_analyzer.py query \
  --cache Rafael_Test/outputs/apple_cache.json
```

## What Questions Can I Ask?

Using the interactive menu, you can instantly get answers to:

1. **Upside/Downside Ratio** - Are analysts more positive or negative?
2. **Price Targets Over Time** - What are the base/bull/bear targets?
3. **Lowest to Mean Ratio** - How bearish is the most pessimistic view?
4. **Case Distribution** - What % of reports have each type of case?
5. **Report Summary** - Show all targets, drivers, and risks

## Why This Is Better

**Old Way (rafael_analyzer.py):**
- Every question processes all chunks with LLM
- Each query session costs ~$0.50-1.00
- Takes 2-5 minutes per question
- Can't explore data freely

**New Way (efficient_analyzer.py):**
- Extract once: ~$2-5 (one time)
- Query forever: $0 (unlimited)
- Queries are instant
- Explore data freely without cost concern

## Example Output

```bash
$ /usr/local/bin/python3 Rafael_Test/efficient_analyzer.py query \
    --cache Rafael_Test/outputs/apple_cache.json

✅ Cache loaded!
   Extracted: 2025-11-19T10:30:00
   Documents: 25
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

Enter choice (1-6 or q): 2

📊 Price Targets Summary

📄 2025-06-25-AAPL.OQ-UBS-Apple Inc.pdf
   Base Case:   $225.00
   Bull Case:   $250.00
   Bear Case:   $195.00
   Current:     $210.00
   Time frame:  2025, Next 12 months
```

## For More Help

- Read **`QUICK_START.md`** for step-by-step instructions
- Read **`EFFICIENT_ANALYZER_GUIDE.md`** for technical details
- Ask Josh if you need help setting up or have questions

---

**Note for Josh:** The Apple 2025 data extraction is currently running. Once complete, Professor La Porta can start querying the cache immediately.
