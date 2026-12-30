"""Assemble an honest Colab burst-compute dispatch record and append a receipt.

The CLI never requires Colab to exist: it hashes the notebook and every input
asset locally and appends one strict JSON line to the receipt file. A bare
record-only call stays ``planned``; passing ``--runtime-observed`` and/or
``--result`` marks the receipt ``observed`` because an actual run is recorded.
With ``--execute`` it only probes that a dispatch tool is installed; the probe
does not prove a runtime started.

Pure Python standard library; importable and testable without network access.
"""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from baseevidence.audit import parse_json  # noqa: E402

SCHEMA_ID = "base-editing-hub/colab-dispatch/1"
# Pinned 2026-04-01 commit of https://github.com/googlecolab/colab-mcp (main at pin time)
COLAB_MCP_SHA = "b9ab3899e0f1fa493390b1fd6d54aa2e464ecdf1"
COLAB_MCP_URL = f"git+https://github.com/googlecolab/colab-mcp@{COLAB_MCP_SHA}"
BACKENDS = ("session", "runtime", "enterprise")
DEFAULT_OUT = REPO_ROOT / "data" / "colab_dispatch_receipts.jsonl"
PROBE_TIMEOUT_SECONDS = 120

LIMITS = (
    "Consumer Colab (free or paid) has no guaranteed machine type or GPU; requested_gpu is a hint only and runtime_observed stays null until a live runtime is inspected.",
    "Remote outputs are untrusted until hashed locally; result_sha256 is recorded after retrieval and does not prove which runtime produced the file.",
    "Secrets must stay out of notebooks: pass them through environment variables or Colab secrets, never as literals in .ipynb cells.",
    "Without --execute nothing leaves this machine: a bare record-only call stays dispatch_status 'planned' and is not evidence that a remote run happened; supplying --runtime-observed or --result marks the receipt 'observed' because an actual run is being recorded.",
)


class DispatchError(Exception):
    """Validation or append-only refusal; maps to exit code 2."""


