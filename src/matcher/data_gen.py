"""Deterministic synthetic dataset generator for resume-matcher-ai.

Generates three UTF-8 LF-delimited JSONL files using only the Python standard
library:
- candidates.jsonl (300 records)
- jobs.jsonl (60 records)
- applications.jsonl (1,200 records)
"""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import random
import sys
from typing import Sequence

DEFAULT_SEED = 42
DEFAULT_OUTPUT_DIR = Path("data") / "synthetic"

NUM_CANDIDATES = 300
NUM_JOBS = 60
NUM_APPLICATIONS = 1200

WINDOW_START = datetime(2025, 7, 1, 0, 0, 0, tzinfo=timezone.utc)
WINDOW_END = datetime(2025, 12, 31, 23, 59, 59, tzinfo=timezone.utc)

MONTH_WINDOWS: tuple[tuple[datetime, datetime], ...] = (
    (
        datetime(2025, 7, 1, 0, 0, 0, tzinfo=timezone.utc),
        datetime(2025, 7, 31, 23, 59, 59, tzinfo=timezone.utc),
    ),
    (
        datetime(2025, 8, 1, 0, 0, 0, tzinfo=timezone.utc),
        datetime(2025, 8, 31, 23, 59, 59, tzinfo=timezone.utc),
    ),
    (
        datetime(2025, 9, 1, 0, 0, 0, tzinfo=timezone.utc),
        datetime(2025, 9, 30, 23, 59, 59, tzinfo=timezone.utc),
    ),
    (
        datetime(2025, 10, 1, 0, 0, 0, tzinfo=timezone.utc),
        datetime(2025, 10, 31, 23, 59, 59, tzinfo=timezone.utc),
    ),
    (
        datetime(2025, 11, 1, 0, 0, 0, tzinfo=timezone.utc),
        datetime(2025, 11, 30, 23, 59, 59, tzinfo=timezone.utc),
    ),
    (
        datetime(2025, 12, 1, 0, 0, 0, tzinfo=timezone.utc),
        datetime(2025, 12, 31, 23, 59, 59, tzinfo=timezone.utc),
    ),
)

CITIES: tuple[str, ...] = (
    "Austin",
    "Seattle",
    "Boston",
    "Chicago",
    "Denver",
    "Atlanta",
    "New York",
    "San Francisco",
    "Toronto",
    "Remote",
)

# Each entry maps a canonical skill to a tuple of realistic raw variants,
# deliberately including mixed casing, trailing whitespace, and aliases.
SKILL_VARIANTS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Python", ("Python", "python ", "PYTHON", "py")),
    ("Node.js", ("Node.js", "NodeJS", "node.js ", "nodejs")),
    ("SQL", ("SQL", "sql ", "Sql")),
    ("PostgreSQL", ("PostgreSQL", "Postgres", "postgres ", "postgresql")),
    ("FastAPI", ("FastAPI", "fastapi ", "Fastapi")),
    ("Docker", ("Docker", "docker ", "DOCKER")),
    ("Kubernetes", ("Kubernetes", "k8s", "kubernetes ", "K8s")),
    ("Scikit-Learn", ("Scikit-Learn", "scikit-learn", "sklearn ", "sklearn")),
    ("Pandas", ("Pandas", "pandas ", "PANDAS")),
    ("PyTorch", ("PyTorch", "pytorch ", "Pytorch")),
    ("JavaScript", ("JavaScript", "JS", "javascript ", "js")),
    ("TypeScript", ("TypeScript", "TS", "typescript ", "ts")),
    ("React", ("React", "React.js", "react ", "reactjs")),
    ("AWS", ("AWS", "aws ", "Amazon Web Services")),
    ("Git", ("Git", "git ", "GIT")),
    ("Linux", ("Linux", "linux ", "LINUX")),
    ("Redis", ("Redis", "redis ", "REDIS")),
    ("GraphQL", ("GraphQL", "graphql ", "Graphql")),
)

CANONICAL_SKILLS: tuple[str, ...] = tuple(name for name, _ in SKILL_VARIANTS)
SKILL_VARIANT_MAP: dict[str, tuple[str, ...]] = {
    name: variants for name, variants in SKILL_VARIANTS
}
ALIAS_TO_CANONICAL: dict[str, str] = {
    variant.strip().lower(): canonical
    for canonical, variants in SKILL_VARIANTS
    for variant in variants
}

DOMAIN_FOCUS: tuple[str, ...] = (
    "backend APIs and microservices",
    "data pipelines and ETL automation",
    "applied machine learning workflows",
    "cloud infrastructure and CI/CD tooling",
    "full-stack web applications",
    "analytics and reporting systems",
)

