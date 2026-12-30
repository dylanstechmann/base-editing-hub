"""Exact pure-stdlib nearest-neighbour duplex, dimer, and hairpin thermodynamics."""

from __future__ import annotations

import math
from typing import Any

DNA_ALPHABET = frozenset("ACGT")
COMPLEMENT: dict[str, str] = {"A": "T", "C": "G", "G": "C", "T": "A"}
RNA_COMPLEMENT: dict[str, str] = {"A": "U", "U": "A", "C": "G", "G": "C"}
GAS_CONSTANT = 1.98720425864083
REFERENCE_TEMPERATURE_K = 310.15
POLYMERS = ("dna_dna", "rna_dna")

DNA_NN: dict[str, tuple[float, float]] = {
    "AA": (-7.9, -22.2),
    "AT": (-7.2, -20.4),
    "TA": (-7.2, -21.3),
    "CA": (-8.5, -22.7),
    "GT": (-8.4, -22.4),
    "CT": (-7.8, -21.0),
    "GA": (-8.2, -22.2),
    "CG": (-10.6, -27.2),
    "GC": (-9.8, -24.4),
    "GG": (-8.0, -19.9),
}

RNA_DNA_NN: dict[str, tuple[float, float]] = {
    "AA": (-7.8, -21.9),
    "AC": (-5.9, -12.3),
    "AG": (-9.1, -23.5),
    "AT": (-8.3, -23.9),
    "CA": (-9.0, -26.1),
    "CC": (-9.3, -23.2),
    "CG": (-16.3, -47.1),
    "CT": (-7.0, -19.7),
    "GA": (-5.5, -13.5),
    "GC": (-8.0, -17.1),
    "GG": (-12.8, -31.9),
    "GT": (-7.8, -21.6),
    "TA": (-7.8, -23.2),
    "TC": (-8.6, -22.9),
    "TG": (-10.4, -28.4),
    "TT": (-11.5, -36.4),
}

DNA_INIT_GC = (0.1, -2.8)
DNA_INIT_AT = (2.3, 4.1)
DNA_TERMINAL_AT = (2.2, 6.9)
DNA_SYMMETRY = (0.0, -1.4)
RNA_DNA_INIT = (1.9, -3.9)

# SantaLucia & Hicks (Annu Rev Biophys Biomol Struct 2004, Table 4) DNA hairpin loop
# initiation penalties (deltaG_37 in kcal/mol at 1 M Na+), linearly interpolated between
# published table knots (3..30 nt) and extended via Eq. 7 (2.44 * R * T * ln(n / 30)) above 30 nt.
HAIRPIN_LOOP_DG37: dict[int, float] = {
    3: 3.5,
    4: 3.5,
    5: 3.3,
    6: 4.0,
    7: 4.2,
    8: 4.3,
    9: 4.5,
    10: 4.6,
    11: 4.8,
    12: 5.0,
    13: 5.05,
    14: 5.1,
    15: 5.2,
    16: 5.3,
    17: 5.4,
    18: 5.5,
    19: 5.6,
    20: 5.7,
    21: 5.78,
    22: 5.86,
    23: 5.94,
    24: 6.02,
    25: 6.1,
    26: 6.14,
    27: 6.18,
    28: 6.22,
    29: 6.26,
    30: 6.3,
}
HAIRPIN_TRILOOP_CLOSING_AT_DG37 = 0.5


def _round_to(value: float, digits: int) -> float:
    factor = 10**digits
    return math.floor(value * factor + 0.5) / factor


def _reverse_complement_dna(sequence: str) -> str:
    return "".join(COMPLEMENT[base] for base in reversed(sequence))


def _normalize(sequence: str) -> str:
    if not isinstance(sequence, str):
        raise ValueError("sequence must be a string")
    cleaned = "".join(sequence.split()).upper()
    if len(cleaned) < 2:
        raise ValueError("sequence must be at least 2 nt")
    invalid = sorted({base for base in cleaned if base not in DNA_ALPHABET})
    if invalid:
        raise ValueError(f"sequence contains non-ACGT characters: {', '.join(invalid)}")
    return cleaned


def _step_parameters(table: dict[str, tuple[float, float]], step: str, *, symmetric: bool = True) -> tuple[float, float]:
    normalized = step.replace("U", "T")
    if normalized in table:
        return table[normalized]
    if not symmetric:
        raise ValueError(f"Missing asymmetric nearest-neighbour step: {step}")
    return table[_reverse_complement_dna(normalized)]


