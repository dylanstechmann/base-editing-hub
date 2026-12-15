"""In-silico bench-ready guide, synthetic-RNA, and amplicon-primer design.

All outputs are in-silico and order-ready: every emitted oligo carries an
explicit strand, scale, purification, phosphate flag, and deterministic
ligation reconstruction. No locus or literature data is added here.
"""

from __future__ import annotations

import hashlib
import io
import json
import re
from pathlib import Path
from typing import Any, Sequence

from baseevidence.prime_editing import EPEG_MOTIFS, analyze_prime_site
from baseevidence.site_analysis import (
    EDITOR_PRESETS,
    _normalize_sequence,
    analyze_site,
    reverse_complement,
)
from baseevidence.thermo import (
    _longest_homopolymer,
    _round_to,
    best_three_prime_cross_dimer,
    best_three_prime_self_dimer,
)
from baseevidence.thermo import assess_oligo as _thermo_assess_oligo
from baseevidence.thermo import calculate_duplex_tm_c as _thermo_tm
from baseevidence.twinpe import analyze_twinpe

SCHEMA_ID = "baseevidence-oligo-design/1"
PROFILE_SCHEMA_ID = "baseevidence-oligo-vector-profiles/2"
DEFAULT_PROFILE_PATH = Path(__file__).resolve().parents[2] / "data" / "oligo_vector_profiles.json"

GUIDE_TYPES = ("sgRNA", "pegRNA", "epegRNA", "twinPE")
ROLES = (
    "spacer_top",
    "spacer_bottom",
    "scaffold_top",
    "scaffold_bottom",
    "extension_top",
    "extension_bottom",
    "nick_spacer_top",
    "nick_spacer_bottom",
    "nick_scaffold_top",
    "nick_scaffold_bottom",
    "synthetic_rna",
    "primer_forward",
    "primer_reverse",
)
ENZYMES = ("BsaI", "BbsI", "BsmBI")
CSV_COLUMNS = (
    "Name",
    "Sequence_5to3",
    "Scale",
    "Purification",
    "Role",
    "Length_nt",
    "Tm_C",
    "GC_pct",
    "Notes",
)
PRIMER_MIN_NT = 18
PRIMER_MAX_NT = 25
PRIMER_GC_MIN = 35.0
PRIMER_GC_MAX = 65.0
PRIMER_MAX_HOMOPOLYMER = 5
PRIMER_TARGET_TM_C = 60.0
PRIMER_STANDARD_MIN_BP = 180
PRIMER_STANDARD_MAX_BP = 280
PRIMER_MIN_CLEARANCE_BP = 40


# ---------------------------------------------------------------------------
# Public thermodynamics contracts


def calculate_duplex_tm_c(
    sequence: str,
    *,
    na_mm: float = 50,
    mg_mm: float = 1.5,
    dntp_mm: float = 0.0,
    k_mm: float = 0.0,
    tris_mm: float = 0.0,
    oligo_each_nm: float = 250,
) -> dict[str, Any]:
    """DNA:DNA nearest-neighbour duplex Tm under the shipped salt model."""
    return _thermo_tm(
        sequence,
        polymer="dna_dna",
        na_mm=na_mm,
        mg_mm=mg_mm,
        dntp_mm=dntp_mm,
        k_mm=k_mm,
        tris_mm=tris_mm,
        oligo_each_nm=oligo_each_nm,
    )


def assess_oligo(sequence: str, *, partner: str | None = None) -> dict[str, Any]:
    """Sequence-quality, Tm, homopolymer, hairpin, and dimer assessment."""
    return _thermo_assess_oligo(sequence, partner=partner)


# ---------------------------------------------------------------------------
# Vector-profile loading and validation


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _is_dna(sequence: str, allow_empty: bool = False) -> bool:
    if not isinstance(sequence, str):
        return False
    return (allow_empty or sequence != "") and all(base in "ACGT" for base in sequence)


def _validate_site_block(vector_name: str, vector: dict[str, Any], size_bp: int) -> None:
    sites = vector.get("bsai_sites_1based")
    _require(isinstance(sites, list) and sites,
             f"Vector {vector_name} bsai_sites_1based must be a non-empty list")
    _require(len(sites) == vector.get("bsai_site_count"),
             f"Vector {vector_name} bsai_site_count does not match bsai_sites_1based")
    _require(vector.get("extra_bsai_sites") == (len(sites) > 2),
             f"Vector {vector_name} extra_bsai_sites is inconsistent with the site table")
    previous = 0
    for site in sites:
        _require(isinstance(site, dict), f"Vector {vector_name} has a malformed BsaI site entry")
        start = site.get("start")
        _require(type(start) is int and start > previous,
                 f"Vector {vector_name} BsaI sites must be strictly ascending 1-based starts")
        _require(1 <= start <= size_bp,
                 f"Vector {vector_name} BsaI start {start} is outside 1..{size_bp}")
        recognition = site.get("recognition")
        _require(recognition in ("GGTCTC", "GAGACC"),
                 f"Vector {vector_name} BsaI recognition must be GGTCTC or GAGACC")
        expected_top_cut = start + 6 if recognition == "GGTCTC" else start - 6
        _require(site.get("top_cut") == expected_top_cut,
                 f"Vector {vector_name} BsaI top_cut must be {expected_top_cut} for {recognition} at {start}")
        _require(site.get("bottom_cut") == expected_top_cut + 4,
                 f"Vector {vector_name} BsaI bottom_cut must be {expected_top_cut + 4}")
        previous = start


