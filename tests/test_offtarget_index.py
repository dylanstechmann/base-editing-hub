import gzip
import os
import random
import sqlite3
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from baseevidence.offtarget_index import (
    IndexFormatError,
    build_index,
    chunk_layout,
    index_metadata,
    iter_candidate_rows,
    readonly_uri,
    verify_index_digest,
    verify_index_source,
)
from baseevidence.offtarget_scanner import scan_indexed_reference, scan_offtargets
from baseevidence.site_analysis import reverse_complement

SPACER = "GCTCGATGCTGCTGCTGCTG"
SEED_START = 13


def _mutate(sequence: str, positions: list[int]) -> str:
    bases = list(sequence)
    for pos in positions:
        choices = [base for base in "ACGT" if base != bases[pos - 1]]
        bases[pos - 1] = choices[(pos * 7) % 3]
    return "".join(bases)


def _implant(reference: str, offset: int, site: str, pam: str) -> str:
    payload = "TTT" + site + pam + "AAA"
    return reference[:offset] + payload + reference[offset + len(payload):]


def _synthetic_genome(length: int = 1_200_000, seed: int = 20261208) -> list[tuple[str, str]]:
    rng = random.Random(seed)
    records = []
    for name, size in (("chr_syn_1", length // 2), ("chr_syn_2", length // 4), ("chr_syn_3", length - length // 2 - length // 4)):
        records.append([name, "".join(rng.choices("ACGT", k=size))])

    records[0][1] = _implant(records[0][1], 300, SPACER, "TGG")
    records[0][1] = _implant(records[0][1], 4_090, SPACER, "AGG")
    records[0][1] = _implant(records[0][1], 12_000, _mutate(SPACER, [1]), "GGG")
    records[0][1] = _implant(records[0][1], 40_000, _mutate(SPACER, [13, 15, 18, 20]), "TGG")

    records[1][1] = _implant(records[1][1], 500, _mutate(SPACER, [2, 4]), "GGG")
    records[1][1] = _implant(records[1][1], 4_000, _mutate(SPACER, [1, 3, 5]), "AGG")
    records[1][1] = _implant(records[1][1], 8_000, _mutate(SPACER, [1, 2, 3, 4]), "CGG")

    records[2][1] = _implant(records[2][1], 2_000, reverse_complement(SPACER + "AGG")[:20], reverse_complement(SPACER + "AGG")[20:])
    records[2][1] = _implant(records[2][1], 20_000, reverse_complement(_mutate(SPACER, [1]) + "TGG")[:20], reverse_complement(_mutate(SPACER, [1]) + "TGG")[20:])
    return [(name, sequence) for name, sequence in records]


def _write_fasta(path: Path, records: list[tuple[str, str]], width: int = 70, gz: bool = False) -> None:
    text = "".join(f">{name}\n" + "\n".join(sequence[i:i + width] for i in range(0, len(sequence), width)) + "\n" for name, sequence in records)
    if gz:
        path.write_bytes(gzip.compress(text.encode("utf-8")))
    else:
        path.write_text(text, encoding="utf-8")


class OfftargetIndexChecks(unittest.TestCase):
    def setUp(self):
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.root = Path(self._temp.name)

    def _build(self, records, *, pam="NGG", name="genome.fa", block_size=1 << 20, gz=False):
        fasta = self.root / name
        _write_fasta(fasta, records, gz=gz)
        cache = self.root / (name + ".sqlite")
        meta = build_index(fasta, cache, pam=pam, spacer_length=len(SPACER), block_size=block_size)
        return fasta, cache, meta

    def test_build_index_temp_prefix_is_sanitized_and_default_kept(self):
        fasta = self.root / "tiny.fa"
        _write_fasta(fasta, [("chr1", "ACGT" * 100)])
        cache = self.root / "tiny.sqlite"
        seen: list[str | None] = []
        real_mkstemp = tempfile.mkstemp

        def capture(*args, **kwargs):
            seen.append(kwargs.get("prefix"))
            return real_mkstemp(*args, **kwargs)

        with mock.patch("baseevidence.offtarget_index.tempfile.mkstemp", side_effect=capture):
            build_index(fasta, cache, pam="NGG", spacer_length=20, block_size=64)
            build_index(fasta, cache, pam="NGG", spacer_length=20, block_size=64, temp_prefix="ab-12/CD?!")
        self.assertEqual(seen, [".tiny.sqlite.", ".tiny.sqlite.ab12CD."])

    def test_build_index_test_delay_hook_sleeps_after_mkstemp(self):
        fasta = self.root / "tiny.fa"
        _write_fasta(fasta, [("chr1", "ACGT" * 100)])
        cache = self.root / "tiny.sqlite"
        with mock.patch.dict(os.environ, {"GENOME_INDEX_TEST_DELAY": "0.2"}):
            started = time.monotonic()
            build_index(fasta, cache, pam="NGG", spacer_length=20, block_size=64)
        self.assertGreaterEqual(time.monotonic() - started, 0.15)
        self.assertTrue(cache.is_file())

    def test_chunk_layout_is_deterministic_and_complete(self):
        offsets, lengths = chunk_layout(20)
        self.assertEqual(len(offsets), 7)
        self.assertEqual(sum(lengths), 20)
        self.assertEqual(offsets[0], 0)
        self.assertEqual(list(lengths), sorted(lengths, reverse=True))
        self.assertEqual(lengths, chunk_layout(20)[1])

    def test_indexed_scan_is_field_identical_to_bruteforce_oracle(self):
        for pam, records, block_size in (
            ("NGG", _synthetic_genome(), 4_096),
            ("NGN", _synthetic_genome(length=250_000, seed=777), 1 << 20),
        ):
            ref_map = dict(records)
            fasta, cache, _ = self._build(records, pam=pam, name=f"oracle_{pam}.fa", block_size=block_size)
            brute = scan_offtargets(SPACER, references=ref_map, pam=pam, max_mismatches=4, score_model="both")
            indexed = scan_indexed_reference(
                SPACER,
                genome_fasta=fasta,
                index_cache=cache,
                pam=pam,
                max_mismatches=4,
                score_model="both",
            )
            self.assertEqual(indexed["scope"], "indexed_reference_genome_scan")
            self.assertEqual(indexed["schema_id"], "baseevidence-offtarget-scan-indexed/1")
            self.assertEqual(indexed["hits"], brute["hits"])
            indexed_keys = {(h["reference"], h["strand"], h["forward_span"][0]) for h in indexed["hits"]}
            for hit in brute["hits"]:
                self.assertIn((hit["reference"], hit["strand"], hit["forward_span"][0]), indexed_keys)
            self.assertGreaterEqual(len(indexed["hits"]), 9)

    def test_reverse_strand_coordinates_site_and_pam_mapping(self):
        reference = "".join(random.Random(3).choices("ACGT", k=30_000))
        payload = "TTT" + reverse_complement(SPACER + "AGG") + "AAA"
        reference = reference[:8_000] + payload + reference[8_000 + len(payload):]
        fasta = self.root / "rev.fa"
        _write_fasta(fasta, [("rev", reference)])
        report = scan_indexed_reference(
            SPACER,
            genome_fasta=fasta,
            index_cache=self.root / "rev.sqlite",
            max_mismatches=2,
            score_model="both",
        )
        hit = next(h for h in report["hits"] if h["total_mismatches"] == 0)
        start = 8_000 + len("TTT") + 3 + 1
        self.assertEqual(hit["strand"], "-")
        self.assertEqual(hit["site_sequence"], SPACER)
        self.assertEqual(hit["forward_span"], [start, start + len(SPACER) - 1])
        self.assertEqual(hit["pam_forward_span"], [start - 3, start - 1])
        self.assertEqual(hit["pam"], "AGG")
        brute = scan_offtargets(SPACER, references={"rev": reference}, max_mismatches=2, score_model="both")
        self.assertEqual(report["hits"], brute["hits"])

    def test_streaming_chunk_boundary_keeps_spanning_site(self):
        reference = "".join(random.Random(11).choices("ACGT", k=20_000))
        reference = _implant(reference, 510, SPACER, "TGG")
        reference = _implant(reference, 1_530, _mutate(SPACER, [1, 2]), "AGG")
        fasta = self.root / "boundary.fa"
        _write_fasta(fasta, [("boundary", reference)], width=33)
        report = scan_indexed_reference(
            SPACER,
            genome_fasta=fasta,
            index_cache=self.root / "boundary.sqlite",
            max_mismatches=3,
            block_size=512,
            score_model="both",
        )
        brute = scan_offtargets(SPACER, references={"boundary": reference}, max_mismatches=3, score_model="both")
        self.assertEqual(report["hits"], brute["hits"])
        self.assertEqual(len([h for h in report["hits"] if h["total_mismatches"] == 0]), 1)

    def test_gzip_multirecord_and_deterministic_reload_digest(self):
        records = [
            ("rec_a", "".join(random.Random(5).choices("ACGT", k=30_000))),
            ("rec_b", "".join(random.Random(6).choices("ACGT", k=20_000))),
        ]
        records[0] = ("rec_a", _implant(records[0][1], 7_000, SPACER, "TGG"))
        records[1] = ("rec_b", _implant(records[1][1], 3_000, _mutate(SPACER, [2]), "AGG"))
        plain, plain_cache, plain_meta = self._build(records, name="plain.fa")
        gz_fasta, gz_cache, gz_meta = self._build(records, name="plain.fa.gz", gz=True)
        self.assertEqual(plain_meta["index_digest"], gz_meta["index_digest"])
        self.assertEqual(plain_meta["source_digest"], gz_meta["source_digest"])
        rebuilt = build_index(plain, self.root / "rebuilt.sqlite", pam="NGG", spacer_length=len(SPACER))
        self.assertEqual(rebuilt["index_digest"], plain_meta["index_digest"])
        self.assertEqual(index_metadata(plain_cache)["site_count"], plain_meta["site_count"])

        plain_report = scan_indexed_reference(SPACER, genome_fasta=plain, index_cache=plain_cache, max_mismatches=3)
        gz_report = scan_indexed_reference(SPACER, genome_fasta=gz_fasta, index_cache=gz_cache, max_mismatches=3)
        self.assertEqual(plain_report["hits"], gz_report["hits"])
        self.assertEqual(plain_report["references_scanned"], {"rec_a": 30_000, "rec_b": 20_000})

    def test_single_unwrapped_record_line(self):
        reference = "".join(random.Random(33).choices("ACGT", k=12_000))
        reference = _implant(reference, 9_000, SPACER, "TGG")
        fasta = self.root / "unwrapped.fa"
        _write_fasta(fasta, [("unwrapped", reference)], width=len(reference))
        report = scan_indexed_reference(
            SPACER,
            genome_fasta=fasta,
            index_cache=self.root / "unwrapped.sqlite",
            max_mismatches=2,
            block_size=1_000,
            score_model="both",
        )
        brute = scan_offtargets(SPACER, references={"unwrapped": reference}, max_mismatches=2, score_model="both")
        self.assertEqual(report["hits"], brute["hits"])

    def test_candidate_instrumentation_stays_below_all_positions(self):
        records = _synthetic_genome(length=200_000, seed=99)
        fasta, cache, meta = self._build(records)
        report = scan_indexed_reference(SPACER, genome_fasta=fasta, index_cache=cache, max_mismatches=4)
        stats = report["index"]
        self.assertGreater(stats["positions_both_strands"], 0)
        self.assertLess(stats["seed_lookup_rows"], stats["positions_both_strands"])
        self.assertLessEqual(stats["candidate_sites_examined"], stats["seed_rows_fetched"])
        self.assertGreater(stats["duplicate_seed_rows"], 0)
        self.assertEqual(stats["seed_rows_fetched"], stats["seed_lookup_rows"])
        self.assertEqual(stats["seed_lookup_rows"], stats["candidate_sites_examined"] + stats["duplicate_seed_rows"])
        self.assertLess(stats["candidate_fraction_of_positions"], 0.5)
        self.assertEqual(stats["seed_queries"], 5)
        self.assertEqual(stats["indexed_pam_sites"], meta["site_count"])

    def test_ambiguous_bases_are_streamed_and_seed_recovered(self):
        reference = "".join(random.Random(17).choices("ACGT", k=10_000))
        reference = _implant(reference, 2_000, SPACER, "TGG")
        reference = reference[:4_000] + "N" + reference[4_001:]
        reference = _implant(reference, 6_000, SPACER[:10] + "N" + SPACER[11:], "AGG")
        fasta = self.root / "ambig.fa"
        _write_fasta(fasta, [("ambig", reference)])
        report = scan_indexed_reference(SPACER, genome_fasta=fasta, index_cache=self.root / "ambig.sqlite", max_mismatches=4)
        self.assertEqual(len([h for h in report["hits"] if h["total_mismatches"] == 0]), 1)
        n_hit = next(h for h in report["hits"] if "N" in h["site_sequence"])
        self.assertEqual(n_hit["mismatch_positions"], [11])

    def test_index_validation_and_source_verification(self):
        records = [("one", "".join(random.Random(21).choices("ACGT", k=20_000)))]
        fasta, cache, _ = self._build(records)
        with self.assertRaises(ValueError):
            scan_indexed_reference(SPACER, genome_fasta=fasta, index_cache=cache, pam="NGN")
        with self.assertRaises(ValueError):
            scan_indexed_reference(SPACER[:18], genome_fasta=fasta, index_cache=cache)
        changed = self.root / "changed.fa"
        _write_fasta(changed, [("one", records[0][1][:-1] + ("A" if records[0][1][-1] != "A" else "C"))])
        with self.assertRaises(IndexFormatError):
            verify_index_source(cache, changed)
        with self.assertRaises(IndexFormatError):
            scan_indexed_reference(SPACER, genome_fasta=changed, index_cache=cache)

    def test_pinned_fixture_slice_roundtrip(self):
        fixture = Path(__file__).resolve().parent / "fixtures" / "offtarget-genome" / "slice.fa"
        report = scan_indexed_reference(SPACER, genome_fasta=fixture, index_cache=self.root / "fixture.sqlite", max_mismatches=2)
        self.assertEqual(report["scope"], "indexed_reference_genome_scan")
        self.assertEqual(len(report["hits"]), 3)
        self.assertEqual({h["strand"] for h in report["hits"]}, {"+", "-"})
        self.assertEqual([h["total_mismatches"] for h in report["hits"]], [0, 0, 2])

    def test_schema_has_no_redundant_lookup_index_or_records_table(self):
        records = [("one", "".join(random.Random(41).choices("ACGT", k=5_000)))]
        _, cache, _ = self._build(records, name="schema.fa")
        connection = sqlite3.connect(cache)
        try:
            tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
            indexes = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'index'")}
        finally:
            connection.close()
        self.assertEqual(tables, {"meta", "sites", "seeds"})
        self.assertNotIn("seeds_lookup", indexes)
        self.assertNotIn("records", tables)

    def test_missing_seeds_table_raises_index_format_error(self):
        records = [("one", "".join(random.Random(43).choices("ACGT", k=10_000)))]
        fasta, cache, _ = self._build(records, name="dropped.fa")
        connection = sqlite3.connect(cache)
        try:
            connection.execute("DROP TABLE seeds")
            connection.commit()
        finally:
            connection.close()
        with self.assertRaises(IndexFormatError) as caught:
            scan_indexed_reference(SPACER, genome_fasta=fasta, index_cache=cache)
        self.assertNotIsInstance(caught.exception, sqlite3.OperationalError)

    def test_verify_index_digest_covers_seed_rows(self):
        records = [("one", "".join(random.Random(59).choices("ACGT", k=20_000)))]
        _, cache, meta = self._build(records, name="seedtamper.fa")
        verify_index_digest(cache)
        connection = sqlite3.connect(cache)
        try:
            connection.executemany("DELETE FROM seeds WHERE site_id = ? AND chunk_ix = 0", [(site_id,) for site_id in range(1, 101)])
            self.assertEqual(connection.total_changes, 100)
            connection.commit()
        finally:
            connection.close()
        with self.assertRaises(IndexFormatError):
            verify_index_digest(cache)

        rebuilt = build_index(self.root / "seedtamper.fa", cache, pam="NGG", spacer_length=len(SPACER))
        self.assertEqual(rebuilt["seed_count"], meta["seed_count"])
        verify_index_digest(cache)

        connection = sqlite3.connect(cache)
        try:
            row = connection.execute("SELECT chunk_ix, seed FROM seeds ORDER BY site_id, chunk_ix LIMIT 1").fetchone()
            replacement = "AAA" if row[1] != "AAA" else "CCC"
            connection.execute("UPDATE seeds SET seed = ? WHERE chunk_ix = ? AND seed = ? AND site_id = 1", (replacement, row[0], row[1]))
            connection.commit()
        finally:
            connection.close()
        with self.assertRaises(IndexFormatError):
            verify_index_digest(cache)

    def test_verify_index_digest_rejects_row_count_mismatch_but_plain_read_does_not(self):
        records = [("one", "".join(random.Random(67).choices("ACGT", k=10_000)))]
        fasta, cache, meta = self._build(records, name="counts.fa")
        connection = sqlite3.connect(cache)
        try:
            connection.execute("UPDATE meta SET value = ? WHERE key = 'site_count'", (str(meta["site_count"] + 1),))
            connection.commit()
        finally:
            connection.close()
        self.assertEqual(index_metadata(cache)["site_count"], meta["site_count"] + 1)
        with self.assertRaises(IndexFormatError):
            verify_index_digest(cache)
        with mock.patch("baseevidence.offtarget_index._validate_row_counts",
                        side_effect=AssertionError("plain scan counted rows")):
            report = scan_indexed_reference(SPACER, genome_fasta=fasta, index_cache=cache, max_mismatches=2)
        self.assertEqual(report["index"]["indexed_pam_sites"], meta["site_count"] + 1)
        self.assertEqual(report["index"]["seedless_site_count"], meta["seedless_site_count"])

        connection = sqlite3.connect(cache)
        try:
            connection.execute("UPDATE meta SET value = ? WHERE key = 'site_count'", (str(meta["site_count"]),))
            connection.execute("UPDATE meta SET value = ? WHERE key = 'seed_count'", (str(meta["seed_count"] + 1),))
            connection.commit()
        finally:
            connection.close()
        self.assertEqual(index_metadata(cache)["seed_count"], meta["seed_count"] + 1)
        with self.assertRaises(IndexFormatError):
            verify_index_digest(cache)
        with self.assertRaises(IndexFormatError):
            scan_indexed_reference(SPACER, genome_fasta=fasta, index_cache=cache, max_mismatches=2,
                                   verify_index=True)
        scan_indexed_reference(SPACER, genome_fasta=fasta, index_cache=cache, max_mismatches=2)

    def test_format_is_checked_before_required_keys(self):
        records = [("one", "".join(random.Random(83).choices("ACGT", k=10_000)))]
        _, cache, _ = self._build(records, name="format.fa")
        connection = sqlite3.connect(cache)
        try:
            connection.execute("UPDATE meta SET value = ? WHERE key = 'format'",
                               ('"baseevidence-offtarget-index/1"',))
            connection.execute("DELETE FROM meta WHERE key = 'seedless_site_count'")
            connection.commit()
        finally:
            connection.close()
        with self.assertRaisesRegex(IndexFormatError, "Unsupported index format"):
            index_metadata(cache)

        connection = sqlite3.connect(cache)
        try:
            connection.execute("UPDATE meta SET value = ? WHERE key = 'format'", ('"baseevidence-offtarget-index/2"',))
            connection.commit()
        finally:
            connection.close()
        with self.assertRaisesRegex(IndexFormatError, "missing keys"):
            index_metadata(cache)

    def test_clean_index_verifies_and_seed_delete_breaks_distinct_count(self):
        records = [("one", "".join(random.Random(71).choices("ACGT", k=10_000)))]
        _, cache, meta = self._build(records, name="clean.fa")
        verified = verify_index_digest(cache)
        self.assertEqual(verified["seed_count"], meta["seed_count"])
        connection = sqlite3.connect(cache)
        try:
            connection.execute("DELETE FROM seeds WHERE site_id = 1")
            connection.commit()
        finally:
            connection.close()
        index_metadata(cache)
        with self.assertRaises(IndexFormatError):
            verify_index_digest(cache)

    def test_seedless_site_is_recorded_verified_and_reported(self):
        reference = "".join(random.Random(79).choices("ACGT", k=8_000))
        reference = _implant(reference, 2_000, "NA" * 10, "TGG")
        fasta, cache, meta = self._build([("one", reference)], name="seedless.fa")
        self.assertEqual(meta["seedless_site_count"], 1)
        self.assertEqual(index_metadata(cache)["seedless_site_count"], 1)
        verify_index_digest(cache)
        report = scan_indexed_reference(SPACER, genome_fasta=fasta, index_cache=cache, max_mismatches=2,
                                        verify_index=True)
        self.assertEqual(report["index"]["seedless_site_count"], meta["seedless_site_count"])

    def test_iter_candidate_rows_on_damaged_cache_raises_index_format_error(self):
        records = [("one", "".join(random.Random(73).choices("ACGT", k=10_000)))]
        _, cache, _ = self._build(records, name="damaged.fa")
        connection = sqlite3.connect(cache)
        try:
            connection.execute("DROP TABLE meta")
            connection.commit()
        finally:
            connection.close()
        connection = sqlite3.connect(readonly_uri(cache), uri=True)
        try:
            with self.assertRaises(IndexFormatError) as caught:
                list(iter_candidate_rows(connection, SPACER, max_mismatches=4))
        finally:
            connection.close()
        self.assertNotIsInstance(caught.exception, sqlite3.OperationalError)

    def test_verify_index_digest_detects_tampering_and_is_opt_in(self):
        records = [("one", "".join(random.Random(47).choices("ACGT", k=10_000)))]
        fasta, cache, _ = self._build(records, name="tamper.fa")
        connection = sqlite3.connect(cache)
        try:
            connection.execute("UPDATE sites SET site = 'A' || substr(site, 2) WHERE id = 1")
            connection.commit()
        finally:
            connection.close()
        with self.assertRaises(IndexFormatError):
            verify_index_digest(cache)
        with self.assertRaises(IndexFormatError):
            scan_indexed_reference(SPACER, genome_fasta=fasta, index_cache=cache, verify_index=True)
        unverified = scan_indexed_reference(SPACER, genome_fasta=fasta, index_cache=cache)
        self.assertFalse(unverified["index_verified"])
        verified = scan_indexed_reference(SPACER, genome_fasta=fasta, index_cache=cache, build=True, verify_index=True)
        self.assertTrue(verified["index_verified"])

    def test_candidate_rows_yield_each_site_once(self):
        records = [("one", "".join(random.Random(53).choices("ACGT", k=10_000)))]
        reference = _implant(records[0][1], 4_000, SPACER, "TGG")
        fasta, cache, _ = self._build([("one", reference)], name="dedup.fa")
        stats = {}
        connection = sqlite3.connect(readonly_uri(cache), uri=True)
        try:
            site_ids = [row["site_id"] for row in iter_candidate_rows(connection, SPACER, max_mismatches=4, stats=stats)]
        finally:
            connection.close()
        self.assertGreater(len(site_ids), 0)
        self.assertEqual(len(site_ids), len(set(site_ids)))
        self.assertGreater(stats["duplicate_seed_rows"], 0)
        self.assertEqual(stats["seed_rows_fetched"], len(site_ids) + stats["duplicate_seed_rows"])
        exact = scan_offtargets(SPACER, references={"one": reference}, max_mismatches=0)
        self.assertEqual(len(exact["hits"]), 1)

    def test_invalid_fasta_inputs(self):
        duplicate = self.root / "dup.fa"
        duplicate.write_text(">x\nACGTACGT\n>x\nACGTACGT\n", encoding="utf-8")
        with self.assertRaises(IndexFormatError):
            build_index(duplicate, self.root / "dup.sqlite", pam="NGG", spacer_length=20)
        unsupported = self.root / "bad.fa"
        unsupported.write_text(">x\nACGTXXACGT\n", encoding="utf-8")
        with self.assertRaises(IndexFormatError):
            build_index(unsupported, self.root / "bad.sqlite", pam="NGG", spacer_length=20)
        with self.assertRaises(IndexFormatError):
            build_index(self.root / "missing.fa", self.root / "missing.sqlite", pam="NGG", spacer_length=20)

    def test_four_nt_chunk_count_5_exact_parity_and_cutoff_guard(self):
        records = _synthetic_genome(length=200_000, seed=1234)
        fasta = self.root / "chunk5.fa"
        _write_fasta(fasta, records)
        cache = self.root / "chunk5.sqlite"
        meta = build_index(fasta, cache, pam="NGG", spacer_length=len(SPACER), chunk_count=5)
        self.assertEqual(meta["chunk_count"], 5)
        self.assertEqual(meta["chunk_lengths"], [4, 4, 4, 4, 4])
        self.assertEqual(meta["digest_order"], "pk_v2")
        verify_index_digest(cache)

        brute = scan_offtargets(SPACER, references=dict(records), pam="NGG", max_mismatches=4, score_model="both")
        indexed = scan_indexed_reference(
            SPACER, genome_fasta=fasta, index_cache=cache, pam="NGG", max_mismatches=4, score_model="both", verify_index=True
        )
        self.assertEqual(indexed["hits"], brute["hits"])
        # Fewer candidate lookups than 3-nt seeds (chunk_count=7)
        cache7 = self.root / "chunk7.sqlite"
        indexed7 = scan_indexed_reference(
            SPACER, genome_fasta=fasta, index_cache=cache7, pam="NGG", max_mismatches=4, score_model="both"
        )
        self.assertLess(indexed["index"]["candidate_sites_examined"], indexed7["index"]["candidate_sites_examined"])
        self.assertLess(meta["seed_count"], index_metadata(cache7)["seed_count"])
        # Asking for max_mismatches=5 on a 5-chunk index must fail closed
        with self.assertRaises(IndexFormatError):
            scan_indexed_reference(SPACER, genome_fasta=fasta, index_cache=cache, pam="NGG", max_mismatches=5)

    def test_verify_index_digest_scans_seeds_table_once_for_pk_v2_and_legacy(self):
        import json

        from baseevidence import offtarget_index as oi

        records = _synthetic_genome(length=40_000, seed=404)
        _, cache, _ = self._build(records, name="single_scan.fa")

        def count_seed_queries(path: Path) -> int:
            seed_queries: list[str] = []
            real_connect = oi._connect_readonly

            class CountingConn:
                def __init__(self, inner):
                    self._inner = inner

                def execute(self, sql, *args, **kwargs):
                    if "from seeds" in sql.lower():
                        seed_queries.append(sql)
                    return self._inner.execute(sql, *args, **kwargs)

                def close(self):
                    return self._inner.close()

            with mock.patch("baseevidence.offtarget_index._connect_readonly", side_effect=lambda p: CountingConn(real_connect(p))):
                verify_index_digest(path)
            return len(seed_queries)

        self.assertEqual(count_seed_queries(cache), 1)

        # Convert a copy to legacy format (no digest_order key, legacy seed ordering digest)
        legacy_cache = self.root / "legacy.sqlite"
        legacy_cache.write_bytes(cache.read_bytes())
        con = sqlite3.connect(legacy_cache)
        try:
            con.execute("DELETE FROM meta WHERE key = 'digest_order'")
            raw = dict(con.execute("SELECT key, value FROM meta").fetchall())
            meta = {k: json.loads(v) for k, v in raw.items()}
            legacy_digest = oi._compute_index_digest(con, meta)
            con.execute("UPDATE meta SET value = ? WHERE key = 'index_digest'", (json.dumps(legacy_digest),))
            con.commit()
        finally:
            con.close()

        self.assertIsNone(index_metadata(legacy_cache).get("digest_order"))
        self.assertEqual(count_seed_queries(legacy_cache), 1)

        # Tampering legacy cache must still fail closed
        con = sqlite3.connect(legacy_cache)
        try:
            con.execute("DELETE FROM seeds WHERE site_id = 1")
            con.commit()
        finally:
            con.close()
        with self.assertRaises(IndexFormatError):
            verify_index_digest(legacy_cache)

    def test_single_flush_and_multi_flush_produce_identical_digest_and_verify(self):
        records = _synthetic_genome(length=60_000, seed=505)
        fasta = self.root / "flush.fa"
        _write_fasta(fasta, records)
        single_cache = self.root / "single.sqlite"
        multi_cache = self.root / "multi.sqlite"

        meta_single = build_index(fasta, single_cache, pam="NGG", spacer_length=len(SPACER), chunk_count=5)
        with mock.patch("baseevidence.offtarget_index._SEED_BUFFER_LIMIT", 1000):
            meta_multi = build_index(fasta, multi_cache, pam="NGG", spacer_length=len(SPACER), chunk_count=5)

        self.assertEqual(meta_single["index_digest"], meta_multi["index_digest"])
        self.assertEqual(meta_single["site_count"], meta_multi["site_count"])
        self.assertEqual(meta_single["seed_count"], meta_multi["seed_count"])
        verify_index_digest(single_cache)
        verify_index_digest(multi_cache)
        rep_single = scan_indexed_reference(SPACER, genome_fasta=fasta, index_cache=single_cache, max_mismatches=4)
        rep_multi = scan_indexed_reference(SPACER, genome_fasta=fasta, index_cache=multi_cache, max_mismatches=4)
        self.assertEqual(rep_single["hits"], rep_multi["hits"])

    def test_empty_sites_and_tampered_text_site_id_and_small_seen_cap(self):
        # Zero-site FASTA (no NGG PAM anywhere)
        empty_fa = self.root / "nopam.fa"
        _write_fasta(empty_fa, [("chr_empty", "A" * 80)])
        empty_cache = self.root / "nopam.sqlite"
        empty_meta = build_index(empty_fa, empty_cache, pam="NGG", spacer_length=len(SPACER), chunk_count=5)
        self.assertEqual(empty_meta["site_count"], 0)
        self.assertEqual(empty_meta["seed_count"], 0)
        self.assertEqual(empty_meta["seedless_site_count"], 0)
        verify_index_digest(empty_cache)

        # Small _SEEN_BYTEARRAY_CAP exercises extra_seen overflow set cleanly
        records = [("one", "".join(random.Random(91).choices("ACGT", k=10_000)))]
        _, cache, _ = self._build(records, name="cap.fa")
        with mock.patch("baseevidence.offtarget_index._SEEN_BYTEARRAY_CAP", 25):
            verify_index_digest(cache)

        # Tampered TEXT site_id containing a comma fails closed in verify_index_digest and
        # stays identical to streaming in _compute_index_digest
        from baseevidence import offtarget_index as oi

        con = sqlite3.connect(cache)
        try:
            row = con.execute("SELECT chunk_ix, seed, site_id FROM seeds LIMIT 1").fetchone()
            con.execute("DELETE FROM seeds WHERE chunk_ix = ? AND seed = ? AND site_id = ?", row)
            con.execute("INSERT INTO seeds (chunk_ix, seed, site_id) VALUES (?, ?, ?)", (row[0], row[1], "1,2"))
            con.commit()
            meta = oi.index_metadata_from_connection(con)
            fast_digest = oi._compute_index_digest(con, meta)
            import hashlib
            h = hashlib.sha256(oi._digest_config_prefix(meta))
            oi._hash_sites(con, h)
            oi._scan_seeds_pk_v2_streaming(con, h, max_site_id=None)
            self.assertEqual(fast_digest, h.hexdigest())
        finally:
            con.close()
        with self.assertRaises(IndexFormatError):
            verify_index_digest(cache)

    def test_verify_index_digest_rejects_blob_and_non_canonical_column_types(self):
        import json

        from baseevidence import offtarget_index as oi

        seq = "A" * 40 + SPACER + "AGG" + "C" * 40
        fasta, cache, _ = self._build([("chrT", seq)], name="blobcheck.fa")
        con = sqlite3.connect(cache)
        try:
            hit_sid = con.execute("SELECT id FROM sites WHERE site = ?", (SPACER,)).fetchone()[0]
        finally:
            con.close()

        # 1. BLOB site_id with identical ASCII digits must fail closed (would silently hide hits)
        blob_seeds = self.root / "blob_seeds.sqlite"
        blob_seeds.write_bytes(cache.read_bytes())
        con = sqlite3.connect(blob_seeds)
        try:
            rows = con.execute("SELECT chunk_ix, seed, site_id FROM seeds WHERE site_id = ?", (hit_sid,)).fetchall()
            con.execute("DELETE FROM seeds WHERE site_id = ?", (hit_sid,))
            for cix, sd, sid in rows:
                con.execute("INSERT INTO seeds (chunk_ix, seed, site_id) VALUES (?, ?, ?)", (cix, sd, str(sid).encode("ascii")))
            con.commit()
        finally:
            con.close()
        with self.assertRaises(IndexFormatError):
            verify_index_digest(blob_seeds)

        # 2. BLOB sites.site with identical ASCII bytes must fail closed
        blob_sites = self.root / "blob_sites.sqlite"
        blob_sites.write_bytes(cache.read_bytes())
        con = sqlite3.connect(blob_sites)
        try:
            con.execute("UPDATE sites SET site = CAST(site AS BLOB) WHERE id = ?", (hit_sid,))
            con.commit()
        finally:
            con.close()
        with self.assertRaises(IndexFormatError):
            verify_index_digest(blob_sites)

        # 3. Underscore TEXT site_id ('1_0') must fail closed in both fast and streaming paths
        text_seeds = self.root / "text_seeds.sqlite"
        text_seeds.write_bytes(cache.read_bytes())
        con = sqlite3.connect(text_seeds)
        try:
            con.execute("INSERT INTO seeds (chunk_ix, seed, site_id) VALUES (0, 'ZZZZ', '1_0')")
            con.commit()
            with self.assertRaises(IndexFormatError):
                oi._scan_seeds_pk_v2(con, __import__("hashlib").sha256(), max_site_id=50)
            with self.assertRaises(IndexFormatError):
                oi._scan_seeds_pk_v2_streaming(con, __import__("hashlib").sha256(), max_site_id=50)
        finally:
            con.close()

        # 4. Chunked digest update (SQL_FETCH_BATCH=2) and streaming fallback on DataError stay valid
        with mock.patch("baseevidence.offtarget_index.SQL_FETCH_BATCH", 2):
            verify_index_digest(cache)
        real_connect = oi._connect_readonly

        class FailGroupConcatConn:
            def __init__(self, inner):
                self._inner = inner

            def execute(self, sql, *args, **kwargs):
                if "group_concat" in sql.lower():
                    raise sqlite3.DataError("string or blob too big")
                return self._inner.execute(sql, *args, **kwargs)

            def close(self):
                return self._inner.close()

        with mock.patch("baseevidence.offtarget_index._connect_readonly", side_effect=lambda p: FailGroupConcatConn(real_connect(p))):
            verify_index_digest(cache)

        # 5. All-seedless sites (site_count > 0, seed_count == 0) build and verify cleanly
        sl_fa = self.root / "all_seedless.fa"
        _write_fasta(sl_fa, [("chrSL", "A" * 20 + "NA" * 10 + "AGG" + "C" * 20)])
        sl_cache = self.root / "all_seedless.sqlite"
        sl_meta = build_index(sl_fa, sl_cache, pam="NGG", spacer_length=len(SPACER), chunk_count=5)
        self.assertGreaterEqual(sl_meta["site_count"], 1)
        self.assertEqual(sl_meta["seed_count"], 0)
        self.assertEqual(sl_meta["seedless_site_count"], sl_meta["site_count"])
        verify_index_digest(sl_cache)

        # 6. Legacy cache with BLOB site_id fails closed
        legacy_blob = self.root / "legacy_blob.sqlite"
        legacy_blob.write_bytes(cache.read_bytes())
        con = sqlite3.connect(legacy_blob)
        try:
            con.execute("DELETE FROM meta WHERE key = 'digest_order'")
            raw = dict(con.execute("SELECT key, value FROM meta").fetchall())
            lmeta = {k: json.loads(v) for k, v in raw.items()}
            con.execute("UPDATE meta SET value = ? WHERE key = 'index_digest'", (json.dumps(oi._compute_index_digest(con, lmeta)),))
            rows = con.execute("SELECT chunk_ix, seed, site_id FROM seeds WHERE site_id = ?", (hit_sid,)).fetchall()
            con.execute("DELETE FROM seeds WHERE site_id = ?", (hit_sid,))
            for cix, sd, sid in rows:
                con.execute("INSERT INTO seeds (chunk_ix, seed, site_id) VALUES (?, ?, ?)", (cix, sd, str(sid).encode("ascii")))
            con.commit()
        finally:
            con.close()
        with self.assertRaises(IndexFormatError):
            verify_index_digest(legacy_blob)
        self.assertEqual(len(scan_indexed_reference(SPACER, genome_fasta=fasta, index_cache=cache, max_mismatches=4, verify_index=True)["hits"]), 1)

    def test_build_index_and_verify_use_file_temp_store_and_honor_runtime_sqlite_tmpdir(self):
        from baseevidence import offtarget_index as oi

        fasta = self.root / "temp_store.fa"
        _write_fasta(fasta, _synthetic_genome(length=300_000, seed=77))
        cache = self.root / "temp_store.sqlite"
        custom_tmp = self.root / "sqlite_spill_dir"
        custom_tmp.mkdir()

        real_connect = sqlite3.connect
        executed_pragmas: list[str] = []
        observed_temp_stores: list[int] = []
        observed_temp_dirs: list[str | None] = []
        observed_spill_paths: list[str] = []

        class RecordingConn:
            def __init__(self, inner):
                self._inner = inner

            def execute(self, sql, *args, **kwargs):
                lower = sql.lower()
                if "pragma" in lower:
                    executed_pragmas.append(sql)
                cur = self._inner.execute(sql, *args, **kwargs)
                if "from sites order by" in lower:
                    observed_temp_stores.append(self._inner.execute("PRAGMA temp_store").fetchone()[0])
                    row = self._inner.execute("PRAGMA temp_store_directory").fetchone()
                    observed_temp_dirs.append(row[0] if row else None)
                    if os.path.isdir("/proc/self/fd"):
                        cur.fetchone()
                        for fd in os.listdir("/proc/self/fd"):
                            try:
                                target = os.readlink(f"/proc/self/fd/{fd}")
                                if "etilqs" in target:
                                    observed_spill_paths.append(target)
                            except OSError:
                                pass
                        cur.close()
                        return self._inner.execute(sql, *args, **kwargs)
                return cur

            def executemany(self, *args, **kwargs):
                return self._inner.executemany(*args, **kwargs)

            def executescript(self, *args, **kwargs):
                return self._inner.executescript(*args, **kwargs)

            def commit(self):
                return self._inner.commit()

            def close(self):
                return self._inner.close()

        prev_env = os.environ.get("SQLITE_TMPDIR")
        os.environ["SQLITE_TMPDIR"] = str(custom_tmp)
        try:
            with (
                mock.patch("baseevidence.offtarget_index._CACHE_SIZE_KIB", -64),
                mock.patch("baseevidence.offtarget_index.sqlite3.connect", side_effect=lambda *a, **kw: RecordingConn(real_connect(*a, **kw))),
            ):
                build_index(fasta, cache, pam="NGG", spacer_length=20, block_size=4096, chunk_count=5)
                verify_index_digest(cache)
        finally:
            if prev_env is None:
                os.environ.pop("SQLITE_TMPDIR", None)
            else:
                os.environ["SQLITE_TMPDIR"] = prev_env

        self.assertTrue(executed_pragmas)
        self.assertFalse(
            any("temp_store=memory" in p.lower().replace(" ", "") or "temp_store=2" in p.lower().replace(" ", "") for p in executed_pragmas),
            executed_pragmas,
        )
        self.assertEqual(len(observed_temp_stores), 2)
        self.assertEqual(observed_temp_stores, [1, 1])
        self.assertEqual(observed_temp_dirs, [str(custom_tmp), str(custom_tmp)])
        if os.path.isdir("/proc/self/fd"):
            self.assertGreaterEqual(len(observed_spill_paths), 2, observed_spill_paths)
            for spill_path in observed_spill_paths:
                self.assertTrue(spill_path.startswith(str(custom_tmp) + "/"), spill_path)

        # temp_store_directory is cleanly restored after exit
        check_con = sqlite3.connect(":memory:")
        try:
            restored = check_con.execute("PRAGMA temp_store_directory").fetchone()
            self.assertIsNone(restored)
        finally:
            check_con.close()

        # iter_candidate_rows uses native (chunk_ix, seed, site_id) PK order with no temp B-tree
        ro = oi._connect_readonly(cache)
        try:
            plan = ro.execute(
                "EXPLAIN QUERY PLAN "
                "SELECT s.site_id, si.record, si.strand, si.start, si.end, si.pam_start, si.pam_end, si.site, si.pam "
                "FROM seeds s JOIN sites si ON si.id = s.site_id "
                "WHERE s.chunk_ix = ? AND s.seed = ? ORDER BY s.site_id",
                (0, "AAAA"),
            ).fetchall()
            self.assertFalse(any("TEMP B-TREE" in str(row[-1]).upper() for row in plan), plan)
        finally:
            ro.close()


if __name__ == "__main__":
    unittest.main()
