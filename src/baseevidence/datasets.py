"""Dataset-sample provenance receipts, byte binding, and BE-dataHIVE retrieval.

A dataset receipt records one deterministic retrieval event. It binds the
retained per-page response bytes and the transcribed canonical rows block with
SHA-256 digests, in the same structural spirit as ``receipts.py``: no
re-retrieval, no authentication, and no claim that a sampled dataset is the
whole database.
"""

import base64
import gzip
import hashlib
import http.client
import io
import json
import os
import random
import re
import tempfile
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen

from baseevidence import atomic_io
from baseevidence.audit import parse_json

HEX64 = re.compile(r"[0-9a-f]{64}")
ROWS_NAME = "rows.jsonl"
RAW_NAME = "raw/pages.jsonl.gz"
MAX_PAGE_BYTES = 4 << 20
SUMMARY_SCHEMA = "baseevidence-dataset-verification/1"
STATUS = "dataset_integrity_reported_not_retrieved"
LIMITS = [
    "Structural validation checks declared retrieval URLs, digests, row counts and retained bytes.",
    "A receipt hash proves which sample was retained, never that the sample is the whole source or that an interpretation of it is correct.",
    "Sampling plans, source truth and source licensing are recorded but not authenticated by this report.",
]
BEHIVE_BASE = "https://api.be-datahive.com"
BEHIVE_ENDPOINTS = ("bystander", "efficiency")
BEHIVE_TOTAL_ROWS = 463217
BEHIVE_SAMPLE_TARGET = 2000
BEHIVE_WINDOW = 100
BEHIVE_UA = "Mozilla/5.0"
BEHIVE_SCOPE = (
    "Deterministic fixed-offset stride sample of BE-dataHIVE measured base-editing read fractions "
    "from the /bystander and /efficiency API endpoints, retained for offline benchmark reuse; "
    "not a full-database download, independent validation, or efficiency prediction."
)
BEHIVE_LIMITS = (
    "Each endpoint has 463217 rows. Contiguous windows of 100 rows are requested at the fixed stride "
    "range(0, 463217, 23160), about 2000 rows per endpoint; row identity is therefore not uniformly "
    "random and records are clustered in 100-row windows, which is expected. Per-page raw response bytes are retained gzip-compressed losslessly in "
    "raw/pages.jsonl.gz with per-page SHA-256 values. rows.jsonl is a documented field subset, not "
    "every API column. Retrieval happened on the recorded date; later API changes are not mirrored, "
    "and no license is asserted by the site or this receipt."
)
BEHIVE_BYSTANDER_FIELDS = (
    "index", "original_id", "grna", "pam_sequence", "sequence", "full_context_sequence",
    "protospace_position", "pam_index", "grna_sequence_match", "chromosome", "location",
    "cell", "base_editor", "study_id", "total_count", "edited_count",
)
BEHIVE_EFFICIENCY_FIELDS = (
    "index", "original_id", "grna", "sequence", "protospace_position", "pam_index", "cell",
    "base_editor", "study_id", "total_count", "edited_count", "efficiency_full_grna_reported",
    "editing_windows_3_10_efficiency_reported", "efficiency_full_grna_calculated",
    "editing_windows_3_10_efficiency_calculated", "free_energy", "melt_temperature_grna",
)
POSITION_FIELDS = tuple(f"Position_{n}" for n in range(-11, 31))


def _position_fields(endpoint):
    return POSITION_FIELDS if endpoint == "bystander" else ()