def _validate_profile_document(document: dict[str, Any]) -> None:
    _require(isinstance(document, dict), "Vector profile document must be a JSON object")
    _require(document.get("schema_id") == PROFILE_SCHEMA_ID,
             f"Vector profile schema_id must be {PROFILE_SCHEMA_ID}")
    _require(document.get("in_silico_only") is True, "Vector profiles must declare in_silico_only: true")
    access_note = document.get("access_note")
    _require(isinstance(access_note, str) and
             any(marker in access_note.lower() for marker in ("login", "portal", "api", "token")),
             "Vector profile access_note must record the Addgene login/portal/API/token gate")

    rules = document.get("enzyme_rules")
    _require(isinstance(rules, dict), "Vector profiles need enzyme_rules")
    for enzyme in ENZYMES:
        rule = rules.get(enzyme)
        _require(isinstance(rule, dict), f"Missing enzyme rule for {enzyme}")
        _require(rule.get("recognition_5to3") in ("GGTCTC", "GAAGAC", "CGTCTC"),
                 f"Bad recognition sequence for {enzyme}")
        _require(reverse_complement(rule["recognition_5to3"]) == rule.get("reverse_recognition_5to3"),
                 f"Reverse recognition mismatch for {enzyme}")
        _require(rule.get("cut_offset_top_bottom") in ("1/5", "2/6"), f"Bad cut offset for {enzyme}")
        _require(rule.get("overhang_length_nt") == 4, f"Bad overhang length for {enzyme}")
        _require(rule.get("overhang_end") == "5prime", f"Bad overhang end for {enzyme}")
        _require(isinstance(rule.get("source"), str) and rule["source"].startswith("https://"),
                 f"Missing source URL for {enzyme}")

    scaffold = document.get("scaffold")
    _require(isinstance(scaffold, dict), "Vector profiles need a scaffold record")
    scaffold_seq = scaffold.get("sequence_5to3")
    _require(isinstance(scaffold_seq, str) and len(scaffold_seq) == 76 and _is_dna(scaffold_seq),
             "Scaffold sequence must be 76 nt ACGT")
    _require(scaffold.get("length_nt") == 76, "Scaffold length_nt must be 76")
    _require(scaffold.get("spacer_side_flank_5to3") == scaffold_seq[:5],
             "Scaffold flank must match scaffold positions 1-5")
    _require(scaffold.get("scaffold_left_overhang_5to3") == "AGAG",
             "Scaffold left overhang must be AGAG")
    _require(scaffold.get("scaffold_right_overhang_5to3") == "GCAC",
             "Scaffold right overhang must be GCAC")
    _require(scaffold.get("scaffold_top_sequence_5to3") == scaffold_seq[5:72],
             "Scaffold top must equal positions 6-72")
    expected_bottom = "GCAC" + reverse_complement(scaffold_seq[9:72])
    _require(scaffold.get("scaffold_bottom_sequence_5to3") == expected_bottom,
             "Scaffold bottom must equal GCAC plus reverse complement of positions 10-72")

    chains = document.get("overhang_chain")
    _require(isinstance(chains, dict) and isinstance(chains.get("pairing"), list),
             "Vector profiles need overhang_chain pairing")
    _require(any("GGTG" in item for item in chains["pairing"]),
             "Overhang chain must record the verified GGTG vector-left overhang")

    phospho = document.get("phosphorylation_rules")
    _require(isinstance(phospho, dict), "Vector profiles need phosphorylation_rules")
    _require(phospho.get("phosphorylate") == ["scaffold_top", "scaffold_bottom"],
             "Only scaffold parts may be 5prime-phosphorylated")
    _require(phospho.get("not_phosphorylated") == ["spacer_top", "spacer_bottom", "extension_top", "extension_bottom"],
             "Spacer and extension parts must be unphosphorylated")

    purification = document.get("purification_rules")
    _require(isinstance(purification, dict), "Vector profiles need purification_rules")
    _require(purification.get("short_parts") == "desalted", "Short parts must be desalted")
    _require(purification.get("scaffold_parts") == "PAGE_5Phos", "Scaffold parts must use PAGE_5Phos")
    _require(purification.get("synthetic_rna") == "HPLC_RNaseFree",
             "Synthetic RNA must use HPLC_RNaseFree")

    vectors = document.get("vectors")
    _require(isinstance(vectors, dict) and len(vectors) >= 5, "Vector profiles need at least five vectors")
    seen_ids: set[str] = set()
    for name, vector in vectors.items():
        _require(isinstance(vector, dict), f"Vector {name} must be an object")
        addgene_id = vector.get("addgene_id")
        _require(isinstance(addgene_id, str) and addgene_id.isdigit(), f"Vector {name} needs a numeric Addgene ID")
        _require(addgene_id not in seen_ids, f"Duplicate Addgene ID {addgene_id}")
        seen_ids.add(addgene_id)
        _require(isinstance(vector.get("accession_alias"), str) and addgene_id in vector["accession_alias"],
                 f"Vector {name} needs its accession alias")
        enzyme = vector.get("cloning_enzyme")
        _require(isinstance(enzyme, str) and
                 (enzyme in ENZYMES or enzyme.startswith("none for guide")),
                 f"Vector {name} has an unknown cloning enzyme")
        if enzyme in ENZYMES:
            _require(type(vector.get("size_bp")) is int and vector["size_bp"] > 0,
                     f"Vector {name} needs a positive size_bp")
            _require(_is_dna(vector.get("left_overhang_5to3", "")) and
                     len(vector["left_overhang_5to3"]) == 4,
                     f"Vector {name} needs a 4-nt left overhang")
            _require(_is_dna(vector.get("right_overhang_5to3", "")) and
                     len(vector["right_overhang_5to3"]) == 4,
                     f"Vector {name} needs a 4-nt right overhang")
            _require(_is_dna(vector.get("left_junction_context_top", "")) and
                     len(vector["left_junction_context_top"]) == 12,
                     f"Vector {name} needs a 12-nt left junction context")
            _require(_is_dna(vector.get("right_junction_context_top", "")) and
                     len(vector["right_junction_context_top"]) == 12,
                     f"Vector {name} needs a 12-nt right junction context")
            vector["_left_overhang"] = vector["left_overhang_5to3"]
        _require(isinstance(vector.get("verified"), str) and vector["verified"],
                 f"Vector {name} needs a verification note")
        if "verified_sequence_sha256" in vector:
            digest = vector["verified_sequence_sha256"]
            _require(isinstance(digest, str) and len(digest) == 64 and
                     all(ch in "0123456789abcdef" for ch in digest),
                     f"Vector {name} has a malformed SHA-256")
        if "bsai_sites_1based" in vector:
            size_bp = vector.get("size_bp")
            _require(type(size_bp) is int and size_bp > 0,
                     f"Vector {name} needs a positive size_bp for its BsaI site table")
            _validate_site_block(name, vector, size_bp)
        excised_stuffer = vector.get("excised_stuffer_bp")
        if excised_stuffer is not None:
            size_bp = vector.get("size_bp")
            _require(type(excised_stuffer) is int and 0 <= excised_stuffer < size_bp,
                     f"Vector {name} excised_stuffer_bp must be an integer in 0..size_bp-1")
            if "bsai_sites_1based" in vector and len(vector["bsai_sites_1based"]) == 2:
                expected_stuffer = vector["bsai_sites_1based"][1]["top_cut"] - vector["bsai_sites_1based"][0]["top_cut"]
                _require(excised_stuffer == expected_stuffer,
                         f"Vector {name} excised_stuffer_bp {excised_stuffer} does not match BsaI cut span {expected_stuffer}")
        canonical_digest = vector.get("sequence_canonical_sha256")
        if canonical_digest is not None:
            _require(isinstance(canonical_digest, str) and len(canonical_digest) == 64 and
                     all(ch in "0123456789abcdef" for ch in canonical_digest),
                     f"Vector {name} has a malformed sequence_canonical_sha256")
        rotation = vector.get("depositor_to_map_rotation_bp")
        _require(rotation is None or (type(rotation) is int and rotation >= 0),
                 f"Vector {name} has a bad depositor_to_map_rotation_bp")

    for name, vector in vectors.items():
        addgene_id = vector.get("addgene_id")
        if addgene_id == "132777":
            _require(vector.get("extension_bottom_overhang_5to3") == "AAAA",
                     "#132777 must use the AAAA extension-bottom overhang")
            _require(vector.get("right_overhang_5to3") == "TTTT",
                     "#132777 must keep the TTTT scaffold-terminal overhang")
        if addgene_id == "174038":
            _require(vector.get("extension_bottom_overhang_5to3") == "CGCG",
                     "#174038 must use the CGCG extension-bottom overhang")
            _require(vector.get("right_overhang_5to3") == "CGCG",
                     "#174038 must use the CGCG vector-right overhang")
            _require(isinstance(vector.get("aaa_reuse_rule"), str) and
                     "AAAA" in vector["aaa_reuse_rule"].upper(),
                     "#174038 keeps the AAAA-reuse rule")


def load_vector_profiles(path: str | Path | None = None) -> dict[str, Any]:
    """Load and fail-closed validate the shipped vector profile JSON."""
    profile_path = Path(path) if path is not None else DEFAULT_PROFILE_PATH
    _require(profile_path.is_file(), f"Vector profile file not found: {profile_path}")
    raw = profile_path.read_bytes()
    try:
        document = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Vector profile JSON cannot be parsed: {profile_path}") from exc
    _validate_profile_document(document)
    document["_path"] = str(profile_path)
    document["_sha256"] = hashlib.sha256(raw).hexdigest()
    return document


def _select_vector(profiles: dict[str, Any], vector_profile: str | dict[str, Any]) -> tuple[str, dict[str, Any]]:
    _require(isinstance(profiles, dict) and isinstance(profiles.get("vectors"), dict),
             "Loaded vector profiles are required")
    if isinstance(vector_profile, str):
        if vector_profile in profiles["vectors"]:
            return vector_profile, profiles["vectors"][vector_profile]
        for name, vector in profiles["vectors"].items():
            if vector.get("addgene_id") == vector_profile:
                return name, vector
        raise ValueError(f"Unknown vector profile '{vector_profile}'")
    if isinstance(vector_profile, dict):
        if "vectors" in vector_profile:
            raise ValueError("Pass a vector key or a single vector object, not the whole profile document")
        addgene_id = vector_profile.get("addgene_id")
        for name, vector in profiles["vectors"].items():
            if vector is vector_profile:
                return name, vector
            if vector.get("addgene_id") == addgene_id:
                return name, vector_profile
    raise ValueError("vector_profile must be a profile key, Addgene ID, or loaded profile object")


def _enzyme_rule(profiles: dict[str, Any], enzyme: str) -> dict[str, Any]:
    rule = profiles.get("enzyme_rules", {}).get(enzyme)
    _require(isinstance(rule, dict), f"No enzyme rule for {enzyme}")
    pattern = rule["recognition_5to3"]
    # GGTCTC caches the forward/reverse pair already reversed; do not double-reverse.
    rev = reverse_complement(pattern)
    return {"recognition": pattern, "reverse": rev, "cut": rule["cut_offset_top_bottom"]}


# ---------------------------------------------------------------------------
# Vector sequence verification


def canonical_sequence(raw_text: str, rotation_bp: int = 0) -> str:
    """Normalize a FASTA/GenBank/plain dump to uppercase ACGT in the public map frame.

    Headers, whitespace, digits, and GenBank ``//`` terminators are stripped.
    A non-zero rotation moves the origin ``rotation_bp`` bases left along the
    circular map, so a base at 1-based depositor position p lands at map
    position p + rotation_bp instead of p - rotation_bp.
    """
    _require(isinstance(raw_text, str), "Sequence text must be a string")
    _require(type(rotation_bp) is int and rotation_bp >= 0,
             "rotation_bp must be a non-negative integer")
    origin = re.search(r"(?im)^ORIGIN\b", raw_text)
    if origin is not None:
        body = raw_text[origin.end():].split("//", 1)[0]
        data_lines = [body]
    else:
        data_lines = [line for line in raw_text.splitlines()
                      if line.strip() and not line.strip().startswith((">", ";"))]
    sequence = "".join(
        char for line in data_lines for char in line
        if not char.isspace() and not char.isdigit()
    ).upper()
    _require(bool(sequence), "Sequence text contains no bases")
    for char in sequence:
        if char not in "ACGT":
            raise ValueError(f"Sequence contains a non-ACGT character: {char}")
    if rotation_bp:
        rotation_bp %= len(sequence)
        if rotation_bp:
            sequence = sequence[-rotation_bp:] + sequence[:-rotation_bp]
    return sequence


def scan_enzyme_sites(sequence: str, recognition: str) -> list[int]:
    """Return sorted 1-based starts of the recognition and its reverse complement."""
    _require(_is_dna(sequence), "sequence must contain only A/C/G/T")
    _require(isinstance(recognition, str) and 4 <= len(recognition) <= 8 and _is_dna(recognition),
             "recognition must be a short ACGT motif")
    starts: set[int] = set()
    for pattern in {recognition, reverse_complement(recognition)}:
        offset = sequence.find(pattern)
        while offset != -1:
            starts.add(offset + 1)
            offset = sequence.find(pattern, offset + 1)
    return sorted(starts)


