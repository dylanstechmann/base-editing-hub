"""Strict, bounded, deterministic JSON parsing, serialization, and diagnostics.

Pure Python 3.11+ standard-library core shared across Wave 11-29 empirical
validators, dynamical simulators, CLI/dataset I/O, and the cross-model safety
ledger.
"""

from __future__ import annotations

import json
import math
import os
import re
import stat
import sys
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

DEFAULT_READ_CHUNK_BYTES = 1_048_576
DEFAULT_MAX_JSON_NESTING = 128
DEFAULT_MAX_DIAGNOSTIC_BYTES = 160
DEFAULT_MAX_BLOCKING_REASON_TEXT_BYTES = 1_024
DEFAULT_MAX_NATIVE_NUMBER = Decimal("1e300")

_TOKEN_RE = re.compile(
    r'[ \t\r\n]*(?:'
    r'([\[{\]},:])'
    r'|"([^"\\\x00-\x1f]{0,65536})"'
    r'|(-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?)'
    r'|(true|false|null)'
    r'|(-Infinity|Infinity|NaN)'
    r'|([^ \t\r\n])'
    r')',
)
_STR_SEGMENT_RE = re.compile(
    r'[^"\\\x00-\x1f]+'
    r'|\\(["\\/bfnrt]|u[0-9a-fA-F]{4})'
    r'|(["\\\x00-\x1f])'
    r'|\\(.)',
    re.DOTALL,
)
_CONTROL_ESCAPE_RE = re.compile(r"[\x00-\x1f\x7f]")

_STATE_ROOT = 0
_STATE_OBJ_KEY_OR_END = 1
_STATE_OBJ_KEY = 2
_STATE_OBJ_COLON = 3
_STATE_OBJ_VALUE = 4
_STATE_OBJ_COMMA_OR_END = 5
_STATE_ARR_FIRST_OR_END = 6
_STATE_ARR_VALUE = 7
_STATE_ARR_COMMA_OR_END = 8

_ZERO_CHUNK = b"0" * 65_536


@dataclass(frozen=True, slots=True)
class RawJsonStats:
    """Accounting metadata collected during a single strict JSON pre-scan."""

    nodes: int
    max_depth: int
    string_bytes: int
    key_count: int
    schema_id: str | None = None


def contains_surrogate(value: str) -> bool:
    """Return True if *value* contains any unpaired UTF-16 surrogate code point."""
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return True
    return False


def _escape_control_char(match: re.Match[str]) -> str:
    char = match.group(0)
    if char == "\n":
        return "\\n"
    if char == "\r":
        return "\\r"
    if char == "\t":
        return "\\t"
    return f"\\x{ord(char):02x}"


def escape_control_chars(value: str) -> str:
    """Escape ASCII control characters (including ANSI ESC and newlines)."""
    return _CONTROL_ESCAPE_RE.sub(_escape_control_char, value)


def truncate_utf8_bytes(value: str, max_bytes: int = DEFAULT_MAX_BLOCKING_REASON_TEXT_BYTES) -> str:
    """Safely truncate *value* to at most *max_bytes* UTF-8 bytes without splitting code points."""
    if max_bytes <= 0:
        return ""
    encoded = value.encode("utf-8", "replace")
    if len(encoded) <= max_bytes:
        return value
    if max_bytes <= 3:
        return encoded[:max_bytes].decode("utf-8", "ignore")
    prefix = encoded[: max_bytes - 3].decode("utf-8", "ignore")
    return f"{prefix.rstrip()}..."


