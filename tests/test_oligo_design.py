import copy
import csv
import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from baseevidence.cli import main
from baseevidence.oligo_design import (
    CSV_COLUMNS,
    _enzyme_rule,
    _validate_extension,
    _validate_spacer,
    calculate_duplex_tm_c,
    canonical_sequence,
    design_amplicon_primers,
    design_guide_oligos,
    format_oligo_order_csv,
    load_vector_profiles,
    scan_enzyme_sites,
    verify_vector_sequence,
)
from baseevidence.site_analysis import EDITOR_PRESETS, get_locus, reverse_complement

HBB = get_locus("hbb-e6v-rs334")
B2M = get_locus("b2m-exon1-splice")
PCSK9 = get_locus("pcsk9-exon1-splice")
SRD5A2 = get_locus("srd5a2-exon1-splice")
LONG_LOCUS = get_locus("ar-promoter-tss")


def _design(guide_type="sgRNA", locus=None, vector="pU6-pegRNA-GG-acceptor", **kwargs):
    if locus is None:
        locus = B2M if guide_type == "sgRNA" else HBB
    alt = kwargs.pop("alt", locus.get("target_alt"))
    return design_guide_oligos(
        locus["starting_sequence"],
        guide_type=guide_type,
        vector_profile=vector,
        target_position=locus.get("position"),
        alt=alt,
        frame=locus.get("frame"),
        coding_strand=locus.get("coding_strand", "+"),
        **kwargs,
    )


class VectorProfileChecks(unittest.TestCase):
    def test_schema_accessions_and_login_gate(self):
        profiles = load_vector_profiles()
        self.assertEqual(profiles["schema_id"], "baseevidence-oligo-vector-profiles/2")
        self.assertTrue(profiles["in_silico_only"])
        self.assertIn("login", profiles["access_note"].lower())
        ids = {vector["addgene_id"] for vector in profiles["vectors"].values()}
        self.assertIn("132777", ids)
        self.assertIn("174038", ids)
        self.assertEqual(len(profiles["_sha256"]), 64)
        for vector in profiles["vectors"].values():
            if vector["cloning_enzyme"] in ("BsaI", "BbsI", "BsmBI"):
                self.assertEqual(len(vector["left_junction_context_top"]), 12)
                self.assertEqual(len(vector["right_junction_context_top"]), 12)

    def test_access_metadata_records_login_download_and_runbook(self):
        profiles = load_vector_profiles()
        self.assertEqual(profiles["access_date"], "2026-12-10")
        note = profiles["access_note"].lower()
        self.assertIn("login-gated", note)
        self.assertIn("docs/addgene_access.md", note)
        for name in ("pU6-pegRNA-GG-acceptor", "pU6-tevopreq1-GG-acceptor"):
            vector = profiles["vectors"][name]
            self.assertEqual(vector["sequence_access_date"], "2026-12-10")
            self.assertEqual(vector["sequence_verified_via"], "addgene_web_login_download")

    def test_aybe_preset_notes_mark_193967_as_external(self):
        for name in ("spcas9_aybe_v3", "spg_aybe_v3"):
            notes = EDITOR_PRESETS[name].notes
            self.assertIn("Addgene #193967, AYBEv3 packaging plasmid", notes)
            self.assertIn("external reference, not a bundled cloning-vector profile", notes)

    def test_lenticrispr_is_bsmbi_not_bbsi(self):
        vector = load_vector_profiles()["vectors"]["lentiCRISPR v2"]
        self.assertEqual(vector["cloning_enzyme"], "BsmBI")
        self.assertEqual(vector["bsmbi_recognition_5to3"], "CGTCTC")
        self.assertNotIn("bbsi_recognition_5to3", vector)

    def test_wrong_profile_fails_closed(self):
        profiles = load_vector_profiles()
        broken = copy.deepcopy(profiles)
        broken["scaffold"]["scaffold_bottom_sequence_5to3"] = "GCAC" + "A" * 63
        broken.pop("_path", None)
        broken.pop("_sha256", None)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "broken.json"
            path.write_text(json.dumps(broken))
            with self.assertRaises(ValueError):
                load_vector_profiles(path)

    def test_wrong_overhang_choice_rejected(self):
        profiles = load_vector_profiles()
        vector = profiles["vectors"]["pU6-tevopreq1-GG-acceptor"]
        vector["extension_bottom_overhang_5to3"] = "AAAA"
        with self.assertRaisesRegex(ValueError, "CGCG"):
            design_guide_oligos(
                HBB["starting_sequence"], guide_type="epegRNA", vector_profile=vector,
                target_position=HBB["position"], alt=HBB["target_alt"],
            )

    def test_access_note_accepts_portal_without_login(self):
        profiles = load_vector_profiles()
        profiles["access_note"] = "Sequence bytes come from the public Addgene Developers Portal."
        profiles.pop("_path", None)
        profiles.pop("_sha256", None)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "profiles.json"
            path.write_text(json.dumps(profiles))
            loaded = load_vector_profiles(path)
        self.assertIn("portal", loaded["access_note"].lower())

    def test_site_table_count_cut_and_range_fail_closed(self):
        profiles = load_vector_profiles()
        name = "pU6-pegRNA-GG-acceptor"

        extra = copy.deepcopy(profiles)
        extra["vectors"][name]["bsai_sites_1based"].append(
            {"recognition": "GGTCTC", "start": 2000, "top_cut": 2006, "bottom_cut": 2010})
        extra.pop("_path", None)
        extra.pop("_sha256", None)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "profiles.json"
            path.write_text(json.dumps(extra))
            with self.assertRaisesRegex(ValueError, name):
                load_vector_profiles(path)

        out_of_range = copy.deepcopy(profiles)
        out_of_range["vectors"][name]["bsai_sites_1based"].append(
            {"recognition": "GGTCTC", "start": 9999, "top_cut": 10005, "bottom_cut": 10009})
        out_of_range["vectors"][name]["bsai_site_count"] = 3
        out_of_range["vectors"][name]["extra_bsai_sites"] = True
        out_of_range.pop("_path", None)
        out_of_range.pop("_sha256", None)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "profiles.json"
            path.write_text(json.dumps(out_of_range))
            with self.assertRaisesRegex(ValueError, "outside"):
                load_vector_profiles(path)

        bad_cut = copy.deepcopy(profiles)
        bad_cut["vectors"][name]["bsai_sites_1based"][1]["top_cut"] = 1300
        bad_cut.pop("_path", None)
        bad_cut.pop("_sha256", None)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "profiles.json"
            path.write_text(json.dumps(bad_cut))
            with self.assertRaisesRegex(ValueError, "top_cut"):
                load_vector_profiles(path)

    def test_missing_extension_overhang_rejected(self):
        profiles = load_vector_profiles()
        broken = copy.deepcopy(profiles)
        broken["vectors"]["pU6-tevopreq1-GG-acceptor"].pop("extension_bottom_overhang_5to3")
        broken.pop("_path", None)
        broken.pop("_sha256", None)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "broken.json"
            path.write_text(json.dumps(broken))
            with self.assertRaises(ValueError):
                load_vector_profiles(path)


