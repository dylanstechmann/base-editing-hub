import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "addgene_fetch.py"
SEQUENCE_URL = "https://www.addgene.org/123/sequences/"
GBK_URL = "https://sequences.addgene.org/media/123.gbk"
PAGE = b'<html><a href="' + GBK_URL.encode() + b'">GenBank</a></html>'
GBK = b"LOCUS       TEST               100 bp\nORIGIN\n//\n"

_spec = importlib.util.spec_from_file_location("addgene_fetch_for_tests", SCRIPT)
addgene_fetch = importlib.util.module_from_spec(_spec)
sys.modules["addgene_fetch_for_tests"] = addgene_fetch
_spec.loader.exec_module(addgene_fetch)


class FakeResponse:
    def __init__(self, body: bytes, url: str, headers: dict | None = None) -> None:
        self._body = body
        self._offset = 0
        self._url = url
        self.headers = headers or {}
        self.closed = False

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *args) -> bool:
        self.closed = True
        return False

    def geturl(self) -> str:
        return self._url

    def read(self, size: int = -1) -> bytes:
        if size is None or size < 0:
            size = len(self._body) - self._offset
        chunk = self._body[self._offset:self._offset + size]
        self._offset += len(chunk)
        return chunk


class FakeOpener:
    def __init__(self, responses: list[FakeResponse]) -> None:
        self._responses = list(responses)

    def open(self, url: str, timeout: int | None = None) -> FakeResponse:
        return self._responses.pop(0)


def opener_for(data: bytes, headers: dict | None = None) -> FakeOpener:
    return FakeOpener([FakeResponse(PAGE, SEQUENCE_URL), FakeResponse(data, GBK_URL, headers)])


class ValidateGbkTests(unittest.TestCase):
    def test_valid_synthetic_genbank_accepted(self):
        addgene_fetch.validate_gbk(GBK, "123")

    def test_missing_terminator_rejected(self):
        with self.assertRaisesRegex(addgene_fetch.FetchError, "terminator"):
            addgene_fetch.validate_gbk(b"LOCUS       TEST\nORIGIN\nACGT\n", "123")

    def test_terminator_outside_final_ten_bytes_rejected(self):
        with self.assertRaisesRegex(addgene_fetch.FetchError, "terminator"):
            addgene_fetch.validate_gbk(b"LOCUS       TEST\nORIGIN\n//\n" + b"\n" * 12, "123")

    def test_no_origin_rejected(self):
        with self.assertRaisesRegex(addgene_fetch.FetchError, "ORIGIN"):
            addgene_fetch.validate_gbk(b"LOCUS       TEST\n//\n", "123")

    def test_missing_locus_rejected(self):
        with self.assertRaisesRegex(addgene_fetch.FetchError, "LOCUS"):
            addgene_fetch.validate_gbk(b"ORIGIN\n//\n", "123")


class DownloadTests(unittest.TestCase):
    def test_success_writes_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            target = addgene_fetch.download_gbk(opener_for(GBK, {"Content-Length": str(len(GBK))}), "123", out)
            self.assertEqual(target, out / "123.gbk")
            self.assertEqual(target.read_bytes(), GBK)
            self.assertEqual(list(out.iterdir()), [target])

    def test_declared_length_mismatch_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            opener = opener_for(GBK, {"Content-Length": str(len(GBK) + 25)})
            with self.assertRaisesRegex(addgene_fetch.FetchError, "truncated"):
                addgene_fetch.download_gbk(opener, "123", out)
            self.assertEqual(list(out.iterdir()), [])

    def test_partial_names_unique_and_cleaned_on_failure(self):
        created: list[Path] = []
        real_mkstemp = tempfile.mkstemp

        def tracking_mkstemp(*args, **kwargs):
            fd, name = real_mkstemp(*args, **kwargs)
            created.append(Path(name))
            return fd, name

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            with mock.patch.object(addgene_fetch.tempfile, "mkstemp", tracking_mkstemp), \
                    mock.patch.object(addgene_fetch.os, "replace", side_effect=OSError("boom")):
                for _ in range(2):
                    with self.assertRaises(OSError):
                        addgene_fetch.download_gbk(opener_for(GBK), "123", out)

            self.assertEqual(len(created), 2)
            self.assertNotEqual(created[0], created[1])
            for partial in created:
                self.assertTrue(partial.name.startswith(".123."))
                self.assertTrue(partial.name.endswith(".part"))
                self.assertFalse(partial.exists())
            self.assertEqual(list(out.iterdir()), [])

    def test_oversized_html_rejected(self):
        body = b"a" * (addgene_fetch.MAX_HTML_BYTES + 1)
        opener = FakeOpener([FakeResponse(body, SEQUENCE_URL)])
        with self.assertRaisesRegex(addgene_fetch.FetchError, "exceeded"):
            addgene_fetch.read_text(opener, SEQUENCE_URL)

    def test_responses_are_closed(self):
        responses = [FakeResponse(PAGE, SEQUENCE_URL), FakeResponse(PAGE, SEQUENCE_URL),
                     FakeResponse(GBK, GBK_URL)]
        opener = FakeOpener(responses)
        self.assertTrue(addgene_fetch.read_text(opener, SEQUENCE_URL)[0].startswith("<html>"))
        with tempfile.TemporaryDirectory() as tmp:
            addgene_fetch.download_gbk(opener, "123", Path(tmp))
        self.assertTrue(all(response.closed for response in responses))


if __name__ == "__main__":
    unittest.main()