def verify_vector_sequence(profiles: dict[str, Any], vector_name: str, sequence_text: str) -> dict[str, Any]:
    """Check a fetched vector sequence against the pinned BsaI site table and digest."""
    name, vector = _select_vector(profiles, vector_name)
    sites = vector.get("bsai_sites_1based")
    _require(isinstance(sites, list) and sites, f"Vector {name} has no pinned BsaI site table")
    size_bp = vector.get("size_bp")
    _require(type(size_bp) is int and size_bp > 0, f"Vector {name} has no positive size_bp")
    rotation_bp = vector.get("depositor_to_map_rotation_bp")
    if rotation_bp is None:
        rotation_bp = 0
    sequence = canonical_sequence(sequence_text, rotation_bp)
    _require(len(sequence) == size_bp,
             f"Vector {name} sequence length {len(sequence)} does not match size_bp {size_bp}")
    scanned_sites = scan_enzyme_sites(sequence, "GGTCTC")
    expected_sites = sorted(site["start"] for site in sites)
    _require(scanned_sites == expected_sites,
             f"Vector {name} BsaI sites at {scanned_sites} do not match pinned starts {expected_sites}")
    digest = hashlib.sha256(sequence.encode("ascii")).hexdigest()
    pinned = vector.get("sequence_canonical_sha256")
    digest_state = "pending"
    if pinned is not None:
        _require(isinstance(pinned, str) and len(pinned) == 64 and
                 all(char in "0123456789abcdef" for char in pinned),
                 f"Vector {name} has a malformed sequence_canonical_sha256")
        _require(digest == pinned,
                 f"Vector {name} canonical sequence SHA-256 {digest} does not match pinned {pinned}")
        digest_state = "match"
    return {
        "vector": name,
        "size_bp": size_bp,
        "sha256": digest,
        "digest_state": digest_state,
        "sites": scanned_sites,
    }


# ---------------------------------------------------------------------------
# Oligo records and CSV


def _oligo(
    role: str,
    sequence: str,
    *,
    notes: str = "",
    five_prime_phosphate: bool = False,
    scale: str | None = None,
    purification: str | None = None,
    orientation: str = "top",
    tm_c: float | None = None,
    gc_pct: float | None = None,
    tm_polymer: str = "dna_dna",
) -> dict[str, Any]:
    _require(role in ROLES, f"Unknown oligo role {role}")
    _require(_is_dna(sequence), f"Oligo {role} contains non-ACGT characters")
    if tm_c is None or gc_pct is None:
        thermo = _thermo_tm(sequence, polymer=tm_polymer)
        tm_c = thermo["tm_c"]
        gc_pct = thermo["gc_pct"]
    if scale is None:
        scale = "100nmol" if len(sequence) > 60 else "25nmol"
    if purification is None:
        purification = "PAGE_5Phos" if five_prime_phosphate else "desalted"
    return {
        "name": role,
        "sequence_5to3": sequence,
        "scale": scale,
        "purification": purification,
        "role": role,
        "length_nt": len(sequence),
        "tm_c": tm_c,
        "gc_pct": gc_pct,
        "orientation": orientation,
        "five_prime_phosphate": five_prime_phosphate,
        "notes": notes,
    }


def _synthetic_oligo(sequence_dna: str, *, notes: str) -> dict[str, Any]:
    dna = sequence_dna.upper()
    rna = dna.replace("T", "U")
    thermo = _thermo_tm(dna, polymer="dna_dna")
    record = _oligo(
        "synthetic_rna",
        dna,
        notes=notes,
        scale="synthetic_rna",
        purification="HPLC_RNaseFree",
        orientation="transcribed",
        tm_c=thermo["tm_c"],
        gc_pct=thermo["gc_pct"],
    )
    record["sequence_5to3"] = rna
    record["sequence_rna_5to3"] = rna
    record["sequence_dna_5to3"] = dna
    return record


def _prefix_oligo(record: dict[str, Any], prefix: str) -> dict[str, Any]:
    clone = dict(record)
    clone["name"] = f"{prefix}_{record['name']}"
    if prefix == "PE3_nick1" or prefix.startswith("PE3_nick"):
        if clone["role"] == "spacer_top":
            clone["role"] = "nick_spacer_top"
        elif clone["role"] == "spacer_bottom":
            clone["role"] = "nick_spacer_bottom"
        elif clone["role"] == "scaffold_top":
            clone["role"] = "nick_scaffold_top"
        elif clone["role"] == "scaffold_bottom":
            clone["role"] = "nick_scaffold_bottom"
    return clone


def _quote_csv_field(value: Any) -> str:
    text = "" if value is None else str(value)
    if any(ch in text for ch in (',', '"', '\r', '\n')):
        return '"' + text.replace('"', '""') + '"'
    return text


def format_oligo_order_csv(design: dict[str, Any]) -> str:
    """Render the canonical nine-column order CSV with RFC-4180 quoting and CRLF."""
    _require(isinstance(design, dict), "design must be a dictionary")
    oligos = design.get("oligos")
    _require(isinstance(oligos, list), "design needs an oligos list")
    route = design.get("order_route") or {}
    vector = route.get("vector") or design.get("vector_profile", {}).get("name", "unknown-vector")
    enzyme = route.get("enzyme") or "unknown-enzyme"
    vendor = design.get("vendor", "IDT")
    route_note = (f"vendor={vendor}; vector={vector}; enzyme={enzyme}; "
                  f"route={route.get('strategy', 'in-silico')}")
    buffer = io.StringIO()
    buffer.write(",".join(CSV_COLUMNS) + "\r\n")
    for item in oligos:
        _require(item.get("role") in ROLES, f"Unknown oligo role {item.get('role')}")
        notes = item.get("notes") or ""
        combined = f"{notes}; {route_note}".strip("; ")
        sequence = (item.get("sequence_rna_5to3")
                    if item.get("role") == "synthetic_rna" else item.get("sequence_5to3"))
        row = (
            item.get("name"),
            sequence,
            item.get("scale"),
            item.get("purification"),
            item.get("role"),
            item.get("length_nt"),
            item.get("tm_c"),
            item.get("gc_pct"),
            combined,
        )
        buffer.write(",".join(_quote_csv_field(value) for value in row) + "\r\n")
    return buffer.getvalue()


# ---------------------------------------------------------------------------
# Design helpers


def _apply_u6_g(spacer: str) -> tuple[str, bool]:
    """Insert a U6 +1 G only when the spacer does not already start with G/A."""
    if not spacer:
        return spacer, False
    if spacer[0] in "GA":
        return spacer, False
    return "G" + spacer, True


def _check_internal_site(sequence: str, enzyme: str, rule: dict[str, Any], *, label: str) -> None:
    for site in (rule["recognition"], rule["reverse"]):
        if site in sequence:
            raise ValueError(f"{label} contains the selected {enzyme} cloning site {site}")


def _check_pol3(sequence: str, *, label: str) -> None:
    if "TTTT" in sequence:
        raise ValueError(f"{label} contains a TTTT Pol III termination motif")


def _validate_spacer(spacer: str, enzyme: str, rule: dict[str, Any], *, label: str = "spacer") -> None:
    _require(_is_dna(spacer), f"{label} must contain only A/C/G/T")
    _require(PRIMER_MIN_NT <= len(spacer) <= 25, f"{label} length must be 18-25 nt")
    _check_pol3(spacer, label=label)
    _check_internal_site(spacer, enzyme, rule, label=label)


def _validate_extension(extension: str, enzyme: str, rule: dict[str, Any]) -> None:
    _require(_is_dna(extension), "extension must contain only A/C/G/T")
    _require(len(extension) >= 10, "extension must be at least 10 nt")
    _check_pol3(extension, label="extension")
    _check_internal_site(extension, enzyme, rule, label="extension")


def _orient_spacer(candidate: dict[str, Any]) -> tuple[str, str, bool]:
    strand = candidate.get("strand")
    _require(strand in ("+", "-"), "Candidate strand must be '+' or '-'")
    spacer = candidate.get("protospacer")
    _require(isinstance(spacer, str) and spacer, "Candidate has no protospacer")
    oriented, prepended = _apply_u6_g(spacer)
    return oriented, strand, prepended


def _junction(
    left_part: str,
    right_part: str,
    left_overhang: str,
    right_overhang: str,
    *,
    phosphate_carrier: str,
    phosphate_is_5prime_on_carrier: bool,
    note: str = "",
) -> dict[str, Any]:
    _require(_is_dna(left_overhang) and len(left_overhang) in (4, 5), f"Bad left overhang at {left_part}")
    _require(_is_dna(right_overhang) and len(right_overhang) in (4, 5), f"Bad right overhang at {right_part}")
    paired = reverse_complement(left_overhang) == right_overhang
    _require(paired, f"Junction {left_part}/{right_part} does not pair: "
                     f"{left_overhang} vs {right_overhang}")
    return {
        "left_part": left_part,
        "right_part": right_part,
        "expected_overhang": left_overhang,
        "actual_overhang": right_overhang,
        "paired": True,
        "phosphate_carrier": phosphate_carrier,
        "phosphate_carrier_5prime_phosphate": phosphate_is_5prime_on_carrier,
        "note": note,
    }


