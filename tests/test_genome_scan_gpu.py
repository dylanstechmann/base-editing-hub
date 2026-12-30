import gzip
import importlib.util
import io
import json
import random
import sys
import tempfile
import types
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from baseevidence.offtarget_scanner import scan_indexed_reference, scan_offtargets
from baseevidence.site_analysis import _matches_iupac, load_loci, reverse_complement

REPO_ROOT = Path(__file__).resolve().parents[1]
GPU_SCRIPT = REPO_ROOT / "scripts" / "genome_scan_gpu.py"
SPEC = importlib.util.spec_from_file_location("genome_scan_gpu", GPU_SCRIPT)
assert SPEC and SPEC.loader
gpu_mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gpu_mod)

WAVE_SCRIPT = REPO_ROOT / "scripts" / "gpu_genome_scan_wave.py"
WAVE_SPEC = importlib.util.spec_from_file_location("gpu_genome_scan_wave", WAVE_SCRIPT)
assert WAVE_SPEC and WAVE_SPEC.loader
wave_mod = importlib.util.module_from_spec(WAVE_SPEC)
WAVE_SPEC.loader.exec_module(wave_mod)

GUIDE_A = "GCTCGATGCTGCTGCTGCTG"
GUIDE_B = "TGACTGAAGGGCATGTGTTC"


def _mutate(seq: str, positions: list[int]) -> str:
    bases = list(seq)
    for pos in positions:
        choices = [b for b in "ACGT" if b != bases[pos - 1]]
        bases[pos - 1] = choices[pos % 3]
    return "".join(bases)


def _implant(ref: str, offset: int, site: str, pam: str, *, pam_side: str = "3prime") -> str:
    core = (site + pam) if pam_side == "3prime" else (pam + site)
    payload = "TTT" + core + "AAA"
    return ref[:offset] + payload + ref[offset + len(payload) :]