def compact_diagnostic_token(value: Any, max_bytes: int = DEFAULT_MAX_DIAGNOSTIC_BYTES) -> str:
    """Escape control/ANSI/newline characters and compact long tokens safely."""
    text = value if isinstance(value, str) else bounded_repr(value, max_bytes=max_bytes)
    escaped = escape_control_chars(text)
    encoded = escaped.encode("utf-8", "replace")
    if len(encoded) <= max_bytes:
        return escaped
    if max_bytes <= 5:
        return truncate_utf8_bytes(escaped, max_bytes)
    head_bytes = max(1, (max_bytes - 3) // 2)
    tail_bytes = max(1, max_bytes - 3 - head_bytes)
    head = encoded[:head_bytes].decode("utf-8", "ignore")
    tail = encoded[-tail_bytes:].decode("utf-8", "ignore")
    return f"{head}...{tail}"


def compact_diagnostic_decimal(value: Decimal) -> str:
    """Format a Decimal compactly using only ``Decimal.as_tuple()``."""
    if not value.is_finite():
        return "<non-finite Decimal>"
    sign, digits, exponent = value.as_tuple()
    prefix = "-" if sign else ""
    digit_count = len(digits)
    adjusted = exponent + digit_count - 1
    head_digits = digits[:19]
    head_text = "".join(str(digit) for digit in head_digits)
    if digit_count > len(head_digits):
        return f"{prefix}{head_text[0]}.{head_text[1:]}...e{adjusted:+d}"
    if exponent == 0:
        return f"{prefix}{head_text}"
    if exponent < 0 and adjusted >= -6:
        fractional = -exponent
        if digit_count > fractional:
            point = digit_count - fractional
            return f"{prefix}{head_text[:point]}.{head_text[point:]}"
        return f"{prefix}0.{'0' * (fractional - digit_count)}{head_text}"
    mantissa = head_text if len(head_text) == 1 else f"{head_text[0]}.{head_text[1:]}"
    return f"{prefix}{mantissa}E{adjusted:+d}"


def bounded_repr(value: Any, max_bytes: int = DEFAULT_MAX_DIAGNOSTIC_BYTES) -> str:
    """Render *value* safely with control chars escaped and UTF-8 bytes capped."""
    if max_bytes <= 0:
        return ""
    if isinstance(value, str):
        if len(value) <= max_bytes:
            return truncate_utf8_bytes(repr(value), max_bytes)
        clipped = truncate_utf8_bytes(value, max(1, max_bytes - 32))
        return truncate_utf8_bytes(repr(clipped), max_bytes)
    if isinstance(value, Decimal):
        return truncate_utf8_bytes(compact_diagnostic_decimal(value), max_bytes)
    if value is None or type(value) in (bool, int, float):
        return truncate_utf8_bytes(repr(value), max_bytes)
    if isinstance(value, Mapping):
        if not value:
            return "{}"
        parts: list[str] = []
        sub_cap = max(16, max_bytes // 4)
        for index, (key, child) in enumerate(value.items()):
            if index >= 4:
                parts.append(f"... ({len(value) - index} items omitted)")
                break
            parts.append(f"{bounded_repr(key, sub_cap)}: {bounded_repr(child, sub_cap)}")
        return truncate_utf8_bytes("{" + ", ".join(parts) + "}", max_bytes)
    if isinstance(value, (list, tuple)):
        if not value:
            return "[]" if isinstance(value, list) else "()"
        parts = []
        sub_cap = max(16, max_bytes // 4)
        for index, child in enumerate(value):
            if index >= 4:
                parts.append(f"... ({len(value) - index} items omitted)")
                break
            parts.append(bounded_repr(child, sub_cap))
        open_b, close_b = ("[", "]") if isinstance(value, list) else ("(", ")")
        return truncate_utf8_bytes(open_b + ", ".join(parts) + close_b, max_bytes)
    try:
        return truncate_utf8_bytes(repr(value), max_bytes)
    except Exception:
        return truncate_utf8_bytes(f"<{type(value).__name__}>", max_bytes)


def read_regular_bounded(
    path: str | Path,
    max_bytes: int,
    label: str,
    *,
    chunk_bytes: int = DEFAULT_READ_CHUNK_BYTES,
) -> bytes:
    """Read a regular file non-blockingly up to *max_bytes*, raising ``ValueError`` on failure."""
    if chunk_bytes <= 0:
        raise ValueError("chunk_bytes must be positive")
    target = Path(path)
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    fd: int | None = None
    try:
        fd = os.open(target, flags)
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise ValueError(f"{label} must be a regular file")
        if max_bytes < 0:
            raise ValueError(f"{label} exceeds {max_bytes} bytes")
        with os.fdopen(fd, "rb") as handle:
            fd = None
            chunks: list[bytes] = []
            total = 0
            while total <= max_bytes:
                chunk = handle.read(min(chunk_bytes, max_bytes + 1 - total))
                if not chunk:
                    break
                chunks.append(chunk)
                total += len(chunk)
                if total > max_bytes:
                    raise ValueError(f"{label} exceeds {max_bytes} bytes")
    except ValueError:
        raise
    except (OSError, RuntimeError) as error:
        detail = error.strerror if isinstance(error, OSError) and error.strerror else str(error)
        raise ValueError(f"cannot read {label} {path}: {detail}") from error
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass
    return b"".join(chunks)


def validate_json_limits(
    root: Any,
    label: str,
    *,
    max_nesting: int,
    max_nodes: int | None = None,
    max_string_bytes: int | None = None,
    count_leaf_depth: bool = False,
) -> tuple[int, int, int]:
    """Validate nesting/node/string-byte limits using an O(depth) iterator stack."""
    nodes = 0
    max_depth = 0
    string_bytes = 0
    stack: list[tuple[bool, Iterator[Any], int]] = []

    def check_node(value: Any, depth: int) -> None:
        nonlocal nodes, max_depth, string_bytes
        nodes += 1
        if max_nodes is not None and nodes > max_nodes:
            raise ValueError(f"{label} JSON exceeds {max_nodes} nodes")
        if isinstance(value, Mapping):
            if depth > max_nesting:
                raise ValueError(f"{label} JSON nesting exceeds {max_nesting}")
            if depth > max_depth:
                max_depth = depth
            stack.append((True, iter(value.items()), depth + 1))
            return
        if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
            if depth > max_nesting:
                raise ValueError(f"{label} JSON nesting exceeds {max_nesting}")
            if depth > max_depth:
                max_depth = depth
            stack.append((False, iter(value), depth + 1))
            return
        if count_leaf_depth:
            if depth > max_nesting:
                raise ValueError(f"{label} JSON nesting exceeds {max_nesting}")
            if depth > max_depth:
                max_depth = depth
        if isinstance(value, str):
            if contains_surrogate(value):
                raise ValueError(f"{label} contains an unpaired surrogate")
            if max_string_bytes is not None:
                b_len = len(value) if value.isascii() else len(value.encode("utf-8"))
                string_bytes += b_len
                if string_bytes > max_string_bytes:
                    raise ValueError(f"{label} JSON string bytes exceed {max_string_bytes}")

    check_node(root, 1)
    while stack:
        is_map, iterator, child_depth = stack[-1]
        try:
            item = next(iterator)
        except StopIteration:
            stack.pop()
            continue
        if is_map:
            key, val = item
            if not isinstance(key, str) or contains_surrogate(key):
                raise ValueError(f"{label} object keys must be Unicode-scalar strings")
            if max_string_bytes is not None:
                k_len = len(key) if key.isascii() else len(key.encode("utf-8"))
                string_bytes += k_len
                if string_bytes > max_string_bytes:
                    raise ValueError(f"{label} JSON string bytes exceed {max_string_bytes}")
            check_node(val, child_depth)
        else:
            check_node(item, child_depth)
    return nodes, max_depth, string_bytes


def _scan_escaped_string(
    text: str,
    quote_pos: int,
    max_chars: int | None,
    max_total_string_bytes: int | None,
    current_string_bytes: int,
    label: str,
    *,
    need_value: bool,
) -> tuple[int, int, str | None]:
    """Scan a JSON string containing escapes or >65536 chars in bounded chunks.

    Returns ``(end_pos, utf8_byte_len, decoded_or_None)``.
    """
    decoded_chars = 0
    pos = quote_pos + 1
    length = len(text)
    pending_high_surrogate = False
    while pos < length:
        match = _STR_SEGMENT_RE.match(text, pos)
        if match is None:
            raise ValueError(f"{label} has an invalid JSON string escape")
        pos = match.end()
        group = match.lastindex
        if group is None:
            # Plain span [^"\\\x00-\x1f]+
            if pending_high_surrogate:
                raise ValueError(f"{label} contains an unpaired escaped surrogate")
            span_len = pos - match.start()
            decoded_chars += span_len
            if max_chars is not None and decoded_chars > max_chars:
                raise ValueError(f"{label} decoded string exceeds {max_chars} characters")
            continue
        if group == 1:
            # Valid escape sequence after backslash
            esc = match.group(1)
            if esc[0] == "u":
                code = int(esc[1:], 16)
                if 0xD800 <= code <= 0xDBFF:
                    if pending_high_surrogate:
                        raise ValueError(f"{label} contains an unpaired escaped surrogate")
                    pending_high_surrogate = True
                    continue
                if 0xDC00 <= code <= 0xDFFF:
                    if not pending_high_surrogate:
                        raise ValueError(f"{label} contains an unpaired escaped surrogate")
                    pending_high_surrogate = False
                    decoded_chars += 1
                else:
                    if pending_high_surrogate:
                        raise ValueError(f"{label} contains an unpaired escaped surrogate")
                    decoded_chars += 1
            else:
                if pending_high_surrogate:
                    raise ValueError(f"{label} contains an unpaired escaped surrogate")
                decoded_chars += 1
            if max_chars is not None and decoded_chars > max_chars:
                raise ValueError(f"{label} decoded string exceeds {max_chars} characters")
            continue
        if group == 2:
            # Closing quote, backslash, or unescaped control char
            ch = match.group(2)
            if ch == '"':
                if pending_high_surrogate:
                    raise ValueError(f"{label} contains an unpaired escaped surrogate")
                if need_value or max_total_string_bytes is not None:
                    try:
                        decoded_val, end_pos = json.decoder.scanstring(text, quote_pos + 1, True)
                    except json.JSONDecodeError as error:
                        raise ValueError(f"{label} has an invalid JSON string: {error.msg}") from error
                    byte_len = len(decoded_val) if decoded_val.isascii() else len(decoded_val.encode("utf-8"))
                    if max_total_string_bytes is not None and current_string_bytes + byte_len > max_total_string_bytes:
                        raise ValueError(
                            f"{label} raw JSON string bytes exceed {max_total_string_bytes}"
                        )
                    return end_pos, byte_len, decoded_val if need_value else None
                return pos, decoded_chars, None
            if ord(ch) < 0x20:
                raise ValueError(f"{label} contains an unescaped control character")
            raise ValueError(f"{label} ends in an incomplete escape")
        # group == 3: invalid backslash escape
        raise ValueError(f"{label} has an invalid escape")
    raise ValueError(f"{label} has an unterminated JSON string")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON object key: {bounded_repr(key)}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON number is not allowed: {value}")


def _make_int_parser(
    label: str,
    max_int_digits: int | None,
    max_native_number: Decimal | None,
) -> Callable[[str], int]:
    def parse_int(value: str) -> int:
        digits = value[1:] if value.startswith("-") else value
        if max_int_digits is not None and len(digits) > max_int_digits:
            raise ValueError(f"{label} JSON integer exceeds {max_int_digits} digits")
        py_limit = sys.get_int_max_str_digits() if hasattr(sys, "get_int_max_str_digits") else 0
        if (py_limit > 0 and len(digits) > py_limit) or len(digits) > 4000:
            negative = value.startswith("-")
            result = 0
            for start in range(0, len(digits), 9):
                chunk = digits[start : start + 9]
                result = result * (10 ** len(chunk)) + int(chunk)
            parsed = -result if negative else result
        else:
            parsed = int(value)
        if max_native_number is not None and abs(parsed) > max_native_number:
            raise ValueError(f"{label} JSON integer exceeds the native bound")
        return parsed

    return parse_int


def _make_decimal_parser(
    label: str,
    max_decimal_digits: int | None,
    max_native_number: Decimal | None,
) -> Callable[[str], Decimal]:
    def parse_decimal(value: str) -> Decimal:
        if max_decimal_digits is not None and len(value) > max_decimal_digits + 32:
            raise ValueError(f"{label} JSON decimal exceeds its lexical bound")
        try:
            result = Decimal(value)
        except InvalidOperation as error:
            raise ValueError(f"{label} JSON decimal is invalid") from error
        if not result.is_finite():
            raise ValueError(f"non-finite JSON number is not allowed: {value}")
        parts = result.as_tuple()
        if max_decimal_digits is not None and (
            len(parts.digits) > max_decimal_digits or abs(parts.exponent) > max_decimal_digits
        ):
            raise ValueError(f"{label} must be finite within the native decimal/digit bound")
        if max_native_number is not None and result.copy_abs() > max_native_number:
            raise ValueError(f"{label} must be finite within the native decimal/digit bound")
        return Decimal(0) if result == 0 else result

    return parse_decimal


def _make_float_parser(label: str) -> Callable[[str], float]:
    def parse_float(value: str) -> float:
        parsed = float(value)
        if not math.isfinite(parsed):
            raise ValueError(f"{label} non-finite float is not allowed: {value}")
        return 0.0 if parsed == 0.0 else parsed

    return parse_float


def _prescan_strict_json(
    text: str,
    label: str,
    *,
    max_nesting: int,
    max_nodes: int | None,
    max_key_chars: int | None,
    max_string_chars: int | None,
    max_string_bytes: int | None,
    max_int_digits: int | None,
    max_decimal_digits: int | None,
    count_leaf_depth: bool,
    on_root_schema_id: Callable[[str], Mapping[str, Any] | None] | None,
) -> RawJsonStats:
    cur_label = label
    cur_max_nesting = max_nesting
    cur_max_nodes = max_nodes
    cur_max_string_bytes = max_string_bytes
    nesting_noun = "raw JSON nesting" if count_leaf_depth else "JSON nesting"
    nodes_noun = "raw JSON nodes exceed" if count_leaf_depth else "JSON exceeds"
    text_is_ascii = text.isascii()

    nodes = 0
    max_depth = 0
    string_bytes = 0
    key_count = 0
    schema_id: str | None = None

    stack: list[int] = []
    root_keys: list[str | None] = []
    state = _STATE_ROOT
    done = False
    pos = 0
    length = len(text)

    while pos < length:
        iterator = _TOKEN_RE.finditer(text, pos)
        restarted = False
        for match in iterator:
            pos = match.end()
            kind = match.lastindex
            if done:
                raise ValueError(f"{label} has trailing JSON content near character {match.start()}")

            if kind == 1:
                ch = match.group(1)
                if ch == "{":
                    if state not in (_STATE_ROOT, _STATE_OBJ_VALUE, _STATE_ARR_FIRST_OR_END, _STATE_ARR_VALUE):
                        raise ValueError(f"{label} must be valid strict JSON near character {match.start()}")
                    if len(stack) == 1 and stack[0] == _STATE_OBJ_VALUE and root_keys and root_keys[0] == "schema_id" and on_root_schema_id is not None:
                        raise ValueError(f"{label} has unsupported report schema_id: {bounded_repr(ch)}")
                    nodes += 1
                    depth = len(stack) + 1
                    if depth > max_depth:
                        max_depth = depth
                    if max_depth > cur_max_nesting:
                        raise ValueError(f"{cur_label} {nesting_noun} exceeds {cur_max_nesting}")
                    if cur_max_nodes is not None and nodes > cur_max_nodes:
                        if count_leaf_depth:
                            raise ValueError(f"{cur_label} {nodes_noun} {cur_max_nodes}")
                        raise ValueError(f"{cur_label} {nodes_noun} {cur_max_nodes} nodes")
                    if state != _STATE_ROOT:
                        stack[-1] = _STATE_OBJ_COMMA_OR_END if stack[-1] == _STATE_OBJ_VALUE else _STATE_ARR_COMMA_OR_END
                    stack.append(_STATE_OBJ_KEY_OR_END)
                    if len(stack) == 1:
                        root_keys.append(None)
                    state = _STATE_OBJ_KEY_OR_END
                    continue
                if ch == "[":
                    if state not in (_STATE_ROOT, _STATE_OBJ_VALUE, _STATE_ARR_FIRST_OR_END, _STATE_ARR_VALUE):
                        raise ValueError(f"{label} must be valid strict JSON near character {match.start()}")
                    if len(stack) == 1 and stack[0] == _STATE_OBJ_VALUE and root_keys and root_keys[0] == "schema_id" and on_root_schema_id is not None:
                        raise ValueError(f"{label} has unsupported report schema_id: {bounded_repr(ch)}")
                    nodes += 1
                    depth = len(stack) + 1
                    if depth > max_depth:
                        max_depth = depth
                    if max_depth > cur_max_nesting:
                        raise ValueError(f"{cur_label} {nesting_noun} exceeds {cur_max_nesting}")
                    if cur_max_nodes is not None and nodes > cur_max_nodes:
                        if count_leaf_depth:
                            raise ValueError(f"{cur_label} {nodes_noun} {cur_max_nodes}")
                        raise ValueError(f"{cur_label} {nodes_noun} {cur_max_nodes} nodes")
                    if state != _STATE_ROOT:
                        stack[-1] = _STATE_OBJ_COMMA_OR_END if stack[-1] == _STATE_OBJ_VALUE else _STATE_ARR_COMMA_OR_END
                    stack.append(_STATE_ARR_FIRST_OR_END)
                    state = _STATE_ARR_FIRST_OR_END
                    continue
                if ch == "}":
                    if state not in (_STATE_OBJ_KEY_OR_END, _STATE_OBJ_COMMA_OR_END):
                        raise ValueError(f"{label} must be valid strict JSON near character {match.start()}")
                    stack.pop()
                    if not stack:
                        done = True
                    else:
                        state = stack[-1]
                    continue
                if ch == "]":
                    if state not in (_STATE_ARR_FIRST_OR_END, _STATE_ARR_COMMA_OR_END):
                        raise ValueError(f"{label} must be valid strict JSON near character {match.start()}")
                    stack.pop()
                    if not stack:
                        done = True
                    else:
                        state = stack[-1]
                    continue
                if ch == ":":
                    if state != _STATE_OBJ_COLON:
                        raise ValueError(f"{label} must be valid strict JSON near character {match.start()}")
                    stack[-1] = _STATE_OBJ_VALUE
                    state = _STATE_OBJ_VALUE
                    continue
                if ch == ",":
                    if state == _STATE_OBJ_COMMA_OR_END:
                        stack[-1] = _STATE_OBJ_KEY
                        state = _STATE_OBJ_KEY
                        continue
                    if state == _STATE_ARR_COMMA_OR_END:
                        stack[-1] = _STATE_ARR_VALUE
                        state = _STATE_ARR_VALUE
                        continue
                    raise ValueError(f"{label} must be valid strict JSON near character {match.start()}")

            elif kind == 2:
                s_start = match.start(2)
                s_end = match.end(2)
                char_len = s_end - s_start
                if state in (_STATE_OBJ_KEY_OR_END, _STATE_OBJ_KEY):
                    if max_key_chars is not None and char_len > max_key_chars:
                        raise ValueError(f"{cur_label} object key decoded string exceeds {max_key_chars} characters")
                    key_count += 1
                    is_root_obj = len(stack) == 1 and on_root_schema_id is not None
                    if text_is_ascii:
                        string_bytes += char_len
                        if is_root_obj:
                            root_keys[0] = text[s_start:s_end]
                    else:
                        raw_str = text[s_start:s_end]
                        string_bytes += char_len if raw_str.isascii() else len(raw_str.encode("utf-8"))
                        if is_root_obj:
                            root_keys[0] = raw_str
                    if cur_max_string_bytes is not None and string_bytes > cur_max_string_bytes:
                        raise ValueError(f"{cur_label} raw JSON string bytes exceed {cur_max_string_bytes}")
                    stack[-1] = _STATE_OBJ_COLON
                    state = _STATE_OBJ_COLON
                    continue
                if state not in (_STATE_ROOT, _STATE_OBJ_VALUE, _STATE_ARR_FIRST_OR_END, _STATE_ARR_VALUE):
                    raise ValueError(f"{label} must be valid strict JSON near character {match.start()}")
                if max_string_chars is not None and char_len > max_string_chars:
                    raise ValueError(f"{cur_label} decoded string exceeds {max_string_chars} characters")
                is_schema_val = (
                    on_root_schema_id is not None
                    and len(stack) == 1
                    and stack[0] == _STATE_OBJ_VALUE
                    and root_keys
                    and root_keys[0] == "schema_id"
                )
                if cur_max_string_bytes is not None or is_schema_val:
                    if text_is_ascii:
                        string_bytes += char_len
                        if is_schema_val:
                            schema_id = text[s_start:s_end]
                    else:
                        raw_str = text[s_start:s_end]
                        string_bytes += char_len if raw_str.isascii() else len(raw_str.encode("utf-8"))
                        if is_schema_val:
                            schema_id = raw_str
                    if cur_max_string_bytes is not None and string_bytes > cur_max_string_bytes:
                        raise ValueError(f"{cur_label} raw JSON string bytes exceed {cur_max_string_bytes}")
                    if is_schema_val and schema_id is not None:
                        override = on_root_schema_id(schema_id)
                        if override is not None:
                            if "label" in override and override["label"] is not None:
                                cur_label = str(override["label"])
                            if "max_nesting" in override and override["max_nesting"] is not None:
                                cur_max_nesting = int(override["max_nesting"])
                            if "max_nodes" in override and override["max_nodes"] is not None:
                                cur_max_nodes = int(override["max_nodes"])
                            if "max_string_bytes" in override and override["max_string_bytes"] is not None:
                                cur_max_string_bytes = int(override["max_string_bytes"])
                nodes += 1
                depth = len(stack) + 1 if count_leaf_depth else max(1, len(stack))
                if depth > max_depth:
                    max_depth = depth
                if max_depth > cur_max_nesting:
                    raise ValueError(f"{cur_label} {nesting_noun} exceeds {cur_max_nesting}")
                if cur_max_nodes is not None and nodes > cur_max_nodes:
                    if count_leaf_depth:
                        raise ValueError(f"{cur_label} {nodes_noun} {cur_max_nodes}")
                    raise ValueError(f"{cur_label} {nodes_noun} {cur_max_nodes} nodes")
                if cur_max_string_bytes is not None and string_bytes > cur_max_string_bytes:
                    raise ValueError(f"{cur_label} raw JSON string bytes exceed {cur_max_string_bytes}")
                if not stack:
                    done = True
                else:
                    stack[-1] = _STATE_OBJ_COMMA_OR_END if stack[-1] == _STATE_OBJ_VALUE else _STATE_ARR_COMMA_OR_END
                    state = stack[-1]
                continue

            elif kind == 3:
                if state not in (_STATE_ROOT, _STATE_OBJ_VALUE, _STATE_ARR_FIRST_OR_END, _STATE_ARR_VALUE):
                    raise ValueError(f"{label} must be valid strict JSON near character {match.start()}")
                n_start = match.start(3)
                n_end = match.end(3)
                if on_root_schema_id is not None and len(stack) == 1 and stack[0] == _STATE_OBJ_VALUE and root_keys and root_keys[0] == "schema_id":
                    raise ValueError(f"{label} has unsupported report schema_id: {bounded_repr(text[n_start:n_end])}")
                if max_decimal_digits is not None or max_int_digits is not None:
                    num_token = text[n_start:n_end]
                    if "." in num_token or "e" in num_token or "E" in num_token:
                        if max_decimal_digits is not None and len(num_token) > max_decimal_digits + 32:
                            raise ValueError(f"{cur_label} JSON decimal exceeds its lexical bound")
                    else:
                        digit_len = len(num_token) - (1 if num_token.startswith("-") else 0)
                        if max_int_digits is not None and digit_len > max_int_digits:
                            raise ValueError(f"{cur_label} JSON integer exceeds {max_int_digits} digits")
                nodes += 1
                depth = len(stack) + 1 if count_leaf_depth else max(1, len(stack))
                if depth > max_depth:
                    max_depth = depth
                if max_depth > cur_max_nesting:
                    raise ValueError(f"{cur_label} {nesting_noun} exceeds {cur_max_nesting}")
                if cur_max_nodes is not None and nodes > cur_max_nodes:
                    if count_leaf_depth:
                        raise ValueError(f"{cur_label} {nodes_noun} {cur_max_nodes}")
                    raise ValueError(f"{cur_label} {nodes_noun} {cur_max_nodes} nodes")
                if not stack:
                    done = True
                else:
                    stack[-1] = _STATE_OBJ_COMMA_OR_END if stack[-1] == _STATE_OBJ_VALUE else _STATE_ARR_COMMA_OR_END
                    state = stack[-1]
                continue

            elif kind == 4:
                if state not in (_STATE_ROOT, _STATE_OBJ_VALUE, _STATE_ARR_FIRST_OR_END, _STATE_ARR_VALUE):
                    raise ValueError(f"{label} must be valid strict JSON near character {match.start()}")
                if on_root_schema_id is not None and len(stack) == 1 and stack[0] == _STATE_OBJ_VALUE and root_keys and root_keys[0] == "schema_id":
                    raise ValueError(f"{label} has unsupported report schema_id: {bounded_repr(match.group(4))}")
                nodes += 1
                depth = len(stack) + 1 if count_leaf_depth else max(1, len(stack))
                if depth > max_depth:
                    max_depth = depth
                if max_depth > cur_max_nesting:
                    raise ValueError(f"{cur_label} {nesting_noun} exceeds {cur_max_nesting}")
                if cur_max_nodes is not None and nodes > cur_max_nodes:
                    if count_leaf_depth:
                        raise ValueError(f"{cur_label} {nodes_noun} {cur_max_nodes}")
                    raise ValueError(f"{cur_label} {nodes_noun} {cur_max_nodes} nodes")
                if not stack:
                    done = True
                else:
                    stack[-1] = _STATE_OBJ_COMMA_OR_END if stack[-1] == _STATE_OBJ_VALUE else _STATE_ARR_COMMA_OR_END
                    state = stack[-1]
                continue

            elif kind == 5:
                _reject_constant(match.group(5))

            else:
                ch = match.group(6)
                if ch != '"':
                    raise ValueError(f"{label} must be valid strict JSON near character {match.start(6)}")
                quote_pos = match.start(6)
                if state in (_STATE_OBJ_KEY_OR_END, _STATE_OBJ_KEY):
                    need_val = len(stack) == 1 and on_root_schema_id is not None
                    end_pos, b_len, decoded_val = _scan_escaped_string(
                        text,
                        quote_pos,
                        max_key_chars,
                        cur_max_string_bytes,
                        string_bytes,
                        f"{cur_label} object key",
                        need_value=need_val,
                    )
                    key_count += 1
                    string_bytes += b_len
                    if need_val:
                        root_keys[0] = decoded_val
                    stack[-1] = _STATE_OBJ_COLON
                    state = _STATE_OBJ_COLON
                    pos = end_pos
                    restarted = True
                    break
                if state not in (_STATE_ROOT, _STATE_OBJ_VALUE, _STATE_ARR_FIRST_OR_END, _STATE_ARR_VALUE):
                    raise ValueError(f"{label} must be valid strict JSON near character {quote_pos}")
                is_schema_val = (
                    on_root_schema_id is not None
                    and len(stack) == 1
                    and stack[0] == _STATE_OBJ_VALUE
                    and root_keys
                    and root_keys[0] == "schema_id"
                )
                end_pos, b_len, decoded_val = _scan_escaped_string(
                    text,
                    quote_pos,
                    max_string_chars,
                    cur_max_string_bytes,
                    string_bytes,
                    cur_label,
                    need_value=is_schema_val,
                )
                string_bytes += b_len
                if is_schema_val and decoded_val is not None:
                    schema_id = decoded_val
                    override = on_root_schema_id(decoded_val)
                    if override is not None:
                        if "label" in override and override["label"] is not None:
                            cur_label = str(override["label"])
                        if "max_nesting" in override and override["max_nesting"] is not None:
                            cur_max_nesting = int(override["max_nesting"])
                        if "max_nodes" in override and override["max_nodes"] is not None:
                            cur_max_nodes = int(override["max_nodes"])
                        if "max_string_bytes" in override and override["max_string_bytes"] is not None:
                            cur_max_string_bytes = int(override["max_string_bytes"])
                nodes += 1
                depth = len(stack) + 1 if count_leaf_depth else max(1, len(stack))
                if depth > max_depth:
                    max_depth = depth
                if max_depth > cur_max_nesting:
                    raise ValueError(f"{cur_label} {nesting_noun} exceeds {cur_max_nesting}")
                if cur_max_nodes is not None and nodes > cur_max_nodes:
                    if count_leaf_depth:
                        raise ValueError(f"{cur_label} {nodes_noun} {cur_max_nodes}")
                    raise ValueError(f"{cur_label} {nodes_noun} {cur_max_nodes} nodes")
                if cur_max_string_bytes is not None and string_bytes > cur_max_string_bytes:
                    raise ValueError(f"{cur_label} raw JSON string bytes exceed {cur_max_string_bytes}")
                if not stack:
                    done = True
                else:
                    stack[-1] = _STATE_OBJ_COMMA_OR_END if stack[-1] == _STATE_OBJ_VALUE else _STATE_ARR_COMMA_OR_END
                    state = stack[-1]
                pos = end_pos
                restarted = True
                break

        if not restarted:
            if pos < length and text[pos:].strip(" \t\r\n"):
                raise ValueError(f"{label} must be valid strict JSON near character {pos}")
            break

    if not done or stack:
        raise ValueError(f"{label} must be valid strict JSON: unexpected end of input")
    return RawJsonStats(
        nodes=nodes,
        max_depth=max_depth,
        string_bytes=string_bytes,
        key_count=key_count,
        schema_id=schema_id,
    )


def parse_bounded_json(
    raw: bytes,
    label: str = "JSON input",
    *,
    max_nesting: int = DEFAULT_MAX_JSON_NESTING,
    max_nodes: int | None = None,
    max_key_chars: int | None = None,
    max_string_chars: int | None = None,
    max_string_bytes: int | None = None,
    max_int_digits: int | None = None,
    max_decimal_digits: int | None = None,
    max_native_number: Decimal | None = DEFAULT_MAX_NATIVE_NUMBER,
    parse_mode: str = "decimal",
    parse_float: Callable[[str], Any] | None = None,
    parse_int: Callable[[str], Any] | None = None,
    count_leaf_depth: bool = False,
    on_root_schema_id: Callable[[str], Mapping[str, Any] | None] | None = None,
    return_stats: bool = False,
    prescan_only: bool = False,
) -> Any:
    """Parse strict UTF-8 JSON with pre-materialization lexical bounds and C-accelerated decoding."""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(f"{label} must be UTF-8 JSON") from error

    stats = _prescan_strict_json(
        text,
        label,
        max_nesting=max_nesting,
        max_nodes=max_nodes,
        max_key_chars=max_key_chars,
        max_string_chars=max_string_chars,
        max_string_bytes=max_string_bytes,
        max_int_digits=max_int_digits,
        max_decimal_digits=max_decimal_digits,
        count_leaf_depth=count_leaf_depth,
        on_root_schema_id=on_root_schema_id,
    )
    if prescan_only:
        return stats

    if parse_float is not None:
        eff_parse_float = parse_float
    elif parse_mode == "decimal":
        eff_parse_float = _make_decimal_parser(label, max_decimal_digits, max_native_number)
    elif parse_mode == "float":
        eff_parse_float = _make_float_parser(label)
    else:
        raise ValueError(f"unsupported parse_mode: {parse_mode}")

    if parse_int is not None:
        eff_parse_int = parse_int
    elif parse_mode == "decimal":
        eff_parse_int = _make_int_parser(label, max_int_digits, max_native_number)
    elif parse_mode == "float":
        eff_parse_int = _make_int_parser(label, max_int_digits, None)
    else:
        raise ValueError(f"unsupported parse_mode: {parse_mode}")

    try:
        parsed = json.loads(
            text,
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
            parse_float=eff_parse_float,
            parse_int=eff_parse_int,
        )
    except UnicodeDecodeError as error:
        raise ValueError(f"{label} must be UTF-8 JSON") from error
    except json.JSONDecodeError as error:
        raise ValueError(f"{label} must be valid strict JSON: {error.msg}") from error
    except RecursionError as error:
        raise ValueError(f"{label} JSON nesting is too deep") from error

    if return_stats:
        return parsed, stats
    return parsed


loads_strict_json = parse_bounded_json


def _decimal_parts(value: int | float | Decimal) -> tuple[int, tuple[int, ...], int, int]:
    """Return normalized ``(sign, digits, end_idx, exponent)`` via ``as_tuple()`` only."""
    if type(value) is bool or type(value) not in (int, float, Decimal) and not isinstance(value, Decimal):
        raise ValueError("booleans and non-numeric values are not JSON numbers")
    if type(value) is int:
        number = Decimal(value)
    elif type(value) is float:
        if not math.isfinite(value):
            raise ValueError("non-finite float is not allowed in canonical JSON")
        number = Decimal.from_float(0.0 if value == 0.0 else value)
    else:
        number = value
        if not number.is_finite():
            raise ValueError("non-finite Decimal is not allowed in canonical JSON")
    sign, digits, exponent = number.as_tuple()
    if not isinstance(exponent, int):
        raise ValueError("non-finite Decimal is not allowed in canonical JSON")
    end = len(digits)
    if end == 0 or (end == 1 and digits[0] == 0) or all(d == 0 for d in digits):
        return 0, (0,), 1, 0
    while exponent < 0 and end > 1 and digits[end - 1] == 0:
        end -= 1
        exponent += 1
    return sign, digits, end, exponent


def canonical_number(value: int | float | Decimal) -> str:
    """Format int/float/Decimal canonically using ``Decimal.as_tuple()`` only (never ``str()`` on Decimal)."""
    if type(value) is bool:
        raise ValueError("booleans are not JSON numbers in canonical numeric fields")
    if type(value) is int:
        return str(value)
    sign, digits, end, exponent = _decimal_parts(value)
    if end == 1 and digits[0] == 0:
        return "0"
    prefix = "-" if sign else ""
    digit_str = "".join(chr(48 + d) for d in digits[:end])
    if exponent >= 0:
        return prefix + digit_str + ("0" * exponent)
    frac = -exponent
    if end > frac:
        point = end - frac
        return f"{prefix}{digit_str[:point]}.{digit_str[point:]}"
    return f"{prefix}0.{'0' * (frac - end)}{digit_str}"


class _BaseCanonicalWriter:
    def __init__(
        self,
        max_bytes: int | None = None,
        *,
        ensure_ascii: bool = False,
        indent: int | None = None,
        label: str = "report",
    ) -> None:
        self.limit = max_bytes
        self.ensure_ascii = ensure_ascii
        self.indent = indent
        self.label = label
        self._key_cache: dict[str, bytes] = {}
        self._indent_cache: dict[int, bytes] = {}

    def indent_bytes(self, depth: int) -> bytes:
        if self.indent is None:
            return b""
        cached = self._indent_cache.get(depth)
        if cached is None:
            cached = b" " * (self.indent * depth)
            self._indent_cache[depth] = cached
        return cached

    def encode_string(self, value: str, role: str, *, is_key: bool = False) -> bytes:
        if not isinstance(value, str):
            raise ValueError(f"canonical JSON {role} must be a string")
        if is_key:
            cached = self._key_cache.get(value)
            if cached is not None:
                return cached
        if contains_surrogate(value):
            raise ValueError(f"canonical JSON {role} contains an unpaired surrogate")
        try:
            encoded = json.dumps(
                value, ensure_ascii=self.ensure_ascii, allow_nan=False,
            ).encode("utf-8")
        except UnicodeEncodeError as error:
            raise ValueError(f"canonical JSON {role} is not encodable Unicode scalar text") from error
        if is_key and len(self._key_cache) < 65_536:
            self._key_cache[value] = encoded
        return encoded

    def check_bytes(self, count: int) -> None:
        raise NotImplementedError

    def write(self, chunk: bytes) -> None:
        raise NotImplementedError

    def write_zeros(self, count: int) -> None:
        raise NotImplementedError

    def check_string(self, value: str, *, extra_bytes: int = 0) -> None:
        raise NotImplementedError


class CanonicalSizeWriter(_BaseCanonicalWriter):
    """Exact canonical byte counter; aborts at *max_bytes* without materializing output."""

    def __init__(
        self,
        max_bytes: int | None,
        *,
        ensure_ascii: bool = False,
        indent: int | None = None,
        label: str = "report",
    ) -> None:
        super().__init__(max_bytes, ensure_ascii=ensure_ascii, indent=indent, label=label)
        self.size = 0

    def check_bytes(self, count: int) -> None:
        if self.limit is not None and self.size + count > self.limit:
            raise ValueError(f"{self.label} exceeds {self.limit} serialized bytes")

    def write(self, chunk: bytes) -> None:
        self.size += len(chunk)
        if self.limit is not None and self.size > self.limit:
            raise ValueError(f"{self.label} exceeds {self.limit} serialized bytes")

    def write_zeros(self, count: int) -> None:
        if count > 0:
            self.size += count
            if self.limit is not None and self.size > self.limit:
                raise ValueError(f"{self.label} exceeds {self.limit} serialized bytes")

    def check_string(self, value: str, *, extra_bytes: int = 0) -> None:
        if self.limit is not None and len(value) + 2 + extra_bytes > self.limit - self.size:
            raise ValueError(f"{self.label} exceeds {self.limit} serialized bytes")

    def finish(self) -> int:
        return self.size


class CanonicalWriter(_BaseCanonicalWriter):
    """Streaming canonical JSON writer that aborts early at *max_bytes*."""

    def __init__(
        self,
        max_bytes: int | None = None,
        *,
        ensure_ascii: bool = False,
        indent: int | None = None,
        label: str = "report",
    ) -> None:
        super().__init__(max_bytes, ensure_ascii=ensure_ascii, indent=indent, label=label)
        self.buffer = bytearray()

    def check_bytes(self, count: int) -> None:
        if self.limit is not None and len(self.buffer) + count > self.limit:
            raise ValueError(f"{self.label} exceeds {self.limit} serialized bytes")

    def write(self, chunk: bytes) -> None:
        if self.limit is not None and len(self.buffer) + len(chunk) > self.limit:
            remaining = max(0, self.limit - len(self.buffer))
            self.buffer.extend(chunk[:remaining])
            raise ValueError(f"{self.label} exceeds {self.limit} serialized bytes")
        self.buffer.extend(chunk)

    def write_zeros(self, count: int) -> None:
        if count <= 0:
            return
        self.check_bytes(count)
        while count > 0:
            step = min(count, len(_ZERO_CHUNK))
            self.buffer.extend(_ZERO_CHUNK[:step])
            count -= step

    def check_string(self, value: str, *, extra_bytes: int = 0) -> None:
        if self.limit is not None and len(value) + 2 + extra_bytes > self.limit - len(self.buffer):
            raise ValueError(f"{self.label} exceeds {self.limit} serialized bytes")

    def finish(self) -> bytes:
        return bytes(self.buffer)


def _write_canonical_decimal(value: Decimal | float, writer: _BaseCanonicalWriter) -> None:
    sign, digits, end, exponent = _decimal_parts(value)
    if end == 1 and digits[0] == 0:
        writer.write(b"0")
        return
    if exponent >= 0:
        total_len = sign + end + exponent
        writer.check_bytes(total_len)
        if sign:
            writer.write(b"-")
        writer.write("".join(chr(48 + d) for d in digits[:end]).encode("ascii"))
        writer.write_zeros(exponent)
        return
    frac = -exponent
    if end > frac:
        point = end - frac
        writer.check_bytes(sign + end + 1)
        if sign:
            writer.write(b"-")
        writer.write("".join(chr(48 + d) for d in digits[:point]).encode("ascii"))
        writer.write(b".")
        writer.write("".join(chr(48 + d) for d in digits[point:end]).encode("ascii"))
        return
    zeros = frac - end
    writer.check_bytes(sign + 2 + zeros + end)
    writer.write(b"-0." if sign else b"0.")
    writer.write_zeros(zeros)
    writer.write("".join(chr(48 + d) for d in digits[:end]).encode("ascii"))


def emit_canonical(
    value: Any,
    writer: CanonicalWriter | CanonicalSizeWriter,
    *,
    max_nesting: int = DEFAULT_MAX_JSON_NESTING,
) -> None:
    """Iteratively emit canonical JSON into *writer* using an O(depth) iterator stack."""
    pending: list[tuple[Any, ...]] = [("value", value, 1)]
    exhausted = object()
    indented = writer.indent is not None
    colon_token = b": " if indented else b":"

    while pending:
        entry = pending.pop()
        action = entry[0]
        if action == "raw":
            writer.write(entry[1])
            continue
        if action in ("mapping_items", "sequence_items"):
            iterator, depth, index = entry[1], entry[2], entry[3]
            item = next(iterator, exhausted)
            if item is exhausted:
                continue
            pending.append((action, iterator, depth, index + 1))
            if action == "mapping_items":
                key, child = item
                extra = 2 if indented else 1
                writer.check_string(key, extra_bytes=extra + (1 if index else 0))
                key_bytes = writer.encode_string(key, "object key", is_key=True)
                if indented:
                    prefix = (b",\n" if index else b"") + writer.indent_bytes(depth) + key_bytes + colon_token
                else:
                    prefix = (b"," if index else b"") + key_bytes + colon_token
                pending.append(("value", child, depth + 1))
                pending.append(("raw", prefix))
            else:
                pending.append(("value", item, depth + 1))
                if indented:
                    prefix = (b",\n" if index else b"") + writer.indent_bytes(depth)
                    pending.append(("raw", prefix))
                elif index:
                    pending.append(("raw", b","))
            continue

        current, depth = entry[1], entry[2]
        if depth > max_nesting:
            raise ValueError(f"canonical JSON nesting exceeds {max_nesting}")
        if current is None:
            writer.write(b"null")
        elif current is True:
            writer.write(b"true")
        elif current is False:
            writer.write(b"false")
        elif type(current) is int:
            writer.write(str(current).encode("ascii"))
        elif type(current) in (float, Decimal) or isinstance(current, Decimal):
            _write_canonical_decimal(current, writer)
        elif isinstance(current, str):
            writer.check_string(current)
            writer.write(writer.encode_string(current, "string value"))
        elif isinstance(current, Mapping):
            if any(not isinstance(key, str) for key in current):
                raise ValueError("canonical JSON object keys must be strings")
            if not current:
                writer.write(b"{}")
                continue
            items = iter([(key, current[key]) for key in sorted(current)])
            if indented:
                writer.write(b"{\n")
                pending.append(("raw", b"\n" + writer.indent_bytes(depth - 1) + b"}"))
            else:
                writer.write(b"{")
                pending.append(("raw", b"}"))
            pending.append(("mapping_items", items, depth, 0))
        elif isinstance(current, Sequence) and not isinstance(current, (str, bytes, bytearray)):
            if not current:
                writer.write(b"[]")
                continue
            if indented:
                writer.write(b"[\n")
                pending.append(("raw", b"\n" + writer.indent_bytes(depth - 1) + b"]"))
            else:
                writer.write(b"[")
                pending.append(("raw", b"]"))
            pending.append(("sequence_items", iter(current), depth, 0))
        else:
            raise ValueError(f"unsupported canonical JSON value type: {type(current).__name__}")


def encode_canonical_json(
    value: Any,
    *,
    max_bytes: int | None = None,
    ensure_ascii: bool = False,
    indent: int | None = None,
    max_nesting: int = DEFAULT_MAX_JSON_NESTING,
    trailing_newline: bool = False,
    label: str = "report",
) -> bytes:
    """Encode *value* deterministically as canonical UTF-8 JSON."""
    writer = CanonicalWriter(
        max_bytes, ensure_ascii=ensure_ascii, indent=indent, label=label,
    )
    emit_canonical(value, writer, max_nesting=max_nesting)
    if trailing_newline:
        writer.write(b"\n")
    return writer.finish()


def json_exact_equal(
    left: Any,
    right: Any,
    *,
    max_nesting: int = DEFAULT_MAX_JSON_NESTING,
) -> bool:
    """Compare JSON structures iteratively with O(depth) stack and strict numeric rules.

    - ``bool`` and ``int`` are distinct.
    - ``Decimal`` compares by exact normalized Decimal value (and matches ``int``).
    - ``float`` compares by exact IEEE-754 value and sign bit (``0.0 != -0.0``),
      without coercing ``Decimal`` or ``int`` to ``float``.
    """
    exhausted = object()
    stack: list[tuple[Iterator[Any], int]] = []

    def compare_leaf_or_push(l_val: Any, r_val: Any, depth: int) -> bool:
        if depth > max_nesting:
            raise ValueError(f"exact JSON comparison nesting exceeds {max_nesting}")
        l_type = type(l_val)
        r_type = type(r_val)
        if l_type is bool or r_type is bool:
            return l_type is bool and r_type is bool and l_val is r_val
        if l_type is float or r_type is float:
            if l_type is not float or r_type is not float:
                return False
            if math.isnan(l_val) or math.isnan(r_val):
                return False
            return l_val == r_val and math.copysign(1.0, l_val) == math.copysign(1.0, r_val)
        if (l_type is int or isinstance(l_val, Decimal)) and (r_type is int or isinstance(r_val, Decimal)):
            l_dec = Decimal(l_val) if l_type is int else l_val
            r_dec = Decimal(r_val) if r_type is int else r_val
            if not l_dec.is_finite() or not r_dec.is_finite():
                return False
            return l_dec == r_dec
        if isinstance(l_val, Mapping):
            if not isinstance(r_val, Mapping) or l_val.keys() != r_val.keys():
                return False
            if l_val:
                stack.append((iter([(l_val[k], r_val[k]) for k in l_val]), depth + 1))
            return True
        if isinstance(l_val, list):
            if not isinstance(r_val, list) or len(l_val) != len(r_val):
                return False
            if l_val:
                stack.append((iter(zip(l_val, r_val, strict=True)), depth + 1))
            return True
        if l_type is not r_type:
            return False
        return bool(l_val == r_val)

    if not compare_leaf_or_push(left, right, 1):
        return False
    while stack:
        iterator, depth = stack[-1]
        pair = next(iterator, exhausted)
        if pair is exhausted:
            stack.pop()
            continue
        if not compare_leaf_or_push(pair[0], pair[1], depth):
            return False
    return True
