#!/bin/bash
#SBATCH --job-name=left_tail_analysis
#SBATCH --output=logs/left_tail_%A_%a.out
#SBATCH --error=logs/left_tail_%A_%a.err
#SBATCH --time=04:00:00
#SBATCH --partition=batch
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --array=1-10%5  # Process up to 10 batches, 5 at a time

# Left-tail market expectations extraction for analyst reports
# Brown University - Professor Rafael La Porta Research Project

echo "Starting left-tail analysis job on $(hostname)"
echo "Job ID: $SLURM_JOB_ID"
echo "Array Task ID: $SLURM_ARRAY_TASK_ID"
echo "Date: $(date)"

# Load required modules
module load python/3.11
module load cuda/12.1  # If using GPU models

# Set up environment
export WORK_DIR="$HOME/scratch/analyst_llm"
export DATA_DIR="$HOME/data/analyst_llm"
export OUTPUT_DIR="$WORK_DIR/left_tail_outputs"
export LOG_DIR="$WORK_DIR/logs"

# Create necessary directories
mkdir -p "$OUTPUT_DIR"
mkdir -p "$LOG_DIR"
mkdir -p "$WORK_DIR/chunks"

# Navigate to work directory
cd "$WORK_DIR" || exit 1

# Activate virtual environment
source "$HOME/analyst_llm_env/bin/activate"

# Set API key (store this securely!)
export OPENAI_API_KEY="$(cat $HOME/.openai_key)"

# Define ticker array for batch processing
TICKERS=("UBER" "TSLA" "AMZN" "GOOGL" "META" "MSFT" "AAPL" "NVDA" "AMD" "JPM")
YEARS=(2023 2024 2025)

# Get ticker for this array task
TICKER=${TICKERS[$SLURM_ARRAY_TASK_ID-1]}

echo "Processing ticker: $TICKER"

# Function to process a single ticker-year combination
process_ticker_year() {
    local ticker=$1
    local year=$2
    local chunks_file="$WORK_DIR/data/chunks/${ticker}_chunks_${year}.jsonl"
    
    echo "Processing $ticker for year $year..."
    
    # Check if chunks file exists, if not create it
    if [ ! -f "$chunks_file" ]; then
        echo "Creating chunks for $ticker..."
        
        # Find PDFs for this ticker
        PDF_DIR="$DATA_DIR/raw/${ticker}"
        
        if [ -d "$PDF_DIR" ]; then
            python3 scripts/chunking/chunk_ms_reports.py \
                --in "$PDF_DIR" \
                --out "$chunks_file" \
                --ticker "$ticker"
        else
            echo "Warning: PDF directory not found: $PDF_DIR"
            return 1
        fi
    fi
    
    # Run left-tail analysis
    if [ -f "$chunks_file" ]; then
        OUTPUT_JSON="$OUTPUT_DIR/${ticker}_left_tail_${year}.json"
        OUTPUT_CSV="$OUTPUT_DIR/${ticker}_left_tail_${year}.csv"
        
        python3 scripts/analysis/left_tail_analyzer.py \
            --chunks "$chunks_file" \
            --year "$year" \
            --ticker "$ticker" \
            --out_json "$OUTPUT_JSON" \
            --out_csv "$OUTPUT_CSV" \
            --model "gpt-4o-mini"
        
        # Check if analysis succeeded
        if [ $? -eq 0 ]; then
            echo "✅ Completed analysis for $ticker ($year)"
            echo "   JSON: $OUTPUT_JSON"
            echo "   CSV:  $OUTPUT_CSV"
        else
            echo "❌ Failed analysis for $ticker ($year)"
            return 1
        fi
    else
        echo "Error: Chunks file not found: $chunks_file"
        return 1
    fi
}

# Process each year for the assigned ticker
for year in "${YEARS[@]}"; do
    process_ticker_year "$TICKER" "$year"
    
    # Add small delay between API calls to avoid rate limits
    sleep 2
done

# Aggregate results across years for this ticker
echo "Aggregating results for $TICKER..."
python3 - <<EOF
import json
import pandas as pd
import glob

ticker = "$TICKER"
output_dir = "$OUTPUT_DIR"

# Load all years for this ticker
all_data = []
for year in [2023, 2024, 2025]:
    json_file = f"{output_dir}/{ticker}_left_tail_{year}.json"
    try:
        with open(json_file, 'r') as f:
            data = json.load(f)
            all_data.append(data)
    except FileNotFoundError:
        continue

# Create summary
if all_data:
    summary = {
        "ticker": ticker,
        "years_analyzed": [d['metadata']['year'] for d in all_data],
        "total_documents": sum(d['metadata']['num_documents'] for d in all_data),
        "aggregated_stats": {}
    }
    
    # Save aggregated summary
    with open(f"{output_dir}/{ticker}_left_tail_summary.json", 'w') as f:
        json.dump(summary, f, indent=2)
    
    print(f"Created summary for {ticker}")
EOF

echo "Job completed at $(date)"
echo "Results saved to: $OUTPUT_DIR"

# Copy important results to data directory for long-term storage
cp "$OUTPUT_DIR/${TICKER}_left_tail_"*.{json,csv} "$DATA_DIR/results/" 2>/dev/null || true

exit 0