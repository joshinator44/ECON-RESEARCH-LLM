# Quick Reference Guide

## 📁 Updated File Paths - What Changed

### ✅ Scripts Updated

All Python scripts have been updated to work with the new folder structure. Here's what changed:

#### **Chunking Scripts** (`scripts/chunking/`)
- **Default output**: Now writes to `data/chunks/<ticker>_chunks.jsonl`
- **Input PDFs**: Expects PDFs in `data/raw/<COMPANY>/`
- Updated: `chunk_ms_reports.py`, `chunk_folder.py`

#### **Analysis Scripts** (`scripts/analysis/`)
- **Input chunks**: Read from `data/chunks/*.jsonl`
- **Outputs**: Write to `outputs/` or `data/` as appropriate
- **CSV data**: Writes to `data/targets_<ticker>.csv`
- **Markdown reports**: Writes to `outputs/left_tail_<ticker>.md`
- Updated: `analyze_left_tail.py`, `left_tail_analyzer.py`, `analyze_chunks_openai.py`

#### **Testing Scripts** (`scripts/testing/`)
- Updated to look for chunks in `data/chunks/`
- Test files written to `data/chunks/test_chunk.jsonl`
- Updated: `test_pipeline.py`, `prompt_tester.py`

### 🔧 Configuration Files
- **SLURM script**: `config/run_left_tail_oscar.sh` updated with correct paths
- **API keys**: Store in `config/APIKEY.md`

---

## 🚀 How to Run Scripts

### Option 1: Use the Helper Script (Recommended)
From the project root directory:

```bash
# Chunk PDFs
./run_analysis.sh chunk --in data/raw/AMD --ticker AMD

# Run left-tail analysis
./run_analysis.sh left-tail \
  --chunks data/chunks/uber_chunks_2024.jsonl \
  --year 2024 \
  --ticker UBER \
  --out_json outputs/uber_left_tail_2024.json \
  --out_csv outputs/uber_left_tail_2024.csv

# Run full analysis
./run_analysis.sh analyze \
  --chunks data/chunks/uber_chunks_2024.jsonl \
  --year 2024 \
  --ticker UBER \
  --out_md outputs/uber_2024_analysis.md \
  --out_csv outputs/uber_2024_report_summaries.csv

# Run tests
./run_analysis.sh test
```

### Option 2: Run Scripts Directly
Navigate to the appropriate directory and use relative paths:

```bash
# From scripts/chunking/
cd scripts/chunking
python chunk_ms_reports.py --in ../../data/raw/AMD --ticker AMD

# From scripts/analysis/
cd scripts/analysis
python left_tail_analyzer.py \
  --chunks ../../data/chunks/uber_chunks_2024.jsonl \
  --year 2024 \
  --ticker UBER \
  --out_json ../../outputs/uber_left_tail_2024.json \
  --out_csv ../../outputs/uber_left_tail_2024.csv
```

---

## 📂 Where Files Go

| File Type | Location |
|-----------|----------|
| Raw PDFs | `data/raw/<COMPANY>/` |
| Chunked JSONL | `data/chunks/` |
| CSV data files | `data/` |
| Analysis outputs (JSON, CSV) | `outputs/` |
| Markdown reports | `outputs/` |
| Python scripts | `scripts/chunking/`, `scripts/analysis/`, `scripts/testing/` |
| Documentation | `docs/` |
| Configuration | `config/` |

---

## 🔄 Migration Notes

If you have existing commands or scripts that use the old paths, update them as follows:

### Old vs New Paths

| Old Path | New Path |
|----------|----------|
| `AMD/*.pdf` | `data/raw/AMD/*.pdf` |
| `Uber/*.pdf` | `data/raw/Uber/*.pdf` |
| `uber_chunks.jsonl` | `data/chunks/uber_chunks.jsonl` |
| `targets_AMD.csv` | `data/targets_AMD.csv` |
| `left_tail_AMD.md` | `outputs/left_tail_AMD.md` |
| `chunk_ms_reports.py` | `scripts/chunking/chunk_ms_reports.py` |
| `left_tail_analyzer.py` | `scripts/analysis/left_tail_analyzer.py` |
| `APIKEY.md` | `config/APIKEY.md` |

### Old Commands → New Commands

**Old:**
```bash
python chunk_ms_reports.py --in AMD --out amd_chunks.jsonl --ticker AMD
```

**New (from project root):**
```bash
./run_analysis.sh chunk --in data/raw/AMD --ticker AMD
# Output automatically goes to data/chunks/AMD_chunks.jsonl
```

---

## 💡 Tips

1. **Always run from project root** when using `./run_analysis.sh`
2. **Set your API key**: `export OPENAI_API_KEY="your-key-here"`
3. **Check paths** in error messages - they should now point to `data/`, `outputs/`, etc.
4. **Use tab completion** - the new structure makes it easier to navigate
5. **Git ignores** data files and outputs automatically (see `.gitignore`)

---

## 🆘 Troubleshooting

**Script can't find input file:**
- Make sure you're using the correct relative path
- Check if the file is in the expected location (`data/chunks/`, `data/raw/`, etc.)

**Output file not created:**
- Check if the output directory exists
- Scripts now create `data/chunks/` and `outputs/` automatically
- Check file permissions

**Import errors:**
- Make sure you've activated your virtual environment
- Install dependencies: `pip install -r requirements.txt`
- Some scripts may need to be run from specific directories (use `./run_analysis.sh` instead)

---

For more details, see `PROJECT_STRUCTURE.md`