def _make_fake_torch() -> types.ModuleType:
    """Minimal pure-stdlib tensor shim supporting GEMM, 4-quarter bulge prefilter, and exact DP."""

    def _is_list(x):
        return isinstance(x, list)

    def _shape(data):
        dims = []
        cur = data
        while isinstance(cur, list):
            dims.append(len(cur))
            if not cur:
                break
            cur = cur[0]
        return tuple(dims)

    def _flatten(data):
        if not isinstance(data, list):
            return [data]
        out = []
        for item in data:
            out.extend(_flatten(item))
        return out

    def _reshape(flat, dims):
        if len(dims) == 1:
            return flat[: dims[0]]
        stride = 1
        for d in dims[1:]:
            stride *= d
        return [_reshape(flat[i * stride : (i + 1) * stride], dims[1:]) for i in range(dims[0])]

    def _map_elem(a, b, fn):
        if isinstance(a, list) and isinstance(b, list):
            if len(a) == 1 and len(b) > 1:
                return [_map_elem(a[0], bi, fn) for bi in b]
            if len(b) == 1 and len(a) > 1:
                return [_map_elem(ai, b[0], fn) for ai in a]
            return [_map_elem(ai, bi, fn) for ai, bi in zip(a, b)]
        if isinstance(a, list):
            return [_map_elem(ai, b, fn) for ai in a]
        if isinstance(b, list):
            return [_map_elem(a, bi, fn) for bi in b]
        return fn(a, b)

    class _FakeTensor:
        def __init__(self, data):
            self._data = data

        def to(self, dtype=None, device=None):
            if dtype is int:
                return _FakeTensor(_map_elem(self._data, 0, lambda x, _: int(round(x))))
            if dtype is float:
                return _FakeTensor(_map_elem(self._data, 0, lambda x, _: float(x)))
            return self

        def long(self):
            return self.to(int)

        def numel(self):
            return len(_flatten(self._data))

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

        def reshape(self, *dims):
            return _FakeTensor(_reshape(_flatten(self._data), dims))

        def clamp(self, lo, hi):
            return _FakeTensor(_map_elem(self._data, 0, lambda x, _: max(lo, min(hi, x))))

        def cumsum(self, dim=1):
            assert dim == 1
            out = []
            for row in self._data:
                acc = 0
                r = []
                for v in row:
                    acc += v
                    r.append(acc)
                out.append(r)
            return _FakeTensor(out)

        def flip(self, dims):
            assert dims == [1]
            return _FakeTensor([list(reversed(row)) for row in self._data])

        def argmin(self, dim=1):
            assert dim == 1
            out = []
            for row in self._data:
                best_i = 0
                best_v = row[0]
                for i, v in enumerate(row):
                    if v < best_v:
                        best_v = v
                        best_i = i
                out.append(best_i)
            return _FakeTensor(out)

        def masked_fill(self, mask, value):
            m = mask._data if isinstance(mask, _FakeTensor) else mask
            return _FakeTensor(_map_elem(self._data, m, lambda x, flag: value if flag else x))

        def cpu(self):
            return self

        def tolist(self):
            return self._data

        def __getitem__(self, item):
            if isinstance(item, tuple):
                r_idx, c_idx = item
                if isinstance(r_idx, _FakeTensor) and isinstance(c_idx, _FakeTensor):
                    return _FakeTensor([self._data[r][c] for r, c in zip(r_idx._data, c_idx._data)])
                if isinstance(r_idx, slice) and isinstance(c_idx, int):
                    return _FakeTensor([row[c_idx] for row in self._data[r_idx]])
                if isinstance(r_idx, slice) and isinstance(c_idx, slice):
                    return _FakeTensor([row[c_idx] for row in self._data[r_idx]])
                raise NotImplementedError(item)
            if isinstance(item, _FakeTensor):
                idx = item._data
                if idx and isinstance(idx[0], list):
                    return _FakeTensor([[self._data[i] for i in row] for row in idx])
                return _FakeTensor([self._data[i] for i in idx])
            return _FakeTensor(self._data[item])

        def __setitem__(self, key, val):
            self._data[key] = val

        def _rhs(self, other):
            return other._data if isinstance(other, _FakeTensor) else other

        def __add__(self, other):
            return _FakeTensor(_map_elem(self._data, self._rhs(other), lambda a, b: a + b))

        def __sub__(self, other):
            return _FakeTensor(_map_elem(self._data, self._rhs(other), lambda a, b: a - b))

        def __rsub__(self, other):
            return _FakeTensor(_map_elem(other, self._data, lambda a, b: a - b))

        def __mul__(self, other):
            return _FakeTensor(_map_elem(self._data, self._rhs(other), lambda a, b: a * b))

        def __and__(self, other):
            return _FakeTensor(_map_elem(self._data, self._rhs(other), lambda a, b: a & b))

        def __or__(self, other):
            return _FakeTensor(_map_elem(self._data, self._rhs(other), lambda a, b: a | b))

        def __iand__(self, other):
            self._data = _map_elem(self._data, self._rhs(other), lambda a, b: bool(a) and bool(b))
            return self

        def __eq__(self, other):
            return _FakeTensor(_map_elem(self._data, self._rhs(other), lambda a, b: a == b))

        def __ne__(self, other):
            return _FakeTensor(_map_elem(self._data, self._rhs(other), lambda a, b: a != b))

        def __lt__(self, other):
            return _FakeTensor(_map_elem(self._data, self._rhs(other), lambda a, b: a < b))

        def __le__(self, other):
            return _FakeTensor(_map_elem(self._data, self._rhs(other), lambda a, b: a <= b))

        def __gt__(self, other):
            return _FakeTensor(_map_elem(self._data, self._rhs(other), lambda a, b: a > b))

    def _fake_nonzero(t, as_tuple=False):
        data = t._data
        if not data:
            return _FakeTensor([])
        if isinstance(data[0], list):
            return _FakeTensor([[i, j] for i, row in enumerate(data) for j, v in enumerate(row) if v])
        return _FakeTensor([[i] for i, v in enumerate(data) if v])

    def _fake_matmul(a, b):
        ad, bd = a._data, b._data
        if not ad:
            return _FakeTensor([])
        k_len = len(bd)
        n_cols = len(bd[0])
        out = []
        for row in ad:
            out_row = [0.0] * n_cols
            for k in range(k_len):
                rv = row[k]
                if rv:
                    bk = bd[k]
                    for j in range(n_cols):
                        out_row[j] += rv * bk[j]
            out.append(out_row)
        return _FakeTensor(out)

    def _fake_minimum(a, b):
        return _FakeTensor(_map_elem(a._data, b._data, lambda x, y: x if x <= y else y))

    def _fake_full(shape, fill_value, dtype=None, device=None):
        assert len(shape) == 1
        return _FakeTensor([fill_value] * shape[0])

    fake_torch = types.ModuleType("torch")
    fake_torch.uint8 = int
    fake_torch.int16 = int
    fake_torch.int32 = int
    fake_torch.int64 = int
    fake_torch.float16 = float
    fake_torch.float32 = float
    fake_torch.bool = bool
    fake_torch.zeros = lambda n, dtype=None, device=None: _FakeTensor([0] * n)
    fake_torch.ones = lambda n, dtype=None, device=None: _FakeTensor([True] * n)
    fake_torch.full = _fake_full
    fake_torch.arange = lambda a, b=None, dtype=None, device=None: _FakeTensor(
        list(range(a)) if b is None else list(range(a, b))
    )
    fake_torch.tensor = lambda data, dtype=None, device=None: _FakeTensor(data)
    fake_torch.frombuffer = lambda buf, dtype=None: _FakeTensor(list(buf))
    fake_torch.nonzero = _fake_nonzero
    fake_torch.matmul = _fake_matmul
    fake_torch.minimum = _fake_minimum
    fake_torch.cuda = types.SimpleNamespace(is_available=lambda: False)
    return fake_torch


