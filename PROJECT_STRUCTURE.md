# Project Structure

This document describes the organized folder structure for the ECON-RESEARCH-LLM project.

## Directory Overview

```
ECON-RESEARCH-LLM/
├── data/                           # All data files
│   ├── raw/                        # Raw PDF files organized by company
│   │   ├── AMD/                    # AMD analyst reports
│   │   └── Uber/                   # Uber analyst reports
│   ├── chunks/                     # Processed JSONL chunk files
│   │   ├── amd_chunks.jsonl
│   │   ├── uber_chunks.jsonl
│   │   ├── uber_chunks_2024.jsonl
│   │   └── uber_onefile_chunks.jsonl
│   └── targets_AMD.csv             # Target data files
│
├── scripts/                        # Python processing scripts
│   ├── chunking/                   # Scripts for chunking PDFs
│   │   ├── chunk_folder.py
│   │   ├── chunk_ms_reports.py
│   │   └── simple_chunker.py
│   ├── analysis/                   # Analysis and extraction scripts
│   │   ├── analyze_chunks_openai.py
│   │   ├── analyze_left_tail.py
│   │   ├── left_tail_analyzer.py
│   │   └── uber_2025_analysis.py
│   └── testing/                    # Testing and validation scripts
│       ├── prompt_tester.py
│       └── test_pipeline.py
│
├── docs/                           # Documentation
│   ├── Chunking.txt
│   └── setup_guide.md
│
├── outputs/                        # Analysis results and reports
│   └── left_tail_AMD.md
│
├── config/                         # Configuration files
│   ├── APIKEY.md
│   └── run_left_tail_oscar.sh
│
├── __pycache__/                    # Python cache (auto-generated)
│
├── README.md                       # Main project README with pipeline diagram
├── PROJECT_STRUCTURE.md            # This file
└── requirements.txt                # Python dependencies
```

## Workflow Guide

### 1. Data Collection
Place raw analyst PDFs in `data/raw/{COMPANY_NAME}/`

### 2. Preprocessing & Chunking
Use scripts in `scripts/chunking/` to convert PDFs to JSONL chunks:
```bash
# From project root
./run_analysis.sh chunk --in data/raw/AMD --ticker AMD

# Or directly (from scripts/chunking/)
python chunk_ms_reports.py --in ../../data/raw/AMD --ticker AMD
```
- Output will be saved to `data/chunks/` by default

### 3. Analysis
Run analysis scripts from project root:
```bash
# Left-tail analysis
./run_analysis.sh left-tail --chunks data/chunks/uber_chunks_2024.jsonl --year 2024 --ticker UBER --out_json outputs/result.json --out_csv outputs/result.csv

# Full analysis
./run_analysis.sh analyze --chunks data/chunks/uber_chunks_2024.jsonl --year 2024 --ticker UBER --out_md outputs/analysis.md --out_csv outputs/summary.csv
```
- Results will be saved to `outputs/`

### 4. Testing
Validate your pipeline with scripts in `scripts/testing/`:
```bash
./run_analysis.sh test
```

## Configuration

- API keys and sensitive config: `config/APIKEY.md`
- Batch/SLURM scripts: `config/*.sh`

## Quick Start

1. Install dependencies: `pip install -r requirements.txt`
2. Set up API keys in `config/APIKEY.md` and export: `export OPENAI_API_KEY="your-key"`
3. Place PDFs in `data/raw/{COMPANY}/`
4. Run chunking: `./run_analysis.sh chunk --in data/raw/COMPANY --ticker COMPANY`
5. Run analysis: `./run_analysis.sh left-tail --chunks data/chunks/COMPANY_chunks.jsonl --year 2024 --ticker COMPANY --out_json outputs/result.json --out_csv outputs/result.csv`

## Helper Script

The `run_analysis.sh` helper script makes it easy to run any analysis from the project root:
- All paths are automatically resolved correctly
- No need to navigate to specific script directories
- See `./run_analysis.sh` for usage examples

## Path Updates

✅ **All scripts have been updated to use the new folder structure:**
- Scripts default to outputting to `data/chunks/` or `outputs/`
- Input paths now expect data in `data/raw/{COMPANY}/`
- All example documentation updated with correct relative paths

## Notes

- The `__pycache__` folder is auto-generated and already in `.gitignore`
- Run scripts from project root using `./run_analysis.sh` for convenience
- Or navigate to the appropriate `scripts/` subdirectory and use relative paths