# (title, required_skill_pool, preferred_skill_pool)
JOB_TEMPLATES: tuple[tuple[str, tuple[str, ...], tuple[str, ...]], ...] = (
    (
        "Backend Python Engineer",
        ("Python", "FastAPI", "PostgreSQL", "SQL", "Docker"),
        ("Redis", "Kubernetes", "AWS", "Git", "Linux"),
    ),
    (
        "Machine Learning Engineer",
        ("Python", "Scikit-Learn", "PyTorch", "Pandas", "SQL"),
        ("Docker", "AWS", "FastAPI", "Linux", "Git"),
    ),
    (
        "Full Stack Developer",
        ("JavaScript", "TypeScript", "React", "Node.js", "SQL"),
        ("PostgreSQL", "Docker", "GraphQL", "Git", "AWS"),
    ),
    (
        "Data Engineer",
        ("Python", "SQL", "PostgreSQL", "Pandas", "AWS"),
        ("Docker", "Kubernetes", "Linux", "Git", "Redis"),
    ),
    (
        "Platform / DevOps Engineer",
        ("Docker", "Kubernetes", "Linux", "AWS", "Git"),
        ("Python", "PostgreSQL", "Redis", "SQL"),
    ),
    (
        "Frontend Engineer",
        ("JavaScript", "TypeScript", "React", "Git"),
        ("GraphQL", "Node.js", "Docker"),
    ),
    (
        "Junior Software Engineer",
        ("Python", "SQL", "Git", "Linux"),
        ("FastAPI", "JavaScript", "Docker", "PostgreSQL"),
    ),
    (
        "Applied AI Engineer",
        ("Python", "PyTorch", "Scikit-Learn", "FastAPI", "Docker"),
        ("Pandas", "AWS", "Kubernetes", "PostgreSQL", "Git"),
    ),
)


def _format_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _random_timestamp(rng: random.Random, start: datetime, end: datetime) -> datetime:
    total_seconds = int((end - start).total_seconds())
    if total_seconds <= 0:
        return start
    offset = rng.randint(0, total_seconds)
    return start + timedelta(seconds=offset)


def _normalize_skill(raw_skill: str) -> str:
    cleaned = raw_skill.strip().lower()
    return ALIAS_TO_CANONICAL.get(cleaned, cleaned)


def _build_resume_text(
    rng: random.Random,
    city: str,
    years_exp: int,
    raw_skills: Sequence[str],
) -> str:
    display_skills = ", ".join(s.strip() for s in raw_skills)
    focus = rng.choice(DOMAIN_FOCUS)

    if years_exp == 0:
        return (
            f"Recent graduate based in {city} seeking an entry-level engineering role "
            f"focused on {focus}. Completed coursework and capstone projects using "
            f"{display_skills}."
        )
    if years_exp == 1:
        return (
            f"Junior engineer in {city} with 1 year of experience building {focus}. "
            f"Contributed to production codebases using {display_skills}."
        )
    if years_exp <= 4:
        return (
            f"Software engineer in {city} with {years_exp} years of experience "
            f"delivering {focus}. Core technical background includes {display_skills}."
        )
    return (
        f"Senior engineer in {city} with {years_exp} years of experience leading "
        f"{focus}. Deep hands-on experience with {display_skills}."
    )


def generate_candidates(rng: random.Random, count: int = NUM_CANDIDATES) -> list[dict]:
    """Generate deterministic fictional candidate records."""
    candidates: list[dict] = []
    for idx in range(1, count + 1):
        candidate_id = f"cand_{idx:04d}"
        city = rng.choice(CITIES)

        # Ensure a realistic mix including fresh graduates (0 years_exp).
        exp_bucket = rng.random()
        if exp_bucket < 0.18:
            years_exp = 0
        elif exp_bucket < 0.45:
            years_exp = rng.randint(1, 2)
        elif exp_bucket < 0.78:
            years_exp = rng.randint(3, 6)
        else:
            years_exp = rng.randint(7, 12)

        # Include sparse skill profiles (1-2 skills) as well as broader profiles.
        if rng.random() < 0.18:
            num_skills = rng.randint(1, 2)
        elif years_exp == 0:
            num_skills = rng.randint(2, 5)
        else:
            num_skills = rng.randint(3, 8)

        chosen_canonical = rng.sample(CANONICAL_SKILLS, num_skills)
        raw_skills: list[str] = []
        for canonical in chosen_canonical:
            variants = SKILL_VARIANT_MAP[canonical]
            # Bias slightly toward non-canonical variants so messiness is common.
            if len(variants) > 1 and rng.random() < 0.55:
                raw_skills.append(rng.choice(variants[1:]))
            else:
                raw_skills.append(variants[0])

        resume_text = _build_resume_text(rng, city, years_exp, raw_skills)
        candidates.append(
            {
                "candidate_id": candidate_id,
                "city": city,
                "years_exp": years_exp,
                "raw_skills": raw_skills,
                "resume_text": resume_text,
            }
        )
    return candidates


