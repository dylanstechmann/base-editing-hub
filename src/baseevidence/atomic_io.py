"""Exclusive append-only atomic file publication and binary-safe stdout writing.

Pure Python 3.11+ standard-library core shared across ``cli.py``,
``datasets.py``, and ``cross_model_safety_ledger.py``.
"""

from __future__ import annotations

import errno
import os
import stat
import sys
import tempfile
from pathlib import Path

_READ_CHUNK_BYTES = 1_048_576
_NON_HARDLINK_ERRNOS = frozenset(
    code
    for name in ("EOPNOTSUPP", "ENOTSUP", "EPERM", "EXDEV", "EMLINK", "ENOSYS")
    if (code := getattr(errno, name, None)) is not None
)


class NativeOutputContentMismatch(ValueError):
    """Raised when revalidation detects content, size, inode, or metadata drift."""


def _dir_fd_supported(func: object, name: str) -> bool:
    if func in os.supports_dir_fd:
        return True
    return (
        callable(func)
        and type(func).__name__ != "builtin_function_or_method"
        and any(getattr(item, "__name__", None) == name for item in os.supports_dir_fd)
    )


def _supports_dir_fd_hardlink() -> bool:
    return (
        _dir_fd_supported(os.open, "open")
        and _dir_fd_supported(os.link, "link")
        and _dir_fd_supported(os.unlink, "unlink")
        and os.stat in os.supports_dir_fd
        and os.stat in os.supports_follow_symlinks
        and _dir_fd_supported(os.rmdir, "rmdir")
        and hasattr(os, "O_DIRECTORY")
        and hasattr(os, "O_NOFOLLOW")
    )


def _write_all_and_fsync(fd: int, data: bytes) -> None:
    view = memoryview(data)
    written = 0
    total = len(data)
    while written < total:
        step = os.write(fd, view[written:])
        if step <= 0:
            raise OSError("short write returned 0 bytes")
        written += step
    os.fsync(fd)


def _close_guarded(fd: int | None) -> None:
    if fd is not None:
        try:
            os.close(fd)
        except OSError:
            pass


def _lstat_identity(
    path: Path,
    *,
    parent_fd: int | None = None,
    name: str | None = None,
) -> tuple[int, int] | None:
    try:
        if parent_fd is not None and name is not None:
            st = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
        else:
            st = os.lstat(path)
    except OSError:
        return None
    if not stat.S_ISREG(st.st_mode):
        return None
    return (st.st_dev, st.st_ino)


def _unlink_if_same_identity(
    target: Path,
    identity: tuple[int, int],
    *,
    parent_fd: int | None = None,
) -> None:
    try:
        current = _lstat_identity(
            target,
            parent_fd=parent_fd,
            name=target.name if parent_fd is not None else None,
        )
        if current == identity:
            if parent_fd is not None:
                os.unlink(target.name, dir_fd=parent_fd)
            else:
                os.unlink(target)
    except OSError:
        pass