class SequenceVerificationChecks(unittest.TestCase):
    @staticmethod
    def _profile(rotation=0, digest=None):
        sequence = "A" * 20 + "GGTCTC" + "A" * 54
        vector = {
            "addgene_id": "999999",
            "size_bp": len(sequence),
            "cloning_enzyme": "BsaI",
            "bsai_sites_1based": [
                {"recognition": "GGTCTC", "start": 21, "top_cut": 27, "bottom_cut": 31},
            ],
            "bsai_site_count": 1,
            "extra_bsai_sites": False,
            "depositor_to_map_rotation_bp": rotation,
            "sequence_canonical_sha256": digest,
        }
        return sequence, {"vectors": {"synthetic-vector": vector}}

    def test_canonical_sequence_strips_headers_and_whitespace(self):
        self.assertEqual(canonical_sequence(">pUC19 test\nACGT acgt\nAACC\n"), "ACGTACGTAACC")
        self.assertEqual(canonical_sequence("  acgt\n"), "ACGT")
        genbank = "LOCUS       pX 8 bp DNA\nORIGIN\n        1 acgtacgt\n//\n"
        self.assertEqual(canonical_sequence(genbank), "ACGTACGT")

    def test_canonical_sequence_rotation_is_circular_origin_shift(self):
        self.assertEqual(canonical_sequence("ACGTAA", 2), "AAACGT")
        self.assertEqual(canonical_sequence("ACGTAA", 8), "AAACGT")
        self.assertEqual(canonical_sequence("ACGTAA", 0), "ACGTAA")

    def test_canonical_sequence_rejects_non_acgt(self):
        with self.assertRaisesRegex(ValueError, "N"):
            canonical_sequence("ACGTACGTN")

    def test_scan_enzyme_sites_finds_both_orientations(self):
        self.assertEqual(scan_enzyme_sites("GGTCTCAAAGAGACC", "GGTCTC"), [1, 10])
        self.assertEqual(scan_enzyme_sites("AAAA", "GGTCTC"), [])

    def test_verify_match_pending_and_rotation(self):
        sequence, profiles = self._profile()
        pending = verify_vector_sequence(profiles, "synthetic-vector", sequence)
        self.assertEqual(pending["digest_state"], "pending")
        self.assertEqual(pending["sites"], [21])
        self.assertEqual(pending["size_bp"], len(sequence))

        digest = hashlib.sha256(sequence.encode()).hexdigest()
        _, profiles = self._profile(digest=digest)
        matched = verify_vector_sequence(profiles, "synthetic-vector", sequence)
        self.assertEqual(matched["digest_state"], "match")
        self.assertEqual(matched["sha256"], digest)

        _, rotated_profiles = self._profile(rotation=2, digest=digest)
        depositor_frame = sequence[2:] + sequence[:2]
        self.assertEqual(verify_vector_sequence(rotated_profiles, "999999", depositor_frame)["sites"], [21])

    def test_verify_digest_and_site_mismatch(self):
        sequence, profiles = self._profile(digest="0" * 64)
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            verify_vector_sequence(profiles, "synthetic-vector", sequence)
        _, profiles = self._profile()
        with self.assertRaisesRegex(ValueError, "sites"):
            verify_vector_sequence(profiles, "synthetic-vector", "A" * len(sequence))
        with self.assertRaisesRegex(ValueError, "length"):
            verify_vector_sequence(profiles, "synthetic-vector", sequence + "AAAA")