def _duplex_terms(sequence: str, polymer: str) -> tuple[float, float]:
    if polymer == "dna_dna":
        table = DNA_NN
        symmetric = True
        delta_h = 0.0
        delta_s = 0.0
        for base in (sequence[0], sequence[-1]):
            init_h, init_s = DNA_INIT_GC if base in "GC" else DNA_INIT_AT
            delta_h += init_h
            delta_s += init_s
        if sequence == _reverse_complement_dna(sequence):
            delta_s += DNA_SYMMETRY[1]
    else:
        # Sugimoto et al. (1995) RNA:DNA nearest-neighbour table is indexed directly by
        # the 5'->3' RNA strand (passed here in ACGT alphabet with T representing rU).
        table = RNA_DNA_NN
        symmetric = False
        delta_h, delta_s = RNA_DNA_INIT
    for index in range(len(sequence) - 1):
        step_h, step_s = _step_parameters(table, sequence[index : index + 2], symmetric=symmetric)
        delta_h += step_h
        delta_s += step_s
    return delta_h, delta_s


def _hairpin_loop_dg37(loop_length: int) -> float:
    if loop_length < 3:
        raise ValueError("hairpin loop_length must be at least 3 nt")
    if loop_length in HAIRPIN_LOOP_DG37:
        return HAIRPIN_LOOP_DG37[loop_length]
    return 6.3 + 2.44 * (GAS_CONSTANT / 1000.0) * REFERENCE_TEMPERATURE_K * math.log(loop_length / 30.0)


def _hairpin_thermo(
    stem_sequence: str,
    loop_length: int,
    *,
    na_mm: float = 50.0,
    mg_mm: float = 1.5,
    dntp_mm: float = 0.0,
    k_mm: float = 0.0,
    tris_mm: float = 0.0,
) -> dict[str, Any]:
    """Unimolecular SantaLucia & Hicks (2004, Table 4 / Eqs. 7-8) DNA hairpin stem + loop model."""
    na_eq_mm = float(na_mm) + float(k_mm) + float(tris_mm) / 2.0 + 120.0 * math.sqrt(max(0.0, float(mg_mm) - float(dntp_mm)))
    delta_h = 0.0
    delta_s = 0.0
    for index in range(len(stem_sequence) - 1):
        step_h, step_s = _step_parameters(DNA_NN, stem_sequence[index : index + 2], symmetric=True)
        delta_h += step_h
        delta_s += step_s
    if stem_sequence[0] in "AT":
        delta_h += DNA_TERMINAL_AT[0]
        delta_s += DNA_TERMINAL_AT[1]
    if na_eq_mm > 0:
        delta_s += 0.368 * (len(stem_sequence) - 1) * math.log(na_eq_mm / 1000.0)
    loop_dg37 = _hairpin_loop_dg37(loop_length)
    if loop_length == 3 and stem_sequence[-1] in "AT":
        loop_dg37 += HAIRPIN_TRILOOP_CLOSING_AT_DG37
    delta_s += -(loop_dg37 * 1000.0) / REFERENCE_TEMPERATURE_K
    delta_g37 = delta_h - REFERENCE_TEMPERATURE_K * delta_s / 1000.0
    tm_c = (delta_h * 1000.0) / delta_s - 273.15 if delta_s != 0 else None
    return {
        "delta_h_kcal": _round_to(delta_h, 3),
        "delta_s_cal": _round_to(delta_s, 3),
        "delta_g37_kcal": _round_to(delta_g37, 3),
        "loop_penalty_kcal": _round_to(loop_dg37, 3),
        "tm_c": None if tm_c is None else _round_to(tm_c, 2),
        "model": "santalucia_2004_unimolecular",
    }