def generate_jobs(rng: random.Random, count: int = NUM_JOBS) -> list[dict]:
    """Generate deterministic fictional job postings within the 6-month window."""
    jobs: list[dict] = []
    # Keep the latest job creation date 10 days before window end so every job
    # has a valid window for applications on or after created_at.
    latest_job_dt = WINDOW_END - timedelta(days=10)
    first_month_end = MONTH_WINDOWS[0][1] - timedelta(days=5)

    for idx in range(1, count + 1):
        job_id = f"job_{idx:03d}"
        title, req_pool, pref_pool = rng.choice(JOB_TEMPLATES)

        num_req = rng.randint(2, min(4, len(req_pool)))
        required_skills = rng.sample(req_pool, num_req)

        remaining_pref = [s for s in pref_pool if s not in required_skills]
        num_pref = rng.randint(2, min(3, len(remaining_pref)))
        preferred_skills = rng.sample(remaining_pref, num_pref)

        # Guarantee early jobs in month 1 so every month can receive applications.
        if idx <= 10:
            created_dt = _random_timestamp(rng, WINDOW_START, first_month_end)
        else:
            created_dt = _random_timestamp(rng, WINDOW_START, latest_job_dt)

        jobs.append(
            {
                "job_id": job_id,
                "title": title,
                "required_skills": required_skills,
                "preferred_skills": preferred_skills,
                "created_at": _format_utc(created_dt),
            }
        )
    return jobs


def _compute_shortlist_outcome(
    rng: random.Random,
    candidate: dict,
    job: dict,
) -> int:
    cand_norm = {_normalize_skill(s) for s in candidate["raw_skills"]}
    req_norm = [_normalize_skill(s) for s in job["required_skills"]]
    pref_norm = [_normalize_skill(s) for s in job["preferred_skills"]]

    req_hits = sum(1 for s in req_norm if s in cand_norm)
    pref_hits = sum(1 for s in pref_norm if s in cand_norm)

    req_ratio = req_hits / len(req_norm) if req_norm else 0.0
    pref_ratio = pref_hits / len(pref_norm) if pref_norm else 0.0
    exp_factor = min(candidate["years_exp"], 8) / 8.0

    prob = 0.10 + 0.55 * req_ratio + 0.12 * pref_ratio + 0.15 * exp_factor
    prob = max(0.05, min(0.92, prob))
    return 1 if rng.random() < prob else 0


def generate_applications(
    rng: random.Random,
    candidates: Sequence[dict],
    jobs: Sequence[dict],
    count: int = NUM_APPLICATIONS,
) -> list[dict]:
    """Generate deterministic job applications across all 6 calendar months."""
    job_created_map = {
        job["job_id"]: datetime.strptime(
            job["created_at"], "%Y-%m-%dT%H:%M:%SZ"
        ).replace(tzinfo=timezone.utc)
        for job in jobs
    }

    applications: list[dict] = []

    # First 120 applications (20 per month) guarantee coverage of all 6 months.
    seeded_per_month = 20
    for month_start, month_end in MONTH_WINDOWS:
        eligible_jobs = [
            job for job in jobs if job_created_map[job["job_id"]] <= month_end
        ]
        for _ in range(seeded_per_month):
            candidate = rng.choice(candidates)
            job = rng.choice(eligible_jobs)
            earliest = max(month_start, job_created_map[job["job_id"]])
            applied_dt = _random_timestamp(rng, earliest, month_end)
            shortlisted = _compute_shortlist_outcome(rng, candidate, job)
            applications.append(
                {
                    "candidate_id": candidate["candidate_id"],
                    "job_id": job["job_id"],
                    "applied_at": _format_utc(applied_dt),
                    "shortlisted": shortlisted,
                }
            )

    remaining = count - len(applications)
    for _ in range(remaining):
        candidate = rng.choice(candidates)
        job = rng.choice(jobs)
        earliest = job_created_map[job["job_id"]]
        applied_dt = _random_timestamp(rng, earliest, WINDOW_END)
        shortlisted = _compute_shortlist_outcome(rng, candidate, job)
        applications.append(
            {
                "candidate_id": candidate["candidate_id"],
                "job_id": job["job_id"],
                "applied_at": _format_utc(applied_dt),
                "shortlisted": shortlisted,
            }
        )

    rng.shuffle(applications)
    return applications


def _write_jsonl(path: Path, records: Sequence[dict]) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def generate_dataset(
    seed: int = DEFAULT_SEED,
    output_dir: Path | str = DEFAULT_OUTPUT_DIR,
) -> dict[str, Path]:
    """Generate all three synthetic JSONL files into output_dir."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    rng = random.Random(seed)
    candidates = generate_candidates(rng, NUM_CANDIDATES)
    jobs = generate_jobs(rng, NUM_JOBS)
    applications = generate_applications(rng, candidates, jobs, NUM_APPLICATIONS)

    paths = {
        "candidates": out_path / "candidates.jsonl",
        "jobs": out_path / "jobs.jsonl",
        "applications": out_path / "applications.jsonl",
    }
    _write_jsonl(paths["candidates"], candidates)
    _write_jsonl(paths["jobs"], jobs)
    _write_jsonl(paths["applications"], applications)
    return paths


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate deterministic synthetic data for resume-matcher-ai."
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=DEFAULT_SEED,
        help=f"Random seed for reproducible generation (default: {DEFAULT_SEED}).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help=f"Output directory for JSONL files (default: {DEFAULT_OUTPUT_DIR}).",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    paths = generate_dataset(seed=args.seed, output_dir=args.output_dir)
    print(
        f"Generated synthetic dataset (seed={args.seed}) in {args.output_dir}: "
        + ", ".join(p.name for p in paths.values())
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