def _build_ligation(
    *,
    parts: list[dict[str, Any]],
    junctions: list[dict[str, Any]],
    vector: dict[str, Any],
    right_overhang: str,
    rule: dict[str, Any] | None = None,
) -> dict[str, Any]:
    top = "".join(part["top"] for part in parts)
    bottom = "".join(part["bottom"] for part in reversed(parts))
    _require(_is_dna(top) and _is_dna(bottom), "Assembled insert is not ACGT")
    _require(all(junction["paired"] for junction in junctions), "A ligation junction is unpaired")
    # Round-trip: reverse-complementing the bottom must recover the top outside
    # the two vector overhangs with exact interior Watson-Crick complementarity.
    rc_bottom = reverse_complement(bottom)
    left_overhang = junctions[0]["expected_overhang"]
    left_actual = junctions[0]["actual_overhang"]
    right = right_overhang
    _require(rc_bottom.endswith(right),
             "Bottom terminal overhang does not encode the vector-right overhang")
    _require(top.startswith(left_actual) or parts[0]["name"] != "spacer",
             "Top does not start with its left overhang")
    _require(len(top) == len(rc_bottom),
             "Assembled insert top and bottom strands have mismatched lengths")
    _require(top[len(left_actual):] == rc_bottom[:-len(right)],
             "Assembled insert interior strands are not Watson-Crick complementary")
    if rule is not None:
        left_ctx = vector.get("left_junction_context_top") or ""
        right_ctx = vector.get("right_junction_context_top") or ""
        assembled_context = left_ctx + top + right + right_ctx
        junction_sites = scan_enzyme_sites(assembled_context, rule["recognition"])
        _require(
            not junction_sites,
            f"Assembled insert/vector junction creates an unintended {vector.get('cloning_enzyme', 'cloning')} "
            f"site at offset(s) {junction_sites}",
        )
    insert_length = len(top)
    vector_size = vector.get("size_bp")
    _require(type(vector_size) is int and vector_size > 0, "Selected vector has no size_bp")
    excised_stuffer = vector.get("excised_stuffer_bp")
    if excised_stuffer is None:
        bsai_sites = vector.get("bsai_sites_1based")
        if isinstance(bsai_sites, list) and len(bsai_sites) == 2:
            excised_stuffer = bsai_sites[1]["top_cut"] - bsai_sites[0]["top_cut"]
    if type(excised_stuffer) is int and 0 <= excised_stuffer < vector_size:
        circular_size = vector_size - excised_stuffer + insert_length
        includes_unexcised_stuffer = False
    else:
        excised_stuffer = None
        circular_size = vector_size + insert_length
        includes_unexcised_stuffer = True
    return {
        "assembled_insert_top_5to3": top,
        "assembled_insert_bottom_5to3": bottom,
        "reverse_complement_check_5to3": rc_bottom,
        "vector_left_overhang": left_overhang,
        "vector_right_overhang": right,
        "junctions": junctions,
        "junction_count": len(junctions),
        "insert_length_bp": insert_length,
        "vector_size_bp": vector_size,
        "excised_stuffer_bp": excised_stuffer,
        "circular_size_bp": circular_size,
        "circular_size_includes_unexcised_stuffer": includes_unexcised_stuffer,
        "junction_enzyme_sites_clean": True,
        "reconstruction_round_trip": True,
    }


def _build_three_part_insert(
    *,
    spacer: str,
    extension: str,
    vector: dict[str, Any],
    scaffold: dict[str, Any],
    prefix: str,
) -> tuple[list[dict[str, Any]], dict[str, Any], list[str]]:
    right = vector["extension_bottom_overhang_5to3"]
    parts = [
        {
            "name": "spacer",
            "top": "CACC" + spacer + "GTTTT",
            "bottom": "CTCTAAAAC" + reverse_complement(spacer),
        },
        {
            "name": "scaffold",
            "top": scaffold["scaffold_top_sequence_5to3"],
            "bottom": scaffold["scaffold_bottom_sequence_5to3"],
        },
        {
            "name": "extension",
            "top": "GTGC" + extension,
            "bottom": right + reverse_complement(extension),
        },
    ]
    junctions = [
        _junction("vector_left", "spacer_top", vector["left_overhang_5to3"], "CACC",
                  phosphate_carrier="vector_left", phosphate_is_5prime_on_carrier=True,
                  note="Vector left 5-prime overhang supplied by the digested vector."),
        _junction("spacer_bottom", "scaffold_top", "CTCT", scaffold["scaffold_left_overhang_5to3"],
                  phosphate_carrier="spacer_bottom", phosphate_is_5prime_on_carrier=False,
                  note="Order spacer_bottom with a 5-prime phosphate or seal after assembly."),
        _junction("spacer_top", "spacer_bottom", "GTTTT", "AAAAC",
                  phosphate_carrier="spacer_top", phosphate_is_5prime_on_carrier=False,
                  note="Spacer-flank nick; seal after annealing."),
        _junction("scaffold_bottom", "extension_top", scaffold["scaffold_right_overhang_5to3"], "GTGC",
                  phosphate_carrier="scaffold_bottom", phosphate_is_5prime_on_carrier=True,
                  note="Scaffold bottom is the 5-prime phosphate carrier."),
        _junction("extension_bottom", "vector_right", right, vector["right_overhang_5to3"],
                  phosphate_carrier="extension_bottom", phosphate_is_5prime_on_carrier=False,
                  note="Terminal vector junction; CGCG is used for #174038, AAAA for #132777."),
    ]

    oligo_records: list[dict[str, Any]] = [
        _oligo("spacer_top", parts[0]["top"], notes="Top spacer; anneal with spacer_bottom."),
    ]
    oligo_records.append(_oligo("spacer_bottom", parts[0]["bottom"],
                                notes="Bottom spacer; anneal with spacer_top."))
    oligo_records.append(_oligo("scaffold_top", parts[1]["top"],
                                notes="Scaffold top; 5-prime phosphorylated; anneal with scaffold_bottom.",
                                five_prime_phosphate=True, scale="100nmol", purification="PAGE_5Phos"))
    oligo_records.append(_oligo("scaffold_bottom", parts[1]["bottom"],
                                notes="Scaffold bottom; 5-prime phosphorylated; anneal with scaffold_top.",
                                five_prime_phosphate=True, scale="100nmol", purification="PAGE_5Phos"))
    oligo_records.append(_oligo("extension_top", parts[2]["top"],
                                notes="Extension top (GTGC overhang plus RTT/PBS or motif extension)."))
    oligo_records.append(_oligo("extension_bottom", parts[2]["bottom"],
                                notes="Extension bottom; terminal vector overhang."))
    oligos = [_prefix_oligo(record, prefix) if prefix else record for record in oligo_records]
    warnings: list[str] = []
    return oligos, {"parts": parts, "junctions": junctions,
                    "right_overhang": vector["right_overhang_5to3"]}, warnings