class ThermoChecks(unittest.TestCase):
    def test_exact_dna_tm_benchmark(self):
        result = calculate_duplex_tm_c("GCTCGATGCTGCTGCTGCTG")
        self.assertEqual(result["polymer"], "dna_dna")
        self.assertEqual(result["tm_c"], 68.81)
        self.assertEqual(result["na_eq_mm"], 197.0)
        self.assertEqual(result["delta_g37_kcal"], -25.1)

    def test_assess_oligo_partner(self):
        result = calculate_duplex_tm_c("ACGTACGTAC")
        self.assertEqual(result["tm_c"], 34.21)


class GuideRouteChecks(unittest.TestCase):
    def test_u6_g_insertion_and_no_duplication(self):
        inserted = _design("sgRNA", locus=PCSK9, vector="pSpCas9(BB)-2A-Puro (PX459) V2.0")
        candidate = inserted["source_candidate"]
        self.assertTrue(inserted["verification"]["u6_g_prepended"])
        emitted = next(o["sequence_5to3"] for o in inserted["oligos"] if o["role"] == "spacer_top")
        self.assertEqual(emitted, "CACC" + "G" + candidate["protospacer"])

        no_dup = _design("sgRNA", locus=SRD5A2, vector="pSpCas9(BB)-2A-Puro (PX459) V2.0", candidate_index=1)
        candidate2 = no_dup["source_candidate"]
        spacer = next(o["sequence_5to3"] for o in no_dup["oligos"] if o["role"] == "spacer_top")
        self.assertEqual(spacer, "CACC" + candidate2["protospacer"])
        self.assertFalse(no_dup["verification"]["u6_g_prepended"])

    def test_full_synthetic_sgRNA_scaffold(self):
        report = _design("sgRNA", locus=B2M, vector="pU6-pegRNA-GG-acceptor")
        scaffold = load_vector_profiles()["scaffold"]["sequence_5to3"]
        synthetic = next(o for o in report["oligos"] if o["role"] == "synthetic_rna")
        self.assertTrue(synthetic["sequence_5to3"].endswith(scaffold.replace("T", "U")))
        self.assertTrue(synthetic["sequence_dna_5to3"].endswith(scaffold))
        self.assertNotIn("T", synthetic["sequence_5to3"])
        self.assertIn("T", synthetic["sequence_dna_5to3"])
        self.assertEqual(synthetic["scale"], "synthetic_rna")
        self.assertEqual(synthetic["purification"], "HPLC_RNaseFree")
        self.assertEqual(report["synthetic_rna"]["length_nt"], len(synthetic["sequence_5to3"]))

    def test_bbsi_sgrna_ligation_round_trip(self):
        report = _design("sgRNA", locus=B2M, vector="pSpCas9(BB)-2A-Puro (PX459) V2.0")
        ligation = report["ligation"]
        top = ligation["assembled_insert_top_5to3"]
        bottom = ligation["assembled_insert_bottom_5to3"]
        oriented = report["source_candidate"]["protospacer"]
        if not oriented.startswith(("G", "A")):
            oriented = "G" + oriented
        self.assertTrue(top.startswith("CACC" + oriented[:10]))
        self.assertTrue(report["oligos"][0]["sequence_5to3"].startswith("CACC"))
        self.assertTrue(report["oligos"][1]["sequence_5to3"].startswith("AAAC"))
        self.assertTrue(ligation["reconstruction_round_trip"])
        self.assertEqual(reverse_complement(bottom).endswith(ligation["vector_right_overhang"]), True)
        self.assertEqual(ligation["circular_size_bp"],
                         ligation["vector_size_bp"] + ligation["insert_length_bp"])
        self.assertTrue(all(j["paired"] for j in ligation["junctions"]))
        self.assertTrue(all(j["phosphate_carrier"] for j in ligation["junctions"]))

    def test_132777_pegrna_terminal_aaaa(self):
        report = _design("pegRNA", vector="pU6-pegRNA-GG-acceptor")
        bottom = next(o["sequence_5to3"] for o in report["oligos"] if o["role"] == "extension_bottom")
        final = report["ligation"]["junctions"][-1]
        self.assertTrue(bottom.startswith("AAAA"))
        self.assertEqual(final["expected_overhang"], "AAAA")
        self.assertEqual(final["actual_overhang"], "TTTT")
        by_role = {o["role"]: o for o in report["oligos"]}
        self.assertTrue(by_role["scaffold_top"]["five_prime_phosphate"])
        self.assertTrue(by_role["scaffold_bottom"]["five_prime_phosphate"])
        self.assertFalse(by_role["extension_top"]["five_prime_phosphate"])

    def test_174038_epegrna_cgcg_and_tevopreq1_no_aaaa(self):
        report = _design("epegRNA", vector="pU6-tevopreq1-GG-acceptor")
        extension = next(o["sequence_5to3"] for o in report["oligos"] if o["role"] == "extension_top")
        bottom = next(o["sequence_5to3"] for o in report["oligos"] if o["role"] == "extension_bottom")
        cand = report["source_candidate"]
        expected_ext = cand["extension_3p_sequence"] + cand["epeg_linker"]
        self.assertEqual(extension, "GTGC" + expected_ext)
        self.assertNotIn("CGCGGTTCTAT", extension)
        self.assertTrue(bottom.startswith("CGCG"))
        self.assertEqual(report["ligation"]["junctions"][-1]["actual_overhang"], "CGCG")
        self.assertNotEqual(report["ligation"]["junctions"][-1]["actual_overhang"], "AAAA")
        self.assertEqual(report["ligation"]["excised_stuffer_bp"], 825)
        self.assertFalse(report["ligation"]["circular_size_includes_unexcised_stuffer"])
        self.assertEqual(
            report["ligation"]["circular_size_bp"],
            report["ligation"]["vector_size_bp"] - 825 + report["ligation"]["insert_length_bp"],
        )
        # Verify cloned plasmid transcription matches synthetic_rna byte-for-byte
        # (strip leading CACC overhang, append 37-nt tevopreQ1 motif supplied by #174038)
        from baseevidence.prime_editing import EPEG_MOTIFS
        transcribed_dna = report["ligation"]["assembled_insert_top_5to3"][4:] + EPEG_MOTIFS["tevopreQ1"]
        synthetic = next(o for o in report["oligos"] if o["role"] == "synthetic_rna")
        self.assertEqual(transcribed_dna, synthetic["sequence_dna_5to3"])
        assembled = (report["ligation"]["assembled_insert_top_5to3"] +
                     report["vector_profile"]["right_overhang_5to3"] +
                     report["vector_profile"]["right_junction_context_top"])
        self.assertEqual(assembled.count("CGCGGTTCTATCTAG"), 1)
        self.assertIn("CGCGGUUCUAUCUAGUUACGCG", synthetic["sequence_5to3"])
        self.assertIn("U", synthetic["sequence_5to3"])

    def test_174038_pe3_nick_guides_routed_to_132777_not_174038(self):
        report = _design("epegRNA", vector="pU6-tevopreq1-GG-acceptor", include_pe3=True)
        self.assertTrue(report["pe3_guides"])
        self.assertEqual(report["order_route"]["pe3_vector"], "pU6-pegRNA-GG-acceptor")
        self.assertEqual(report["order_route"]["pe3_vector_addgene_id"], "132777")
        nick_bottoms = [o["sequence_5to3"] for o in report["oligos"] if o["role"] == "nick_scaffold_bottom"]
        self.assertTrue(nick_bottoms)
        for seq in nick_bottoms:
            self.assertTrue(seq.startswith("AAAA"))
            self.assertFalse(seq.startswith("CGCG"))

    def test_ligation_rejects_mismatched_interior_and_junction_enzyme_site(self):
        from baseevidence.oligo_design import _build_ligation
        profiles = load_vector_profiles()
        vector = profiles["vectors"]["pU6-pegRNA-GG-acceptor"]
        rule = _enzyme_rule(profiles, "BsaI")
        junctions = [
            {"left_part": "vector_left", "right_part": "spacer_top", "expected_overhang": "GGTG",
             "actual_overhang": "CACC", "paired": True, "phosphate_carrier": "vector_left",
             "phosphate_carrier_5prime_phosphate": True, "note": ""},
        ]
        # Interior mismatch: top has AAAA, bottom rc has CCCC
        with self.assertRaisesRegex(ValueError, "Watson-Crick complementary"):
            _build_ligation(
                parts=[{"name": "spacer", "top": "CACCAAAA", "bottom": "AAAAGGGG"}],
                junctions=junctions, vector=vector, right_overhang="TTTT", rule=rule,
            )
        # Newly created BsaI site across extension/vector-right junction on #174038:
        # insert ending with GGTCT + right_overhang CGCG -> GGTCTC!
        vec174 = profiles["vectors"]["pU6-tevopreq1-GG-acceptor"]
        insert_body = "AAAAAAAAAAAAAAAAAGGTCT"
        with self.assertRaisesRegex(ValueError, "unintended BsaI site"):
            _build_ligation(
                parts=[{"name": "spacer", "top": "CACC" + insert_body,
                        "bottom": "CGCG" + reverse_complement(insert_body)}],
                junctions=junctions, vector=vec174, right_overhang="CGCG", rule=rule,
            )

    def test_twinpe_emits_a_and_b(self):
        report = design_guide_oligos(
            LONG_LOCUS["starting_sequence"], guide_type="twinPE",
            vector_profile="pU6-tevopreq1-GG-acceptor",
            edit_start=200, edit_end=220, payload="", include_pe3=True,
        )
        self.assertEqual(report["ligation"]["kind"], "twinPE_two_vector_inserts")
        self.assertEqual([item["side"] for item in report["ligation"]["inserts"]], ["pegRNA_A", "pegRNA_B"])
        names = [o["name"] for o in report["oligos"]]
        self.assertTrue(any(name.startswith("pegRNA_A_spacer_top") for name in names))
        self.assertTrue(any(name.startswith("pegRNA_B_spacer_bottom") for name in names))
        for item in report["ligation"]["inserts"]:
            side = item["side"]
            extension_top = next(o["sequence_5to3"] for o in report["oligos"]
                                 if o["name"] == f"{side}_extension_top")
            synthetic = next(o["sequence_5to3"] for o in report["oligos"]
                             if o["name"] == f"{side}_synthetic_rna")
            self.assertNotIn("CGCGGTTCTAT", extension_top)
            self.assertIn("CGCGGUUCUAUCUAGUUACGCG", synthetic)
            self.assertIn("U", synthetic)

    def test_pe3_nicks_are_separate_two_part_sets(self):
        report = _design("pegRNA", include_pe3=True)
        nick_roles = [o["role"] for o in report["oligos"] if o["role"].startswith("nick_")]
        self.assertTrue(nick_roles)
        self.assertTrue(set(nick_roles) <= {"nick_spacer_top", "nick_spacer_bottom",
                                            "nick_scaffold_top", "nick_scaffold_bottom"})
        self.assertFalse(any("extension" in role for role in nick_roles))
        self.assertLessEqual(len(report["pe3_guides"]), 2)

    def test_reverse_strand_reverses_only_the_spacer(self):
        report = _design("pegRNA", locus=PCSK9, vector="pU6-pegRNA-GG-acceptor")
        candidate = report["source_candidate"]
        self.assertEqual(report["strand"], "-")
        spacer = next(o["sequence_5to3"] for o in report["oligos"] if o["role"] == "spacer_top")
        expected = ("CACC" + ("G" if candidate["protospacer"][0] not in "GA" else "") +
                    candidate["protospacer"] + "GTTTT")
        self.assertEqual(spacer, expected)
        self.assertNotEqual(spacer, "CACC" + reverse_complement(candidate["protospacer"]))
        scaffold = load_vector_profiles()["scaffold"]
        scaffold_top = next(o["sequence_5to3"] for o in report["oligos"] if o["role"] == "scaffold_top")
        self.assertEqual(scaffold_top, scaffold["scaffold_top_sequence_5to3"])

    def test_minus_strand_synthetic_guide_is_guide_orientation(self):
        report = _design("sgRNA", locus=PCSK9, vector="pSpCas9(BB)-2A-Puro (PX459) V2.0")
        candidate = report["source_candidate"]
        self.assertEqual(report["strand"], "-")
        synthetic = next(o for o in report["oligos"] if o["role"] == "synthetic_rna")
        scaffold = load_vector_profiles()["scaffold"]["sequence_5to3"]
        spacer = candidate["protospacer"]
        if not spacer.startswith(("G", "A")):
            spacer = "G" + spacer
        self.assertEqual(synthetic["sequence_dna_5to3"], spacer + scaffold)

    def test_132777_sgrna_two_part_scaffold_round_trip(self):
        report = _design("sgRNA", locus=B2M, vector="pU6-pegRNA-GG-acceptor")
        roles = [o["role"] for o in report["oligos"]]
        self.assertIn("scaffold_top", roles)
        self.assertIn("scaffold_bottom", roles)
        scaffold = load_vector_profiles()["scaffold"]
        by_role = {o["role"]: o for o in report["oligos"]}
        self.assertEqual(by_role["scaffold_top"]["sequence_5to3"],
                         "AGAG" + scaffold["sequence_5to3"][9:76])
        self.assertEqual(by_role["scaffold_bottom"]["sequence_5to3"],
                         "AAAA" + scaffold["scaffold_bottom_sequence_5to3"])
        self.assertTrue(by_role["scaffold_top"]["five_prime_phosphate"])
        self.assertTrue(by_role["scaffold_bottom"]["five_prime_phosphate"])
        ligation = report["ligation"]
        self.assertTrue(ligation["reconstruction_round_trip"])
        self.assertEqual(ligation["junctions"][-1]["actual_overhang"], "TTTT")
        self.assertGreater(ligation["insert_length_bp"], 76)
        self.assertEqual(ligation["excised_stuffer_bp"], 825)
        self.assertFalse(ligation["circular_size_includes_unexcised_stuffer"])
        self.assertEqual(ligation["circular_size_bp"],
                         ligation["vector_size_bp"] - 825 + ligation["insert_length_bp"])
        self.assertLessEqual(ligation["insert_length_bp"],
                             len(by_role["spacer_top"]["sequence_5to3"]) + 80)

    def test_all_enzyme_and_vector_routes(self):
        routes = [
            ("sgRNA", B2M, "pU6-pegRNA-GG-acceptor", "BsaI"),
            ("sgRNA", B2M, "pSpCas9(BB)-2A-Puro (PX459) V2.0", "BbsI"),
            ("sgRNA", B2M, "lentiCRISPR v2", "BsmBI"),
            ("pegRNA", HBB, "pU6-pegRNA-GG-acceptor", "BsaI"),
            ("epegRNA", HBB, "pU6-tevopreq1-GG-acceptor", "BsaI"),
        ]
        for guide_type, locus, vector, enzyme in routes:
            report = _design(guide_type, locus=locus, vector=vector)
            self.assertEqual(report["vector_profile"]["enzyme"], enzyme)
            self.assertTrue(report["verification"]["all_junctions_paired"])

    def test_internal_site_and_tttt_rejected(self):
        rule = _enzyme_rule(load_vector_profiles(), "BsaI")
        with self.assertRaisesRegex(ValueError, "cloning site"):
            _validate_spacer("GGTCTCAAAAAAAAAAAA", "BsaI", rule)
        with self.assertRaisesRegex(ValueError, "TTTT"):
            _validate_spacer("CAAAAATTTTAAAAAAAAAA", "BsaI", rule)

    def test_internal_site_and_tttt_rejected_end_to_end(self):
        with self.assertRaisesRegex(ValueError, "cloning site"):
            design_guide_oligos(
                "GGTCTCAAAAAAAAAAAAAATGG", guide_type="sgRNA",
                vector_profile="pU6-pegRNA-GG-acceptor", target_position=6, alt="T",
            )
        with self.assertRaisesRegex(ValueError, "TTTT"):
            design_guide_oligos(
                "CAAAAATTTTAAAAAAAAAATGG", guide_type="sgRNA",
                vector_profile="pU6-pegRNA-GG-acceptor", target_position=5, alt="T",
            )

    def test_extension_tttt_rejected(self):
        rule = _enzyme_rule(load_vector_profiles(), "BsaI")
        with self.assertRaisesRegex(ValueError, "TTTT"):
            _validate_extension("ACGTTTTACGT", "BsaI", rule)

    def test_parameter_rejections(self):
        with self.assertRaises(ValueError):
            design_guide_oligos("ACGTN" * 5, guide_type="sgRNA",
                                vector_profile="pU6-pegRNA-GG-acceptor",
                                target_position=1, alt="A")
        with self.assertRaises(ValueError):
            _design("sgRNA", alt="N")
        with self.assertRaises(ValueError):
            _design("pegRNA", vector="lentiCRISPR v2")
        with self.assertRaises(ValueError):
            _design("sgRNA", candidate_index=-1)

    def test_scale_purification_and_phosphate_flags(self):
        report = _design("pegRNA")
        by_role = {o["role"]: o for o in report["oligos"]}
        self.assertEqual(by_role["spacer_top"]["scale"], "25nmol")
        self.assertEqual(by_role["spacer_top"]["purification"], "desalted")
        self.assertFalse(by_role["spacer_top"]["five_prime_phosphate"])
        self.assertEqual(by_role["scaffold_top"]["scale"], "100nmol")
        self.assertEqual(by_role["scaffold_top"]["purification"], "PAGE_5Phos")
        self.assertTrue(by_role["scaffold_top"]["five_prime_phosphate"])
        self.assertEqual(by_role["synthetic_rna"]["scale"], "synthetic_rna")
        self.assertEqual(by_role["synthetic_rna"]["purification"], "HPLC_RNaseFree")


