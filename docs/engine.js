/**
 * Pure ES-module browser/Node computational engine for Base Editing Hub.
 * Mirrors src/baseevidence/{site_analysis,prime_editing,reversible_editors,offtarget_scanner,mosaicism,multiplex,delivery,strategy}.py
 * and is verified for exact parity via tests/test_web_parity.py.
 */

export const COMPLEMENT = { A: "T", C: "G", G: "C", T: "A" };
export const RNA_COMPLEMENT = { A: "U", U: "A", C: "G", G: "C" };

export const IUPAC_MAP = {
  A: "A", C: "C", G: "G", T: "T",
  R: "AG", Y: "CT", S: "GC", W: "AT", K: "GT", M: "AC",
  B: "CGT", D: "AGT", H: "ACT", V: "ACG", N: "ACGT",
};

export const STANDARD_CODON_TABLE = {
  TTT: "F", TTC: "F", TTA: "L", TTG: "L",
  TCT: "S", TCC: "S", TCA: "S", TCG: "S",
  TAT: "Y", TAC: "Y", TAA: "*", TAG: "*",
  TGT: "C", TGC: "C", TGA: "*", TGG: "W",
  CTT: "L", CTC: "L", CTA: "L", CTG: "L",
  CCT: "P", CCC: "P", CCA: "P", CCG: "P",
  CAT: "H", CAC: "H", CAA: "Q", CAG: "Q",
  CGT: "R", CGC: "R", CGA: "R", CGG: "R",
  ATT: "I", ATC: "I", ATA: "I", ATG: "M",
  ACT: "T", ACC: "T", ACA: "T", ACG: "T",
  AAT: "N", AAC: "N", AAA: "K", AAG: "K",
  AGT: "S", AGC: "S", AGA: "R", AGG: "R",
  GTT: "V", GTC: "V", GTA: "V", GTG: "V",
  GCT: "A", GCC: "A", GCA: "A", GCG: "A",
  GAT: "D", GAC: "D", GAA: "E", GAG: "E",
  GGT: "G", GGC: "G", GGA: "G", GGG: "G",
};

export const EDITOR_PRESETS = {
  spcas9_ngg: {
    name: "spcas9_ngg", cas_scaffold: "SpCas9", pam: "NGG", protospacer_length: 20,
    window_start: 4, window_end: 8, chemistries: ["ABE", "CBE"],
    notes: "Canonical SpCas9 NGG scaffold (BE4max / ABE7.10 / ABE8e core window 4-8).",
  },
  spcas9_abe8e_y149v: {
    name: "spcas9_abe8e_y149v", cas_scaffold: "SpCas9", pam: "NGG", protospacer_length: 20,
    window_start: 4, window_end: 7, chemistries: ["ABE"],
    notes: "Narrowed-window ABE8e-Y149V variant (Sun et al., 2026; core window 4-7).",
  },
  spcas9_ye1_cbe: {
    name: "spcas9_ye1_cbe", cas_scaffold: "SpCas9", pam: "NGG", protospacer_length: 20,
    window_start: 5, window_end: 7, chemistries: ["CBE"],
    notes: "Narrowed high-fidelity YE1 cytosine base editor (Doman et al., 2020; core window 5-7).",
  },
  spg_ngn: {
    name: "spg_ngn", cas_scaffold: "SpG", pam: "NGN", protospacer_length: 20,
    window_start: 4, window_end: 8, chemistries: ["ABE", "CBE"],
    notes: "Relaxed-PAM SpG variant recognizing NGN (Walton et al., 2020).",
  },
  spg_ngg: {
    name: "spg_ngg", cas_scaffold: "SpG", pam: "NGG", protospacer_length: 20,
    window_start: 4, window_end: 8, chemistries: ["ABE", "CBE"],
    notes: "SpG using only canonical NGG PAMs (subset of the NGN SpG preset).",
  },
  spry_nrn: {
    name: "spry_nrn", cas_scaffold: "SpRY", pam: "NRN", protospacer_length: 20,
    window_start: 4, window_end: 8, chemistries: ["ABE", "CBE"],
    notes: "Near-PAMless SpRY preferred NRN motifs (Walton et al., 2020); higher off-target screening burden.",
  },
  sacas9_nngrrt: {
    name: "sacas9_nngrrt", cas_scaffold: "SaCas9", pam: "NNGRRT", protospacer_length: 21,
    window_start: 4, window_end: 12, chemistries: ["ABE", "CBE"],
    notes: "Compact SaCas9 scaffold (21 nt protospacer, NNGRRT PAM, broader activity window 4-12).",
  },
  spcas9_opti_cgbe: {
    name: "spcas9_opti_cgbe", cas_scaffold: "SpCas9", pam: "NGG", protospacer_length: 20,
    window_start: 4, window_end: 7, chemistries: ["CGBE"],
    notes: "Optimized YE1/UNG C-to-G transversion base editor (OPTI-CGBE, Yuan et al., Nat Commun 2021; window 4-7, WCW/TCW/CCN motif-dependent).",
  },
  spg_opti_cgbe: {
    name: "spg_opti_cgbe", cas_scaffold: "SpG", pam: "NGN", protospacer_length: 20,
    window_start: 4, window_end: 7, chemistries: ["CGBE"],
    notes: "Relaxed-PAM SpG/Cas9n-NG OPTI-CGBE variant recognizing NGN PAMs (window 4-7; Yuan et al., 2021).",
  },
  spcas9_aybe_v3: {
    name: "spcas9_aybe_v3", cas_scaffold: "SpCas9", pam: "NGG", protospacer_length: 20,
    window_start: 5, window_end: 8, chemistries: ["AYBE"],
    notes: "AYBEv3 TadA-8e-nCas9(D10A)-MPGv3 (Tong et al., 2023; Addgene #193967); window 5-8 with position-dependent A>C/A>T bias.",
  },
  spg_aybe_v3: {
    name: "spg_aybe_v3", cas_scaffold: "SpG", pam: "NGN", protospacer_length: 20,
    window_start: 5, window_end: 8, chemistries: ["AYBE"],
    notes: "SpG-PAM extrapolation of the AYBEv3 TadA-8e-nCas9(D10A)-MPGv3 architecture (Addgene #193967); SpG is an architecture extrapolation, not a separately published SpG-AYBE.",
  },
};

const ADAR_5P_SCORE = { U: 1.0, A: 0.75, C: 0.6, G: 0.15, null: 0.5 };
const ADAR_3P_SCORE = { G: 1.0, C: 0.75, A: 0.7, U: 0.55, null: 0.5 };

const PROMOTER_WINDOWS = {
  crispri: { eligible: [-50, 300], peak: [25, 75] },
  crispra: { eligible: [-400, -50], peak: [-200, -75] },
};

const CELL_STATES = [
  "homozygous_intended_only",
  "heterozygous_intended_only",
  "edited_with_bystander",
  "unedited",
];

function roundTo(val, digits) {
  const factor = 10 ** digits;
  return Math.round(val * factor) / factor;
}

export function reverseComplement(seq) {
  let out = "";
  for (let i = seq.length - 1; i >= 0; i -= 1) {
    out += COMPLEMENT[seq[i]];
  }
  return out;
}

export function normalizeDna(sequence) {
  if (typeof sequence !== "string") throw new Error("sequence must be a string");
  const cleaned = sequence.replace(/\s+/g, "").toUpperCase();
  if (!cleaned) throw new Error("sequence must be nonempty");
  for (const ch of cleaned) {
    if (!COMPLEMENT[ch]) throw new Error(`sequence contains non-ACGT character: ${ch}`);
  }
  return cleaned;
}

function normalizeRna(sequence) {
  if (typeof sequence !== "string") throw new Error("sequence must be a string");
  const cleaned = sequence.replace(/\s+/g, "").toUpperCase().replaceAll("T", "U");
  if (!cleaned) throw new Error("sequence must be nonempty");
  for (const ch of cleaned) {
    if (!RNA_COMPLEMENT[ch]) throw new Error(`RNA sequence contains invalid character: ${ch}`);
  }
  return cleaned;
}

function matchesIupac(candidate, pattern) {
  if (candidate.length !== pattern.length) return false;
  for (let i = 0; i < pattern.length; i += 1) {
    if (!IUPAC_MAP[pattern[i]].includes(candidate[i])) return false;
  }
  return true;
}

function gcFraction(seq) {
  if (!seq.length) return 0;
  let gc = 0;
  for (const b of seq) if (b === "G" || b === "C") gc += 1;
  return roundTo(gc / seq.length, 4);
}

const DNA_NN = {
  AA: [-7.9, -22.2], AT: [-7.2, -20.4], TA: [-7.2, -21.3], CA: [-8.5, -22.7],
  GT: [-8.4, -22.4], CT: [-7.8, -21.0], GA: [-8.2, -22.2], CG: [-10.6, -27.2],
  GC: [-9.8, -24.4], GG: [-8.0, -19.9],
};
const RNA_DNA_NN = {
  AA: [-7.8, -21.9], AC: [-5.9, -12.3], AG: [-9.1, -23.5], AT: [-8.3, -23.9],
  CA: [-9.0, -26.1], CC: [-9.3, -23.2], CG: [-16.3, -47.1], CT: [-7.0, -19.7],
  GA: [-5.5, -13.5], GC: [-8.0, -17.1], GG: [-12.8, -31.9], GT: [-7.8, -21.6],
  TA: [-7.8, -23.2], TC: [-8.6, -22.9], TG: [-10.4, -28.4], TT: [-11.5, -36.4],
};
const DNA_TERMINAL_AT = [2.2, 6.9];
// SantaLucia & Hicks (Annu Rev Biophys Biomol Struct 2004, Table 4) DNA hairpin loop
// initiation penalties (kcal/mol at 1 M Na+), linearly interpolated between published knots.
const HAIRPIN_LOOP_DG37 = {
  3: 3.5, 4: 3.5, 5: 3.3, 6: 4.0, 7: 4.2, 8: 4.3, 9: 4.5,
  10: 4.6, 11: 4.8, 12: 5.0, 13: 5.05, 14: 5.1, 15: 5.2,
  16: 5.3, 17: 5.4, 18: 5.5, 19: 5.6, 20: 5.7, 21: 5.78,
  22: 5.86, 23: 5.94, 24: 6.02, 25: 6.1, 26: 6.14, 27: 6.18,
  28: 6.22, 29: 6.26, 30: 6.3,
};
const HAIRPIN_TRILOOP_CLOSING_AT_DG37 = 0.5;
const GAS_CONSTANT = 1.98720425864083;
const REFERENCE_TEMPERATURE_K = 310.15;

function stepParameters(table, step, symmetric = true) {
  const normalized = step.replaceAll("U", "T");
  if (Object.prototype.hasOwnProperty.call(table, normalized)) return table[normalized];
  if (!symmetric) throw new Error(`Missing asymmetric nearest-neighbour step: ${step}`);
  return table[reverseComplement(normalized)];
}

function duplexTerms(sequence, polymer) {
  let table; let symmetric; let deltaH; let deltaS;
  if (polymer === "dna_dna") {
    table = DNA_NN;
    symmetric = true;
    deltaH = 0;
    deltaS = 0;
    for (const base of [sequence[0], sequence[sequence.length - 1]]) {
      const init = base === "G" || base === "C" ? [0.1, -2.8] : [2.3, 4.1];
      deltaH += init[0];
      deltaS += init[1];
    }
    if (sequence === reverseComplement(sequence)) deltaS += -1.4;
  } else {
    table = RNA_DNA_NN;
    symmetric = false;
    [deltaH, deltaS] = [1.9, -3.9];
  }
  for (let i = 0; i < sequence.length - 1; i += 1) {
    const [stepH, stepS] = stepParameters(table, sequence.slice(i, i + 2), symmetric);
    deltaH += stepH;
    deltaS += stepS;
  }
  return [deltaH, deltaS];
}

function hairpinLoopDg37(loopLength) {
  if (loopLength < 3) throw new Error("hairpin loop_length must be at least 3 nt");
  if (Object.prototype.hasOwnProperty.call(HAIRPIN_LOOP_DG37, loopLength)) return HAIRPIN_LOOP_DG37[loopLength];
  return 6.3 + 2.44 * (GAS_CONSTANT / 1000) * REFERENCE_TEMPERATURE_K * Math.log(loopLength / 30);
}

function hairpinThermo(stemSequence, loopLength, {
  naMm = 50.0,
  mgMm = 1.5,
  dntpMm = 0.0,
  kMm = 0.0,
  trisMm = 0.0,
} = {}) {
  const naEqMm = naMm + kMm + trisMm / 2 + 120 * Math.sqrt(Math.max(0, mgMm - dntpMm));
  let deltaH = 0;
  let deltaS = 0;
  for (let i = 0; i < stemSequence.length - 1; i += 1) {
    const [stepH, stepS] = stepParameters(DNA_NN, stemSequence.slice(i, i + 2), true);
    deltaH += stepH;
    deltaS += stepS;
  }
  if (stemSequence[0] === "A" || stemSequence[0] === "T") {
    deltaH += DNA_TERMINAL_AT[0];
    deltaS += DNA_TERMINAL_AT[1];
  }
  if (naEqMm > 0) deltaS += 0.368 * (stemSequence.length - 1) * Math.log(naEqMm / 1000);
  let loopDg37 = hairpinLoopDg37(loopLength);
  const closingBase = stemSequence[stemSequence.length - 1];
  if (loopLength === 3 && (closingBase === "A" || closingBase === "T")) {
    loopDg37 += HAIRPIN_TRILOOP_CLOSING_AT_DG37;
  }
  deltaS += -(loopDg37 * 1000) / REFERENCE_TEMPERATURE_K;
  const deltaG37 = deltaH - (REFERENCE_TEMPERATURE_K * deltaS) / 1000;
  const tmC = deltaS !== 0 ? (deltaH * 1000) / deltaS - 273.15 : null;
  return {
    delta_h_kcal: roundTo(deltaH, 3),
    delta_s_cal: roundTo(deltaS, 3),
    delta_g37_kcal: roundTo(deltaG37, 3),
    loop_penalty_kcal: roundTo(loopDg37, 3),
    tm_c: tmC === null ? null : roundTo(tmC, 2),
    model: "santalucia_2004_unimolecular",
  };
}

export function duplexThermo(sequence, {
  polymer = "dna_dna",
  naMm = 50.0,
  mgMm = 1.5,
  dntpMm = 0.0,
  kMm = 0.0,
  trisMm = 0.0,
  oligoEachNm = 250.0,
} = {}) {
  if (polymer !== "dna_dna" && polymer !== "rna_dna") throw new Error("polymer must be dna_dna or rna_dna");
  const seq = normalizeDna(sequence);
  for (const value of [naMm, mgMm, dntpMm, kMm, trisMm]) {
    if (typeof value !== "number" || !Number.isFinite(value) || value < 0) throw new Error("salt inputs must be non-negative finite numbers");
  }
  if (typeof oligoEachNm !== "number" || !Number.isFinite(oligoEachNm) || oligoEachNm <= 0) throw new Error("oligoEachNm must be positive finite");
  const naEqMm = naMm + kMm + trisMm / 2 + 120 * Math.sqrt(Math.max(0, mgMm - dntpMm));
  let [deltaH, deltaS] = duplexTerms(seq, polymer);
  if (naEqMm > 0) deltaS += 0.368 * (seq.length - 1) * Math.log(naEqMm / 1000);
  const deltaG37 = deltaH - (REFERENCE_TEMPERATURE_K * deltaS) / 1000;
  const selfComplementary = polymer === "dna_dna" && seq === reverseComplement(seq);
  let tmC = null;
  if (naEqMm > 0) {
    const ctMolar = oligoEachNm * 1e-9;
    const concentrationTerm = selfComplementary
      ? GAS_CONSTANT * Math.log(ctMolar)
      : GAS_CONSTANT * Math.log((2 * ctMolar) / 4);
    const denominator = deltaS + concentrationTerm;
    if (denominator !== 0) tmC = (deltaH * 1000) / denominator - 273.15;
  }
  const gcPct = (100 * [...seq].filter((b) => b === "G" || b === "C").length) / seq.length;
  return {
    polymer,
    length_nt: seq.length,
    delta_h_kcal: roundTo(deltaH, 3),
    delta_s_cal: roundTo(deltaS, 3),
    delta_g37_kcal: roundTo(deltaG37, 3),
    tm_c: tmC === null ? null : roundTo(tmC, 2),
    gc_pct: roundTo(gcPct, 2),
    na_eq_mm: roundTo(naEqMm, 1),
    self_complementary: selfComplementary,
    inputs: {
      polymer, na_mm: naMm, mg_mm: mgMm, dntp_mm: dntpMm,
      k_mm: kMm, tris_mm: trisMm, oligo_each_nm: oligoEachNm,
    },
  };
}

export function calculateDuplexTmC({
  sequence,
  polymer = "dna_dna",
  naMm = 50.0,
  mgMm = 1.5,
  dntpMm = 0.0,
  kMm = 0.0,
  trisMm = 0.0,
  oligoEachNm = 250.0,
} = {}) {
  return duplexThermo(sequence, { polymer, naMm, mgMm, dntpMm, kMm, trisMm, oligoEachNm });
}

function codonImpacts(sequence, frame, edits, codingStrand = "+") {
  const seqLen = sequence.length;
  const codingSeq = codingStrand === "+" ? sequence : reverseComplement(sequence);
  const codingEdits = {};
  for (const [posStr, newBase] of Object.entries(edits)) {
    const pos = Number(posStr);
    if (codingStrand === "+") {
      codingEdits[pos] = newBase;
    } else {
      codingEdits[seqLen - pos + 1] = COMPLEMENT[newBase];
    }
  }
  const codonsTouched = new Map();
  for (const [posStr, newBase] of Object.entries(codingEdits)) {
    const idx = Number(posStr) - 1;
    if (idx < frame) continue;
    const codonStart = frame + Math.floor((idx - frame) / 3) * 3;
    if (codonStart + 3 > seqLen) continue;
    if (!codonsTouched.has(codonStart)) codonsTouched.set(codonStart, {});
    codonsTouched.get(codonStart)[idx - codonStart] = newBase;
  }
  const starts = [...codonsTouched.keys()].sort((a, b) => a - b);
  return starts.map((codonStart) => {
    const refCodon = codingSeq.slice(codonStart, codonStart + 3);
    const altArr = [...refCodon];
    for (const [off, nb] of Object.entries(codonsTouched.get(codonStart))) {
      altArr[Number(off)] = nb;
    }
    const altCodon = altArr.join("");
    const refAa = STANDARD_CODON_TABLE[refCodon];
    const altAa = STANDARD_CODON_TABLE[altCodon];
    const consequence =
      refAa === altAa ? "synonymous" :
      altAa === "*" ? "nonsense" :
      refAa === "*" ? "stop_loss" : "missense";
    const fwdSpan =
      codingStrand === "+"
        ? [codonStart + 1, codonStart + 3]
        : [seqLen - (codonStart + 3) + 1, seqLen - codonStart];
    return {
      codon_forward_span: fwdSpan,
      codon_index: Math.floor((codonStart - frame) / 3) + 1,
      coding_strand: codingStrand,
      ref_codon: refCodon,
      alt_codon: altCodon,
      ref_aa: refAa,
      alt_aa: altAa,
      consequence,
    };
  });
}

function cgbeMotifInfo(scanSeq, targetIdx) {
  const up = targetIdx > 0 ? scanSeq[targetIdx - 1] : "-";
  const down = targetIdx + 1 < scanSeq.length ? scanSeq[targetIdx + 1] : "-";
  const triplet = `${up}C${down}`;
  let motifClass; let favorable; let rec;
  if (up === "T" && (down === "A" || down === "T")) {
    motifClass = "TCW";
    favorable = true;
    rec = "eOPTI-CGBE / cOPTI-CGBE / eA3A-OPTI-CGBE (favorable TCW motif)";
  } else if ((up === "A" || up === "T") && (down === "A" || down === "T")) {
    motifClass = "WCW";
    favorable = true;
    rec = "eOPTI-CGBE / cOPTI-CGBE (favorable WCW motif)";
  } else if (up === "C" && "ACGT".includes(down)) {
    motifClass = "CCN";
    favorable = true;
    rec = "hA3G-OPTI-CGBE (favorable CCN motif)";
  } else {
    motifClass = "other";
    favorable = false;
    rec = "Non-canonical CGBE motif — Prime Editing often preferred for higher C->G purity";
  }
  return { triplet, motif_class: motifClass, favorable, recommended_editor: rec };
}

const AYBE_WINDOW_TIERS = { 5: "minor", 6: "minor", 7: "primary", 8: "primary", 9: "tail" };
const AYBE_CONTEXT_RANK = { favored: 0, intermediate: 1, weak: 2 };
const AYBE_TIER_RANK = { primary: 0, minor: 1, tail: 2, off_window: 3 };
const AYBE_PRIORS = {
  dominant: [0.55, 0.50, 0.42],
  primary: [0.50, 0.45, 0.35],
  secondary: [0.25, 0.20, 0.15],
  minor: [0.15, 0.12, 0.08],
  residual_byproduct: [0.08, 0.06, 0.04],
  weak: [0.10, 0.08, 0.05],
};

function aybeRoles(windowPos) {
  const tier = windowPos === null || windowPos === undefined ? null : (AYBE_WINDOW_TIERS[windowPos] || "off_window");
  if (tier === "primary") return { C: "primary", T: "secondary", G: "residual_byproduct" };
  if (tier === "minor" || tier === "tail") {
    return { G: "dominant", C: tier === "minor" ? "minor" : "weak", T: tier === "minor" ? "minor" : "weak" };
  }
  return { C: "moderate", T: "weak", G: "dominant_byproduct" };
}

function aybeContextInfo(scanSeq, targetIdx, windowPos, targetProduct) {
  const up = targetIdx > 0 ? scanSeq[targetIdx - 1] : "-";
  const down = targetIdx + 1 < scanSeq.length ? scanSeq[targetIdx + 1] : "-";
  const triplet = `${up}A${down}`;
  const contextClass = triplet === "CAA" || triplet === "CAG" ? "favored" : ["CAC", "TAC", "TAG"].includes(triplet) ? "weak" : "intermediate";
  const roles = aybeRoles(windowPos);
  const contextIndex = AYBE_CONTEXT_RANK[contextClass];
  const productPriors = {};
  for (const product of Object.keys(roles).sort()) {
    const prior = AYBE_PRIORS[roles[product]] || [0.10, 0.08, 0.05];
    productPriors[product] = Math.round(prior[contextIndex] * 100) / 100;
  }
  const targetRole = roles[targetProduct] || "unavailable";
  const tier = windowPos === null || windowPos === undefined ? null : (AYBE_WINDOW_TIERS[windowPos] || "off_window");
  const caution = (targetRole !== "primary" && targetRole !== "dominant") || contextClass === "weak";
  const note = targetRole === "primary" || targetRole === "dominant"
    ? (contextClass === "weak"
      ? `Target ${targetProduct} is ${targetRole} but the centered context is weak; A>G byproduct remains expected.`
      : `Target ${targetProduct} is the dominant product at this window position; residual co-products remain possible.`)
    : `Target ${targetProduct} is ${targetRole}; A>G byproduct and lower product purity are expected.`;
  return {
    centered_trinucleotide: triplet,
    window_position: windowPos ?? null,
    window_tier: tier,
    target_products: roles,
    context_class: contextClass,
    purity_caution: caution,
    purity_note: note,
    product_priors: productPriors,
    pam_class_weakness: false,
    prior_note: "Deterministic in-silico priors for ranking only; not measured purity.",
  };
}

function aybeBystanderProducts(windowPos) {
  const tier = AYBE_WINDOW_TIERS[windowPos] || "off_window";
  if (tier === "primary") return { dominant: "C", primary: "C", secondary: "T", byproduct: "G", roles: { C: "primary", T: "secondary", G: "residual_byproduct" } };
  if (tier === "minor") return { dominant: "G", primary: "G", secondary: "C", byproduct: "T", roles: { G: "dominant", C: "minor", T: "minor" } };
  return { dominant: "G", primary: "G", secondary: "C", byproduct: "T", roles: { G: "dominant", C: "weak", T: "weak" } };
}

function classifyBaseEdit(ref, alt) {
  if (ref === alt) return ["no_sequence_change", null, null, null, []];
  if (ref === "A" && alt === "G") return ["ABE", "+", "A", "G", ["abe", "prime_editing"]];
  if (ref === "T" && alt === "C") return ["ABE", "-", "A", "G", ["abe", "prime_editing"]];
  if (ref === "C" && alt === "T") return ["CBE", "+", "C", "T", ["cbe", "prime_editing"]];
  if (ref === "G" && alt === "A") return ["CBE", "-", "C", "T", ["cbe", "prime_editing"]];
  if (ref === "C" && alt === "G") return ["CGBE", "+", "C", "G", ["cgbe", "prime_editing"]];
  if (ref === "G" && alt === "C") return ["CGBE", "-", "C", "G", ["cgbe", "prime_editing"]];
  if (ref === "A" && alt === "C") return ["AYBE", "+", "A", "C", ["aybe", "prime_editing"]];
  if (ref === "A" && alt === "T") return ["AYBE", "+", "A", "T", ["aybe", "prime_editing"]];
  if (ref === "T" && alt === "G") return ["AYBE", "-", "A", "C", ["aybe", "prime_editing"]];
  if (ref === "T" && alt === "A") return ["AYBE", "-", "A", "T", ["aybe", "prime_editing"]];
  return ["transversion", null, null, null, ["prime_editing"]];
}

