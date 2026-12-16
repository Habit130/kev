"""Shared test configuration.

`integration` marks cases that need real local model artifacts and an explicit opt-in
(`KEV_LOCAL_INFERENCE_CONFIG`); they are selected with `-k integration` and excluded from the default fast selection.

`research_data` marks cases that read the inherited research data in `runs/` and `evals/`. Since 2026-12-16 those
directories are not tracked in Git (see `.gitignore`): they run wherever the local copies exist and are skipped where
they do not (a fresh clone, CI, an agov check export). Registering the markers here keeps production packaging files
unchanged.
"""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
# Git keeps only runs/kev-deploy-*/deploy_check.json, so a runs/ directory alone does not mean the data is here.
RESEARCH_DATA = (ROOT / "evals").is_dir() and any(
    not path.name.startswith("kev-deploy-") for path in (ROOT / "runs").glob("*") if path.is_dir()
)


def pytest_configure(config):
    config.addinivalue_line("markers", "integration: needs real local model artifacts (KEV_LOCAL_INFERENCE_CONFIG)")
    config.addinivalue_line("markers", "research_data: reads the local, untracked research data in runs/ and evals/")


def pytest_collection_modifyitems(config, items):
    if RESEARCH_DATA:
        return
    skip = pytest.mark.skip(reason="needs the local research data in runs/ and evals/, which Git does not track")
    for item in items:
        if "research_data" in item.keywords:
            item.add_marker(skip)