class PrimerChecks(unittest.TestCase):
    def test_241_bp_standard_product(self):
        seq = LONG_LOCUS["starting_sequence"][:241]
        report = design_amplicon_primers(seq, edit_start=120, edit_end=121)
        self.assertFalse(report["compact_window_mode"])
        self.assertTrue(report["pairs"])
        lengths = [pair["product_length_bp"] for pair in report["pairs"]]
        self.assertTrue(all(180 <= length <= 280 for length in lengths))
        self.assertGreaterEqual(report["pairs"][0]["edit_clearance_min_bp"], 40)

    def test_121_bp_auto_compact_and_warning(self):
        report = design_amplicon_primers(HBB["starting_sequence"], edit_start=60, edit_end=61)
        self.assertTrue(report["compact_window_mode"])
        self.assertTrue(any("compact_window_mode" in warning for warning in report["warnings"]))
        self.assertTrue(report["pairs"])
        self.assertGreaterEqual(report["pairs"][0]["product_length_bp"], 100)
        self.assertEqual(report["pairs"][0]["product_span_1based"][0], 1)

    def test_left_clearance_never_overlaps_edit_start_and_compact_false_is_honored(self):
        # Explicit compact_window_mode=False on a 121-bp template must NOT fall back to compact pairs
        strict = design_amplicon_primers(HBB["starting_sequence"], edit_start=60, edit_end=61, compact_window_mode=False)
        self.assertFalse(strict["compact_window_mode"])
        self.assertEqual(strict["pairs"], [])
        self.assertTrue(any("No primer pair" in w for w in strict["warnings"]))

        # Compact mode with tight left boundary: forward primer must end strictly before edit_start
        # (forward.end_1based <= edit_start - 1) and left_clearance_bp == edit_start - 1 - end_1based >= 0
        seq = HBB["starting_sequence"]
        tight = design_amplicon_primers(seq, edit_start=20, edit_end=21, compact_window_mode=True)
        for pair in tight["pairs"]:
            self.assertLessEqual(pair["forward"]["end_1based"], 19)
            self.assertEqual(pair["left_clearance_bp"], 20 - 1 - pair["forward"]["end_1based"])
            self.assertGreaterEqual(pair["left_clearance_bp"], 0)
            self.assertGreaterEqual(pair["reverse"]["start_1based"], 22)
            self.assertEqual(pair["right_clearance_bp"], pair["reverse"]["start_1based"] - 1 - 21)
            self.assertGreaterEqual(pair["right_clearance_bp"], 0)

        # Standard mode exact clearance formula check
        seq241 = LONG_LOCUS["starting_sequence"][:241]
        std = design_amplicon_primers(seq241, edit_start=120, edit_end=121)
        for pair in std["pairs"]:
            self.assertEqual(pair["left_clearance_bp"], 120 - 1 - pair["forward"]["end_1based"])
            self.assertEqual(pair["right_clearance_bp"], pair["reverse"]["start_1based"] - 1 - 121)
            self.assertGreaterEqual(pair["left_clearance_bp"], 40)
            self.assertGreaterEqual(pair["right_clearance_bp"], 40)


