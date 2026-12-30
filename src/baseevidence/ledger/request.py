"""Safe report path resolution, single-pass bounded JSON parsing, and request canonicalization."""

from __future__ import annotations

import hashlib
import json
import os
import stat
from collections.abc import Callable, Mapping, Sequence
from decimal import Decimal
from pathlib import Path
from typing import Any

from .. import _strict_json
from .config import INPUT_SCHEMA_ID, INPUT_SCHEMA_ID_V2, LedgerConfig, resolve_hook
from .helpers import (
    _bounded_repr,
    _count,
    _finite_float,
    _id_list,
    _keys,
    _mapping,
    _reject_constant,
    _sequence,
    _text,
    _unique_object,
)
from .registry import (
    ADAPTER_REGISTRY,
    DOMAIN_TO_ADAPTER,
    NATIVE_DOMAINS,
    OPTIONAL_REQUIREMENT_SELECTOR_KINDS,
    validate_requirement_selectors,
)
from .vocab import SHA256_RE

_SAFE_PATH_ERR = "report {source_id} path cannot be resolved safely inside request directory"


def _supports_dir_fd_open() -> bool:
    return os.open in getattr(os, "supports_dir_fd", set()) and hasattr(os, "O_NOFOLLOW")


def _open_report_safely(root: Path, raw_path: str, source_id: str) -> Any:
    """Open *raw_path* inside *root* using dir_fd + O_NOFOLLOW + O_NONBLOCK (M1.1)."""
    if not raw_path or "\\" in raw_path or raw_path.startswith("/") or os.path.isabs(raw_path):
        raise ValueError(_SAFE_PATH_ERR.format(source_id=source_id))
    parts = raw_path.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise ValueError(_SAFE_PATH_ERR.format(source_id=source_id))

    if _supports_dir_fd_open():
        dir_flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        if hasattr(os, "O_DIRECTORY"):
            dir_flags |= os.O_DIRECTORY
        if hasattr(os, "O_CLOEXEC"):
            dir_flags |= os.O_CLOEXEC
        file_flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        if hasattr(os, "O_CLOEXEC"):
            file_flags |= os.O_CLOEXEC

        try:
            current_fd = os.open(root, dir_flags)
        except OSError as error:
            raise ValueError(_SAFE_PATH_ERR.format(source_id=source_id)) from error

        try:
            for segment in parts[:-1]:
                try:
                    next_fd = os.open(segment, dir_flags, dir_fd=current_fd)
                except OSError as error:
                    raise ValueError(_SAFE_PATH_ERR.format(source_id=source_id)) from error
                finally:
                    os.close(current_fd)
                current_fd = next_fd

            try:
                file_fd = os.open(parts[-1], file_flags, dir_fd=current_fd)
            except OSError as error:
                raise ValueError(_SAFE_PATH_ERR.format(source_id=source_id)) from error
            finally:
                os.close(current_fd)
        except BaseException:
            raise

        try:
            return os.fdopen(file_fd, "rb")
        except BaseException:
            os.close(file_fd)
            raise

    # Fallback when dir_fd is unavailable (e.g. non-POSIX platforms).
    try:
        resolved_root = root.resolve(strict=True)
        resolved = (resolved_root / Path(*parts)).resolve(strict=True)
    except (OSError, RuntimeError) as error:
        raise ValueError(_SAFE_PATH_ERR.format(source_id=source_id)) from error
    if resolved == resolved_root or resolved_root not in resolved.parents:
        raise ValueError(_SAFE_PATH_ERR.format(source_id=source_id))
    return resolved.open("rb")


