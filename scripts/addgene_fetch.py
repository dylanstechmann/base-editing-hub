"""Download Addgene plasmid GenBank files through a scripted, credential-based session.

Logs in once (Django CSRF + session cookie, stdlib only), then fetches each
sequence page and downloads its GenBank link. Output is one <id>.gbk per ID.

Credentials come from --username/--password or ADDGENE_USERNAME/ADDGENE_PASSWORD.
The password is never printed.

Usage:
  python3 scripts/addgene_fetch.py --id 132777,174038 --out /tmp/addgene-fetch
"""

from __future__ import annotations

import argparse
import http.client
import http.cookiejar
import os
import re
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

LOGIN_URL = "https://www.addgene.org/users/login/"
SEQUENCE_URL = "https://www.addgene.org/{addgene_id}/sequences/"
MAX_BYTES = 2 * 1024 * 1024
MAX_HTML_BYTES = 4 * 1024 * 1024
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
CSRF_RE = re.compile(r'name="csrfmiddlewaretoken"\s+value="([^"]+)"')
GENBANK_RE = re.compile(r'href="(https://sequences\.addgene\.org/[^"]+\.gbk)"')
WALL_RE = re.compile(r'href="/users/login/\?next=/[0-9]+/sequences/"')


class FetchError(RuntimeError):
    """Fail-closed error with a user-facing message."""


class HttpsOnlyRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urllib.parse.urlparse(newurl).scheme != "https":
            raise FetchError(f"redirect left https: {newurl}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def build_opener(jar: http.cookiejar.CookieJar) -> urllib.request.OpenerDirector:
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar), HttpsOnlyRedirect())
    opener.addheaders = [
        ("User-Agent", USER_AGENT),
        ("Accept", "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"),
        ("Accept-Language", "en-US,en;q=0.9"),
    ]
    return opener


def _read_html(response: http.client.HTTPResponse, url: str) -> str:
    try:
        body = response.read(MAX_HTML_BYTES + 1)
    except http.client.HTTPException as exc:
        raise FetchError(f"GET {url} failed while reading: {exc}") from exc
    if len(body) > MAX_HTML_BYTES:
        raise FetchError(f"GET {url} exceeded {MAX_HTML_BYTES} bytes of HTML")
    return body.decode("utf-8", "replace")


def read_text(opener: urllib.request.OpenerDirector, url: str) -> tuple[str, str]:
    try:
        with opener.open(url, timeout=30) as response:
            final_url = response.geturl()
            if urllib.parse.urlparse(final_url).scheme != "https":
                raise FetchError(f"GET {url} ended on non-https URL: {final_url}")
            return _read_html(response, url), final_url
    except urllib.error.HTTPError as exc:
        raise FetchError(f"GET {url} failed: HTTP {exc.code}") from exc
    except urllib.error.URLError as exc:
        raise FetchError(f"GET {url} failed: {exc.reason}") from exc
    except http.client.HTTPException as exc:
        raise FetchError(f"GET {url} failed: {exc}") from exc


def login(opener: urllib.request.OpenerDirector, jar: http.cookiejar.CookieJar, username: str, password: str) -> None:
    page, _ = read_text(opener, LOGIN_URL)
    match = CSRF_RE.search(page)
    if not match:
        raise FetchError("login page had no csrfmiddlewaretoken (layout changed or bot wall)")
    if not any(cookie.name == "csrftoken" for cookie in jar):
        raise FetchError("login page set no csrftoken cookie")

    payload = urllib.parse.urlencode(
        {
            "csrfmiddlewaretoken": match.group(1),
            "username": username,
            "password": password,
            "next": "",
            "cart_next": "",
        }
    ).encode()
    request = urllib.request.Request(LOGIN_URL, data=payload, method="POST")
    request.add_header("Referer", LOGIN_URL)
    request.add_header("Origin", "https://www.addgene.org")
    request.add_header("Content-Type", "application/x-www-form-urlencoded")
    try:
        response = opener.open(request, timeout=30)
    except urllib.error.HTTPError as exc:
        raise FetchError(f"login POST failed: HTTP {exc.code}") from exc
    except urllib.error.URLError as exc:
        raise FetchError(f"login POST failed: {exc.reason}") from exc
    except http.client.HTTPException as exc:
        raise FetchError(f"login POST failed: {exc}") from exc

    final_path = urllib.parse.urlparse(response.geturl()).path
    body = _read_html(response, LOGIN_URL)
    if "/users/login" in final_path:
        if re.search(r"invalid|incorrect|did not match", body, re.IGNORECASE):
            raise FetchError("login rejected (check ADDGENE_USERNAME/ADDGENE_PASSWORD)")
        raise FetchError("login POST returned the login page (bad credentials or extra challenge)")
    if "logout" not in body.lower():
        raise FetchError("login POST landed away from the login page but showed no logout link")


