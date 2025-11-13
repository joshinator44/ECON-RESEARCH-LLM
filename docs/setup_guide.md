# Left-Tail Market Expectations Analysis Pipeline
## Brown University - Professor Rafael La Porta Research Project

This pipeline extracts **left-tail market expectations** (downside risks, bear case scenarios, worst-case price targets) from analyst reports using large language models.

## What is "Left-Tail Analysis"?

In financial markets, the "left tail" refers to the negative/loss side of return distributions - essentially the worst-case scenarios and downside risks. This analysis extracts:

- **Bear case price targets** - The lowest price targets analysts mention
- **Downside risks** - Major concerns that could hurt the stock
- **Negative scenarios** - Worst-case outcomes analysts describe  
- **Risk probabilities** - How likely analysts think bad outcomes are
- **Warning signals** - Metrics that would indicate trouble ahead
- **Valuation concerns** - Worries about the stock being overpriced

## Quick Start (Local Testing)

### 1. Test with your existing Uber chunks:
```bash
# Set your API key
export OPENAI_API_KEY="your-key-here"

# Run on existing chunks
python left_tail_analyzer.py \
  --chunks uber_chunks_2024.jsonl \
  --year 2024 \
  --ticker UBER \
  --out_json uber_left_tail_test.json \
  --out_csv uber_left_tail_test.csv
```

### 2. View results:
```bash
# View summary statistics
cat uber_left_tail_test.csv

# Explore detailed JSON output
python -m json.tool uber_left_tail_test.json | less
```

## Full Setup on Oscar

### Step 1: Connect to Oscar
```bash
ssh <your_username>@ssh.ccv.brown.edu
```

### Step 2: Set up project structure
```bash
# Create directories
mkdir -p ~/scratch/analyst_llm/{chunks,left_tail_outputs,logs}
mkdir -p ~/data/analyst_llm/{pdfs,results}

# Navigate to scratch
cd ~/scratch/analyst_llm
```

### Step 3: Install dependencies
```bash
# Load Python module
module load python/3.11

# Create virtual environment
python -m venv ~/analyst_llm_env

# Activate environment
source ~/analyst_llm_env/bin/activate

# Install packages
pip install --upgrade pip
pip install openai pymupdf pandas python-dotenv tiktoken tqdm
```

### Step 4: Transfer your files to Oscar
```bash
# From your local machine
scp left_tail_analyzer.py <username>@ssh.ccv.brown.edu:~/scratch/analyst_llm/
scp chunk_ms_reports.py <username>@ssh.ccv.brown.edu:~/scratch/analyst_llm/
scp run_left_tail_oscar.sh <username>@ssh.ccv.brown.edu:~/scratch/analyst_llm/

# Transfer existing chunks (optional)
scp uber_chunks*.jsonl <username>@ssh.ccv.brown.edu:~/scratch/analyst_llm/chunks/
```

### Step 5: Store API key securely
```bash
# On Oscar, create secure key file
echo "your-openai-api-key" > ~/.openai_key
chmod 600 ~/.openai_key  # Restrict access
```

### Step 6: Submit jobs

#### Single ticker test:
```bash
sbatch run_left_tail_oscar.sh
```

#### Process multiple tickers:
```bash
# Edit the TICKERS array in run_left_tail_oscar.sh, then:
sbatch --array=1-10 run_left_tail_oscar.sh
```

#### Monitor jobs:
```bash
# Check job status
squeue -u $USER

# View output logs
tail -f logs/left_tail_*.out

# Cancel if needed
scancel <job_id>
```

## Understanding the Output

### JSON Output Structure:
```json
{
  "metadata": {
    "ticker": "UBER",
    "year": 2024,
    "num_documents": 15,
    "analysis_date": "2024-01-15"
  },
  "left_tail_summary": {
    "downside_stats": {
      "min_target": 35.0,
      "avg_target": 42.5,
      "max_target": 48.0
    },
    "top_risks": [
      ["regulatory_risk", 12],
      ["competition_from_tesla", 8],
      ["margin_compression", 7]
    ],
    "all_scenarios": [...],
    "warning_indicators": [...]
  },
  "by_document": [...],
  "raw_extractions": [...]
}
```