export function analyzeSite({ sequence, position, alt, editors = null, frame = null, codingStrand = "+" }) {
  const seq = normalizeDna(sequence);
  if (!Number.isInteger(position) || position < 1 || position > seq.length) {
    throw new Error(`position must be an integer between 1 and ${seq.length}`);
  }
  const altBase = String(alt || "").trim().toUpperCase();
  if (!COMPLEMENT[altBase]) throw new Error("alt must be A, C, G, or T");
  if (frame !== null && frame !== undefined && ![0, 1, 2].includes(frame)) {
    throw new Error("frame must be 0, 1, or 2");
  }
  if (codingStrand !== "+" && codingStrand !== "-") {
    throw new Error("codingStrand must be '+' or '-'");
  }
  const selected = editors ? [...editors] : Object.keys(EDITOR_PRESETS);
  const refBase = seq[position - 1];
  const [chemistry, requiredStrand, deamFrom, deamTo, modalities] = classifyBaseEdit(refBase, altBase);
  const targetCodonImpact =
    frame !== null && frame !== undefined && refBase !== altBase
      ? (codonImpacts(seq, frame, { [position]: altBase }, codingStrand)[0] || null)
      : null;

  const candidates = [];
  const editorsChecked = [];
  let cgbeMotif = null;
  let aybeContext = null;

  if (requiredStrand) {
    const seqLen = seq.length;
    const scanSeq = requiredStrand === "+" ? seq : reverseComplement(seq);
    const targetIdx = requiredStrand === "+" ? position - 1 : seqLen - position;
    if (chemistry === "CGBE") cgbeMotif = cgbeMotifInfo(scanSeq, targetIdx);
    if (chemistry === "AYBE") aybeContext = aybeContextInfo(scanSeq, targetIdx, null, deamTo);

    for (const name of selected) {
      const preset = EDITOR_PRESETS[name];
      if (!preset) throw new Error(`Unknown editor preset: ${name}`);
      if (!preset.chemistries.includes(chemistry)) continue;
      editorsChecked.push(name);
      const pLen = preset.protospacer_length;
      const pamLen = preset.pam.length;

      for (let winPos = preset.window_start; winPos <= preset.window_end; winPos += 1) {
        const winContext = chemistry === "AYBE" ? aybeContextInfo(scanSeq, targetIdx, winPos, deamTo) : null;
        const pStart = targetIdx - (winPos - 1);
        const pEnd = pStart + pLen;
        if (pStart < 0 || pEnd + pamLen > seqLen) continue;
        const pamSeq = scanSeq.slice(pEnd, pEnd + pamLen);
        if (!matchesIupac(pamSeq, preset.pam)) continue;
        const protospacer = scanSeq.slice(pStart, pEnd);

        const protoFwdSpan =
          requiredStrand === "+"
            ? [pStart + 1, pEnd]
            : [seqLen - pEnd + 1, seqLen - pStart];
        const pamFwdSpan =
          requiredStrand === "+"
            ? [pEnd + 1, pEnd + pamLen]
            : [seqLen - (pEnd + pamLen) + 1, seqLen - pEnd];

        const bystanders = [];
        const combinedEdits = { [position]: altBase };
        const bystanderEnd = chemistry === "AYBE" ? Math.max(preset.window_end, 9) : preset.window_end;
        for (let bWin = preset.window_start; bWin <= bystanderEnd; bWin += 1) {
          if (bWin === winPos) continue;
          if (protospacer[bWin - 1] !== deamFrom) continue;
          const scanBIdx = pStart + bWin - 1;
          const bProducts = chemistry === "AYBE" ? aybeBystanderProducts(bWin) : null;
          const scanTo = bProducts ? bProducts.dominant : deamTo;
          let fwdPos; let fwdFrom; let fwdTo;
          if (requiredStrand === "+") {
            fwdPos = scanBIdx + 1;
            fwdFrom = deamFrom;
            fwdTo = scanTo;
          } else {
            fwdPos = seqLen - scanBIdx;
            fwdFrom = COMPLEMENT[deamFrom];
            fwdTo = COMPLEMENT[scanTo];
          }
          combinedEdits[fwdPos] = fwdTo;
          const bEntry = {
            forward_position: fwdPos,
            window_position: bWin,
            forward_change: `${fwdFrom}>${fwdTo}`,
          };
          if (bProducts) bEntry.aybe_products = bProducts;
          if (frame !== null && frame !== undefined) {
            bEntry.codon_impact = codonImpacts(seq, frame, { [fwdPos]: fwdTo }, codingStrand)[0] || null;
          }
          bystanders.push(bEntry);
        }
        bystanders.sort((a, b) => a.forward_position - b.forward_position);
        const cand = {
          editor: preset.name,
          cas_scaffold: preset.cas_scaffold,
          strand: requiredStrand,
          protospacer,
          pam: pamSeq,
          pam_pattern: preset.pam,
          editing_window: [preset.window_start, preset.window_end],
          target_window_position: winPos,
          protospacer_forward_span: protoFwdSpan,
          pam_forward_span: pamFwdSpan,
          bystander_count: bystanders.length,
          bystanders,
        };
        if (frame !== null && frame !== undefined) {
          cand.combined_window_codon_impacts = codonImpacts(seq, frame, combinedEdits, codingStrand);
        }
        if (cgbeMotif) cand.cgbe_motif = cgbeMotif;
        if (winContext) {
          winContext.pam_class_weakness = preset.pam === "NGN";
          cand.aybe_context = winContext;
          cand.pam_class_weakness = preset.pam === "NGN";
        }
        candidates.push(cand);
      }
    }

    if (chemistry === "AYBE") {
      candidates.sort((a, b) => {
        if (a.bystander_count !== b.bystander_count) return a.bystander_count - b.bystander_count;
        const ta = AYBE_TIER_RANK[a.aybe_context.window_tier];
        const tb = AYBE_TIER_RANK[b.aybe_context.window_tier];
        if (ta !== tb) return ta - tb;
        const xa = AYBE_CONTEXT_RANK[a.aybe_context.context_class];
        const xb = AYBE_CONTEXT_RANK[b.aybe_context.context_class];
        if (xa !== xb) return xa - xb;
        const ca = Math.abs(a.target_window_position - (a.editing_window[0] + a.editing_window[1]) / 2);
        const cb = Math.abs(b.target_window_position - (b.editing_window[0] + b.editing_window[1]) / 2);
        if (ca !== cb) return ca - cb;
        if (a.editor !== b.editor) return a.editor < b.editor ? -1 : 1;
        return a.protospacer_forward_span[0] - b.protospacer_forward_span[0];
      });
    } else {
      candidates.sort((a, b) => {
        if (a.bystander_count !== b.bystander_count) return a.bystander_count - b.bystander_count;
        const ca = Math.abs(a.target_window_position - (a.editing_window[0] + a.editing_window[1]) / 2);
        const cb = Math.abs(b.target_window_position - (b.editing_window[0] + b.editing_window[1]) / 2);
        if (ca !== cb) return ca - cb;
        if (a.editor !== b.editor) return a.editor < b.editor ? -1 : 1;
        return a.protospacer_forward_span[0] - b.protospacer_forward_span[0];
      });
    }
  }

  if (chemistry === "AYBE") {
    if (candidates.length) {
      aybeContext = { ...candidates[0].aybe_context };
    } else if (aybeContext) {
      aybeContext.purity_caution = true;
      aybeContext.purity_note = "No AYBE PAM/window candidate; A>G byproduct and lower purity remain expected if a guide is found.";
      aybeContext.pam_class_weakness = editorsChecked.length > 0 && editorsChecked.every((name) => name.startsWith("spg"));
    }
  }

  return {
    schema_id: "baseevidence-site-analysis/1",
    in_silico_only: true,
    sequence_length: seq.length,
    position,
    ref_base: refBase,
    alt_base: altBase,
    chemistry,
    required_strand: requiredStrand,
    recommended_modalities: modalities,
    frame: frame ?? null,
    coding_strand: codingStrand,
    cgbe_motif: cgbeMotif,
    aybe_context: aybeContext,
    target_codon_impact: targetCodonImpact,
    editors_checked: editorsChecked,
    candidates,
    summary: {
      total_candidates: candidates.length,
      zero_bystander_candidates: candidates.filter((c) => c.bystander_count === 0).length,
      primary_tier_candidates: candidates.filter((c) => c.aybe_context?.window_tier === "primary").length,
      minor_tier_candidates: candidates.filter((c) => c.aybe_context?.window_tier === "minor").length,
    },
  };
}

function findPe3Nicks(oppSeq, seqLen, primaryStrand, primaryNickFwd, targetFwdPos, pamPattern, pLen) {
  const pamLen = pamPattern.length;
  const oppStrand = primaryStrand === "+" ? "-" : "+";
  const guides = [];
  for (let pStart = 0; pStart <= seqLen - pLen - pamLen; pStart += 1) {
    const pEnd = pStart + pLen;
    const pamSeq = oppSeq.slice(pEnd, pEnd + pamLen);
    if (!matchesIupac(pamSeq, pamPattern)) continue;
    const nickLeftIdx = pStart + pLen - 4;
    let nickFwd; let protoSpan; let pamSpan;
    if (oppStrand === "+") {
      nickFwd = nickLeftIdx + 1;
      protoSpan = [pStart + 1, pEnd];
      pamSpan = [pEnd + 1, pEnd + pamLen];
    } else {
      nickFwd = seqLen - nickLeftIdx;
      protoSpan = [seqLen - pEnd + 1, seqLen - pStart];
      pamSpan = [seqLen - (pEnd + pamLen) + 1, seqLen - pEnd];
    }
    let offset = nickFwd - primaryNickFwd;
    if (primaryStrand === "-") offset = -offset;
    const overlapsEdit =
      (protoSpan[0] <= targetFwdPos && targetFwdPos <= protoSpan[1]) ||
      (pamSpan[0] <= targetFwdPos && targetFwdPos <= pamSpan[1]);
    if (!(Math.abs(offset) >= 40 && Math.abs(offset) <= 90) && !overlapsEdit) continue;
    guides.push({
      strand: oppStrand,
      protospacer: oppSeq.slice(pStart, pEnd),
      pam: pamSeq,
      nick_forward_position: nickFwd,
      nick_offset_from_primary: offset,
      protospacer_forward_span: protoSpan,
      pam_forward_span: pamSpan,
      pe3_class: overlapsEdit ? "pe3b_edit_overlapping" : "pe3_standard",
    });
  }
  guides.sort((a, b) => {
    const ca = a.pe3_class === "pe3b_edit_overlapping" ? 0 : 1;
    const cb = b.pe3_class === "pe3b_edit_overlapping" ? 0 : 1;
    if (ca !== cb) return ca - cb;
    const da = Math.abs(Math.abs(a.nick_offset_from_primary) - 60);
    const db = Math.abs(Math.abs(b.nick_offset_from_primary) - 60);
    if (da !== db) return da - db;
    return a.nick_forward_position - b.nick_forward_position;
  });
  return guides.slice(0, 6);
}

export const EPEG_MOTIFS = {
  tevopreQ1: "CGCGGTTCTATCTAGTTACGCGTTAAACCAACTAGAA",
  mpknot: "GGGTCAGGAGCCCCCCCCCTGAACCCAGGATAACCCTCAAAGTCGGGG",
};

const EPEG_CANDIDATE_LINKERS = [
  "ATCGATGC", "CTAGCTAG", "GCTAGCTA", "TGCATGCA",
  "ACGTACGT", "GTACGTAC", "CGTACGTA", "TACGTACG",
  "AACCTTGG", "CCAAGGTT", "GGTTCCAA", "TTGGAACC",
  "AGTCAGTC", "CTGACTGA", "GACTGACT", "TCAGTCAG",
  "ACTGGCTA", "CAGTCTGA", "GTCAGACT", "TGACAGTC",
  "CACTTGAG", "GTGAACTC", "AGACCATG", "TCTGGTAC",
];

function maxRevcompMatch(query, subject) {
  let best = 0;
  const qLen = query.length;
  for (let start = 0; start < qLen; start += 1) {
    for (let end = qLen; end > start + best; end -= 1) {
      if (subject.includes(reverseComplement(query.slice(start, end)))) {
        best = end - start;
        break;
      }
    }
  }
  return best;
}

function selectEpegLinker(pbsSequence, protospacer, motifSeq) {
  let bestKey = null;
  let bestRes = [EPEG_CANDIDATE_LINKERS[0], 0, 0];
  for (let idx = 0; idx < EPEG_CANDIDATE_LINKERS.length; idx += 1) {
    const linker = EPEG_CANDIDATE_LINKERS[idx];
    const pbsMm = maxRevcompMatch(linker, pbsSequence);
    const spMm = maxRevcompMatch(linker, protospacer);
    const pol3 = (pbsSequence.slice(-3) + linker + motifSeq.slice(0, 3)).includes("TTTT") ? 1 : 0;
    const key = [pbsMm, spMm, pol3, idx];
    if (
      !bestKey ||
      key[0] < bestKey[0] ||
      (key[0] === bestKey[0] && key[1] < bestKey[1]) ||
      (key[0] === bestKey[0] && key[1] === bestKey[1] && key[2] < bestKey[2]) ||
      (key[0] === bestKey[0] && key[1] === bestKey[1] && key[2] === bestKey[2] && key[3] < bestKey[3])
    ) {
      bestKey = key;
      bestRes = [linker, pbsMm, spMm];
    }
  }
  return bestRes;
}

function findSilentHelperMutations({
  seq, position, frame, codingStrand, strand, nickRight, rttEnd, pamSeq, pamPattern, pamFwdSpan,
}) {
  const seqLen = seq.length;
  const startFwd = strand === "+" ? nickRight + 1 : seqLen - rttEnd + 1;
  const endFwd = strand === "+" ? rttEnd : seqLen - nickRight;
  const [pamStart, pamEnd] = pamFwdSpan;
  const helpers = [];

  for (let fwdPos = startFwd; fwdPos <= endFwd; fwdPos += 1) {
    if (fwdPos === position) continue;
    const inPam = fwdPos >= pamStart && fwdPos <= pamEnd;
    const dist = Math.abs(fwdPos - position);
    if (!inPam && dist > 5) continue;
    const origBase = seq[fwdPos - 1];
    for (const candBase of ["A", "C", "G", "T"]) {
      if (candBase === origBase) continue;
      const impacts = codonImpacts(seq, frame, { [fwdPos]: candBase }, codingStrand);
      if (!impacts.length || impacts[0].consequence !== "synonymous") continue;
      let pamDisrupting = false;
      if (inPam) {
        const pamIdx = strand === "+" ? fwdPos - pamStart : pamEnd - fwdPos;
        const pamBaseNew = strand === "+" ? candBase : COMPLEMENT[candBase];
        const newPam = pamSeq.slice(0, pamIdx) + pamBaseNew + pamSeq.slice(pamIdx + 1);
        pamDisrupting = !matchesIupac(newPam, pamPattern);
      }
      const mmrEvasion = dist <= 5;
      if (!pamDisrupting && !mmrEvasion) continue;
      const imp = impacts[0];
      helpers.push({
        forward_position: fwdPos,
        forward_change: `${origBase}>${candBase}`,
        distance_to_target: dist,
        pam_disrupting: pamDisrupting,
        mmr_evasion_candidate: mmrEvasion,
        codon: `${imp.ref_codon}->${imp.alt_codon} (${imp.ref_aa})`,
      });
    }
  }
  helpers.sort((a, b) => {
    if (a.pam_disrupting !== b.pam_disrupting) return a.pam_disrupting ? -1 : 1;
    if (a.mmr_evasion_candidate !== b.mmr_evasion_candidate) return a.mmr_evasion_candidate ? -1 : 1;
    if (a.distance_to_target !== b.distance_to_target) return a.distance_to_target - b.distance_to_target;
    if (a.forward_position !== b.forward_position) return a.forward_position - b.forward_position;
    return a.forward_change < b.forward_change ? -1 : a.forward_change > b.forward_change ? 1 : 0;
  });
  return helpers.slice(0, 4);
}

export function analyzePrimeSite({
  sequence,
  position,
  alt,
  editors = ["spcas9_ngg", "spg_ngn"],
  pbsLength = 13,
  rttOverhang = 10,
  maxNickDistance = 15,
  epegMotif = null,
  frame = null,
  codingStrand = "+",
}) {
  const seq = normalizeDna(sequence);
  if (!Number.isInteger(position) || position < 1 || position > seq.length) {
    throw new Error(`position must be an integer between 1 and ${seq.length}`);
  }
  const altClean = String(alt ?? "").replace(/\s+/g, "").toUpperCase();
  for (const ch of altClean) if (!COMPLEMENT[ch]) throw new Error("alt must contain only A/C/G/T");
  const refBase = seq[position - 1];
  if (altClean === refBase) throw new Error("alt matches reference base");
  if (!Number.isInteger(pbsLength) || pbsLength < 8 || pbsLength > 20) {
    throw new Error("pbs_length must be an integer between 8 and 20");
  }
  if (!Number.isInteger(rttOverhang) || rttOverhang < 5 || rttOverhang > 30) {
    throw new Error("rtt_overhang must be an integer between 5 and 30");
  }
  if (epegMotif !== null && epegMotif !== undefined && !EPEG_MOTIFS[epegMotif]) {
    throw new Error(`Unknown epeg_motif '${epegMotif}'. Expected one of: mpknot, tevopreQ1`);
  }
  if (frame !== null && frame !== undefined && ![0, 1, 2].includes(frame)) {
    throw new Error("frame must be 0, 1, or 2");
  }
  if (codingStrand !== "+" && codingStrand !== "-") {
    throw new Error("codingStrand must be '+' or '-'");
  }

  const seqLen = seq.length;
  const rcSeq = reverseComplement(seq);
  const editType =
    altClean === "" ? "deletion" :
    altClean.length > 1 ? "insertion_or_replacement" :
    ["AG", "GA", "CT", "TC"].includes(refBase + altClean) ? "transition" : "transversion";
  const targetCodonImpact =
    frame !== null && frame !== undefined && altClean.length === 1
      ? (codonImpacts(seq, frame, { [position]: altClean }, codingStrand)[0] || null)
      : null;

  const candidates = [];
  const strands = [
    ["+", seq, rcSeq, position - 1, altClean],
    ["-", rcSeq, seq, seqLen - position, reverseComplement(altClean)],
  ];

  for (const [strand, scanSeq, oppSeq, targetIdx, scanAlt] of strands) {
    for (const name of editors) {
      const preset = EDITOR_PRESETS[name];
      if (!preset) throw new Error(`Unknown editor preset: ${name}`);
      const pLen = preset.protospacer_length;
      const pamLen = preset.pam.length;

      for (let pStart = 0; pStart <= seqLen - pLen - pamLen; pStart += 1) {
        const pEnd = pStart + pLen;
        const nickRight = pEnd - 3;
        const nickDist = targetIdx - nickRight + 1;
        if (nickDist < 1 || nickDist > maxNickDistance) continue;
        if (nickRight - pbsLength < 0) continue;
        const rttEnd = targetIdx + 1 + rttOverhang;
        if (rttEnd > seqLen) continue;
        const pamSeq = scanSeq.slice(pEnd, pEnd + pamLen);
        if (!matchesIupac(pamSeq, preset.pam)) continue;

        const protospacer = scanSeq.slice(pStart, pEnd);
        const pbsSequence = reverseComplement(scanSeq.slice(nickRight - pbsLength, nickRight));
        const editedFlap = scanSeq.slice(nickRight, targetIdx) + scanAlt + scanSeq.slice(targetIdx + 1, rttEnd);
        const rttSequence = reverseComplement(editedFlap);

        const protoFwdSpan = strand === "+" ? [pStart + 1, pEnd] : [seqLen - pEnd + 1, seqLen - pStart];
        const pamFwdSpan = strand === "+" ? [pEnd + 1, pEnd + pamLen] : [seqLen - (pEnd + pamLen) + 1, seqLen - pEnd];
        const nickFwdPos = strand === "+" ? nickRight : seqLen - (nickRight - 1);

        const rttStartsWithC = rttSequence.length > 0 && rttSequence[0] === "C";
        const pbsGc = gcFraction(pbsSequence);
        const pbsThermo = calculateDuplexTmC({ sequence: pbsSequence, polymer: "rna_dna" });
        const pbsTm = pbsThermo.tm_c;
        const warnings = [];
        if (rttStartsWithC) warnings.push("RTT 5'-C can base-pair with sgRNA scaffold G81; consider adjusting RTT overhang by +1 nt.");
        if (pbsGc < 0.35 || pbsGc > 0.65) warnings.push(`PBS GC fraction (${pbsGc.toFixed(2)}) lies outside typical 0.35-0.65 range.`);
        if (protospacer.includes("TTTT") || (rttSequence + pbsSequence).includes("TTTT")) {
          warnings.push("Contains TTTT Pol III termination motif; check promoter/epegRNA compatibility.");
        }
        if (pbsTm !== null && (pbsTm < 32 || pbsTm > 58)) {
          warnings.push(`PBS RNA:DNA Tm (${pbsTm.toFixed(2)} C) lies outside 32-58 C (preferred 35-42 C).`);
        }

        const pe3Guides = findPe3Nicks(oppSeq, seqLen, strand, nickFwdPos, position, preset.pam, pLen);
        const cand = {
          editor: preset.name,
          cas_scaffold: preset.cas_scaffold,
          strand,
          protospacer,
          pam: pamSeq,
          pam_pattern: preset.pam,
          protospacer_forward_span: protoFwdSpan,
          pam_forward_span: pamFwdSpan,
          nick_forward_position: nickFwdPos,
          nick_to_edit_distance: nickDist,
          pbs_length: pbsLength,
          pbs_sequence: pbsSequence,
          pbs_gc_fraction: pbsGc,
          pbs_tm_c: pbsTm,
          pbs_delta_g37_kcal: pbsThermo.delta_g37_kcal,
          pbs_na_eq_mm: pbsThermo.na_eq_mm,
          pbs_thermo_inputs: pbsThermo.inputs,
          rtt_length: rttSequence.length,
          rtt_sequence: rttSequence,
          extension_3p_sequence: rttSequence + pbsSequence,
          rtt_starts_with_c: rttStartsWithC,
          warnings,
          pe3_nick_guides: pe3Guides,
        };
        if (epegMotif) {
          const motifSeq = EPEG_MOTIFS[epegMotif];
          const [linker, pbsMatch, spMatch] = selectEpegLinker(pbsSequence, protospacer, motifSeq);
          const fullExt = rttSequence + pbsSequence + linker + motifSeq;
          cand.epeg_motif = epegMotif;
          cand.epeg_linker = linker;
          cand.epeg_motif_sequence = motifSeq;
          cand.epeg_extension_3p = fullExt;
          cand.epeg_extension_length = fullExt.length;
          cand.epeg_linker_pbs_max_match = pbsMatch;
          cand.epeg_linker_spacer_max_match = spMatch;
          cand.epeg_synthesis_caution = fullExt.length > 75;
        }
        if (frame !== null && frame !== undefined) {
          cand.silent_helper_mutations = findSilentHelperMutations({
            seq,
            position,
            frame,
            codingStrand,
            strand,
            nickRight,
            rttEnd,
            pamSeq,
            pamPattern: preset.pam,
            pamFwdSpan,
          });
        }
        candidates.push(cand);
      }
    }
  }

  candidates.sort((a, b) => {
    if (a.warnings.length !== b.warnings.length) return a.warnings.length - b.warnings.length;
    if (a.nick_to_edit_distance !== b.nick_to_edit_distance) return a.nick_to_edit_distance - b.nick_to_edit_distance;
    const ea = a.editor === "spcas9_ngg" ? 0 : 1;
    const eb = b.editor === "spcas9_ngg" ? 0 : 1;
    if (ea !== eb) return ea - eb;
    if (a.strand !== b.strand) return a.strand < b.strand ? -1 : 1;
    return a.protospacer_forward_span[0] - b.protospacer_forward_span[0];
  });

  return {
    schema_id: "baseevidence-prime-analysis/1",
    in_silico_only: true,
    sequence_length: seqLen,
    position,
    ref_base: refBase,
    alt_base: altClean,
    edit_type: editType,
    frame: frame ?? null,
    coding_strand: codingStrand,
    target_codon_impact: targetCodonImpact,
    candidates,
    summary: {
      total_candidates: candidates.length,
      warning_free_candidates: candidates.filter((c) => c.warnings.length === 0).length,
      candidates_with_pe3_nicks: candidates.filter((c) => c.pe3_nick_guides.length > 0).length,
    },
  };
}

function adarScore(up, down) {
  const score = roundTo(0.65 * ADAR_5P_SCORE[String(up)] + 0.35 * ADAR_3P_SCORE[String(down)], 3);
  const tier = score >= 0.75 ? "favorable" : score >= 0.45 ? "moderate" : "disfavored";
  return [score, tier];
}

function rnaCodonImpact(rnaSeq, frame, pos1) {
  const idx = pos1 - 1;
  if (idx < frame) return null;
  const codonStart = frame + Math.floor((idx - frame) / 3) * 3;
  if (codonStart + 3 > rnaSeq.length) return null;
  const refCodon = rnaSeq.slice(codonStart, codonStart + 3);
  const off = idx - codonStart;
  const altCodon = refCodon.slice(0, off) + "G" + refCodon.slice(off + 1);
  const refAa = STANDARD_CODON_TABLE[refCodon.replaceAll("U", "T")];
  const altAa = STANDARD_CODON_TABLE[altCodon.replaceAll("U", "T")];
  const consequence =
    refAa === altAa ? "synonymous" :
    altAa === "*" ? "nonsense" :
    refAa === "*" ? "stop_loss" : "missense";
  return { codon_span: [codonStart + 1, codonStart + 3], ref_codon: refCodon, alt_codon: altCodon, ref_aa: refAa, alt_aa: altAa, consequence };
}

export function analyzeAdarRna({
  sequence,
  position,
  duplexHalfWindow = 15,
  frame = null,
  codingStrand = "+",
  shieldBystanders = false,
}) {
  const rawRna = normalizeRna(sequence);
  if (!Number.isInteger(position) || position < 1 || position > rawRna.length) {
    throw new Error(`position must be an integer between 1 and ${rawRna.length}`);
  }
  if (codingStrand !== "+" && codingStrand !== "-") {
    throw new Error("codingStrand must be '+' or '-'");
  }
  const rna =
    codingStrand === "+"
      ? rawRna
      : [...rawRna].reverse().map((b) => RNA_COMPLEMENT[b]).join("");
  const txPos = codingStrand === "+" ? position : rawRna.length - position + 1;

  if (rna[txPos - 1] !== "A") {
    throw new Error(
      `ADAR RNA editing targets adenosine ('A') on the '${codingStrand}' coding transcript; base at transcript position ${txPos} (input pos ${position}) is '${rna[txPos - 1]}'`
    );
  }
  const idx = txPos - 1;
  const up = idx > 0 ? rna[idx - 1] : null;
  const down = idx + 1 < rna.length ? rna[idx + 1] : null;
  const triplet = (up || "-") + "A" + (down || "-");
  const [score, tier] = adarScore(up, down);

  const winStart = Math.max(0, idx - duplexHalfWindow);
  const winEnd = Math.min(rna.length, idx + duplexHalfWindow + 1);
  const senseWindow = rna.slice(winStart, winEnd);
  const arrnaUnshieldedChars = [...senseWindow].reverse().map((b) => RNA_COMPLEMENT[b]);
  const arrnaTargetIdx = senseWindow.length - 1 - (idx - winStart);
  arrnaUnshieldedChars[arrnaTargetIdx] = "C";
  const arrnaUnshielded = arrnaUnshieldedChars.join("");
  const arrnaChars = [...arrnaUnshieldedChars];

  const bystanders = [];
  const shieldedPositions = [];
  for (let pos0 = winStart; pos0 < winEnd; pos0 += 1) {
    if (pos0 === idx || rna[pos0] !== "A") continue;
    const bUp = pos0 > 0 ? rna[pos0 - 1] : null;
    const bDown = pos0 + 1 < rna.length ? rna[pos0 + 1] : null;
    const [bScore, bTier] = adarScore(bUp, bDown);
    let shielded = false;
    if (shieldBystanders && bTier !== "disfavored") {
      const bArrnaIdx = senseWindow.length - 1 - (pos0 - winStart);
      arrnaChars[bArrnaIdx] = "G";
      shielded = true;
      shieldedPositions.push(pos0 + 1);
    }
    const entry = {
      position: pos0 + 1,
      offset_from_target: pos0 - idx,
      triplet_context: (bUp || "-") + "A" + (bDown || "-"),
      preference_score: bScore,
      preference_tier: bTier,
      shielded_with_ag_mismatch: shielded,
    };
    if (frame !== null && frame !== undefined) entry.codon_impact = rnaCodonImpact(rna, frame, pos0 + 1);
    bystanders.push(entry);
  }

  return {
    schema_id: "baseevidence-adar-analysis/1",
    in_silico_only: true,
    reversible_rna_level: true,
    sequence_length: rna.length,
    position,
    transcript_position: txPos,
    coding_strand: codingStrand,
    triplet_context: triplet,
    preference_score: score,
    preference_tier: tier,
    duplex_window_span: [winStart + 1, winEnd],
    sense_window_rna: senseWindow,
    arrna_sequence: arrnaChars.join(""),
    arrna_unshielded_sequence: arrnaUnshielded,
    arrna_flip_base: "C",
    arrna_target_index_0based: arrnaTargetIdx,
    shield_bystanders: Boolean(shieldBystanders),
    shielded_bystander_positions: shieldedPositions,
    codon_impact: frame !== null && frame !== undefined ? rnaCodonImpact(rna, frame, txPos) : null,
    bystander_count: bystanders.length,
    bystanders,
  };
}

