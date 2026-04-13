# Assignment A — Misconception Analyzer Pipeline

## What this includes
- `student_logs.json` with 17 rows total
- `misconception_pipeline.py` for validation, cleaning, LLM-style analysis, and aggregation
- `teacher_report.json` generated output
- `rejected_rows.json` showing malformed rows that were filtered out

## Design choices
### 1) Robust validation
The script rejects malformed rows when:
- a required field is missing
- a field is null
- a field has the wrong type
- the timestamp cannot be parsed safely as UTC

### 2) LLM prompt engineering
The prompt explicitly tells the model to:
- infer only from provided evidence
- avoid invented context
- return only JSON with a fixed schema
- use constrained severity/confidence labels

### 3) Failure handling
`safe_infer()` retries on:
- timeout
- simulated service failure
- invalid JSON / malformed keys

If retries fail, it returns a safe fallback classification instead of crashing the pipeline.

### 4) Bonus: prompt comparison
The code compares:
- `zero_shot`
- `few_shot`

In this mocked setup, few-shot is preferred because the examples anchor the output labels more reliably.

### 5) Concept Mastery Score
This is not a plain accuracy percentage. It uses:
- **recency weighting**: later attempts matter more
- **misconception severity penalty**: severe misconceptions reduce inferred mastery more than minor ones
- **partial signal on incorrect attempts**: a wrong attempt still contributes a small amount, because it shows engagement but weak understanding

This gives teachers a more actionable score than raw correctness alone.

## Run
```bash
pip install -r requirements.txt
python misconception_pipeline.py
```

## Real LLM swap-in
The code is currently runnable with a deterministic mock classifier.
To use Gemini, replace `call_model()` with the provided placeholder integration and set:
```bash
export GEMINI_API_KEY=your_key_here
```