def _resolve_report(
    root: Path,
    entry: Mapping[str, Any],
    *,
    config: LedgerConfig | None = None,
) -> tuple[bytes, dict[str, Any]]:
    cfg = LedgerConfig() if config is None else config
    source_id = entry["source_id"]
    declared_bytes = _count(entry["bytes"], f"report {source_id}.bytes", minimum=1, maximum=cfg.max_report_bytes)
    digest = entry["sha256"]
    if not isinstance(digest, str) or SHA256_RE.fullmatch(digest) is None:
        raise ValueError(f"report {source_id}.sha256 must be 64 lowercase hexadecimal characters")
    raw_path = _text(entry["path"], f"report {source_id}.path", maximum=4096)

    with _open_report_safely(root, raw_path, source_id) as handle:
        opened_stat = os.fstat(handle.fileno())
        if stat.S_ISDIR(opened_stat.st_mode):
            raise ValueError(f"report {source_id} path is a directory, not a regular report file")
        if not stat.S_ISREG(opened_stat.st_mode):
            raise ValueError(f"report {source_id} path must resolve to a regular file, not a special file")
        if opened_stat.st_size != declared_bytes:
            raise ValueError(
                f"report {source_id} raw byte count mismatch: "
                f"declared {declared_bytes}, actual {opened_stat.st_size}"
            )
        chunks: list[bytes] = []
        total = 0
        while total <= declared_bytes:
            chunk = handle.read(min(cfg.read_chunk_bytes, declared_bytes + 1 - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
    raw = b"".join(chunks)
    if len(raw) != declared_bytes:
        raise ValueError(
            f"report {source_id} raw byte count mismatch: "
            f"declared {declared_bytes}, read {len(raw)}"
        )
    actual_digest = hashlib.sha256(raw).hexdigest()
    if actual_digest != digest:
        raise ValueError(
            f"report {source_id} ({_bounded_repr(raw_path, 256)}) SHA-256 mismatch: expected {digest}, actual {actual_digest}"
        )
    return raw, {"bytes": declared_bytes, "sha256": actual_digest}


def _default_loads_strict_json(
    raw: bytes,
    name: str,
    *,
    parse_float: Callable[[str], Any] = _finite_float,
    parse_int: Callable[[str], Any] | None = None,
) -> Any:
    try:
        return json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
            parse_float=parse_float,
            parse_int=parse_int,
        )
    except UnicodeDecodeError as error:
        raise ValueError(f"{name} must be UTF-8 JSON") from error
    except json.JSONDecodeError as error:
        raise ValueError(f"{name} must be valid strict JSON: {error.msg}") from error
    except RecursionError as error:
        raise ValueError(f"{name} JSON nesting is too deep") from error


def _check_json_nesting_depth(value: Any, name: str, max_nesting: int) -> None:
    stack: list[tuple[Any, int]] = [(iter((value,)), 0)]
    while stack:
        it, parent_depth = stack[-1]
        try:
            current = next(it)
        except StopIteration:
            stack.pop()
            continue
        depth = parent_depth + 1
        if depth > max_nesting:
            raise ValueError(f"{name} JSON nesting exceeds {max_nesting}")
        if isinstance(current, Mapping):
            stack.append((iter(current.values()), depth))
        elif isinstance(current, Sequence) and not isinstance(current, (str, bytes, bytearray)):
            stack.append((iter(current), depth))


def _default_parse_json(raw: bytes, name: str, *, max_nesting: int = 128) -> Any:
    document = _default_loads_strict_json(raw, name, parse_float=_finite_float)
    _check_json_nesting_depth(document, name, max_nesting)
    return document


def _schema_scan_limits(schema_id: str, cfg: LedgerConfig) -> tuple[str, int, int, int, str]:
    adapter = ADAPTER_REGISTRY.get(schema_id)
    if adapter is not None and adapter.schema_config is not None:
        sc = adapter.schema_config
        return (
            sc["raw_label"],
            cfg.by_const_name(sc["json_nesting"]),
            cfg.by_const_name(sc["json_nodes"]),
            cfg.by_const_name(sc["json_string_bytes"]),
            adapter.parse_mode,
        )
    parse_mode = adapter.parse_mode if adapter is not None else "float"
    return (
        adapter.label if adapter is not None else "report input",
        cfg.max_json_nesting,
        cfg.max_provisional_json_nodes,
        cfg.max_provisional_json_string_bytes,
        parse_mode,
    )


def parse_report_json_with_stats(
    raw: bytes,
    name: str,
    *,
    config: LedgerConfig,
    facade: Any = None,
    default_parse_json: Callable[..., Any] | None = None,
    default_loads_strict_json: Callable[..., Any] | None = None,
) -> tuple[Any, _strict_json.RawJsonStats]:
    """Parse report JSON once with pre-materialization stats via ``_strict_json.parse_bounded_json`` (H3)."""
    detected_mode = ["float"]
    seen_schema: list[str | None] = [None]

    def on_root_schema_id(schema_id: str) -> Mapping[str, Any]:
        seen_schema[0] = schema_id
        if schema_id not in ADAPTER_REGISTRY:
            raise ValueError(f"{name} has unsupported report schema_id: {_bounded_repr(schema_id)}")
        label, max_nest, max_nodes, max_str_bytes, parse_mode = _schema_scan_limits(schema_id, config)
        detected_mode[0] = parse_mode
        return {
            "label": label,
            "max_nesting": max_nest,
            "max_nodes": max_nodes,
            "max_string_bytes": max_str_bytes,
        }

    if facade is not None:
        sentinel = object()
        cur_parse = resolve_hook(facade, "_parse_json", sentinel)
        cur_loads = resolve_hook(facade, "_loads_strict_json", sentinel)
        parse_patched = cur_parse is not sentinel
        loads_patched = cur_loads is not sentinel
        if parse_patched or loads_patched:
            stats = _strict_json.parse_bounded_json(
                raw,
                label=name,
                max_nesting=config.max_json_nesting,
                max_nodes=config.max_provisional_json_nodes,
                max_string_bytes=config.max_provisional_json_string_bytes,
                count_leaf_depth=True,
                on_root_schema_id=on_root_schema_id,
                prescan_only=True,
            )
            if detected_mode[0] != "decimal" and seen_schema[0] in ADAPTER_REGISTRY:
                doc = cur_parse(raw, name) if parse_patched else cur_loads(raw, name, parse_float=_finite_float)
                return doc, stats

    decimal_float = _strict_json._make_decimal_parser(
        name, None, Decimal("1E+300"),
    )

    def dynamic_parse_float(token: str) -> Any:
        if detected_mode[0] == "decimal":
            return decimal_float(token)
        return _finite_float(token)

    doc, stats = _strict_json.parse_bounded_json(
        raw,
        label=name,
        max_nesting=config.max_json_nesting,
        max_nodes=config.max_provisional_json_nodes,
        max_string_bytes=config.max_provisional_json_string_bytes,
        max_int_digits=None,
        max_decimal_digits=None,
        count_leaf_depth=True,
        on_root_schema_id=on_root_schema_id,
        parse_float=dynamic_parse_float,
        return_stats=True,
    )
    if isinstance(doc, Mapping):
        root_schema = doc.get("schema_id")
        if isinstance(root_schema, str) and root_schema != seen_schema[0]:
            label, max_nest, max_nodes, max_str_bytes, parse_mode = _schema_scan_limits(root_schema, config)
            if stats.max_depth > max_nest:
                raise ValueError(f"{label} raw JSON nesting exceeds {max_nest}")
            if stats.nodes > max_nodes:
                raise ValueError(f"{label} raw JSON nodes exceed {max_nodes}")
            if stats.string_bytes > max_str_bytes:
                raise ValueError(f"{label} raw JSON string bytes exceed {max_str_bytes}")
            if parse_mode != detected_mode[0] and parse_mode == "decimal":
                doc = _strict_json.parse_bounded_json(
                    raw,
                    label=label,
                    max_nesting=max_nest,
                    max_nodes=max_nodes,
                    max_string_bytes=max_str_bytes,
                    max_int_digits=None,
                    max_decimal_digits=None,
                    parse_mode="decimal",
                )
    return doc, stats


def parse_request(
    document: Any,
    *,
    config: LedgerConfig | None = None,
) -> tuple[str, list[dict[str, Any]], list[dict[str, Any]], int, int]:
    """Validate and canonicalize a ``/1`` or ``/2`` ledger request."""
    cfg = LedgerConfig() if config is None else config
    request = _mapping(document, "cross-model safety ledger request")
    _keys(request, required={"schema_id", "ledger_id", "reports", "claims"}, name="cross-model safety ledger request")
    schema_id = request["schema_id"]
    if schema_id == INPUT_SCHEMA_ID:
        version = 1
    elif schema_id == INPUT_SCHEMA_ID_V2:
        version = 2
    else:
        raise ValueError(f"schema_id must be {INPUT_SCHEMA_ID} or {INPUT_SCHEMA_ID_V2}")

    ledger_id = _text(request["ledger_id"], "ledger_id")
    raw_reports = _sequence(request["reports"], "reports")
    raw_claims = _sequence(request["claims"], "claims")
    max_reports = cfg.report_limit(version)
    if not 1 <= len(raw_reports) <= max_reports:
        raise ValueError(f"reports must contain 1..{max_reports} entries")
    if not 1 <= len(raw_claims) <= cfg.max_claims:
        raise ValueError(f"claims must contain 1..{cfg.max_claims} entries")

    reports: list[dict[str, Any]] = []
    source_ids: set[str] = set()
    aggregate_bytes = 0
    for index, raw_report in enumerate(raw_reports):
        report = _mapping(raw_report, f"reports[{index}]")
        _keys(report, required={"source_id", "path", "bytes", "sha256", "scope_id"}, name=f"reports[{index}]")
        source_id = _text(report["source_id"], f"reports[{index}].source_id")
        if source_id in source_ids:
            raise ValueError(f"duplicate source_id: {source_id}")
        source_ids.add(source_id)
        scope_id = _text(report["scope_id"], f"reports[{index}].scope_id")
        byte_count = _count(report["bytes"], f"reports[{index}].bytes", minimum=1, maximum=cfg.max_report_bytes)
        aggregate_bytes += byte_count
        if aggregate_bytes > cfg.max_aggregate_report_bytes:
            raise ValueError(f"aggregate report bytes exceed {cfg.max_aggregate_report_bytes}")
        reports.append({
            "source_id": source_id,
            "path": report["path"],
            "bytes": byte_count,
            "sha256": report["sha256"],
            "scope_id": scope_id,
        })
    reports.sort(key=lambda item: item["source_id"])

    claims: list[dict[str, Any]] = []
    claim_ids: set[str] = set()
    total_requirements = 0
    for claim_index, raw_claim in enumerate(raw_claims):
        claim = _mapping(raw_claim, f"claims[{claim_index}]")
        _keys(claim, required={"claim_id", "claim_kind", "scope_id", "requirements"}, name=f"claims[{claim_index}]")
        claim_id = _text(claim["claim_id"], f"claims[{claim_index}].claim_id")
        if claim_id in claim_ids:
            raise ValueError(f"duplicate claim_id: {claim_id}")
        claim_ids.add(claim_id)
        if claim["claim_kind"] not in ("research_evidence_completeness", "biological_or_clinical"):
            raise ValueError(f"claims[{claim_index}].claim_kind is unsupported")
        scope_id = _text(claim["scope_id"], f"claims[{claim_index}].scope_id")
        raw_requirements = _sequence(claim["requirements"], f"claims[{claim_index}].requirements")
        if not 1 <= len(raw_requirements) <= cfg.max_requirements_per_claim:
            raise ValueError(f"claims[{claim_index}].requirements must contain 1..{cfg.max_requirements_per_claim} entries")
        total_requirements += len(raw_requirements)
        if total_requirements > cfg.max_total_requirements:
            raise ValueError(f"total requirements exceed {cfg.max_total_requirements}")

        requirements: list[dict[str, Any]] = []
        canonical_requirements: set[str] = set()
        for requirement_index, raw_requirement in enumerate(raw_requirements):
            req_name = f"claims[{claim_index}].requirements[{requirement_index}]"
            requirement = _mapping(raw_requirement, req_name)
            if version >= 2:
                _keys(
                    requirement,
                    required={"domain"},
                    optional={"scope_id", "selectors"},
                    name=req_name,
                )
            else:
                _keys(
                    requirement,
                    required={"domain"},
                    optional={*OPTIONAL_REQUIREMENT_SELECTOR_KINDS, "scope_id"},
                    name=req_name,
                )

            domain = requirement["domain"]
            if not isinstance(domain, str) or domain not in NATIVE_DOMAINS:
                raise ValueError(f"unsupported native domain: {_bounded_repr(domain)}")
            if "scope_id" in requirement:
                requirement_scope_id = _text(requirement["scope_id"], f"{req_name}.scope_id")
                if requirement_scope_id != scope_id:
                    raise ValueError(f"{req_name}.scope_id does not match claim scope_id")

            adapter = DOMAIN_TO_ADAPTER[domain]
            if version >= 2:
                raw_selectors_obj = requirement.get("selectors", {})
                raw_selectors_map = _mapping(raw_selectors_obj, f"{req_name}.selectors")
                _keys(
                    raw_selectors_map,
                    required=set(),
                    optional=set(OPTIONAL_REQUIREMENT_SELECTOR_KINDS),
                    name=f"{req_name}.selectors",
                )
                parsed_selectors: dict[str, list[str]] = {}
                for key in sorted(raw_selectors_map):
                    ids = _id_list(
                        raw_selectors_map[key],
                        f"{req_name}.selectors.{key}",
                        max_ids_per_kind=cfg.max_ids_per_kind,
                    )
                    if key not in adapter.selector_kinds:
                        # Reject even empty invalid keys under /2 unless empty? SPEC says /2 omits empty lists; reject disallowed keys uniformly.
                        validate_requirement_selectors(
                            domain, {key: ids or ["__disallowed__"]}, claim_index, requirement_index,
                            key_prefix="selectors.",
                        )
                    if ids:
                        parsed_selectors[key] = ids
                canonical: dict[str, Any] = {
                    "domain": domain,
                    "scope_id": scope_id,
                    "selectors": parsed_selectors,
                }
            else:
                parsed_present: dict[str, list[str]] = {}
                for key in sorted(requirement):
                    if key in ("domain", "scope_id"):
                        continue
                    ids = _id_list(
                        requirement[key],
                        f"{req_name}.{key}",
                        max_ids_per_kind=cfg.max_ids_per_kind,
                    )
                    if key not in adapter.selector_kinds:
                        # Legacy /1: empty region_ids/locus_ids/axis_ids allowed on schemas with adapter_schema_config or restricted selectors
                        if not ids and key in ("region_ids", "locus_ids", "axis_ids") and len(adapter.selector_kinds) > 10:
                            continue
                        validate_requirement_selectors(
                            domain, {key: ids or ["__disallowed__"]}, claim_index, requirement_index,
                            key_prefix="",
                        )
                    parsed_present[key] = ids

                canonical = {
                    "domain": domain,
                    "scope_id": scope_id,
                    "region_ids": parsed_present.get("region_ids", []),
                    "locus_ids": parsed_present.get("locus_ids", []),
                    "axis_ids": parsed_present.get("axis_ids", []),
                }
                for key in sorted(adapter.selector_kinds):
                    if key not in canonical:
                        canonical[key] = parsed_present.get(key, [])

            fingerprint = json.dumps(canonical, sort_keys=True, separators=(",", ":"))
            if fingerprint in canonical_requirements:
                raise ValueError(f"claims[{claim_index}] contains a duplicate requirement")
            canonical_requirements.add(fingerprint)
            requirements.append(canonical)

        requirements.sort(key=lambda item: json.dumps(item, sort_keys=True, separators=(",", ":")))
        claims.append({
            "claim_id": claim_id,
            "claim_kind": claim["claim_kind"],
            "scope_id": scope_id,
            "requirements": requirements,
        })
    claims.sort(key=lambda item: item["claim_id"])

    return ledger_id, reports, claims, total_requirements, version


def _canonical_request(
    document: Any,
    *,
    config: LedgerConfig | None = None,
) -> tuple[str, list[dict[str, Any]], list[dict[str, Any]], int]:
    ledger_id, reports, claims, count, _version = parse_request(document, config=config)
    return ledger_id, reports, claims, count
