# Quick Start Guide for Professor La Porta

## What This Tool Does

The **Efficient Analyzer** lets you ask questions about analyst reports **without paying for each question**:

1. **Extract Once** (costs ~$2-5): Process all reports to pull out price targets, drivers, and risks
2. **Query Forever** (free): Ask unlimited questions instantly using the extracted data

---

## Step 1: Set Up Your API Key

```bash
# Navigate to the project folder
cd /Users/joshuata/Desktop/ECON-RESEARCH-LLM

# Set your OpenAI API key (get this from Josh)
export OPENAI_API_KEY="your-api-key-here"
```

**Note:** You need to set the API key in every new terminal session, or add it to your `.bashrc` file.

---

## Step 2: Extract Data (One-Time Setup)

This processes your reports and costs money, but you only do it **once per set of reports**:

```bash
/usr/local/bin/python3 Rafael_Test/efficient_analyzer.py extract \
  --chunks Rafael_Test/outputs/apple_2025_chunks.jsonl \
  --cache Rafael_Test/outputs/apple_cache.json \
  --model gpt-4o-mini
```

**What happens:**
- Reads all chunks from your reports
- Extracts price targets, upside drivers, downside risks
- Saves everything to a cache file
- **Takes ~5-15 minutes** depending on report count
- **Costs ~$2-5** for 25 reports

**You'll see:**
```
📊 Extracting structured data from chunks...
   Model: gpt-4o-mini
   Total chunks: 2187

[1/25] Processing: 2025-06-25-AAPL.pdf (109 chunks)
   ✓ Found 3 base targets, 5 drivers, 4 risks
[2/25] Processing: 2025-05-02-AAPL.pdf (87 chunks)
   ✓ Found 2 base targets, 6 drivers, 3 risks
...
✅ Extraction complete!
💾 Cache saved to: Rafael_Test/outputs/apple_cache.json
```

---

## Step 3: Query Data (Free & Instant)

Once you have the cache, run queries **instantly and free**:

```bash
/usr/local/bin/python3 Rafael_Test/efficient_analyzer.py query \
  --cache Rafael_Test/outputs/apple_cache.json
```

### Interactive Menu

You'll see this menu:

```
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

Enter choice (1-6 or q):
```

---

## Example Queries

### Query 1: Upside/Downside Ratio

**Question:** "What's the ratio of positive to negative factors?"

**Choose:** `1`

**Output:**
```
📈 Upside to Downside Ratio

📄 2025-06-25-AAPL.pdf
   Upside factors: 8
   Downside factors: 5
   Ratio: 1.60
   Bull/Bear Price Ratio: 1.28

📄 2025-05-02-AAPL.pdf
   Upside factors: 6
   Downside factors: 7
   Ratio: 0.86
   Bull/Bear Price Ratio: 1.15
```

---

### Query 2: Price Targets Over Time

**Question:** "Show me all the price targets"

**Choose:** `2`

**Output:**
```
📊 Price Targets Summary

📄 2025-06-25-AAPL.pdf
   Base Case:   $225.00
                (min: $220.00, max: $230.00)
   Bull Case:   $250.00
   Bear Case:   $195.00
   Current:     $210.00
   Time frame:  2025, Next 12 months

📄 2025-05-02-AAPL.pdf
   Base Case:   $220.00
   Bull Case:   $240.00
   Bear Case:   $190.00
```

---

### Query 3: Lowest to Mean Ratio

**Question:** "How bearish is the most pessimistic view compared to average?"

**Choose:** `3`

**Output:**
```
📉 Lowest to Mean Price Target Ratio

Across all reports:
   Mean base target: $223.50
   Lowest target:    $180.00
   Ratio:            0.81 (81% of mean)

Per report:
   2025-06-25-AAPL.pdf: 0.87
   2025-05-02-AAPL.pdf: 0.91
   2025-04-15-AAPL.pdf: 0.75  ← Most bearish
```

---

### Query 4: Case Distribution

**Question:** "What fraction of reports have base/bull/bear cases?"

**Choose:** `4`

**Output:**
```
📋 Case Distribution

Total reports: 25
   With Base case: 23 (92.0%)
   With Bull case: 18 (72.0%)
   With Bear case: 15 (60.0%)
```

