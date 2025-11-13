#!/bin/bash
# Helper script to run analysis with correct paths from project root

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Check if running chunking or analysis
if [ "$1" == "chunk" ]; then
    shift
    python scripts/chunking/chunk_ms_reports.py "$@"
elif [ "$1" == "chunk-folder" ]; then
    shift
    python scripts/chunking/chunk_folder.py "$@"
elif [ "$1" == "analyze" ]; then
    shift
    python scripts/analysis/analyze_chunks_openai.py "$@"
elif [ "$1" == "left-tail" ]; then
    shift
    python scripts/analysis/left_tail_analyzer.py "$@"
elif [ "$1" == "analyze-left-tail" ]; then
    shift
    python scripts/analysis/analyze_left_tail.py "$@"
elif [ "$1" == "test" ]; then
    shift
    python scripts/testing/test_pipeline.py "$@"
else
    echo "Usage: $0 <command> [options]"
    echo ""
    echo "Commands:"
    echo "  chunk              - Chunk PDFs using chunk_ms_reports.py"
    echo "  chunk-folder       - Chunk folder of PDFs using chunk_folder.py"
    echo "  analyze            - Run full analysis with analyze_chunks_openai.py"
    echo "  left-tail          - Run left-tail analyzer"
    echo "  analyze-left-tail  - Run simpler left-tail analysis"
    echo "  test               - Run pipeline tests"
    echo ""
    echo "Examples:"
    echo "  $0 chunk --in data/raw/AMD --ticker AMD"
    echo "  $0 left-tail --chunks data/chunks/uber_chunks_2024.jsonl --year 2024 --ticker UBER --out_json outputs/result.json --out_csv outputs/result.csv"
    echo "  $0 analyze --chunks data/chunks/uber_chunks_2024.jsonl --year 2024 --ticker UBER --out_md outputs/analysis.md --out_csv outputs/summary.csv"
fi
