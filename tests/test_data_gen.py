"""Tests for deterministic synthetic dataset generation."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from matcher.data_gen import (  # noqa: E402
    DEFAULT_SEED,
    NUM_APPLICATIONS,
    NUM_CANDIDATES,
    NUM_JOBS,
    WINDOW_END,
    WINDOW_START,
    generate_dataset,
)

FILES = ("candidates.jsonl", "jobs.jsonl", "applications.jsonl")


def _load_jsonl(path: Path) -> list[dict]:
    with open(path, "r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def _parse_utc(ts: str) -> datetime:
    assert ts.endswith("Z"), f"Timestamp must be UTC ('Z'): {ts}"
    return datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def test_reproducibility_byte_identical(tmp_path: Path) -> None:
    dir_one = tmp_path / "run1"
    dir_two = tmp_path / "run2"

    generate_dataset(seed=DEFAULT_SEED, output_dir=dir_one)
    generate_dataset(seed=DEFAULT_SEED, output_dir=dir_two)

    for filename in FILES:
        bytes_one = (dir_one / filename).read_bytes()
        bytes_two = (dir_two / filename).read_bytes()
        assert bytes_one == bytes_two, f"{filename} differed across runs"
        assert b"\r\n" not in bytes_one, f"{filename} must use LF newlines"


def test_dataset_schema_counts_and_constraints(tmp_path: Path) -> None:
    generate_dataset(seed=DEFAULT_SEED, output_dir=tmp_path)

    candidates = _load_jsonl(tmp_path / "candidates.jsonl")
    jobs = _load_jsonl(tmp_path / "jobs.jsonl")
    applications = _load_jsonl(tmp_path / "applications.jsonl")

    assert len(candidates) == NUM_CANDIDATES
    assert len(jobs) == NUM_JOBS
    assert len(applications) == NUM_APPLICATIONS

    cand_fields = {"candidate_id", "city", "years_exp", "raw_skills", "resume_text"}
    job_fields = {"job_id", "title", "required_skills", "preferred_skills", "created_at"}
    app_fields = {"candidate_id", "job_id", "applied_at", "shortlisted"}

    for c in candidates:
        assert set(c.keys()) == cand_fields
    for j in jobs:
        assert set(j.keys()) == job_fields
    for a in applications:
        assert set(a.keys()) == app_fields

    candidate_ids = [c["candidate_id"] for c in candidates]
    job_ids = [j["job_id"] for j in jobs]
    assert len(set(candidate_ids)) == NUM_CANDIDATES
    assert len(set(job_ids)) == NUM_JOBS

    # Experience diversity and sparse skill profiles
    years = [c["years_exp"] for c in candidates]
    assert any(y == 0 for y in years), "Expected fresh graduates with 0 years_exp"
    assert any(y >= 5 for y in years), "Expected experienced candidates"
    assert any(len(c["raw_skills"]) <= 2 for c in candidates), "Expected sparse skill lists"

    # Skill messiness: mixed casing, trailing whitespace, and aliases
    all_raw_skills = [s for c in candidates for s in c["raw_skills"]]
    assert any(s != s.rstrip() for s in all_raw_skills), "Expected trailing whitespace"
    assert any(s.islower() for s in all_raw_skills) and any(
        any(ch.isupper() for ch in s) for s in all_raw_skills
    ), "Expected mixed casing"
    assert any(s in all_raw_skills for s in ("NodeJS", "node.js ", "nodejs")) and any(
        s == "Node.js" for s in all_raw_skills
    ), "Expected Node.js aliases"

    # Job timestamps
    job_created = {}
    for j in jobs:
        created_dt = _parse_utc(j["created_at"])
        assert WINDOW_START <= created_dt <= WINDOW_END
        job_created[j["job_id"]] = created_dt

    # Application references, timestamps, 6-month coverage, and shortlist outcomes
    cand_id_set = set(candidate_ids)
    shortlist_values = set()
    months_seen = set()

    for a in applications:
        assert a["candidate_id"] in cand_id_set
        assert a["job_id"] in job_created

        applied_dt = _parse_utc(a["applied_at"])
        assert WINDOW_START <= applied_dt <= WINDOW_END
        assert applied_dt >= job_created[a["job_id"]]
        months_seen.add((applied_dt.year, applied_dt.month))

        assert type(a["shortlisted"]) is int
        assert a["shortlisted"] in (0, 1)
        shortlist_values.add(a["shortlisted"])

    assert shortlist_values == {0, 1}, "Both shortlist outcomes (0 and 1) must occur"
    assert len(months_seen) == 6, f"Expected all 6 months, got {sorted(months_seen)}"