class CsvChecks(unittest.TestCase):
    def test_synthetic_rna_csv_uses_rna_alphabet(self):
        design = {
            "oligos": [{
                "name": "synthetic_rna",
                "sequence_5to3": "ACGU",
                "sequence_rna_5to3": "ACGU",
                "sequence_dna_5to3": "ACGT",
                "scale": "synthetic_rna",
                "purification": "HPLC_RNaseFree",
                "role": "synthetic_rna",
                "length_nt": 4,
                "tm_c": 10.0,
                "gc_pct": 50.0,
                "notes": "rna",
            }],
            "order_route": {"vector": "v", "enzyme": "BsaI", "strategy": "route"},
        }
        rows = list(csv.reader(io.StringIO(format_oligo_order_csv(design))))
        self.assertEqual(rows[1][1], "ACGU")

    def test_header_crlf_and_quoting(self):
        design = {
            "oligos": [{
                "name": "spacer_top",
                "sequence_5to3": "CACCACGT",
                "scale": "25nmol",
                "purification": "desalted",
                "role": "spacer_top",
                "length_nt": 8,
                "tm_c": 30.0,
                "gc_pct": 50.0,
                "notes": 'has, comma and "quote"',
            }],
            "order_route": {"vector": "v", "enzyme": "BsaI", "strategy": "route"},
        }
        text = format_oligo_order_csv(design)
        self.assertTrue(text.startswith(",".join(CSV_COLUMNS) + "\r\n"))
        self.assertIn('"has, comma and ""quote""; vendor=IDT; vector=v; enzyme=BsaI; route=route"', text)
        self.assertEqual(text.count("\n"), text.count("\r\n"))
        rows = list(csv.reader(io.StringIO(text)))
        self.assertEqual(rows[0], list(CSV_COLUMNS))
        self.assertEqual(rows[1][4], "spacer_top")


