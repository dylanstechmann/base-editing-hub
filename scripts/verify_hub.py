"""Standalone stdlib verification entrypoint for base-editing-hub (requires no PYTHONPATH or pytest)."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from baseevidence.receipts import verification_summary  # noqa: E402
from baseevidence.web_bundle import audit_modalities_supplement, check_web_bundle  # noqa: E402


def main() -> int:
    receipt_paths = sorted((REPO_ROOT / "data").glob("*receipt*.json"))
    receipts = verification_summary(receipt_paths)
    modalities = audit_modalities_supplement(REPO_ROOT)
    bundle = check_web_bundle(repo_root=REPO_ROOT)

    suite = unittest.defaultTestLoader.discover(str(REPO_ROOT / "tests"))
    runner = unittest.TextTestRunner(verbosity=1)
    result = runner.run(suite)

    summary = {
        "tests_run": result.testsRun,
        "tests_ok": result.wasSuccessful(),
        "receipts_verified": receipts["totals"]["verified"],
        "modalities_verified": modalities["study_count"],
        "web_bundle_status": bundle["status"],
    }
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0 if result.wasSuccessful() and receipts["totals"]["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
