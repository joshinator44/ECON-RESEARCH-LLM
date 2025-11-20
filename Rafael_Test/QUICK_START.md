# Quick Start - For Professor La Porta

## Two Commands Only

### 1. Extract Data (One Time - Costs ~$3)

```bash
cd /Users/joshuata/Desktop/ECON-RESEARCH-LLM
export OPENAI_API_KEY="your-key-here"

/usr/local/bin/python3 Rafael_Test/efficient_analyzer.py extract \
  --chunks Rafael_Test/outputs/apple_2025_chunks.jsonl \
  --cache Rafael_Test/outputs/apple_cache.json
```

Waits 10-15 minutes. When done, you'll see: `✅ Extraction complete!`

### 2. Ask Questions (Unlimited - Free)

```bash
/usr/local/bin/python3 Rafael_Test/efficient_analyzer.py query \
  --cache Rafael_Test/outputs/apple_cache.json
```

Pick a number from the menu:
- `1` = Positive vs negative factors ratio
- `2` = Price targets (base/bull/bear)
- `3` = Most bearish view vs average
- `4` = Distribution of scenarios
- `5` = Full report summary
- `6` = All of the above

---

## That's It!

Extract once (costs money), then query forever (free).

---

## Other Companies

Want AMD or Uber instead of Apple?

**For AMD:**
```bash
# Extract
/usr/local/bin/python3 Rafael_Test/efficient_analyzer.py extract \
  --chunks data/chunks/amd_chunks.jsonl \
  --cache Rafael_Test/outputs/amd_cache.json

# Query
/usr/local/bin/python3 Rafael_Test/efficient_analyzer.py query \
  --cache Rafael_Test/outputs/amd_cache.json
```

**For Uber:**
```bash
# Extract
/usr/local/bin/python3 Rafael_Test/efficient_analyzer.py extract \
  --chunks data/chunks/uber_chunks_2024.jsonl \
  --cache Rafael_Test/outputs/uber_cache.json

# Query
/usr/local/bin/python3 Rafael_Test/efficient_analyzer.py query \
  --cache Rafael_Test/outputs/uber_cache.json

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

Once you have the cache, run queries **instantly and free** - just point to whichever cache file you created:

**For Apple:**
```bash
/usr/local/bin/python3 Rafael_Test/efficient_analyzer.py query \
  --cache Rafael_Test/outputs/apple_cache.json
```

**For AMD:**
```bash
/usr/local/bin/python3 Rafael_Test/efficient_analyzer.py query \
  --cache Rafael_Test/outputs/amd_cache.json
```

**For Uber:**
```bash
/usr/local/bin/python3 Rafael_Test/efficient_analyzer.py query \
  --cache Rafael_Test/outputs/uber_cache.json
```

---

## Need New Company PDFs Analyzed?

Ask Josh to create chunks from your PDFs. Once you have a `.jsonl` chunk file, just change the paths:

```bash
# Extract
/usr/local/bin/python3 Rafael_Test/efficient_analyzer.py extract \
  --chunks path/to/your_chunks.jsonl \
  --cache Rafael_Test/outputs/your_cache.json

# Query
/usr/local/bin/python3 Rafael_Test/efficient_analyzer.py query \
  --cache Rafael_Test/outputs/your_cache.json