### CSV Output Columns:
- `ticker`: Stock symbol
- `year`: Analysis year
- `min_downside_target`: Lowest bear case price
- `avg_downside_target`: Average of all downside targets
- `max_downside_target`: Highest bear case price  
- `num_targets_found`: How many price targets were extracted
- `top_risk_1/2/3`: Most frequently mentioned risks
- `num_documents`: Reports analyzed
- `num_risk_mentions`: Total risk extractions

## Customization Options

### Adjust risk focus in `left_tail_analyzer.py`:

1. **Add specific risk categories** to look for:
```python
risk_keywords = [
    "regulatory", "competition", "recession", 
    "your_custom_risk"  # Add your own
]
```

2. **Modify extraction prompts** for your specific needs:
```python
PROMPT_EXTRACT_RISKS = """
# Add custom instructions here
# E.g., "Focus especially on regulatory risks in China"
"""
```

3. **Change OpenAI model** (cost vs quality tradeoff):
```python
--model "gpt-3.5-turbo"  # Cheaper
--model "gpt-4"          # Better quality
```

## Processing Pipeline Flow

```
1. PDF Reports
   ↓
2. chunk_ms_reports.py (chunks into ~1000 tokens)
   ↓
3. left_tail_analyzer.py extracts:
   - Downside price targets
   - Key risks and concerns  
   - Negative scenarios
   - Warning indicators
   ↓
4. Aggregates across documents:
   - Statistical summary
   - Risk frequency analysis
   - Consensus bear case
   ↓
5. Output:
   - Detailed JSON (full analysis)
   - Summary CSV (key metrics)
```

## Tips for Oscar

1. **Manage scratch space** - Files older than 30 days are auto-deleted:
```bash
# Find files at risk of deletion
find ~/scratch/analyst_llm -atime +25

# Move important results to data
mv ~/scratch/analyst_llm/left_tail_outputs/*.json ~/data/analyst_llm/results/
```

2. **Check quotas regularly**:
```bash
checkquota
```

3. **Optimize job resources** based on workload:
- Small test (1-5 documents): 2GB memory, 1 hour
- Medium batch (10-50 docs): 8GB memory, 2 hours  
- Large batch (100+ docs): 16GB memory, 4 hours

4. **Handle API rate limits**:
- Add delays between API calls in the script
- Use job arrays with `%5` to limit concurrent jobs
- Consider using `--model gpt-3.5-turbo` for large batches

## Troubleshooting

### "No chunks found"
- Check ticker matches exactly (case-sensitive)
- Verify chunks file exists and has data
- Check year is mentioned in the chunks

### API errors
- Verify API key is set correctly
- Check for rate limit errors (add delays)
- Ensure you have API credits

### Memory errors on Oscar
- Increase `--mem` in SLURM script
- Process fewer documents at once
- Use smaller model

## Next Steps

1. **Validate results** - Manually check a few reports to verify extraction quality
2. **Expand to more tickers** - Add to the TICKERS array in the SLURM script
3. **Time series analysis** - Track how downside risks evolve over time
4. **Cross-sectional study** - Compare left-tail risks across sectors
5. **Link to market data** - Correlate extracted risks with actual price movements

## Contact & Support

- Oscar support: support@ccv.brown.edu
- SLURM docs: https://docs.ccv.brown.edu/oscar/submitting-jobs
- OpenAI API: https://platform.openai.com/docs

## Academic Output

This pipeline generates data suitable for:
- Panel regression analysis (firm × time × risk)
- Event studies around risk materialization
- Sentiment evolution studies
- Analyst herding behavior research
- Tail risk pricing models

Remember to cite the methodology papers:
- "LLM-Based Extraction of Mental Models" (2025)
- "LLM Strategy Prompting" (2024)