def validate_gbk(data: bytes, addgene_id: str) -> None:
    if not data.startswith(b"LOCUS"):
        raise FetchError(f"{addgene_id}: downloaded bytes do not start with a LOCUS line")
    if b"ORIGIN" not in data:
        raise FetchError(f"{addgene_id}: downloaded bytes have no ORIGIN block")
    if b"//" not in data[-10:]:
        raise FetchError(f"{addgene_id}: downloaded GenBank is truncated (no // record terminator)")


def download_gbk(opener: urllib.request.OpenerDirector, addgene_id: str, out_dir: Path) -> Path:
    page_url = SEQUENCE_URL.format(addgene_id=addgene_id)
    page, _ = read_text(opener, page_url)
    if WALL_RE.search(page):
        raise FetchError(f"{addgene_id}: sequence page is behind the login wall")
    match = GENBANK_RE.search(page)
    if not match:
        raise FetchError(f"{addgene_id}: no GenBank download link on {page_url}")
    link = match.group(1)
    if urllib.parse.urlparse(link).scheme != "https":
        raise FetchError(f"{addgene_id}: GenBank link is not https: {link}")

    try:
        with opener.open(link, timeout=60) as response:
            final_url = response.geturl()
            if urllib.parse.urlparse(final_url).scheme != "https":
                raise FetchError(f"{addgene_id}: download redirected off https: {final_url}")

            declared = response.headers.get("Content-Length")
            chunks: list[bytes] = []
            total = 0
            while True:
                try:
                    chunk = response.read(64 * 1024)
                except http.client.HTTPException as exc:
                    raise FetchError(f"{addgene_id}: download failed while reading: {exc}") from exc
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_BYTES:
                    raise FetchError(f"{addgene_id}: download exceeded {MAX_BYTES} bytes")
                chunks.append(chunk)
            data = b"".join(chunks)
    except urllib.error.HTTPError as exc:
        raise FetchError(f"{addgene_id}: download failed: HTTP {exc.code} (expired link or lost session)") from exc
    except urllib.error.URLError as exc:
        raise FetchError(f"{addgene_id}: download failed: {exc.reason}") from exc
    except http.client.HTTPException as exc:
        raise FetchError(f"{addgene_id}: download failed: {exc}") from exc
    if declared is not None:
        try:
            declared_total = int(declared)
        except ValueError:
            declared_total = None
        if declared_total is not None and total != declared_total:
            raise FetchError(f"{addgene_id}: truncated download ({total} of {declared_total} bytes)")
    validate_gbk(data, addgene_id)

    target = out_dir / f"{addgene_id}.gbk"
    fd, partial_name = tempfile.mkstemp(dir=out_dir, prefix=f".{addgene_id}.", suffix=".part")
    partial = Path(partial_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.replace(partial, target)
    except OSError:
        partial.unlink(missing_ok=True)
        raise
    return target


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Download Addgene GenBank sequences with a logged-in session.")
    parser.add_argument("--id", required=True, help="comma-separated Addgene plasmid IDs")
    parser.add_argument("--out", required=True, type=Path, help="output directory")
    parser.add_argument("--username", default=os.environ.get("ADDGENE_USERNAME"), help="defaults to ADDGENE_USERNAME")
    parser.add_argument("--password", default=os.environ.get("ADDGENE_PASSWORD"), help="defaults to ADDGENE_PASSWORD")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv if argv is not None else sys.argv[1:])
    if not args.username or not args.password:
        print("error: username/password via --username/--password or ADDGENE_USERNAME/ADDGENE_PASSWORD", file=sys.stderr)
        return 2
    ids = [part.strip() for part in args.id.split(",") if part.strip()]
    if not ids:
        print("error: --id listed no IDs", file=sys.stderr)
        return 2
    if any(not addgene_id.isdigit() for addgene_id in ids):
        print("error: --id values must be numeric Addgene IDs", file=sys.stderr)
        return 2

    args.out.mkdir(parents=True, exist_ok=True)
    jar = http.cookiejar.CookieJar()
    opener = build_opener(jar)
    print(f"logging in as {args.username}")
    try:
        login(opener, jar, args.username, args.password)
        for addgene_id in ids:
            path = download_gbk(opener, addgene_id, args.out)
            print(f"{addgene_id}: wrote {path} ({path.stat().st_size} bytes)")
    except FetchError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