def sample_offsets(total=BEHIVE_TOTAL_ROWS, target=BEHIVE_SAMPLE_TARGET, window=BEHIVE_WINDOW):
    """Fixed deterministic window stride: ~target/window windows of `window` contiguous rows."""
    return list(range(0, total, max(1, (total * window) // target)))


def page_url(endpoint, offset, limit=BEHIVE_WINDOW):
    return f"{BEHIVE_BASE}/{endpoint}?offset={offset}&limit={limit}"


_GATE_LOCK = threading.Lock()
_GATE_NEXT = 0.0


def _throttle(interval=0.35):
    """Small shared start-rate gate so bursts do not trip the host rate limiter."""
    global _GATE_NEXT
    with _GATE_LOCK:
        now = time.monotonic()
        wait = _GATE_NEXT - now
        _GATE_NEXT = max(now, _GATE_NEXT) + interval
    if wait > 0:
        time.sleep(wait)


def _require_https(url, name):
    if not isinstance(url, str):
        raise ValueError(f"{name}: URL must be a string")
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError(f"{name}: retrieval must be an HTTPS URL")


def _relative_path(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name}: raw_path must be a nonempty relative path")
    path = Path(value)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError(f"{name}: raw_path must stay below the receipt directory")
    return path


def _file_sha256(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _contained_file(base, relative, name):
    """Resolve a declared relative path and require it to stay inside the receipt directory."""
    base_real = Path(os.path.realpath(base))
    path = Path(os.path.realpath(Path(base) / relative))
    if not path.is_relative_to(base_real):
        raise ValueError(f"{name}: {relative.as_posix()} resolves outside {base_real}")
    return path


def _write_atomic(path, block):
    """Create a same-directory temp file and replace the target only on full write."""
    path = Path(path)
    temp_dir = Path(tempfile.mkdtemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp"))
    temp_file = temp_dir / path.name
    o_binary = getattr(os, "O_BINARY", 0)
    fd = None
    try:
        fd = os.open(temp_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL | o_binary, 0o666)
        with os.fdopen(fd, "wb") as stream:
            fd = None
            stream.write(block)
        os.replace(temp_file, path)
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass
        try:
            temp_file.unlink(missing_ok=True)
        except OSError:
            pass
        try:
            temp_dir.rmdir()
        except OSError:
            pass


def _write_exclusive(path, block):
    """Write exclusively without replacing an existing receipt or overriding umask."""
    path = Path(path)
    try:
        atomic_io.write_exclusive_atomic(path, block, label="dataset artifact")
    except ValueError as error:
        if "already exists" in str(error) or "append-only" in str(error):
            raise ValueError(f"dataset artifact exists already; receipts are append-only: {path}") from error
        raise


def _rows_bytes(rows):
    return b"".join(json.dumps(row, sort_keys=True, allow_nan=False).encode("utf-8") + b"\n" for row in rows)


def _raw_bytes(pages):
    buffer = io.BytesIO()
    with gzip.GzipFile(fileobj=buffer, mode="wb", mtime=0) as stream:
        for endpoint, offset, body in pages:
            entry = {"body_b64": base64.b64encode(body).decode("ascii"),
                     "body_sha256": hashlib.sha256(body).hexdigest(),
                     "endpoint": endpoint, "offset": offset}
            stream.write(json.dumps(entry, sort_keys=True).encode("utf-8") + b"\n")
    return buffer.getvalue()


def _verify_raw_pages(base_dir, name, raw_path):
    path = Path(base_dir) / raw_path
    if not path.is_file():
        raise ValueError(f"{name}: retained raw pages not found at {raw_path.as_posix()}")
    try:
        with gzip.open(path, "rb") as stream:
            for number, line in enumerate(stream, 1):
                if not line.strip():
                    raise ValueError(f"{name}: raw page line {number} is empty")
                entry = parse_json(line)
                if entry.get("endpoint") not in BEHIVE_ENDPOINTS or type(entry.get("offset")) is not int:
                    raise ValueError(f"{name}: raw page line {number} needs an endpoint and integer offset")
                body = base64.b64decode(entry["body_b64"], validate=True)
                if hashlib.sha256(body).hexdigest() != entry["body_sha256"]:
                    raise ValueError(f"{name}: raw page line {number} body digest does not bind its bytes")
    except (OSError, EOFError, KeyError, TypeError) as error:
        raise ValueError(f"{name}: raw page archive is malformed: {error}") from error


def validate_dataset_receipt(
    receipt,
    name,
    base_dir,
    *,
    _precomputed_raw_sha256=None,
    _precomputed_rows_sha256=None,
):
    """Structural dataset-receipt checks with local re-hashing; never re-retrieval."""
    if not isinstance(receipt, dict):
        raise ValueError(f"{name}: receipt must be an object")  # noqa: TRY004 -- malformed external data is a CLI validation error
    if receipt.get("kind") != "dataset":
        raise ValueError(f"{name}: kind must be 'dataset'")
    if not isinstance(receipt.get("dataset"), str) or not receipt["dataset"].strip():
        raise ValueError(f"{name}: dataset must be a nonempty name")
    _require_https(receipt.get("source_url"), name)
    if receipt.get("license_url") is not None:
        _require_https(receipt["license_url"], name)
    if receipt.get("final_url") is not None:
        _require_https(receipt["final_url"], name)
    if "userinfo_auth" in receipt and type(receipt["userinfo_auth"]) is not bool:
        raise ValueError(f"{name}: userinfo_auth must be a boolean")
    if "auth" in receipt and receipt["auth"] not in ("none", "header", "basic_userinfo"):
        raise ValueError(f"{name}: auth must be none, header, or basic_userinfo")
    if "expected_sha256" in receipt:
        expected = receipt["expected_sha256"]
        if not isinstance(expected, str) or not HEX64.fullmatch(expected):
            raise ValueError(f"{name}: expected_sha256 must be a lowercase 64-hex SHA-256")
        if expected != receipt.get("raw_sha256"):
            raise ValueError(f"{name}: expected_sha256 does not match raw_sha256")
    queries = receipt.get("queries")
    if not isinstance(queries, list) or not queries:
        raise ValueError(f"{name}: queries must be a nonempty list")
    for url in queries:
        _require_https(url, name)
    for key in ("rows_sha256", "raw_sha256"):
        if not isinstance(receipt.get(key), str) or not HEX64.fullmatch(receipt[key]):
            raise ValueError(f"{name}: {key} must be a lowercase 64-hex SHA-256")
    row_count = receipt.get("row_count")
    if type(row_count) is not int or row_count <= 0:
        raise ValueError(f"{name}: row_count must be a positive integer")
    scope, limits = receipt.get("scope"), receipt.get("limits")
    if not isinstance(scope, str) or not scope.strip():
        raise ValueError(f"{name}: needs a scope statement")
    if not isinstance(limits, str) or not limits.strip():
        raise ValueError(f"{name}: needs a limits statement")
    try:
        datetime.fromisoformat(receipt.get("retrieved_utc"))
    except (TypeError, ValueError) as error:
        raise ValueError(f"{name}: retrieved_utc must be ISO format") from error
    base = Path(base_dir)
    raw_path = _relative_path(receipt.get("raw_path"), name)
    raw_file = _contained_file(base, raw_path, name)
    if not raw_file.is_file():
        raise ValueError(f"{name}: retained raw pages not found at {raw_path.as_posix()}")
    actual_raw_sha = _precomputed_raw_sha256 if _precomputed_raw_sha256 is not None else _file_sha256(raw_file)
    if actual_raw_sha != receipt["raw_sha256"]:
        raise ValueError(f"{name}: raw_sha256 does not bind the retained raw page archive")
    if receipt.get("fetch") == "url_file":
        if row_count != 1:
            raise ValueError(f"{name}: single-file URL receipts must have row_count 1")
        if receipt["rows_sha256"] != receipt["raw_sha256"]:
            raise ValueError(f"{name}: single-file URL receipts must bind rows_sha256 to the raw file")
        return
    _verify_raw_pages(base, name, raw_path)
    rows_path = _contained_file(base, Path(ROWS_NAME), name)
    if not rows_path.is_file():
        raise ValueError(f"{name}: canonical rows not found at {ROWS_NAME}")
    rows_raw = rows_path.read_bytes()
    actual_rows_sha = (
        _precomputed_rows_sha256
        if _precomputed_rows_sha256 is not None
        else hashlib.sha256(rows_raw).hexdigest()
    )
    if actual_rows_sha != receipt["rows_sha256"]:
        raise ValueError(f"{name}: rows_sha256 does not bind the canonical rows block")
    if not rows_raw.endswith(b"\n"):
        raise ValueError(f"{name}: canonical rows block must be newline terminated")
    lines = rows_raw.splitlines()
    if len(lines) != row_count:
        raise ValueError(f"{name}: row_count does not match the canonical rows block")
    for number, line in enumerate(lines, 1):
        row = parse_json(line)
        if not isinstance(row, dict) or not row:
            raise ValueError(f"{name}: canonical row {number} must be a nonempty object")


def _inspect_receipt(path):
    entry = {"file": path.name, "sha256": None, "format_ok": False,
             "rows_block_ok": None, "status": ""}
    try:
        entry["sha256"] = _file_sha256(path)
        receipt = parse_json(path.read_bytes())
    except (ValueError, OSError) as error:
        entry["status"] = str(error)
        return entry
    raw_sha = None
    rows_sha = None
    if isinstance(receipt, dict):
        declared = receipt.get("rows_sha256")
        try:
            if receipt.get("fetch") == "url_file":
                if isinstance(receipt.get("raw_path"), str):
                    raw_path = _contained_file(path.parent, Path(receipt["raw_path"]), path.name)
                    if raw_path.is_file():
                        raw_sha = _file_sha256(raw_path)
                entry["rows_block_ok"] = bool(
                    isinstance(declared, str) and HEX64.fullmatch(declared)
                    and declared == receipt.get("raw_sha256") and raw_sha == declared)
            else:
                rows_path = _contained_file(path.parent, Path(ROWS_NAME), path.name)
                if rows_path.is_file():
                    rows_sha = _file_sha256(rows_path)
                entry["rows_block_ok"] = bool(isinstance(declared, str) and HEX64.fullmatch(declared)
                                              and rows_sha == declared)
        except (ValueError, OSError):
            entry["rows_block_ok"] = False
    try:
        validate_dataset_receipt(
            receipt,
            path.name,
            base_dir=path.parent,
            _precomputed_raw_sha256=raw_sha,
            _precomputed_rows_sha256=rows_sha,
        )
    except (ValueError, OSError) as error:
        entry["status"] = str(error)
        return entry
    entry["format_ok"] = True
    entry["status"] = "verified"
    return entry


def _unique_paths(paths):
    paths = [Path(path) for path in paths]
    counts = Counter(path.name for path in paths)
    duplicates = sorted(name for name, count in counts.items() if count > 1)
    if duplicates:
        names = ", ".join(repr(name) for name in duplicates)
        raise ValueError(f"Duplicate dataset receipt basename(s): {names}; receipt paths must have unique basenames")
    return paths


def verify_dataset_receipts(paths):
    """Validate dataset receipt files structurally and report names, not source truth."""
    results = {entry["file"]: entry["status"] for entry in map(_inspect_receipt, _unique_paths(paths))}
    return {"schema_version": 1, "status": STATUS,
            "receipts": dict(sorted(results.items())),
            "failures": sorted(name for name, result in results.items() if result != "verified"),
            "limits": list(LIMITS)}


def verification_summary(paths):
    """Deterministic machine-readable dataset verification; no source-truth claim."""
    entries = sorted((_inspect_receipt(path) for path in _unique_paths(paths)),
                     key=lambda entry: entry["file"])
    verified = sum(1 for entry in entries if entry["format_ok"])
    return {"schema": SUMMARY_SCHEMA, "status": STATUS,
            "totals": {"receipts": len(entries), "verified": verified,
                       "failed": len(entries) - verified},
            "receipts": entries, "limits": list(LIMITS)}


RETRY_AFTER_CAP = 30.0
RETRY_STATUSES = (429, 502, 503, 504, 508)


def _retry_after(value):
    """Parse an integer-seconds Retry-After header, or None when absent/non-integer."""
    headers = getattr(value, "headers", None)
    getter = getattr(headers, "get", None)
    raw = getter("Retry-After") if callable(getter) else None
    text = str(raw).strip() if raw is not None else ""
    return float(text) if text.isdigit() else None


def _get_page(url, offset, timeout=30, tries=8, window=BEHIVE_WINDOW):
    """One bounded page retrieval; retries only transient limit/flake responses and short/malformed bodies."""
    delay = 0.5
    last = "no attempt"
    for attempt in range(tries):
        retry_after = None
        try:
            _throttle()
            request = Request(url, headers={"User-Agent": BEHIVE_UA})
            with urlopen(request, timeout=timeout) as response:
                status = getattr(response, "status", None)
                body = response.read(MAX_PAGE_BYTES + 1)
            retry_after = _retry_after(response)
            if status in RETRY_STATUSES:
                last = f"HTTP {status}"
            elif status != 200:
                raise ValueError(f"retrieval did not return HTTP 200 for {url}: {status}")
            elif len(body) > MAX_PAGE_BYTES:
                last = f"oversized page body ({len(body)} bytes)"
            elif len(body) < 50:
                last = f"short body ({len(body)} bytes)"
            else:
                try:
                    rows = parse_json(body)
                except ValueError:
                    last = "malformed page body"
                    rows = None
                if rows is None:
                    pass
                elif not isinstance(rows, list) or not rows or len(rows) > window or not all(isinstance(row, dict) for row in rows):
                    last = "malformed page body"
                elif [row.get("index") for row in rows] != list(range(offset, offset + len(rows))):
                    last = f"page indexes do not start at offset {offset} or are not contiguous"
                else:
                    return body, rows
        except HTTPError as error:
            if error.code not in RETRY_STATUSES:
                raise ValueError(f"retrieval failed with HTTP {error.code} for {url}") from error
            retry_after = _retry_after(error)
            last = f"HTTP {error.code}"
        except (URLError, TimeoutError, OSError, http.client.HTTPException) as error:
            last = str(error)
        if attempt + 1 < tries:
            slow = last.startswith(("HTTP 508", "HTTP 429"))
            if slow:
                delay = max(delay, 15.0)
            if retry_after is not None:
                wait = min(retry_after, RETRY_AFTER_CAP)
            else:
                wait = delay * random.uniform(0.8, 1.2)
            time.sleep(wait)
            delay = min(delay * 2, 90.0 if slow else 8.0)
    raise ValueError(f"page retrieval failed after {tries} tries for {url}: {last}")


def _transcribe(endpoint, offset, row):
    fields = BEHIVE_BYSTANDER_FIELDS if endpoint == "bystander" else BEHIVE_EFFICIENCY_FIELDS
    out = {"_endpoint": endpoint, "_offset": offset}
    for field in fields + _position_fields(endpoint):
        if field in row:
            out[field] = row[field]
    return out


def _wait_for_service(timeout=30, tries=120):
    """Wait out a whole-service 508/502 outage before starting thousands of page requests."""
    offset = 77777
    url = page_url("bystander", offset, 1)
    last = "no probe"
    for attempt in range(tries):
        try:
            body, _ = _get_page(url, offset, timeout=timeout, tries=1, window=1)
            if body:
                return
        except ValueError as error:
            last = str(error)
        if attempt + 1 < tries:
            time.sleep(10)
    raise ValueError(f"BE-dataHIVE did not answer a health probe after {tries} tries: {last}")


def fetch_be_datahive(out_dir, timeout=30, workers=4, now=None):
    """Retrieve the fixed stride sample and write an append-only dataset receipt."""
    out_dir = Path(out_dir)
    receipt_path = out_dir / "receipt-be-datahive.json"
    rows_path = out_dir / ROWS_NAME
    raw_path = out_dir / RAW_NAME
    for path in (receipt_path, rows_path, raw_path):
        if path.exists():
            raise ValueError(f"dataset artifact exists already; receipts are append-only: {path}")
    offsets = sample_offsets()
    jobs = [(endpoint, offset) for endpoint in BEHIVE_ENDPOINTS for offset in offsets]
    _wait_for_service(timeout=timeout)

    def retrieve(job):
        endpoint, offset = job
        body, rows = _get_page(page_url(endpoint, offset), offset, timeout=timeout)
        return endpoint, offset, body, rows

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        fetched = list(pool.map(retrieve, jobs))
    order = {endpoint: index for index, endpoint in enumerate(BEHIVE_ENDPOINTS)}
    fetched.sort(key=lambda item: (order[item[0]], item[1]))
    pages = [(endpoint, offset, body) for endpoint, offset, body, _ in fetched]
    rows = [_transcribe(endpoint, offset + index, row)
            for endpoint, offset, _, page_rows in fetched
            for index, row in enumerate(page_rows)]
    rows_block = _rows_bytes(rows)
    raw_block = _raw_bytes(pages)
    retrieved_utc = now or datetime.now(timezone.utc).isoformat()
    receipt = {
        "kind": "dataset",
        "dataset": "be-datahive",
        "source_url": BEHIVE_BASE,
        "queries": [page_url(endpoint, offset) for endpoint, offset in jobs],
        "retrieved_utc": retrieved_utc,
        "row_count": len(rows),
        "rows_sha256": hashlib.sha256(rows_block).hexdigest(),
        "raw_path": RAW_NAME,
        "raw_sha256": hashlib.sha256(raw_block).hexdigest(),
        "scope": BEHIVE_SCOPE,
        "limits": BEHIVE_LIMITS,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    written = []
    try:
        for path, block in ((raw_path, raw_block), (rows_path, rows_block)):
            _write_atomic(path, block)
            written.append(path)
        _write_exclusive(receipt_path, (json.dumps(receipt, indent=2, allow_nan=False) + "\n").encode("utf-8"))
    except BaseException:
        for path in written:
            path.unlink(missing_ok=True)
        raise
    return receipt


URL_FETCH_UA = "Mozilla/5.0 (base-editing-hub dataset receipt fetcher)"


def _origin(url):
    parsed = urlparse(url)
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    return parsed.scheme, parsed.hostname, port


class _AuthStripRedirectHandler(HTTPRedirectHandler):
    """Drop an Authorization header once a redirect leaves the original origin.

    A redirect ``Location`` may itself carry ``user:pass@`` userinfo; the userinfo is stripped
    from the URL so it cannot leak into the receipt and is sent as HTTP Basic auth for that hop.
    """

    def __init__(self):
        super().__init__()
        self.origin = None
        self.userinfo_auth_attached = False

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parsed = urlparse(newurl)
        credentials = None
        if parsed.username is not None:
            credentials = f"{unquote(parsed.username)}:{unquote(parsed.password or '')}"
            newurl = parsed._replace(netloc=parsed.netloc.rsplit("@", 1)[-1]).geturl()
        new_request = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new_request is None:
            return None
        if self.origin is not None and _origin(newurl) != self.origin:
            new_request.remove_header("Authorization")
        if credentials is not None:
            new_request.add_header(
                "Authorization", "Basic " + base64.b64encode(credentials.encode("utf-8")).decode("ascii"))
            self.userinfo_auth_attached = True
        return new_request


def _parse_request_headers(values, name):
    parsed = {}
    for value in values or ():
        header_name, separator, header_value = value.partition(":")
        header_name = header_name.strip()
        if not separator or not header_name:
            raise ValueError(f"{name}: extra headers must be 'Name: Value' strings")
        parsed[header_name] = header_value.strip()
    return parsed


URL_FETCH_CHUNK = 1 << 18
URL_FETCH_MAX_BYTES = 16 << 30
URL_FETCH_SCOPE = (
    "One streamed HTTPS GET of {source_url} retained byte-for-byte as the single raw file {raw_path}; "
    "one receipt documents one retrieval event. Bytes are not decompressed, re-encoded, or interpreted, "
    "and no source-truth claim is made."
)
URL_FETCH_LIMITS = (
    "row_count counts one raw file, not one record. rows_sha256 and raw_sha256 bind the same retained bytes. "
    "Only the named file is retrieved; the containing dataset/release is not enumerated, and upstream server "
    "state can change after retrieved_utc. Content-Length is enforced against the received byte count unless "
    "the response is chunked. The receipt proves which bytes were retained, not that they are complete, "
    "current, or correctly interpreted."
)


def validate_url_filename(value, name):
    """Require a nonempty, safe relative path that stays below ``raw/``.

    Nested paths such as ``sub/x.gbk`` are allowed; absolute paths, any ``..``
    segment, and empty segments are not.
    """
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name}: filename must be a nonempty string")
    raw = value.strip()
    candidate = Path(raw)
    if candidate.is_absolute() or ".." in candidate.parts:
        raise ValueError(f"{name}: filename must stay below raw/")
    if any(part in ("", ".") for part in raw.split("/")):
        raise ValueError(f"{name}: filename must be a relative path without empty segments")
    return raw


def _fetch_filename(value, name):
    if value is None:
        return None
    return validate_url_filename(value, name)


def _default_filename(source_url, name):
    derived = unquote(urlparse(source_url).path).rstrip("/").rsplit("/", 1)[-1]
    if not derived:
        raise ValueError(f"{name}: cannot derive a filename from the URL; pass --filename")
    return _fetch_filename(derived, name)


def fetch_url_dataset(name, source_url, out_dir, *, filename=None, timeout=60, now=None,
                      chunk_size=URL_FETCH_CHUNK, headers=None, expected_sha256=None,
                      license_url=None):
    """Stream one HTTPS URL to ``raw/<filename>`` while hashing, then write a dataset receipt.

    The receipt is append-only: ``receipt-<name>.json`` and the raw file must both be absent. The single
    raw file is retained verbatim; ``row_count`` is 1 (one file), and ``rows_sha256`` repeats
    ``raw_sha256`` so the generic receipt validates through the same structural verifier. URLs carrying
    ``user:pass@`` userinfo send HTTP Basic credentials and record the stripped URL plus
    ``userinfo_auth``; the credentials themselves are never stored. Extra ``Name: Value`` headers
    may be supplied for token-gated sources. Any Authorization header is dropped when a redirect
    leaves the original origin, so it is not leaked to a third-party host; userinfo in a redirect
    ``Location`` becomes Basic auth for that hop, is stripped from the recorded URL, and is
    reported as ``auth: "basic_userinfo"`` with ``userinfo_auth: true``. ``filename`` may be a
    nested relative path below ``raw/``. A ``license_url`` may be recorded when supplied.
    """
    if not isinstance(name, str) or not name.strip():
        raise ValueError("dataset name must be a nonempty string")
    _require_https(source_url, name)
    if license_url is not None:
        _require_https(license_url, name)
    filename = _fetch_filename(filename, name) if filename is not None else _default_filename(source_url, name)
    parsed = urlparse(source_url)
    supplied_headers = _parse_request_headers(headers, name)
    if expected_sha256 is not None:
        expected_sha256 = expected_sha256.strip().lower()
        if not HEX64.fullmatch(expected_sha256):
            raise ValueError(f"{name}: expected_sha256 must be a lowercase 64-hex SHA-256")
    auth_supplied = False
    for key in [key for key in supplied_headers if key.lower() == "authorization"]:
        auth_supplied = True
        if key != "Authorization":
            supplied_headers["Authorization"] = supplied_headers.pop(key)
    request_headers = {"User-Agent": URL_FETCH_UA, **supplied_headers}
    userinfo_auth = parsed.username is not None
    if userinfo_auth:
        credentials = f"{unquote(parsed.username)}:{unquote(parsed.password or '')}"
        request_headers.setdefault(
            "Authorization", "Basic " + base64.b64encode(credentials.encode("utf-8")).decode("ascii"))
        source_url = parsed._replace(netloc=parsed.netloc.rsplit("@", 1)[-1]).geturl()
    out_dir = Path(out_dir)
    receipt_stem = re.sub(r"[^A-Za-z0-9._-]+", "_", name.strip())
    receipt_path = out_dir / f"receipt-{receipt_stem}.json"
    raw_relative = Path("raw") / filename
    raw_path = out_dir / raw_relative
    for path in (receipt_path, raw_path):
        if path.exists():
            raise ValueError(f"dataset artifact exists already; receipts are append-only: {path}")

    digest = hashlib.sha256()
    received = 0
    content_length = None
    chunked = False
    final_url = source_url
    redirect_userinfo_auth = False
    created = False
    request = Request(source_url, headers=request_headers)
    redirect_handler = _AuthStripRedirectHandler()
    redirect_handler.origin = _origin(source_url)
    opener = build_opener(redirect_handler)
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        try:
            with opener.open(request, timeout=timeout) as response:
                redirect_userinfo_auth = redirect_handler.userinfo_auth_attached
                resolver = getattr(response, "geturl", None)
                resolved = resolver() if callable(resolver) else None
                final_url = resolved or source_url
                final_parsed = urlparse(final_url)
                if final_parsed.username is not None:
                    final_url = final_parsed._replace(netloc=final_parsed.netloc.rsplit("@", 1)[-1]).geturl()
                if urlparse(final_url).scheme != "https":
                    raise ValueError(f"{name}: retrieval resolved to non-HTTPS URL {final_url}")
                status = getattr(response, "status", None)
                if status != 200:
                    raise ValueError(f"retrieval did not return HTTP 200 for {source_url}: {status}")
                headers_sent = getattr(response, "headers", None)
                transfer_encoding = headers_sent.get("Transfer-Encoding") if headers_sent is not None else None
                chunked = bool(transfer_encoding) and "chunked" in str(transfer_encoding).lower()
                declared = headers_sent.get("Content-Length") if headers_sent is not None else None
                if not chunked and declared is not None and str(declared).isdigit():
                    content_length = int(declared)
                fd = os.open(raw_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o666)
                created = True
                with os.fdopen(fd, "wb") as target:
                    while True:
                        block = response.read(chunk_size)
                        if not block:
                            break
                        received += len(block)
                        if received > URL_FETCH_MAX_BYTES:
                            raise ValueError(f"{name}: download exceeded {URL_FETCH_MAX_BYTES} bytes")
                        digest.update(block)
                        target.write(block)
        except (OSError, http.client.HTTPException) as error:
            raise ValueError(f"{name}: retrieval failed for {source_url}: {error}") from error
        if received == 0:
            raise ValueError(f"{name}: retrieval returned an empty body for {source_url}")
        if content_length is not None and received != content_length:
            raise ValueError(f"{name}: truncated download for {source_url}: "
                             f"Content-Length {content_length} but received {received} bytes")
        raw_sha256 = digest.hexdigest()
        if expected_sha256 is not None and raw_sha256 != expected_sha256:
            raise ValueError(f"{name}: retrieved SHA-256 {raw_sha256} does not match expected {expected_sha256}")
        if redirect_userinfo_auth:
            auth_mode = "basic_userinfo"
        elif auth_supplied:
            auth_mode = "header"
        elif userinfo_auth:
            auth_mode = "basic_userinfo"
        else:
            auth_mode = "none"
        if chunked:
            length_note = (f" Transfer-Encoding: chunked (Content-Length not compared); "
                           f"received {received} bytes.")
        elif content_length is not None:
            length_note = f" Server-declared Content-Length: {content_length} bytes; received {received} bytes."
        else:
            length_note = f" Server sent no Content-Length; received {received} bytes."
        receipt = {
            "kind": "dataset",
            "fetch": "url_file",
            "dataset": name.strip(),
            "source_url": source_url,
            "queries": [source_url],
            "retrieved_utc": now or datetime.now(timezone.utc).isoformat(),
            "row_count": 1,
            "bytes": received,
            "auth": auth_mode,
            "rows_sha256": raw_sha256,
            "raw_path": raw_relative.as_posix(),
            "raw_sha256": raw_sha256,
            "scope": URL_FETCH_SCOPE.format(source_url=source_url, raw_path=raw_relative.as_posix()),
            "limits": URL_FETCH_LIMITS + length_note,
        }
        if _origin(final_url) != _origin(source_url):
            receipt["final_url"] = final_url
        if license_url is not None:
            receipt["license_url"] = license_url
        if userinfo_auth or redirect_userinfo_auth:
            receipt["userinfo_auth"] = True
        if supplied_headers:
            receipt["request_headers"] = sorted(supplied_headers)
        if expected_sha256 is not None:
            receipt["expected_sha256"] = expected_sha256
        _write_exclusive(receipt_path, (json.dumps(receipt, indent=2, allow_nan=False) + "\n").encode("utf-8"))
    except BaseException:
        if created:
            raw_path.unlink(missing_ok=True)
        raise
    return receipt
