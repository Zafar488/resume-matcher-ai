"""One-command reproduction script for resume-matcher-ai Week 1, Task 1.

Regenerates the default synthetic dataset with seed 42 and runs pytest.
Exits with a nonzero status if either step fails.
"""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
DEFAULT_OUTPUT_DIR = REPO_ROOT / "data" / "synthetic"
DEFAULT_SEED = 42


def main() -> int:
    env = os.environ.copy()
    existing_pythonpath = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = (
        f"{SRC_DIR}{os.pathsep}{existing_pythonpath}"
        if existing_pythonpath
        else str(SRC_DIR)
    )

    gen_cmd = [
        sys.executable,
        "-m",
        "matcher.data_gen",
        "--seed",
        str(DEFAULT_SEED),
        "--output-dir",
        str(DEFAULT_OUTPUT_DIR),
    ]
    print(f"Running dataset generator: {' '.join(gen_cmd)}")
    gen_result = subprocess.run(gen_cmd, cwd=REPO_ROOT, env=env)
    if gen_result.returncode != 0:
        print("Dataset generation failed.", file=sys.stderr)
        return gen_result.returncode

    test_cmd = [sys.executable, "-m", "pytest", "-q"]
    print(f"Running test suite: {' '.join(test_cmd)}")
    test_result = subprocess.run(test_cmd, cwd=REPO_ROOT, env=env)
    if test_result.returncode != 0:
        print("Test suite failed.", file=sys.stderr)
        return test_result.returncode

    print("Reproduction succeeded.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
