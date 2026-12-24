"""Standalone stdlib verification entrypoint for base-editing-hub (requires no PYTHONPATH or pytest)."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "src"))

from baseevidence.oligo_design import load_vector_profiles, verify_vector_sequence  # noqa: E402
from baseevidence.receipts import verification_summary  # noqa: E402
from baseevidence.web_bundle import audit_modalities_supplement, check_web_bundle  # noqa: E402


def _verify_pinned_vectors(repo_root: Path) -> list[dict[str, object]]:
    profiles = load_vector_profiles(repo_root / "data" / "oligo_vector_profiles.json")
    verified: list[dict[str, object]] = []
    for name, vector in sorted(profiles["vectors"].items()):
        addgene_id = vector.get("addgene_id")
        if not addgene_id or vector.get("sequence_canonical_sha256") is None:
            continue
        gbk_path = repo_root / "data" / "datasets" / f"addgene_{addgene_id}" / "raw" / f"{addgene_id}.gbk"
        if not gbk_path.is_file():
            raise ValueError(f"Pinned vector sequence missing for #{addgene_id} ({name}): {gbk_path}")
        result = verify_vector_sequence(profiles, addgene_id, gbk_path.read_text(encoding="utf-8"))
        if result["digest_state"] != "match":
            raise ValueError(f"Pinned vector #{addgene_id} did not match digest: {result}")
        verified.append({"addgene_id": addgene_id, "vector": name, "digest_state": result["digest_state"]})
    return verified


def main() -> int:
    receipt_paths = sorted((REPO_ROOT / "data").glob("*receipt*.json"))
    receipts = verification_summary(receipt_paths)
    modalities = audit_modalities_supplement(REPO_ROOT)
    bundle = check_web_bundle(repo_root=REPO_ROOT)
    vectors = _verify_pinned_vectors(REPO_ROOT)

    suite = unittest.defaultTestLoader.discover(str(REPO_ROOT / "tests"))
    runner = unittest.TextTestRunner(verbosity=1)
    result = runner.run(suite)

    summary = {
        "tests_run": result.testsRun,
        "tests_ok": result.wasSuccessful(),
        "receipts_verified": receipts["totals"]["verified"],
        "modalities_verified": modalities["study_count"],
        "vectors_verified": len(vectors),
        "web_bundle_status": bundle["status"],
    }
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0 if result.wasSuccessful() and receipts["totals"]["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