def _brute_force_bulge_oracle(
    seq: str,
    guide: str,
    *,
    record_name: str,
    pam: str,
    pam_side: str,
    max_mismatches: int,
    seed_length: int,
    score_model: str = "both",
) -> list[dict]:
    """Independent exhaustive O(N * L^2) brute-force oracle for ungapped + 1 bp DNA/RNA bulges."""
    p_len = len(guide)
    pam_len = len(pam)
    ref_len = len(seq)
    rc_seq = gpu_mod._reverse_complement_iupac(seq)
    seed_start = p_len - seed_length + 1
    hits = []

    for strand, scan_seq in (("+", seq), ("-", rc_seq)):
        is_plus = strand == "+"
        for pam_s in range(0, ref_len - pam_len + 1):
            pam_e = pam_s + pam_len
            pam_seq = scan_seq[pam_s:pam_e]
            if not _matches_iupac(pam_seq, pam):
                continue

            # Ungapped
            if pam_side == "3prime":
                u_s, u_e = pam_s - p_len, pam_s
                has_u = u_s >= 0
                d_s, d_e = pam_s - (p_len + 1), pam_s
                has_d = d_s >= 0
                r_s, r_e = pam_s - (p_len - 1), pam_s
                has_r = r_s >= 0
            else:
                u_s, u_e = pam_e, pam_e + p_len
                has_u = u_e <= ref_len
                d_s, d_e = pam_e, pam_e + p_len + 1
                has_d = d_e <= ref_len
                r_s, r_e = pam_e, pam_e + p_len - 1
                has_r = r_e <= ref_len

            mm0 = p_len + 1
            if has_u:
                u_seq = scan_seq[u_s:u_e]
                mm0 = sum(1 for a, b in zip(guide, u_seq) if a != b)
                if mm0 <= max_mismatches:
                    fwd_span, pam_span = gpu_mod._forward_spans(u_s, u_e, pam_s, pam_e, ref_len=ref_len, is_plus=is_plus)
                    if pam_side == "3prime":
                        h = gpu_mod.score_site(
                            guide, u_seq, pam_sequence=pam_seq, reference=record_name, strand=strand,
                            forward_span=fwd_span, pam_forward_span=pam_span,
                            seed_start_1based=seed_start, max_mismatches=max_mismatches,
                            score_model=score_model, pam_pattern=pam,
                        )
                    else:
                        h = gpu_mod._score_5prime_ungapped_site(
                            guide, u_seq, pam_sequence=pam_seq, reference=record_name, strand=strand,
                            forward_span=fwd_span, pam_forward_span=pam_span,
                            seed_length=seed_length, max_mismatches=max_mismatches, score_model=score_model,
                        )
                    if h is not None:
                        hits.append(h)

            # Exhaustive 1 bp DNA bulge over every d in 1..L-1
            if has_d:
                d_seq = scan_seq[d_s:d_e]
                best = None
                for d in range(1, p_len):
                    mm = 0
                    sm = 0
                    for i in range(p_len):
                        ch = d_seq[i] if i < d else d_seq[i + 1]
                        if guide[i] != ch:
                            mm += 1
                            if gpu_mod._is_seed_pos(i + 1, p_len, seed_length, pam_side):
                                sm += 1
                    if mm <= max_mismatches:
                        key = (mm, sm, d if pam_side == "3prime" else -d)
                        if best is None or key < best[0]:
                            best = (key, mm, d)
                if best is not None and (mm0 > max_mismatches or best[1] < mm0):
                    fwd_span, pam_span = gpu_mod._forward_spans(d_s, d_e, pam_s, pam_e, ref_len=ref_len, is_plus=is_plus)
                    hits.append(
                        gpu_mod._build_bulge_hit(
                            guide, d_seq, bulge_type="dna", bulge_idx=best[2],
                            pam_sequence=pam_seq, pam_side=pam_side, reference=record_name, strand=strand,
                            forward_span=fwd_span, pam_forward_span=pam_span,
                            seed_length=seed_length, score_model=score_model,
                        )
                    )

            # Exhaustive 1 bp RNA bulge over every r in 1..L-2
            if has_r:
                r_seq = scan_seq[r_s:r_e]
                best = None
                for r in range(1, p_len - 1):
                    mm = 0
                    sm = 0
                    for i in range(p_len):
                        if i == r:
                            continue
                        ch = r_seq[i] if i < r else r_seq[i - 1]
                        if guide[i] != ch:
                            mm += 1
                            if gpu_mod._is_seed_pos(i + 1, p_len, seed_length, pam_side):
                                sm += 1
                    if mm <= max_mismatches:
                        key = (mm, sm, r if pam_side == "3prime" else -r)
                        if best is None or key < best[0]:
                            best = (key, mm, r)
                if best is not None and (mm0 > max_mismatches or best[1] < mm0):
                    fwd_span, pam_span = gpu_mod._forward_spans(r_s, r_e, pam_s, pam_e, ref_len=ref_len, is_plus=is_plus)
                    hits.append(
                        gpu_mod._build_bulge_hit(
                            guide, r_seq, bulge_type="rna", bulge_idx=best[2],
                            pam_sequence=pam_seq, pam_side=pam_side, reference=record_name, strand=strand,
                            forward_span=fwd_span, pam_forward_span=pam_span,
                            seed_length=seed_length, score_model=score_model,
                        )
                    )

    hits.sort(key=gpu_mod._extended_hit_sort_key)
    return hits


