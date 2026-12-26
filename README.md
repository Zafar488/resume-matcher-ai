# resume-matcher-ai

Reproducible synthetic dataset generator and project scaffolding for **Week 1, Task 1**.

- **Baseline:** Python 3.11
- **Hardware / External Dependencies:** Runs on a standard laptop CPU with no paid API keys, model downloads, or external datasets.
- **Generator:** Uses only the Python standard library (`random.Random(seed)` with default seed `42`).

## Three-Step Setup

### Windows (PowerShell)

1. **Create and activate a virtual environment:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
2. **Install dependencies:**
   ```powershell
   python -m pip install -r requirements.txt
   ```
3. **Copy the example environment file (optional for Week 1):**
   ```powershell
   Copy-Item .env.example .env
   ```

### macOS / Linux (bash / zsh)

1. **Create and activate a virtual environment:**
   ```bash
   python3.11 -m venv .venv
   source .venv/bin/activate
   ```
2. **Install dependencies:**
   ```bash
   python -m pip install -r requirements.txt
   ```
3. **Copy the example environment file (optional for Week 1):**
   ```bash
   cp .env.example .env
   ```

## Reproducing the Deliverable

Run the one-command workflow from the repository root to regenerate the default dataset (`seed=42` into `data/synthetic/`) and run the test suite:

```bash
python scripts/reproduce.py
```

The script exits with a nonzero status if either dataset generation or `pytest` fails.

### Running Tests Separately

```bash
python -m pytest -q
```

### Running the Generator Directly

From the repository root:

```bash
# Windows (PowerShell)
$env:PYTHONPATH = "src"; python -m matcher.data_gen --seed 42 --output-dir data/synthetic

# macOS / Linux
PYTHONPATH=src python -m matcher.data_gen --seed 42 --output-dir data/synthetic
```

## Generated Dataset (`data/synthetic/`)

All files are UTF-8 encoded with LF (`\n`) line endings and cover a fixed six-calendar-month UTC window (`2025-07-01T00:00:00Z` to `2025-12-31T23:59:59Z`):

- `candidates.jsonl` — 300 records (`candidate_id`, `city`, `years_exp`, `raw_skills`, `resume_text`), including fresh graduates (`years_exp=0`), sparse skill profiles, and deliberate raw skill messiness (mixed casing, trailing whitespace, and aliases).
- `jobs.jsonl` — 60 records (`job_id`, `title`, `required_skills`, `preferred_skills`, `created_at`).
- `applications.jsonl` — 1,200 records (`candidate_id`, `job_id`, `applied_at`, `shortlisted`), spanning all six months with `applied_at >= created_at` and integer `shortlisted` outcomes (`0` or `1`).

## Repository Structure

- `src/matcher/data_gen.py` — Deterministic synthetic dataset generator
- `src/matcher/taxonomy/`, `ranking/`, `safety/`, `api/` — Package placeholders for later weeks
- `scripts/reproduce.py` — One-command dataset regeneration and test runner
- `tests/test_data_gen.py` — Reproducibility, schema, and constraint tests
- `data/synthetic/` — Default generator output directory (gitignored)