class CliChecks(unittest.TestCase):
    def test_verify_vector_sequence_cli(self):
        gbk = Path(__file__).resolve().parents[1] / "data/datasets/addgene_132777/raw/132777.gbk"
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            self.assertEqual(main(["verify-vector-sequence", "--vector", "132777", "--seq", str(gbk)]), 0)
        report = json.loads(stdout.getvalue())
        self.assertEqual(report["digest_state"], "match")
        self.assertEqual(report["sites"], [496, 1309])

        raw = gbk.read_text(encoding="utf-8")
        mutated = raw.replace("ctccctatca", "gtccctatca", 1)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "mutated.gbk"
            path.write_text(mutated)
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                self.assertEqual(main(["verify-vector-sequence", "--vector", "132777", "--seq", str(path)]), 1)
            self.assertEqual(json.loads(stdout.getvalue())["status"], "error")

    def test_json_and_csv_export_and_append_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            json_path = Path(tmp) / "design.json"
            csv_path = Path(tmp) / "order.csv"
            argv = [
                "design-oligos", "--locus", "hbb-e6v-rs334", "--mode", "guide",
                "--guide-type", "epegRNA", "--out", str(json_path), "--csv-out", str(csv_path),
            ]
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                self.assertEqual(main(argv), 0)
            report = json.loads(stdout.getvalue())
            self.assertEqual(report["schema_id"], "baseevidence-oligo-design/1")
            self.assertTrue(json_path.exists())
            raw = csv_path.read_bytes()
            header = raw.split(b"\r\n")[0].decode()
            self.assertEqual(header, ",".join(CSV_COLUMNS))
            self.assertEqual(raw.count(b"\n"), raw.count(b"\r\n"))
            self.assertNotIn(b"null", raw.lower())

            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):
                    main(argv)

    def test_design_oligos_cli_all_26_loci_primer_mode_and_mpknot_vector_selection(self):
        from baseevidence.site_analysis import load_loci
        # All 26 curated loci must succeed in --mode primer (null twinpe_edit_start fallback)
        for loc in load_loci():
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = main(["design-oligos", "--locus", loc["id"], "--mode", "primer"])
            self.assertEqual(code, 0, loc["id"])
            report = json.loads(stdout.getvalue())
            self.assertEqual(report["schema_id"], "baseevidence-oligo-primers/1", loc["id"])

        # Auto-compact warning appears when --compact-window-mode is omitted (default None) on 121-bp HBB
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            self.assertEqual(main(["design-oligos", "--locus", "hbb-e6v-rs334", "--mode", "primer"]), 0)
        hbb_primer = json.loads(stdout.getvalue())
        self.assertTrue(hbb_primer["compact_window_mode"])
        self.assertTrue(any("auto-enabled" in w for w in hbb_primer["warnings"]))

        # --no-compact-window-mode strictly enforces standard window and returns 0 pairs on 121-bp HBB
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            self.assertEqual(
                main(["design-oligos", "--locus", "hbb-e6v-rs334", "--mode", "primer", "--no-compact-window-mode"]), 0
            )
        hbb_strict = json.loads(stdout.getvalue())
        self.assertFalse(hbb_strict["compact_window_mode"])
        self.assertEqual(hbb_strict["pairs"], [])

        # --epeg-motif mpknot automatically routes to #132777 instead of failing on #174038
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            self.assertEqual(
                main(["design-oligos", "--locus", "hbb-e6v-rs334", "--mode", "all",
                      "--guide-type", "epegRNA", "--epeg-motif", "mpknot"]), 0
            )
        mp_report = json.loads(stdout.getvalue())
        self.assertEqual(mp_report["guide"]["vector_profile"]["addgene_id"], "132777")
        self.assertEqual(mp_report["guide"]["inputs"]["epeg_motif"], "mpknot")
        self.assertTrue(mp_report["primers"]["pairs"])

        # Explicit --vector 132777 override works for epegRNA tevopreQ1
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            self.assertEqual(
                main(["design-oligos", "--locus", "hbb-e6v-rs334", "--mode", "guide",
                      "--guide-type", "epegRNA", "--vector", "132777"]), 0
            )
        override_report = json.loads(stdout.getvalue())
        self.assertEqual(override_report["vector_profile"]["addgene_id"], "132777")


if __name__ == "__main__":
    unittest.main()