def sha256_file(path: Path) -> str:
    """Return the hex SHA-256 of a file, streaming so large assets stay cheap."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def template_notebook() -> dict[str, Any]:
    """Minimal valid nbformat-4 notebook with one empty code cell."""
    return {
        "cells": [
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": ["# Colab burst compute placeholder. Hash this notebook before dispatch.\n"],
            }
        ],
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def find_templates(root: Path = REPO_ROOT) -> list[Path]:
    """Return candidate stored notebook templates, preferring a ``notebooks/`` dir."""
    found: list[Path] = []
    for folder in (root / "notebooks", root / "docs"):
        if folder.is_dir():
            found.extend(sorted(folder.glob("*.ipynb")))
    return found


def _require_file(path: Path, label: str) -> Path:
    resolved = path.expanduser()
    if not resolved.is_file():
        raise DispatchError(f"{label} not found: {path}")
    return resolved


def probe_dispatch(backend: str, timeout: int = PROBE_TIMEOUT_SECONDS) -> tuple[str, str]:
    """Best-effort tool presence probe. Never raises for missing tools."""
    if backend == "enterprise":
        binary, command = "gcloud", ["gcloud", "colab", "runtimes", "list", "--format=value(name)"]
    else:
        binary = "uvx"
        command = ["uvx", "--from", COLAB_MCP_URL, "colab-mcp", "--help"]
    if shutil.which(binary) is None:
        return "tool_unavailable", f"{binary} is not on PATH; receipt is planned-only"
    try:
        completed = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError) as exc:  # pragma: no cover - defensive
        return "tool_error", f"{binary} probe failed: {exc}"
    if completed.returncode == 0:
        return "tool_ready", f"{binary} probe succeeded; no runtime was created or attached"
    return "tool_error", f"{binary} probe exited {completed.returncode}"


def build_record(
    notebook: Path,
    assets: Sequence[Path],
    backend: str,
    gpu: str,
    results: Sequence[Path] = (),
    *,
    execute: bool = False,
    runtime_observed: str | None = None,
) -> dict[str, Any]:
    if backend not in BACKENDS:
        raise DispatchError(f"unknown backend: {backend}")
    notebook = _require_file(notebook, "notebook")
    if not gpu.strip():
        raise DispatchError("--gpu must not be empty")

    asset_paths = sorted({_require_file(path, "asset") for path in assets}, key=str)
    result_paths = sorted({_require_file(path, "result") for path in results}, key=str)

    status, detail = ("planned", "bare record-only call; no --execute and no run evidence")
    if execute:
        status, detail = probe_dispatch(backend)
    if runtime_observed and result_paths:
        status, detail = "observed", f"runtime observed and {len(result_paths)} result file(s) hashed; receipt records an actual run"
    elif runtime_observed:
        status, detail = "observed", "runtime observed; receipt records an actual run"
    elif result_paths:
        status, detail = "observed", f"{len(result_paths)} result file(s) hashed; receipt records an actual run"

    return {
        "schema_id": SCHEMA_ID,
        "notebook": {"path": str(notebook), "sha256": sha256_file(notebook)},
        "assets": [{"path": str(path), "sha256": sha256_file(path)} for path in asset_paths],
        "backend": backend,
        "requested_gpu": gpu.strip(),
        "runtime_observed": runtime_observed,
        "result_sha256": {str(path): sha256_file(path) for path in result_paths},
        "dispatched_utc": utc_now(),
        "dispatch_status": status,
        "dispatch_detail": detail,
        "limits": list(LIMITS),
    }


def append_receipt(out: Path, record: dict[str, Any]) -> None:
    """Append one JSON line under an exclusive lock, refusing to touch a file that is not JSON lines.

    Existing bytes stay a prefix: a separator newline is only inserted when the file does not
    already end with one, and the write never rewrites earlier content.
    """
    out = out.expanduser()
    line = (json.dumps(record, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        handle = os.fdopen(os.open(out, os.O_RDWR | os.O_CREAT, 0o666), "r+b")
    except OSError as exc:
        raise DispatchError(f"append refusal: cannot open {out}: {exc}") from exc
    try:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        existing = handle.read()
        if existing.strip():
            for number, raw_line in enumerate(existing.splitlines(), start=1):
                if not raw_line.strip():
                    continue
                try:
                    loaded = parse_json(raw_line)
                except ValueError as exc:
                    raise DispatchError(f"append refusal: {out} line {number} is not strict JSON ({exc})") from exc
                if not isinstance(loaded, dict):
                    raise DispatchError(f"append refusal: {out} line {number} is not a JSON object")
        handle.seek(0, os.SEEK_END)
        if existing and not existing.endswith(b"\n"):
            handle.write(b"\n")
        handle.write(line)
        handle.flush()
        os.fsync(handle.fileno())
    finally:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        finally:
            handle.close()


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Assemble a Colab dispatch receipt without requiring Colab.")
    parser.add_argument("--notebook", type=Path, help="local .ipynb to dispatch")
    parser.add_argument("--assets", action="append", default=[], type=Path, help="input file (repeatable)")
    parser.add_argument("--result", action="append", default=[], type=Path, help="retrieved output file to hash (repeatable)")
    parser.add_argument("--backend", choices=BACKENDS, help="dispatch surface")
    parser.add_argument("--gpu", help="requested accelerator, free text (e.g. 'T4', 'CPU only')")
    parser.add_argument("--execute", action="store_true", help="best-effort tool probe; still does not launch a runtime")
    parser.add_argument("--runtime-observed", help="observed runtime name, if already known")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help=f"append-only receipt file (default: {DEFAULT_OUT})")
    parser.add_argument("--print-template", action="store_true", help="print a minimal .ipynb template and exit")
    parser.add_argument("--list-templates", action="store_true", help="list stored .ipynb templates and exit")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.print_template:
        print(json.dumps(template_notebook(), indent=2))
        return 0
    if args.list_templates:
        templates = find_templates()
        if not templates:
            print("no templates found under notebooks/ or docs/", file=sys.stderr)
        for template in templates:
            print(template)
        return 0 if templates else 1
    missing = [flag for flag, value in (("--notebook", args.notebook), ("--backend", args.backend), ("--gpu", args.gpu)) if not value]
    if missing:
        _parser().error("the following arguments are required: " + ", ".join(missing))
    try:
        record = build_record(
            args.notebook,
            args.assets,
            args.backend,
            args.gpu,
            args.result,
            execute=args.execute,
            runtime_observed=args.runtime_observed,
        )
        append_receipt(args.out, record)
    except DispatchError as exc:
        print(f"colab_dispatch: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({"out": str(args.out), "dispatch_status": record["dispatch_status"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