export function analyzePromoterCrispriA({
  sequence,
  tssPosition,
  mode = "crispri",
  geneStrand = "+",
  editors = ["spcas9_ngg", "spg_ngn"],
}) {
  const seq = normalizeDna(sequence);
  const modeNorm = String(mode).trim().toLowerCase();
  if (!PROMOTER_WINDOWS[modeNorm]) throw new Error("mode must be crispri or crispra");
  const [eligMin, eligMax] = PROMOTER_WINDOWS[modeNorm].eligible;
  const [peakMin, peakMax] = PROMOTER_WINDOWS[modeNorm].peak;
  const peakCenter = (peakMin + peakMax) / 2;

  const seqLen = seq.length;
  const rcSeq = reverseComplement(seq);
  const candidates = [];

  for (const [strand, scanSeq] of [["+", seq], ["-", rcSeq]]) {
    for (const name of editors) {
      const preset = EDITOR_PRESETS[name];
      const pLen = preset.protospacer_length;
      const pamLen = preset.pam.length;
      for (let pStart = 0; pStart <= seqLen - pLen - pamLen; pStart += 1) {
        const pEnd = pStart + pLen;
        const pamSeq = scanSeq.slice(pEnd, pEnd + pamLen);
        if (!matchesIupac(pamSeq, preset.pam)) continue;
        const fwdStart = strand === "+" ? pStart + 1 : seqLen - pEnd + 1;
        const fwdEnd = strand === "+" ? pEnd : seqLen - pStart;
        const pamSpan = strand === "+" ? [pEnd + 1, pEnd + pamLen] : [seqLen - (pEnd + pamLen) + 1, seqLen - pEnd];

        const midpoint = (fwdStart + fwdEnd) / 2;
        const signedDist = roundTo(geneStrand === "+" ? midpoint - tssPosition : tssPosition - midpoint, 1);
        if (signedDist < eligMin || signedDist > eligMax) continue;

        const protospacer = scanSeq.slice(pStart, pEnd);
        const gc = gcFraction(protospacer);
        candidates.push({
          editor: preset.name,
          cas_scaffold: preset.cas_scaffold,
          strand,
          protospacer,
          pam: pamSeq,
          pam_pattern: preset.pam,
          protospacer_forward_span: [fwdStart, fwdEnd],
          pam_forward_span: pamSpan,
          distance_from_tss: signedDist,
          in_optimal_peak: signedDist >= peakMin && signedDist <= peakMax,
          gc_fraction: gc,
          gc_optimal: gc >= 0.4 && gc <= 0.7,
          has_pol3_terminator: protospacer.includes("TTTT"),
        });
      }
    }
  }

  candidates.sort((a, b) => {
    if (a.in_optimal_peak !== b.in_optimal_peak) return a.in_optimal_peak ? -1 : 1;
    if (a.has_pol3_terminator !== b.has_pol3_terminator) return a.has_pol3_terminator ? 1 : -1;
    if (a.gc_optimal !== b.gc_optimal) return a.gc_optimal ? -1 : 1;
    const ea = a.editor === "spcas9_ngg" ? 0 : 1;
    const eb = b.editor === "spcas9_ngg" ? 0 : 1;
    if (ea !== eb) return ea - eb;
    const da = Math.abs(a.distance_from_tss - peakCenter);
    const db = Math.abs(b.distance_from_tss - peakCenter);
    if (da !== db) return da - db;
    return a.protospacer_forward_span[0] - b.protospacer_forward_span[0];
  });

  return {
    schema_id: "baseevidence-promoter-analysis/1",
    in_silico_only: true,
    reversible_epigenetic_level: true,
    mode: modeNorm,
    gene_strand: geneStrand,
    tss_position: tssPosition,
    eligible_window_relative_to_tss: [eligMin, eligMax],
    optimal_peak_relative_to_tss: [peakMin, peakMax],
    candidates,
    summary: {
      total_candidates: candidates.length,
      optimal_peak_candidates: candidates.filter((c) => c.in_optimal_peak && !c.has_pol3_terminator).length,
    },
  };
}

const MIT_MISMATCH_WEIGHTS_20 = [
  0.0, 0.0, 0.014, 0.0, 0.0,
  0.395, 0.317, 0.0, 0.389, 0.079,
  0.445, 0.508, 0.613, 0.851, 0.732,
  0.828, 0.615, 0.804, 0.685, 0.583,
];

export function computeMitScore(mismatchPositions1Based, spacerLength) {
  const m = mismatchPositions1Based.length;
  if (m === 0) return 1.0;
  let prod = 1.0;
  for (const pos of mismatchPositions1Based) {
    const idx20 = Math.max(0, Math.min(19, 20 - (spacerLength - pos + 1)));
    prod *= 1.0 - MIT_MISMATCH_WEIGHTS_20[idx20];
  }
  if (m === 1) return roundTo(prod, 6);
  const meanDist = (mismatchPositions1Based[m - 1] - mismatchPositions1Based[0]) / (m - 1);
  const damping = 1.0 / (((19.0 - Math.min(19.0, meanDist)) / 19.0) * 4.0 + 1.0);
  const density = 1.0 / (m * m);
  return roundTo(prod * damping * density, 6);
}

const CFD_MISMATCH_PENALTIES = {
  "A|A": [1.0, 0.727272727, 0.705882353, 0.636363636, 0.363636364, 0.714285714, 0.4375, 0.428571429, 0.6, 0.882352941, 0.307692308, 0.333333333, 0.3, 0.533333333, 0.2, 0.0, 0.133333333, 0.5, 0.538461538, 0.6],
  "A|C": [1.0, 0.8, 0.611111111, 0.625, 0.72, 0.714285714, 0.705882353, 0.733333333, 0.666666667, 0.555555556, 0.65, 0.722222222, 0.652173913, 0.466666667, 0.65, 0.192307692, 0.176470588, 0.4, 0.375, 0.764705882],
  "A|G": [0.857142857, 0.785714286, 0.428571429, 0.352941176, 0.5, 0.454545455, 0.4375, 0.428571429, 0.571428571, 0.333333333, 0.4, 0.263157895, 0.210526316, 0.214285714, 0.272727273, 0.0, 0.176470588, 0.19047619, 0.206896552, 0.227272727],
  "C|A": [1.0, 0.909090909, 0.6875, 0.8, 0.636363636, 0.928571429, 0.8125, 0.875, 0.875, 0.941176471, 0.307692308, 0.538461538, 0.7, 0.733333333, 0.066666667, 0.307692308, 0.466666667, 0.642857143, 0.461538462, 0.3],
  "C|C": [0.913043478, 0.695652174, 0.5, 0.5, 0.6, 0.5, 0.470588235, 0.642857143, 0.619047619, 0.388888889, 0.25, 0.444444444, 0.136363636, 0.0, 0.05, 0.153846154, 0.058823529, 0.133333333, 0.125, 0.058823529],
  "C|T": [1.0, 0.727272727, 0.866666667, 0.842105263, 0.571428571, 0.928571429, 0.75, 0.65, 0.857142857, 0.866666667, 0.75, 0.714285714, 0.384615385, 0.35, 0.222222222, 1.0, 0.466666667, 0.538461538, 0.428571429, 0.5],
  "G|A": [1.0, 0.636363636, 0.5, 0.363636364, 0.3, 0.666666667, 0.571428571, 0.625, 0.533333333, 0.8125, 0.384615385, 0.384615385, 0.3, 0.266666667, 0.142857143, 0.0, 0.25, 0.666666667, 0.666666667, 0.7],
  "G|G": [0.714285714, 0.692307692, 0.384615385, 0.529411765, 0.785714286, 0.681818182, 0.6875, 0.615384615, 0.538461538, 0.4, 0.428571429, 0.529411765, 0.421052632, 0.428571429, 0.272727273, 0.0, 0.235294118, 0.476190476, 0.448275862, 0.428571429],
  "G|T": [0.9, 0.846153846, 0.75, 0.9, 0.866666667, 1.0, 1.0, 1.0, 0.642857143, 0.933333333, 1.0, 0.933333333, 0.923076923, 0.75, 0.941176471, 1.0, 0.933333333, 0.692307692, 0.714285714, 0.9375],
  "U|C": [0.956521739, 0.84, 0.5, 0.625, 0.64, 0.571428571, 0.588235294, 0.733333333, 0.619047619, 0.5, 0.4, 0.5, 0.260869565, 0.0, 0.05, 0.346153846, 0.117647059, 0.333333333, 0.25, 0.176470588],
  "U|G": [0.857142857, 0.857142857, 0.428571429, 0.647058824, 1.0, 0.909090909, 0.6875, 1.0, 0.923076923, 0.533333333, 0.666666667, 0.947368421, 0.789473684, 0.285714286, 0.272727273, 0.666666667, 0.705882353, 0.428571429, 0.275862069, 0.090909091],
  "U|T": [1.0, 0.846153846, 0.714285714, 0.476190476, 0.5, 0.866666667, 0.875, 0.8, 0.928571429, 0.857142857, 0.75, 0.8, 0.692307692, 0.619047619, 0.578947368, 0.909090909, 0.533333333, 0.666666667, 0.285714286, 0.5625],
};

const CFD_PAM_SCORES = {
  AA: 0.0, AC: 0.0, AG: 0.259259259, AT: 0.0,
  CA: 0.0, CC: 0.0, CG: 0.107142857, CT: 0.0,
  GA: 0.069444444, GC: 0.022222222, GG: 1.0, GT: 0.016129032,
  TA: 0.0, TC: 0.0, TG: 0.038961039, TT: 0.0,
};

const CFD_WT_SPCAS9_PAM_PATTERNS = new Set(["NGG", "NRG"]);

function isWtSpcas9CfdPam(pamPattern) {
  if (pamPattern === null || pamPattern === undefined) return true;
  return CFD_WT_SPCAS9_PAM_PATTERNS.has(String(pamPattern).trim().toUpperCase());
}

export function computeCfdScore(spacer, siteSequence, pamSequence, { pamPattern = null } = {}) {
  let penalty = 1.0;
  const spacerLength = spacer.length;
  for (let ix = 0; ix < spacerLength; ix += 1) {
    const guideBase = spacer[ix];
    const siteBase = siteSequence[ix];
    if (guideBase === siteBase) continue;
    const tableIndex = 20 - (spacerLength - (ix + 1) + 1);
    if (tableIndex < 0 || tableIndex > 19) continue;
    const dnaBase = COMPLEMENT[siteBase];
    const row = CFD_MISMATCH_PENALTIES[`${guideBase === "T" ? "U" : guideBase}|${dnaBase || ""}`];
    if (!row) continue;
    penalty *= row[tableIndex];
  }
  let pamWeight = 1.0;
  if (isWtSpcas9CfdPam(pamPattern)) {
    const lookedUp = CFD_PAM_SCORES[pamSequence.toUpperCase().slice(-2)];
    pamWeight = lookedUp === undefined ? 1.0 : lookedUp;
  }
  return roundTo(penalty * pamWeight, 6);
}

export function scanOfftargets({ protospacer, references, pam = "NGG", maxMismatches = 4, seedLength = 8, scoreModel = "mit" }) {
  if (!["mit", "cfd", "both"].includes(scoreModel)) throw new Error("scoreModel must be mit, cfd, or both");
  const spacer = normalizeDna(protospacer);
  const pamClean = pam.trim().toUpperCase();
  const refMap = typeof references === "string" ? { reference: normalizeDna(references) } : references;
  const pLen = spacer.length;
  const pamLen = pamClean.length;
  const seedStart = pLen - seedLength + 1;
  const hits = [];
  const withCfd = scoreModel !== "mit";

  for (const [refName, rawSeq] of Object.entries(refMap)) {
    const refSeq = normalizeDna(rawSeq);
    const refLen = refSeq.length;
    const rcRef = reverseComplement(refSeq);
    for (const [strand, scanSeq] of [["+", refSeq], ["-", rcRef]]) {
      for (let pStart = 0; pStart <= refLen - pLen - pamLen; pStart += 1) {
        const pEnd = pStart + pLen;
        const pamSeq = scanSeq.slice(pEnd, pEnd + pamLen);
        if (!matchesIupac(pamSeq, pamClean)) continue;
        const siteSeq = scanSeq.slice(pStart, pEnd);
        const mmPos = [];
        for (let i = 0; i < pLen; i += 1) if (spacer[i] !== siteSeq[i]) mmPos.push(i + 1);
        if (mmPos.length > maxMismatches) continue;
        const seedMm = mmPos.filter((p) => p >= seedStart).length;
        const totalMm = mmPos.length;
        const riskTier =
          totalMm === 0 ? "exact_match" :
          seedMm === 0 && totalMm <= 2 ? "high_risk_seed_match" :
          seedMm <= 1 && totalMm <= 3 ? "moderate_risk" :
          seedMm === 0 ? "low_risk_distal_mismatches" : "low_risk_seed_disrupted";
        const fwdSpan = strand === "+" ? [pStart + 1, pEnd] : [refLen - pEnd + 1, refLen - pStart];
        const pamSpan = strand === "+" ? [pEnd + 1, pEnd + pamLen] : [refLen - (pEnd + pamLen) + 1, refLen - pEnd];
        const align = [...siteSeq].map((ch, idx) => (ch === spacer[idx] ? "." : ch)).join("");
        const mitScore = computeMitScore(mmPos, pLen);
        const winSlice = siteSeq.slice(3, 8);
        const hit = {
          reference: refName,
          strand,
          site_sequence: siteSeq,
          alignment_vs_spacer: align,
          pam: pamSeq,
          forward_span: fwdSpan,
          pam_forward_span: pamSpan,
          total_mismatches: totalMm,
          seed_mismatches: seedMm,
          distal_mismatches: totalMm - seedMm,
          mismatch_positions: mmPos,
          mit_score: mitScore,
          window_4_8_has_a: winSlice.includes("A"),
          window_4_8_has_c: winSlice.includes("C"),
          risk_tier: riskTier,
        };
        if (withCfd) hit.cfd_score = computeCfdScore(spacer, siteSeq, pamSeq, { pamPattern: pamClean });
        hits.push(hit);
      }
    }
  }

  hits.sort((a, b) => {
    if (a.total_mismatches !== b.total_mismatches) return a.total_mismatches - b.total_mismatches;
    if (a.mit_score !== b.mit_score) return b.mit_score - a.mit_score;
    if (withCfd && a.cfd_score !== b.cfd_score) return b.cfd_score - a.cfd_score;
    if (a.seed_mismatches !== b.seed_mismatches) return a.seed_mismatches - b.seed_mismatches;
    if (a.reference !== b.reference) return a.reference < b.reference ? -1 : 1;
    if (a.forward_span[0] !== b.forward_span[0]) return a.forward_span[0] - b.forward_span[0];
    return a.strand < b.strand ? -1 : 1;
  });

  let offtargetMitSum = 0;
  let offtargetCfdSum = 0;
  let winACount = 0;
  let winCCount = 0;
  const tierCounts = {};
  for (const h of hits) {
    tierCounts[h.risk_tier] = (tierCounts[h.risk_tier] || 0) + 1;
    if (h.total_mismatches > 0) {
      offtargetMitSum += h.mit_score;
      if (withCfd) offtargetCfdSum += h.cfd_score;
      if (h.window_4_8_has_a) winACount += 1;
      if (h.window_4_8_has_c) winCCount += 1;
    }
  }
  const localSpec = roundTo(100.0 / (1.0 + offtargetMitSum), 2);
  const summary = {
    total_hits: hits.length,
    local_specificity_score: localSpec,
    offtarget_hits_with_window_a: winACount,
    offtarget_hits_with_window_c: winCCount,
    counts_by_risk_tier: Object.fromEntries(Object.entries(tierCounts).sort(([a], [b]) => (a < b ? -1 : 1))),
  };
  if (withCfd) summary.cfd_specificity_score = roundTo(100.0 / (1.0 + offtargetCfdSum), 2);

  const report = {
    schema_id: "baseevidence-offtarget-scan/1",
    scope: "local_reference_scan_not_whole_genome",
    protospacer: spacer,
    pam_pattern: pamClean,
    max_mismatches: maxMismatches,
    seed_length: seedLength,
  };
  if (scoreModel !== "mit") report.score_model = scoreModel;
  if (withCfd) {
    report.cfd_pam_model = isWtSpcas9CfdPam(pamClean) ? "spcas9_wt_ngg" : "spcas9_wt_ngg_inapplicable";
  }
  report.references_scanned = Object.fromEntries(Object.entries(refMap).map(([name, seq]) => [name, normalizeDna(seq).length]));
  report.hits = hits;
  report.summary = summary;
  return report;
}

function allocateLargestRemainder(fractions, total) {
  const raw = {};
  const floors = {};
  let used = 0;
  for (const k of CELL_STATES) {
    raw[k] = fractions[k] * total;
    floors[k] = Math.floor(raw[k]);
    used += floors[k];
  }
  const rem = total - used;
  const order = [...CELL_STATES].sort((a, b) => {
    const diff = (raw[b] - floors[b]) - (raw[a] - floors[a]);
    if (Math.abs(diff) > 1e-12) return diff;
    return CELL_STATES.indexOf(a) - CELL_STATES.indexOf(b);
  });
  for (let i = 0; i < rem; i += 1) floors[order[i]] += 1;
  return floors;
}

export function simulateMosaicism({
  deliveryFraction,
  perAlleleEditProb,
  bystanderFreeProb = 1.0,
  ploidy = 2,
  totalCells = 1000,
}) {
  const d = Number(deliveryFraction);
  const p = Number(perAlleleEditProb);
  const q = Number(bystanderFreeProb);
  const pClean = p * q;
  const pBys = p * (1 - q);
  const p0 = 1 - p;

  let homClean; let hetClean; let withBys; let unedited; let anyEdited; let homAny; let hetAny;
  if (ploidy === 2) {
    homClean = d * pClean * pClean;
    hetClean = d * 2 * pClean * p0;
    withBys = d * (pBys * pBys + 2 * pBys * (pClean + p0));
    unedited = (1 - d) + d * p0 * p0;
    anyEdited = d * (1 - p0 * p0);
    homAny = d * p * p;
    hetAny = d * 2 * p * p0;
  } else {
    homClean = d * pClean;
    hetClean = 0;
    withBys = d * pBys;
    unedited = (1 - d) + d * p0;
    anyEdited = d * p;
    homAny = d * p;
    hetAny = 0;
  }

  const rawFracs = {
    homozygous_intended_only: Math.max(0, homClean),
    heterozygous_intended_only: Math.max(0, hetClean),
    edited_with_bystander: Math.max(0, withBys),
    unedited: Math.max(0, unedited),
  };
  const bulkNgs = d * p;
  const bulkClean = d * pClean;
  const ratio = bulkNgs > 0 ? roundTo(anyEdited / bulkNgs, 6) : null;
  const gridCounts = allocateLargestRemainder(rawFracs, 100);
  const gridCells = [];
  for (const state of CELL_STATES) {
    for (let i = 0; i < gridCounts[state]; i += 1) gridCells.push(state);
  }
  const cleanAny = homClean + hetClean;
  const profile =
    unedited >= 0.99 ? "virtually_unedited" :
    homClean >= 0.85 ? "high_biallelic_uniformity" :
    cleanAny >= 0.80 ? "high_dominant_coverage_mixed_zygosity" : "mosaic_patchwork";

  return {
    schema_id: "baseevidence-mosaicism-simulation/1",
    in_silico_only: true,
    cell_fractions: Object.fromEntries(Object.entries(rawFracs).map(([k, v]) => [k, roundTo(v, 6)])),
    expected_cell_counts: allocateLargestRemainder(rawFracs, totalCells),
    bulk_metrics: {
      bulk_ngs_allele_fraction: roundTo(bulkNgs, 6),
      bulk_intended_only_allele_fraction: roundTo(bulkClean, 6),
      any_edited_cell_fraction: roundTo(anyEdited, 6),
      any_intended_only_clean_cell_fraction: roundTo(cleanAny, 6),
      homozygous_any_edited_cell_fraction: roundTo(homAny, 6),
      heterozygous_any_edited_cell_fraction: roundTo(hetAny, 6),
      allele_to_cell_ratio: ratio,
    },
    mosaicism_profile: profile,
    grid_100_counts: gridCounts,
    grid_100_cells: gridCells,
  };
}

export function simulateMultiplex({
  lociCount,
  perLocusCellEfficiency,
  purityPerLocus = 1.0,
  confidence = 0.95,
  ploidy = 2,
}) {
  if (!Number.isInteger(lociCount) || lociCount < 1 || lociCount > 10) {
    throw new Error("lociCount must be an integer between 1 and 10");
  }
  const q = Number(purityPerLocus);
  const c = Number(confidence);
  if (!Number.isFinite(q) || q < 0 || q > 1) throw new Error("purityPerLocus must be in [0, 1]");
  if (!Number.isFinite(c) || c <= 0 || c >= 1) throw new Error("confidence must be in (0, 1)");
  if (ploidy !== 1 && ploidy !== 2) throw new Error("ploidy must be 1 or 2");

  const efficiencies = Array.isArray(perLocusCellEfficiency)
    ? perLocusCellEfficiency.map(Number)
    : Array.from({ length: lociCount }, () => Number(perLocusCellEfficiency));
  if (efficiencies.length !== lociCount) {
    throw new Error(`perLocusCellEfficiency length (${efficiencies.length}) must match lociCount (${lociCount})`);
  }
  for (const eff of efficiencies) {
    if (!Number.isFinite(eff) || eff < 0 || eff > 1) throw new Error("efficiency must be in [0, 1]");
  }

  let jointEdited = 1.0;
  let jointClean = 1.0;
  for (const eff of efficiencies) {
    jointEdited *= eff;
    jointClean *= eff * q;
  }

  let expectedClones = null;
  let clonesForConf = null;
  if (jointClean >= 1.0) {
    expectedClones = 1.0;
    clonesForConf = 1;
  } else if (jointClean > 0.0) {
    expectedClones = roundTo(1.0 / jointClean, 2);
    clonesForConf = Math.ceil(Math.log(1.0 - c) / Math.log(1.0 - jointClean));
  }

  const nDsbs = ploidy * lociCount;
  const pairwisePairs = (nDsbs * (nDsbs - 1)) / 2;

  let strategyNote;
  if (lociCount === 1) {
    strategyNote = "Single-locus edit: no inter-locus translocation pairs; focus on on-target bystander purity and delivery.";
  } else if (clonesForConf !== null && clonesForConf <= 24) {
    strategyNote = "Simultaneous pooled base/prime editing is feasible within routine clonal screening while avoiding Cas9 DSB translocation pairs.";
  } else {
    strategyNote = "Joint clean yield drops exponentially with k; consider sequential editing rounds with clonal QC or enriching edited cells.";
  }

  return {
    schema_id: "baseevidence-multiplex-simulation/1",
    in_silico_only: true,
    inputs: {
      loci_count: lociCount,
      per_locus_cell_efficiencies: efficiencies.map((e) => roundTo(e, 6)),
      purity_per_locus: q,
      confidence: c,
      ploidy,
    },
    yield_metrics: {
      joint_all_loci_edited_fraction: roundTo(jointEdited, 6),
      joint_all_loci_clean_fraction: roundTo(jointClean, 6),
      expected_clones_for_1_clean_hit: expectedClones,
      clones_needed_for_confidence: clonesForConf,
    },
    dsb_translocation_comparison: {
      cas9_nuclease_simultaneous_dsbs: nDsbs,
      cas9_nuclease_pairwise_rearrangement_pairs: pairwisePairs,
      base_editor_deliberate_dsbs: 0,
      summary: `At k=${lociCount} (${ploidy}n), active Cas9 nucleases create ${nDsbs} simultaneous DSBs (${pairwisePairs} distinct break-end pairings capable of translocations/deletions), whereas nickase base editors introduce 0 deliberate DSBs.`,
    },
    strategy_note: strategyNote,
  };
}

const SINGLE_AAV_LIMIT_KB = 4.7;

export const DELIVERY_MODALITIES = {
  abe: { name: "Adenine Base Editor (ABE)", payload_kb: 4.9, reversible: false, cargo_class: "protein_or_mrna" },
  cbe: { name: "Cytosine Base Editor (CBE)", payload_kb: 5.1, reversible: false, cargo_class: "protein_or_mrna" },
  cgbe_aybe: { name: "Transversion Base Editors (CGBE / AYBE)", payload_kb: 5.2, reversible: false, cargo_class: "protein_or_mrna" },
  prime_editing: { name: "Prime Editing (PE2 / PE3 / PEmax)", payload_kb: 6.3, reversible: false, cargo_class: "protein_or_mrna" },
  crispri_epigenetic: { name: "CRISPRi / CRISPRa / CRISPRoff (Epigenetic)", payload_kb: 4.8, reversible: true, cargo_class: "protein_or_mrna" },
  adar_rna: { name: "ADAR RNA Base Editing (LEAPER / arRNA)", payload_kb: 0.2, reversible: true, cargo_class: "short_rna_oligo" },
  small_molecule_oligo: { name: "Small-Molecule / ASO / siRNA Pharmacology", payload_kb: 0.01, reversible: true, cargo_class: "small_mol_or_aso" },
};

export const DELIVERY_TISSUES = {
  liver: {
    name: "Liver Hepatocytes (systemic in vivo)",
    barrier_note: "Fenestrated sinusoidal endothelium (~100-150 nm pores) allows high-efficiency systemic LNP-mRNA and eVLP uptake.",
    sibling_repos: ["regen-workbench", "geroscience-compound-atlas"],
  },
  retina_rpe: {
    name: "Retinal Pigment Epithelium (subretinal local)",
    barrier_note: "Immune-privileged local compartment accessible via subretinal injection of nanocapsules, eVLPs, or dual AAV; spatial spread stays localized around bleb.",
    sibling_repos: ["regen-workbench"],
  },
  iris_stroma: {
    name: "Anterior Iris Stroma (ocular topical / intracameral)",
    barrier_note: "Corneal and stromal diffusion barriers make uniform cellular coverage hard for ~70-150 nm particles; partial permanent DNA editing risks visible sectoral mosaicism.",
    sibling_repos: ["reversible-iris-color-change"],
  },
  dermal_papilla_hair: {
    name: "Hair Follicle / Dermal Papilla (~3-4 mm dermis)",
    barrier_note: "Stratum corneum and ~3-4 mm dermal depth block in vivo macromolecular delivery; ex vivo DP/follicle-germ editing with pre-graft QC avoids the topical barrier.",
    sibling_repos: ["anagen"],
  },
  cns_brain: {
    name: "Central Nervous System (intrathecal / ICV)",
    barrier_note: "Blood-brain barrier and narrow extracellular space (~40-60 nm) restrict bulk diffusion of ~100-150 nm particles (e.g., Banskota 2022: 53-55% in GFP+ vs 4-6% bulk cortex/mid-brain).",
    sibling_repos: ["regen-workbench"],
  },
  ex_vivo_cells: {
    name: "Ex Vivo Primary Cells / iPSCs / Bioprinted Grafts",
    barrier_note: "Direct electroporation or eVLP transduction reaches >85-95% of cells and permits clonal intended-only screening before grafting.",
    sibling_repos: ["bioprinting-workbench", "regen-workbench", "anagen"],
  },
  preimplantation_embryo: {
    name: "Pre-Implantation Research Embryo (microinjection)",
    barrier_note: "Direct microinjection bypasses tissue barriers, but PGT embryo selection avoids editor off-targets and mosaicism whenever unaffected embryos exist.",
    sibling_repos: ["artificial-womb-models"],
  },
  plant_protoplast: {
    name: "Crop Plant Protoplasts / Callus (clonal regeneration)",
    barrier_note: "Cell-wall bypass via protoplast PEG transfection, biolistics, or Agrobacterium paired with clonal regeneration avoids mammalian delivery constraints.",
    sibling_repos: ["rural-florida-agriculture", "habitat-resource-sandbox"],
  },
};

const DELIVERY_VEHICLES = [
  { id: "lnp_mrna", name: "Lipid Nanoparticle (LNP-mRNA / sgRNA)", particle_size_nm: "70-100 nm", max_cargo_kb: 12.0, exposure_window: "transient_hours_to_days", dna_integration_risk: "none_mrna_only", compatible_cargos: ["protein_or_mrna", "short_rna_oligo"] },
  { id: "evlp_rnp", name: "Engineered Virus-Like Particle (v4 eVLP RNP)", particle_size_nm: "100-150 nm", max_cargo_kb: 10.0, exposure_window: "ultra_transient_hours", dna_integration_risk: "minimal_dna_free_rnp", compatible_cargos: ["protein_or_mrna"] },
  { id: "aav_single", name: "Single AAV Vector (<=4.7 kb ITR limit)", particle_size_nm: "~25 nm", max_cargo_kb: SINGLE_AAV_LIMIT_KB, exposure_window: "persistent_months_to_years", dna_integration_risk: "low_nonzero_vector_integration", compatible_cargos: ["protein_or_mrna", "short_rna_oligo"] },
  { id: "aav_dual_intein", name: "Dual Split-Intein AAV Vectors", particle_size_nm: "~25 nm", max_cargo_kb: 8.5, exposure_window: "persistent_months_to_years", dna_integration_risk: "low_nonzero_vector_integration", compatible_cargos: ["protein_or_mrna"] },
  { id: "ex_vivo_electroporation_rnp", name: "Ex Vivo RNP / mRNA Electroporation (or Microinjection)", particle_size_nm: "direct_physical", max_cargo_kb: 15.0, exposure_window: "ultra_transient_hours", dna_integration_risk: "none_rnp_or_mrna", compatible_cargos: ["protein_or_mrna", "short_rna_oligo"] },
  { id: "oligo_depot_small_mol", name: "Small-Molecule / Synthetic Oligo Topical or Depot", particle_size_nm: "<5 nm", max_cargo_kb: 0.5, exposure_window: "reversible_dose_dependent", dna_integration_risk: "none", compatible_cargos: ["short_rna_oligo", "small_mol_or_aso"] },
];

