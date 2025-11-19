# Rafael Test - Efficient Analyzer

---

## 📁 Files You Need

### **🚀 START HERE: `QUICK_START.md`**
→ **Read this first!** Step-by-step instructions for Professor La Porta

### **💻 `efficient_analyzer.py`**
→ The main analyzer script (you run this)

### **📊 `outputs/`**
→ Folder containing chunk files and cache files
- `apple_2025_chunks.jsonl` - Pre-chunked Apple reports (ready to analyze)
- `apple_cache.json` - Cached extracted data (created after first run)
- You can also analyze AMD, Uber, or any company - see QUICK_START.md

### **📚 `archive/`**
→ Old/reference files (ignore these - kept for reference only)

---

## 🎯 Two Commands You Need

### **Step 1: Extract Data** (One-Time, ~$3, 15 min)
```bash
export OPENAI_API_KEY="your-key-here"

/usr/local/bin/python3 Rafael_Test/efficient_analyzer.py extract \
  --chunks Rafael_Test/outputs/apple_2025_chunks.jsonl \
  --cache Rafael_Test/outputs/apple_cache.json
```
This processes all reports and costs money, but **only run once**.

### **Step 2: Query Data** (Unlimited, Free, Instant)
```bash
/usr/local/bin/python3 Rafael_Test/efficient_analyzer.py query \
  --cache Rafael_Test/outputs/apple_cache.json
```
After extraction, run this to ask questions. **Free and instant!**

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

## Works with Any Company!

The analyzer isn't limited to Apple - it works with **any chunk file**:
- AMD reports in `data/chunks/amd_chunks.jsonl`
- Uber reports in `data/chunks/uber_chunks_2024.jsonl`
- Any new PDFs you chunk yourself (see QUICK_START.md for instructions)

Just change the `--chunks` and `--cache` parameters to point to different files!

## For More Help

- Read **`QUICK_START.md`** for step-by-step instructions and examples with different companies
- Read **`archive/EFFICIENT_ANALYZER_GUIDE.md`** for technical details
- Ask Josh if you need help setting up or have questions

---

**Note for Josh:** The Apple 2025 data extraction is currently running. Once complete, Professor La Porta can start querying the cache immediately.