def _build_spacer_only_insert(
    *,
    spacer: str,
    vector: dict[str, Any],
    scaffold: dict[str, Any],
    enzyme: str,
    prefix: str,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if vector["addgene_id"] == "132777":
        top = "CACC" + spacer + "GTTTT"
        bottom = "CTCTAAAAC" + reverse_complement(spacer)
        scaffold_top = "AGAG" + scaffold["sequence_5to3"][9:76]
        scaffold_bottom = "AAAA" + scaffold["scaffold_bottom_sequence_5to3"]
        parts = [
            {"name": "spacer", "top": top, "bottom": bottom},
            {"name": "scaffold", "top": scaffold_top, "bottom": scaffold_bottom},
        ]
        junctions = [
            _junction("vector_left", "spacer_top", vector["left_overhang_5to3"], "CACC",
                      phosphate_carrier="vector_left", phosphate_is_5prime_on_carrier=True),
            _junction("spacer_top", "spacer_bottom", "GTTTT", "AAAAC",
                      phosphate_carrier="spacer_top", phosphate_is_5prime_on_carrier=False),
            _junction("spacer_bottom", "scaffold_top", "CTCT",
                      scaffold["scaffold_left_overhang_5to3"],
                      phosphate_carrier="spacer_bottom", phosphate_is_5prime_on_carrier=False),
            _junction("scaffold_top", "scaffold_bottom", "GTGC", "GCAC",
                      phosphate_carrier="scaffold_bottom", phosphate_is_5prime_on_carrier=True),
            _junction("scaffold_bottom", "vector_right", "AAAA",
                      vector["right_overhang_5to3"],
                      phosphate_carrier="scaffold_bottom", phosphate_is_5prime_on_carrier=True),
        ]
        right_overhang = "TTTT"
    else:
        _require(enzyme in ("BbsI", "BsmBI"), f"{enzyme} cannot carry a spacer-only sgRNA insert")
        top = "CACC" + spacer
        bottom = "AAAC" + reverse_complement(spacer)
        parts = [{"name": "spacer", "top": top, "bottom": bottom}]
        scaffold_start = scaffold["sequence_5to3"][:4]
        junctions = [
            _junction("vector_left", "spacer_top", vector["left_overhang_5to3"], "CACC",
                      phosphate_carrier="vector_left", phosphate_is_5prime_on_carrier=True),
            _junction("spacer_bottom", "vector_right", "AAAC", scaffold_start,
                      phosphate_carrier="spacer_bottom", phosphate_is_5prime_on_carrier=False),
        ]
        right_overhang = scaffold_start
    oligos = [
        _prefix_oligo(_oligo("spacer_top", top, notes="Top spacer; anneal with spacer_bottom."), prefix)
        if prefix else _oligo("spacer_top", top, notes="Top spacer; anneal with spacer_bottom."),
        _prefix_oligo(_oligo("spacer_bottom", bottom, notes="Bottom spacer; anneal with spacer_top."), prefix)
        if prefix else _oligo("spacer_bottom", bottom, notes="Bottom spacer; anneal with spacer_top."),
    ]
    if vector["addgene_id"] == "132777":
        for role, sequence, note in (
            ("scaffold_top", scaffold_top,
             "Scaffold top; 5-prime phosphorylated; anneal with scaffold_bottom."),
            ("scaffold_bottom", scaffold_bottom,
             "Scaffold bottom; 5-prime phosphorylated; supplies terminal AAAA."),
        ):
            record = _oligo(role, sequence, notes=note, five_prime_phosphate=True,
                            scale="100nmol", purification="PAGE_5Phos")
            oligos.append(_prefix_oligo(record, prefix) if prefix else record)
    return oligos, {"parts": parts, "junctions": junctions, "right_overhang": right_overhang}


def _build_nick_guide(
    *,
    nick: dict[str, Any],
    vector: dict[str, Any],
    scaffold: dict[str, Any],
    enzyme: str,
    rule: dict[str, Any],
    prefix: str,
) -> tuple[list[dict[str, Any]], dict[str, Any], list[str]]:
    spacer = nick["protospacer"]
    spacer, _ = _apply_u6_g(spacer)
    _validate_spacer(spacer, enzyme, rule, label="nick spacer")
    _require(
        vector.get("addgene_id") != "174038",
        "PE3 nicking sgRNAs must not be cloned into #174038 (which appends tevopreQ1); "
        "route to #132777 or a BbsI/BsmBI sgRNA vector",
    )
    warnings: list[str] = []
    if enzyme == "BsaI":
        terminal = vector["extension_bottom_overhang_5to3"]
        parts = [
            {
                "name": "nick_spacer",
                "top": "CACC" + spacer + "GTTTT",
                "bottom": "CTCTAAAAC" + reverse_complement(spacer),
            },
            {
                "name": "nick_scaffold",
                "top": scaffold["scaffold_top_sequence_5to3"] + "GTGC",
                "bottom": scaffold["scaffold_bottom_sequence_5to3"].replace("GCAC", terminal + "GCAC", 1),
            },
        ]
        junctions = [
            _junction("vector_left", "nick_spacer_top", vector["left_overhang_5to3"], "CACC",
                      phosphate_carrier="vector_left", phosphate_is_5prime_on_carrier=True),
            _junction("nick_spacer_top", "nick_spacer_bottom", "GTTTT", "AAAAC",
                      phosphate_carrier="nick_spacer_top", phosphate_is_5prime_on_carrier=False),
            _junction("nick_spacer_bottom", "nick_scaffold_top", "CTCT", "AGAG",
                      phosphate_carrier="nick_spacer_bottom", phosphate_is_5prime_on_carrier=False),
            _junction("nick_scaffold_top", "nick_scaffold_bottom", "GTGC", "GCAC",
                      phosphate_carrier="nick_scaffold_bottom", phosphate_is_5prime_on_carrier=True),
            _junction("nick_scaffold_bottom", "vector_right", terminal, vector["right_overhang_5to3"],
                      phosphate_carrier="nick_scaffold_bottom", phosphate_is_5prime_on_carrier=True),
        ]
        right_overhang = terminal
    else:
        _require(enzyme in ("BbsI", "BsmBI"), f"{enzyme} cannot carry a nicking guide")
        parts = [
            {
                "name": "nick_spacer",
                "top": "CACC" + spacer,
                "bottom": "AAAC" + reverse_complement(spacer),
            }
        ]
        junctions = [
            _junction("vector_left", "nick_spacer_top", vector["left_overhang_5to3"], "CACC",
                      phosphate_carrier="vector_left", phosphate_is_5prime_on_carrier=True),
            _junction("nick_spacer_bottom", "vector_right", "AAAC",
                      scaffold["sequence_5to3"][:4],
                      phosphate_carrier="nick_spacer_bottom", phosphate_is_5prime_on_carrier=False),
        ]
        right_overhang = scaffold["sequence_5to3"][:4]
    oligos: list[dict[str, Any]] = []
    for part in parts:
        top = part["top"]
        bottom = part["bottom"]
        if part["name"] == "nick_spacer":
            top_role, bottom_role = "nick_spacer_top", "nick_spacer_bottom"
            top_note, bottom_note = "PE3 nick spacer top; anneal with bottom.", "PE3 nick spacer bottom."
            top_phos = bottom_phos = False
        else:
            top_role, bottom_role = "nick_scaffold_top", "nick_scaffold_bottom"
            top_note = "PE3 nicking scaffold top; 5-prime phosphorylated."
            bottom_note = "PE3 nicking scaffold bottom; 5-prime phosphorylated; carries terminal overhang."
            top_phos = bottom_phos = True
        oligos.append(_prefix_oligo(_oligo(top_role, top, notes=top_note,
                                          five_prime_phosphate=top_phos,
                                          scale="100nmol" if top_phos else None,
                                          purification="PAGE_5Phos" if top_phos else None), prefix))
        oligos.append(_prefix_oligo(_oligo(bottom_role, bottom, notes=bottom_note,
                                          five_prime_phosphate=bottom_phos,
                                          scale="100nmol" if bottom_phos else None,
                                          purification="PAGE_5Phos" if bottom_phos else None), prefix))
    return oligos, {"parts": parts, "junctions": junctions, "right_overhang": right_overhang}, warnings


def _full_epeg_extension(side: dict[str, Any]) -> str:
    extension = side.get("epeg_extension_3p")
    if extension:
        return extension
    motif = side.get("epeg_motif")
    return (side["extension_3p_sequence"] + side.get("epeg_linker", "") +
            (EPEG_MOTIFS[motif] if motif else ""))


def _synthetic_flags(length: int) -> dict[str, Any]:
    return {
        "emitted": True,
        "length_nt": length,
        "synthetic_rna_gt_130nt": length > 130,
        "gt_150nt": length > 150,
    }


def _base_report(
    *,
    guide_type: str,
    vector_name: str,
    vector: dict[str, Any],
    enzyme: str,
    rule: dict[str, Any],
    inputs: dict[str, Any],
    profiles: dict[str, Any],
) -> dict[str, Any]:
    return {
        "schema_id": SCHEMA_ID,
        "in_silico_only": True,
        "guide_type": guide_type,
        "guide": guide_type,
        "inputs": inputs,
        "vector_profile": {
            "name": vector_name,
            "addgene_id": vector.get("addgene_id"),
            "accession_alias": vector.get("accession_alias"),
            "size_bp": vector.get("size_bp"),
            "enzyme": enzyme,
            "recognition_5to3": rule["recognition"] if rule else None,
            "left_overhang_5to3": vector.get("left_overhang_5to3"),
            "right_overhang_5to3": vector.get("right_overhang_5to3"),
            "left_junction_context_top": vector.get("left_junction_context_top"),
            "right_junction_context_top": vector.get("right_junction_context_top"),
        },
        "profile_sha256": profiles.get("_sha256"),
        "strand": None,
        "source_candidate": None,
        "target": None,
        "warnings": [],
        "ligation": None,
        "synthetic_rna": {"emitted": False, "length_nt": None,
                          "synthetic_rna_gt_130nt": False, "gt_150nt": False},
        "oligos": [],
        "order_route": {},
        "verification": {},
        "notes": [],
    }


def _validate_common(
    *,
    sequence: str,
    guide_type: str,
    enzyme: str,
    vector: dict[str, Any],
    target_position: int | None,
    alt: str | None,
    edit_start: int | None,
    edit_end: int | None,
    candidate_index: int,
    frame: int | None,
    coding_strand: str,
) -> str:
    _require(guide_type in GUIDE_TYPES, f"guide_type must be one of {', '.join(GUIDE_TYPES)}")
    seq = _normalize_sequence(sequence)
    _require(len(seq) >= 20, "sequence must be at least 20 nt")
    _require(type(candidate_index) is int and candidate_index >= 0, "candidate_index must be a non-negative integer")
    _require(coding_strand in ("+", "-"), "coding_strand must be '+' or '-'")
    if frame is not None:
        _require(type(frame) is int and frame in (0, 1, 2), "frame must be 0, 1, or 2")
    if guide_type in ("sgRNA", "pegRNA", "epegRNA"):
        _require(target_position is not None, "target_position is required for guide design")
        _require(type(target_position) is int and 1 <= target_position <= len(seq),
                 "target_position must be within the sequence")
        _require(isinstance(alt, str) and alt.strip().upper() and
                 all(base in "ACGT" for base in alt.strip().upper()) and len(alt.strip()) <= 20,
                 "alt must be A/C/G/T (single base for sgRNA; <=20 nt for prime)")
    if guide_type == "twinPE":
        _require(edit_start is not None and edit_end is not None,
                 "edit_start and edit_end are required for twinPE")
    if guide_type in ("pegRNA", "epegRNA") and enzyme != "BsaI":
        raise ValueError("pegRNA/epegRNA require a BsaI GG-acceptor vector")
    if guide_type == "twinPE" and enzyme != "BsaI":
        raise ValueError("twinPE requires a BsaI GG-acceptor vector")
    if guide_type == "sgRNA" and enzyme not in ENZYMES:
        raise ValueError("sgRNA requires a BsaI, BbsI, or BsmBI guide vector")
    if guide_type == "epegRNA" and "extension_bottom_overhang_5to3" not in vector:
        raise ValueError("Selected vector has no extension-bottom overhang for epegRNA")
    if vector.get("addgene_id") == "174038":
        _require(vector.get("extension_bottom_overhang_5to3") == "CGCG" and
                 vector.get("right_overhang_5to3") == "CGCG",
                 "#174038 must use CGCG at the extension and vector-right junction")
    if vector.get("addgene_id") == "132777":
        _require(vector.get("extension_bottom_overhang_5to3") == "AAAA" and
                 vector.get("right_overhang_5to3") == "TTTT",
                 "#132777 must use AAAA/TTTT at the extension junction")
    return seq


def _no_candidate_report(report: dict[str, Any], message: str) -> dict[str, Any]:
    report["warnings"].append(message)
    report["order_route"] = {
        "vector": report["vector_profile"]["name"],
        "enzyme": report["vector_profile"]["enzyme"],
        "strategy": "no selected candidate",
    }
    report["verification"] = {"candidate_found": False, "oligo_count": 0}
    return report


def design_guide_oligos(
    sequence: str,
    *,
    guide_type: str,
    vector_profile: str | dict[str, Any],
    target_position: int | None = None,
    alt: str | None = None,
    edit_start: int | None = None,
    edit_end: int | None = None,
    payload: str = "",
    payload_preset: str | None = None,
    frame: int | None = None,
    coding_strand: str = "+",
    editors: Sequence[str] = ("spcas9_ngg", "spg_ngn", "spcas9_aybe_v3", "spg_aybe_v3"),
    candidate_index: int = 0,
    include_pe3: bool = False,
    pbs_length: int | None = None,
    rtt_overhang: int | None = None,
    overlap_length: int | None = None,
    epeg_motif: str | None = None,
) -> dict[str, Any]:
    """Design order-ready sgRNA, pegRNA, epegRNA, or twinPE inserts in silico."""
    profiles = load_vector_profiles()
    vector_name, vector = _select_vector(profiles, vector_profile)
    enzyme = vector.get("cloning_enzyme", "")
    _require(isinstance(enzyme, str) and enzyme in ENZYMES,
             f"Vector '{vector_name}' is not a guide-cloning vector")
    rule = _enzyme_rule(profiles, enzyme)
    seq = _validate_common(
        sequence=sequence,
        guide_type=guide_type,
        enzyme=enzyme,
        vector=vector,
        target_position=target_position,
        alt=alt,
        edit_start=edit_start,
        edit_end=edit_end,
        candidate_index=candidate_index,
        frame=frame,
        coding_strand=coding_strand,
    )
    inputs = {
        "sequence_length": len(seq),
        "target_position": target_position,
        "alt": None if alt is None else alt.strip().upper(),
        "edit_start": edit_start,
        "edit_end": edit_end,
        "payload": payload,
        "payload_preset": payload_preset,
        "frame": frame,
        "coding_strand": coding_strand,
        "editors": list(editors),
        "candidate_index": candidate_index,
        "include_pe3": bool(include_pe3),
    }
    pbs = 13 if pbs_length is None else pbs_length
    rtt = 10 if rtt_overhang is None else rtt_overhang
    overlap = 20 if overlap_length is None else overlap_length
    motif = epeg_motif or ("tevopreQ1" if guide_type in ("twinPE", "epegRNA") else None)
    if guide_type in ("twinPE", "epegRNA") and vector.get("addgene_id") == "174038":
        _require(motif in (None, "tevopreQ1"), "#174038 supplies tevopreQ1; choose mpknot with #132777")
    inputs.update({
        "pbs_length": pbs,
        "rtt_overhang": rtt,
        "overlap_length": overlap,
        "epeg_motif": motif,
    })
    report = _base_report(
        guide_type=guide_type,
        vector_name=vector_name,
        vector=vector,
        enzyme=enzyme,
        rule=rule,
        inputs=inputs,
        profiles=profiles,
    )
    scaffold = profiles["scaffold"]
    editor_list = [name for name in editors if name in EDITOR_PRESETS]
    if not editor_list:
        report["warnings"].append("No known editor presets were supplied.")
        return _no_candidate_report(report, "No candidate selected.")

    if guide_type == "twinPE":
        analysis = analyze_twinpe(
            seq,
            edit_start=edit_start,
            edit_end=edit_end,
            payload=payload,
            payload_preset=payload_preset,
            editors=editor_list,
            epeg_motif=motif,
            pbs_length=pbs,
            overlap_length=overlap,
        )
    elif guide_type == "sgRNA":
        analysis = analyze_site(
            seq,
            position=target_position,
            alt=alt,
            editors=editor_list,
            frame=frame,
            coding_strand=coding_strand,
        )
    else:
        analysis = analyze_prime_site(
            seq,
            position=target_position,
            alt=alt,
            editors=editor_list,
            epeg_motif=motif,
            pbs_length=pbs,
            rtt_overhang=rtt,
            frame=frame,
            coding_strand=coding_strand,
        )
    candidates = analysis.get("candidates", [])
    if not candidates:
        return _no_candidate_report(report, "No guide candidate found for the requested edit/vector route.")
    if candidate_index >= len(candidates):
        return _no_candidate_report(
            report,
            f"candidate_index {candidate_index} is out of range; {len(candidates)} candidate(s) available.",
        )
    candidate = candidates[candidate_index]
    report["source_candidate"] = candidate
    report["analysis_summary"] = analysis.get("summary")
    target = {
        "edit_start": edit_start,
        "edit_end": edit_end,
        "target_position": target_position,
        "alt": None if alt is None else alt.strip().upper(),
        "operation": analysis.get("operation"),
    }
    report["target"] = target
    report["warnings"].extend(analysis.get("warnings", []))

    pe3_vector_name, pe3_vector = (
        ("pU6-pegRNA-GG-acceptor", profiles["vectors"]["pU6-pegRNA-GG-acceptor"])
        if vector.get("addgene_id") == "174038"
        else (vector_name, vector)
    )
    pe3_enzyme = pe3_vector.get("cloning_enzyme", enzyme)
    pe3_rule = _enzyme_rule(profiles, pe3_enzyme)

    if guide_type == "twinPE":
        pair = candidate
        report["warnings"].extend(pair.get("warnings", []))
        pair_inserts = []
        for side_name, side in (("pegRNA_A", pair["peg_a"]), ("pegRNA_B", pair["peg_b"])):
            spacer, strand, prepended = _orient_spacer(side)
            _require(side.get("strand") == strand, "Candidate strand drift")
            _validate_spacer(spacer, enzyme, rule, label=f"{side_name} spacer")
            full_extension = _full_epeg_extension(side)
            _require(isinstance(full_extension, str) and full_extension,
                     "twinPE side has no epeg extension")
            if vector["addgene_id"] == "174038":
                extension = side["extension_3p_sequence"] + side.get("epeg_linker", "")
                _require("CGCGGTTCTAT" not in extension,
                         "#174038 insert extension must exclude the vector-supplied motif")
                _require(extension + EPEG_MOTIFS["tevopreQ1"] == full_extension,
                         "#174038 insert extension plus vector tevopreQ1 must match full epegRNA extension")
            else:
                extension = full_extension
            _validate_extension(extension, enzyme, rule)
            oligos, lig_parts, _ = _build_three_part_insert(
                spacer=spacer,
                extension=extension,
                vector=vector,
                scaffold=scaffold,
                prefix=side_name,
            )
            ligation = _build_ligation(
                parts=lig_parts["parts"],
                junctions=lig_parts["junctions"],
                vector=vector,
                right_overhang=lig_parts["right_overhang"],
                rule=rule,
            )
            synthetic_seq = spacer + scaffold["sequence_5to3"] + full_extension
            flags = _synthetic_flags(len(synthetic_seq))
            synthetic = _synthetic_oligo(
                synthetic_seq,
                notes=f"{side_name} full synthetic epegRNA (spacer+scaffold+RTT+PBS+motif); "
                      "RNA alphabet.",
            )
            synthetic["name"] = f"{side_name}_synthetic_rna"
            oligos.append(synthetic)
            pair_inserts.append({
                "side": side_name,
                "strand": strand,
                "u6_g_prepended": prepended,
                "ligation": ligation,
                "synthetic_rna": flags,
            })
            report["oligos"].extend(oligos)
            if (not report["synthetic_rna"]["emitted"] or
                    flags["length_nt"] > report["synthetic_rna"]["length_nt"]):
                report["synthetic_rna"] = flags
        report["strand"] = "A:+;B:-"
        report["ligation"] = {"kind": "twinPE_two_vector_inserts", "inserts": pair_inserts}
        if include_pe3:
            report["pe3_guides"] = _twinpe_pe3_guides(
                seq, edit_start, edit_end, editor_list, pe3_vector, scaffold, pe3_enzyme, pe3_rule, report,
                pbs_length=pbs, rtt_overhang=rtt,
            )
    else:
        spacer, strand, prepended = _orient_spacer(candidate)
        _validate_spacer(spacer, enzyme, rule)
        report["strand"] = strand
        report["verification"]["u6_g_prepended"] = prepended
        if guide_type == "sgRNA":
            oligos, lig_parts = _build_spacer_only_insert(
                spacer=spacer, vector=vector, scaffold=scaffold, enzyme=enzyme, prefix=""
            )
            ligation = _build_ligation(
                parts=lig_parts["parts"],
                junctions=lig_parts["junctions"],
                vector=vector,
                right_overhang=lig_parts["right_overhang"],
                rule=rule,
            )
            synthetic_seq = spacer + scaffold["sequence_5to3"]
            report["oligos"].extend(oligos)
            report["oligos"].append(_synthetic_oligo(
                synthetic_seq, notes="Full synthetic sgRNA (spacer plus 76-nt SpCas9 scaffold); "
                                     "RNA alphabet."
            ))
            report["synthetic_rna"] = _synthetic_flags(len(synthetic_seq))
            report["ligation"] = ligation
        else:
            if guide_type == "epegRNA":
                full_extension = candidate.get("epeg_extension_3p")
                _require(isinstance(full_extension, str) and full_extension,
                         "Candidate has no epeg extension sequence")
                _require(full_extension.endswith(EPEG_MOTIFS[motif or "tevopreQ1"]),
                         f"epegRNA extension must carry the selected {motif or 'tevopreQ1'} motif")
                synthetic_extension = full_extension
                if vector["addgene_id"] == "174038":
                    extension = candidate["extension_3p_sequence"] + candidate.get("epeg_linker", "")
                    _require("CGCGGTTCTAT" not in extension,
                             "#174038 insert extension must exclude the vector-supplied motif")
                    _require(extension + EPEG_MOTIFS["tevopreQ1"] == full_extension,
                             "#174038 insert extension plus vector tevopreQ1 must match full epegRNA extension")
                else:
                    extension = full_extension
            else:
                extension = candidate.get("extension_3p_sequence")
                synthetic_extension = extension
            _require(isinstance(extension, str) and extension, "Candidate has no extension sequence")
            _validate_extension(extension, enzyme, rule)
            oligos, lig_parts, _ = _build_three_part_insert(
                spacer=spacer, extension=extension, vector=vector, scaffold=scaffold, prefix=""
            )
            ligation = _build_ligation(
                parts=lig_parts["parts"],
                junctions=lig_parts["junctions"],
                vector=vector,
                right_overhang=lig_parts["right_overhang"],
                rule=rule,
            )
            synthetic_seq = spacer + scaffold["sequence_5to3"] + synthetic_extension
            report["oligos"].extend(oligos)
            report["oligos"].append(_synthetic_oligo(
                synthetic_seq,
                notes=("Full synthetic epegRNA (spacer+scaffold+RTT+PBS+motif); RNA alphabet."
                       if guide_type == "epegRNA" else
                       "Full synthetic pegRNA (spacer+scaffold+RTT+PBS); RNA alphabet."),
            ))
            report["synthetic_rna"] = _synthetic_flags(len(synthetic_seq))
            report["ligation"] = ligation
            if include_pe3 and candidate.get("pe3_nick_guides"):
                report["pe3_guides"] = _build_pe3_guides(
                    candidate["pe3_nick_guides"][:2], pe3_vector, scaffold, pe3_enzyme, pe3_rule, report
                )
            elif include_pe3:
                report["warnings"].append("No PE3 nicking guide found within the configured distance.")
                report["pe3_guides"] = []

    if report["synthetic_rna"]["gt_150nt"]:
        report["warnings"].append("Synthetic RNA exceeds 150 nt; confirm vendor length limit.")
    elif report["synthetic_rna"]["synthetic_rna_gt_130nt"]:
        report["warnings"].append("Synthetic RNA exceeds 130 nt; choose a high-purity long-RNA vendor.")

    report["order_route"] = {
        "vector": vector_name,
        "addgene_id": vector.get("addgene_id"),
        "enzyme": enzyme,
        "recognition_5to3": rule["recognition"],
        "strategy": _route_strategy(guide_type, vector),
        "anneal_pairs": _anneal_pairs(report["oligos"]),
        "notes": [
            "Digest the vector with the selected enzyme; gel-purify the backbone.",
            "Anneal each top/bottom pair; scaffold parts are the only 5-prime-phosphorylated parts.",
            "Ligate, transform, and sequence-verify all junctions.",
        ],
    }
    if include_pe3 and report.get("pe3_guides"):
        report["order_route"]["pe3_vector"] = pe3_vector_name
        report["order_route"]["pe3_vector_addgene_id"] = pe3_vector.get("addgene_id")
    report["notes"].extend([
        f"Vector {vector_name} (#{vector.get('addgene_id')}); enzyme {enzyme}; route {report['order_route']['strategy']}.",
        "All coordinates are in-silico; confirm the vector map and sequence before ordering.",
    ])
    if guide_type in ("epegRNA", "twinPE") and vector["addgene_id"] == "174038":
        report["notes"].append(
            "#174038 supplies the 37-nt tevopreQ1 motif starting at the CGCG overhang (no linker): "
            "the insert extension carries RTT+PBS+linker so the cloned plasmid transcribes the same "
            "epegRNA as the standalone synthetic RNA."
        )
    elif guide_type == "pegRNA" and vector["addgene_id"] == "174038":
        report["notes"].append(
            "#174038 supplies tevopreQ1 after CGCG; use #132777 for plain pegRNAs without a 3' motif."
        )
    if include_pe3 and report.get("pe3_guides") and vector["addgene_id"] == "174038":
        report["notes"].append(
            "PE3 nicking sgRNAs are routed to pU6-pegRNA-GG-acceptor (#132777, AAAA/TTTT junction) "
            "instead of #174038 so they do not acquire a 3' tevopreQ1 motif."
        )
    report["verification"].update({
        "candidate_found": True,
        "candidate_index": candidate_index,
        "candidate_count": len(candidates),
        "enzyme_site_checked": True,
        "tttt_checked": True,
        "all_junctions_paired": True,
        "reconstruction_round_trip": True,
        "oligo_count": len(report["oligos"]),
    })
    if isinstance(report["ligation"], dict) and "circular_size_bp" in report["ligation"]:
        report["verification"]["circular_size_bp"] = report["ligation"]["circular_size_bp"]
    return report


def _route_strategy(guide_type: str, vector: dict[str, Any]) -> str:
    if guide_type == "sgRNA":
        if vector.get("addgene_id") == "132777":
            return "BsaI two-part spacer+scaffold insert into #132777"
        return f"{vector.get('cloning_enzyme')} spacer duplex; vector supplies the scaffold"
    if guide_type == "twinPE":
        return "BsaI three-part epegRNA A and B inserts into #174038/#132777"
    return "BsaI three-part spacer/scaffold/extension insert"


def _anneal_pairs(oligos: list[dict[str, Any]]) -> list[list[str]]:
    tops = {item["name"]: item["name"] for item in oligos if item["role"].endswith("_top")}
    pairs = []
    for name in tops:
        bottom = name[:-4] + "_bottom"
        if any(item["name"] == bottom for item in oligos):
            pairs.append([name, bottom])
    return pairs


def _twinpe_pe3_guides(
    seq: str,
    edit_start: int,
    edit_end: int,
    editors: list[str],
    vector: dict[str, Any],
    scaffold: dict[str, Any],
    enzyme: str,
    rule: dict[str, Any],
    report: dict[str, Any],
    pbs_length: int = 13,
    rtt_overhang: int = 10,
) -> list[dict[str, Any]]:
    """Collect up to two real flanking nick guides by scanning the opposite strand."""
    analysis = analyze_prime_site(
        seq,
        position=edit_start,
        alt="",
        editors=editors,
        max_nick_distance=35,
        pbs_length=pbs_length,
        rtt_overhang=rtt_overhang,
    )
    nicks: list[dict[str, Any]] = []
    seen: set[tuple[str, int]] = set()
    for candidate in analysis.get("candidates", []):
        for nick in candidate.get("pe3_nick_guides", []):
            key = (nick["protospacer"], nick.get("nick_forward_position", 0))
            if key not in seen:
                seen.add(key)
                nicks.append(nick)
            if len(nicks) >= 2:
                break
        if len(nicks) >= 2:
            break
    if not nicks:
        report["warnings"].append("No flanking PE3 nicking guide found within 40-90 bp.")
        return []
    return _build_pe3_guides(nicks, vector, scaffold, enzyme, rule, report)


def _build_pe3_guides(
    nicks: list[dict[str, Any]],
    vector: dict[str, Any],
    scaffold: dict[str, Any],
    enzyme: str,
    rule: dict[str, Any],
    report: dict[str, Any],
) -> list[dict[str, Any]]:
    built = []
    for nick in nicks[:2]:
        prefix = f"PE3_nick{len(built) + 1}"
        try:
            oligos, _lig, _warn = _build_nick_guide(
                nick=nick, vector=vector, scaffold=scaffold, enzyme=enzyme, rule=rule,
                prefix=prefix,
            )
        except ValueError as exc:
            report["warnings"].append(f"Skipped PE3 nick guide: {exc}")
            continue
        built.append({"guide": nick, "oligos": oligos})
        report["oligos"].extend(oligos)
    if not built:
        report["warnings"].append("No PE3 nick guide passed spacer/TTTT checks.")
    return built


# ---------------------------------------------------------------------------
# Amplicon primers


def _screen_primer(sequence: str, start0: int, end0: int, role: str) -> tuple[dict[str, Any], int, bool] | None:
    length = end0 - start0
    if not (PRIMER_MIN_NT <= length <= PRIMER_MAX_NT):
        return None
    if role == "primer_forward":
        if sequence[end0 - 1] not in "GC":
            return None
        pseq = sequence[start0:end0]
    else:
        if sequence[start0] not in "GC":
            return None
        pseq = reverse_complement(sequence[start0:end0])
    gc_pct = _round_to(100.0 * (pseq.count("G") + pseq.count("C")) / length, 2)
    if not (PRIMER_GC_MIN <= gc_pct <= PRIMER_GC_MAX):
        return None
    homo = _longest_homopolymer(pseq)
    if homo > PRIMER_MAX_HOMOPOLYMER:
        return None
    thermo = calculate_duplex_tm_c(pseq)
    if thermo["tm_c"] is None or not (50.0 <= thermo["tm_c"] <= 70.0):
        return None
    record = {
        "name": role,
        "sequence_5to3": pseq,
        "scale": "25nmol",
        "purification": "desalted",
        "role": role,
        "length_nt": length,
        "tm_c": thermo["tm_c"],
        "gc_pct": thermo["gc_pct"],
        "orientation": "top" if role == "primer_forward" else "bottom",
        "five_prime_phosphate": False,
        "notes": "",
        "span_1based": [start0 + 1, end0],
        "start_1based": start0 + 1,
        "end_1based": end0,
        "thermo_inputs": thermo["inputs"],
    }
    has_3p_dimer = best_three_prime_self_dimer(pseq) is not None
    return record, homo, has_3p_dimer


def design_amplicon_primers(
    sequence: str,
    *,
    edit_start: int,
    edit_end: int,
    compact_window_mode: bool | None = None,
    top_n: int = 5,
) -> dict[str, Any]:
    """Rank Sanger/NGS amplicon primer pairs around an edit; compact mode auto-enables when None."""
    seq = _normalize_sequence(sequence)
    _require(type(edit_start) is int and type(edit_end) is int, "edit_start and edit_end must be integers")
    _require(1 <= edit_start <= edit_end <= len(seq), "Require 1 <= edit_start <= edit_end <= sequence length")
    _require(type(top_n) is int and 1 <= top_n <= 20, "top_n must be an integer between 1 and 20")
    _require(compact_window_mode is None or type(compact_window_mode) is bool,
             "compact_window_mode must be True, False, or None")

    # Forward primers must end strictly before edit_start (0-based end <= edit_start - 1);
    # reverse primers must start strictly after edit_end (0-based start >= edit_end).
    fwd_end_limit = (
        edit_start - 1 - PRIMER_MIN_CLEARANCE_BP
        if compact_window_mode is False
        else edit_start - 1
    )
    rev_start_min = (
        edit_end + PRIMER_MIN_CLEARANCE_BP
        if compact_window_mode is False
        else edit_end
    )

    fwd_cache: dict[tuple[int, int], tuple[dict[str, Any], int, bool]] = {}
    for start in range(0, max(0, fwd_end_limit - PRIMER_MIN_NT + 1)):
        max_end = min(fwd_end_limit, start + PRIMER_MAX_NT)
        for end in range(start + PRIMER_MIN_NT, max_end + 1):
            screened = _screen_primer(seq, start, end, "primer_forward")
            if screened is not None:
                fwd_cache[(start, end)] = screened

    rev_cache: dict[tuple[int, int], tuple[dict[str, Any], int, bool]] = {}
    for start in range(rev_start_min, max(rev_start_min, len(seq) - PRIMER_MIN_NT + 1)):
        max_end = min(len(seq), start + PRIMER_MAX_NT)
        for end in range(start + PRIMER_MIN_NT, max_end + 1):
            screened = _screen_primer(seq, start, end, "primer_reverse")
            if screened is not None:
                rev_cache[(start, end)] = screened

    def evaluate(f_start: int, f_end: int, r_start: int, r_end: int, *, compact: bool) -> dict[str, Any] | None:
        f_entry = fwd_cache.get((f_start, f_end))
        r_entry = rev_cache.get((r_start, r_end))
        if f_entry is None or r_entry is None:
            return None
        forward, f_homo, f_dimer = f_entry
        reverse, r_homo, r_dimer = r_entry
        dimer_flags = []
        if f_dimer:
            dimer_flags.append("forward")
        if r_dimer:
            dimer_flags.append("reverse")
        tm_diff = round(abs(forward["tm_c"] - reverse["tm_c"]), 2)
        gc_dev = round(abs(forward["gc_pct"] - 50.0) + abs(reverse["gc_pct"] - 50.0), 2)
        homo_max = max(f_homo, r_homo)
        left_clear = edit_start - 1 - f_end
        right_clear = r_start - edit_end
        clearance_ok = left_clear >= PRIMER_MIN_CLEARANCE_BP and right_clear >= PRIMER_MIN_CLEARANCE_BP
        product_length = r_end - f_start
        warnings = []
        if compact:
            warnings.append("compact_window_mode: outside the standard 180-280 bp / 40 bp-clearance window.")
        elif not clearance_ok:
            warnings.append(f"Edit clearance is below {PRIMER_MIN_CLEARANCE_BP} bp.")
        if dimer_flags:
            warnings.append(f"Dimer caution ({', '.join(dimer_flags)}).")
        pair = {
            "forward": {k: v for k, v in forward.items() if k != "thermo_inputs"},
            "reverse": {k: v for k, v in reverse.items() if k != "thermo_inputs"},
            "product_length_bp": product_length,
            "product_span_1based": [f_start + 1, r_end],
            "left_clearance_bp": left_clear,
            "right_clearance_bp": right_clear,
            "edit_clearance_min_bp": min(left_clear, right_clear),
            "tm_diff_c": tm_diff,
            "tm_target_c": PRIMER_TARGET_TM_C,
            "compact_window": compact,
            "warnings": warnings,
            "_rank": (
                1 if compact else 0,
                -product_length if compact else abs(product_length - 230),
                tm_diff,
                abs(forward["tm_c"] - PRIMER_TARGET_TM_C) + abs(reverse["tm_c"] - PRIMER_TARGET_TM_C),
                gc_dev,
                homo_max,
                1 if dimer_flags else 0,
                f_start,
            ),
        }
        return pair

    standard = []
    if compact_window_mode is not True:
        std_f_limit = edit_start - 1 - PRIMER_MIN_CLEARANCE_BP
        std_r_min = edit_end + PRIMER_MIN_CLEARANCE_BP
        for f_start in range(0, max(0, std_f_limit - PRIMER_MIN_NT + 1)):
            for f_len in range(PRIMER_MIN_NT, PRIMER_MAX_NT + 1):
                f_end = f_start + f_len
                if f_end > std_f_limit:
                    break
                if (f_start, f_end) not in fwd_cache:
                    continue
                for product_len in range(PRIMER_STANDARD_MIN_BP, PRIMER_STANDARD_MAX_BP + 1):
                    r_end = f_start + product_len
                    if r_end > len(seq):
                        break
                    for r_len in range(PRIMER_MIN_NT, PRIMER_MAX_NT + 1):
                        r_start = r_end - r_len
                        if r_start < std_r_min or r_start <= f_end:
                            continue
                        pair = evaluate(f_start, f_end, r_start, r_end, compact=False)
                        if pair is not None:
                            standard.append(pair)

    auto_compact = compact_window_mode is None and not standard
    use_compact = compact_window_mode is True or auto_compact
    compact_pairs = []
    if use_compact:
        for f_start in range(0, max(0, edit_start - 1 - PRIMER_MIN_NT + 1)):
            for f_len in range(PRIMER_MIN_NT, PRIMER_MAX_NT + 1):
                f_end = f_start + f_len
                if f_end > edit_start - 1:
                    break
                if (f_start, f_end) not in fwd_cache:
                    continue
                for r_len in range(PRIMER_MIN_NT, PRIMER_MAX_NT + 1):
                    for r_end in range(len(seq), edit_end + r_len - 1, -1):
                        r_start = r_end - r_len
                        if r_start < edit_end or r_start <= f_end:
                            continue
                        pair = evaluate(f_start, f_end, r_start, r_end, compact=True)
                        if pair is not None:
                            compact_pairs.append(pair)
                            break
    candidates = compact_pairs if use_compact else standard
    candidates.sort(key=lambda item: item["_rank"])
    shortlist = candidates[:50]
    for pair in shortlist:
        cross = best_three_prime_cross_dimer(
            pair["forward"]["sequence_5to3"],
            pair["reverse"]["sequence_5to3"],
        )
        if cross is not None:
            pair["warnings"].append("Dimer caution (cross).")
            rank = list(pair["_rank"])
            rank[6] = 1
            pair["_rank"] = tuple(rank)
    shortlist.sort(key=lambda item: item["_rank"])
    pairs = shortlist[:top_n]
    for pair in pairs:
        pair.pop("_rank", None)
        pair["forward"]["notes"] = f"Amplicon forward primer; product {pair['product_length_bp']} bp."
        pair["reverse"]["notes"] = f"Amplicon reverse primer; product {pair['product_length_bp']} bp."
    warnings: list[str] = []
    compact = bool(pairs and pairs[0]["compact_window"])
    if auto_compact:
        warnings.append(
            "Input cannot meet the 180-280 bp standard window with 40 bp clearance; "
            "compact_window_mode auto-enabled and maximal edit-centred products preferred."
        )
    elif compact_window_mode is True:
        warnings.append("compact_window_mode requested; maximal edit-centred products preferred.")
    if not pairs:
        warnings.append("No primer pair satisfied the requested constraints.")
    if len(seq) <= 130:
        warnings.append("Short input: the full available edit-centred window is used.")
    notes = [
        "Order primers desalted at 25 nmol; resuspend and verify by In-Silico PCR or Primer-BLAST before use.",
        "Sanger sequencing needs at least 50 bp of readable product beyond the edit; NGS needs at least 25 bp.",
        "Standard products are 180-280 bp with at least 40 bp edit clearance.",
    ]
    oligos: list[dict[str, Any]] = []
    for index, pair in enumerate(pairs, start=1):
        for role, key in (("primer_forward", "forward"), ("primer_reverse", "reverse")):
            item = pair[key]
            oligos.append({
                "name": f"primer_pair{index}_{role}",
                "sequence_5to3": item["sequence_5to3"],
                "scale": "25nmol",
                "purification": "desalted",
                "role": role,
                "length_nt": item["length_nt"],
                "tm_c": item["tm_c"],
                "gc_pct": item["gc_pct"],
                "orientation": item["orientation"],
                "five_prime_phosphate": False,
                "notes": item["notes"] + f"; product {pair['product_length_bp']} bp; "
                         f"span {pair['product_span_1based'][0]}-{pair['product_span_1based'][1]}.",
            })
    return {
        "schema_id": "baseevidence-oligo-primers/1",
        "in_silico_only": True,
        "inputs": {
            "sequence_length": len(seq),
            "edit_start": edit_start,
            "edit_end": edit_end,
            "compact_window_mode": compact_window_mode,
            "top_n": top_n,
        },
        "compact_window_mode": compact,
        "pairs": pairs,
        "oligos": oligos,
        "warnings": warnings,
        "notes": notes,
        "verification": {
            "pair_count": len(pairs),
            "target_tm_c": PRIMER_TARGET_TM_C,
            "standard_window_bp": [PRIMER_STANDARD_MIN_BP, PRIMER_STANDARD_MAX_BP],
            "minimum_clearance_bp": PRIMER_MIN_CLEARANCE_BP,
        },
    }
