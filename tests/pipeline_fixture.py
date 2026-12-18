import shutil
import subprocess
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]
PIPELINE_FILES = (
    "schema.sql",
    "init_db.py",
    "ingest.py",
    "load_db.py",
    "route_metrics.sql",
    "export_route_metrics.py",
    "data/flights.csv",
)


def run_script(test_dir, script):
    result = subprocess.run(
        [sys.executable, script],
        cwd=test_dir,
        capture_output=True,
        text=True,
    )
    if result.returncode:
        raise RuntimeError(f"{script} failed:\n{result.stderr}")

    return result.stdout


def prepare_test_project(test_dir):
    (test_dir / "data").mkdir()

    for filename in PIPELINE_FILES:
        shutil.copy2(PROJECT_DIR / filename, test_dir / filename)

    return test_dir / "data" / "flights.sqlite"


def build_test_database(test_dir):
    db_path = prepare_test_project(test_dir)
    run_script(test_dir, "init_db.py")
    run_script(test_dir, "load_db.py")
    return db_path
