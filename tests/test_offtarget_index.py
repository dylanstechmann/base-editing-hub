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


if __name__ == "__main__":
    unittest.main()