def _verify_fd_passes(
    fd: int,
    target: Path,
    expected_identity: tuple[int, int],
    data: bytes,
    *,
    parent_fd: int | None = None,
) -> None:
    expected_size = len(data)
    prev_meta: tuple[int, int, int] | None = None

    for pass_num in (1, 2):
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode):
            raise NativeOutputContentMismatch(
                f"published output {target} is not a regular file (mode={oct(before.st_mode)})"
            )
        actual_identity = (before.st_dev, before.st_ino)
        if actual_identity != expected_identity:
            raise NativeOutputContentMismatch(
                f"published output {target} inode changed on pass {pass_num}: "
                f"expected dev/ino={expected_identity}, actual dev/ino={actual_identity}"
            )
        current_path_identity = _lstat_identity(
            target,
            parent_fd=parent_fd,
            name=target.name if parent_fd is not None else None,
        )
        if current_path_identity != expected_identity:
            raise NativeOutputContentMismatch(
                f"published output {target} path identity changed on pass {pass_num}: "
                f"expected dev/ino={expected_identity}, actual dev/ino={current_path_identity}"
            )
        if before.st_size != expected_size:
            raise NativeOutputContentMismatch(
                f"published output {target} size mismatch on pass {pass_num}: "
                f"expected {expected_size} bytes, actual {before.st_size} bytes"
            )
        meta = (before.st_size, before.st_mtime_ns, before.st_ctime_ns)
        if prev_meta is not None and meta != prev_meta:
            raise NativeOutputContentMismatch(
                f"published output {target} metadata changed between verification passes: "
                f"pass1={prev_meta}, pass2={meta}"
            )

        os.lseek(fd, 0, os.SEEK_SET)
        offset = 0
        while offset < expected_size:
            chunk = os.read(fd, min(_READ_CHUNK_BYTES, expected_size - offset))
            if not chunk:
                raise NativeOutputContentMismatch(
                    f"published output {target} truncated at offset {offset}: "
                    f"expected {expected_size} bytes, read {offset} bytes"
                )
            expected_slice = data[offset : offset + len(chunk)]
            if chunk != expected_slice:
                mismatch_rel = next(
                    (idx for idx, (a, b) in enumerate(zip(chunk, expected_slice, strict=True)) if a != b),
                    0,
                )
                raise NativeOutputContentMismatch(
                    f"published output {target} content mismatch at byte offset {offset + mismatch_rel}: "
                    f"expected size={expected_size}, actual stat size={before.st_size}, "
                    f"inode={actual_identity}"
                )
            offset += len(chunk)
        trailing = os.read(fd, 1)
        if trailing:
            after_eof = os.fstat(fd)
            raise NativeOutputContentMismatch(
                f"published output {target} grew past offset {expected_size}: "
                f"expected {expected_size} bytes, actual {after_eof.st_size} bytes"
            )

        after = os.fstat(fd)
        after_meta = (after.st_size, after.st_mtime_ns, after.st_ctime_ns)
        after_path_identity = _lstat_identity(
            target,
            parent_fd=parent_fd,
            name=target.name if parent_fd is not None else None,
        )
        if after_meta != meta or after_path_identity != expected_identity:
            raise NativeOutputContentMismatch(
                f"published output {target} mutated during pass {pass_num} "
                f"(meta {meta} -> {after_meta}, dev/ino {expected_identity} -> {after_path_identity})"
            )
        prev_meta = after_meta


def _publish_direct_excl(
    target: Path,
    data: bytes,
    *,
    exists_msg: str,
    revalidate: bool,
) -> None:
    if target.exists() or target.is_symlink():
        raise ValueError(exists_msg)
    o_binary = getattr(os, "O_BINARY", 0)
    o_nofollow = getattr(os, "O_NOFOLLOW", 0)
    fd: int | None = None
    verify_fd: int | None = None
    created_identity: tuple[int, int] | None = None
    try:
        try:
            fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | o_binary, 0o666)
        except FileExistsError as error:
            raise ValueError(exists_msg) from error
        st = os.fstat(fd)
        created_identity = (st.st_dev, st.st_ino)
        _write_all_and_fsync(fd, data)
        os.close(fd)
        fd = None
        if revalidate:
            verify_fd = os.open(target, os.O_RDONLY | o_nofollow | o_binary)
            _verify_fd_passes(verify_fd, target, created_identity, data)
    except BaseException:
        _close_guarded(verify_fd)
        verify_fd = None
        _close_guarded(fd)
        fd = None
        if created_identity is not None:
            _unlink_if_same_identity(target, created_identity)
        raise
    finally:
        _close_guarded(verify_fd)
        _close_guarded(fd)