const TISSUE_VEHICLE_FIT = {
  "lnp_mrna|liver": ["established_precedent", "Clinical phase 1 human precedent (VERVE-102, YOLT-101) and NHP durability benchmarks for liver PCSK9 base editing.", ["pcsk9-vereve102-humans-2026", "pcsk9-yolt101-humans-2026", "pcsk9-macaques-2021"]],
  "evlp_rnp|liver": ["preclinical_or_conditional", "63% mouse liver Pcsk9 editing and 78% protein knockdown with 0 detected CIRCLE-seq off-targets at 1 week; NHP/human PK and repeat-dosing immunity remain open.", ["evlp-banskota-2022"]],
  "aav_dual_intein|liver": ["preclinical_or_conditional", "Transduces hepatocytes well, but persistent DNA expression increases off-target exposure and vector integration risk relative to transient LNP-mRNA or eVLP.", ["progeria-mice-2021", "evlp-banskota-2022"]],
  "aav_single|liver": ["preclinical_or_conditional", "Fits compact RNA/arRNA payloads (<=4.7 kb); prolonged expression elevates off-target/integration considerations vs transient oligos.", ["progeria-mice-2021"]],
  "oligo_depot_small_mol|liver": ["established_precedent", "GalNAc-conjugated ASO/siRNA and synthetic arRNA formats achieve mature, reversible hepatocyte dosing without permanent DNA edits.", ["adar-leaper-qu-2019"]],
  "evlp_rnp|retina_rpe": ["preclinical_or_conditional", "Subretinal v4 ABE7.10-NG-eVLP restored Rpe65 protein and scotopic ERG in rd12 mice with zero residual BE protein at 5 weeks.", ["evlp-banskota-2022"]],
  "lnp_mrna|retina_rpe": ["preclinical_or_conditional", "Nonviral silica/lipid nanocapsules delivered ABE8e mRNA to localized mouse RPE and rescued Kir7.1 ERG c-waves (Kabra 2023).", ["kcnj13-retina-2023"]],
  "aav_dual_intein|retina_rpe": ["preclinical_or_conditional", "High RPE tropism in subretinal bleb; prolonged expression raises bystander/RNA off-target duration vs transient RNP/eVLP.", ["evlp-banskota-2022"]],
  "aav_single|retina_rpe": ["preclinical_or_conditional", "Strong RPE tropism when cargo fits <=4.7 kb (e.g., compact arRNA/U6 guides).", ["kcnj13-retina-2023"]],
  "oligo_depot_small_mol|retina_rpe": ["preclinical_or_conditional", "Intravitreal/subretinal antisense oligos diffuse broadly and stay reversible, requiring repeat maintenance dosing.", ["adar-leaper-qu-2019"]],
  "oligo_depot_small_mol|iris_stroma": ["established_precedent", "Diffusible small-molecule TYR inhibitors or local ASO/arRNA depots provide uniform, reversible pigmentation control without permanent sectoral mosaicism.", ["adar-leaper-qu-2019"]],
  "lnp_mrna|iris_stroma": ["major_barrier", "Poor trans-corneal penetration and uneven anterior-chamber stromal uptake; partial permanent DNA editing risks patchy heterochromia.", []],
  "evlp_rnp|iris_stroma": ["major_barrier", "~100-150 nm particles face dense iris stromal diffusion barriers and require intraocular injection; no in vivo iris-stroma editing precedent.", ["evlp-banskota-2022"]],
  "aav_dual_intein|iris_stroma": ["major_barrier", "Requires intracameral delivery, risks off-target corneal/trabecular transduction, and persistent expression conflicts with reversibility.", []],
  "aav_single|iris_stroma": ["major_barrier", "Requires intracameral delivery and carries persistent transduction risk outside target melanocytes.", []],
  "ex_vivo_electroporation_rnp|dermal_papilla_hair": ["preclinical_or_conditional", "Bypasses the ~3-4 mm dermal barrier by editing expanded dermal papilla cells or follicle germs ex vivo with clonal QC before grafting.", ["col7a1-rdeb-2022"]],
  "oligo_depot_small_mol|dermal_papilla_hair": ["established_precedent", "Topical/intradermal small molecules (e.g., 5-alpha-reductase / androgen modulators) and microneedle oligos stay reversible and avoid permanent systemic effects.", ["adar-leaper-qu-2019"]],
  "lnp_mrna|dermal_papilla_hair": ["major_barrier", "Intact stratum corneum and ~3-4 mm follicle bulb depth severely limit in vivo dermal LNP coverage.", []],
  "evlp_rnp|dermal_papilla_hair": ["major_barrier", "~100-150 nm eVLPs edit cultured dermal fibroblasts at >95% ex vivo, but face steep dermal-matrix diffusion barriers in vivo.", ["evlp-banskota-2022"]],
  "aav_dual_intein|dermal_papilla_hair": ["major_barrier", "Requires intradermal injection with mosaic follicular coverage and persistent expression.", []],
  "aav_single|dermal_papilla_hair": ["major_barrier", "Requires intradermal injection and mosaic follicular coverage.", []],
  "aav_dual_intein|cns_brain": ["preclinical_or_conditional", "~25 nm AAV9/PHP.eB capsids diffuse far better through CNS parenchyma than ~100-150 nm particles, though prolonged expression increases off-target exposure.", ["progeria-mice-2021"]],
  "aav_single|cns_brain": ["preclinical_or_conditional", "Compact ~25 nm AAV capsids fit short RNA cargoes (<=4.7 kb) for broad CNS transduction.", ["progeria-mice-2021"]],
  "evlp_rnp|cns_brain": ["major_barrier", "P0 ICV v4 eVLPs edited 53-55% of transduced GFP+ nuclei but only 4.4-6.1% of bulk cortex/mid-brain due to ~100-150 nm extracellular-space diffusion limits.", ["evlp-banskota-2022"]],
  "lnp_mrna|cns_brain": ["major_barrier", "Standard systemic LNPs do not cross the blood-brain barrier and diffuse poorly through solid brain parenchyma.", []],
  "oligo_depot_small_mol|cns_brain": ["established_precedent", "Intrathecal ASOs (nusinersen class) achieve clinically validated CNS parenchymal diffusion with reversible repeat dosing.", ["adar-leaper-qu-2019"]],
  "ex_vivo_electroporation_rnp|ex_vivo_cells": ["established_precedent", "Standard clinical/preclinical ex vivo route (BEACON CD34+ HSPC trial, COL7A1 RDEB fibroblasts, iPSC grafts) enabling clonal intended-only QC before transplant.", ["sickle-beacon-risto-2026", "col7a1-rdeb-2022", "epeg-nelson-2022"]],
  "evlp_rnp|ex_vivo_cells": ["preclinical_or_conditional", "Achieved >95% COL7A1 correction in RDEB fibroblasts and 45-60% B2M/CIITA disruption in primary human T cells with minimal viability loss.", ["evlp-banskota-2022"]],
  "lnp_mrna|ex_vivo_cells": ["preclinical_or_conditional", "Gentle ex vivo mRNA transfection option for sensitive primary cells and T cells when electroporation toxicity is limiting.", ["col7a1-rdeb-2022"]],
  "oligo_depot_small_mol|ex_vivo_cells": ["preclinical_or_conditional", "Direct transfection of synthetic arRNA/ASO into primary human cells (e.g., Hurler IDUA W402X fibroblasts in LEAPER).", ["adar-leaper-qu-2019"]],
  "aav_dual_intein|ex_vivo_cells": ["major_barrier", "Unnecessary persistent DNA exposure ex vivo when transient RNP/mRNA electroporation or eVLP achieves higher purity.", []],
  "aav_single|ex_vivo_cells": ["major_barrier", "Unnecessary persistent DNA exposure ex vivo compared with transient RNP/mRNA/oligo transfection.", []],
  "ex_vivo_electroporation_rnp|preimplantation_embryo": ["preclinical_or_conditional", "Zygote microinjection of high-fidelity ABE8e-Y149V or PE RNPs avoids Cas9 DSB chromothripsis in research embryos; PGT remains lower-risk for heterozygous clinical risks.", ["abe8e-y149v-2026", "embryo-dsb-zuccaro-2020"]],
  "lnp_mrna|preimplantation_embryo": ["major_barrier", "Zona pellucida blocks standard nanoparticle uptake; research models rely on direct microinjection.", ["embryo-dsb-zuccaro-2020"]],
  "ex_vivo_electroporation_rnp|plant_protoplast": ["established_precedent", "Protoplast PEG/RNP transfection or biolistics with clonal plant regeneration avoids DNA integration and mammalian delivery constraints (Zong 2017, Jin 2019, Tra 2021).", ["plant-cbe-2017", "plant-cbe-offtargets-2019"]],
};

const DELIVERY_TIER_ORDER = {
  established_precedent: 0,
  preclinical_or_conditional: 1,
  major_barrier: 2,
  incompatible: 3,
};

export function compareDelivery({ modality, tissue, requireReversible = false }) {
  const mod = DELIVERY_MODALITIES[modality];
  if (!mod) throw new Error(`Unknown modality: ${modality}`);
  const tis = DELIVERY_TISSUES[tissue];
  if (!tis) throw new Error(`Unknown tissue: ${tissue}`);
  const payloadKb = Number(mod.payload_kb);
  const revConflict = Boolean(requireReversible) && !mod.reversible;

  const routes = DELIVERY_VEHICLES.map((veh) => {
    const vid = veh.id;
    const cargoOk = veh.compatible_cargos.includes(mod.cargo_class);
    const sizeOk = payloadKb <= veh.max_cargo_kb;
    let tier;
    let packagingStatus;
    let rationale;
    let citations = [];

    if (!cargoOk) {
      tier = "incompatible";
      packagingStatus = "incompatible_cargo_class";
      rationale = `${veh.name} does not carry ${mod.cargo_class} cargoes.`;
    } else if (!sizeOk) {
      tier = "incompatible";
      packagingStatus = vid === "aav_single" ? "exceeds_4.7kb_aav_limit" : "exceeds_cargo_limit";
      rationale = `${mod.name} (~${payloadKb} kb) exceeds the ${veh.max_cargo_kb} kb packaging ceiling of ${veh.name}; use split-intein dual AAV, LNP-mRNA, or eVLP instead.`;
    } else {
      packagingStatus = vid === "aav_dual_intein" ? "fits_split_intein" : "fits";
      const match = TISSUE_VEHICLE_FIT[`${vid}|${tissue}`];
      if (match) {
        [tier, rationale, citations] = match;
      } else {
        tier = "incompatible";
        rationale = `${veh.name} is not applicable to ${tis.name}.`;
      }
    }

    return {
      vehicle_id: vid,
      vehicle_name: veh.name,
      feasibility_tier: tier,
      packaging_status: packagingStatus,
      particle_size_nm: veh.particle_size_nm,
      max_cargo_kb: veh.max_cargo_kb,
      exposure_window: veh.exposure_window,
      dna_integration_risk: veh.dna_integration_risk,
      rationale,
      cited_study_ids: [...citations],
    };
  });

  routes.sort((a, b) => {
    const dt = DELIVERY_TIER_ORDER[a.feasibility_tier] - DELIVERY_TIER_ORDER[b.feasibility_tier];
    if (dt !== 0) return dt;
    return a.vehicle_id < b.vehicle_id ? -1 : a.vehicle_id > b.vehicle_id ? 1 : 0;
  });

  const recRev = revConflict ? ["small_molecule_oligo", "adar_rna", "crispri_epigenetic"] : [];
  return {
    schema_id: "baseevidence-delivery-fit/1",
    in_silico_and_literature_only: true,
    inputs: {
      modality,
      modality_name: mod.name,
      payload_kb: payloadKb,
      modality_reversible: mod.reversible,
      tissue,
      tissue_name: tis.name,
      require_reversible: Boolean(requireReversible),
    },
    reversibility_conflict: revConflict,
    reversibility_note: revConflict
      ? `${mod.name} makes a permanent DNA change and conflicts with require_reversible=True; consider ${recRev.join(", ")}.`
      : `${mod.name} matches the requested reversibility constraint.`,
    tissue_barrier_note: tis.barrier_note,
    sibling_repos: [...tis.sibling_repos],
    routes,
    summary: {
      established_or_preclinical_routes: routes.filter((r) => r.feasibility_tier === "established_precedent" || r.feasibility_tier === "preclinical_or_conditional").length,
      top_route: routes[0]?.vehicle_id || null,
      top_route_tier: routes[0]?.feasibility_tier || null,
      fits_single_aav: payloadKb <= SINGLE_AAV_LIMIT_KB,
    },
  };
}

export function analyzeLocusPanel(loci, track = null) {
  const filtered = track ? loci.filter((loc) => (loc.sibling_repos || []).includes(track)) : loci;
  const rows = filtered.map((loc) => {
    const codingStrand = loc.coding_strand || "+";
    const isTwinpe = loc.default_mode === "twinpe";
    let chemistry = "indel";
    let targetCodonImpact = null;
    let beTotal = 0;
    let beZero = 0;
    let bestSite = null;
    let primeCandidates = null;
    let twinpeSummary = null;
    if (isTwinpe) {
      const tpeRep = analyzeTwinPe({
        sequence: loc.starting_sequence,
        editStart: loc.twinpe_edit_start,
        editEnd: loc.twinpe_edit_end,
        payloadPreset: loc.twinpe_payload_preset ?? null,
        overlapLength: 20,
      });
      chemistry = "twinpe";
      beTotal = 0;
      beZero = 0;
      twinpeSummary = {
        edit_span_1based: tpeRep.edit_span_1based,
        payload_preset: tpeRep.payload_preset,
        pairs_found: tpeRep.summary.total_pairs_found,
        warning_free_pairs: tpeRep.summary.warning_free_pairs,
      };
    } else {
      const isSingleAlt = String(loc.target_alt || "").length === 1;
      if (isSingleAlt) {
        const sRep = analyzeSite({
          sequence: loc.starting_sequence,
          position: loc.position,
          alt: loc.target_alt,
          frame: loc.frame ?? null,
          codingStrand,
        });
        chemistry = sRep.chemistry;
        targetCodonImpact = sRep.target_codon_impact;
        beTotal = sRep.summary.total_candidates;
        beZero = sRep.summary.zero_bystander_candidates;
        bestSite = sRep.candidates.length ? sRep.candidates[0] : null;
      }
      const pRep = analyzePrimeSite({
        sequence: loc.starting_sequence,
        position: loc.position,
        alt: loc.target_alt,
      });
      primeCandidates = pRep.summary.total_candidates;
    }
    let crispriCount = null;
    if (loc.tss_position !== null && loc.tss_position !== undefined) {
      const prRep = analyzePromoterCrispriA({
        sequence: loc.starting_sequence,
        tssPosition: loc.tss_position,
        mode: "crispri",
        geneStrand: loc.gene_strand,
      });
      crispriCount = prRep.summary.total_candidates;
    }
    let adar = null;
    if (
      !isTwinpe &&
      String(loc.target_alt || "").length === 1 &&
      ((codingStrand === "+" && loc.starting_base === "A") || (codingStrand === "-" && loc.starting_base === "T"))
    ) {
      const aRep = analyzeAdarRna({
        sequence: loc.starting_sequence,
        position: loc.position,
        frame: loc.frame ?? null,
        codingStrand,
      });
      adar = {
        triplet_context: aRep.triplet_context,
        preference_score: aRep.preference_score,
        preference_tier: aRep.preference_tier,
      };
    }
    const row = {
      id: loc.id,
      gene: loc.gene,
      species: loc.species_label || loc.species || "Homo sapiens",
      assembly: loc.assembly || "GRCh38",
      genomic_coordinate: `chr${loc.chromosome}:${loc.target_genomic_pos}`,
      default_mode: loc.default_mode,
      chemistry,
      coding_strand: codingStrand,
      target_codon_impact: targetCodonImpact,
      base_editor_candidates: beTotal,
      zero_bystander_candidates: beZero,
      best_base_editor: bestSite === null ? null : {
        editor: bestSite.editor,
        pam: bestSite.pam,
        target_window_position: bestSite.target_window_position,
        bystander_count: bestSite.bystander_count,
      },
      prime_candidates: primeCandidates,
      adar_rna: adar,
      crispri_candidates: crispriCount,
      sibling_repos: loc.sibling_repos || [],
    };
    if (twinpeSummary) row.twinpe = twinpeSummary;
    return row;
  });
  return {
    schema_id: "baseevidence-locus-panel-comparison/1",
    in_silico_only: true,
    track_filter: track,
    locus_count: rows.length,
    rows,
  };
}

const SEQ_TIER_RANK = { strong: 0, pathway_level: 0, moderate: 1, weak: 2, not_applicable: 3 };
const MODALITY_TIEBREAK = {
  small_molecule_oligo: 0,
  abe: 1,
  cbe: 2,
  adar_rna: 3,
  crispri_epigenetic: 4,
  cgbe_aybe: 5,
  prime_editing: 6,
};

export function inferDefaultTissue(locus) {
  const lid = locus?.id || "";
  const repos = new Set(locus?.sibling_repos || []);
  if (repos.has("rural-florida-agriculture") || repos.has("habitat-resource-sandbox")) return "plant_protoplast";
  if (repos.has("reversible-iris-color-change")) return "iris_stroma";
  if (["ar-promoter-tss", "dkk1-promoter-tss", "srd5a2-exon1-splice"].includes(lid)) return "dermal_papilla_hair";
  if (["pcsk9-exon1-splice", "apoc3-ivs2-splice", "angptl3-q135-istop", "pah-r408w-prime"].includes(lid)) return "liver";
  if (lid === "kcnj13-c158g-a") return "retina_rpe";
  if (["b2m-exon1-splice", "ciita-exon3-splice", "trac-exon1-splice", "col7a1-c5047c-t", "hbg1-promoter-bcl11a"].includes(lid)) return "ex_vivo_cells";
  if (repos.has("artificial-womb-models")) return "preimplantation_embryo";
  return "ex_vivo_cells";
}

function buildStrategyOption(modId, seqTier, seqSummary, deliv) {
  const topRoute = deliv.routes[0];
  return {
    modality: modId,
    modality_name: deliv.inputs.modality_name,
    payload_kb: deliv.inputs.payload_kb,
    reversible: deliv.inputs.modality_reversible,
    reversibility_conflict: deliv.reversibility_conflict,
    reversibility_note: deliv.reversibility_note,
    sequence_fit_tier: seqTier,
    sequence_summary: seqSummary,
    top_delivery_vehicle: topRoute.vehicle_id,
    top_delivery_vehicle_name: topRoute.vehicle_name,
    top_delivery_tier: topRoute.feasibility_tier,
    fits_single_aav: deliv.summary.fits_single_aav,
    cited_study_ids: [...topRoute.cited_study_ids],
  };
}

export function recommendStrategy({
  locus = null,
  sequence = null,
  position = null,
  alt = null,
  frame = null,
  codingStrand = "+",
  tssPosition = null,
  geneStrand = "+",
  tissue = null,
  requireReversible = false,
  epegMotif = "tevopreQ1",
}) {
  const seqVal = sequence ?? locus?.starting_sequence;
  const posVal = position ?? locus?.position;
  const altVal = alt ?? locus?.target_alt;
  const frameVal = frame !== undefined && frame !== null ? frame : (locus?.frame ?? null);
  const csVal = locus ? (locus.coding_strand || "+") : (codingStrand || "+");
  const tssVal = tssPosition !== undefined && tssPosition !== null ? tssPosition : (locus?.tss_position ?? null);
  const gsVal = locus ? (locus.gene_strand || "+") : (geneStrand || "+");
  const tissueVal = tissue || (locus ? inferDefaultTissue(locus) : "ex_vivo_cells");
  if (!DELIVERY_TISSUES[tissueVal]) throw new Error(`Unknown tissue: ${tissueVal}`);

  const options = [];
  const isSingleAlt = String(altVal || "").trim().length === 1;

  if (isSingleAlt) {
    const siteRep = analyzeSite({ sequence: seqVal, position: posVal, alt: altVal, frame: frameVal, codingStrand: csVal });
    const chem = siteRep.chemistry;
    const chemMap = { ABE: "abe", CBE: "cbe", CGBE: "cgbe_aybe", AYBE: "cgbe_aybe" };
    if (chemMap[chem]) {
      const modId = chemMap[chem];
      const totalC = siteRep.summary.total_candidates;
      const zeroB = siteRep.summary.zero_bystander_candidates;
      const cgbeM = siteRep.cgbe_motif;
      const aybeCtx = siteRep.aybe_context;
      let seqTier; let seqSummary;
      if (totalC === 0) {
        seqTier = "not_applicable";
        seqSummary = `No PAM/window candidates found for ${chem}.`;
      } else if (chem === "AYBE") {
        const targetAlt = siteRep.alt_base;
        seqTier = targetAlt === "T" || targetAlt === "A" ? "weak" : "moderate";
        const caution = !aybeCtx || aybeCtx.purity_caution ? " A>G byproduct and lower product purity remain expected." : "";
        const tierNote = targetAlt === "T" || targetAlt === "A" ? "A>T is a secondary/weak AYBE product" : "A>C is the favored AYBE transversion";
        seqSummary = `${totalC} AYBE candidate(s); ${tierNote}, whereas Prime Editing gives cleaner product control.${caution}`;
      } else if (chem === "CGBE" && cgbeM && !cgbeM.favorable) {
        seqTier = "moderate";
        seqSummary = `${totalC} CGBE candidate(s), but motif ${cgbeM.triplet} is non-canonical (Prime Editing often gives higher C->G purity).`;
      } else if (zeroB > 0) {
        seqTier = "strong";
        const mn = cgbeM ? ` (${cgbeM.motif_class} motif: ${cgbeM.recommended_editor})` : "";
        seqSummary = `${totalC} ${chem} candidate(s) including ${zeroB} zero-bystander guide(s)${mn}.`;
      } else {
        seqTier = "moderate";
        const mn = cgbeM ? ` (${cgbeM.motif_class} motif)` : "";
        seqSummary = `${totalC} ${chem} candidate(s), all with >=1 window bystander${mn}; check bystander codon impact.`;
      }
      const deliv = compareDelivery({ modality: modId, tissue: tissueVal, requireReversible });
      options.push(buildStrategyOption(modId, seqTier, seqSummary, deliv));
    }
  }

  const primeRep = analyzePrimeSite({
    sequence: seqVal,
    position: posVal,
    alt: altVal,
    epegMotif,
    frame: frameVal,
    codingStrand: csVal,
  });
  const peTotal = primeRep.summary.total_candidates;
  const peClean = primeRep.summary.warning_free_candidates;
  const peTier = peTotal === 0 ? "not_applicable" : peClean > 0 ? "strong" : "moderate";
  const peSummary =
    peTotal === 0
      ? "No pegRNA nicking sites found within default nick-to-edit distance."
      : peClean > 0
        ? `${peTotal} pegRNA candidate(s) (${peClean} warning-free; ${primeRep.summary.candidates_with_pe3_nicks} with PE3 nicks; edit_type=${primeRep.edit_type}).`
        : `${peTotal} pegRNA candidate(s) with minor PBS-GC/5'-C/TTTT cautions (edit_type=${primeRep.edit_type}).`;
  options.push(
    buildStrategyOption(
      "prime_editing",
      peTier,
      peSummary,
      compareDelivery({ modality: "prime_editing", tissue: tissueVal, requireReversible })
    )
  );

  const cleanSeq = String(seqVal || "").replace(/\s+/g, "").toUpperCase();
  const refBase = cleanSeq[posVal - 1];
  if (isSingleAlt && ((csVal === "+" && refBase === "A") || (csVal === "-" && refBase === "T"))) {
    const adarRep = analyzeAdarRna({ sequence: seqVal, position: posVal, frame: frameVal, codingStrand: csVal, shieldBystanders: true });
    const adarTier = adarRep.preference_tier === "favorable" ? "strong" : adarRep.preference_tier === "moderate" ? "moderate" : "weak";
    const adarSummary = `Reversible mRNA A->I(G) triplet ${adarRep.triplet_context} (score ${adarRep.preference_score}, ${adarRep.preference_tier}); ${adarRep.bystander_count} duplex bystander(s) (${adarRep.shielded_bystander_positions.length} A-G shielded).`;
    options.push(
      buildStrategyOption(
        "adar_rna",
        adarTier,
        adarSummary,
        compareDelivery({ modality: "adar_rna", tissue: tissueVal, requireReversible })
      )
    );
  }

  if (tssVal !== null && tssVal !== undefined) {
    const promRep = analyzePromoterCrispriA({ sequence: seqVal, tssPosition: tssVal, mode: "crispri", geneStrand: gsVal });
    const pTot = promRep.summary.total_candidates;
    const pPeak = promRep.summary.optimal_peak_candidates;
    const pTier = pPeak > 0 ? "strong" : pTot > 0 ? "moderate" : "not_applicable";
    const pSummary = `${pTot} CRISPRi promoter site(s) (${pPeak} in optimal +25..+75 bp peak, DNA sequence untouched).`;
    options.push(
      buildStrategyOption(
        "crispri_epigenetic",
        pTier,
        pSummary,
        compareDelivery({ modality: "crispri_epigenetic", tissue: tissueVal, requireReversible })
      )
    );
  }

  if (requireReversible || tissueVal === "iris_stroma" || tissueVal === "dermal_papilla_hair") {
    options.push(
      buildStrategyOption(
        "small_molecule_oligo",
        "pathway_level",
        "Pathway-level reversible comparator (enzyme inhibitor / ASO / siRNA) avoiding PAM constraints and permanent DNA mosaicism.",
        compareDelivery({ modality: "small_molecule_oligo", tissue: tissueVal, requireReversible })
      )
    );
  }

  options.sort((a, b) => {
    const ra = a.reversibility_conflict ? 1 : 0;
    const rb = b.reversibility_conflict ? 1 : 0;
    if (ra !== rb) return ra - rb;
    const da = DELIVERY_TIER_ORDER[a.top_delivery_tier];
    const db = DELIVERY_TIER_ORDER[b.top_delivery_tier];
    if (da !== db) return da - db;
    const sa = SEQ_TIER_RANK[a.sequence_fit_tier];
    const sb = SEQ_TIER_RANK[b.sequence_fit_tier];
    if (sa !== sb) return sa - sb;
    return MODALITY_TIEBREAK[a.modality] - MODALITY_TIEBREAK[b.modality];
  });

  const top = options[0];
  let bottleneck;
  if (top.reversibility_conflict) {
    bottleneck = top.reversibility_note;
  } else if (top.top_delivery_tier === "major_barrier" || top.top_delivery_tier === "incompatible") {
    bottleneck = `Delivery barrier in ${DELIVERY_TISSUES[tissueVal].name}: ${DELIVERY_TISSUES[tissueVal].barrier_note}`;
  } else if (top.sequence_fit_tier !== "strong" && top.sequence_fit_tier !== "pathway_level") {
    bottleneck = `Sequence-level trade-off: ${top.sequence_summary}`;
  } else {
    bottleneck = `Verify genome-wide off-targets, cell-level intended-only denominators, and functional durability in ${DELIVERY_TISSUES[tissueVal].name}.`;
  }

  return {
    schema_id: "baseevidence-strategy-triage/1",
    in_silico_and_literature_only: true,
    inputs: {
      tissue: tissueVal,
      tissue_name: DELIVERY_TISSUES[tissueVal].name,
      require_reversible: Boolean(requireReversible),
      position: posVal,
      alt: altVal,
      frame: frameVal,
      coding_strand: csVal,
      epeg_motif: epegMotif,
    },
    recommended_modality: top.modality,
    recommended_modality_name: top.modality_name,
    top_delivery_vehicle: top.top_delivery_vehicle,
    top_delivery_tier: top.top_delivery_tier,
    key_bottleneck: bottleneck,
    ranked_options: options,
  };
}

