/**
 * Pure ES-module browser/Node computational engine for Base Editing Hub.
 * Mirrors src/baseevidence/{site_analysis,prime_editing,reversible_editors,offtarget_scanner,mosaicism,multiplex}.py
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

function classifyBaseEdit(ref, alt) {
  if (ref === alt) return ["no_sequence_change", null, null, null, []];
  if (ref === "A" && alt === "G") return ["ABE", "+", "A", "G", ["abe", "prime_editing"]];
  if (ref === "T" && alt === "C") return ["ABE", "-", "A", "G", ["abe", "prime_editing"]];
  if (ref === "C" && alt === "T") return ["CBE", "+", "C", "T", ["cbe", "prime_editing"]];
  if (ref === "G" && alt === "A") return ["CBE", "-", "C", "T", ["cbe", "prime_editing"]];
  const modalities = ["prime_editing"];
  if ((ref === "C" && alt === "G") || (ref === "G" && alt === "C")) modalities.push("cgbe");
  else modalities.push("aybe");
  return ["transversion", null, null, null, modalities];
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

  if (requiredStrand) {
    const seqLen = seq.length;
    const scanSeq = requiredStrand === "+" ? seq : reverseComplement(seq);
    const targetIdx = requiredStrand === "+" ? position - 1 : seqLen - position;

    for (const name of selected) {
      const preset = EDITOR_PRESETS[name];
      if (!preset) throw new Error(`Unknown editor preset: ${name}`);
      if (!preset.chemistries.includes(chemistry)) continue;
      editorsChecked.push(name);
      const pLen = preset.protospacer_length;
      const pamLen = preset.pam.length;

      for (let winPos = preset.window_start; winPos <= preset.window_end; winPos += 1) {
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
        for (let bWin = preset.window_start; bWin <= preset.window_end; bWin += 1) {
          if (bWin === winPos) continue;
          if (protospacer[bWin - 1] !== deamFrom) continue;
          const scanBIdx = pStart + bWin - 1;
          let fwdPos; let fwdFrom; let fwdTo;
          if (requiredStrand === "+") {
            fwdPos = scanBIdx + 1;
            fwdFrom = deamFrom;
            fwdTo = deamTo;
          } else {
            fwdPos = seqLen - scanBIdx;
            fwdFrom = COMPLEMENT[deamFrom];
            fwdTo = COMPLEMENT[deamTo];
          }
          combinedEdits[fwdPos] = fwdTo;
          const bEntry = {
            forward_position: fwdPos,
            window_position: bWin,
            forward_change: `${fwdFrom}>${fwdTo}`,
          };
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
        candidates.push(cand);
      }
    }

    candidates.sort((a, b) => {
      if (a.bystander_count !== b.bystander_count) return a.bystander_count - b.bystander_count;
      const ca = Math.abs(a.target_window_position - (a.editing_window[0] + a.editing_window[1]) / 2);
      const cb = Math.abs(b.target_window_position - (b.editing_window[0] + b.editing_window[1]) / 2);
      if (ca !== cb) return ca - cb;
      if (a.editor !== b.editor) return a.editor < b.editor ? -1 : 1;
      return a.protospacer_forward_span[0] - b.protospacer_forward_span[0];
    });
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
    target_codon_impact: targetCodonImpact,
    editors_checked: editorsChecked,
    candidates,
    summary: {
      total_candidates: candidates.length,
      zero_bystander_candidates: candidates.filter((c) => c.bystander_count === 0).length,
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

export function analyzePrimeSite({
  sequence,
  position,
  alt,
  editors = ["spcas9_ngg", "spg_ngn"],
  pbsLength = 13,
  rttOverhang = 10,
  maxNickDistance = 15,
}) {
  const seq = normalizeDna(sequence);
  if (!Number.isInteger(position) || position < 1 || position > seq.length) {
    throw new Error(`position must be an integer between 1 and ${seq.length}`);
  }
  const altClean = String(alt ?? "").replace(/\s+/g, "").toUpperCase();
  for (const ch of altClean) if (!COMPLEMENT[ch]) throw new Error("alt must contain only A/C/G/T");
  const refBase = seq[position - 1];
  if (altClean === refBase) throw new Error("alt matches reference base");

  const seqLen = seq.length;
  const rcSeq = reverseComplement(seq);
  const editType =
    altClean === "" ? "deletion" :
    altClean.length > 1 ? "insertion_or_replacement" :
    ["AG", "GA", "CT", "TC"].includes(refBase + altClean) ? "transition" : "transversion";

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
        const warnings = [];
        if (rttStartsWithC) warnings.push("RTT 5'-C can base-pair with sgRNA scaffold G81; consider adjusting RTT overhang by +1 nt.");
        if (pbsGc < 0.35 || pbsGc > 0.65) warnings.push(`PBS GC fraction (${pbsGc.toFixed(2)}) lies outside typical 0.35-0.65 range.`);
        if (protospacer.includes("TTTT") || (rttSequence + pbsSequence).includes("TTTT")) {
          warnings.push("Contains TTTT Pol III termination motif; check promoter/epegRNA compatibility.");
        }

        const pe3Guides = findPe3Nicks(oppSeq, seqLen, strand, nickFwdPos, position, preset.pam, pLen);
        candidates.push({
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
          rtt_length: rttSequence.length,
          rtt_sequence: rttSequence,
          extension_3p_sequence: rttSequence + pbsSequence,
          rtt_starts_with_c: rttStartsWithC,
          warnings,
          pe3_nick_guides: pe3Guides,
        });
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

export function analyzeAdarRna({ sequence, position, duplexHalfWindow = 15, frame = null }) {
  const rna = normalizeRna(sequence);
  if (!Number.isInteger(position) || position < 1 || position > rna.length) {
    throw new Error(`position must be an integer between 1 and ${rna.length}`);
  }
  if (rna[position - 1] !== "A") {
    throw new Error(`ADAR RNA editing targets adenosine ('A'); base at position ${position} is '${rna[position - 1]}'`);
  }
  const idx = position - 1;
  const up = idx > 0 ? rna[idx - 1] : null;
  const down = idx + 1 < rna.length ? rna[idx + 1] : null;
  const triplet = (up || "-") + "A" + (down || "-");
  const [score, tier] = adarScore(up, down);

  const winStart = Math.max(0, idx - duplexHalfWindow);
  const winEnd = Math.min(rna.length, idx + duplexHalfWindow + 1);
  const senseWindow = rna.slice(winStart, winEnd);
  const arrnaChars = [...senseWindow].reverse().map((b) => RNA_COMPLEMENT[b]);
  const arrnaTargetIdx = senseWindow.length - 1 - (idx - winStart);
  arrnaChars[arrnaTargetIdx] = "C";

  const bystanders = [];
  for (let pos0 = winStart; pos0 < winEnd; pos0 += 1) {
    if (pos0 === idx || rna[pos0] !== "A") continue;
    const bUp = pos0 > 0 ? rna[pos0 - 1] : null;
    const bDown = pos0 + 1 < rna.length ? rna[pos0 + 1] : null;
    const [bScore, bTier] = adarScore(bUp, bDown);
    const entry = {
      position: pos0 + 1,
      offset_from_target: pos0 - idx,
      triplet_context: (bUp || "-") + "A" + (bDown || "-"),
      preference_score: bScore,
      preference_tier: bTier,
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
    triplet_context: triplet,
    preference_score: score,
    preference_tier: tier,
    duplex_window_span: [winStart + 1, winEnd],
    sense_window_rna: senseWindow,
    arrna_sequence: arrnaChars.join(""),
    arrna_flip_base: "C",
    arrna_target_index_0based: arrnaTargetIdx,
    codon_impact: frame !== null && frame !== undefined ? rnaCodonImpact(rna, frame, position) : null,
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
          risk_tier: riskTier,
        });
      }
    }
  }

  hits.sort((a, b) => {
    if (a.total_mismatches !== b.total_mismatches) return a.total_mismatches - b.total_mismatches;
    if (a.seed_mismatches !== b.seed_mismatches) return a.seed_mismatches - b.seed_mismatches;
    if (a.reference !== b.reference) return a.reference < b.reference ? -1 : 1;
    if (a.forward_span[0] !== b.forward_span[0]) return a.forward_span[0] - b.forward_span[0];
    return a.strand < b.strand ? -1 : 1;
  });

  return {
    schema_id: "baseevidence-offtarget-scan/1",
    scope: "local_reference_scan_not_whole_genome",
    protospacer: spacer,
    pam_pattern: pamClean,
    hits,
    summary: { total_hits: hits.length },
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
