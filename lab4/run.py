"""Run reproducible lab 4 experiments, retaining actual stdout and exit codes locally."""

import io
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "lab4/local"
BASELINE = "7b69ced44ef8c9d75e47ff17013839ea8606d04f"


def run(name, args, baseline=False):
    environment = {**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    source = OUTPUT / "baseline/lab3/src" if baseline else ROOT / "lab3/src"
    environment["PYTHONPATH"] = str(source)
    environment["COVERAGE_FILE"] = str(OUTPUT / ".coverage")
    process = subprocess.run(
        [sys.executable, *args],
        cwd=ROOT,
        env=environment,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    (OUTPUT / f"{name}.txt").write_text(
        f"Command: {args}\nExit: {process.returncode}\n{process.stdout}\n{process.stderr}",
        encoding="utf-8",
    )
    print(name, process.returncode, flush=True)
    return process.returncode


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    archive = subprocess.check_output(
        ["git", "archive", "--format=zip", BASELINE, "lab3/src"], cwd=ROOT
    )
    zipfile.ZipFile(io.BytesIO(archive)).extractall(OUTPUT / "baseline")
    run(
        "baseline-regressions",
        [
            "-m",
            "pytest",
            "lab4/tests/test_regressions.py",
            "-q",
            "-p",
            "no:cacheprovider",
        ],
        True,
    )
    run(
        "baseline-fuzz",
        ["-m", "pytest", "lab4/tests/test_fuzz.py", "-q", "-p", "no:cacheprovider"],
        True,
    )
    for label, source in [
        ("baseline", "lab4/local/baseline/lab3/src/secondhand"),
        ("fixed", "lab3/src/secondhand"),
        ("injected", "lab4/fixtures/injected.py"),
    ]:
        run(
            f"bandit-{label}",
            [
                "-m",
                "bandit",
                "-r",
                source,
                "-f",
                "json",
                "-o",
                str(OUTPUT / f"bandit-{label}.json"),
            ],
        )
        run(
            f"pylint-{label}",
            [
                "-m",
                "pylint",
                source,
                "--output-format=json",
                "--reports=n",
                "--score=n",
                "--disable=C,R",
                "--output",
                str(OUTPUT / f"pylint-{label}.json"),
            ],
        )
    code = run(
        "coverage-tests",
        [
            "-m",
            "coverage",
            "run",
            "--branch",
            "--source=lab3/src/secondhand",
            "-m",
            "pytest",
            "lab3/tests",
            "lab4/tests",
            "-q",
            "-p",
            "no:cacheprovider",
        ],
    )
    run(
        "coverage-json", ["-m", "coverage", "json", "-o", str(OUTPUT / "coverage.json")]
    )
    run(
        "coverage-summary",
        ["-m", "coverage", "report", "--include=*/domain.py", "--fail-under=80"],
    )
    (OUTPUT / "versions.json").write_text(
        json.dumps(
            {
                name: __import__("importlib.metadata").metadata.version(name)
                for name in ("pytest", "coverage", "hypothesis", "pylint", "bandit")
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    if code:
        raise SystemExit(code)


if __name__ == "__main__":
    main()
