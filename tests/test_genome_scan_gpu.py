import gzip
import importlib.util
import io
import json
import random
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from baseevidence.offtarget_scanner import scan_indexed_reference, scan_offtargets
from baseevidence.site_analysis import reverse_complement

REPO_ROOT = Path(__file__).resolve().parents[1]
GPU_SCRIPT = REPO_ROOT / "scripts" / "genome_scan_gpu.py"
SPEC = importlib.util.spec_from_file_location("genome_scan_gpu", GPU_SCRIPT)
assert SPEC and SPEC.loader
gpu_mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gpu_mod)

GUIDE_A = "GCTCGATGCTGCTGCTGCTG"
GUIDE_B = "TGACTGAAGGGCATGTGTTC"


def _mutate(seq: str, positions: list[int]) -> str:
    bases = list(seq)
    for pos in positions:
        choices = [b for b in "ACGT" if b != bases[pos - 1]]
        bases[pos - 1] = choices[pos % 3]
    return "".join(bases)


def _implant(ref: str, offset: int, site: str, pam: str) -> str:
    payload = "TTT" + site + pam + "AAA"
    return ref[:offset] + payload + ref[offset + len(payload) :]


class BitParallelScannerParityChecks(unittest.TestCase):
    def test_exact_field_for_field_parity_across_pams_strands_and_multi_guide(self):
        rng = random.Random(20261213)
        seq1 = "".join(rng.choices("ACGT", k=40_000))
        seq1 = _implant(seq1, 500, GUIDE_A, "TGG")
        seq1 = _implant(seq1, 2_000, _mutate(GUIDE_A, [1, 3, 5, 7]), "AGG")
        seq1 = _implant(seq1, 4_000, _mutate(GUIDE_A, [14, 19]), "AGT")
        seq1 = _implant(seq1, 6_000, GUIDE_B, "AAGAAT")
        seq1 = _implant(seq1, 8_000, reverse_complement(GUIDE_A + "CGG")[:20], reverse_complement(GUIDE_A + "CGG")[20:])
        seq1 = _implant(seq1, 10_000, reverse_complement(_mutate(GUIDE_B, [2, 18]) + "GGG")[:20],
                        reverse_complement(_mutate(GUIDE_B, [2, 18]) + "GGG")[20:])

        seq2 = "".join(rng.choices("ACGT", k=25_000))
        seq2 = _implant(seq2, 1_500, GUIDE_B, "TGG")
        seq2 = _implant(seq2, 3_500, GUIDE_A, "AAT")
        records = {"chr_a": seq1, "chr_b": seq2}

        with tempfile.TemporaryDirectory() as tmp:
            fasta = Path(tmp) / "ref.fa.gz"
            text = "".join(f">{name}\n{seq}\n" for name, seq in records.items())
            fasta.write_bytes(gzip.compress(text.encode("utf-8")))

            for pam in ("NGG", "NGN", "NRN", "NNGRRT"):
                report = gpu_mod.scan_fasta_bitparallel(
                    fasta,
                    [GUIDE_A, GUIDE_B],
                    pam=pam,
                    max_mismatches=4,
                    seed_length=8,
                    score_model="both",
                    backend="cpu",
                )
                self.assertEqual(report["schema_id"], gpu_mod.SCHEMA_ID)
                self.assertEqual(report["guide_count"], 2)
                for idx, guide in enumerate((GUIDE_A, GUIDE_B)):
                    oracle = scan_offtargets(guide, references=records, pam=pam, max_mismatches=4, seed_length=8, score_model="both")
                    self.assertEqual(report["results"][idx]["hits"], oracle["hits"], (pam, guide))
                    self.assertEqual(report["results"][idx]["summary"], oracle["summary"], (pam, guide))
                    self.assertEqual(report["results"][idx]["cfd_pam_model"], oracle["cfd_pam_model"], (pam, guide))

    def test_ambiguous_n_bases_match_indexed_scanner_exactly(self):
        rng = random.Random(42)
        seq = "".join(rng.choices("ACGT", k=12_000))
        seq = _implant(seq, 2_000, GUIDE_A, "TGG")
        seq = _implant(seq, 5_000, GUIDE_A[:9] + "N" + GUIDE_A[10:], "AGG")
        seq = _implant(seq, 8_000, GUIDE_A, "NGG")  # N in PAM must NOT match NGG!
        with tempfile.TemporaryDirectory() as tmp:
            fasta = Path(tmp) / "ambig.fa"
            fasta.write_text(f">chr_ambig\n{seq}\n", encoding="utf-8")
            indexed = scan_indexed_reference(
                GUIDE_A,
                genome_fasta=fasta,
                index_cache=Path(tmp) / "idx.sqlite",
                pam="NGG",
                max_mismatches=4,
                score_model="both",
            )
            bitpar = gpu_mod.scan_fasta_bitparallel(
                fasta, [GUIDE_A], pam="NGG", max_mismatches=4, score_model="both", backend="cpu"
            )
            self.assertEqual(bitpar["results"][0]["hits"], indexed["hits"])
            self.assertEqual(bitpar["results"][0]["summary"], indexed["summary"])

    def test_cli_smoke(self):
        with tempfile.TemporaryDirectory() as tmp:
            fasta = Path(tmp) / "tiny.fa"
            fasta.write_text(f">chr1\nTTT{GUIDE_A}AGGAAA\n", encoding="utf-8")
            out_json = Path(tmp) / "out.json"
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = gpu_mod.main([
                    "--fasta", str(fasta),
                    "--protospacer", GUIDE_A,
                    "--backend", "cpu",
                    "--out", str(out_json),
                ])
            self.assertEqual(code, 0)
            parsed = json.loads(buf.getvalue())
            self.assertEqual(parsed["results"][0]["summary"]["total_hits"], 1)
            self.assertTrue(out_json.is_file())

    def test_empty_fasta_record_raises_index_format_error(self):
        from baseevidence.offtarget_index import IndexFormatError
        with tempfile.TemporaryDirectory() as tmp:
            fasta = Path(tmp) / "empty_rec.fa"
            fasta.write_text(">empty\n>chr1\nTTT" + GUIDE_A + "AGGAAA\n", encoding="utf-8")
            with self.assertRaises(IndexFormatError):
                gpu_mod.scan_fasta_bitparallel(fasta, [GUIDE_A], backend="cpu")

    def test_torch_backend_tensor_path_and_subbatching_parity(self):
        """Exercise _scan_strand_torch end-to-end with a pure-stdlib Torch tensor adapter."""
        import sys
        import types
        from unittest import mock

        class _FakeTensor:
            """Minimal pure-stdlib tensor shim supporting the exact ops used by _scan_strand_torch."""

            def __init__(self, data):
                self._data = data

            def to(self, device=None):
                return self

            def long(self):
                return self

            def numel(self):
                if isinstance(self._data, list):
                    return len(self._data)
                return 0

            def squeeze(self, dim):
                if dim == 1 and isinstance(self._data, list):
                    return _FakeTensor([row[0] for row in self._data])
                return self

            def unsqueeze(self, dim):
                if dim == 0:
                    return _FakeTensor([self._data])
                if dim == 1:
                    return _FakeTensor([[x] for x in self._data])
                raise NotImplementedError(dim)

            def cpu(self):
                return self

            def tolist(self):
                return self._data

            def sum(self, dim=None):
                if dim == 2:
                    return _FakeTensor([[sum(int(v) for v in g_row) for g_row in site_row] for site_row in self._data])
                raise NotImplementedError(dim)

            def __getitem__(self, item):
                if isinstance(item, _FakeTensor):
                    idx = item._data
                    if idx and isinstance(idx[0], list):
                        return _FakeTensor([[self._data[i] for i in row] for row in idx])
                    return _FakeTensor([self._data[i] for i in idx])
                return _FakeTensor(self._data[item])

            def __setitem__(self, key, val):
                self._data[key] = val

            def __and__(self, other):
                if isinstance(other, int):
                    return _FakeTensor([x & other for x in self._data])
                # (B, 1, p_len) & (1, G, p_len) -> (B, G, p_len)
                rhs = other._data[0]
                return _FakeTensor([
                    [[s_row[k] & g_row[k] for k in range(len(s_row))] for g_row in rhs]
                    for [s_row] in self._data
                ])

            def __iand__(self, other):
                rhs = other._data if isinstance(other, _FakeTensor) else other
                self._data = [bool(a) and bool(b) for a, b in zip(self._data, rhs)]
                return self

            def __add__(self, other):
                # (B, 1) + (1, p_len) -> (B, p_len)
                rhs = other._data[0]
                return _FakeTensor([[row[0] + off for off in rhs] for row in self._data])

            def __eq__(self, other):
                if isinstance(other, int):
                    return _FakeTensor([
                        [[v == other for v in g_row] for g_row in site_row]
                        for site_row in self._data
                    ])
                return NotImplemented

            def __ne__(self, other):
                if isinstance(other, int):
                    return _FakeTensor([v != other for v in self._data])
                return NotImplemented

            def __le__(self, other):
                return _FakeTensor([[v <= other for v in row] for row in self._data])

        def _fake_nonzero(t, as_tuple=False):
            data = t._data
            if not data:
                return _FakeTensor([])
            if isinstance(data[0], list):
                return _FakeTensor([
                    [i, j]
                    for i, row in enumerate(data)
                    for j, v in enumerate(row)
                    if v
                ])
            return _FakeTensor([[i] for i, v in enumerate(data) if v])

        fake_torch = types.ModuleType("torch")
        fake_torch.uint8 = int
        fake_torch.int64 = int
        fake_torch.bool = bool
        fake_torch.zeros = lambda n, dtype=None, device=None: _FakeTensor([0] * n)
        fake_torch.ones = lambda n, dtype=None, device=None: _FakeTensor([True] * n)
        fake_torch.arange = lambda n, dtype=None, device=None: _FakeTensor(list(range(n)))
        fake_torch.tensor = lambda data, dtype=None, device=None: _FakeTensor(data)
        fake_torch.frombuffer = lambda buf, dtype=None: _FakeTensor(list(buf))
        fake_torch.nonzero = _fake_nonzero
        fake_torch.cuda = types.SimpleNamespace(is_available=lambda: False)

        rng = random.Random(999)
        seq = "".join(rng.choices("ACGT", k=3000))
        seq = _implant(seq, 100, GUIDE_A, "TGG")
        seq = _implant(seq, 490, _mutate(GUIDE_A, [1, 4]), "AGG")  # crosses chunk boundary at chunk_bp=500!
        seq = _implant(seq, 900, GUIDE_A[:8] + "N" + GUIDE_A[9:], "CGG")
        seq = _implant(seq, 1300, reverse_complement(GUIDE_B + "GGG")[:20], reverse_complement(GUIDE_B + "GGG")[20:])
        seq = _implant(seq, 2100, GUIDE_B, "AAGAAT")

        with mock.patch.dict(sys.modules, {"torch": fake_torch}):
            for pam in ("NGG", "NRN", "NNGRRT"):
                hits_by_guide: list[list[dict]] = [[], []]
                rc_seq = gpu_mod._reverse_complement_iupac(seq)
                for strand, s in (("+", seq), ("-", rc_seq)):
                    gpu_mod._scan_strand_torch(
                        s,
                        record_name="chr_t",
                        strand=strand,
                        ref_len=len(seq),
                        guides=[GUIDE_A, GUIDE_B],
                        pam_clean=pam,
                        max_mismatches=4,
                        seed_start_1based=13,
                        score_model="both",
                        hits_by_guide=hits_by_guide,
                        device="cpu",
                        chunk_bp=500,  # forces multiple chunks + boundary overlaps
                    )
                for idx, guide in enumerate((GUIDE_A, GUIDE_B)):
                    hits_by_guide[idx].sort(key=gpu_mod._hit_sort_key)
                    with tempfile.TemporaryDirectory() as tmp:
                        fasta = Path(tmp) / "t.fa"
                        fasta.write_text(f">chr_t\n{seq}\n", encoding="utf-8")
                        cpu_ref = gpu_mod.scan_fasta_bitparallel(
                            fasta, [guide], pam=pam, max_mismatches=4, seed_length=8, score_model="both", backend="cpu"
                        )
                    self.assertEqual(hits_by_guide[idx], cpu_ref["results"][0]["hits"], (pam, guide))


if __name__ == "__main__":
    unittest.main()