def _publish_dir_fd_hardlink(
    target: Path,
    data: bytes,
    *,
    exists_msg: str,
    revalidate: bool,
    temp_prefix: str,
) -> bool:
    """Attempt POSIX dir_fd + hardlink publication; return False to fall back on non-hardlink FS."""
    o_binary = getattr(os, "O_BINARY", 0)
    o_directory = getattr(os, "O_DIRECTORY", 0)
    o_nofollow = getattr(os, "O_NOFOLLOW", 0)

    temp_dir: Path | None = None
    temp_file: Path | None = None
    temp_rel: str | None = None
    temp_fd: int | None = None
    parent_fd: int | None = None
    verify_fd: int | None = None
    linked_identity: tuple[int, int] | None = None

    try:
        temp_dir = Path(tempfile.mkdtemp(prefix=temp_prefix, dir=target.parent))
        temp_file = temp_dir / "report.json"
        temp_rel = f"{temp_dir.name}/{temp_file.name}"

        try:
            temp_fd = os.open(temp_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL | o_binary, 0o666)
        except FileExistsError as error:
            raise ValueError(exists_msg) from error
        _write_all_and_fsync(temp_fd, data)
        temp_stat = os.fstat(temp_fd)
        staged_identity = (temp_stat.st_dev, temp_stat.st_ino)
        os.close(temp_fd)
        temp_fd = None

        try:
            parent_fd = os.open(target.parent, os.O_RDONLY | o_directory)
            try:
                os.link(temp_rel, target.name, src_dir_fd=parent_fd, dst_dir_fd=parent_fd)
            except TypeError:
                os.link(temp_file, target)
        except NotImplementedError:
            return False
        except FileExistsError as error:
            raise ValueError(exists_msg) from error
        except OSError as error:
            if error.errno in _NON_HARDLINK_ERRNOS:
                return False
            raise

        linked_identity = staged_identity
        try:
            os.fsync(parent_fd)
            if revalidate:
                verify_fd = os.open(
                    target.name,
                    os.O_RDONLY | o_nofollow | o_binary,
                    dir_fd=parent_fd,
                )
                _verify_fd_passes(verify_fd, target, linked_identity, data, parent_fd=parent_fd)
        except BaseException:
            _close_guarded(verify_fd)
            verify_fd = None
            _unlink_if_same_identity(target, linked_identity, parent_fd=parent_fd)
            raise
        return True
    finally:
        _close_guarded(verify_fd)
        _close_guarded(temp_fd)
        if temp_file is not None:
            try:
                if parent_fd is not None and temp_rel is not None:
                    os.unlink(temp_rel, dir_fd=parent_fd)
                else:
                    temp_file.unlink(missing_ok=True)
            except (OSError, NotImplementedError):
                try:
                    temp_file.unlink(missing_ok=True)
                except OSError:
                    pass
        if temp_dir is not None:
            try:
                if parent_fd is not None:
                    os.rmdir(temp_dir.name, dir_fd=parent_fd)
                else:
                    temp_dir.rmdir()
            except (OSError, NotImplementedError):
                try:
                    temp_dir.rmdir()
                except OSError:
                    pass
        _close_guarded(parent_fd)


def write_exclusive_atomic(
    path: str | Path,
    data: bytes,
    *,
    label: str = "artifact",
    revalidate: bool = False,
    temp_prefix: str | None = None,
    exists_message: str | None = None,
) -> None:
    """Atomically and exclusively publish *data* to *path* without overwriting or bypassing umask."""
    target = Path(path)
    exists_msg = (
        exists_message
        if exists_message is not None
        else f"Output path already exists; {label} are append-only: {target}"
    )
    if target.exists() or target.is_symlink():
        raise ValueError(exists_msg)
    target.parent.mkdir(parents=True, exist_ok=True)

    prefix = temp_prefix if temp_prefix is not None else f".{target.name}.tmp-"
    if _supports_dir_fd_hardlink():
        published = _publish_dir_fd_hardlink(
            target,
            data,
            exists_msg=exists_msg,
            revalidate=revalidate,
            temp_prefix=prefix,
        )
        if published:
            return
    _publish_direct_excl(target, data, exists_msg=exists_msg, revalidate=revalidate)


def write_stdout_bytes(encoded: bytes) -> None:
    """Write UTF-8 *encoded* bytes to stdout binary buffer, falling back cleanly for StringIO."""
    buffer = getattr(sys.stdout, "buffer", None)
    if buffer is not None:
        view = memoryview(encoded)
        written = 0
        total = len(encoded)
        while written < total:
            step = buffer.write(view[written:])
            if step is None:
                # Some custom buffer mocks return None after writing the full payload.
                written = total
                break
            if step <= 0:
                raise OSError("stdout buffer write returned 0 bytes")
            written += step
        buffer.flush()
        return
    sys.stdout.write(encoded.decode("utf-8"))
    sys.stdout.flush()