export function runBatchTriage({
  targets,
  lociById = {},
  defaultTissue = null,
  defaultRequireReversible = false,
  epegMotif = "tevopreQ1",
}) {
  if (!Array.isArray(targets) || !targets.length) {
    throw new Error("targets must be a non-empty list");
  }
  if (defaultTissue !== null && defaultTissue !== undefined && !DELIVERY_TISSUES[defaultTissue]) {
    throw new Error(`Unknown defaultTissue: ${defaultTissue}`);
  }

  const results = [];
  const countsByMod = {};
  const countsByTier = {};
  let revCount = 0;

  targets.forEach((spec, i) => {
    const idx = i + 1;
    if (!spec || typeof spec !== "object") throw new Error(`Batch target #${idx} must be an object`);
    const locusId = typeof spec.locus === "string" && spec.locus.trim() ? spec.locus.trim() : null;
    const rowId = String(spec.id || locusId || `target_${idx}`).trim();
    const rowRev =
      spec.require_reversible === undefined || spec.require_reversible === null || spec.require_reversible === ""
        ? Boolean(defaultRequireReversible)
        : Boolean(spec.require_reversible);
    if (rowRev) revCount += 1;
    const rowTissue = typeof spec.tissue === "string" && spec.tissue.trim() ? spec.tissue.trim() : null;

    let loc = null;
    let seqVal; let posVal; let altVal; let frameVal; let csVal; let tssVal; let gsVal; let tissueVal;
    if (locusId) {
      loc = lociById[locusId];
      if (!loc) throw new Error(`Unknown curated locus '${locusId}'`);
      seqVal = spec.sequence !== undefined && spec.sequence !== null ? spec.sequence : loc.starting_sequence;
      posVal = spec.position !== undefined && spec.position !== null ? Number(spec.position) : loc.position;
      altVal = spec.alt !== undefined && spec.alt !== null ? spec.alt : loc.target_alt;
      frameVal = spec.frame !== undefined && spec.frame !== null ? Number(spec.frame) : (loc.frame ?? null);
      csVal = spec.coding_strand || loc.coding_strand || "+";
      tssVal = spec.tss_position !== undefined && spec.tss_position !== null ? Number(spec.tss_position) : (loc.tss_position ?? null);
      gsVal = spec.gene_strand || loc.gene_strand || "+";
      tissueVal = rowTissue || defaultTissue || inferDefaultTissue(loc);
    } else {
      seqVal = spec.sequence;
      posVal = spec.position !== undefined && spec.position !== null ? Number(spec.position) : null;
      altVal = spec.alt;
      if (seqVal === undefined || seqVal === null || posVal === null || altVal === undefined || altVal === null) {
        throw new Error(`Target '${rowId}' must declare either 'locus' or all of 'sequence', 'position', and 'alt'`);
      }
      frameVal = spec.frame !== undefined && spec.frame !== null && spec.frame !== "" ? Number(spec.frame) : null;
      csVal = spec.coding_strand || "+";
      tssVal = spec.tss_position !== undefined && spec.tss_position !== null && spec.tss_position !== "" ? Number(spec.tss_position) : null;
      gsVal = spec.gene_strand || "+";
      tissueVal = rowTissue || defaultTissue || "ex_vivo_cells";
    }

    const strat = recommendStrategy({
      locus: loc,
      sequence: seqVal,
      position: posVal,
      alt: altVal,
      frame: frameVal,
      codingStrand: csVal,
      tssPosition: tssVal,
      geneStrand: gsVal,
      tissue: tissueVal,
      requireReversible: rowRev,
      epegMotif,
    });
    const topOpt = strat.ranked_options[0];

    const isSingleAlt = String(altVal).trim().length === 1;
    let chemistry = "indel";
    let beTotal = 0;
    let beZero = 0;
    let bestBeEditor = null;
    let bestBeProto = null;
    let bestBePam = null;
    if (isSingleAlt) {
      const siteRep = analyzeSite({ sequence: seqVal, position: posVal, alt: altVal, frame: frameVal, codingStrand: csVal });
      chemistry = siteRep.chemistry;
      beTotal = siteRep.summary.total_candidates;
      beZero = siteRep.summary.zero_bystander_candidates;
      if (siteRep.candidates.length) {
        bestBeEditor = siteRep.candidates[0].editor;
        bestBeProto = siteRep.candidates[0].protospacer;
        bestBePam = siteRep.candidates[0].pam;
      }
    }

    const primeRep = analyzePrimeSite({
      sequence: seqVal,
      position: posVal,
      alt: altVal,
      epegMotif,
      frame: frameVal,
      codingStrand: csVal,
    });
    const peTotal = primeRep.summary.total_candidates;
    const peClean = primeRep.summary.warning_free_candidates;
    const silentHelpers = primeRep.candidates.length ? (primeRep.candidates[0].silent_helper_mutations || []).length : 0;

    const cleanSeq = String(seqVal).replace(/\s+/g, "").toUpperCase();
    const refBase = cleanSeq[posVal - 1];
    let adarTriplet = null;
    if (isSingleAlt && ((csVal === "+" && refBase === "A") || (csVal === "-" && refBase === "T"))) {
      const adarRep = analyzeAdarRna({ sequence: seqVal, position: posVal, frame: frameVal, codingStrand: csVal, shieldBystanders: true });
      adarTriplet = adarRep.triplet_context;
    }

    let crispriCount = null;
    if (tssVal !== null && tssVal !== undefined) {
      const promRep = analyzePromoterCrispriA({ sequence: seqVal, tssPosition: tssVal, mode: "crispri", geneStrand: gsVal });
      crispriCount = promRep.summary.total_candidates;
    }

    const recMod = strat.recommended_modality;
    const delivTier = strat.top_delivery_tier;
    countsByMod[recMod] = (countsByMod[recMod] || 0) + 1;
    countsByTier[delivTier] = (countsByTier[delivTier] || 0) + 1;

    results.push({
      id: rowId,
      locus: locusId,
      tissue: tissueVal,
      require_reversible: rowRev,
      chemistry,
      recommended_modality: recMod,
      recommended_modality_name: strat.recommended_modality_name,
      top_delivery_vehicle: strat.top_delivery_vehicle,
      top_delivery_vehicle_name: topOpt.top_delivery_vehicle_name,
      top_delivery_tier: delivTier,
      sequence_fit_tier: topOpt.sequence_fit_tier,
      base_editor_candidates: beTotal,
      zero_bystander_candidates: beZero,
      best_base_editor: bestBeEditor,
      best_base_protospacer: bestBeProto,
      best_base_pam: bestBePam,
      prime_candidates: peTotal,
      prime_warning_free_candidates: peClean,
      silent_helper_count: silentHelpers,
      adar_triplet: adarTriplet,
      crispri_candidates: crispriCount,
      key_bottleneck: strat.key_bottleneck,
    });
  });

  return {
    schema_id: "baseevidence-batch-triage/1",
    in_silico_and_literature_only: true,
    inputs: {
      target_count: results.length,
      default_tissue: defaultTissue,
      default_require_reversible: Boolean(defaultRequireReversible),
      epeg_motif: epegMotif,
    },
    summary: {
      total_targets: results.length,
      reversible_required_count: revCount,
      counts_by_recommended_modality: Object.fromEntries(Object.entries(countsByMod).sort(([a], [b]) => (a < b ? -1 : 1))),
      counts_by_delivery_tier: Object.fromEntries(Object.entries(countsByTier).sort(([a], [b]) => (a < b ? -1 : 1))),
    },
    results,
  };
}

const DEFAULT_KNOCKOUT_EDITORS = [
  "spcas9_ngg",
  "spcas9_ye1_cbe",
  "spcas9_abe8e_y149v",
  "spg_ngn",
  "spry_nrn",
  "sacas9_nngrrt",
];

const ISTOP_CODON_RULES = {
  CAA: [[0, "T", "TAA", "Q"]],
  CAG: [[0, "T", "TAG", "Q"]],
  CGA: [[0, "T", "TGA", "R"]],
  TGG: [
    [1, "A", "TAG", "W"],
    [2, "A", "TGA", "W"],
  ],
};

export function scanKnockoutTargets({
  sequence,
  frame = 0,
  codingStrand = "+",
  editors = null,
  includeSpliceMotifs = true,
  spliceDonorPositions = null,
  spliceAcceptorPositions = null,
}) {
  const seq = normalizeDna(sequence);
  if (seq.length < 25) throw new Error("sequence must be at least 25 nt for PAM/window scanning");
  if (frame !== null && frame !== undefined && ![0, 1, 2].includes(frame)) {
    throw new Error("frame must be 0, 1, 2, or null");
  }
  if (codingStrand !== "+" && codingStrand !== "-") {
    throw new Error("codingStrand must be '+' or '-'");
  }
  const editorList = editors ? [...editors] : [...DEFAULT_KNOCKOUT_EDITORS];
  if (!editorList.length) throw new Error("editors cannot be empty");
  for (const name of editorList) {
    if (!EDITOR_PRESETS[name]) throw new Error(`Unknown editor preset: ${name}`);
  }

  const seqLen = seq.length;
  const codingSeq = codingStrand === "+" ? seq : reverseComplement(seq);
  const rawSpecs = [];

  if (frame !== null && frame !== undefined) {
    const totalCodons = Math.max(1, Math.floor((seqLen - frame) / 3));
    for (let codonIdx = 0; codonIdx < totalCodons; codonIdx += 1) {
      const cStart = frame + codonIdx * 3;
      const codon = codingSeq.slice(cStart, cStart + 3);
      if (codon.length < 3) break;
      const rules = ISTOP_CODON_RULES[codon];
      if (!rules) continue;
      const cdsFrac = roundTo((codonIdx + 1) / totalCodons, 4);
      const nmdCaution = cdsFrac > 0.9;
      for (const [offset, codingAlt, stopCodon, refAa] of rules) {
        const codingPos = cStart + offset + 1;
        const fwdPos = codingStrand === "+" ? codingPos : seqLen - codingPos + 1;
        const fwdAlt = codingStrand === "+" ? codingAlt : COMPLEMENT[codingAlt];
        rawSpecs.push({
          mechanism: "istop_nonsense",
          forward_position: fwdPos,
          ref_base: seq[fwdPos - 1],
          alt_base: fwdAlt,
          codon_change: `${codon}(${refAa})->${stopCodon}(*)`,
          codon_index_1based: codonIdx + 1,
          cds_fraction: cdsFrac,
          nmd_escape_caution: nmdCaution,
          splice_motif_status: null,
        });
      }
    }
  }

  const addDonor = (fwdG, fwdT, status) => {
    if (fwdG >= 1 && fwdG <= seqLen) {
      rawSpecs.push({
        mechanism: "splice_donor",
        forward_position: fwdG,
        ref_base: seq[fwdG - 1],
        alt_base: codingStrand === "+" ? "A" : "T",
        codon_change: "GT->AT (donor G CBE)",
        codon_index_1based: null,
        cds_fraction: roundTo(codingStrand === "+" ? fwdG / seqLen : (seqLen - fwdG + 1) / seqLen, 4),
        nmd_escape_caution: false,
        splice_motif_status: status,
      });
    }
    if (fwdT >= 1 && fwdT <= seqLen) {
      rawSpecs.push({
        mechanism: "splice_donor",
        forward_position: fwdT,
        ref_base: seq[fwdT - 1],
        alt_base: codingStrand === "+" ? "C" : "G",
        codon_change: "GT->GC (donor T ABE)",
        codon_index_1based: null,
        cds_fraction: roundTo(codingStrand === "+" ? fwdT / seqLen : (seqLen - fwdT + 1) / seqLen, 4),
        nmd_escape_caution: false,
        splice_motif_status: status,
      });
    }
  };

  const addAcceptor = (fwdA, fwdG, status) => {
    if (fwdA >= 1 && fwdA <= seqLen) {
      rawSpecs.push({
        mechanism: "splice_acceptor",
        forward_position: fwdA,
        ref_base: seq[fwdA - 1],
        alt_base: codingStrand === "+" ? "G" : "C",
        codon_change: "AG->GG (acceptor A ABE)",
        codon_index_1based: null,
        cds_fraction: roundTo(codingStrand === "+" ? fwdA / seqLen : (seqLen - fwdA + 1) / seqLen, 4),
        nmd_escape_caution: false,
        splice_motif_status: status,
      });
    }
    if (fwdG >= 1 && fwdG <= seqLen) {
      rawSpecs.push({
        mechanism: "splice_acceptor",
        forward_position: fwdG,
        ref_base: seq[fwdG - 1],
        alt_base: codingStrand === "+" ? "A" : "T",
        codon_change: "AG->AA (acceptor G CBE)",
        codon_index_1based: null,
        cds_fraction: roundTo(codingStrand === "+" ? fwdG / seqLen : (seqLen - fwdG + 1) / seqLen, 4),
        nmd_escape_caution: false,
        splice_motif_status: status,
      });
    }
  };

  const hasExplicitSplice = (spliceDonorPositions && spliceDonorPositions.length) || (spliceAcceptorPositions && spliceAcceptorPositions.length);
  if (spliceDonorPositions) {
    for (const pos of spliceDonorPositions) {
      if (codingStrand === "+") {
        if (seq.slice(pos - 1, pos + 1) !== "GT") throw new Error(`Expected '+'-strand GT splice donor at position ${pos}`);
        addDonor(pos, pos + 1, "annotated_junction");
      } else if (pos - 1 >= 1 && seq.slice(pos - 2, pos) === "AC") {
        addDonor(pos, pos - 1, "annotated_junction");
      } else if (pos + 1 <= seqLen && seq.slice(pos - 1, pos + 1) === "AC") {
        addDonor(pos + 1, pos, "annotated_junction");
      } else {
        throw new Error(`Expected '-'-strand GT (forward AC) splice donor at position ${pos}`);
      }
    }
  }
  if (spliceAcceptorPositions) {
    for (const pos of spliceAcceptorPositions) {
      if (codingStrand === "+") {
        if (seq.slice(pos - 1, pos + 1) !== "AG") throw new Error(`Expected '+'-strand AG splice acceptor at position ${pos}`);
        addAcceptor(pos, pos + 1, "annotated_junction");
      } else if (pos - 1 >= 1 && seq.slice(pos - 2, pos) === "CT") {
        addAcceptor(pos, pos - 1, "annotated_junction");
      } else if (pos + 1 <= seqLen && seq.slice(pos - 1, pos + 1) === "CT") {
        addAcceptor(pos + 1, pos, "annotated_junction");
      } else {
        throw new Error(`Expected '-'-strand AG (forward CT) splice acceptor at position ${pos}`);
      }
    }
  }
  if (includeSpliceMotifs && !hasExplicitSplice) {
    for (let i = 2; i < seqLen - 3; i += 1) {
      if (codingSeq.slice(i, i + 2) === "GT" && codingSeq[i - 1] === "G" && (codingSeq[i + 2] === "A" || codingSeq[i + 2] === "G")) {
        const gPos = i + 1;
        const tPos = i + 2;
        if (codingStrand === "+") addDonor(gPos, tPos, "putative_consensus_motif");
        else addDonor(seqLen - gPos + 1, seqLen - tPos + 1, "putative_consensus_motif");
      }
      if (codingSeq.slice(i, i + 2) === "AG" && (codingSeq[i - 1] === "C" || codingSeq[i - 1] === "T") && codingSeq[i + 2] === "G") {
        const aPos = i + 1;
        const gPos = i + 2;
        if (codingStrand === "+") addAcceptor(aPos, gPos, "putative_consensus_motif");
        else addAcceptor(seqLen - aPos + 1, seqLen - gPos + 1, "putative_consensus_motif");
      }
    }
  }

  const seen = new Set();
  const targets = [];
  for (const spec of rawSpecs) {
    const key = `${spec.mechanism}|${spec.forward_position}|${spec.alt_base}`;
    if (seen.has(key)) continue;
    seen.add(key);
    const siteRep = analyzeSite({
      sequence: seq,
      position: spec.forward_position,
      alt: spec.alt_base,
      editors: editorList,
      frame: spec.mechanism === "istop_nonsense" ? frame : null,
      codingStrand,
    });
    const totalC = siteRep.summary.total_candidates;
    if (totalC === 0) continue;
    const best = siteRep.candidates[0];
    targets.push({
      mechanism: spec.mechanism,
      chemistry: siteRep.chemistry,
      forward_position: spec.forward_position,
      ref_base: spec.ref_base,
      alt_base: spec.alt_base,
      codon_change: spec.codon_change,
      codon_index_1based: spec.codon_index_1based,
      cds_fraction: spec.cds_fraction,
      nmd_escape_caution: spec.nmd_escape_caution,
      splice_motif_status: spec.splice_motif_status,
      total_candidates: totalC,
      zero_bystander_candidates: siteRep.summary.zero_bystander_candidates,
      best_editor: best.editor,
      best_cas_scaffold: best.cas_scaffold,
      best_strand: best.strand,
      best_protospacer: best.protospacer,
      best_pam: best.pam,
      best_pam_pattern: best.pam_pattern,
      best_window_position: best.target_window_position,
      best_bystander_count: best.bystander_count,
      best_protospacer_forward_span: best.protospacer_forward_span,
      best_pam_forward_span: best.pam_forward_span,
    });
  }

  const mechRank = { istop_nonsense: 0, splice_donor: 1, splice_acceptor: 2 };
  targets.sort((a, b) => {
    const za = a.zero_bystander_candidates > 0 ? 0 : 1;
    const zb = b.zero_bystander_candidates > 0 ? 0 : 1;
    if (za !== zb) return za - zb;
    const na = a.nmd_escape_caution ? 1 : 0;
    const nb = b.nmd_escape_caution ? 1 : 0;
    if (na !== nb) return na - nb;
    if (mechRank[a.mechanism] !== mechRank[b.mechanism]) return mechRank[a.mechanism] - mechRank[b.mechanism];
    if (a.cds_fraction !== b.cds_fraction) return a.cds_fraction - b.cds_fraction;
    if (a.forward_position !== b.forward_position) return a.forward_position - b.forward_position;
    return a.alt_base < b.alt_base ? -1 : a.alt_base > b.alt_base ? 1 : 0;
  });

  return {
    schema_id: "baseevidence-knockout-scan/1",
    in_silico_only: true,
    sequence_length: seqLen,
    frame,
    coding_strand: codingStrand,
    editors_checked: editorList,
    targets,
    summary: {
      total_targetable_sites: targets.length,
      istop_sites: targets.filter((t) => t.mechanism === "istop_nonsense").length,
      splice_donor_sites: targets.filter((t) => t.mechanism === "splice_donor").length,
      splice_acceptor_sites: targets.filter((t) => t.mechanism === "splice_acceptor").length,
      zero_bystander_sites: targets.filter((t) => t.zero_bystander_candidates > 0).length,
    },
  };
}

export const TWINPE_PAYLOAD_PRESETS = {
  bxb1_attb_38bp: {
    label: "Bxb1 attB minimal landing pad (38 bp)",
    sequence: "GGCTTGTCGACGACGGCGGTCTCCGTCGTCAGGATCAT",
    reference: "Anzalone et al., Nat Biotechnol 2022 (PMC9117393)",
  },
  bxb1_attp_48bp: {
    label: "Bxb1 attP minimal landing pad (48 bp)",
    sequence: "GTGGTTTGTCTGGTCAACCACCGCGGTCTCAGTGGTGTACGGTACAAA",
    reference: "Anzalone et al., Nat Biotechnol 2022 (PMC9117393)",
  },
};

function buildTwinPeSide({
  editorName, casScaffold, strand, protospacer, pam, pamPattern,
  protoFwdSpan, pamFwdSpan, nickFwdPos, pbsSequence, rttSequence, epegMotif,
  pbsThermoCache = null, linkerCache = null,
}) {
  let pbsGc; let pbsThermo;
  if (pbsThermoCache !== null && pbsThermoCache.has(pbsSequence)) {
    [pbsGc, pbsThermo] = pbsThermoCache.get(pbsSequence);
  } else {
    pbsGc = gcFraction(pbsSequence);
    pbsThermo = calculateDuplexTmC({ sequence: pbsSequence, polymer: "rna_dna" });
    if (pbsThermoCache !== null) pbsThermoCache.set(pbsSequence, [pbsGc, pbsThermo]);
  }
  const pbsTm = pbsThermo.tm_c;
  const rttStartsWithC = rttSequence.length > 0 && rttSequence[0] === "C";
  const ext3p = rttSequence + pbsSequence;
  const warnings = [];
  if (rttStartsWithC) warnings.push(`pegRNA(${strand}) RTT starts with 5'-C (scaffold G81 pairing risk).`);
  if (pbsGc < 0.35 || pbsGc > 0.65) warnings.push(`pegRNA(${strand}) PBS GC (${pbsGc.toFixed(2)}) outside 0.35-0.65.`);
  if (protospacer.includes("TTTT") || ext3p.includes("TTTT")) {
    warnings.push(`pegRNA(${strand}) contains TTTT Pol III terminator motif.`);
  }
  if (pbsTm !== null && (pbsTm < 32 || pbsTm > 58)) {
    warnings.push(`pegRNA(${strand}) PBS RNA:DNA Tm (${pbsTm.toFixed(2)} C) lies outside 32-58 C (preferred 35-42 C).`);
  }
  const side = {
    editor: editorName,
    cas_scaffold: casScaffold,
    strand,
    protospacer,
    pam,
    pam_pattern: pamPattern,
    protospacer_forward_span: protoFwdSpan,
    pam_forward_span: pamFwdSpan,
    nick_forward_position: nickFwdPos,
    pbs_length: pbsSequence.length,
    pbs_sequence: pbsSequence,
    pbs_gc_fraction: pbsGc,
    pbs_tm_c: pbsTm,
    pbs_delta_g37_kcal: pbsThermo.delta_g37_kcal,
    pbs_na_eq_mm: pbsThermo.na_eq_mm,
    pbs_thermo_inputs: pbsThermo.inputs,
    rtt_length: rttSequence.length,
    rtt_sequence: rttSequence,
    extension_3p_sequence: ext3p,
    rtt_starts_with_c: rttStartsWithC,
  };
  if (epegMotif !== null && epegMotif !== undefined) {
    const motifSeq = EPEG_MOTIFS[epegMotif];
    const cacheKey = `${pbsSequence}|${protospacer}|${motifSeq}`;
    let linker; let pbsMm; let spMm;
    if (linkerCache !== null && linkerCache.has(cacheKey)) {
      [linker, pbsMm, spMm] = linkerCache.get(cacheKey);
    } else {
      [linker, pbsMm, spMm] = selectEpegLinker(pbsSequence, protospacer, motifSeq);
      if (linkerCache !== null) linkerCache.set(cacheKey, [linker, pbsMm, spMm]);
    }
    const fullExt = ext3p + linker + motifSeq;
    side.epeg_motif = epegMotif;
    side.epeg_linker = linker;
    side.epeg_linker_pbs_max_match = pbsMm;
    side.epeg_linker_spacer_max_match = spMm;
    side.epeg_extension_length = fullExt.length;
    side.epeg_synthesis_caution = fullExt.length > 75;
    if (fullExt.length > 75) {
      warnings.push(`pegRNA(${strand}) 3' epegRNA extension (${fullExt.length} nt) exceeds 75 nt synthesis caution threshold.`);
    }
  }
  return [side, warnings];
}

