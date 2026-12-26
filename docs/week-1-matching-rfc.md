# Engineering RFC for Resume-to-Job Matching

**Author:** Zafar Ullah  
**Status:** Proposed (Week 1, Task 2)  
**Target Environment:** Standard laptop CPU (50,000 candidates, 5,000 active jobs)

---

## 1. Two-stage architecture flow

To serve low-latency, explainable matches on a standard laptop CPU without GPU acceleration, the matching pipeline uses a two-stage retrieve-and-rank design:

```text
Candidate Profile ──► [Stage 1: Hybrid Retrieval] ──► <= 100 Unique Active Jobs
                         (Inverted Index + Vector)      (target p95 < 25 ms)
                                    │
                                    ▼
                      [Stage 2: Deterministic Scoring] ──► Ranked Top-K Matches
                         (Exact Canonical Skills)          (target p95 < 125 ms)
```

- **Stage 1 — Hybrid Retrieval (p95 target: < 25 ms):**  
  Retrieves up to 100 unique active jobs per candidate. Skill embeddings are precomputed asynchronously on candidate profile and job updates—never at query time. At request time, we combine exact/alias lookups from a canonical-skill inverted index with approximate or exact vector search over the 5,000 active job embeddings, deduplicating by `job_id` before passing up to 100 candidates to Stage 2.
- **Stage 2 — Exact Canonical Scoring & Explanation (p95 target: < 125 ms):**  
  Evaluates each retrieved job using exact canonical skill set intersections to compute a 0–100 coverage score and identify `missing_required` skills.
- **Scoring Rules:**  
  - Standard budget: **80 points** for required-skill coverage and **20 points** for preferred-skill coverage.
  - For each group, multiply its point budget by the matched fraction (`matched / total`).
  - Edge cases: if one group is empty (`total == 0`), assign the populated group a **100-point** budget; if both groups are empty, return `0`.
  - Round each group's point contribution to the nearest integer using half-up rounding (`floor(x + 0.5)`), then sum the two integer contributions.
- **Ranking Order:**  
  Sort matches by: (1) highest `score` descending, (2) fewest `missing_required` skills ascending, and (3) `job_id` ascending for deterministic tie-breaking.
- **Benchmarking Plan:**  
  All latency numbers above are **targets** to be validated on CPU after implementation. We will benchmark **p95 latency** by running a warm-up pass followed by 1,000 sequential `POST /v1/matches` queries over synthetic profiles (50,000 candidates, 5,000 active jobs) and recording Stage 1, Stage 2, and end-to-end percentiles. We will measure **recall@100** offline by comparing Stage 1's top-100 retrieved `job_id`s against an exhaustive brute-force ranking across all 5,000 active jobs.

---

## 2. Canonical skill taxonomy

Raw resume and job skill strings contain inconsistent casing, trailing whitespace, and aliases. Normalization runs in four steps: (1) trim leading/trailing whitespace, (2) lowercase for case normalization, (3) map known aliases via a versioned lookup table while **preserving meaningful punctuation** in tokens such as `C++`, `C#`, and `Node.js` (never blindly stripping non-alphanumeric characters), and (4) deduplicate while preserving deterministic order.

| Raw Input Examples | Canonical Token | Notes |
| --- | --- | --- |
| `Vue3`, `Vue.js`, `vuejs` | `vue` | Framework version & suffix alias |
| `sklearn`, `scikit-learn`, `Scikit-Learn` | `scikit-learn` | Package shorthand alias |
| `Postgres`, `PostgreSQL`, `postgres ` | `postgresql` | Whitespace + product alias |
| `Node.js`, `NodeJS`, `nodejs` | `node.js` | Preserves `.js` punctuation |
| `Python`, `python `, `py` | `python` | Case, whitespace, shorthand |
| `Kubernetes`, `k8s`, `K8s` | `kubernetes` | Numeronym alias |
| `C++`, `c++`, `cpp` | `c++` | Preserves `++` punctuation |
| `C#`, `c#`, `csharp` | `c#` | Preserves `#` punctuation |
| `TypeScript`, `TS`, `ts` | `typescript` | Abbreviation alias |

Employers specify `required_skills` and `preferred_skills` separately. After canonicalization, **required takes precedence**: if a canonical skill appears in both lists, it is kept in `required` and removed from `preferred` so it is not double-counted. Any unmapped required skill is retained as a normalized raw token and kept visible in `missing_required` and an offline review queue for human taxonomy curation rather than being silently dropped.

---

## 3. Explainable FastAPI JSON contract

The service exposes `POST /v1/matches`, accepting a JSON body with `candidate_id` (string) and an optional `limit` integer constrained to `1 <= limit <= 100` (defaulting to `10`).

**Example HTTP 200 Response:**

```json
{
  "candidate_id": "cand_0042",
  "retrieval_mode": "hybrid",
  "matches": [
    {
      "job_id": "job_012",
      "score": 70,
      "matched_required": ["python", "scikit-learn", "sql"],
      "missing_required": ["docker"],
      "score_breakdown": {
        "required": {"matched": 3, "total": 4, "points": 60, "max_points": 80},
        "preferred": {"matched": 1, "total": 2, "points": 10, "max_points": 20}
      },
      "model_version": "rules-v1.taxonomy-v1",
      "upskilling_tip": "Practice Docker by containerizing a small Python API."
    }
  ]
}
```

Contract semantics:
- `matches` is an empty list (`[]`) when no active jobs meet retrieval criteria.
- `upskilling_tip` is `null` when no curated tip applies to the candidate's missing skills.
- `score` measures explicit **skill coverage** against the job's canonical requirements (`60 + 10 = 70` in the example above), not overall candidate quality or hiring probability.

---

## 4. Anti-leakage split, fairness and fallback

- **Chronological Anti-Leakage Split:**  
  Historical applications are split strictly by `applied_at`: **January–April** for training, **May** for validation, and **June** for testing. A random split leaks future hiring patterns and allows repeated candidate profiles to appear across train and test sets. Every feature must use only the resume and job snapshots available at `applied_at`. Outcome labels use a **14-day shortlist window**; any application whose 14-day window crosses a split boundary is dropped to prevent label leakage.
- **Fairness & Invariance:**  
  City/location cues, gender, age, and university names are excluded from all retrieval and scoring inputs, including precomputed embeddings. Automated counterfactual tests will verify that mutating these attributes alone produces identical rankings and scores. Where consented demographic audit labels exist, we will monitor `recall@100` and top-10 exposure parity across groups.
- **Graceful Fallback:**  
  If the embedding model fails to load or the vector index is unavailable at query time, Stage 1 falls back to the canonical-skill inverted index alone. Stage 2 keeps the exact same scoring and explanation rules, logs a structured warning for observability, and returns `"retrieval_mode": "skill_only"` in the response.