def duplex_thermo(
    sequence: str,
    *,
    polymer: str = "dna_dna",
    na_mm: float = 50.0,
    mg_mm: float = 1.5,
    dntp_mm: float = 0.0,
    k_mm: float = 0.0,
    tris_mm: float = 0.0,
    oligo_each_nm: float = 250.0,
) -> dict[str, Any]:
    """Return exact nearest-neighbour thermochemistry using the declared CT convention.

    Non-self-complementary duplexes use ``CT = 2 * oligo_each_nm`` and
    ``Tm = dH / (dS + R ln(CT / 4))``. Self-complementary duplexes use
    ``CT = oligo_each_nm`` and ``R ln(CT)``.
    """
    if polymer not in POLYMERS:
        raise ValueError(f"polymer must be one of: {', '.join(POLYMERS)}")
    seq = _normalize(sequence)
    for label, value in (
        ("na_mm", na_mm),
        ("mg_mm", mg_mm),
        ("dntp_mm", dntp_mm),
        ("k_mm", k_mm),
        ("tris_mm", tris_mm),
    ):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise ValueError(f"{label} must be a non-negative finite number")
    if isinstance(oligo_each_nm, bool) or not isinstance(oligo_each_nm, (int, float)) or not math.isfinite(oligo_each_nm) or oligo_each_nm <= 0:
        raise ValueError("oligo_each_nm must be a positive finite number")

    na_eq_mm = float(na_mm) + float(k_mm) + float(tris_mm) / 2.0 + 120.0 * math.sqrt(max(0.0, float(mg_mm) - float(dntp_mm)))
    delta_h, delta_s = _duplex_terms(seq, polymer)
    if na_eq_mm > 0:
        delta_s += 0.368 * (len(seq) - 1) * math.log(na_eq_mm / 1000.0)
    delta_g37 = delta_h - REFERENCE_TEMPERATURE_K * delta_s / 1000.0
    self_complementary = polymer == "dna_dna" and seq == _reverse_complement_dna(seq)

    tm_c: float | None = None
    if na_eq_mm > 0:
        ct_molar = float(oligo_each_nm) * 1e-9
        if self_complementary:
            concentration_term = GAS_CONSTANT * math.log(ct_molar)
        else:
            concentration_term = GAS_CONSTANT * math.log(2.0 * ct_molar / 4.0)
        denominator = delta_s + concentration_term
        if denominator != 0:
            tm_c = (delta_h * 1000.0) / denominator - 273.15

    gc_pct = 100.0 * sum(1 for base in seq if base in "GC") / len(seq)
    return {
        "polymer": polymer,
        "length_nt": len(seq),
        "delta_h_kcal": _round_to(delta_h, 3),
        "delta_s_cal": _round_to(delta_s, 3),
        "delta_g37_kcal": _round_to(delta_g37, 3),
        "tm_c": None if tm_c is None else _round_to(tm_c, 2),
        "gc_pct": _round_to(gc_pct, 2),
        "na_eq_mm": _round_to(na_eq_mm, 1),
        "self_complementary": self_complementary,
        "inputs": {
            "polymer": polymer,
            "na_mm": float(na_mm),
            "mg_mm": float(mg_mm),
            "dntp_mm": float(dntp_mm),
            "k_mm": float(k_mm),
            "tris_mm": float(tris_mm),
            "oligo_each_nm": float(oligo_each_nm),
        },
    }


def calculate_duplex_tm_c(
    sequence: str,
    *,
    polymer: str = "dna_dna",
    na_mm: float = 50.0,
    mg_mm: float = 1.5,
    dntp_mm: float = 0.0,
    k_mm: float = 0.0,
    tris_mm: float = 0.0,
    oligo_each_nm: float = 250.0,
) -> dict[str, Any]:
    """Public Tm entry point; identical to :func:`duplex_thermo`."""
    return duplex_thermo(
        sequence,
        polymer=polymer,
        na_mm=na_mm,
        mg_mm=mg_mm,
        dntp_mm=dntp_mm,
        k_mm=k_mm,
        tris_mm=tris_mm,
        oligo_each_nm=oligo_each_nm,
    )


def _alignment_record(seq_a: str, seq_b: str, offset: int, a_lo: int, a_hi: int, b_lo: int, b_hi: int) -> dict[str, Any]:
    b_rc = _reverse_complement_dna(seq_b)
    a_segment = seq_a[a_lo:a_hi]
    b_segment = b_rc[b_lo:b_hi]
    run_len = 0
    run_start = 0
    current_len = 0
    current_start = 0
    total_pairs = 0
    for index, (a_base, b_base) in enumerate(zip(a_segment, b_segment)):
        if a_base == b_base:
            total_pairs += 1
            if current_len == 0:
                current_start = index
            current_len += 1
            if current_len > run_len:
                run_len = current_len
                run_start = current_start
        else:
            current_len = 0
    run_end = run_start + run_len
    paired_segment_a = a_segment[run_start:run_end]
    paired_segment_b = _reverse_complement_dna(b_segment[run_start:run_end])
    three_prime_run_a = 0
    if a_hi == len(seq_a):
        idx = len(a_segment) - 1
        while idx >= 0 and a_segment[idx] == b_segment[idx]:
            three_prime_run_a += 1
            idx -= 1
    three_prime_run_b = 0
    if b_lo == 0:
        idx = 0
        while idx < len(a_segment) and a_segment[idx] == b_segment[idx]:
            three_prime_run_b += 1
            idx += 1
    a_three_prime_paired = three_prime_run_a >= 1
    b_three_prime_paired = three_prime_run_b >= 1
    three_prime_paired_bases = max(three_prime_run_a, three_prime_run_b)
    extendable = three_prime_paired_bases >= 3
    return {
        "offset": offset,
        "a_span_1based": [a_lo + 1, a_hi],
        "b_span_1based": [len(seq_b) - b_hi + 1, len(seq_b) - b_lo],
        "overlap_length": len(a_segment),
        "paired_bases": run_len,
        "total_paired_bases": total_pairs,
        "mismatches": len(a_segment) - total_pairs,
        "paired_segment_a": paired_segment_a,
        "paired_segment_b": paired_segment_b,
        "three_prime_paired_a": a_three_prime_paired,
        "three_prime_paired_b": b_three_prime_paired,
        "three_prime_paired": a_three_prime_paired or b_three_prime_paired,
        "both_three_prime_paired": a_three_prime_paired and b_three_prime_paired,
        "three_prime_paired_bases_a": three_prime_run_a,
        "three_prime_paired_bases_b": three_prime_run_b,
        "three_prime_paired_bases": three_prime_paired_bases,
        "extendable": extendable,
    }