export function analyzeTwinPe({
  sequence,
  editStart,
  editEnd,
  payload = "",
  payloadPreset = null,
  editors = ["spcas9_ngg", "spg_ngn"],
  pbsLength = 13,
  overlapLength = 20,
  minNickDistance = 25,
  maxNickDistance = 200,
  epegMotif = "tevopreQ1",
  maxCandidates = 30,
}) {
  const seq = normalizeDna(sequence);
  const seqLen = seq.length;
  if (!Number.isInteger(editStart) || !Number.isInteger(editEnd) || editStart < 1 || editEnd < editStart || editEnd > seqLen) {
    throw new Error(`Require 1 <= editStart (${editStart}) <= editEnd (${editEnd}) <= sequence length (${seqLen})`);
  }
  if (!Number.isInteger(pbsLength) || pbsLength < 8 || pbsLength > 20) {
    throw new Error("pbs_length must be an integer between 8 and 20");
  }
  if (!Number.isInteger(overlapLength) || overlapLength < 12 || overlapLength > 45) {
    throw new Error("overlap_length must be an integer between 12 and 45");
  }
  if (epegMotif !== null && epegMotif !== undefined && !EPEG_MOTIFS[epegMotif]) {
    throw new Error(`Unknown epeg_motif '${epegMotif}'. Expected one of: mpknot, tevopreQ1`);
  }

  let payloadClean;
  if (payloadPreset !== null && payloadPreset !== undefined && payloadPreset !== "") {
    if (!TWINPE_PAYLOAD_PRESETS[payloadPreset]) throw new Error(`Unknown payloadPreset: ${payloadPreset}`);
    payloadClean = TWINPE_PAYLOAD_PRESETS[payloadPreset].sequence;
  } else {
    payloadClean = String(payload || "").replace(/\s+/g, "").toUpperCase();
    for (const ch of payloadClean) if (!COMPLEMENT[ch]) throw new Error("payload must contain only A/C/G/T");
  }

  const editorList = [...editors];
  if (!editorList.length) throw new Error("editors cannot be empty");
  for (const name of editorList) {
    if (!EDITOR_PRESETS[name]) throw new Error(`Unknown editor preset: ${name}`);
  }

  const rcSeq = reverseComplement(seq);
  const deletedLen = editEnd - editStart + 1;
  const insertedLen = payloadClean.length;
  const operation =
    insertedLen === 0 ? "deletion" :
    payloadPreset ? `recombinase_landing_pad_${payloadPreset}` : "replacement_or_insertion";
  const predictedEditedSequence = seq.slice(0, editStart - 1) + payloadClean + seq.slice(editEnd);

  const pegASites = [];
  for (const name of editorList) {
    const preset = EDITOR_PRESETS[name];
    const pLen = preset.protospacer_length;
    const pamLen = preset.pam.length;
    for (let pStart = 0; pStart <= seqLen - pLen - pamLen; pStart += 1) {
      const pEnd = pStart + pLen;
      const nickRight = pEnd - 3;
      if (nickRight > editStart - 1) continue;
      if (nickRight - pbsLength < 0) continue;
      if (editEnd - nickRight > maxNickDistance) continue;
      const pamSeq = seq.slice(pEnd, pEnd + pamLen);
      if (!matchesIupac(pamSeq, preset.pam)) continue;
      pegASites.push({
        editor: preset.name,
        cas_scaffold: preset.cas_scaffold,
        pam_pattern: preset.pam,
        protospacer: seq.slice(pStart, pEnd),
        pam: pamSeq,
        proto_fwd_span: [pStart + 1, pEnd],
        pam_fwd_span: [pEnd + 1, pEnd + pamLen],
        nick_right: nickRight,
        pbs: reverseComplement(seq.slice(nickRight - pbsLength, nickRight)),
      });
    }
  }

  const pegBSites = [];
  for (const name of editorList) {
    const preset = EDITOR_PRESETS[name];
    const pLen = preset.protospacer_length;
    const pamLen = preset.pam.length;
    for (let qStart = 0; qStart <= seqLen - pLen - pamLen; qStart += 1) {
      const qEnd = qStart + pLen;
      const qNickRight = qEnd - 3;
      const nickB0 = seqLen - qNickRight;
      if (nickB0 < editEnd) continue;
      if (qNickRight - pbsLength < 0) continue;
      if (nickB0 - (editStart - 1) > maxNickDistance) continue;
      const pamSeq = rcSeq.slice(qEnd, qEnd + pamLen);
      if (!matchesIupac(pamSeq, preset.pam)) continue;
      pegBSites.push({
        editor: preset.name,
        cas_scaffold: preset.cas_scaffold,
        pam_pattern: preset.pam,
        protospacer: rcSeq.slice(qStart, qEnd),
        pam: pamSeq,
        proto_fwd_span: [seqLen - qEnd + 1, seqLen - qStart],
        pam_fwd_span: [seqLen - (qEnd + pamLen) + 1, seqLen - qEnd],
        nick_b_0based: nickB0,
        pbs: reverseComplement(rcSeq.slice(qNickRight - pbsLength, qNickRight)),
      });
    }
  }

  const pbsThermoCache = new Map();
  const linkerCache = new Map();
  const overlapThermoCache = new Map();
  let candidates = [];
  for (const a of pegASites) {
    for (const b of pegBSites) {
      const interNick = b.nick_b_0based - a.nick_right;
      if (interNick < minNickDistance || interNick > maxNickDistance) continue;
      const leftBridge = seq.slice(a.nick_right, editStart - 1);
      const rightBridge = seq.slice(editEnd, b.nick_b_0based);
      const editedSpan = leftBridge + payloadClean + rightBridge;
      const spanLen = editedSpan.length;
      if (spanLen === 0) continue;

      const pairWarnings = [];
      let actualOv; let flapAFwd; let flapBFwd; let overlapSeq;
      if (spanLen < overlapLength) {
        actualOv = spanLen;
        flapAFwd = editedSpan;
        flapBFwd = editedSpan;
        overlapSeq = editedSpan;
        if (actualOv < 15) {
          pairWarnings.push(`Flap overlap (${actualOv} nt) is shorter than 15 nt; widen inter-nick span for stable 3'-flap annealing.`);
        }
      } else {
        actualOv = overlapLength;
        const ovStart = Math.floor((spanLen - overlapLength) / 2);
        const ovEnd = ovStart + overlapLength;
        flapAFwd = editedSpan.slice(0, ovEnd);
        flapBFwd = editedSpan.slice(ovStart);
        overlapSeq = editedSpan.slice(ovStart, ovEnd);
      }

      const rttA = reverseComplement(flapAFwd);
      const rttB = flapBFwd;
      let ovGc; let overlapThermo;
      if (overlapThermoCache.has(overlapSeq)) {
        [ovGc, overlapThermo] = overlapThermoCache.get(overlapSeq);
      } else {
        ovGc = gcFraction(overlapSeq);
        overlapThermo = calculateDuplexTmC({ sequence: overlapSeq, polymer: "dna_dna" });
        overlapThermoCache.set(overlapSeq, [ovGc, overlapThermo]);
      }
      const overlapTm = overlapThermo.tm_c;
      if (ovGc < 0.35 || ovGc > 0.7) {
        pairWarnings.push(`Flap overlap GC (${ovGc.toFixed(2)}) lies outside typical 0.35-0.70 annealing range.`);
      }
      if (overlapTm !== null && (overlapTm < 50 || overlapTm > 85)) {
        pairWarnings.push(`Flap overlap DNA:DNA Tm (${overlapTm.toFixed(2)} C) lies outside 50-85 C.`);
      }

      const [sideA, warnA] = buildTwinPeSide({
        editorName: a.editor,
        casScaffold: a.cas_scaffold,
        strand: "+",
        protospacer: a.protospacer,
        pam: a.pam,
        pamPattern: a.pam_pattern,
        protoFwdSpan: a.proto_fwd_span,
        pamFwdSpan: a.pam_fwd_span,
        nickFwdPos: a.nick_right,
        pbsSequence: a.pbs,
        rttSequence: rttA,
        epegMotif,
        pbsThermoCache,
        linkerCache,
      });
      const [sideB, warnB] = buildTwinPeSide({
        editorName: b.editor,
        casScaffold: b.cas_scaffold,
        strand: "-",
        protospacer: b.protospacer,
        pam: b.pam,
        pamPattern: b.pam_pattern,
        protoFwdSpan: b.proto_fwd_span,
        pamFwdSpan: b.pam_fwd_span,
        nickFwdPos: b.nick_b_0based + 1,
        pbsSequence: b.pbs,
        rttSequence: rttB,
        epegMotif,
        pbsThermoCache,
        linkerCache,
      });
      candidates.push({
        inter_nick_distance: interNick,
        edited_span_length: spanLen,
        overlap_length: actualOv,
        overlap_sequence: overlapSeq,
        overlap_gc_fraction: ovGc,
        overlap_tm_c: overlapTm,
        overlap_thermo_inputs: overlapThermo.inputs,
        peg_a: sideA,
        peg_b: sideB,
        warnings: [...pairWarnings, ...warnA, ...warnB],
      });
    }
  }

  candidates.sort((a, b) => {
    if (a.warnings.length !== b.warnings.length) return a.warnings.length - b.warnings.length;
    const da = Math.abs(a.inter_nick_distance - 70);
    const db = Math.abs(b.inter_nick_distance - 70);
    if (da !== db) return da - db;
    const ga = roundTo(Math.abs(a.overlap_gc_fraction - 0.5), 4);
    const gb = roundTo(Math.abs(b.overlap_gc_fraction - 0.5), 4);
    if (ga !== gb) return ga - gb;
    if (a.peg_a.editor !== b.peg_a.editor) return a.peg_a.editor < b.peg_a.editor ? -1 : 1;
    if (a.peg_b.editor !== b.peg_b.editor) return a.peg_b.editor < b.peg_b.editor ? -1 : 1;
    if (a.peg_a.nick_forward_position !== b.peg_a.nick_forward_position) {
      return a.peg_a.nick_forward_position - b.peg_a.nick_forward_position;
    }
    return a.peg_b.nick_forward_position - b.peg_b.nick_forward_position;
  });

  const totalFound = candidates.length;
  const warningFreeTotal = candidates.filter((c) => !c.warnings.length).length;
  candidates = candidates.slice(0, maxCandidates);

  return {
    schema_id: "baseevidence-twinpe-analysis/1",
    in_silico_only: true,
    operation,
    sequence_length: seqLen,
    edit_span_1based: [editStart, editEnd],
    deleted_length: deletedLen,
    inserted_length: insertedLen,
    net_length_change: insertedLen - deletedLen,
    payload_preset: payloadPreset || null,
    payload_sequence: payloadClean,
    predicted_edited_sequence: predictedEditedSequence,
    epeg_motif: epegMotif ?? null,
    editors_checked: editorList,
    candidates,
    summary: {
      total_pairs_found: totalFound,
      returned_pairs: candidates.length,
      warning_free_pairs: warningFreeTotal,
      peg_a_nick_sites: pegASites.length,
      peg_b_nick_sites: pegBSites.length,
    },
  };
}

/* ---------------------------------------------------------------------------
 * Bench-ready oligo, synthetic-RNA, and amplicon-primer design.
 * Ported line-for-line from src/baseevidence/oligo_design.py; verified for exact
 * parity (reports, ligation, CSV bytes) via tests/test_web_parity.py.
 * ------------------------------------------------------------------------- */

export const OLIGO_SCHEMA_ID = "baseevidence-oligo-design/1";
export const OLIGO_PROFILE_SCHEMA_ID = "baseevidence-oligo-vector-profiles/2";
export const GUIDE_TYPES = ["sgRNA", "pegRNA", "epegRNA", "twinPE"];
export const OLIGO_ROLES = [
  "spacer_top", "spacer_bottom", "scaffold_top", "scaffold_bottom",
  "extension_top", "extension_bottom", "nick_spacer_top", "nick_spacer_bottom",
  "nick_scaffold_top", "nick_scaffold_bottom", "synthetic_rna",
  "primer_forward", "primer_reverse",
];
export const OLIGO_ENZYMES = ["BsaI", "BbsI", "BsmBI"];
export const OLIGO_CSV_COLUMNS = [
  "Name", "Sequence_5to3", "Scale", "Purification", "Role", "Length_nt", "Tm_C", "GC_pct", "Notes",
];
export const PRIMER_MIN_NT = 18;
export const PRIMER_MAX_NT = 25;
export const PRIMER_GC_MIN = 35.0;
export const PRIMER_GC_MAX = 65.0;
export const PRIMER_MAX_HOMOPOLYMER = 5;
export const PRIMER_TARGET_TM_C = 60.0;
export const PRIMER_STANDARD_MIN_BP = 180;
export const PRIMER_STANDARD_MAX_BP = 280;
export const PRIMER_MIN_CLEARANCE_BP = 40;

function requireTrue(condition, message) {
  if (!condition) throw new Error(message);
}

function isDna(sequence, allowEmpty = false) {
  if (typeof sequence !== "string") return false;
  if (!allowEmpty && sequence === "") return false;
  for (const base of sequence) if (!"ACGT".includes(base)) return false;
  return true;
}

function longestHomopolymer(sequence) {
  let longest = 1;
  let current = 1;
  for (let i = 1; i < sequence.length; i += 1) {
    if (sequence[i] === sequence[i - 1]) {
      current += 1;
      if (current > longest) longest = current;
    } else {
      current = 1;
    }
  }
  return longest;
}

function alignmentRecord(seqA, seqB, offset, aLo, aHi, bLo, bHi) {
  const bRc = reverseComplement(seqB);
  const aSegment = seqA.slice(aLo, aHi);
  const bSegment = bRc.slice(bLo, bHi);
  let runLen = 0;
  let runStart = 0;
  let currentLen = 0;
  let currentStart = 0;
  let totalPairs = 0;
  for (let index = 0; index < aSegment.length; index += 1) {
    if (aSegment[index] === bSegment[index]) {
      totalPairs += 1;
      if (currentLen === 0) currentStart = index;
      currentLen += 1;
      if (currentLen > runLen) {
        runLen = currentLen;
        runStart = currentStart;
      }
    } else {
      currentLen = 0;
    }
  }
  const runEnd = runStart + runLen;
  const pairedSegmentA = aSegment.slice(runStart, runEnd);
  const pairedSegmentB = reverseComplement(bSegment.slice(runStart, runEnd));
  let threePrimeRunA = 0;
  if (aHi === seqA.length) {
    let idx = aSegment.length - 1;
    while (idx >= 0 && aSegment[idx] === bSegment[idx]) {
      threePrimeRunA += 1;
      idx -= 1;
    }
  }
  let threePrimeRunB = 0;
  if (bLo === 0) {
    let idx = 0;
    while (idx < aSegment.length && aSegment[idx] === bSegment[idx]) {
      threePrimeRunB += 1;
      idx += 1;
    }
  }
  const aThreePrimePaired = threePrimeRunA >= 1;
  const bThreePrimePaired = threePrimeRunB >= 1;
  const threePrimePairedBases = Math.max(threePrimeRunA, threePrimeRunB);
  const extendable = threePrimePairedBases >= 3;
  return {
    offset,
    a_span_1based: [aLo + 1, aHi],
    b_span_1based: [seqB.length - bHi + 1, seqB.length - bLo],
    overlap_length: aSegment.length,
    paired_bases: runLen,
    total_paired_bases: totalPairs,
    mismatches: aSegment.length - totalPairs,
    paired_segment_a: pairedSegmentA,
    paired_segment_b: pairedSegmentB,
    three_prime_paired_a: aThreePrimePaired,
    three_prime_paired_b: bThreePrimePaired,
    three_prime_paired: aThreePrimePaired || bThreePrimePaired,
    both_three_prime_paired: aThreePrimePaired && bThreePrimePaired,
    three_prime_paired_bases_a: threePrimeRunA,
    three_prime_paired_bases_b: threePrimeRunB,
    three_prime_paired_bases: threePrimePairedBases,
    extendable,
  };
}

function compareKey(a, b) {
  for (let i = 0; i < a.length; i += 1) {
    if (a[i] < b[i]) return -1;
    if (a[i] > b[i]) return 1;
  }
  return 0;
}

function bestDimerAlignment(seqA, seqB, { minPaired, requireExtendable = false }) {
  if (!Number.isInteger(minPaired) || minPaired < 1) throw new Error("min_paired must be at least 1");
  const bRc = reverseComplement(seqB);
  let best = null;
  let bestKey = null;
  const min3p = Math.max(3, minPaired);
  for (let offset = -(seqA.length - 1); offset < bRc.length; offset += 1) {
    const aLo = Math.max(0, -offset);
    const bLo = Math.max(0, offset);
    const overlap = Math.min(seqA.length - aLo, bRc.length - bLo);
    if (overlap < minPaired) continue;
    const aHi = aLo + overlap;
    const bHi = bLo + overlap;
    const record = alignmentRecord(seqA, seqB, offset, aLo, aHi, bLo, bHi);
    if (record.paired_bases < minPaired) continue;
    if (requireExtendable && (!record.extendable || record.three_prime_paired_bases < min3p)) continue;
    const key = requireExtendable
      ? [
        -record.three_prime_paired_bases,
        -record.paired_bases,
        -record.total_paired_bases,
        record.mismatches,
        -record.overlap_length,
        Math.abs(offset),
        offset,
      ]
      : [
        -record.paired_bases,
        record.extendable ? 0 : 1,
        -record.three_prime_paired_bases,
        -record.total_paired_bases,
        record.mismatches,
        -record.overlap_length,
        Math.abs(offset),
        offset,
      ];
    if (bestKey === null || compareKey(key, bestKey) < 0) {
      bestKey = key;
      best = record;
    }
  }
  return best;
}

export function bestDuplexAlignment(seqA, seqB, { minPaired = 3 } = {}) {
  const a = normalizeDna(seqA);
  const b = normalizeDna(seqB);
  const record = bestDimerAlignment(a, b, { minPaired });
  if (record === null) return null;
  return { ...record, reverse_orientation: false };
}

export function bestSelfDimer(sequence) {
  const seq = normalizeDna(sequence);
  return bestDuplexAlignment(seq, seq, { minPaired: 3 });
}

export function bestThreePrimeSelfDimer(sequence) {
  const seq = normalizeDna(sequence);
  return bestDimerAlignment(seq, seq, { minPaired: 3, requireExtendable: true });
}

export function bestThreePrimeCrossDimer(seqA, seqB) {
  const a = normalizeDna(seqA);
  const b = normalizeDna(seqB);
  return bestDimerAlignment(a, b, { minPaired: 3, requireExtendable: true });
}

export function bestHairpin(sequence) {
  const seq = normalizeDna(sequence);
  let best = null;
  for (let left = 0; left < seq.length; left += 1) {
    for (let right = left + 4; right < seq.length; right += 1) {
      let stem = 0;
      while (
        left - stem >= 0 && right + stem < seq.length &&
        seq[left - stem] === COMPLEMENT[seq[right + stem]]
      ) {
        stem += 1;
      }
      if (stem < 3) continue;
      const leftArm = seq.slice(left - stem + 1, left + 1);
      const rightArm = seq.slice(right, right + stem);
      const loopLength = right - left - 1;
      const thermo = hairpinThermo(leftArm, loopLength);
      const record = {
        left_arm_start_1based: left - stem + 2,
        left_arm_end_1based: left + 1,
        right_arm_start_1based: right + 1,
        right_arm_end_1based: right + stem,
        loop_length: loopLength,
        stem_length: stem,
        stem_sequence: leftArm,
        stem_reverse_complement: rightArm,
        delta_g37_kcal: thermo.delta_g37_kcal,
        loop_penalty_kcal: thermo.loop_penalty_kcal,
        tm_c: thermo.tm_c,
        model: thermo.model,
      };
      const key = [record.delta_g37_kcal, -record.stem_length, record.loop_length, record.left_arm_start_1based];
      if (best === null) {
        best = record;
      } else {
        const bestKey = [best.delta_g37_kcal, -best.stem_length, best.loop_length, best.left_arm_start_1based];
        if (compareKey(key, bestKey) < 0) best = record;
      }
    }
  }
  return best;
}

export function assessOligo(sequence, { partner = null } = {}) {
  const seq = normalizeDna(sequence);
  const thermo = calculateDuplexTmC({ sequence: seq });
  const warnings = [];
  if (seq.length < 18 || seq.length > 30) warnings.push("Length outside the typical 18-30 nt primer range.");
  if (thermo.gc_pct < 40 || thermo.gc_pct > 60) warnings.push("GC percentage outside the typical 40-60% range.");
  if (longestHomopolymer(seq) >= 4) warnings.push("Homopolymer run of 4 or more bases.");
  if (!"GC".includes(seq[seq.length - 1])) warnings.push("No 3' G/C clamp.");
  if (thermo.tm_c !== null && (thermo.tm_c < 55 || thermo.tm_c > 70)) warnings.push("Tm outside the typical PCR range (55-70 C).");

  const selfDimer = bestSelfDimer(seq);
  const threePrime = bestThreePrimeSelfDimer(seq);
  if (threePrime !== null) warnings.push("3' self-dimer with at least 3 contiguous 3' pairs.");
  const hairpin = bestHairpin(seq);
  if (hairpin !== null) warnings.push("Hairpin with a stem of at least 3 bp.");

  let crossDimer = null;
  let threePrimeCrossDimer = null;
  if (partner !== null) {
    const partnerSeq = normalizeDna(partner);
    crossDimer = bestDuplexAlignment(seq, partnerSeq, { minPaired: 3 });
    threePrimeCrossDimer = bestThreePrimeCrossDimer(seq, partnerSeq);
    if (threePrimeCrossDimer !== null) warnings.push("Extendable cross-dimer with the partner oligo.");
  }

  return {
    sequence: seq,
    length_nt: seq.length,
    gc_pct: thermo.gc_pct,
    longest_homopolymer: longestHomopolymer(seq),
    three_prime_gc_clamp: "GC".includes(seq[seq.length - 1]),
    tm_c: thermo.tm_c,
    delta_h_kcal: thermo.delta_h_kcal,
    delta_s_cal: thermo.delta_s_cal,
    delta_g37_kcal: thermo.delta_g37_kcal,
    na_eq_mm: thermo.na_eq_mm,
    thermal_inputs: thermo.inputs,
    self_dimer: selfDimer,
    three_prime_self_dimer: threePrime,
    hairpin,
    cross_dimer: crossDimer,
    three_prime_cross_dimer: threePrimeCrossDimer,
    warnings,
    checks: {
      length_18_to_30: seq.length >= 18 && seq.length <= 30,
      gc_40_to_60: thermo.gc_pct >= 40 && thermo.gc_pct <= 60,
      homopolymer_max_3: longestHomopolymer(seq) <= 3,
      three_prime_gc_clamp: "GC".includes(seq[seq.length - 1]),
      tm_55_to_70: thermo.tm_c !== null && thermo.tm_c >= 55 && thermo.tm_c <= 70,
    },
  };
}

function validateSiteBlock(vectorName, vector, sizeBp) {
  const sites = vector.bsai_sites_1based;
  requireTrue(Array.isArray(sites) && sites.length > 0,
    `Vector ${vectorName} bsai_sites_1based must be a non-empty list`);
  requireTrue(sites.length === vector.bsai_site_count,
    `Vector ${vectorName} bsai_site_count does not match bsai_sites_1based`);
  requireTrue(vector.extra_bsai_sites === (sites.length > 2),
    `Vector ${vectorName} extra_bsai_sites is inconsistent with the site table`);
  let previous = 0;
  for (const site of sites) {
    requireTrue(site !== null && typeof site === "object", `Vector ${vectorName} has a malformed BsaI site entry`);
    const start = site.start;
    requireTrue(Number.isInteger(start) && start > previous,
      `Vector ${vectorName} BsaI sites must be strictly ascending 1-based starts`);
    requireTrue(start >= 1 && start <= sizeBp,
      `Vector ${vectorName} BsaI start ${start} is outside 1..${sizeBp}`);
    const recognition = site.recognition;
    requireTrue(recognition === "GGTCTC" || recognition === "GAGACC",
      `Vector ${vectorName} BsaI recognition must be GGTCTC or GAGACC`);
    const expectedTopCut = recognition === "GGTCTC" ? start + 6 : start - 6;
    requireTrue(site.top_cut === expectedTopCut,
      `Vector ${vectorName} BsaI top_cut must be ${expectedTopCut} for ${recognition} at ${start}`);
    requireTrue(site.bottom_cut === expectedTopCut + 4,
      `Vector ${vectorName} BsaI bottom_cut must be ${expectedTopCut + 4}`);
    previous = start;
  }
}

export function validateVectorProfiles(document) {
  requireTrue(document !== null && typeof document === "object" && !Array.isArray(document),
    "Vector profile document must be a JSON object");
  requireTrue(document.schema_id === OLIGO_PROFILE_SCHEMA_ID,
    `Vector profile schema_id must be ${OLIGO_PROFILE_SCHEMA_ID}`);
  requireTrue(document.in_silico_only === true, "Vector profiles must declare in_silico_only: true");
  requireTrue(typeof document.access_note === "string" &&
    ["login", "portal", "api", "token"].some((marker) => document.access_note.toLowerCase().includes(marker)),
    "Vector profile access_note must record the Addgene login/portal/API/token gate");

  const rules = document.enzyme_rules;
  requireTrue(rules !== null && typeof rules === "object", "Vector profiles need enzyme_rules");
  for (const enzyme of OLIGO_ENZYMES) {
    const rule = rules[enzyme];
    requireTrue(rule !== null && typeof rule === "object", `Missing enzyme rule for ${enzyme}`);
    requireTrue(["GGTCTC", "GAAGAC", "CGTCTC"].includes(rule.recognition_5to3),
      `Bad recognition sequence for ${enzyme}`);
    requireTrue(reverseComplement(rule.recognition_5to3) === rule.reverse_recognition_5to3,
      `Reverse recognition mismatch for ${enzyme}`);
    requireTrue(["1/5", "2/6"].includes(rule.cut_offset_top_bottom), `Bad cut offset for ${enzyme}`);
    requireTrue(rule.overhang_length_nt === 4, `Bad overhang length for ${enzyme}`);
    requireTrue(rule.overhang_end === "5prime", `Bad overhang end for ${enzyme}`);
    requireTrue(typeof rule.source === "string" && rule.source.startsWith("https://"),
      `Missing source URL for ${enzyme}`);
  }

  const scaffold = document.scaffold;
  requireTrue(scaffold !== null && typeof scaffold === "object", "Vector profiles need a scaffold record");
  const scaffoldSeq = scaffold.sequence_5to3;
  requireTrue(typeof scaffoldSeq === "string" && scaffoldSeq.length === 76 && isDna(scaffoldSeq),
    "Scaffold sequence must be 76 nt ACGT");
  requireTrue(scaffold.length_nt === 76, "Scaffold length_nt must be 76");
  requireTrue(scaffold.spacer_side_flank_5to3 === scaffoldSeq.slice(0, 5),
    "Scaffold flank must match scaffold positions 1-5");
  requireTrue(scaffold.scaffold_left_overhang_5to3 === "AGAG", "Scaffold left overhang must be AGAG");
  requireTrue(scaffold.scaffold_right_overhang_5to3 === "GCAC", "Scaffold right overhang must be GCAC");
  requireTrue(scaffold.scaffold_top_sequence_5to3 === scaffoldSeq.slice(5, 72),
    "Scaffold top must equal positions 6-72");
  const expectedBottom = "GCAC" + reverseComplement(scaffoldSeq.slice(9, 72));
  requireTrue(scaffold.scaffold_bottom_sequence_5to3 === expectedBottom,
    "Scaffold bottom must equal GCAC plus reverse complement of positions 10-72");

  const chains = document.overhang_chain;
  requireTrue(chains !== null && typeof chains === "object" && Array.isArray(chains.pairing),
    "Vector profiles need overhang_chain pairing");
  requireTrue(chains.pairing.some((item) => item.includes("GGTG")),
    "Overhang chain must record the verified GGTG vector-left overhang");

  const phospho = document.phosphorylation_rules;
  requireTrue(phospho !== null && typeof phospho === "object", "Vector profiles need phosphorylation_rules");
  requireTrue(JSON.stringify(phospho.phosphorylate) === JSON.stringify(["scaffold_top", "scaffold_bottom"]),
    "Only scaffold parts may be 5prime-phosphorylated");
  requireTrue(JSON.stringify(phospho.not_phosphorylated) ===
    JSON.stringify(["spacer_top", "spacer_bottom", "extension_top", "extension_bottom"]),
    "Spacer and extension parts must be unphosphorylated");

  const purification = document.purification_rules;
  requireTrue(purification !== null && typeof purification === "object", "Vector profiles need purification_rules");
  requireTrue(purification.short_parts === "desalted", "Short parts must be desalted");
  requireTrue(purification.scaffold_parts === "PAGE_5Phos", "Scaffold parts must use PAGE_5Phos");
  requireTrue(purification.synthetic_rna === "HPLC_RNaseFree", "Synthetic RNA must use HPLC_RNaseFree");

  const vectors = document.vectors;
  requireTrue(vectors !== null && typeof vectors === "object" && Object.keys(vectors).length >= 5,
    "Vector profiles need at least five vectors");
  const seenIds = new Set();
  for (const [name, vector] of Object.entries(vectors)) {
    requireTrue(vector !== null && typeof vector === "object", `Vector ${name} must be an object`);
    const addgeneId = vector.addgene_id;
    requireTrue(typeof addgeneId === "string" && /^\d+$/.test(addgeneId),
      `Vector ${name} needs a numeric Addgene ID`);
    requireTrue(!seenIds.has(addgeneId), `Duplicate Addgene ID ${addgeneId}`);
    seenIds.add(addgeneId);
    requireTrue(typeof vector.accession_alias === "string" && vector.accession_alias.includes(addgeneId),
      `Vector ${name} needs its accession alias`);
    const enzyme = vector.cloning_enzyme;
    requireTrue(typeof enzyme === "string" &&
      (OLIGO_ENZYMES.includes(enzyme) || enzyme.startsWith("none for guide")),
      `Vector ${name} has an unknown cloning enzyme`);
    if (OLIGO_ENZYMES.includes(enzyme)) {
      requireTrue(Number.isInteger(vector.size_bp) && vector.size_bp > 0, `Vector ${name} needs a positive size_bp`);
      requireTrue(isDna(vector.left_overhang_5to3 || "") && vector.left_overhang_5to3.length === 4,
        `Vector ${name} needs a 4-nt left overhang`);
      requireTrue(isDna(vector.right_overhang_5to3 || "") && vector.right_overhang_5to3.length === 4,
        `Vector ${name} needs a 4-nt right overhang`);
      requireTrue(isDna(vector.left_junction_context_top || "") && vector.left_junction_context_top.length === 12,
        `Vector ${name} needs a 12-nt left junction context`);
      requireTrue(isDna(vector.right_junction_context_top || "") && vector.right_junction_context_top.length === 12,
        `Vector ${name} needs a 12-nt right junction context`);
    }
    requireTrue(typeof vector.verified === "string" && vector.verified,
      `Vector ${name} needs a verification note`);
    if (Object.prototype.hasOwnProperty.call(vector, "verified_sequence_sha256")) {
      const digest = vector.verified_sequence_sha256;
      requireTrue(typeof digest === "string" && /^[0-9a-f]{64}$/.test(digest),
        `Vector ${name} has a malformed SHA-256`);
    }
    if (Object.prototype.hasOwnProperty.call(vector, "bsai_sites_1based")) {
      requireTrue(Number.isInteger(vector.size_bp) && vector.size_bp > 0,
        `Vector ${name} needs a positive size_bp for its BsaI site table`);
      validateSiteBlock(name, vector, vector.size_bp);
    }
    if (vector.excised_stuffer_bp !== null && vector.excised_stuffer_bp !== undefined) {
      requireTrue(Number.isInteger(vector.excised_stuffer_bp) && vector.excised_stuffer_bp >= 0 && vector.excised_stuffer_bp < vector.size_bp,
        `Vector ${name} excised_stuffer_bp must be an integer in 0..size_bp-1`);
      if (Array.isArray(vector.bsai_sites_1based) && vector.bsai_sites_1based.length === 2) {
        const expectedStuffer = vector.bsai_sites_1based[1].top_cut - vector.bsai_sites_1based[0].top_cut;
        requireTrue(vector.excised_stuffer_bp === expectedStuffer,
          `Vector ${name} excised_stuffer_bp ${vector.excised_stuffer_bp} does not match BsaI cut span ${expectedStuffer}`);
      }
    }
    if (vector.sequence_canonical_sha256 !== null && vector.sequence_canonical_sha256 !== undefined) {
      requireTrue(typeof vector.sequence_canonical_sha256 === "string" &&
        /^[0-9a-f]{64}$/.test(vector.sequence_canonical_sha256),
        `Vector ${name} has a malformed sequence_canonical_sha256`);
    }
    requireTrue(vector.depositor_to_map_rotation_bp === null ||
      vector.depositor_to_map_rotation_bp === undefined ||
      (Number.isInteger(vector.depositor_to_map_rotation_bp) && vector.depositor_to_map_rotation_bp >= 0),
      `Vector ${name} has a bad depositor_to_map_rotation_bp`);
  }

  for (const [name, vector] of Object.entries(vectors)) {
    const addgeneId = vector.addgene_id;
    if (addgeneId === "132777") {
      requireTrue(vector.extension_bottom_overhang_5to3 === "AAAA",
        "#132777 must use the AAAA extension-bottom overhang");
      requireTrue(vector.right_overhang_5to3 === "TTTT",
        "#132777 must keep the TTTT scaffold-terminal overhang");
    }
    if (addgeneId === "174038") {
      requireTrue(vector.extension_bottom_overhang_5to3 === "CGCG",
        "#174038 must use the CGCG extension-bottom overhang");
      requireTrue(vector.right_overhang_5to3 === "CGCG",
        "#174038 must use the CGCG vector-right overhang");
      requireTrue(typeof vector.aaa_reuse_rule === "string" && vector.aaa_reuse_rule.toUpperCase().includes("AAAA"),
        "#174038 keeps the AAAA-reuse rule");
    }
  }
  return document;
}