class BitParallelScannerParityChecks(unittest.TestCase):
    def test_exact_field_for_field_parity_across_pams_strands_and_multi_guide(self):
        rng = random.Random(20261213)
        seq1 = "".join(rng.choices("ACGT", k=40_000))
        seq1 = _implant(seq1, 500, GUIDE_A, "TGG")
        seq1 = _implant(seq1, 2_000, _mutate(GUIDE_A, [1, 3, 5, 7]), "AGG")
        seq1 = _implant(seq1, 4_000, _mutate(GUIDE_A, [14, 19]), "AGT")
        seq1 = _implant(seq1, 6_000, GUIDE_B, "AAGAAT")
        seq1 = _implant(seq1, 8_000, reverse_complement(GUIDE_A + "CGG")[:20], reverse_complement(GUIDE_A + "CGG")[20:])
        seq1 = _implant(
            seq1,
            10_000,
            reverse_complement(_mutate(GUIDE_B, [2, 18]) + "GGG")[:20],
            reverse_complement(_mutate(GUIDE_B, [2, 18]) + "GGG")[20:],
        )

        seq2 = "".join(rng.choices("ACGT", k=25_000))
        seq2 = _implant(seq2, 1_500, GUIDE_B, "TGG")
        seq2 = _implant(seq2, 3_500, GUIDE_A, "AAT")
        records = {"chr_a": seq1, "chr_b": seq2}

        with tempfile.TemporaryDirectory() as tmp:
            fasta = Path(tmp) / "ref.fa.gz"
            text = "".join(f">{name}\n{seq}\n" for name, seq in records.items())
            fasta.write_bytes(gzip.compress(text.encode("utf-8")))

            for pam in ("NGG", "NGN", "NRN", "NYN", "NNGRRT"):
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
        """Exercise _scan_strand_torch GEMM ungapped path end-to-end with pure-stdlib FakeTensor."""
        fake_torch = _make_fake_torch()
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
                        chunk_bp=500,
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

    def test_5prime_cas12a_tttv_coordinates_seed_and_honest_null_scoring(self):
        """Verify 5'-PAM Cas12a (TTTV) on both strands across CPU, FakeTensor torch, and oracle."""
        fake_torch = _make_fake_torch()
        rng = random.Random(20261229)
        seq = "".join(rng.choices("ACGT", k=1600))
        # Plus strand exact match + 5'-seed mismatch (pos 2) + 3'-distal mismatch (pos 18, 19)
        seq = _implant(seq, 100, GUIDE_A, "TTTA", pam_side="5prime")
        seq = _implant(seq, 350, _mutate(GUIDE_A, [2]), "TTTC", pam_side="5prime")
        seq = _implant(seq, 600, _mutate(GUIDE_A, [18, 19]), "TTTG", pam_side="5prime")
        # Minus strand: reverse_complement("TTTA" + GUIDE_B)
        rc_implant = reverse_complement("TTTA" + GUIDE_B)
        seq = seq[:950] + rc_implant + seq[950 + len(rc_implant) :]
        # Non-matching TTTT must be ignored
        seq = _implant(seq, 1200, GUIDE_A, "TTTT", pam_side="5prime")

        with tempfile.TemporaryDirectory() as tmp:
            fasta = Path(tmp) / "cas12a.fa"
            fasta.write_text(f">chr_c12\n{seq}\n", encoding="utf-8")
            cpu_rep = gpu_mod.scan_fasta_bitparallel(
                fasta, [GUIDE_A, GUIDE_B], pam="TTTV", pam_side="5prime", max_mismatches=4, seed_length=8, backend="cpu"
            )
            with mock.patch.dict(sys.modules, {"torch": fake_torch}):
                torch_rep = gpu_mod.scan_fasta_bitparallel(
                    fasta,
                    [GUIDE_A, GUIDE_B],
                    pam="TTTV",
                    pam_side="5prime",
                    max_mismatches=4,
                    seed_length=8,
                    backend="torch",
                    chunk_bp=300,
                )

        self.assertEqual(cpu_rep["results"], torch_rep["results"])
        for idx, guide in enumerate((GUIDE_A, GUIDE_B)):
            oracle = _brute_force_bulge_oracle(
                seq, guide, record_name="chr_c12", pam="TTTV", pam_side="5prime", max_mismatches=4, seed_length=8
            )
            oracle_ungapped = [h for h in oracle if h.get("bulge_size", 0) == 0]
            self.assertEqual(cpu_rep["results"][idx]["hits"], oracle_ungapped)
            self.assertIsNone(cpu_rep["results"][idx]["summary"]["local_specificity_score"])
            self.assertIsNone(cpu_rep["results"][idx]["summary"]["cfd_specificity_score"])
            self.assertEqual(cpu_rep["results"][idx]["cfd_pam_model"], "spcas9_wt_ngg_inapplicable_5prime_pam")
            for h in cpu_rep["results"][idx]["hits"]:
                self.assertIsNone(h["mit_score"])
                self.assertIsNone(h["cfd_score"])
                self.assertEqual(h["pam_side"], "5prime")
        # Confirm 5'-seed semantics on the two mutated GUIDE_A hits
        ga_hits = cpu_rep["results"][0]["hits"]
        pos2_hit = [h for h in ga_hits if h["mismatch_positions"] == [2]][0]
        self.assertEqual(pos2_hit["seed_mismatches"], 1)
        self.assertEqual(pos2_hit["distal_mismatches"], 0)
        distal_hit = [h for h in ga_hits if h["mismatch_positions"] == [18, 19]][0]
        self.assertEqual(distal_hit["seed_mismatches"], 0)
        self.assertEqual(distal_hit["distal_mismatches"], 2)
        self.assertEqual(distal_hit["risk_tier"], "high_risk_seed_match")

    def test_1bp_dna_and_rna_bulge_lossless_prefilter_parity_3prime_and_5prime(self):
        """Fuzz 1 bp DNA/RNA bulges across positions, N bases, strands, edges, spacer lengths, and chunk boundaries."""
        fake_torch = _make_fake_torch()
        rng = random.Random(77777)

        for pam, pam_side, guides in (
            ("NGG", "3prime", [GUIDE_A, GUIDE_B]),
            ("TTTV", "5prime", [GUIDE_A, GUIDE_B]),
            ("NNGRRT", "3prime", [GUIDE_A + "C", GUIDE_B + "A"]),  # 21-nt SaCas9
            ("NGN", "3prime", [GUIDE_A[:18], GUIDE_B[:18]]),  # 18-nt edge length
        ):
            g0, g1 = guides
            L = len(g0)
            base_pam = "AGG" if pam == "NGG" else ("TTTA" if pam == "TTTV" else ("AAGAAT" if pam == "NNGRRT" else "AGT"))
            # Put an RNA-bulge-only site right at the chromosome edge (index 0 for 3prime!)
            edge_rna = g0[:4] + g0[5:]  # length L - 1 (skip guide base index 4)
            body = "".join(rng.choices("ACGT", k=1400))
            if pam_side == "3prime":
                seq = edge_rna + base_pam + body
            else:
                seq = body + base_pam + edge_rna

            # Implant exact ungapped (must NOT emit redundant bulge), DNA bulges at d=1, d=5, d=10, d=L-1,
            # RNA bulges at r=1, r=7, r=L-2, bulges with 3-4 mismatches + N base, and minus-strand bulges!
            implants = [
                (80, g0, base_pam),  # exact ungapped
                (160, g0[:1] + "A" + g0[1:], base_pam),  # DNA bulge d=1
                (240, _mutate(g0, [2, 8, 14, 17])[:5] + "C" + _mutate(g0, [2, 8, 14, 17])[5:], base_pam),  # 4mm + DNA d=5
                (315, g0[:10] + "N" + g0[10:], base_pam),  # DNA bulge d=10 crossing chunk_bp=320 with N!
                (420, _mutate(g1, [3, 9])[: L - 1] + "G" + _mutate(g1, [3, 9])[L - 1 :], base_pam),  # DNA bulge d=L-1
                (520, g0[:1] + g0[2:], base_pam),  # RNA bulge r=1
                (620, _mutate(g0, [1, 4, 12, 16])[:7] + _mutate(g0, [1, 4, 12, 16])[8:], base_pam),  # 4mm + RNA r=7
                (720, g1[: L - 2] + g1[L - 1 :], base_pam),  # RNA bulge r=L-2
                (820, g0[:6] + "N" + g0[7:12] + "T" + g0[12:], base_pam),  # N mismatch + DNA bulge
            ]
            for off, site_w, pseq in implants:
                seq = _implant(seq, off, site_w, pseq, pam_side=pam_side)
            # Minus-strand DNA bulge + RNA bulge
            rc_dna = reverse_complement((g1[:6] + "T" + g1[6:] + base_pam) if pam_side == "3prime" else (base_pam + g1[:6] + "T" + g1[6:]))
            rc_rna = reverse_complement((_mutate(g0, [2, 15])[:9] + _mutate(g0, [2, 15])[10:] + base_pam) if pam_side == "3prime" else (base_pam + _mutate(g0, [2, 15])[:9] + _mutate(g0, [2, 15])[10:]))
            seq = seq[:960] + rc_dna + seq[960 + len(rc_dna) :]
            seq = seq[:1080] + rc_rna + seq[1080 + len(rc_rna) :]

            with tempfile.TemporaryDirectory() as tmp:
                fasta = Path(tmp) / "bulge.fa"
                fasta.write_text(f">chr_b\n{seq}\n", encoding="utf-8")
                cpu_rep = gpu_mod.scan_fasta_bitparallel(
                    fasta, guides, pam=pam, pam_side=pam_side, max_mismatches=4, max_bulges=1, seed_length=8, backend="cpu"
                )
                with mock.patch.dict(sys.modules, {"torch": fake_torch}):
                    torch_rep = gpu_mod.scan_fasta_bitparallel(
                        fasta,
                        guides,
                        pam=pam,
                        pam_side=pam_side,
                        max_mismatches=4,
                        max_bulges=1,
                        seed_length=8,
                        backend="torch",
                        chunk_bp=320,
                    )

            self.assertEqual(cpu_rep["results"], torch_rep["results"], (pam, pam_side, L))
            for idx, g in enumerate(guides):
                oracle = _brute_force_bulge_oracle(
                    seq, g, record_name="chr_b", pam=pam, pam_side=pam_side, max_mismatches=4, seed_length=8
                )
                self.assertEqual(cpu_rep["results"][idx]["hits"], oracle, (pam, pam_side, L, idx))
                # Confirm we actually exercised all 3 hit classes!
                s = cpu_rep["results"][idx]["summary"]
                self.assertGreater(s["dna_bulge_hits"], 0, (pam, pam_side, L, idx))
                self.assertGreater(s["rna_bulge_hits"], 0, (pam, pam_side, L, idx))

    def test_streaming_bounded_hit_accumulator_keeps_exact_summaries(self):
        rng = random.Random(1234)
        seq = "".join(rng.choices("ACGT", k=4000))
        # Implant 15 distinct 3-4 mm sites + 4 bulged sites so max_stored_hits=3 truncates stored list
        for i in range(12):
            mpos = [1 + (i % 5), 6 + (i % 4), 11 + (i % 4), 16 + (i % 4)]
            seq = _implant(seq, 100 + i * 200, _mutate(GUIDE_A, mpos), "AGG")
        for i in range(4):
            dna_s = _mutate(GUIDE_A, [2, 7, 13])[: 4 + i] + "A" + _mutate(GUIDE_A, [2, 7, 13])[4 + i :]
            seq = _implant(seq, 2600 + i * 200, dna_s, "TGG")

        with tempfile.TemporaryDirectory() as tmp:
            fasta = Path(tmp) / "bound.fa"
            fasta.write_text(f">chr1\n{seq}\n", encoding="utf-8")
            unbounded = gpu_mod.scan_fasta_bitparallel(
                fasta, [GUIDE_A], pam="NGG", max_mismatches=4, max_bulges=1, max_stored_hits=0, backend="cpu"
            )["results"][0]
            bounded = gpu_mod.scan_fasta_bitparallel(
                fasta, [GUIDE_A], pam="NGG", max_mismatches=4, max_bulges=1, max_stored_hits=3, backend="cpu"
            )["results"][0]

        for metric in (
            "total_hits",
            "ungapped_hits",
            "exact_hits",
            "dna_bulge_hits",
            "rna_bulge_hits",
            "local_specificity_score",
            "cfd_specificity_score",
            "offtarget_hits_with_window_a",
            "offtarget_hits_with_window_c",
            "bulge_hits_with_window_a",
            "bulge_hits_with_window_c",
            "counts_by_risk_tier",
            "counts_by_mismatches_and_bulges",
        ):
            self.assertEqual(bounded["summary"][metric], unbounded["summary"][metric], metric)
        self.assertTrue(bounded["summary"]["stored_hits_truncated"])
        self.assertLess(len(bounded["hits"]), unbounded["summary"]["total_hits"])

    def test_wave_guide_panel_and_parity_comparator_and_spotcheck(self):
        loci = load_loci()
        self.assertEqual(len(loci), 26)
        panel = wave_mod.build_locus_guide_panel(loci)
        self.assertEqual(len(panel), 26 * 6)
        selected_by_pam = {}
        for row in panel:
            if row["status"] == "selected":
                selected_by_pam[row["pam_pattern"]] = selected_by_pam.get(row["pam_pattern"], 0) + 1
        self.assertEqual(selected_by_pam["NGG"], 26)
        self.assertEqual(selected_by_pam["NGN"], 26)
        self.assertEqual(selected_by_pam["NRN"], 26)
        self.assertEqual(selected_by_pam["NYN"], 26)
        self.assertEqual(selected_by_pam["NNGRRT"], 25)
        self.assertEqual(selected_by_pam["TTTV"], 19)

        # Verify compare_hg38_parity against real committed aggregate.json using a simulated exact GPU output
        base_agg_path = REPO_ROOT / "results" / "genome-wide-scan" / "all-chromosomes" / "aggregate.json"
        base_agg = json.loads(base_agg_path.read_text(encoding="utf-8"))
        # Re-score all 290 committed hits through current score_site (models Wave A risk_tier update)
        rescored_hits = []
        for h in base_agg["hits"]:
            rh = gpu_mod.score_site(
                base_agg["protospacer"],
                h["site_sequence"],
                pam_sequence=h["pam"],
                reference=h["reference"],
                strand=h["strand"],
                forward_span=h["forward_span"],
                pam_forward_span=h["pam_forward_span"],
                seed_start_1based=13,
                max_mismatches=4,
                score_model="both",
                pam_pattern="NGG",
            )
            assert rh is not None
            rescored_hits.append(rh)
        fake_gpu_rep = {
            "backend": "torch",
            "device": "cuda",
            "wall_seconds": 35.0,
            "pam_sites_scanned": base_agg["totals"]["indexed_sites"],
            "references_scanned": {
                c: int(base_agg["per_chromosome"][c]["reference_bases"]) for c in wave_mod.HUMAN_PRIMARY_CHROMOSOMES
            },
            "results": [{"hits": rescored_hits, "summary": gpu_mod._summarize(rescored_hits, "both")}],
        }
        parity = wave_mod.compare_hg38_parity(fake_gpu_rep, base_agg)
        self.assertTrue(parity["parity_ok"])
        self.assertEqual(parity["hits_gpu"], 290)
        self.assertEqual(parity["wave_a_risk_tier_reclassification_count"], 16)
        self.assertGreater(parity["timing"]["wall_speedup_vs_cpu_baseline"], 100.0)

        # Dropping 1 hit must fail parity closed
        broken_rep = json.loads(json.dumps(fake_gpu_rep))
        broken_rep["results"][0]["hits"].pop()
        self.assertFalse(wave_mod.compare_hg38_parity(broken_rep, base_agg)["parity_ok"])

        # End-to-end expanded sweep + offline spot-check on synthetic rice genome
        rice_loci = [loc for loc in loci if loc["species"] == "oryza_sativa"]
        rice_panel = wave_mod.build_locus_guide_panel(rice_loci)
        synth_chr1 = "A" * 500 + rice_loci[1]["starting_sequence"] + "T" * 500
        synth_chr2 = "G" * 500 + rice_loci[0]["starting_sequence"] + "C" * 500
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            exp, _ = wave_mod.run_assembly_expanded_sweep(
                assembly_name="SYNTH-RICE",
                record_iter=[("1", synth_chr1), ("2", synth_chr2), ("Un_extra", "ACGT" * 50)],
                panel_entries=rice_panel,
                out_prefix=tdir / "irgsp1-rice2-expanded",
                max_mismatches=4,
                max_bulges=1,
                backend="cpu",
                max_stored_hits=20,
                primary_chromosomes=wave_mod.RICE_PRIMARY_CHROMOSOMES,
            )
            self.assertEqual(exp["excluded_contig_count"], 1)
            self.assertEqual(len(exp["entries"]), 12)
            # Run offline spot-check using fake_gpu_rep + synthetic expanded file
            wave_mod.write_json(tdir / "hg38-parity-ngg.json", fake_gpu_rep)
            sc = wave_mod.verify_retrieved_hits_offline(
                hg38_parity_path=tdir / "hg38-parity-ngg.json",
                baseline_aggregate_path=base_agg_path,
                expanded_paths=[tdir / "irgsp1-rice2-expanded.json"],
            )
            self.assertTrue(sc["spotcheck_ok"], sc)
            self.assertGreater(sc["checked_3prime_ungapped"], 0)
            self.assertGreater(sc["checked_5prime_ungapped"], 0)


if __name__ == "__main__":
    unittest.main()