---

### Query 5: Report Summary

**Question:** "Summarize this report with targets, drivers, and risks"

**Choose:** `5`

**Prompt:** `Enter document ID (or press Enter for all):`

**Option A:** Press Enter for all reports

**Option B:** Type specific report name: `2025-06-25-AAPL.pdf`

**Output:**
```
📝 Report Summary

📄 2025-06-25-AAPL.OQ-UBS-Apple Inc.pdf
------------------------------------------------------------

💰 Price Targets:
   Base: $225.00
   Bull: $250.00
   Bear: $195.00

📈 Main Upside Drivers:
   • Strong iPhone 16 sales momentum
   • Services revenue growth acceleration  
   • AI features driving upgrade cycle
   • Expanding margins in wearables segment
   • China market recovery signs

📉 Main Downside Risks:
   • Regulatory pressure in EU markets
   • Supply chain constraints
   • FX headwinds from strong dollar
   • Competitive pressure in China
   • Slower enterprise adoption

🔬 Valuation Methods: DCF, P/E multiple, Sum-of-parts
```

---

### Query 6: All Queries

**Question:** "Show me everything"

**Choose:** `6`

This runs all queries (1-5) in sequence.

---

## Tips

### Multiple Sets of Reports

Create separate caches for different analyses:

```bash
# Apple reports
/usr/local/bin/python3 Rafael_Test/efficient_analyzer.py extract \
  --chunks Rafael_Test/outputs/apple_2025_chunks.jsonl \
  --cache Rafael_Test/outputs/apple_cache.json

# AMD reports
/usr/local/bin/python3 Rafael_Test/efficient_analyzer.py extract \
  --chunks data/chunks/amd_chunks.jsonl \
  --cache Rafael_Test/outputs/amd_cache.json

# Then query each separately
/usr/local/bin/python3 Rafael_Test/efficient_analyzer.py query \
  --cache Rafael_Test/outputs/apple_cache.json
```

### Refresh Data

If you add new reports or want to re-extract:

```bash
# Just run extract again - it overwrites the cache
/usr/local/bin/python3 Rafael_Test/efficient_analyzer.py extract \
  --chunks Rafael_Test/outputs/new_chunks.jsonl \
  --cache Rafael_Test/outputs/apple_cache.json
```

### One Command (Both Steps)

Do extraction and querying in one command:

```bash
/usr/local/bin/python3 Rafael_Test/efficient_analyzer.py analyze \
  --chunks Rafael_Test/outputs/apple_2025_chunks.jsonl \
  --cache Rafael_Test/outputs/apple_cache.json
```

---

## Cost Breakdown

| Activity | Cost | Frequency |
|----------|------|-----------|
| **Extract 25 reports** | ~$2-5 | Once |
| **Query (any number)** | $0 | Unlimited |

**Total:** ~$2-5 per company, then free forever!

**Old way:** Each question session cost $0.50-1.00 and took 2-5 minutes

**New way:** Extract once (~$3), ask unlimited questions instantly and free

---

## Troubleshooting

### "No module named 'openai'"

```bash
/usr/local/bin/python3 -m pip install openai
```

### "OPENAI_API_KEY not set"

```bash
export OPENAI_API_KEY="your-key-here"
```

### Check if extraction is complete

Look for this at the end:
```
✅ Extraction complete!
💾 Cache saved to: Rafael_Test/outputs/apple_cache.json
```

### View raw cache data

The cache is JSON, so you can inspect it:
```bash
cat Rafael_Test/outputs/apple_cache.json | python3 -m json.tool | less
```

---

## Summary

**3 Simple Commands:**

```bash
# 1. Set API key (every new terminal)
export OPENAI_API_KEY="your-key"

# 2. Extract data (once per dataset, costs money)
/usr/local/bin/python3 Rafael_Test/efficient_analyzer.py extract \
  --chunks Rafael_Test/outputs/apple_2025_chunks.jsonl \
  --cache Rafael_Test/outputs/apple_cache.json

# 3. Query data (unlimited, free, instant)
/usr/local/bin/python3 Rafael_Test/efficient_analyzer.py query \
  --cache Rafael_Test/outputs/apple_cache.json
```