def _best_dimer_alignment(seq_a: str, seq_b: str, *, min_paired: int, require_extendable: bool = False) -> dict[str, Any] | None:
    if isinstance(min_paired, bool) or not isinstance(min_paired, int) or min_paired < 1:
        raise ValueError("min_paired must be at least 1")
    b_rc = _reverse_complement_dna(seq_b)
    best: dict[str, Any] | None = None
    best_key: tuple[Any, ...] | None = None
    min_3p = max(3, min_paired)
    for offset in range(-(len(seq_a) - 1), len(b_rc)):
        a_lo = max(0, -offset)
        b_lo = max(0, offset)
        overlap = min(len(seq_a) - a_lo, len(b_rc) - b_lo)
        if overlap < min_paired:
            continue
        a_hi = a_lo + overlap
        b_hi = b_lo + overlap
        record = _alignment_record(seq_a, seq_b, offset, a_lo, a_hi, b_lo, b_hi)
        if record["paired_bases"] < min_paired:
            continue
        if require_extendable and (not record["extendable"] or record["three_prime_paired_bases"] < min_3p):
            continue
        if require_extendable:
            key: tuple[Any, ...] = (
                -record["three_prime_paired_bases"],
                -record["paired_bases"],
                -record["total_paired_bases"],
                record["mismatches"],
                -record["overlap_length"],
                abs(offset),
                offset,
            )
        else:
            key = (
                -record["paired_bases"],
                0 if record["extendable"] else 1,
                -record["three_prime_paired_bases"],
                -record["total_paired_bases"],
                record["mismatches"],
                -record["overlap_length"],
                abs(offset),
                offset,
            )
        if best_key is None or key < best_key:
            best_key = key
            best = record
    return best


def best_duplex_alignment(seq_a: str, seq_b: str, *, min_paired: int = 3) -> dict[str, Any] | None:
    """Return the longest contiguous complementary alignment between two oligos.

    ``seq_a`` is slid across the reverse complement of ``seq_b`` in both
    directions so either 3' end can pair. A 3' dimer is only called when a 3'
    terminal base pairs, and ``extendable`` requires at least three contiguous
    paired bases from a 3' end.
    """
    a = _normalize(seq_a)
    b = _normalize(seq_b)
    record = _best_dimer_alignment(a, b, min_paired=min_paired)
    if record is None:
        return None
    record = dict(record)
    record["reverse_orientation"] = False
    return record


def best_self_dimer(sequence: str) -> dict[str, Any] | None:
    """Align a sequence against a second antiparallel copy of itself.

    The same physical molecule is represented by the reverse complement, so the
    zero-offset full-length duplex is a valid (and typically maximal) self-dimer.
    """
    seq = _normalize(sequence)
    return best_duplex_alignment(seq, seq, min_paired=3)


def best_three_prime_self_dimer(sequence: str) -> dict[str, Any] | None:
    seq = _normalize(sequence)
    return _best_dimer_alignment(seq, seq, min_paired=3, require_extendable=True)


def best_three_prime_cross_dimer(seq_a: str, seq_b: str) -> dict[str, Any] | None:
    """Return the strongest 3'-terminal extendable (>=3 bp) cross-dimer alignment, if any."""
    a = _normalize(seq_a)
    b = _normalize(seq_b)
    return _best_dimer_alignment(a, b, min_paired=3, require_extendable=True)