function selectVector(profiles, vectorProfile) {
  requireTrue(profiles !== null && typeof profiles === "object" && profiles.vectors && typeof profiles.vectors === "object",
    "Loaded vector profiles are required");
  if (typeof vectorProfile === "string") {
    if (Object.prototype.hasOwnProperty.call(profiles.vectors, vectorProfile)) {
      return [vectorProfile, profiles.vectors[vectorProfile]];
    }
    for (const [name, vector] of Object.entries(profiles.vectors)) {
      if (vector.addgene_id === vectorProfile) return [name, vector];
    }
    throw new Error(`Unknown vector profile '${vectorProfile}'`);
  }
  if (vectorProfile !== null && typeof vectorProfile === "object") {
    if (Object.prototype.hasOwnProperty.call(vectorProfile, "vectors")) {
      throw new Error("Pass a vector key or a single vector object, not the whole profile document");
    }
    const addgeneId = vectorProfile.addgene_id;
    for (const [name, vector] of Object.entries(profiles.vectors)) {
      if (vector === vectorProfile) return [name, vector];
      if (vector.addgene_id === addgeneId) return [name, vectorProfile];
    }
  }
  throw new Error("vectorProfile must be a profile key, Addgene ID, or loaded profile object");
}

function enzymeRule(profiles, enzyme) {
  const rule = (profiles.enzyme_rules || {})[enzyme];
  requireTrue(rule !== null && rule !== undefined && typeof rule === "object", `No enzyme rule for ${enzyme}`);
  return { recognition: rule.recognition_5to3, reverse: reverseComplement(rule.recognition_5to3), cut: rule.cut_offset_top_bottom };
}

function oligo(role, sequence, {
  notes = "", fivePrimePhosphate = false, scale = null, purification = null,
  orientation = "top", tmC = null, gcPct = null, tmPolymer = "dna_dna",
} = {}) {
  requireTrue(OLIGO_ROLES.includes(role), `Unknown oligo role ${role}`);
  requireTrue(isDna(sequence), `Oligo ${role} contains non-ACGT characters`);
  if (tmC === null || gcPct === null) {
    const thermo = calculateDuplexTmC({ sequence, polymer: tmPolymer });
    tmC = thermo.tm_c;
    gcPct = thermo.gc_pct;
  }
  if (scale === null) scale = sequence.length > 60 ? "100nmol" : "25nmol";
  if (purification === null) purification = fivePrimePhosphate ? "PAGE_5Phos" : "desalted";
  return {
    name: role,
    sequence_5to3: sequence,
    scale,
    purification,
    role,
    length_nt: sequence.length,
    tm_c: tmC,
    gc_pct: gcPct,
    orientation,
    five_prime_phosphate: fivePrimePhosphate,
    notes,
  };
}

function syntheticOligo(sequenceDna, { notes }) {
  const dna = sequenceDna.toUpperCase();
  const rna = dna.replaceAll("T", "U");
  const thermo = calculateDuplexTmC({ sequence: dna, polymer: "dna_dna" });
  const record = oligo("synthetic_rna", dna, {
    notes, scale: "synthetic_rna", purification: "HPLC_RNaseFree", orientation: "transcribed",
    tmC: thermo.tm_c, gcPct: thermo.gc_pct,
  });
  record.sequence_5to3 = rna;
  record.sequence_rna_5to3 = rna;
  record.sequence_dna_5to3 = dna;
  return record;
}

function prefixOligo(record, prefix) {
  const clone = { ...record };
  clone.name = `${prefix}_${record.name}`;
  if (prefix === "PE3_nick1" || prefix.startsWith("PE3_nick")) {
    if (clone.role === "spacer_top") clone.role = "nick_spacer_top";
    else if (clone.role === "spacer_bottom") clone.role = "nick_spacer_bottom";
    else if (clone.role === "scaffold_top") clone.role = "nick_scaffold_top";
    else if (clone.role === "scaffold_bottom") clone.role = "nick_scaffold_bottom";
  }
  return clone;
}

function csvNumber(value) {
  if (typeof value === "number" && Number.isInteger(value)) return `${value}.0`;
  return value;
}

function quoteCsvField(value) {
  const text = value === null || value === undefined ? "" : String(value);
  if ([",", "\"", "\r", "\n"].some((ch) => text.includes(ch))) {
    return `"${text.replaceAll("\"", "\"\"")}"`;
  }
  return text;
}

export function formatOligoOrderCsv(design) {
  requireTrue(design !== null && typeof design === "object" && !Array.isArray(design),
    "design must be a dictionary");
  const oligos = design.oligos;
  requireTrue(Array.isArray(oligos), "design needs an oligos list");
  const route = design.order_route || {};
  const vector = route.vector || (design.vector_profile || {}).name || "unknown-vector";
  const enzyme = route.enzyme || "unknown-enzyme";
  const vendor = Object.prototype.hasOwnProperty.call(design, "vendor") ? design.vendor : "IDT";
  const routeNote = `vendor=${vendor}; vector=${vector}; enzyme=${enzyme}; route=${route.strategy || "in-silico"}`;
  let out = `${OLIGO_CSV_COLUMNS.join(",")}\r\n`;
  for (const item of oligos) {
    requireTrue(OLIGO_ROLES.includes(item.role), `Unknown oligo role ${item.role}`);
    const notes = item.notes || "";
    const combined = `${notes}; ${routeNote}`.replace(/^[; ]+|[; ]+$/g, "");
    const sequence = item.role === "synthetic_rna" ? item.sequence_rna_5to3 : item.sequence_5to3;
    const row = [
      item.name, sequence, item.scale, item.purification, item.role,
      item.length_nt, csvNumber(item.tm_c), csvNumber(item.gc_pct), combined,
    ];
    out += `${row.map(quoteCsvField).join(",")}\r\n`;
  }
  return out;
}

function applyU6G(spacer) {
  if (!spacer) return [spacer, false];
  if ("GA".includes(spacer[0])) return [spacer, false];
  return [`G${spacer}`, true];
}

function checkInternalSite(sequence, enzyme, rule, { label }) {
  for (const site of [rule.recognition, rule.reverse]) {
    if (sequence.includes(site)) {
      throw new Error(`${label} contains the selected ${enzyme} cloning site ${site}`);
    }
  }
}

function checkPol3(sequence, { label }) {
  if (sequence.includes("TTTT")) throw new Error(`${label} contains a TTTT Pol III termination motif`);
}

function validateSpacer(spacer, enzyme, rule, { label = "spacer" } = {}) {
  requireTrue(isDna(spacer), `${label} must contain only A/C/G/T`);
  requireTrue(PRIMER_MIN_NT <= spacer.length && spacer.length <= 25, `${label} length must be 18-25 nt`);
  checkPol3(spacer, { label });
  checkInternalSite(spacer, enzyme, rule, { label });
}

function validateExtension(extension, enzyme, rule) {
  requireTrue(isDna(extension), "extension must contain only A/C/G/T");
  requireTrue(extension.length >= 10, "extension must be at least 10 nt");
  checkPol3(extension, { label: "extension" });
  checkInternalSite(extension, enzyme, rule, { label: "extension" });
}

function orientSpacer(candidate) {
  const strand = candidate.strand;
  requireTrue(strand === "+" || strand === "-", "Candidate strand must be '+' or '-'");
  const spacer = candidate.protospacer;
  requireTrue(typeof spacer === "string" && spacer, "Candidate has no protospacer");
  const [oriented, prepended] = applyU6G(spacer);
  return [oriented, strand, prepended];
}

function junction(leftPart, rightPart, leftOverhang, rightOverhang, {
  phosphateCarrier, phosphateIs5primeOnCarrier, note = "",
}) {
  requireTrue(isDna(leftOverhang) && [4, 5].includes(leftOverhang.length), `Bad left overhang at ${leftPart}`);
  requireTrue(isDna(rightOverhang) && [4, 5].includes(rightOverhang.length), `Bad right overhang at ${rightPart}`);
  const paired = reverseComplement(leftOverhang) === rightOverhang;
  requireTrue(paired, `Junction ${leftPart}/${rightPart} does not pair: ${leftOverhang} vs ${rightOverhang}`);
  return {
    left_part: leftPart,
    right_part: rightPart,
    expected_overhang: leftOverhang,
    actual_overhang: rightOverhang,
    paired: true,
    phosphate_carrier: phosphateCarrier,
    phosphate_carrier_5prime_phosphate: phosphateIs5primeOnCarrier,
    note,
  };
}

function scanEnzymeSites(sequence, recognition) {
  requireTrue(isDna(sequence), "sequence must contain only A/C/G/T");
  requireTrue(typeof recognition === "string" && recognition.length >= 4 && recognition.length <= 8 && isDna(recognition),
    "recognition must be a short ACGT motif");
  const starts = new Set();
  for (const pattern of new Set([recognition, reverseComplement(recognition)])) {
    let offset = sequence.indexOf(pattern);
    while (offset !== -1) {
      starts.add(offset + 1);
      offset = sequence.indexOf(pattern, offset + 1);
    }
  }
  return [...starts].sort((a, b) => a - b);
}

function buildLigation({ parts, junctions, vector, rightOverhang, rule = null }) {
  const top = parts.map((part) => part.top).join("");
  const bottom = [...parts].reverse().map((part) => part.bottom).join("");
  requireTrue(isDna(top) && isDna(bottom), "Assembled insert is not ACGT");
  requireTrue(junctions.every((j) => j.paired), "A ligation junction is unpaired");
  const rcBottom = reverseComplement(bottom);
  const leftOverhang = junctions[0].expected_overhang;
  const leftActual = junctions[0].actual_overhang;
  const right = rightOverhang;
  requireTrue(rcBottom.endsWith(right),
    "Bottom terminal overhang does not encode the vector-right overhang");
  requireTrue(top.startsWith(leftActual) || parts[0].name !== "spacer",
    "Top does not start with its left overhang");
  requireTrue(top.length === rcBottom.length,
    "Assembled insert top and bottom strands have mismatched lengths");
  requireTrue(top.slice(leftActual.length) === rcBottom.slice(0, -right.length),
    "Assembled insert interior strands are not Watson-Crick complementary");
  if (rule !== null) {
    const leftCtx = vector.left_junction_context_top || "";
    const rightCtx = vector.right_junction_context_top || "";
    const assembledContext = leftCtx + top + right + rightCtx;
    const junctionSites = scanEnzymeSites(assembledContext, rule.recognition);
    requireTrue(junctionSites.length === 0,
      `Assembled insert/vector junction creates an unintended ${vector.cloning_enzyme || "cloning"} site at offset(s) [${junctionSites.join(", ")}]`);
  }
  const insertLength = top.length;
  const vectorSize = vector.size_bp;
  requireTrue(Number.isInteger(vectorSize) && vectorSize > 0, "Selected vector has no size_bp");
  let excisedStuffer = vector.excised_stuffer_bp;
  if (excisedStuffer === null || excisedStuffer === undefined) {
    if (Array.isArray(vector.bsai_sites_1based) && vector.bsai_sites_1based.length === 2) {
      excisedStuffer = vector.bsai_sites_1based[1].top_cut - vector.bsai_sites_1based[0].top_cut;
    } else {
      excisedStuffer = null;
    }
  }
  let circularSize;
  let includesUnexcised;
  if (Number.isInteger(excisedStuffer) && excisedStuffer >= 0 && excisedStuffer < vectorSize) {
    circularSize = vectorSize - excisedStuffer + insertLength;
    includesUnexcised = false;
  } else {
    excisedStuffer = null;
    circularSize = vectorSize + insertLength;
    includesUnexcised = true;
  }
  return {
    assembled_insert_top_5to3: top,
    assembled_insert_bottom_5to3: bottom,
    reverse_complement_check_5to3: rcBottom,
    vector_left_overhang: leftOverhang,
    vector_right_overhang: right,
    junctions,
    junction_count: junctions.length,
    insert_length_bp: insertLength,
    vector_size_bp: vectorSize,
    excised_stuffer_bp: excisedStuffer,
    circular_size_bp: circularSize,
    circular_size_includes_unexcised_stuffer: includesUnexcised,
    junction_enzyme_sites_clean: true,
    reconstruction_round_trip: true,
  };
}

function buildThreePartInsert({ spacer, extension, vector, scaffold, prefix }) {
  const right = vector.extension_bottom_overhang_5to3;
  const parts = [
    { name: "spacer", top: `CACC${spacer}GTTTT`, bottom: `CTCTAAAAC${reverseComplement(spacer)}` },
    { name: "scaffold", top: scaffold.scaffold_top_sequence_5to3, bottom: scaffold.scaffold_bottom_sequence_5to3 },
    { name: "extension", top: `GTGC${extension}`, bottom: right + reverseComplement(extension) },
  ];
  const junctions = [
    junction("vector_left", "spacer_top", vector.left_overhang_5to3, "CACC",
      { phosphateCarrier: "vector_left", phosphateIs5primeOnCarrier: true, note: "Vector left 5-prime overhang supplied by the digested vector." }),
    junction("spacer_bottom", "scaffold_top", "CTCT", scaffold.scaffold_left_overhang_5to3,
      { phosphateCarrier: "spacer_bottom", phosphateIs5primeOnCarrier: false, note: "Order spacer_bottom with a 5-prime phosphate or seal after assembly." }),
    junction("spacer_top", "spacer_bottom", "GTTTT", "AAAAC",
      { phosphateCarrier: "spacer_top", phosphateIs5primeOnCarrier: false, note: "Spacer-flank nick; seal after annealing." }),
    junction("scaffold_bottom", "extension_top", scaffold.scaffold_right_overhang_5to3, "GTGC",
      { phosphateCarrier: "scaffold_bottom", phosphateIs5primeOnCarrier: true, note: "Scaffold bottom is the 5-prime phosphate carrier." }),
    junction("extension_bottom", "vector_right", right, vector.right_overhang_5to3,
      { phosphateCarrier: "extension_bottom", phosphateIs5primeOnCarrier: false, note: "Terminal vector junction; CGCG is used for #174038, AAAA for #132777." }),
  ];

  const oligoRecords = [
    oligo("spacer_top", parts[0].top, { notes: "Top spacer; anneal with spacer_bottom." }),
  ];
  oligoRecords.push(oligo("spacer_bottom", parts[0].bottom, { notes: "Bottom spacer; anneal with spacer_top." }));
  oligoRecords.push(oligo("scaffold_top", parts[1].top, {
    notes: "Scaffold top; 5-prime phosphorylated; anneal with scaffold_bottom.",
    fivePrimePhosphate: true, scale: "100nmol", purification: "PAGE_5Phos",
  }));
  oligoRecords.push(oligo("scaffold_bottom", parts[1].bottom, {
    notes: "Scaffold bottom; 5-prime phosphorylated; anneal with scaffold_top.",
    fivePrimePhosphate: true, scale: "100nmol", purification: "PAGE_5Phos",
  }));
  oligoRecords.push(oligo("extension_top", parts[2].top, { notes: "Extension top (GTGC overhang plus RTT/PBS or motif extension)." }));
  oligoRecords.push(oligo("extension_bottom", parts[2].bottom, { notes: "Extension bottom; terminal vector overhang." }));
  const oligos = oligoRecords.map((record) => (prefix ? prefixOligo(record, prefix) : record));
  return [oligos, { parts, junctions, right_overhang: vector.right_overhang_5to3 }, []];
}

function buildSpacerOnlyInsert({ spacer, vector, scaffold, enzyme, prefix }) {
  let parts; let junctions; let rightOverhang; let oligos;
  if (vector.addgene_id === "132777") {
    const top = `CACC${spacer}GTTTT`;
    const bottom = `CTCTAAAAC${reverseComplement(spacer)}`;
    const scaffoldTop = `AGAG${scaffold.sequence_5to3.slice(9, 76)}`;
    const scaffoldBottom = `AAAA${scaffold.scaffold_bottom_sequence_5to3}`;
    parts = [
      { name: "spacer", top, bottom },
      { name: "scaffold", top: scaffoldTop, bottom: scaffoldBottom },
    ];
    junctions = [
      junction("vector_left", "spacer_top", vector.left_overhang_5to3, "CACC",
        { phosphateCarrier: "vector_left", phosphateIs5primeOnCarrier: true }),
      junction("spacer_top", "spacer_bottom", "GTTTT", "AAAAC",
        { phosphateCarrier: "spacer_top", phosphateIs5primeOnCarrier: false }),
      junction("spacer_bottom", "scaffold_top", "CTCT", scaffold.scaffold_left_overhang_5to3,
        { phosphateCarrier: "spacer_bottom", phosphateIs5primeOnCarrier: false }),
      junction("scaffold_top", "scaffold_bottom", "GTGC", "GCAC",
        { phosphateCarrier: "scaffold_bottom", phosphateIs5primeOnCarrier: true }),
      junction("scaffold_bottom", "vector_right", "AAAA", vector.right_overhang_5to3,
        { phosphateCarrier: "scaffold_bottom", phosphateIs5primeOnCarrier: true }),
    ];
    rightOverhang = "TTTT";
    oligos = [
      prefix ? prefixOligo(oligo("spacer_top", top, { notes: "Top spacer; anneal with spacer_bottom." }), prefix)
        : oligo("spacer_top", top, { notes: "Top spacer; anneal with spacer_bottom." }),
      prefix ? prefixOligo(oligo("spacer_bottom", bottom, { notes: "Bottom spacer; anneal with spacer_top." }), prefix)
        : oligo("spacer_bottom", bottom, { notes: "Bottom spacer; anneal with spacer_top." }),
    ];
    for (const [role, sequence, note] of [
      ["scaffold_top", scaffoldTop, "Scaffold top; 5-prime phosphorylated; anneal with scaffold_bottom."],
      ["scaffold_bottom", scaffoldBottom, "Scaffold bottom; 5-prime phosphorylated; supplies terminal AAAA."],
    ]) {
      const record = oligo(role, sequence, {
        notes: note, fivePrimePhosphate: true, scale: "100nmol", purification: "PAGE_5Phos",
      });
      oligos.push(prefix ? prefixOligo(record, prefix) : record);
    }
  } else {
    requireTrue(["BbsI", "BsmBI"].includes(enzyme), `${enzyme} cannot carry a spacer-only sgRNA insert`);
    const top = `CACC${spacer}`;
    const bottom = `AAAC${reverseComplement(spacer)}`;
    parts = [{ name: "spacer", top, bottom }];
    const scaffoldStart = scaffold.sequence_5to3.slice(0, 4);
    junctions = [
      junction("vector_left", "spacer_top", vector.left_overhang_5to3, "CACC",
        { phosphateCarrier: "vector_left", phosphateIs5primeOnCarrier: true }),
      junction("spacer_bottom", "vector_right", "AAAC", scaffoldStart,
        { phosphateCarrier: "spacer_bottom", phosphateIs5primeOnCarrier: false }),
    ];
    rightOverhang = scaffoldStart;
    oligos = [
      prefix ? prefixOligo(oligo("spacer_top", top, { notes: "Top spacer; anneal with spacer_bottom." }), prefix)
        : oligo("spacer_top", top, { notes: "Top spacer; anneal with spacer_bottom." }),
      prefix ? prefixOligo(oligo("spacer_bottom", bottom, { notes: "Bottom spacer; anneal with spacer_top." }), prefix)
        : oligo("spacer_bottom", bottom, { notes: "Bottom spacer; anneal with spacer_top." }),
    ];
  }
  return [oligos, { parts, junctions, right_overhang: rightOverhang }];
}

function buildNickGuide({ nick, vector, scaffold, enzyme, rule, prefix }) {
  let spacer = nick.protospacer;
  [spacer] = applyU6G(spacer);
  validateSpacer(spacer, enzyme, rule, { label: "nick spacer" });
  requireTrue(vector.addgene_id !== "174038",
    "PE3 nicking sgRNAs must not be cloned into #174038 (which appends tevopreQ1); route to #132777 or a BbsI/BsmBI sgRNA vector");
  let parts; let junctions; let rightOverhang;
  if (enzyme === "BsaI") {
    const terminal = vector.extension_bottom_overhang_5to3;
    parts = [
      { name: "nick_spacer", top: `CACC${spacer}GTTTT`, bottom: `CTCTAAAAC${reverseComplement(spacer)}` },
      {
        name: "nick_scaffold",
        top: `${scaffold.scaffold_top_sequence_5to3}GTGC`,
        bottom: scaffold.scaffold_bottom_sequence_5to3.replace("GCAC", `${terminal}GCAC`),
      },
    ];
    junctions = [
      junction("vector_left", "nick_spacer_top", vector.left_overhang_5to3, "CACC",
        { phosphateCarrier: "vector_left", phosphateIs5primeOnCarrier: true }),
      junction("nick_spacer_top", "nick_spacer_bottom", "GTTTT", "AAAAC",
        { phosphateCarrier: "nick_spacer_top", phosphateIs5primeOnCarrier: false }),
      junction("nick_spacer_bottom", "nick_scaffold_top", "CTCT", "AGAG",
        { phosphateCarrier: "nick_spacer_bottom", phosphateIs5primeOnCarrier: false }),
      junction("nick_scaffold_top", "nick_scaffold_bottom", "GTGC", "GCAC",
        { phosphateCarrier: "nick_scaffold_bottom", phosphateIs5primeOnCarrier: true }),
      junction("nick_scaffold_bottom", "vector_right", terminal, vector.right_overhang_5to3,
        { phosphateCarrier: "nick_scaffold_bottom", phosphateIs5primeOnCarrier: true }),
    ];
    rightOverhang = terminal;
  } else {
    requireTrue(["BbsI", "BsmBI"].includes(enzyme), `${enzyme} cannot carry a nicking guide`);
    parts = [
      { name: "nick_spacer", top: `CACC${spacer}`, bottom: `AAAC${reverseComplement(spacer)}` },
    ];
    junctions = [
      junction("vector_left", "nick_spacer_top", vector.left_overhang_5to3, "CACC",
        { phosphateCarrier: "vector_left", phosphateIs5primeOnCarrier: true }),
      junction("nick_spacer_bottom", "vector_right", "AAAC", scaffold.sequence_5to3.slice(0, 4),
        { phosphateCarrier: "nick_spacer_bottom", phosphateIs5primeOnCarrier: false }),
    ];
    rightOverhang = scaffold.sequence_5to3.slice(0, 4);
  }
  const oligos = [];
  for (const part of parts) {
    let topRole; let bottomRole; let topNote; let bottomNote; let topPhos; let bottomPhos;
    if (part.name === "nick_spacer") {
      topRole = "nick_spacer_top"; bottomRole = "nick_spacer_bottom";
      topNote = "PE3 nick spacer top; anneal with bottom."; bottomNote = "PE3 nick spacer bottom.";
      topPhos = false; bottomPhos = false;
    } else {
      topRole = "nick_scaffold_top"; bottomRole = "nick_scaffold_bottom";
      topNote = "PE3 nicking scaffold top; 5-prime phosphorylated.";
      bottomNote = "PE3 nicking scaffold bottom; 5-prime phosphorylated; carries terminal overhang.";
      topPhos = true; bottomPhos = true;
    }
    oligos.push(prefixOligo(oligo(topRole, part.top, {
      notes: topNote, fivePrimePhosphate: topPhos,
      scale: topPhos ? "100nmol" : null, purification: topPhos ? "PAGE_5Phos" : null,
    }), prefix));
    oligos.push(prefixOligo(oligo(bottomRole, part.bottom, {
      notes: bottomNote, fivePrimePhosphate: bottomPhos,
      scale: bottomPhos ? "100nmol" : null, purification: bottomPhos ? "PAGE_5Phos" : null,
    }), prefix));
  }
  return [oligos, { parts, junctions, right_overhang: rightOverhang }, []];
}

function fullEpegExtension(side) {
  if (side.epeg_extension_3p) return side.epeg_extension_3p;
  const motif = side.epeg_motif;
  return side.extension_3p_sequence + (side.epeg_linker || "") + (motif ? EPEG_MOTIFS[motif] : "");
}

function syntheticFlags(length) {
  return {
    emitted: true,
    length_nt: length,
    synthetic_rna_gt_130nt: length > 130,
    gt_150nt: length > 150,
  };
}

function baseReport({ guideType, vectorName, vector, enzyme, rule, inputs, profiles }) {
  return {
    schema_id: OLIGO_SCHEMA_ID,
    in_silico_only: true,
    guide_type: guideType,
    guide: guideType,
    inputs,
    vector_profile: {
      name: vectorName,
      addgene_id: vector.addgene_id,
      accession_alias: vector.accession_alias,
      size_bp: vector.size_bp,
      enzyme,
      recognition_5to3: rule ? rule.recognition : null,
      left_overhang_5to3: vector.left_overhang_5to3,
      right_overhang_5to3: vector.right_overhang_5to3,
      left_junction_context_top: vector.left_junction_context_top,
      right_junction_context_top: vector.right_junction_context_top,
    },
    profile_sha256: profiles._sha256,
    strand: null,
    source_candidate: null,
    target: null,
    warnings: [],
    ligation: null,
    synthetic_rna: { emitted: false, length_nt: null, synthetic_rna_gt_130nt: false, gt_150nt: false },
    oligos: [],
    order_route: {},
    verification: {},
    notes: [],
  };
}

function validateCommon({
  sequence, guideType, enzyme, vector, targetPosition, alt, editStart, editEnd,
  candidateIndex, frame, codingStrand,
}) {
  requireTrue(GUIDE_TYPES.includes(guideType), `guide_type must be one of ${GUIDE_TYPES.join(", ")}`);
  const seq = normalizeDna(sequence);
  requireTrue(seq.length >= 20, "sequence must be at least 20 nt");
  requireTrue(Number.isInteger(candidateIndex) && candidateIndex >= 0,
    "candidate_index must be a non-negative integer");
  requireTrue(codingStrand === "+" || codingStrand === "-", "coding_strand must be '+' or '-'");
  if (frame !== null && frame !== undefined) {
    requireTrue(Number.isInteger(frame) && [0, 1, 2].includes(frame), "frame must be 0, 1, or 2");
  }
  if (["sgRNA", "pegRNA", "epegRNA"].includes(guideType)) {
    requireTrue(targetPosition !== null && targetPosition !== undefined,
      "target_position is required for guide design");
    requireTrue(Number.isInteger(targetPosition) && targetPosition >= 1 && targetPosition <= seq.length,
      "target_position must be within the sequence");
    const altClean = typeof alt === "string" ? alt.trim().toUpperCase() : "";
    requireTrue(altClean.length > 0 && altClean.length <= 20 && isDna(altClean),
      "alt must be A/C/G/T (single base for sgRNA; <=20 nt for prime)");
  }
  if (guideType === "twinPE") {
    requireTrue(editStart !== null && editStart !== undefined && editEnd !== null && editEnd !== undefined,
      "edit_start and edit_end are required for twinPE");
  }
  if (["pegRNA", "epegRNA"].includes(guideType) && enzyme !== "BsaI") {
    throw new Error("pegRNA/epegRNA require a BsaI GG-acceptor vector");
  }
  if (guideType === "twinPE" && enzyme !== "BsaI") {
    throw new Error("twinPE requires a BsaI GG-acceptor vector");
  }
  if (guideType === "sgRNA" && !OLIGO_ENZYMES.includes(enzyme)) {
    throw new Error("sgRNA requires a BsaI, BbsI, or BsmBI guide vector");
  }
  if (guideType === "epegRNA" && !Object.prototype.hasOwnProperty.call(vector, "extension_bottom_overhang_5to3")) {
    throw new Error("Selected vector has no extension-bottom overhang for epegRNA");
  }
  if (vector.addgene_id === "174038") {
    requireTrue(vector.extension_bottom_overhang_5to3 === "CGCG" && vector.right_overhang_5to3 === "CGCG",
      "#174038 must use CGCG at the extension and vector-right junction");
  }
  if (vector.addgene_id === "132777") {
    requireTrue(vector.extension_bottom_overhang_5to3 === "AAAA" && vector.right_overhang_5to3 === "TTTT",
      "#132777 must use AAAA/TTTT at the extension junction");
  }
  return seq;
}

