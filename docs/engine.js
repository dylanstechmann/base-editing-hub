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
  AA: [-7.8, -21.9], AT: [-8.3, -23.9], TA: [-7.8, -23.2], CA: [-9.0, -26.1],
  GT: [-7.8, -21.6], CT: [-7.0, -19.7], GA: [-5.5, -13.5], CG: [-16.3, -47.1],
  GC: [-8.0, -17.1], GG: [-12.8, -31.9], AC: [-5.9, -12.3], AG: [-9.1, -23.5],
  TC: [-8.6, -22.9], CC: [-9.3, -23.2], TG: [-10.4, -28.4],
};
const GAS_CONSTANT = 1.98720425864083;
const REFERENCE_TEMPERATURE_K = 310.15;

function stepParameters(table, step) {
  const normalized = step.replaceAll("U", "T");
  return table[normalized] || table[reverseComplement(normalized)];
}

function duplexTerms(sequence, polymer) {
  let table; let strand; let deltaH; let deltaS;
  if (polymer === "dna_dna") {
    table = DNA_NN;
    strand = sequence;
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
    strand = reverseComplement(sequence).replaceAll("T", "U");
    [deltaH, deltaS] = [1.9, -3.9];
  }
  for (let i = 0; i < strand.length - 1; i += 1) {
    const [stepH, stepS] = stepParameters(table, strand.slice(i, i + 2));
    deltaH += stepH;
    deltaS += stepS;
  }
  return [deltaH, deltaS];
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
    if (typeof value !== "number" || value < 0) throw new Error("salt inputs must be non-negative numbers");
  }
  if (typeof oligoEachNm !== "number" || oligoEachNm <= 0) throw new Error("oligoEachNm must be positive");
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
    }
    if (aybeContext) aybeContext.pam_class_weakness = editorsChecked.some((name) => name.startsWith("spg"));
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
  if (epegMotif !== null && epegMotif !== undefined && !EPEG_MOTIFS[epegMotif]) {
    throw new Error(`Unknown epegMotif: ${epegMotif}`);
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

export function scanOfftargets({ protospacer, references, pam = "NGG", maxMismatches = 4, seedLength = 8 }) {
  const spacer = normalizeDna(protospacer);
  const pamClean = pam.trim().toUpperCase();
  const refMap = typeof references === "string" ? { reference: normalizeDna(references) } : references;
  const pLen = spacer.length;
  const pamLen = pamClean.length;
  const seedStart = pLen - seedLength + 1;
  const hits = [];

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
          seedMm <= 1 && totalMm <= 3 ? "moderate_risk" : "low_risk_seed_disrupted";
        const fwdSpan = strand === "+" ? [pStart + 1, pEnd] : [refLen - pEnd + 1, refLen - pStart];
        const pamSpan = strand === "+" ? [pEnd + 1, pEnd + pamLen] : [refLen - (pEnd + pamLen) + 1, refLen - pEnd];
        const align = [...siteSeq].map((ch, idx) => (ch === spacer[idx] ? "." : ch)).join("");
        const mitScore = computeMitScore(mmPos, pLen);
        const winSlice = siteSeq.slice(3, 8);
        hits.push({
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
        });
      }
    }
  }

  hits.sort((a, b) => {
    if (a.total_mismatches !== b.total_mismatches) return a.total_mismatches - b.total_mismatches;
    if (a.mit_score !== b.mit_score) return b.mit_score - a.mit_score;
    if (a.seed_mismatches !== b.seed_mismatches) return a.seed_mismatches - b.seed_mismatches;
    if (a.reference !== b.reference) return a.reference < b.reference ? -1 : 1;
    if (a.forward_span[0] !== b.forward_span[0]) return a.forward_span[0] - b.forward_span[0];
    return a.strand < b.strand ? -1 : 1;
  });

  let offtargetMitSum = 0;
  let winACount = 0;
  let winCCount = 0;
  const tierCounts = {};
  for (const h of hits) {
    tierCounts[h.risk_tier] = (tierCounts[h.risk_tier] || 0) + 1;
    if (h.total_mismatches > 0) {
      offtargetMitSum += h.mit_score;
      if (h.window_4_8_has_a) winACount += 1;
      if (h.window_4_8_has_c) winCCount += 1;
    }
  }
  const localSpec = roundTo(100.0 / (1.0 + offtargetMitSum), 2);

  return {
    schema_id: "baseevidence-offtarget-scan/1",
    scope: "local_reference_scan_not_whole_genome",
    protospacer: spacer,
    pam_pattern: pamClean,
    hits,
    summary: {
      total_hits: hits.length,
      local_specificity_score: localSpec,
      offtarget_hits_with_window_a: winACount,
      offtarget_hits_with_window_c: winCCount,
      counts_by_risk_tier: Object.fromEntries(Object.entries(tierCounts).sort(([a], [b]) => (a < b ? -1 : 1))),
    },
  };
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
      label: loc.label,
      species: loc.species_label || loc.species || "Homo sapiens",
      assembly: loc.assembly || "GRCh38",
      genomic_coordinate: `chr${loc.chromosome}:${loc.target_genomic_pos}`,
      default_mode: loc.default_mode,
      chemistry,
      coding_strand: codingStrand,
      target_codon_impact: targetCodonImpact,
      base_editor_candidates: beTotal,
      zero_bystander_candidates: beZero,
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
}) {
  const pbsGc = gcFraction(pbsSequence);
  const pbsThermo = calculateDuplexTmC({ sequence: pbsSequence, polymer: "rna_dna" });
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
    const [linker, pbsMm, spMm] = selectEpegLinker(pbsSequence, protospacer, motifSeq);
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
  if (!Number.isInteger(pbsLength) || pbsLength < 8 || pbsLength > 20) throw new Error("pbsLength must be 8..20");
  if (!Number.isInteger(overlapLength) || overlapLength < 12 || overlapLength > 45) throw new Error("overlapLength must be 12..45");
  if (epegMotif !== null && epegMotif !== undefined && !EPEG_MOTIFS[epegMotif]) {
    throw new Error(`Unknown epegMotif: ${epegMotif}`);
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
      const ovGc = gcFraction(overlapSeq);
      const overlapThermo = calculateDuplexTmC({ sequence: overlapSeq, polymer: "dna_dna" });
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
