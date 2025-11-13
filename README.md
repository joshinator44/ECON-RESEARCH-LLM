                ┌──────────────────────────────────────────────┐
                │          1. Data Collection & Storage         │
                │──────────────────────────────────────────────│
                │ • Gather 200,000+ analyst PDFs (MS, JPM, etc.)│
                │ • Upload to Brown CCV (~/data directory)      │
                │ • Keep file metadata (date, ticker, firm)     │
                └──────────────────────────────────────────────┘
                                  │
                                  ▼
                ┌──────────────────────────────────────────────┐
                │        2. Preprocessing & Chunking           │
                │──────────────────────────────────────────────│
                │ • Convert PDF → clean text                   │
                │ • Split into 200-word segments (chunks)      │
                │ • Store as JSONL for LLM input               │
                │ • Run on Oscar compute nodes via SLURM       │
                └──────────────────────────────────────────────┘
                                  │
                                  ▼
                ┌──────────────────────────────────────────────┐
                │     3. LLM Extraction: Multi-Step Pipeline   │
                │──────────────────────────────────────────────│
                │ Step 1: Per-chunk analysis → identify topics │
                │ Step 2: Full-report reconciliation           │
                │ Step 3: Standardize labels (topics, channels,│
                │           sentiment, horizon, valuation type)│
                │ • Run deterministically (temp=0, top_p=0)    │
                │ • Extract supporting text snippets            │
                └──────────────────────────────────────────────┘
                                  │
                                  ▼
                ┌──────────────────────────────────────────────┐
                │   4. Valuation Method Identification (FinBERT │
                │             or prompt-based)                 │
                │──────────────────────────────────────────────│
                │ • Extract explicit PT valuation methods       │
                │   (DCF, multiples, sum-of-parts, etc.)       │
                │ • Collect snippets + confidence tags          │
                └──────────────────────────────────────────────┘
                                  │
                                  ▼
                ┌──────────────────────────────────────────────┐
                │        5. Validation & Diagnostics           │
                │──────────────────────────────────────────────│
                │ • Random 200-report human validation sample   │
                │ • Stability checks (Jaccard similarity)       │
                │ • Compare to naïve single-prompt baseline     │
                └──────────────────────────────────────────────┘
                                  │
                                  ▼
                ┌──────────────────────────────────────────────┐
                │        6. Aggregation & Analysis             │
                │──────────────────────────────────────────────│
                │ • Aggregate by firm, year, or sector          │
                │ • Build panels: topic × channel × sentiment   │
                │ • Track trends in analyst reasoning, DCF use  │
                │ • Integrate with market data or price targets │
                └──────────────────────────────────────────────┘
                                  │
                                  ▼
                ┌──────────────────────────────────────────────┐
                │           7. Paper-Ready Outputs             │
                │──────────────────────────────────────────────│
                │ • Structured dataset for statistical analysis │
                │ • Diagnostic plots (coverage, stability)      │
                │ • Tables: PT method frequencies, reasoning maps│
                │ • Appendix: prompt templates + validation stats│
                └──────────────────────────────────────────────┘