function noCandidateReport(report, message) {
  report.warnings.push(message);
  report.order_route = {
    vector: report.vector_profile.name,
    enzyme: report.vector_profile.enzyme,
    strategy: "no selected candidate",
  };
  report.verification = { candidate_found: false, oligo_count: 0 };
  return report;
}

export function designGuideOligos({
  sequence,
  guideType,
  vectorProfile,
  profiles,
  targetPosition = null,
  alt = null,
  editStart = null,
  editEnd = null,
  payload = "",
  payloadPreset = null,
  frame = null,
  codingStrand = "+",
  editors = ["spcas9_ngg", "spg_ngn", "spcas9_aybe_v3", "spg_aybe_v3"],
  candidateIndex = 0,
  includePe3 = false,
  pbsLength = 13,
  rttOverhang = 10,
  overlapLength = 20,
  epegMotif = null,
} = {}) {
  requireTrue(profiles !== null && typeof profiles === "object", "Loaded vector profiles are required");
  validateVectorProfiles(profiles);
  const [vectorName, vector] = selectVector(profiles, vectorProfile);
  const enzyme = vector.cloning_enzyme || "";
  requireTrue(typeof enzyme === "string" && OLIGO_ENZYMES.includes(enzyme),
    `Vector '${vectorName}' is not a guide-cloning vector`);
  const rule = enzymeRule(profiles, enzyme);
  const seq = validateCommon({
    sequence, guideType, enzyme, vector, targetPosition, alt, editStart, editEnd,
    candidateIndex, frame, codingStrand,
  });
  const inputs = {
    sequence_length: seq.length,
    target_position: targetPosition,
    alt: alt === null || alt === undefined ? null : alt.trim().toUpperCase(),
    edit_start: editStart,
    edit_end: editEnd,
    payload,
    payload_preset: payloadPreset,
    frame,
    coding_strand: codingStrand,
    editors: [...editors],
    candidate_index: candidateIndex,
    include_pe3: Boolean(includePe3),
  };
  const pbs = pbsLength ?? 13;
  const rtt = rttOverhang ?? 10;
  const overlap = overlapLength ?? 20;
  const motif = epegMotif || (guideType === "twinPE" || guideType === "epegRNA" ? "tevopreQ1" : null);
  if ((guideType === "twinPE" || guideType === "epegRNA") && vector.addgene_id === "174038") {
    requireTrue(motif === null || motif === "tevopreQ1", "#174038 supplies tevopreQ1; choose mpknot with #132777");
  }
  Object.assign(inputs, {
    pbs_length: pbs,
    rtt_overhang: rtt,
    overlap_length: overlap,
    epeg_motif: motif,
  });
  const report = baseReport({
    guideType, vectorName, vector, enzyme, rule, inputs, profiles,
  });
  const scaffold = profiles.scaffold;
  const editorList = editors.filter((name) => Object.prototype.hasOwnProperty.call(EDITOR_PRESETS, name));
  if (!editorList.length) {
    report.warnings.push("No known editor presets were supplied.");
    return noCandidateReport(report, "No candidate selected.");
  }

  let analysis;
  if (guideType === "twinPE") {
    analysis = analyzeTwinPe({
      sequence: seq, editStart, editEnd, payload, payloadPreset, editors: editorList, epegMotif: motif,
      pbsLength: pbs, overlapLength: overlap,
    });
  } else if (guideType === "sgRNA") {
    analysis = analyzeSite({
      sequence: seq, position: targetPosition, alt, editors: editorList, frame, codingStrand,
    });
  } else {
    analysis = analyzePrimeSite({
      sequence: seq, position: targetPosition, alt, editors: editorList,
      epegMotif: motif, pbsLength: pbs, rttOverhang: rtt, frame, codingStrand,
    });
  }
  const candidates = analysis.candidates || [];
  if (!candidates.length) {
    return noCandidateReport(report, "No guide candidate found for the requested edit/vector route.");
  }
  if (candidateIndex >= candidates.length) {
    return noCandidateReport(report,
      `candidate_index ${candidateIndex} is out of range; ${candidates.length} candidate(s) available.`);
  }
  const candidate = candidates[candidateIndex];
  report.source_candidate = candidate;
  report.analysis_summary = analysis.summary;
  report.target = {
    edit_start: editStart,
    edit_end: editEnd,
    target_position: targetPosition,
    alt: alt === null || alt === undefined ? null : alt.trim().toUpperCase(),
    operation: analysis.operation ?? null,
  };
  report.warnings.push(...(analysis.warnings || []));

  const [pe3VectorName, pe3Vector] = vector.addgene_id === "174038"
    ? ["pU6-pegRNA-GG-acceptor", profiles.vectors["pU6-pegRNA-GG-acceptor"]]
    : [vectorName, vector];
  const pe3Enzyme = pe3Vector.cloning_enzyme || enzyme;
  const pe3Rule = enzymeRule(profiles, pe3Enzyme);

  if (guideType === "twinPE") {
    const pair = candidate;
    report.warnings.push(...(pair.warnings || []));
    const pairInserts = [];
    for (const [sideName, side] of [["pegRNA_A", pair.peg_a], ["pegRNA_B", pair.peg_b]]) {
      const [spacer, strand, prepended] = orientSpacer(side);
      requireTrue(side.strand === strand, "Candidate strand drift");
      validateSpacer(spacer, enzyme, rule, { label: `${sideName} spacer` });
      const fullExtension = fullEpegExtension(side);
      requireTrue(typeof fullExtension === "string" && fullExtension, "twinPE side has no epeg extension");
      let extension;
      if (vector.addgene_id === "174038") {
        extension = side.extension_3p_sequence + (side.epeg_linker || "");
        requireTrue(!extension.includes("CGCGGTTCTAT"), "#174038 insert extension must exclude the vector-supplied motif");
        requireTrue(extension + EPEG_MOTIFS.tevopreQ1 === fullExtension,
          "#174038 insert extension plus vector tevopreQ1 must match full epegRNA extension");
      } else {
        extension = fullExtension;
      }
      validateExtension(extension, enzyme, rule);
      const [oligos, ligParts] = buildThreePartInsert({
        spacer, extension, vector, scaffold, prefix: sideName,
      });
      const ligation = buildLigation({
        parts: ligParts.parts, junctions: ligParts.junctions, vector, rightOverhang: ligParts.right_overhang, rule,
      });
      const syntheticSeq = spacer + scaffold.sequence_5to3 + fullExtension;
      const flags = syntheticFlags(syntheticSeq.length);
      const synthetic = syntheticOligo(syntheticSeq, {
        notes: `${sideName} full synthetic epegRNA (spacer+scaffold+RTT+PBS+motif); RNA alphabet.`,
      });
      synthetic.name = `${sideName}_synthetic_rna`;
      oligos.push(synthetic);
      pairInserts.push({
        side: sideName,
        strand,
        u6_g_prepended: prepended,
        ligation,
        synthetic_rna: flags,
      });
      report.oligos.push(...oligos);
      if (!report.synthetic_rna.emitted || flags.length_nt > report.synthetic_rna.length_nt) {
        report.synthetic_rna = flags;
      }
    }
    report.strand = "A:+;B:-";
    report.ligation = { kind: "twinPE_two_vector_inserts", inserts: pairInserts };
    if (includePe3) {
      report.pe3_guides = twinpePe3Guides(
        seq, editStart, editorList, pe3Vector, scaffold, pe3Enzyme, pe3Rule, report, pbs, rtt,
      );
    }
  } else {
    const [spacer, strand, prepended] = orientSpacer(candidate);
    validateSpacer(spacer, enzyme, rule);
    report.strand = strand;
    report.verification.u6_g_prepended = prepended;
    if (guideType === "sgRNA") {
      const [oligos, ligParts] = buildSpacerOnlyInsert({
        spacer, vector, scaffold, enzyme, prefix: "",
      });
      const ligation = buildLigation({
        parts: ligParts.parts, junctions: ligParts.junctions, vector, rightOverhang: ligParts.right_overhang, rule,
      });
      const syntheticSeq = spacer + scaffold.sequence_5to3;
      report.oligos.push(...oligos);
      report.oligos.push(syntheticOligo(syntheticSeq, {
        notes: "Full synthetic sgRNA (spacer plus 76-nt SpCas9 scaffold); RNA alphabet.",
      }));
      report.synthetic_rna = syntheticFlags(syntheticSeq.length);
      report.ligation = ligation;
    } else {
      let extension; let syntheticExtension;
      if (guideType === "epegRNA") {
        const fullExtension = candidate.epeg_extension_3p;
        requireTrue(typeof fullExtension === "string" && fullExtension, "Candidate has no epeg extension sequence");
        requireTrue(fullExtension.endsWith(EPEG_MOTIFS[motif || "tevopreQ1"]),
          `epegRNA extension must carry the selected ${motif || "tevopreQ1"} motif`);
        if (vector.addgene_id === "174038") {
          requireTrue(motif === null || motif === "tevopreQ1", "#174038 supplies tevopreQ1; choose mpknot with #132777");
        }
        syntheticExtension = fullExtension;
        if (vector.addgene_id === "174038") {
          extension = candidate.extension_3p_sequence + (candidate.epeg_linker || "");
          requireTrue(!extension.includes("CGCGGTTCTAT"), "#174038 insert extension must exclude the vector-supplied motif");
          requireTrue(extension + EPEG_MOTIFS.tevopreQ1 === fullExtension,
            "#174038 insert extension plus vector tevopreQ1 must match full epegRNA extension");
        } else {
          extension = fullExtension;
        }
      } else {
        extension = candidate.extension_3p_sequence;
        syntheticExtension = extension;
      }
      requireTrue(typeof extension === "string" && extension, "Candidate has no extension sequence");
      validateExtension(extension, enzyme, rule);
      const [oligos, ligParts] = buildThreePartInsert({
        spacer, extension, vector, scaffold, prefix: "",
      });
      const ligation = buildLigation({
        parts: ligParts.parts, junctions: ligParts.junctions, vector, rightOverhang: ligParts.right_overhang, rule,
      });
      const syntheticSeq = spacer + scaffold.sequence_5to3 + syntheticExtension;
      report.oligos.push(...oligos);
      report.oligos.push(syntheticOligo(syntheticSeq, {
        notes: guideType === "epegRNA"
          ? "Full synthetic epegRNA (spacer+scaffold+RTT+PBS+motif); RNA alphabet."
          : "Full synthetic pegRNA (spacer+scaffold+RTT+PBS); RNA alphabet.",
      }));
      report.synthetic_rna = syntheticFlags(syntheticSeq.length);
      report.ligation = ligation;
      if (includePe3 && (candidate.pe3_nick_guides || []).length) {
        report.pe3_guides = buildPe3Guides(
          candidate.pe3_nick_guides.slice(0, 2), pe3Vector, scaffold, pe3Enzyme, pe3Rule, report,
        );
      } else if (includePe3) {
        report.warnings.push("No PE3 nicking guide found within the configured distance.");
        report.pe3_guides = [];
      }
    }
  }

  if (report.synthetic_rna.gt_150nt) {
    report.warnings.push("Synthetic RNA exceeds 150 nt; confirm vendor length limit.");
  } else if (report.synthetic_rna.synthetic_rna_gt_130nt) {
    report.warnings.push("Synthetic RNA exceeds 130 nt; choose a high-purity long-RNA vendor.");
  }

  report.order_route = {
    vector: vectorName,
    addgene_id: vector.addgene_id,
    enzyme,
    recognition_5to3: rule.recognition,
    strategy: routeStrategy(guideType, vector),
    anneal_pairs: annealPairs(report.oligos),
    notes: [
      "Digest the vector with the selected enzyme; gel-purify the backbone.",
      "Anneal each top/bottom pair; scaffold parts are the only 5-prime-phosphorylated parts.",
      "Ligate, transform, and sequence-verify all junctions.",
    ],
  };
  if (includePe3 && report.pe3_guides && report.pe3_guides.length) {
    report.order_route.pe3_vector = pe3VectorName;
    report.order_route.pe3_vector_addgene_id = pe3Vector.addgene_id;
  }
  report.notes.push(
    `Vector ${vectorName} (#${vector.addgene_id}); enzyme ${enzyme}; route ${report.order_route.strategy}.`,
    "All coordinates are in-silico; confirm the vector map and sequence before ordering.",
  );
  if (["epegRNA", "twinPE"].includes(guideType) && vector.addgene_id === "174038") {
    report.notes.push(
      "#174038 supplies the 37-nt tevopreQ1 motif starting at the CGCG overhang (no linker): " +
      "the insert extension carries RTT+PBS+linker so the cloned plasmid transcribes the same " +
      "epegRNA as the standalone synthetic RNA.",
    );
  } else if (guideType === "pegRNA" && vector.addgene_id === "174038") {
    report.notes.push(
      "#174038 supplies tevopreQ1 after CGCG; use #132777 for plain pegRNAs without a 3' motif.",
    );
  }
  if (includePe3 && report.pe3_guides && report.pe3_guides.length && vector.addgene_id === "174038") {
    report.notes.push(
      "PE3 nicking sgRNAs are routed to pU6-pegRNA-GG-acceptor (#132777, AAAA/TTTT junction) " +
      "instead of #174038 so they do not acquire a 3' tevopreQ1 motif.",
    );
  }
  Object.assign(report.verification, {
    candidate_found: true,
    candidate_index: candidateIndex,
    candidate_count: candidates.length,
    enzyme_site_checked: true,
    tttt_checked: true,
    all_junctions_paired: true,
    reconstruction_round_trip: true,
    oligo_count: report.oligos.length,
  });
  if (report.ligation && typeof report.ligation === "object" &&
      Object.prototype.hasOwnProperty.call(report.ligation, "circular_size_bp")) {
    report.verification.circular_size_bp = report.ligation.circular_size_bp;
  }
  return report;
}

function routeStrategy(guideType, vector) {
  if (guideType === "sgRNA") {
    if (vector.addgene_id === "132777") return "BsaI two-part spacer+scaffold insert into #132777";
    return `${vector.cloning_enzyme} spacer duplex; vector supplies the scaffold`;
  }
  if (guideType === "twinPE") return "BsaI three-part epegRNA A and B inserts into #174038/#132777";
  return "BsaI three-part spacer/scaffold/extension insert";
}

function annealPairs(oligos) {
  const tops = [];
  for (const item of oligos) {
    if (item.role.endsWith("_top") && !tops.includes(item.name)) tops.push(item.name);
  }
  const pairs = [];
  for (const name of tops) {
    const bottom = `${name.slice(0, -4)}_bottom`;
    if (oligos.some((item) => item.name === bottom)) pairs.push([name, bottom]);
  }
  return pairs;
}

function twinpePe3Guides(seq, editStart, editors, vector, scaffold, enzyme, rule, report, pbs = 13, rtt = 10) {
  const analysis = analyzePrimeSite({
    sequence: seq, position: editStart, alt: "", editors, maxNickDistance: 35,
    pbsLength: pbs, rttOverhang: rtt,
  });
  const nicks = [];
  const seen = new Set();
  for (const candidate of analysis.candidates || []) {
    for (const nick of candidate.pe3_nick_guides || []) {
      const key = `${nick.protospacer}|${nick.nick_forward_position || 0}`;
      if (!seen.has(key)) {
        seen.add(key);
        nicks.push(nick);
      }
      if (nicks.length >= 2) break;
    }
    if (nicks.length >= 2) break;
  }
  if (!nicks.length) {
    report.warnings.push("No flanking PE3 nicking guide found within 40-90 bp.");
    return [];
  }
  return buildPe3Guides(nicks, vector, scaffold, enzyme, rule, report);
}

function buildPe3Guides(nicks, vector, scaffold, enzyme, rule, report) {
  const built = [];
  for (const nick of nicks.slice(0, 2)) {
    const prefix = `PE3_nick${built.length + 1}`;
    let oligos;
    try {
      [oligos] = buildNickGuide({
        nick, vector, scaffold, enzyme, rule, prefix,
      });
    } catch (err) {
      report.warnings.push(`Skipped PE3 nick guide: ${err.message}`);
      continue;
    }
    built.push({ guide: nick, oligos });
    report.oligos.push(...oligos);
  }
  if (!built.length) report.warnings.push("No PE3 nick guide passed spacer/TTTT checks.");
  return built;
}

function screenPrimer(sequence, start0, end0, role) {
  const length = end0 - start0;
  if (length < PRIMER_MIN_NT || length > PRIMER_MAX_NT) return null;
  let seq;
  if (role === "primer_forward") {
    if (!"GC".includes(sequence[end0 - 1])) return null;
    seq = sequence.slice(start0, end0);
  } else {
    if (!"GC".includes(sequence[start0])) return null;
    seq = reverseComplement(sequence.slice(start0, end0));
  }
  let gcCount = 0;
  for (const base of seq) if (base === "G" || base === "C") gcCount += 1;
  const gcPct = roundTo((100 * gcCount) / length, 2);
  if (gcPct < PRIMER_GC_MIN || gcPct > PRIMER_GC_MAX) return null;
  const homo = longestHomopolymer(seq);
  if (homo > PRIMER_MAX_HOMOPOLYMER) return null;
  const thermo = calculateDuplexTmC({ sequence: seq });
  if (thermo.tm_c === null || thermo.tm_c < 50 || thermo.tm_c > 70) return null;
  const record = {
    name: role,
    sequence_5to3: seq,
    scale: "25nmol",
    purification: "desalted",
    role,
    length_nt: length,
    tm_c: thermo.tm_c,
    gc_pct: thermo.gc_pct,
    orientation: role === "primer_forward" ? "top" : "bottom",
    five_prime_phosphate: false,
    notes: "",
    span_1based: [start0 + 1, end0],
    start_1based: start0 + 1,
    end_1based: end0,
    thermo_inputs: thermo.inputs,
  };
  const has3pDimer = bestThreePrimeSelfDimer(seq) !== null;
  return [record, homo, has3pDimer];
}

export function designAmpliconPrimers({
  sequence,
  editStart,
  editEnd,
  compactWindowMode = null,
  topN = 5,
} = {}) {
  const seq = normalizeDna(sequence);
  requireTrue(Number.isInteger(editStart) && Number.isInteger(editEnd),
    "edit_start and edit_end must be integers");
  requireTrue(editStart >= 1 && editStart <= editEnd && editEnd <= seq.length,
    "Require 1 <= edit_start <= edit_end <= sequence length");
  requireTrue(Number.isInteger(topN) && topN >= 1 && topN <= 20, "top_n must be an integer between 1 and 20");
  requireTrue(compactWindowMode === null || typeof compactWindowMode === "boolean",
    "compact_window_mode must be True, False, or None");

  const fwdEndLimit = compactWindowMode === false
    ? editStart - 1 - PRIMER_MIN_CLEARANCE_BP
    : editStart - 1;
  const revStartMin = compactWindowMode === false
    ? editEnd + PRIMER_MIN_CLEARANCE_BP
    : editEnd;

  const fwdCache = new Map();
  for (let start = 0; start < Math.max(0, fwdEndLimit - PRIMER_MIN_NT + 1); start += 1) {
    const maxEnd = Math.min(fwdEndLimit, start + PRIMER_MAX_NT);
    for (let end = start + PRIMER_MIN_NT; end <= maxEnd; end += 1) {
      const screened = screenPrimer(seq, start, end, "primer_forward");
      if (screened !== null) fwdCache.set(`${start}|${end}`, screened);
    }
  }

  const revCache = new Map();
  for (let start = revStartMin; start < Math.max(revStartMin, seq.length - PRIMER_MIN_NT + 1); start += 1) {
    const maxEnd = Math.min(seq.length, start + PRIMER_MAX_NT);
    for (let end = start + PRIMER_MIN_NT; end <= maxEnd; end += 1) {
      const screened = screenPrimer(seq, start, end, "primer_reverse");
      if (screened !== null) revCache.set(`${start}|${end}`, screened);
    }
  }

  function evaluate(fStart, fEnd, rStart, rEnd, compact) {
    const fEntry = fwdCache.get(`${fStart}|${fEnd}`);
    const rEntry = revCache.get(`${rStart}|${rEnd}`);
    if (!fEntry || !rEntry) return null;
    const [forward, fHomo, fDimer] = fEntry;
    const [reverse, rHomo, rDimer] = rEntry;
    const dimerFlags = [];
    if (fDimer) dimerFlags.push("forward");
    if (rDimer) dimerFlags.push("reverse");
    const tmDiff = roundTo(Math.abs(forward.tm_c - reverse.tm_c), 2);
    const gcDev = roundTo(Math.abs(forward.gc_pct - 50) + Math.abs(reverse.gc_pct - 50), 2);
    const homoMax = Math.max(fHomo, rHomo);
    const leftClear = editStart - 1 - fEnd;
    const rightClear = rStart - editEnd;
    const clearanceOk = leftClear >= PRIMER_MIN_CLEARANCE_BP && rightClear >= PRIMER_MIN_CLEARANCE_BP;
    const productLength = rEnd - fStart;
    const warnings = [];
    if (compact) warnings.push("compact_window_mode: outside the standard 180-280 bp / 40 bp-clearance window.");
    else if (!clearanceOk) warnings.push(`Edit clearance is below ${PRIMER_MIN_CLEARANCE_BP} bp.`);
    if (dimerFlags.length) warnings.push(`Dimer caution (${dimerFlags.join(", ")}).`);
    const forwardOut = { ...forward };
    const reverseOut = { ...reverse };
    delete forwardOut.thermo_inputs;
    delete reverseOut.thermo_inputs;
    return {
      forward: forwardOut,
      reverse: reverseOut,
      product_length_bp: productLength,
      product_span_1based: [fStart + 1, rEnd],
      left_clearance_bp: leftClear,
      right_clearance_bp: rightClear,
      edit_clearance_min_bp: Math.min(leftClear, rightClear),
      tm_diff_c: tmDiff,
      tm_target_c: PRIMER_TARGET_TM_C,
      compact_window: compact,
      warnings,
      _rank: [
        compact ? 1 : 0,
        compact ? -productLength : Math.abs(productLength - 230),
        tmDiff,
        Math.abs(forward.tm_c - PRIMER_TARGET_TM_C) + Math.abs(reverse.tm_c - PRIMER_TARGET_TM_C),
        gcDev,
        homoMax,
        dimerFlags.length ? 1 : 0,
        fStart,
      ],
    };
  }

  const standard = [];
  if (compactWindowMode !== true) {
    const stdFLimit = editStart - 1 - PRIMER_MIN_CLEARANCE_BP;
    const stdRMin = editEnd + PRIMER_MIN_CLEARANCE_BP;
    for (let fStart = 0; fStart < Math.max(0, stdFLimit - PRIMER_MIN_NT + 1); fStart += 1) {
      for (let fLen = PRIMER_MIN_NT; fLen <= PRIMER_MAX_NT; fLen += 1) {
        const fEnd = fStart + fLen;
        if (fEnd > stdFLimit) break;
        if (!fwdCache.has(`${fStart}|${fEnd}`)) continue;
        for (let productLen = PRIMER_STANDARD_MIN_BP; productLen <= PRIMER_STANDARD_MAX_BP; productLen += 1) {
          const rEnd = fStart + productLen;
          if (rEnd > seq.length) break;
          for (let rLen = PRIMER_MIN_NT; rLen <= PRIMER_MAX_NT; rLen += 1) {
            const rStart = rEnd - rLen;
            if (rStart < stdRMin || rStart <= fEnd) continue;
            const pair = evaluate(fStart, fEnd, rStart, rEnd, false);
            if (pair !== null) standard.push(pair);
          }
        }
      }
    }
  }

  const autoCompact = compactWindowMode === null && !standard.length;
  const useCompact = compactWindowMode === true || autoCompact;
  const compactPairs = [];
  if (useCompact) {
    for (let fStart = 0; fStart < Math.max(0, editStart - 1 - PRIMER_MIN_NT + 1); fStart += 1) {
      for (let fLen = PRIMER_MIN_NT; fLen <= PRIMER_MAX_NT; fLen += 1) {
        const fEnd = fStart + fLen;
        if (fEnd > editStart - 1) break;
        if (!fwdCache.has(`${fStart}|${fEnd}`)) continue;
        for (let rLen = PRIMER_MIN_NT; rLen <= PRIMER_MAX_NT; rLen += 1) {
          for (let rEnd = seq.length; rEnd > editEnd + rLen - 1; rEnd -= 1) {
            const rStart = rEnd - rLen;
            if (rStart < editEnd || rStart <= fEnd) continue;
            const pair = evaluate(fStart, fEnd, rStart, rEnd, true);
            if (pair !== null) {
              compactPairs.push(pair);
              break;
            }
          }
        }
      }
    }
  }
  const candidates = useCompact ? compactPairs : standard;
  const rankCompare = (a, b) => compareKey(a._rank, b._rank);
  candidates.sort(rankCompare);
  const shortlist = candidates.slice(0, 50);
  for (const pair of shortlist) {
    const cross = bestThreePrimeCrossDimer(pair.forward.sequence_5to3, pair.reverse.sequence_5to3);
    if (cross !== null) {
      pair.warnings.push("Dimer caution (cross).");
      pair._rank[6] = 1;
    }
  }
  shortlist.sort(rankCompare);
  const pairs = shortlist.slice(0, topN);
  for (const pair of pairs) {
    delete pair._rank;
    pair.forward.notes = `Amplicon forward primer; product ${pair.product_length_bp} bp.`;
    pair.reverse.notes = `Amplicon reverse primer; product ${pair.product_length_bp} bp.`;
  }
  const warnings = [];
  const compact = Boolean(pairs.length && pairs[0].compact_window);
  if (autoCompact) {
    warnings.push(
      "Input cannot meet the 180-280 bp standard window with 40 bp clearance; " +
      "compact_window_mode auto-enabled and maximal edit-centred products preferred.",
    );
  } else if (compactWindowMode === true) {
    warnings.push("compact_window_mode requested; maximal edit-centred products preferred.");
  }
  if (!pairs.length) warnings.push("No primer pair satisfied the requested constraints.");
  if (seq.length <= 130) warnings.push("Short input: the full available edit-centred window is used.");
  const notes = [
    "Order primers desalted at 25 nmol; resuspend and verify by In-Silico PCR or Primer-BLAST before use.",
    "Sanger sequencing needs at least 50 bp of readable product beyond the edit; NGS needs at least 25 bp.",
    "Standard products are 180-280 bp with at least 40 bp edit clearance.",
  ];
  const oligos = [];
  pairs.forEach((pair, index) => {
    for (const [role, key] of [["primer_forward", "forward"], ["primer_reverse", "reverse"]]) {
      const item = pair[key];
      oligos.push({
        name: `primer_pair${index + 1}_${role}`,
        sequence_5to3: item.sequence_5to3,
        scale: "25nmol",
        purification: "desalted",
        role,
        length_nt: item.length_nt,
        tm_c: item.tm_c,
        gc_pct: item.gc_pct,
        orientation: item.orientation,
        five_prime_phosphate: false,
        notes: `${item.notes}; product ${pair.product_length_bp} bp; ` +
          `span ${pair.product_span_1based[0]}-${pair.product_span_1based[1]}.`,
      });
    }
  });
  return {
    schema_id: "baseevidence-oligo-primers/1",
    in_silico_only: true,
    inputs: {
      sequence_length: seq.length,
      edit_start: editStart,
      edit_end: editEnd,
      compact_window_mode: compactWindowMode,
      top_n: topN,
    },
    compact_window_mode: compact,
    pairs,
    oligos,
    warnings,
    notes,
    verification: {
      pair_count: pairs.length,
      target_tm_c: PRIMER_TARGET_TM_C,
      standard_window_bp: [PRIMER_STANDARD_MIN_BP, PRIMER_STANDARD_MAX_BP],
      minimum_clearance_bp: PRIMER_MIN_CLEARANCE_BP,
    },
  };
}

export function analyzeLocusPanelFrom({ loci, track = null }) {
  return analyzeLocusPanel(loci, track);
}