def best_hairpin(sequence: str) -> dict[str, Any] | None:
    """Scan for i<j hairpins with a loop of at least 3 nt and a stem of at least 3 bp."""
    seq = _normalize(sequence)
    best: dict[str, Any] | None = None
    for left in range(len(seq)):
        for right in range(left + 4, len(seq)):
            stem = 0
            while left - stem >= 0 and right + stem < len(seq) and seq[left - stem] == COMPLEMENT[seq[right + stem]]:
                stem += 1
            if stem < 3:
                continue
            left_arm = seq[left - stem + 1 : left + 1]
            right_arm = seq[right : right + stem]
            loop_length = right - left - 1
            thermo = _hairpin_thermo(left_arm, loop_length)
            record = {
                "left_arm_start_1based": left - stem + 2,
                "left_arm_end_1based": left + 1,
                "right_arm_start_1based": right + 1,
                "right_arm_end_1based": right + stem,
                "loop_length": loop_length,
                "stem_length": stem,
                "stem_sequence": left_arm,
                "stem_reverse_complement": right_arm,
                "delta_g37_kcal": thermo["delta_g37_kcal"],
                "loop_penalty_kcal": thermo["loop_penalty_kcal"],
                "tm_c": thermo["tm_c"],
                "model": thermo["model"],
            }
            if best is None or (
                record["delta_g37_kcal"],
                -record["stem_length"],
                record["loop_length"],
                record["left_arm_start_1based"],
            ) < (
                best["delta_g37_kcal"],
                -best["stem_length"],
                best["loop_length"],
                best["left_arm_start_1based"],
            ):
                best = record
    return best


def _longest_homopolymer(sequence: str) -> int:
    longest = 1
    current = 1
    for index in range(1, len(sequence)):
        if sequence[index] == sequence[index - 1]:
            current += 1
            longest = max(longest, current)
        else:
            current = 1
    return longest


def assess_oligo(sequence: str, *, partner: str | None = None) -> dict[str, Any]:
    """Return deterministic sequence-quality, Tm, dimer, and hairpin metrics."""
    seq = _normalize(sequence)
    thermo = calculate_duplex_tm_c(seq)
    warnings: list[str] = []
    if len(seq) < 18 or len(seq) > 30:
        warnings.append("Length outside the typical 18-30 nt primer range.")
    if not (40.0 <= thermo["gc_pct"] <= 60.0):
        warnings.append("GC percentage outside the typical 40-60% range.")
    if _longest_homopolymer(seq) >= 4:
        warnings.append("Homopolymer run of 4 or more bases.")
    if seq[-1] not in "GC":
        warnings.append("No 3' G/C clamp.")
    if thermo["tm_c"] is not None and (thermo["tm_c"] < 55.0 or thermo["tm_c"] > 70.0):
        warnings.append("Tm outside the typical PCR range (55-70 C).")

    self_dimer = best_self_dimer(seq)
    three_prime = best_three_prime_self_dimer(seq)
    if three_prime is not None:
        warnings.append("3' self-dimer with at least 3 contiguous 3' pairs.")
    hairpin = best_hairpin(seq)
    if hairpin is not None:
        warnings.append("Hairpin with a stem of at least 3 bp.")

    cross_dimer = None
    three_prime_cross_dimer = None
    if partner is not None:
        partner_seq = _normalize(partner)
        cross_dimer = best_duplex_alignment(seq, partner_seq, min_paired=3)
        three_prime_cross_dimer = best_three_prime_cross_dimer(seq, partner_seq)
        if three_prime_cross_dimer is not None:
            warnings.append("Extendable cross-dimer with the partner oligo.")

    return {
        "sequence": seq,
        "length_nt": len(seq),
        "gc_pct": thermo["gc_pct"],
        "longest_homopolymer": _longest_homopolymer(seq),
        "three_prime_gc_clamp": seq[-1] in "GC",
        "tm_c": thermo["tm_c"],
        "delta_h_kcal": thermo["delta_h_kcal"],
        "delta_s_cal": thermo["delta_s_cal"],
        "delta_g37_kcal": thermo["delta_g37_kcal"],
        "na_eq_mm": thermo["na_eq_mm"],
        "thermal_inputs": thermo["inputs"],
        "self_dimer": self_dimer,
        "three_prime_self_dimer": three_prime,
        "hairpin": hairpin,
        "cross_dimer": cross_dimer,
        "three_prime_cross_dimer": three_prime_cross_dimer,
        "warnings": warnings,
        "checks": {
            "length_18_to_30": 18 <= len(seq) <= 30,
            "gc_40_to_60": 40.0 <= thermo["gc_pct"] <= 60.0,
            "homopolymer_max_3": _longest_homopolymer(seq) <= 3,
            "three_prime_gc_clamp": seq[-1] in "GC",
            "tm_55_to_70": thermo["tm_c"] is not None and 55.0 <= thermo["tm_c"] <= 70.0,
        },
    }
