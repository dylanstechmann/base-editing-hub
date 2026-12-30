import {
  DELIVERY_MODALITIES,
  DELIVERY_TISSUES,
  EDITOR_PRESETS,
  OLIGO_CSV_COLUMNS,
  OLIGO_ENZYMES,
  analyzeAdarRna,
  analyzeLocusPanel,
  analyzePrimeSite,
  analyzePromoterCrispriA,
  analyzeSite,
  analyzeTwinPe,
  compareDelivery,
  designAmpliconPrimers,
  designGuideOligos,
  formatOligoOrderCsv,
  inferDefaultTissue,
  recommendStrategy,
  runBatchTriage,
  scanKnockoutTargets,
  scanOfftargets,
  simulateMosaicism,
  simulateMultiplex,
} from "./engine.js";

const REPO_URL = "https://github.com/dylanstechmann/base-editing-hub";
const DEMO_BATCH_CSV = [
  "id,locus,sequence,position,alt,frame,coding_strand,tissue,require_reversible",
  "pcsk9-liver-abe,pcsk9-exon1-splice,,,,,,liver,false",
  "herc2-iris-reversible,herc2-rs12913832,,,,,,iris_stroma,true",
  "fgfr3-achondroplasia-cgbe,fgfr3-g380r-cgbe,,,,,,ex_vivo_cells,false",
  "cftr-f508del-insertion,cftr-f508del-prime,,,,,,ex_vivo_cells,false",
  "idua-w402x-rna-adar,idua-w402x-adar,,,,,,ex_vivo_cells,true",
  "rice-osals-herbicide-cbe,osals-p171-cbe,,,,,,plant_protoplast,false",
].join("\n");

const STATE = {
  bundle: null,
  activeLocus: null,
  activeTabKey: "workbench",
  lastReport: null,
  lastStrategy: null,
  lastPanel: null,
  lastBatch: null,
  lastCatalogMatches: [],
  lastMosaicism: null,
  lastMultiplex: null,
  lastDelivery: null,
  selectedCandidateIdx: 0,
  benchDesign: null,
  benchPrimers: null,
  benchGuideType: null,
  benchVector: null,
  benchMode: null,
  benchCandidateIndex: 0,
  suppressHashWrite: false,
  activateTabFn: null,
};

function el(tag, props = {}, children = []) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k === "className") node.className = v;
    else if (k === "textContent") node.textContent = v;
    else if (k.startsWith("on") && typeof v === "function") node.addEventListener(k.slice(2).toLowerCase(), v);
    else if (v !== null && v !== undefined) node.setAttribute(k, String(v));
  }
  for (const child of children) {
    if (child !== null && child !== undefined) {
      node.append(typeof child === "string" ? document.createTextNode(child) : child);
    }
  }
  return node;
}

/* ---------- Color-scheme override toggle (Modern Web Guidance two-state) ---------- */
function setupThemeToggle() {
  const meta = document.querySelector('meta[name="color-scheme"]');
  const btn = document.getElementById("theme-toggle");
  const getSystem = () => (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");

  const applyFromStorage = () => {
    let saved = null;
    try { saved = localStorage.getItem("beh-color-scheme"); } catch (_) {}
    meta.content = saved === "light" || saved === "dark" ? saved : "light dark";
  };

  btn.addEventListener("click", () => {
    const current = meta.content === "light" || meta.content === "dark" ? meta.content : getSystem();
    const target = current === "dark" ? "light" : "dark";
    const sys = getSystem();
    if (target === sys) {
      try { localStorage.removeItem("beh-color-scheme"); } catch (_) {}
      meta.content = "light dark";
    } else {
      try { localStorage.setItem("beh-color-scheme", target); } catch (_) {}
      meta.content = target;
    }
  });

  window.addEventListener("storage", (ev) => {
    if (ev.key === "beh-color-scheme") applyFromStorage();
  });
}

/* ---------- Accessible Tabs (role="tablist", hidden="until-found", beforematch) ---------- */
function setupTabs() {
  const tabs = [...document.querySelectorAll('[role="tab"]')];
  const panels = [...document.querySelectorAll('[role="tabpanel"]')];

  function activateTab(targetTab, focusTab = false) {
    const panelId = targetTab.dataset.panel;
    STATE.activeTabKey = targetTab.dataset.tabKey || "workbench";
    for (const tab of tabs) {
      const selected = tab === targetTab;
      tab.setAttribute("aria-selected", String(selected));
      tab.tabIndex = selected ? 0 : -1;
    }
    for (const panel of panels) {
      const active = panel.id === panelId;
      if (active) {
        panel.removeAttribute("hidden");
      } else {
        panel.hidden = "until-found";
      }
    }
    targetTab.scrollIntoView({ block: "nearest", inline: "nearest" });
    if (focusTab) targetTab.focus();
    writeHashState();
  }

  for (const tab of tabs) {
    tab.addEventListener("click", () => activateTab(tab, false));
    tab.addEventListener("keydown", (ev) => {
      const idx = tabs.indexOf(tab);
      let nextIdx = null;
      if (ev.key === "ArrowRight") nextIdx = (idx + 1) % tabs.length;
      else if (ev.key === "ArrowLeft") nextIdx = (idx - 1 + tabs.length) % tabs.length;
      else if (ev.key === "Home") nextIdx = 0;
      else if (ev.key === "End") nextIdx = tabs.length - 1;
      if (nextIdx !== null) {
        ev.preventDefault();
        activateTab(tabs[nextIdx], true);
      }
    });
  }

  for (const panel of panels) {
    panel.addEventListener("beforematch", () => {
      const tab = tabs.find((t) => t.dataset.panel === panel.id);
      if (tab) activateTab(tab, false);
    });
  }

  return activateTab;
}

/* ---------- Panel 1: Sequence & Editor Workbench ---------- */
function renderEditorCheckboxes() {
  const box = document.getElementById("editor-checkboxes");
  box.textContent = "";
  for (const preset of Object.values(EDITOR_PRESETS)) {
    const input = el("input", { type: "checkbox", name: "editor", value: preset.name, checked: "" });
    input.addEventListener("change", runWorkbench);
    const chemLabel = (preset.chemistries || []).join("/");
    const isAybe = (preset.chemistries || []).includes("AYBE");
    const lbl = el("label", { className: `chip-label${isAybe ? " is-aybe-chip" : ""}`, title: preset.notes }, [
      input,
      el("span", { textContent: `${preset.cas_scaffold} (${preset.name.replace("spcas9_", "").replaceAll("_", " ")})` }),
      el("code", { textContent: `${preset.pam} [${preset.window_start}-${preset.window_end}] · ${chemLabel}` }),
    ]);
    box.append(lbl);
  }
}

function populateLocusSelect(loci) {
  const select = document.getElementById("locus-select");
  select.textContent = "";
  select.append(el("option", { value: "", textContent: "— Custom sequence —" }));
  for (const loc of loci) {
    const repos = loc.sibling_repos.join(", ");
    const asm = loc.assembly && loc.assembly !== "GRCh38" ? ` [${loc.assembly}]` : "";
    select.append(
      el("option", {
        value: loc.id,
        textContent: `${loc.label} · chr${loc.chromosome}:${loc.target_genomic_pos}${asm} [${repos}]`,
      })
    );
  }
}

function loadLocusIntoWorkbench(locusId) {
  const loc = STATE.bundle.loci.find((l) => l.id === locusId) || null;
  STATE.activeLocus = loc;
  const banner = document.getElementById("locus-meta-banner");
  const tpeStart = document.getElementById("tpe-start-input");
  const tpeEnd = document.getElementById("tpe-end-input");
  const tpePreset = document.getElementById("tpe-preset-select");
  const tpePayload = document.getElementById("tpe-payload-input");
  const tpeOverlap = document.getElementById("tpe-overlap-input");
  if (!loc) {
    banner.hidden = true;
    tpeStart.value = "";
    tpeEnd.value = "";
    tpePayload.value = "";
    tpePreset.value = "deletion";
    tpeOverlap.value = "20";
    syncModeFields();
    runWorkbench();
    writeHashState();
    return;
  }
  document.getElementById("locus-select").value = loc.id;
  document.getElementById("mode-select").value = loc.default_mode;
  document.getElementById("seq-input").value = loc.starting_sequence;
  document.getElementById("pos-input").value = loc.tss_position ?? loc.position;
  document.getElementById("alt-input").value = loc.target_alt;
  document.getElementById("frame-select").value = loc.frame !== null && loc.frame !== undefined ? String(loc.frame) : "";
  document.getElementById("coding-strand-select").value = loc.coding_strand || "+";
  document.getElementById("gene-strand-select").value = loc.gene_strand || "+";
  if (loc.default_mode === "twinpe") {
    tpeStart.value = loc.twinpe_edit_start;
    tpeEnd.value = loc.twinpe_edit_end;
    tpePreset.value = loc.twinpe_payload_preset || "deletion";
    tpeOverlap.value = loc.twinpe_overlap_length ?? 20;
    tpePayload.value = "";
  } else {
    tpeStart.value = "";
    tpeEnd.value = "";
    tpePayload.value = "";
    tpePreset.value = "deletion";
    tpeOverlap.value = "20";
  }
  const stratTissue = document.getElementById("strat-tissue");
  if (stratTissue && stratTissue.options.length) {
    stratTissue.value = inferDefaultTissue(loc);
  }

  const assembly = loc.assembly || "GRCh38";
  const speciesLabel = loc.species_label || loc.species;
  const speciesTag = speciesLabel && speciesLabel !== "Homo sapiens" ? `${speciesLabel} · ` : "";
  banner.textContent = "";
  banner.append(
    el("strong", { textContent: `${loc.gene} (${loc.transcript})` }),
    ` · ${speciesTag}${assembly} `,
    el("code", { textContent: `chr${loc.chromosome}:${loc.genomic_start}-${loc.genomic_end}` }),
    ` · Sibling track: `,
    el("code", { textContent: loc.sibling_repos.join(", ") }),
    el("br"),
    el("span", { textContent: loc.starting_allele_note })
  );
  banner.hidden = false;
  syncModeFields();
  runWorkbench();
  writeHashState();
}

function syncModeFields() {
  const mode = document.getElementById("mode-select").value;
  const isBase = mode === "base_editing";
  const isKo = mode === "knockout_scan";
  const isPrime = mode === "prime_editing";
  const isTwinPe = mode === "twinpe";
  const isAdar = mode === "adar_rna";
  const isProm = mode === "crispri" || mode === "crispra";
  const tpePreset = document.getElementById("tpe-preset-select")?.value || "bxb1_attb_38bp";

  document.getElementById("pos-field").hidden = isKo || isTwinPe;
  document.getElementById("pos-label").textContent = isProm ? "TSS Position (1-based)" : "Target Pos (1-based)";
  document.getElementById("alt-field").hidden = isAdar || isProm || isKo || isTwinPe;
  document.getElementById("frame-field").hidden = isProm || isTwinPe;
  document.getElementById("coding-strand-field").hidden = isProm || isTwinPe;
  document.getElementById("strand-field").hidden = !isProm;
  document.getElementById("pbs-field").hidden = !(isPrime || isTwinPe);
  document.getElementById("rtt-field").hidden = !isPrime;
  document.getElementById("epeg-field").hidden = !(isPrime || isTwinPe);
  document.getElementById("adar-shield-field").hidden = !isAdar;
  document.getElementById("ko-splice-field").hidden = !isKo;
  document.getElementById("twinpe-start-field").hidden = !isTwinPe;
  document.getElementById("twinpe-end-field").hidden = !isTwinPe;
  document.getElementById("twinpe-preset-field").hidden = !isTwinPe;
  document.getElementById("twinpe-payload-field").hidden = !(isTwinPe && tpePreset === "custom");
  document.getElementById("twinpe-overlap-field").hidden = !isTwinPe;
  document.getElementById("editors-fieldset").hidden = isAdar;
}

function getCheckedEditors() {
  return [...document.querySelectorAll('input[name="editor"]:checked')].map((i) => i.value);
}

function renderDnaTrack(sequence, mode, report, candIdx) {
  const track = document.getElementById("dna-track");
  track.textContent = "";
  const cleanSeq = sequence.replace(/\s+/g, "").toUpperCase();
  document.getElementById("seq-len-label").textContent = `${cleanSeq.length} nt`;

  const targetPos = Number(document.getElementById("pos-input").value);
  const targetSet = new Set();
  const bystanderSet = new Set();
  const windowSet = new Set();
  const protoSet = new Set();
  const pamSet = new Set();

  if (mode === "adar_rna" && report) {
    targetSet.add(targetPos);
    for (let p = report.duplex_window_span[0]; p <= report.duplex_window_span[1]; p += 1) protoSet.add(p);
    for (const b of report.bystanders || []) bystanderSet.add(b.position);
  } else if (mode === "knockout_scan" && report) {
    for (const t of report.targets || []) windowSet.add(t.forward_position);
    const sel = report.targets?.[candIdx] || null;
    if (sel) {
      targetSet.add(sel.forward_position);
      for (let p = sel.best_protospacer_forward_span[0]; p <= sel.best_protospacer_forward_span[1]; p += 1) protoSet.add(p);
      for (let p = sel.best_pam_forward_span[0]; p <= sel.best_pam_forward_span[1]; p += 1) pamSet.add(p);
    }
  } else if (mode === "twinpe" && report) {
    const [eStart, eEnd] = report.edit_span_1based || [];
    for (let p = eStart; p <= eEnd; p += 1) windowSet.add(p);
    const pair = report.candidates?.[candIdx] || null;
    if (pair) {
      for (const side of [pair.peg_a, pair.peg_b]) {
        for (let p = side.protospacer_forward_span[0]; p <= side.protospacer_forward_span[1]; p += 1) protoSet.add(p);
        for (let p = side.pam_forward_span[0]; p <= side.pam_forward_span[1]; p += 1) pamSet.add(p);
        targetSet.add(side.nick_forward_position);
      }
    }
  } else {
    targetSet.add(targetPos);
    const cand = report?.candidates?.[candIdx] || null;
    if (cand) {
      for (let p = cand.protospacer_forward_span[0]; p <= cand.protospacer_forward_span[1]; p += 1) protoSet.add(p);
      for (let p = cand.pam_forward_span[0]; p <= cand.pam_forward_span[1]; p += 1) pamSet.add(p);
      if (mode === "base_editing" && cand.editing_window) {
        const [wStart, wEnd] = cand.editing_window;
        const [fStart, fEnd] = cand.protospacer_forward_span;
        for (let w = wStart; w <= wEnd; w += 1) {
          const fwd = cand.strand === "+" ? fStart + (w - 1) : fEnd - (w - 1);
          windowSet.add(fwd);
        }
        for (const b of cand.bystanders || []) bystanderSet.add(b.forward_position);
      }
    }
  }

  // Keep track viewport snappy for 451 bp promoter sequences by showing ±140 nt window around anchor
  const anchorPos = mode === "twinpe" ? Math.round(((report?.edit_span_1based?.[0] || 61) + (report?.edit_span_1based?.[1] || 61)) / 2) : targetPos;
  let viewStart = 1;
  let viewEnd = cleanSeq.length;
  if (cleanSeq.length > 180) {
    viewStart = Math.max(1, anchorPos - 120);
    viewEnd = Math.min(cleanSeq.length, anchorPos + 140);
  }

  for (let pos = viewStart; pos <= viewEnd; pos += 1) {
    const ch = mode === "adar_rna" ? cleanSeq[pos - 1].replace("T", "U") : cleanSeq[pos - 1];
    const classes = ["base-cell"];
    if (protoSet.has(pos)) classes.push("is-proto");
    if (windowSet.has(pos)) classes.push("is-window");
    if (pamSet.has(pos)) classes.push("is-pam");
    if (bystanderSet.has(pos)) classes.push("is-bystander");
    if (targetSet.has(pos)) classes.push("is-target");

    const cell = el(
      "button",
      {
        type: "button",
        className: classes.join(" "),
        title: `Pos ${pos}: ${ch} (click to retarget here)`,
        onClick: () => {
          document.getElementById("pos-input").value = String(pos);
          if (mode === "base_editing") {
            const defaults = { A: "G", G: "A", C: "T", T: "C" };
            if (defaults[ch]) document.getElementById("alt-input").value = defaults[ch];
          }
          runWorkbench();
        },
      },
      [
        el("span", { className: "base-pos", textContent: pos % 5 === 0 || targetSet.has(pos) ? String(pos) : "·" }),
        el("span", { className: "base-char", textContent: ch }),
      ]
    );
    track.append(cell);
  }
}

function tmBadge(value, basis, low, high, preferred) {
  if (value === null || value === undefined) {
    return el("span", { className: "badge tm-badge", textContent: `Tm — (${basis})` });
  }
  const danger = value < low || value > high;
  const preferredText = preferred ? `, pref ${preferred}` : "";
  return el("span", {
    className: `badge tm-badge ${danger ? "is-danger" : ""}`,
    textContent: `Tm ${value.toFixed(1)} °C (${basis}; policy ${low}–${high}${preferredText})`,
  });
}

function aybeChips(context) {
  if (!context) return null;
  const products = context.target_products || {};
  const priors = context.product_priors || {};
  const profile = ["C", "T", "G"].filter((product) => products[product]).map((product) =>
    el("span", {
      className: `aybe-product is-${product.toLowerCase()}`,
      textContent: `${product} ${products[product]}${priors[product] !== undefined ? ` (${Number(priors[product]).toFixed(2)})` : ""}`,
    })
  );
  return el("div", { className: "aybe-chips" }, [
    el("span", {
      className: `aybe-chip aybe-tier is-${context.window_tier || "none"}`,
      textContent: `Window ${context.window_position ?? "—"} · ${context.window_tier || "n/a"}`,
    }),
    el("span", {
      className: `aybe-chip aybe-context is-${context.context_class}`,
      textContent: `Context ${context.centered_trinucleotide} · ${context.context_class}`,
    }),
    context.pam_class_weakness ? el("span", { className: "aybe-chip aybe-pam-weak", textContent: "PAM-class weakness (relaxed PAM)" }) : null,
    el("span", { className: "aybe-product-profile" }, profile),
    el("p", {
      className: `aybe-purity ${context.purity_caution ? "is-caution" : ""}`,
      textContent: context.purity_note,
    }),
  ].filter(Boolean));
}

function renderWorkbenchResults(mode, report) {
  const badge = document.getElementById("results-badge");
  const summary = document.getElementById("analysis-summary");
  const list = document.getElementById("candidate-list");
  summary.textContent = "";
  list.textContent = "";

  if (mode === "adar_rna") {
    badge.className = `badge ${report.preference_tier === "disfavored" ? "warn" : ""}`;
    badge.textContent = `ADAR ${report.triplet_context} · ${report.preference_tier} (${report.preference_score})`;
    summary.append(
      el("span", { textContent: `Triplet (${report.coding_strand || "+"}): ${report.triplet_context}` }),
      el("span", { textContent: `Reversible mRNA A→I(G)` }),
      el("span", {
        textContent: report.shield_bystanders
          ? `Bystanders: ${report.bystander_count} (${report.shielded_bystander_positions.length} A–G shielded)`
          : `Bystander As in duplex: ${report.bystander_count}`,
      })
    );
    if (report.codon_impact) {
      summary.append(
        el("span", {
          textContent: `Codon: ${report.codon_impact.ref_codon} (${report.codon_impact.ref_aa}) → ${report.codon_impact.alt_codon} (${report.codon_impact.alt_aa}) [${report.codon_impact.consequence}]`,
        })
      );
    }
    const guideCard = el("div", { className: "cand-item is-selected" }, [
      el("div", { className: "cand-top" }, [
        el("strong", {
          textContent: report.shield_bystanders && report.shielded_bystander_positions.length
            ? "Bystander-Shielded Antisense arRNA Guide (5'→3', target A–C + bystander A–G)"
            : "Antisense arRNA Guide (5'→3', A–C flip mismatch)",
        }),
        el("span", { className: "badge", textContent: `Tx Window ${report.duplex_window_span[0]}..${report.duplex_window_span[1]}` }),
      ]),
      el("div", { className: "cand-seq", textContent: `Sense mRNA: 5'-${report.sense_window_rna}-3'` }),
      el("div", { className: "cand-seq", textContent: `arRNA (5→3): 5'-${report.arrna_sequence}-3'` }),
      el("div", { className: "cand-meta" }, [
        el("span", { textContent: `Flip C at 0-based arRNA index ${report.arrna_target_index_0based}` }),
        el("span", {
          textContent: report.bystander_count
            ? `Bystanders at tx pos: ${report.bystanders.map((b) => `${b.position} (${b.triplet_context}${b.shielded_with_ag_mismatch ? " A–G shielded" : ""})`).join(", ")}`
            : "Zero bystander adenosines in duplex window",
        }),
      ]),
    ]);
    list.append(guideCard);
    return;
  }

  if (mode === "knockout_scan") {
    const sm = report.summary;
    const targets = report.targets || [];
    badge.className = `badge ${sm.zero_bystander_sites > 0 ? "" : "cbe"}`;
    badge.textContent = `Knockout Scan · ${sm.total_targetable_sites} site${sm.total_targetable_sites === 1 ? "" : "s"}`;
    summary.append(
      el("span", { textContent: `iSTOP nonsense: ${sm.istop_sites}` }),
      el("span", { textContent: `Splice donor/acceptor: ${sm.splice_donor_sites}/${sm.splice_acceptor_sites}` }),
      el("span", { textContent: `Zero-bystander sites: ${sm.zero_bystander_sites}/${sm.total_targetable_sites}` }),
      el("span", { textContent: `Frame: ${report.frame === null ? "splice-only" : report.frame} (${report.coding_strand})` })
    );
    if (!targets.length) {
      list.append(el("p", { className: "muted-note", textContent: "No targetable iSTOP (CAA/CAG/CGA/TGG) or canonical GT/AG splice knockout sites found in this sequence for the selected frame and editors." }));
      return;
    }
    targets.slice(0, 35).forEach((t, idx) => {
      const isSel = idx === STATE.selectedCandidateIdx;
      const item = el("div", {
        className: `cand-item ${isSel ? "is-selected" : ""}`,
        onClick: () => {
          STATE.selectedCandidateIdx = idx;
          renderDnaTrack(document.getElementById("seq-input").value, mode, report, idx);
          renderWorkbenchResults(mode, report);
          renderBenchPanel(mode, report, idx);
          syncOfftargetInputsFromCandidate({ protospacer: t.best_protospacer, pam_pattern: t.best_pam_pattern });
          runOfftargetScan();
        },
      });
      const mechLabel =
        t.mechanism === "istop_nonsense" ? "iSTOP" : t.mechanism === "splice_donor" ? "Splice Donor" : "Splice Acceptor";
      const top = el("div", { className: "cand-top" }, [
        el("strong", { textContent: `pos ${t.forward_position} (${t.ref_base}→${t.alt_base}) · ${t.codon_change}` }),
        el("div", { className: "action-bar" }, [
          el("span", { className: `badge ${t.chemistry === "CBE" ? "cbe" : ""}`, textContent: `${mechLabel} · ${t.chemistry}` }),
          el("span", {
            className: `badge ${t.zero_bystander_candidates > 0 ? "" : "warn"}`,
            textContent: `${t.zero_bystander_candidates}/${t.total_candidates} 0-bys`,
          }),
          t.nmd_escape_caution ? el("span", { className: "badge warn", textContent: "3′ NMD caution" }) : null,
        ]),
      ]);
      const jumpBtn = el("button", {
        type: "button",
        className: "locus-jump-btn",
        textContent: "Inspect in Base Editor →",
        onClick: (ev) => {
          ev.stopPropagation();
          document.getElementById("pos-input").value = String(t.forward_position);
          document.getElementById("alt-input").value = t.alt_base;
          document.getElementById("mode-select").value = "base_editing";
          syncModeFields();
          runWorkbench();
          writeHashState();
        },
      });
      item.append(
        top,
        el("div", { className: "cand-seq", textContent: `Top guide (${t.best_editor}, ${t.best_strand}): 5'-${t.best_protospacer}-3' [${t.best_pam}]` }),
        el("div", { className: "cand-meta" }, [
          el("span", { textContent: `CDS pos: ${(t.cds_fraction * 100).toFixed(0)}%` }),
          el("span", { textContent: `Window pos: ${t.best_window_position}` }),
          t.splice_motif_status ? el("span", { textContent: t.splice_motif_status.replaceAll("_", " ") }) : null,
          jumpBtn,
        ])
      );
      list.append(item);
    });
    return;
  }

  if (mode === "twinpe") {
    const sm = report.summary;
    const pairs = report.candidates || [];
    badge.className = "badge prime";
    badge.textContent = `twinPE (${report.operation.replaceAll("_", " ")}) · ${sm.returned_pairs}/${sm.total_pairs_found} pairs`;
    summary.append(
      el("span", { textContent: `Span: ${report.edit_span_1based[0]}..${report.edit_span_1based[1]} (-${report.deleted_length} / +${report.inserted_length} bp, net ${report.net_length_change >= 0 ? "+" : ""}${report.net_length_change} bp)` }),
      el("span", { textContent: `Warning-free pairs: ${sm.warning_free_pairs}/${sm.total_pairs_found}` }),
      el("span", { textContent: `Nick sites: ${sm.peg_a_nick_sites} (+) × ${sm.peg_b_nick_sites} (-)` })
    );
    if (!pairs.length) {
      list.append(el("p", { className: "muted-note", textContent: "No valid opposing-strand twinPE nick pairs found flanking this span for the checked editors — try checking SpG/SpRY or adjusting Edit Start/End." }));
      return;
    }
    pairs.slice(0, 25).forEach((pair, idx) => {
      const isSel = idx === STATE.selectedCandidateIdx;
      const item = el("button", {
        type: "button",
        className: `cand-item ${isSel ? "is-selected" : ""}`,
        onClick: () => {
          STATE.selectedCandidateIdx = idx;
          renderDnaTrack(document.getElementById("seq-input").value, mode, report, idx);
          renderWorkbenchResults(mode, report);
          renderBenchPanel(mode, report, idx);
          syncOfftargetInputsFromCandidate(pair.peg_a);
          runOfftargetScan();
        },
      });
      const top = el("div", { className: "cand-top" }, [
        el("strong", { textContent: `Pair #${idx + 1}: ${pair.peg_a.editor} (+) + ${pair.peg_b.editor} (-) · Δnick ${pair.inter_nick_distance} bp` }),
        el("span", {
          className: `badge ${pair.warnings.length ? "warn" : ""}`,
          textContent: pair.warnings.length ? `${pair.warnings.length} caution${pair.warnings.length > 1 ? "s" : ""}` : "Clean pair",
        }),
      ]);
      item.append(
        ...[
          top,
          el("div", { className: "cand-seq", textContent: `pegRNA_A (+ nick ${pair.peg_a.nick_forward_position}): ${pair.peg_a.protospacer} [${pair.peg_a.pam}] · PBS ${pair.peg_a.pbs_sequence} | RTT(${pair.peg_a.rtt_length}) ${pair.peg_a.rtt_sequence}` }),
          el("div", { className: "cand-seq", textContent: `pegRNA_B (- nick ${pair.peg_b.nick_forward_position}): ${pair.peg_b.protospacer} [${pair.peg_b.pam}] · PBS ${pair.peg_b.pbs_sequence} | RTT(${pair.peg_b.rtt_length}) ${pair.peg_b.rtt_sequence}` }),
          el("div", { className: "cand-seq" }, [
            el("span", { textContent: `3′-Flap Overlap (${pair.overlap_length} nt, GC ${(pair.overlap_gc_fraction * 100).toFixed(0)}%): ${pair.overlap_sequence} ` }),
            tmBadge(pair.overlap_tm_c, "DNA:DNA", 50, 85, null),
          ]),
          el("div", { className: "cand-meta tm-row" }, [
            el("span", { textContent: `A PBS GC: ${(pair.peg_a.pbs_gc_fraction * 100).toFixed(0)}%` }),
            tmBadge(pair.peg_a.pbs_tm_c, "RNA:DNA", 32, 58, "35–42"),
            el("span", { textContent: `B PBS GC: ${(pair.peg_b.pbs_gc_fraction * 100).toFixed(0)}%` }),
            tmBadge(pair.peg_b.pbs_tm_c, "RNA:DNA", 32, 58, "35–42"),
          ]),
          pair.peg_a.epeg_motif
            ? el("div", {
                className: "cand-meta",
                textContent: `epegRNA (${pair.peg_a.epeg_motif}): Linker A ${pair.peg_a.epeg_linker} (${pair.peg_a.epeg_extension_length} nt) · Linker B ${pair.peg_b.epeg_linker} (${pair.peg_b.epeg_extension_length} nt)`,
              })
            : null,
          pair.warnings.length ? el("div", { className: "cand-meta", textContent: pair.warnings.join(" ") }) : null,
        ].filter(Boolean)
      );
      list.append(item);
    });
    return;
  }

  const cands = report.candidates || [];
  if (mode === "base_editing") {
    badge.className = `badge ${report.chemistry === "CBE" ? "cbe" : report.chemistry === "CGBE" ? "cgbe" : report.chemistry === "AYBE" ? "aybe" : report.chemistry === "transversion" ? "prime" : ""}`;
    badge.textContent = `${report.chemistry} · ${cands.length} candidate${cands.length === 1 ? "" : "s"}`;
    summary.append(
      el("span", { textContent: `Edit: ${report.ref_base}→${report.alt_base} (pos ${report.position})` }),
      el("span", { textContent: `Required strand: ${report.required_strand || "n/a (use Prime)"}` }),
      el("span", { textContent: `Zero-bystander: ${report.summary.zero_bystander_candidates}/${report.summary.total_candidates}` })
    );
    if (report.cgbe_motif) {
      summary.append(
        el("span", {
          textContent: `CGBE motif: ${report.cgbe_motif.triplet} (${report.cgbe_motif.motif_class}) → ${report.cgbe_motif.recommended_editor}`,
        })
      );
    }
    if (report.target_codon_impact) {
      summary.append(
        el("span", {
          textContent: `Codon (${report.target_codon_impact.coding_strand || "+"}): ${report.target_codon_impact.ref_codon}(${report.target_codon_impact.ref_aa})→${report.target_codon_impact.alt_codon}(${report.target_codon_impact.alt_aa}) [${report.target_codon_impact.consequence}]`,
        })
      );
    }
    if (report.aybe_context) {
      summary.append(el("div", { className: "aybe-report-context" }, [
        el("strong", { textContent: "AYBE product context: " }),
        aybeChips(report.aybe_context),
      ]));
    }
  } else if (mode === "prime_editing") {
    badge.className = "badge prime";
    badge.textContent = `Prime (${report.edit_type}) · ${cands.length} pegRNAs`;
    summary.append(
      el("span", { textContent: `Edit: ${report.ref_base}→${report.alt_base || "del"} (pos ${report.position})` }),
      el("span", { textContent: `Warning-free: ${report.summary.warning_free_candidates}/${cands.length}` }),
      el("span", { textContent: `With PE3 nicks: ${report.summary.candidates_with_pe3_nicks}` })
    );
    if (report.target_codon_impact) {
      summary.append(
        el("span", {
          textContent: `Codon (${report.target_codon_impact.coding_strand || "+"}): ${report.target_codon_impact.ref_codon}(${report.target_codon_impact.ref_aa})→${report.target_codon_impact.alt_codon}(${report.target_codon_impact.alt_aa}) [${report.target_codon_impact.consequence}]`,
        })
      );
    }
  } else {
    badge.className = "badge prime";
    badge.textContent = `${mode.toUpperCase()} · ${cands.length} sites (${report.summary.optimal_peak_candidates} optimal peak)`;
    summary.append(
      el("span", { textContent: `TSS pos: ${report.tss_position} (strand ${report.gene_strand})` }),
      el("span", { textContent: `Eligible window: ${report.eligible_window_relative_to_tss[0]}..+${report.eligible_window_relative_to_tss[1]} bp` }),
      el("span", { textContent: `Optimal peak: ${report.optimal_peak_relative_to_tss[0]}..${report.optimal_peak_relative_to_tss[1]} bp` })
    );
  }

  if (!cands.length) {
    const hint =
      mode === "base_editing" && report.chemistry === "AYBE"
        ? "No AYBE (SpCas9-AYBEv3 / SpG-AYBEv3) PAM/window candidates matched the checked editors — check AYBEv3 scaffolds above or switch to Prime Editing."
        : mode === "base_editing" && report.chemistry === "transversion"
          ? "This transversion is outside the checked ABE/CBE/CGBE/AYBE scaffolds — switch Analysis Modality to Prime Editing above!"
          : mode === "base_editing" && report.chemistry === "CGBE"
            ? "No OPTI-CGBE PAM/window candidates matched the checked editors — check OPTI-CGBE scaffolds above or switch to Prime Editing."
            : "No matching PAM/window candidates found for the checked editors in this sequence region.";
    list.append(el("p", { className: "muted-note", textContent: hint }));
    return;
  }

  const displayLimit = mode === "crispri" || mode === "crispra" ? 25 : 40;
  cands.slice(0, displayLimit).forEach((cand, idx) => {
    const isSel = idx === STATE.selectedCandidateIdx;
    const item = el("button", {
      type: "button",
      className: `cand-item ${isSel ? "is-selected" : ""}`,
      onClick: () => {
        STATE.selectedCandidateIdx = idx;
        renderDnaTrack(document.getElementById("seq-input").value, mode, report, idx);
        renderWorkbenchResults(mode, report);
        renderBenchPanel(mode, report, idx);
        syncOfftargetInputsFromCandidate(cand);
      },
    });

    const top = el("div", { className: "cand-top" }, [
      el("strong", { textContent: `${cand.cas_scaffold} (${cand.editor}) · strand ${cand.strand}` }),
    ]);

    if (mode === "base_editing") {
      top.append(
        el("span", {
          className: `badge ${cand.bystander_count > 0 ? "warn" : ""}`,
          textContent: cand.bystander_count === 0 ? "0 bystanders" : `${cand.bystander_count} bystander${cand.bystander_count > 1 ? "s" : ""}`,
        })
      );
      item.append(
        ...[
          top,
          el("div", { className: "cand-seq", textContent: `5'-${cand.protospacer}-3'  [PAM: ${cand.pam}]` }),
          cand.cgbe_motif
            ? el("div", {
                className: "cand-seq",
                textContent: `OPTI-CGBE Motif: ${cand.cgbe_motif.triplet} (${cand.cgbe_motif.motif_class}) · ${cand.cgbe_motif.recommended_editor}`,
              })
            : null,
          cand.aybe_context ? aybeChips(cand.aybe_context) : null,
          el("div", { className: "cand-meta" }, [
            el("span", { textContent: `Target at window pos ${cand.target_window_position} (window ${cand.editing_window[0]}-${cand.editing_window[1]})` }),
            el("span", { textContent: `Span ${cand.protospacer_forward_span[0]}..${cand.protospacer_forward_span[1]}` }),
            cand.bystander_count
              ? el("span", {
                  textContent: `Bystanders: ${cand.bystanders
                    .map((b) => `pos ${b.forward_position} (w${b.window_position}, ${b.forward_change}${b.codon_impact ? ` ${b.codon_impact.consequence}` : ""})`)
                    .join("; ")}`,
                })
              : null,
          ]),
        ].filter(Boolean)
      );
    } else if (mode === "prime_editing") {
      top.append(
        el("span", {
          className: `badge ${cand.warnings.length ? "warn" : ""}`,
          textContent: cand.warnings.length ? `${cand.warnings.length} caution` : "Clean geometry",
        })
      );
      const helpers = cand.silent_helper_mutations || [];
      item.append(
        ...[
          top,
          el("div", { className: "cand-seq", textContent: `Spacer: ${cand.protospacer} [${cand.pam}]  ·  Nick→Edit: +${cand.nick_to_edit_distance} nt` }),
          el("div", { className: "cand-seq", textContent: `PBS(${cand.pbs_length}): ${cand.pbs_sequence}  |  RTT(${cand.rtt_length}): ${cand.rtt_sequence}` }),
          cand.epeg_motif
            ? el("div", {
                className: "cand-seq",
                textContent: `epegRNA (${cand.epeg_motif}): 8-nt Linker ${cand.epeg_linker} (max PBS match ${cand.epeg_linker_pbs_max_match} nt) · Total 3′ ext ${cand.epeg_extension_length} nt${cand.epeg_synthesis_caution ? " [>75 nt synth caution]" : ""}`,
              })
            : null,
          helpers.length
            ? el("div", {
                className: "cand-seq",
                textContent: `Silent PAM/MMR helpers (${helpers.length}): ${helpers
                  .slice(0, 3)
                  .map((h) => {
                    const flags = [h.pam_disrupting ? "PAM" : null, h.mmr_evasion_candidate ? "MMR<=5bp" : null].filter(Boolean).join("+");
                    return `pos ${h.forward_position} ${h.forward_change} ${h.codon} [${flags}]`;
                  })
                  .join(" · ")}`,
              })
            : null,
          el("div", { className: "cand-meta" }, [
            el("span", { textContent: `PBS GC: ${(cand.pbs_gc_fraction * 100).toFixed(0)}%` }),
            tmBadge(cand.pbs_tm_c, "RNA:DNA", 32, 58, "35–42"),
            el("span", { textContent: `PE3 nicks: ${cand.pe3_nick_guides.length}` }),
            cand.warnings.length ? el("span", { textContent: cand.warnings.join(" ") }) : null,
          ]),
        ].filter(Boolean)
      );
    } else {
      top.append(
        el("span", {
          className: `badge ${cand.has_pol3_terminator ? "warn" : cand.in_optimal_peak ? "" : "prime"}`,
          textContent: cand.has_pol3_terminator ? "TTTT Pol III risk" : cand.in_optimal_peak ? "Optimal peak" : `TSS ${cand.distance_from_tss >= 0 ? "+" : ""}${cand.distance_from_tss} bp`,
        })
      );
      item.append(
        top,
        el("div", { className: "cand-seq", textContent: `5'-${cand.protospacer}-3'  [PAM: ${cand.pam}]` }),
        el("div", { className: "cand-meta" }, [
          el("span", { textContent: `TSS offset: ${cand.distance_from_tss >= 0 ? "+" : ""}${cand.distance_from_tss} bp` }),
          el("span", { textContent: `GC: ${(cand.gc_fraction * 100).toFixed(0)}%` }),
          el("span", { textContent: `Span ${cand.protospacer_forward_span[0]}..${cand.protospacer_forward_span[1]}` }),
        ])
      );
    }

    list.append(item);
  });
}

function syncOfftargetInputsFromCandidate(cand) {
  if (!cand) return;
  document.getElementById("ot-spacer-input").value = cand.protospacer;
  document.getElementById("ot-pam-input").value = cand.pam_pattern || "NGG";
}

function runOfftargetScan() {
  const out = document.getElementById("ot-results");
  out.textContent = "";
  const spacer = document.getElementById("ot-spacer-input").value.trim();
  const pam = document.getElementById("ot-pam-input").value.trim() || "NGG";
  const maxMm = Number(document.getElementById("ot-mm-input").value);
  const scoreModel = document.getElementById("ot-score-model").value || "mit";
  const customRef = document.getElementById("ot-custom-ref").value.trim();
  if (!spacer) {
    out.append(el("p", { className: "muted-note", textContent: "Select a candidate guide or paste a 18–25 nt protospacer." }));
    return;
  }
  try {
    const refs = {};
    for (const loc of STATE.bundle.loci) refs[loc.id] = loc.starting_sequence;
    if (customRef) refs.custom_reference = customRef;
    const res = scanOfftargets({ protospacer: spacer, references: refs, pam, maxMismatches: maxMm, scoreModel });
    const summarySpans = [
      el("span", { textContent: `Local Specificity: ${res.summary.local_specificity_score.toFixed(1)}/100` }),
    ];
    if (res.summary.cfd_specificity_score !== undefined) {
      summarySpans.push(el("span", { textContent: `CFD Specificity: ${res.summary.cfd_specificity_score.toFixed(1)}/100` }));
    }
    if (res.cfd_pam_model === "spcas9_wt_ngg_inapplicable") {
      summarySpans.push(el("span", { className: "badge warn", textContent: "CFD PAM weight=1.0 (WT SpCas9 NGG table inapplicable)" }));
    }
    summarySpans.push(
      el("span", { textContent: `Hits: ${res.hits.length} across ${Object.keys(refs).length} window(s)` }),
      el("span", {
        textContent: `Off-target Win 4–8: ${res.summary.offtarget_hits_with_window_a} A / ${res.summary.offtarget_hits_with_window_c} C`,
      })
    );
    out.append(el("div", { className: "summary-strip", style: "margin-bottom: 8px;" }, summarySpans));
    for (const hit of res.hits.slice(0, 20)) {
      const winFlags = [hit.window_4_8_has_a ? "A" : null, hit.window_4_8_has_c ? "C" : null].filter(Boolean).join("+") || "none";
      const tierBadgeClass =
        hit.risk_tier === "high_risk_seed_match" || hit.risk_tier === "low_risk_distal_mismatches"
          ? "warn"
          : hit.risk_tier === "exact_match"
            ? ""
            : "prime";
      out.append(
        el("div", { className: "ot-hit" }, [
          el("div", { className: "cand-top" }, [
            el("strong", { textContent: `${hit.reference} (${hit.strand} ${hit.forward_span[0]}..${hit.forward_span[1]})` }),
            el("span", {
              className: `badge ${tierBadgeClass}`,
              textContent: `${hit.risk_tier} (${hit.total_mismatches} MM, ${hit.seed_mismatches} seed, MIT ${hit.mit_score.toFixed(3)}${hit.cfd_score !== undefined ? `, CFD ${hit.cfd_score.toFixed(3)}` : ""})`,
            }),
          ]),
          el("code", { textContent: `${hit.alignment_vs_spacer} [${hit.pam}] · Win 4–8: ${winFlags}` }),
        ])
      );
    }
  } catch (err) {
    out.append(el("div", { className: "alert-error", textContent: err.message }));
  }
}

function renderStrategyTriage() {
  const sumEl = document.getElementById("strat-summary");
  const optEl = document.getElementById("strat-options");
  if (!sumEl || !optEl) return;
  const sequence = document.getElementById("seq-input").value;
  const position = Number(document.getElementById("pos-input").value);
  const alt = document.getElementById("alt-input").value;
  const frameRaw = document.getElementById("frame-select").value;
  const frame = frameRaw === "" ? null : Number(frameRaw);
  const codingStrand = document.getElementById("coding-strand-select").value || "+";
  const geneStrand = document.getElementById("gene-strand-select").value || "+";
  const mode = document.getElementById("mode-select").value;
  const epegMotif = document.getElementById("epeg-motif-select").value || null;
  const tissue = document.getElementById("strat-tissue").value || "ex_vivo_cells";
  const requireReversible = document.getElementById("strat-rev").checked;
  const tssPosition =
    STATE.activeLocus?.tss_position !== undefined && STATE.activeLocus?.tss_position !== null
      ? STATE.activeLocus.tss_position
      : mode === "crispri" || mode === "crispra"
        ? position
        : null;

  try {
    const res = recommendStrategy({
      sequence,
      position,
      alt,
      frame,
      codingStrand,
      tssPosition,
      geneStrand,
      tissue,
      requireReversible,
      epegMotif,
    });
    STATE.lastStrategy = { tissue, requireReversible, report: res };
    const top = res.ranked_options[0];
    sumEl.className = `strategy-callout ${top.reversibility_conflict || top.top_delivery_tier === "major_barrier" ? "is-warn" : ""}`;
    sumEl.textContent = "";
    sumEl.append(
      el("p", {}, [
        el("strong", { textContent: `Recommended: ${res.recommended_modality_name}` }),
        ` · Top vehicle: ${top.top_delivery_vehicle_name} (${top.top_delivery_tier.replaceAll("_", " ")})`,
      ]),
      el("p", { textContent: `Key bottleneck: ${res.key_bottleneck}` })
    );

    const modToMode = {
      abe: "base_editing",
      cbe: "base_editing",
      cgbe_aybe: "base_editing",
      prime_editing: "prime_editing",
      adar_rna: "adar_rna",
      crispri_epigenetic: "crispri",
    };

    optEl.textContent = "";
    res.ranked_options.forEach((opt, idx) => {
      const targetMode = modToMode[opt.modality] || null;
      const tierCls =
        opt.reversibility_conflict
          ? "badge warn"
          : opt.top_delivery_tier === "established_precedent"
            ? "badge"
            : opt.top_delivery_tier === "preclinical_or_conditional"
              ? "badge prime"
              : "badge cbe";
      const pill = el(
        "button",
        {
          type: "button",
          className: `strat-pill ${idx === 0 ? "is-recommended" : ""} ${opt.reversibility_conflict ? "is-conflict" : ""}`,
          title: targetMode ? `Switch workbench to ${targetMode}` : "Open Delivery Comparator on Tab 2",
          onClick: () => {
            if (targetMode) {
              document.getElementById("mode-select").value = targetMode;
              syncModeFields();
              runWorkbench();
              writeHashState();
            } else if (STATE.activateTabFn) {
              document.getElementById("deliv-modality").value = opt.modality;
              document.getElementById("deliv-tissue").value = tissue;
              document.getElementById("deliv-rev").checked = requireReversible;
              renderDeliveryComparator();
              STATE.activateTabFn(document.getElementById("tab-modalities"), true);
            }
          },
        },
        [
          el("div", { className: "strat-pill-head" }, [
            el("strong", { textContent: `#${idx + 1} ${opt.modality_name.split(" (")[0]}` }),
            el("span", {
              className: tierCls,
              textContent: opt.reversibility_conflict ? "Rev conflict" : opt.top_delivery_tier.replaceAll("_", " "),
            }),
          ]),
          el("div", { className: "strat-pill-meta", textContent: `${opt.top_delivery_vehicle_name} · seq: ${opt.sequence_fit_tier.replaceAll("_", " ")}` }),
          el("div", { className: "strat-pill-meta", textContent: opt.sequence_summary }),
        ]
      );
      optEl.append(pill);
    });
  } catch (err) {
    STATE.lastStrategy = null;
    sumEl.className = "strategy-callout is-warn";
    sumEl.textContent = `Strategy triage unavailable for current inputs: ${err.message}`;
    optEl.textContent = "";
  }
}

function runWorkbench() {
  const errBox = document.getElementById("workbench-error");
  errBox.hidden = true;
  const mode = document.getElementById("mode-select").value;
  const sequence = document.getElementById("seq-input").value;
  const position = Number(document.getElementById("pos-input").value);
  const alt = document.getElementById("alt-input").value;
  const frameRaw = document.getElementById("frame-select").value;
  const frame = frameRaw === "" ? null : Number(frameRaw);
  const codingStrand = document.getElementById("coding-strand-select").value || "+";
  const editors = getCheckedEditors();

  try {
    let report;
    if (mode === "base_editing") {
      report = analyzeSite({ sequence, position, alt, editors: editors.length ? editors : null, frame, codingStrand });
    } else if (mode === "knockout_scan") {
      const includeSpliceMotifs = document.getElementById("ko-splice-check").checked;
      report = scanKnockoutTargets({
        sequence,
        frame,
        codingStrand,
        editors: editors.length ? editors : null,
        includeSpliceMotifs,
      });
    } else if (mode === "prime_editing") {
      const pbsLength = Number(document.getElementById("pbs-input").value);
      const rttOverhang = Number(document.getElementById("rtt-input").value);
      const epegMotif = document.getElementById("epeg-motif-select").value || null;
      report = analyzePrimeSite({
        sequence,
        position,
        alt,
        editors: editors.length ? editors : ["spcas9_ngg", "spg_ngn"],
        pbsLength,
        rttOverhang,
        epegMotif,
        frame,
        codingStrand,
      });
    } else if (mode === "twinpe") {
      const editStart = Number(document.getElementById("tpe-start-input").value);
      const editEnd = Number(document.getElementById("tpe-end-input").value);
      const presetVal = document.getElementById("tpe-preset-select").value;
      const customPayload = document.getElementById("tpe-payload-input").value;
      const pbsLength = Number(document.getElementById("pbs-input").value);
      const overlapLength = Number(document.getElementById("tpe-overlap-input").value);
      const epegMotif = document.getElementById("epeg-motif-select").value || null;
      const payloadPreset = presetVal === "bxb1_attb_38bp" || presetVal === "bxb1_attp_48bp" ? presetVal : null;
      const payload = presetVal === "deletion" ? "" : presetVal === "custom" ? customPayload : "";
      report = analyzeTwinPe({
        sequence,
        editStart,
        editEnd,
        payload,
        payloadPreset,
        editors: editors.length ? editors : ["spcas9_ngg", "spg_ngn"],
        pbsLength,
        overlapLength,
        epegMotif,
      });
    } else if (mode === "adar_rna") {
      const shieldBystanders = document.getElementById("adar-shield-check").checked;
      report = analyzeAdarRna({ sequence, position, duplexHalfWindow: 15, frame, codingStrand, shieldBystanders });
    } else {
      const geneStrand = document.getElementById("gene-strand-select").value;
      report = analyzePromoterCrispriA({ sequence, tssPosition: position, mode, geneStrand, editors: editors.length ? editors : ["spcas9_ngg", "spg_ngn"] });
    }
    STATE.lastReport = report;
    STATE.selectedCandidateIdx = 0;
    renderDnaTrack(sequence, mode, report, 0);
    renderWorkbenchResults(mode, report);
    STATE.benchVector = null;
    renderBenchPanel(mode, report, 0);
    renderStrategyTriage();
    if (mode === "knockout_scan" && report.targets?.length) {
      syncOfftargetInputsFromCandidate({ protospacer: report.targets[0].best_protospacer, pam_pattern: report.targets[0].best_pam_pattern });
      runOfftargetScan();
    } else if (mode === "twinpe" && report.candidates?.length) {
      syncOfftargetInputsFromCandidate(report.candidates[0].peg_a);
      runOfftargetScan();
    } else if (report.candidates?.length) {
      syncOfftargetInputsFromCandidate(report.candidates[0]);
      runOfftargetScan();
    }
  } catch (err) {
    errBox.textContent = err.message;
    errBox.hidden = false;
    renderDnaTrack(sequence, mode, null, 0);
    STATE.benchVector = null;
    renderBenchPanel(mode, null, 0);
  }
}

/* ---------- Bench-ready oligo & primer panel ---------- */
function benchSequence() {
  return document.getElementById("seq-input").value.replace(/\s+/g, "").toUpperCase();
}

function benchSpan(mode, report, candidateIndex) {
  const seq = benchSequence();
  const position = Number(document.getElementById("pos-input").value);
  if (mode === "twinpe") {
    const start = Number(document.getElementById("tpe-start-input").value);
    const end = Number(document.getElementById("tpe-end-input").value);
    if (!Number.isInteger(start) || !Number.isInteger(end)) return null;
    return { editStart: start, editEnd: end, warnings: [] };
  }
  if (mode === "knockout_scan") {
    const target = (report?.targets || [])[candidateIndex];
    if (!target) return null;
    return { editStart: target.forward_position, editEnd: target.forward_position, warnings: [] };
  }
  if (mode === "crispri" || mode === "crispra") {
    if (!Number.isInteger(position)) return null;
    return {
      editStart: Math.max(1, position - 40),
      editEnd: Math.min(seq.length, position + 40),
      warnings: ["Promoter mode: TSS ±40 bp is shown only as a warning-labelled convenience amplicon span."],
    };
  }
  if (!Number.isInteger(position)) return null;
  return { editStart: position, editEnd: position, warnings: [] };
}

function benchDefaultVector(mode) {
  if (mode === "prime_editing" || mode === "twinpe") {
    const motif = document.getElementById("epeg-motif-select").value || null;
    return motif === "tevopreQ1" ? "pU6-tevopreq1-GG-acceptor" : "pU6-pegRNA-GG-acceptor";
  }
  return "pU6-pegRNA-GG-acceptor";
}

function benchGuideConfig(mode, report, candidateIndex, span) {
  if (mode === "adar_rna" || mode === "crispri" || mode === "crispra") return null;
  const position = Number(document.getElementById("pos-input").value);
  const alt = document.getElementById("alt-input").value.trim().toUpperCase();
  if (mode === "knockout_scan") {
    const target = (report?.targets || [])[candidateIndex];
    if (!target) return null;
    return {
      guideType: "sgRNA", vector: "pU6-pegRNA-GG-acceptor",
      targetPosition: target.forward_position, alt: target.alt_base, candidateIndex: 0,
      editStart: null, editEnd: null, includePe3: false,
    };
  }
  if (!(report?.candidates || [])[candidateIndex]) return null;
  if (mode === "base_editing") {
    return {
      guideType: "sgRNA", vector: "pU6-pegRNA-GG-acceptor",
      targetPosition: position, alt, candidateIndex, editStart: null, editEnd: null, includePe3: false,
    };
  }
  const motif = document.getElementById("epeg-motif-select").value || null;
  const guideType = mode === "twinpe" ? "twinPE" : (motif ? "epegRNA" : "pegRNA");
  const vector = motif === "tevopreQ1" ? "pU6-tevopreq1-GG-acceptor" : "pU6-pegRNA-GG-acceptor";
  if (mode === "prime_editing") {
    return {
      guideType, vector, targetPosition: position, alt, candidateIndex,
      editStart: null, editEnd: null, includePe3: true,
    };
  }
  const presetVal = document.getElementById("tpe-preset-select").value;
  const payloadPreset = presetVal === "bxb1_attb_38bp" || presetVal === "bxb1_attp_48bp" ? presetVal : null;
  const payload = presetVal === "deletion" ? "" : presetVal === "custom"
    ? document.getElementById("tpe-payload-input").value.trim().toUpperCase() : "";
  return {
    guideType, vector, editStart: span?.editStart, editEnd: span?.editEnd,
    payload, payloadPreset, candidateIndex, includePe3: true,
  };
}

function benchCsvNumber(value) {
  return typeof value === "number" && Number.isInteger(value) ? `${value}.0` : value;
}

function benchExportDesign(vendor) {
  const guide = STATE.benchDesign;
  const primers = STATE.benchPrimers;
  const guideRoute = guide?.order_route && Object.keys(guide.order_route).length ? guide.order_route : null;
  const route = guideRoute || { vector: "amplicon", enzyme: "-", strategy: "amplicon PCR" };
  return {
    schema_id: "baseevidence-oligo-order/1",
    in_silico_only: true,
    guide,
    primers,
    oligos: [...(guide?.oligos || []), ...(primers?.oligos || [])],
    order_route: route,
    notes: [...(guide?.notes || []), ...(primers?.notes || [])],
    vendor,
  };
}

function benchCsvPayload(vendor) {
  const design = benchExportDesign(vendor);
  const route = design.order_route;
  const vector = route.vector || design.vector_profile?.name || "unknown-vector";
  const enzyme = route.enzyme || "unknown-enzyme";
  const routeNote = `vendor=${vendor}; vector=${vector}; enzyme=${enzyme}; route=${route.strategy || "in-silico"}`;
  const rows = design.oligos.map((item) => {
    const combined = `${item.notes || ""}; ${routeNote}`.replace(/^[; ]+|[; ]+$/g, "");
    const sequence = item.role === "synthetic_rna" ? item.sequence_rna_5to3 : item.sequence_5to3;
    return [
      item.name, sequence, item.scale, item.purification, item.role,
      item.length_nt, benchCsvNumber(item.tm_c), benchCsvNumber(item.gc_pct), combined,
    ];
  });
  const text = formatOligoOrderCsv(design);
  return { design, rows, text };
}

function benchTsv() {
  const design = benchExportDesign("TSV");
  const lines = [OLIGO_CSV_COLUMNS.join("\t")];
  for (const item of design.oligos) {
    const sequence = item.role === "synthetic_rna" ? item.sequence_rna_5to3 : item.sequence_5to3;
    const route = design.order_route;
    const routeNote = `vendor=TSV; vector=${route.vector}; enzyme=${route.enzyme}; route=${route.strategy}`;
    lines.push([
      item.name, sequence, item.scale, item.purification, item.role,
      item.length_nt, item.tm_c, item.gc_pct, `${item.notes || ""}; ${routeNote}`,
    ].map((v) => String(v ?? "").replace(/[\t\r\n]+/g, " ")).join("\t"));
  }
  return lines.join("\n");
}

function benchCliCommand() {
  const locus = document.getElementById("locus-select").value;
  const seq = benchSequence();
  const guideType = STATE.benchGuideType;
  const primerOnly = !guideType;
  const parts = ["basehub design-oligos"];
  if (locus) parts.push(`--locus ${locus}`);
  else parts.push(`--sequence ${seq}`);
  parts.push("--mode", primerOnly ? "primer" : "all");
  let emittedSpan = false;
  if (guideType) {
    parts.push("--guide-type", guideType);
    parts.push("--candidate-index", String(STATE.benchCandidateIndex));
    const vector = STATE.bundle.oligo_vector_profiles.vectors[STATE.benchVector || ""];
    if (vector?.addgene_id) parts.push("--vector", vector.addgene_id);
    else if (vector?.cloning_enzyme) parts.push("--cloning-enzyme", vector.cloning_enzyme);
    const locusObj = locus ? (STATE.bundle?.loci || []).find((item) => item.id === locus) : null;
    const posStr = document.getElementById("pos-input").value;
    const altStr = document.getElementById("alt-input").value.trim().toUpperCase();
    const locusPosAltDiffers = Boolean(
      locusObj && (String(locusObj.position ?? "") !== posStr || String(locusObj.target_alt ?? "").toUpperCase() !== altStr)
    );
    if (guideType === "sgRNA" || ((guideType === "pegRNA" || guideType === "epegRNA") && (!locus || locusPosAltDiffers))) {
      parts.push("--position", posStr);
      parts.push("--alt", altStr);
    }
    if (guideType === "twinPE") {
      parts.push("--edit-start", document.getElementById("tpe-start-input").value);
      parts.push("--edit-end", document.getElementById("tpe-end-input").value);
      emittedSpan = true;
      const preset = document.getElementById("tpe-preset-select").value;
      if (preset === "bxb1_attb_38bp" || preset === "bxb1_attp_48bp") parts.push("--payload-preset", preset);
      else if (preset === "custom") parts.push("--payload", document.getElementById("tpe-payload-input").value.trim().toUpperCase());
    }
    const pbsValue = document.getElementById("pbs-input").value;
    const rttValue = document.getElementById("rtt-input").value;
    const overlapValue = document.getElementById("tpe-overlap-input").value;
    const motifValue = document.getElementById("epeg-motif-select").value;
    if (guideType !== "sgRNA" && pbsValue !== "13") parts.push("--pbs-length", pbsValue);
    if ((guideType === "pegRNA" || guideType === "epegRNA") && rttValue !== "10") {
      parts.push("--rtt-overhang", rttValue);
    }
    if (guideType === "twinPE" && overlapValue !== "20") parts.push("--overlap-length", overlapValue);
    if ((guideType === "epegRNA" || guideType === "twinPE") && motifValue && motifValue !== "none") {
      if (guideType !== "twinPE" || motifValue !== "tevopreQ1") {
        parts.push("--epeg-motif", motifValue);
      }
    }
    if (STATE.benchDesign?.pe3_guides || StatePe3Wanted()) parts.push("--include-pe3");
  }
  const span = STATE.benchSpan;
  if (span && !emittedSpan) parts.push("--edit-start", String(span.editStart), "--edit-end", String(span.editEnd));
  return parts.join(" ");
}

function StatePe3Wanted() {
  return STATE.benchMode === "prime_editing" || STATE.benchMode === "twinpe";
}

function ensureBenchVectorNote(vectorSelect) {
  let note = document.getElementById("bench-vector-access-note");
  if (!note) {
    note = el("p", { id: "bench-vector-access-note", className: "muted-note bench-vector-access-note" });
    vectorSelect.insertAdjacentElement("afterend", note);
  }
  return note;
}

function renderBenchVectorAccessNote(vectorSelect, profiles) {
  const note = ensureBenchVectorNote(vectorSelect);
  const vector = profiles?.vectors?.[vectorSelect.value] || null;
  if (!vector) {
    note.textContent = "";
    note.hidden = true;
    return;
  }
  const verified = Boolean(vector.sequence_canonical_sha256);
  const lines = [];
  if (vector.sequence_access_date) lines.push(`Sequence access date: ${vector.sequence_access_date}.`);
  if (vector.excised_stuffer_bp) lines.push(`Excised BsaI stuffer: -${vector.excised_stuffer_bp} bp.`);
  if (vector.access_note) lines.push(vector.access_note);
  if (!vector.sequence_access_date && !vector.access_note) {
    lines.push(`No sequence-level access record for this profile. ${profiles.access_note}`);
  }
  note.textContent = "";
  note.append(
    el("span", {
      className: `badge ${verified ? "verified" : "protocol-only"}`,
      textContent: verified ? "Sequence-verified (SHA-256 pinned)" : "Protocol-only (Addgene sequence login-gated)",
    }),
    " ",
    lines.join(" ")
  );
  note.hidden = false;
}

function renderBenchPanel(mode, report, candidateIndex = 0) {
  const errLine = document.getElementById("bench-error-line");
  const summary = document.getElementById("bench-summary");
  const warningsBox = document.getElementById("bench-warnings");
  const tbody = document.getElementById("bench-tbody");
  const vectorSelect = document.getElementById("bench-vector");
  if (!errLine || !summary || !tbody || !vectorSelect) return;

  STATE.benchDesign = null;
  STATE.benchPrimers = null;
  STATE.benchGuideType = null;
  STATE.benchMode = mode;
  STATE.benchCandidateIndex = candidateIndex;
  STATE.benchSpan = null;
  errLine.textContent = "";
  errLine.hidden = true;
  summary.textContent = "";
  warningsBox.textContent = "";
  tbody.textContent = "";
  vectorSelect.textContent = "";
  const vectorNote = ensureBenchVectorNote(vectorSelect);
  vectorNote.textContent = "";
  vectorNote.hidden = true;

  const profiles = STATE.bundle?.oligo_vector_profiles;
  if (!profiles) {
    errLine.textContent = "Bundled vector profiles are unavailable.";
    errLine.hidden = false;
    return;
  }
  const sequence = benchSequence();
  const span = benchSpan(mode, report, candidateIndex);
  STATE.benchSpan = span;
  const warnings = span ? [...span.warnings] : [];
  let guideError = null;
  let primerError = null;

  const config = benchGuideConfig(mode, report, candidateIndex, span);
  const selectedMotif = document.getElementById("epeg-motif-select").value || null;
  const validVectors = Object.entries(profiles.vectors)
    .filter(([, vector]) => {
      if (!OLIGO_ENZYMES.includes(vector.cloning_enzyme)) return false;
      if (!config) return true;
      if (config.guideType === "sgRNA") return vector.addgene_id !== "174038";
      if (vector.cloning_enzyme !== "BsaI") return false;
      if ((config.guideType === "epegRNA" || config.guideType === "twinPE") && selectedMotif === "mpknot") {
        return vector.addgene_id !== "174038";
      }
      return true;
    })
    .map(([name]) => name);
  for (const name of validVectors) {
    const vector = profiles.vectors[name];
    const verifiedTag = vector.sequence_canonical_sha256 ? "✓ seq-verified" : "⚠ protocol-only";
    vectorSelect.append(el("option", { value: name, textContent: `${name} (#${vector.addgene_id}, ${vector.cloning_enzyme} · ${verifiedTag})` }));
  }

  let guideDesign = null;
  if (config) {
    const fallbackVector = validVectors.includes(config.vector) ? config.vector : (validVectors[0] || benchDefaultVector(mode));
    const chosen = STATE.benchVector && validVectors.includes(STATE.benchVector) ? STATE.benchVector : fallbackVector;
    config.vector = chosen;
    vectorSelect.value = chosen;
    vectorSelect.disabled = false;
    renderBenchVectorAccessNote(vectorSelect, profiles);
    try {
      guideDesign = designGuideOligos({
        sequence,
        guideType: config.guideType,
        vectorProfile: config.vector,
        profiles,
        targetPosition: config.targetPosition,
        alt: config.alt,
        editStart: config.editStart,
        editEnd: config.editEnd,
        payload: config.payload || "",
        payloadPreset: config.payloadPreset || null,
        frame: document.getElementById("frame-select").value === ""
          ? null : Number(document.getElementById("frame-select").value),
        codingStrand: document.getElementById("coding-strand-select").value || "+",
        editors: getCheckedEditors(),
        candidateIndex: config.candidateIndex,
        includePe3: config.includePe3,
        pbsLength: Number(document.getElementById("pbs-input").value),
        rttOverhang: Number(document.getElementById("rtt-input").value),
        overlapLength: Number(document.getElementById("tpe-overlap-input").value),
        epegMotif: document.getElementById("epeg-motif-select").value || null,
      });
      STATE.benchDesign = guideDesign;
      STATE.benchGuideType = config.guideType;
      STATE.benchVector = config.vector;
      warnings.push(...(guideDesign.warnings || []));
    } catch (err) {
      guideError = err.message;
    }
  } else {
    vectorSelect.disabled = true;
    vectorSelect.append(el("option", { value: "", textContent: "Primers only for this mode" }));
  }

  let primers = null;
  if (span) {
    try {
      primers = designAmpliconPrimers({
        sequence, editStart: span.editStart, editEnd: span.editEnd,
      });
      STATE.benchPrimers = primers;
      warnings.push(...(primers.warnings || []));
    } catch (err) {
      primerError = err.message;
    }
  }

  const guideOligos = guideDesign?.oligos || [];
  const primerOligos = primers?.oligos || [];
  const oligos = [...guideOligos, ...primerOligos];
  // twinPE nests each side's assembly under ligation.inserts[].ligation; other guide
  // types carry the assembly directly on ligation. Normalize before summarizing so a
  // verified paired-flap round-trip is never mislabeled as failed.
  const ligationAssemblies = guideDesign?.ligation
    ? (guideDesign.ligation.inserts
      ? guideDesign.ligation.inserts.map((item) => item.ligation || item)
      : [guideDesign.ligation])
    : [];
  const junctions = ligationAssemblies.reduce((n, item) => n + (item.junction_count || 0), 0);
  const roundTrip = guideDesign?.ligation
    ? ligationAssemblies.length > 0 && ligationAssemblies.every((item) => item.reconstruction_round_trip)
    : null;
  const vectorName = guideDesign?.vector_profile?.name || null;
  const vector = vectorName ? profiles.vectors[vectorName] : null;
  const primerPairs = primers?.pairs?.length || 0;
  const compact = primers?.compact_window_mode ? "yes (auto/requested)" : "no";

  summary.append(
    el("p", { className: "bench-in-silico-note", textContent: "In-silico bench order only — confirm vector maps, junctions, and primers before ordering." }),
    el("p", {}, [
      el("strong", { textContent: guideDesign ? "Guide route: " : "Primer-only route: " }),
      guideDesign
        ? `${guideDesign.guide_type} into ${vectorName} (#${vector?.addgene_id}, ${vector?.cloning_enzyme})`
        : "amplicon primers from the current edit span",
    ]),
    el("p", {
      textContent: `Guide rows: ${guideOligos.length} · Primer pairs: ${primerPairs} · Ligation junctions: ${junctions}` +
        ` · Round-trip: ${roundTrip === null ? "n/a" : roundTrip ? "verified" : "failed"} · Compact primer window: ${compact}`,
    }),
  );
  if (vector) {
    summary.append(el("p", {
      className: "bench-vector-line",
      textContent: `Vector #${vector.addgene_id} · enzyme ${vector.cloning_enzyme} · scaffold ${profiles.scaffold.length_nt} nt · ligation provenance recorded per junction.`,
    }));
  }

  if (guideError) {
    errLine.textContent = `Guide design: ${guideError}`;
    errLine.hidden = false;
  }
  if (primerError) {
    errLine.textContent = `${errLine.textContent}${errLine.textContent ? " · " : ""}Primer design: ${primerError}`;
    errLine.hidden = false;
  }

  warningsBox.append(
    el("p", { className: "muted-note", textContent: warnings.length ? "Design warnings:" : "No design warnings." }),
    ...warnings.map((warning) => el("p", { className: "bench-warning", textContent: warning })),
  );

  for (const item of oligos) {
    const sequenceCell = item.role === "synthetic_rna" ? item.sequence_rna_5to3 : item.sequence_5to3;
    const notes = item.notes || "";
    tbody.append(el("tr", {}, [
      el("th", { scope: "row", textContent: item.name }),
      el("td", {}, [el("code", { className: "bench-seq", textContent: sequenceCell })]),
      el("td", { textContent: item.role }),
      el("td", { textContent: String(item.length_nt) }),
      el("td", { textContent: item.tm_c === null || item.tm_c === undefined ? "—" : String(item.tm_c) }),
      el("td", { textContent: item.gc_pct === null || item.gc_pct === undefined ? "—" : String(item.gc_pct) }),
      el("td", {}, [el("span", { className: item.purification === "PAGE_5Phos" ? "badge warn" : "badge", textContent: item.purification })]),
      el("td", { className: "bench-notes", textContent: notes }),
    ]));
  }
  if (!oligos.length) {
    tbody.append(el("tr", {}, [
      el("td", { colSpan: "8", className: "muted-note", textContent: "No guide rows available for this candidate; primer rows are shown when the span permits." }),
    ]));
  }
}

/* ---------- Panel 2: Modality Matrix & Delivery Comparator ---------- */
function populateDeliverySelects() {
  const modSel = document.getElementById("deliv-modality");
  const tisSel = document.getElementById("deliv-tissue");
  const stratTisSel = document.getElementById("strat-tissue");
  const batchTisSel = document.getElementById("batch-tissue");
  modSel.textContent = "";
  tisSel.textContent = "";
  if (stratTisSel) stratTisSel.textContent = "";
  if (batchTisSel) {
    batchTisSel.textContent = "";
    batchTisSel.append(el("option", { value: "", textContent: "Auto-infer per locus (or ex vivo)" }));
  }
  for (const [id, m] of Object.entries(DELIVERY_MODALITIES)) {
    modSel.append(el("option", { value: id, textContent: `${m.name} (~${m.payload_kb} kb)` }));
  }
  for (const [id, t] of Object.entries(DELIVERY_TISSUES)) {
    tisSel.append(el("option", { value: id, textContent: t.name }));
    if (stratTisSel) stratTisSel.append(el("option", { value: id, textContent: t.name }));
    if (batchTisSel) batchTisSel.append(el("option", { value: id, textContent: t.name }));
  }
  modSel.value = "abe";
  tisSel.value = "liver";
  if (stratTisSel) stratTisSel.value = "ex_vivo_cells";
  if (batchTisSel) batchTisSel.value = "";
}

function renderDeliveryComparator() {
  const modality = document.getElementById("deliv-modality").value;
  const tissue = document.getElementById("deliv-tissue").value;
  const requireReversible = document.getElementById("deliv-rev").checked;
  const res = compareDelivery({ modality, tissue, requireReversible });
  STATE.lastDelivery = { modality, tissue, requireReversible, report: res };

  const banner = document.getElementById("deliv-banner");
  banner.className = `strategy-callout ${res.reversibility_conflict ? "is-warn" : ""}`;
  banner.textContent = "";
  banner.append(
    el("p", {
      textContent: `${res.reversibility_conflict ? "Reversibility conflict: " : ""}${res.reversibility_note} Single-AAV (<=4.7 kb): ${res.summary.fits_single_aav ? "Fits" : "Exceeds 4.7 kb limit"}.`,
    }),
    el("p", { textContent: `Tissue barrier: ${res.tissue_barrier_note}` })
  );

  const grid = document.getElementById("deliv-routes");
  grid.textContent = "";
  const tierLabels = {
    established_precedent: ["Established precedent", "badge"],
    preclinical_or_conditional: ["Preclinical / conditional", "badge prime"],
    major_barrier: ["Major barrier", "badge cbe"],
    incompatible: ["Incompatible", "badge warn"],
  };
  for (const r of res.routes) {
    const [tLabel, tCls] = tierLabels[r.feasibility_tier] || [r.feasibility_tier, "badge"];
    const cardCls =
      r.feasibility_tier === "established_precedent"
        ? "delivery-card tier-established"
        : r.feasibility_tier === "incompatible"
          ? "delivery-card tier-incompatible"
          : "delivery-card";
    grid.append(
      el("article", { className: cardCls }, [
        el("div", { className: "mod-head" }, [
          el("strong", { textContent: r.vehicle_name }),
          el("span", { className: tCls, textContent: tLabel }),
        ]),
        el("div", { className: "mod-meta-row" }, [
          el("span", { className: "mini-tag", textContent: `Size: ${r.particle_size_nm}` }),
          el("span", { className: "mini-tag", textContent: `Packaging: ${r.packaging_status.replaceAll("_", " ")}` }),
          el("span", { className: "mini-tag", textContent: `Exposure: ${r.exposure_window.replaceAll("_", " ")}` }),
        ]),
        el("p", { className: "muted-note", textContent: r.rationale }),
        r.cited_study_ids.length
          ? el("div", { className: "muted-note", textContent: `Catalog precedents: ${r.cited_study_ids.join(", ")}` })
          : null,
      ])
    );
  }
}

function renderModalities() {
  const goal = document.getElementById("mod-goal").value;
  const rev = document.getElementById("mod-rev").value;
  const delivery = document.getElementById("mod-delivery").value;
  const container = document.getElementById("modality-cards");
  container.textContent = "";

  const matches = STATE.bundle.modalities.filter((m) => {
    if (goal !== "all" && !m.edit_types.includes(goal)) return false;
    if (rev === "reversible" && !m.reversible) return false;
    if (rev === "permanent" && m.reversible) return false;
    if (delivery !== "all" && !m.delivery_fit.includes(delivery)) return false;
    return true;
  });

  if (!matches.length) {
    container.append(el("p", { className: "muted-note", textContent: "No modalities match that combination of filters." }));
    return;
  }

  for (const m of matches) {
    container.append(
      el("article", { className: "mod-card" }, [
        el("div", { className: "mod-head" }, [
          el("h3", { className: "card-title", textContent: m.name }),
          el("span", { className: `badge ${m.reversible ? "" : "prime"}`, textContent: m.reversible ? "Reversible" : "Permanent DNA" }),
        ]),
        el("div", { className: "mod-meta-row" }, [
          el("span", { className: "mini-tag", textContent: `DSB: ${m.dsb_risk}` }),
          el("span", { className: "mini-tag", textContent: `Payload ~${m.payload_kb} kb` }),
          el("span", { className: "mini-tag", textContent: m.changes.join(", ") }),
        ]),
        el("p", { className: "muted-note", textContent: m.summary }),
        el("p", { className: "muted-note" }, [el("strong", { textContent: "Trade-off: " }), m.key_tradeoff]),
        el("p", { className: "muted-note" }, [
          "Primary reference: ",
          m.pubmed_url
            ? el("a", { className: "study-link", href: m.pubmed_url, target: "_blank", rel: "noopener noreferrer", textContent: m.reference })
            : m.reference,
        ]),
      ])
    );
  }
}

/* ---------- Panel 3: Delivery & Mosaicism Simulator ---------- */
function renderMosaicism() {
  const d = Number(document.getElementById("sim-delivery").value) / 100;
  const p = Number(document.getElementById("sim-edit").value) / 100;
  const q = Number(document.getElementById("sim-purity").value) / 100;
  const ploidy = Number(document.getElementById("sim-ploidy").value);

  document.getElementById("sim-delivery-out").textContent = `${Math.round(d * 100)}%`;
  document.getElementById("sim-edit-out").textContent = `${Math.round(p * 100)}%`;
  document.getElementById("sim-purity-out").textContent = `${Math.round(q * 100)}%`;

  const res = simulateMosaicism({ deliveryFraction: d, perAlleleEditProb: p, bystanderFreeProb: q, ploidy, totalCells: 1000 });
  STATE.lastMosaicism = { d, p, q, ploidy, report: res };
  const bm = res.bulk_metrics;
  const cf = res.cell_fractions;

  const metrics = document.getElementById("sim-metrics");
  metrics.textContent = "";
  const cards = [
    ["Bulk NGS Allele %", `${(bm.bulk_ngs_allele_fraction * 100).toFixed(1)}%`],
    ["Cells w/ ≥1 Edited Allele", `${(bm.any_edited_cell_fraction * 100).toFixed(1)}%`],
    ["Clean Biallelic / Homozygous", `${(cf.homozygous_intended_only * 100).toFixed(1)}%`],
    ["Clean Heterozygous Only", `${(cf.heterozygous_intended_only * 100).toFixed(1)}%`],
    ["Cells Carrying Bystander", `${(cf.edited_with_bystander * 100).toFixed(1)}%`],
    ["Cell-to-Allele Ratio", bm.allele_to_cell_ratio !== null ? `${bm.allele_to_cell_ratio.toFixed(2)}×` : "n/a"],
  ];
  for (const [k, v] of cards) {
    metrics.append(el("div", { className: "metric-box" }, [el("dt", { textContent: k }), el("dd", { textContent: v })]));
  }

  const profileBadge = document.getElementById("sim-profile-badge");
  profileBadge.textContent = res.mosaicism_profile.replaceAll("_", " ");
  profileBadge.className = `badge ${res.mosaicism_profile === "mosaic_patchwork" ? "warn" : ""}`;
  document.getElementById("sim-profile-note").textContent =
    `Out of 1,000 target cells: ${res.expected_cell_counts.homozygous_intended_only} homozygous clean, ${res.expected_cell_counts.heterozygous_intended_only} heterozygous clean, ${res.expected_cell_counts.edited_with_bystander} bystander-bearing, ${res.expected_cell_counts.unedited} unedited.`;

  // Render crisp 10x10 SVG waffle chart
  const colors = {
    homozygous_intended_only: "var(--accent)",
    heterozygous_intended_only: "var(--pam)",
    edited_with_bystander: "var(--bystander)",
    unedited: "var(--border)",
  };
  const svgNS = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(svgNS, "svg");
  svg.setAttribute("viewBox", "0 0 220 220");
  svg.setAttribute("class", "waffle-svg");
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", `100-cell tissue patch: ${res.grid_100_counts.homozygous_intended_only} homozygous clean, ${res.grid_100_counts.heterozygous_intended_only} heterozygous clean, ${res.grid_100_counts.edited_with_bystander} bystander, ${res.grid_100_counts.unedited} unedited`);

  res.grid_100_cells.forEach((state, i) => {
    const row = Math.floor(i / 10);
    const col = i % 10;
    const rect = document.createElementNS(svgNS, "rect");
    rect.setAttribute("x", String(6 + col * 21));
    rect.setAttribute("y", String(6 + row * 21));
    rect.setAttribute("width", "18");
    rect.setAttribute("height", "18");
    rect.setAttribute("rx", "4");
    rect.setAttribute("fill", colors[state]);
    svg.append(rect);
  });

  const wrap = document.getElementById("waffle-wrap");
  wrap.textContent = "";
  wrap.append(svg);

  const leg = document.getElementById("waffle-legend");
  leg.textContent = "";
  const labels = [
    ["homozygous_intended_only", "Homozygous intended-only", colors.homozygous_intended_only],
    ["heterozygous_intended_only", "Heterozygous intended-only", colors.heterozygous_intended_only],
    ["edited_with_bystander", "Edited w/ bystander", colors.edited_with_bystander],
    ["unedited", "Unedited cell", colors.unedited],
  ];
  for (const [key, label, color] of labels) {
    const dot = el("i", { className: "swatch" });
    dot.style.background = color;
    dot.style.borderColor = color;
    leg.append(el("li", {}, [dot, `${label}: ${res.grid_100_counts[key]}%`]));
  }
}

function renderMultiplex() {
  const k = Number(document.getElementById("mpx-k").value);
  const eff = Number(document.getElementById("mpx-eff").value) / 100;
  const purity = Number(document.getElementById("mpx-purity").value) / 100;
  const confidence = Number(document.getElementById("mpx-conf").value);
  const ploidy = Number(document.getElementById("mpx-ploidy").value);

  document.getElementById("mpx-k-out").textContent = `${k} ${k === 1 ? "locus" : "loci"}`;
  document.getElementById("mpx-eff-out").textContent = `${Math.round(eff * 100)}%`;
  document.getElementById("mpx-purity-out").textContent = `${Math.round(purity * 100)}%`;

  const res = simulateMultiplex({
    lociCount: k,
    perLocusCellEfficiency: eff,
    purityPerLocus: purity,
    confidence,
    ploidy,
  });
  STATE.lastMultiplex = { k, eff, purity, confidence, ploidy, report: res };

  const ym = res.yield_metrics;
  const dsb = res.dsb_translocation_comparison;
  const metrics = document.getElementById("mpx-metrics");
  metrics.textContent = "";
  const cards = [
    ["Joint Clean Cell Yield", `${(ym.joint_all_loci_clean_fraction * 100).toFixed(2)}%`],
    [`Clones for ${Math.round(confidence * 100)}% Hit`, ym.clones_needed_for_confidence !== null ? `${ym.clones_needed_for_confidence}` : "∞"],
    ["Cas9 Simultaneous DSBs", `${dsb.cas9_nuclease_simultaneous_dsbs} (vs 0 BE)`],
    ["Cas9 Translocation Pairs", `${dsb.cas9_nuclease_pairwise_rearrangement_pairs} pairs`],
  ];
  for (const [label, val] of cards) {
    metrics.append(el("div", { className: "metric-box" }, [el("dt", { textContent: label }), el("dd", { textContent: val })]));
  }

  const callout = document.getElementById("mpx-callout");
  callout.textContent = "";
  callout.append(
    el("p", { textContent: res.strategy_note }),
    el("p", { textContent: dsb.summary })
  );
}

/* ---------- URL Hash Deep-Linking, CLI Copy & JSON Export ---------- */
function writeHashState() {
  if (STATE.suppressHashWrite || !STATE.bundle) return;
  const params = new URLSearchParams();
  params.set("tab", STATE.activeTabKey || "workbench");
  if (STATE.activeTabKey === "workbench") {
    const locusId = document.getElementById("locus-select").value;
    const mode = document.getElementById("mode-select").value;
    if (locusId) params.set("locus", locusId);
    if (mode) params.set("mode", mode);
  }
  const nextHash = `#${params.toString()}`;
  if (window.location.hash !== nextHash) {
    try {
      window.history.replaceState(null, "", nextHash);
    } catch (_) {}
  }
}

function applyHashState(activateTab) {
  const raw = window.location.hash.replace(/^#/, "");
  if (!raw) return false;
  const params = new URLSearchParams(raw);
  const tabKey = params.get("tab");
  const locusId = params.get("locus");
  const mode = params.get("mode");
  STATE.suppressHashWrite = true;
  try {
    let loadedLocus = false;
    if (locusId && STATE.bundle.loci.some((l) => l.id === locusId)) {
      loadLocusIntoWorkbench(locusId);
      loadedLocus = true;
    }
    if (mode && ["base_editing", "knockout_scan", "prime_editing", "twinpe", "adar_rna", "crispri", "crispra"].includes(mode)) {
      document.getElementById("mode-select").value = mode;
      syncModeFields();
      runWorkbench();
    }
    if (tabKey) {
      const targetTab = document.querySelector(`[role="tab"][data-tab-key="${tabKey}"]`);
      if (targetTab) activateTab(targetTab, false);
    }
    return loadedLocus;
  } finally {
    STATE.suppressHashWrite = false;
  }
}

function buildWorkbenchCliCommand() {
  const mode = document.getElementById("mode-select").value;
  const locusId = document.getElementById("locus-select").value;
  const seq = document.getElementById("seq-input").value.replace(/\s+/g, "").toUpperCase();
  const pos = document.getElementById("pos-input").value;
  const alt = document.getElementById("alt-input").value.trim().toUpperCase();
  const frame = document.getElementById("frame-select").value;
  const codingStrand = document.getElementById("coding-strand-select").value;
  const geneStrand = document.getElementById("gene-strand-select").value;

  if (mode === "base_editing") {
    const parts = ["basehub analyze-site"];
    if (locusId) {
      parts.push(`--locus ${locusId}`);
    } else {
      parts.push(`--sequence ${seq}`, `--position ${pos}`, `--alt ${alt}`);
      if (frame !== "") parts.push(`--frame ${frame}`, `--coding-strand ${codingStrand}`);
    }
    return parts.join(" ");
  }
  if (mode === "knockout_scan") {
    const noSplice = !document.getElementById("ko-splice-check").checked;
    const parts = locusId ? [`basehub scan-knockout --locus ${locusId}`] : [`basehub scan-knockout --sequence ${seq}`];
    if (!locusId && frame !== "") parts.push(`--frame ${frame}`, `--coding-strand ${codingStrand}`);
    if (noSplice) parts.push("--no-splice");
    return parts.join(" ");
  }
  if (mode === "twinpe") {
    const editStart = document.getElementById("tpe-start-input").value;
    const editEnd = document.getElementById("tpe-end-input").value;
    const presetVal = document.getElementById("tpe-preset-select").value;
    const customPayload = document.getElementById("tpe-payload-input").value.trim().toUpperCase();
    const overlap = document.getElementById("tpe-overlap-input").value;
    const epeg = document.getElementById("epeg-motif-select").value || "none";
    const parts = locusId
      ? [`basehub analyze-twinpe --locus ${locusId}`]
      : [`basehub analyze-twinpe --sequence ${seq}`];
    parts.push(`--edit-start ${editStart}`, `--edit-end ${editEnd}`);
    if (presetVal === "bxb1_attb_38bp" || presetVal === "bxb1_attp_48bp") parts.push(`--payload-preset ${presetVal}`);
    else if (presetVal === "custom" && customPayload) parts.push(`--payload ${customPayload}`);
    parts.push(`--overlap-length ${overlap}`, `--epeg-motif ${epeg}`);
    return parts.join(" ");
  }
  if (mode === "prime_editing") {
    const pbs = document.getElementById("pbs-input").value;
    const rtt = document.getElementById("rtt-input").value;
    const epeg = document.getElementById("epeg-motif-select").value;
    const parts = locusId
      ? [`basehub analyze-prime --locus ${locusId}`]
      : [`basehub analyze-prime --sequence ${seq} --position ${pos} --alt ${alt}`];
    if (!locusId && frame !== "") parts.push(`--frame ${frame}`, `--coding-strand ${codingStrand}`);
    parts.push(`--pbs-length ${pbs}`, `--rtt-overhang ${rtt}`);
    if (epeg) parts.push(`--epeg-motif ${epeg}`);
    return parts.join(" ");
  }
  if (mode === "adar_rna") {
    const shield = document.getElementById("adar-shield-check").checked;
    const parts = locusId
      ? [`basehub analyze-rna-adar --locus ${locusId}`]
      : [`basehub analyze-rna-adar --sequence ${seq} --position ${pos} --coding-strand ${codingStrand}`];
    if (!locusId && frame !== "") parts.push(`--frame ${frame}`);
    if (shield) parts.push("--shield-bystanders");
    return parts.join(" ");
  }
  if (locusId && STATE.activeLocus?.tss_position) {
    return `basehub analyze-promoter --locus ${locusId} --mode ${mode}`;
  }
  return `basehub analyze-promoter --sequence ${seq} --tss ${pos} --mode ${mode} --gene-strand ${geneStrand}`;
}

async function copyWithFeedback(btn, text) {
  const orig = btn.textContent;
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(text);
    } else {
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.append(ta);
      ta.select();
      document.execCommand("copy");
      ta.remove();
    }
    btn.textContent = "Copied ✓";
  } catch (_) {
    btn.textContent = "Copy failed";
  }
  setTimeout(() => {
    btn.textContent = orig;
  }, 1800);
}

function buildStrategyCliCommand() {
  const locusId = document.getElementById("locus-select").value;
  const seq = document.getElementById("seq-input").value.replace(/\s+/g, "").toUpperCase();
  const pos = document.getElementById("pos-input").value;
  const alt = document.getElementById("alt-input").value.trim().toUpperCase();
  const frame = document.getElementById("frame-select").value;
  const codingStrand = document.getElementById("coding-strand-select").value;
  const tissue = document.getElementById("strat-tissue").value;
  const rev = document.getElementById("strat-rev").checked;
  const parts = locusId
    ? [`basehub recommend-strategy --locus ${locusId}`]
    : [`basehub recommend-strategy --sequence ${seq} --position ${pos} --alt ${alt}`];
  if (!locusId && frame !== "") parts.push(`--frame ${frame}`, `--coding-strand ${codingStrand}`);
  if (tissue) parts.push(`--tissue ${tissue}`);
  if (rev) parts.push("--require-reversible");
  return parts.join(" ");
}

function escapeCsvCell(val) {
  const s = val === null || val === undefined ? "" : String(val);
  return /[",\r\n]/.test(s) ? `"${s.replaceAll('"', '""')}"` : s;
}

function downloadCsv(filename, headers, rows, options = {}) {
  if (!rows || !rows.length) return;
  const eol = options.crlf ? "\r\n" : "\n";
  const lines = [headers.map(escapeCsvCell).join(",")];
  for (const row of rows) {
    lines.push(row.map(escapeCsvCell).join(","));
  }
  const blob = new Blob([`${lines.join(eol)}${eol}`], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function exportWorkbenchCsv() {
  const mode = document.getElementById("mode-select").value;
  const locus = document.getElementById("locus-select").value || "custom";
  const rep = STATE.lastReport;
  if (!rep) return;

  if (mode === "adar_rna") {
    downloadCsv(
      `base-editing-hub-adar-${locus}.csv`,
      ["locus", "position", "coding_strand", "triplet_context", "preference_score", "preference_tier", "bystander_count", "shield_bystanders", "arrna_sequence"],
      [[locus, rep.target_position_1based, rep.coding_strand, rep.triplet_context, rep.preference_score, rep.preference_tier, rep.bystander_count, rep.shield_bystanders, rep.arrna_sequence]]
    );
    return;
  }
  if (mode === "knockout_scan") {
    const targets = rep.targets || [];
    if (!targets.length) return;
    downloadCsv(
      `base-editing-hub-knockout-${locus}.csv`,
      ["mechanism", "chemistry", "forward_position", "ref_base", "alt_base", "codon_change", "cds_fraction", "nmd_escape_caution", "zero_bystander_candidates", "total_candidates", "best_editor", "best_protospacer", "best_pam"],
      targets.map((t) => [
        t.mechanism, t.chemistry, t.forward_position, t.ref_base, t.alt_base, t.codon_change,
        t.cds_fraction, t.nmd_escape_caution, t.zero_bystander_candidates, t.total_candidates,
        t.best_editor, t.best_protospacer, t.best_pam,
      ])
    );
    return;
  }
  if (mode === "twinpe") {
    const pairs = rep.candidates || [];
    if (!pairs.length) return;
    downloadCsv(
      `base-editing-hub-twinpe-${locus}.csv`,
      ["operation", "inter_nick_distance", "overlap_length", "overlap_gc_fraction", "overlap_sequence", "peg_a_editor", "peg_a_spacer", "peg_a_pam", "peg_a_pbs", "peg_a_rtt", "peg_b_editor", "peg_b_spacer", "peg_b_pam", "peg_b_pbs", "peg_b_rtt", "warnings", "overlap_tm_c", "peg_a_pbs_tm_c", "peg_b_pbs_tm_c"],
      pairs.map((p) => [
        rep.operation, p.inter_nick_distance, p.overlap_length, p.overlap_gc_fraction, p.overlap_sequence,
        p.peg_a.editor, p.peg_a.protospacer, p.peg_a.pam, p.peg_a.pbs_sequence, p.peg_a.rtt_sequence,
        p.peg_b.editor, p.peg_b.protospacer, p.peg_b.pam, p.peg_b.pbs_sequence, p.peg_b.rtt_sequence,
        (p.warnings || []).join("; "), p.overlap_tm_c, p.peg_a.pbs_tm_c, p.peg_b.pbs_tm_c,
      ])
    );
    return;
  }
  const cands = rep.candidates || [];
  if (!cands.length) return;
  if (mode === "base_editing") {
    downloadCsv(
      `base-editing-hub-be-${locus}.csv`,
      ["editor", "cas_scaffold", "chemistry", "strand", "protospacer", "pam", "target_window_pos", "bystander_count", "cgbe_motif_class", "span_start", "span_end"],
      cands.map((c) => [
        c.editor,
        c.cas_scaffold,
        rep.chemistry,
        c.strand,
        c.protospacer,
        c.pam,
        c.target_window_position,
        c.bystander_count,
        c.cgbe_motif?.motif_class || "",
        c.protospacer_forward_span[0],
        c.protospacer_forward_span[1],
      ])
    );
  } else if (mode === "prime_editing") {
    downloadCsv(
      `base-editing-hub-prime-${locus}.csv`,
      ["editor", "strand", "protospacer", "pam", "nick_to_edit_nt", "pbs_sequence", "rtt_sequence", "epeg_motif", "epeg_linker", "pe3_nick_count", "silent_helper_count", "warnings", "pbs_tm_c"],
      cands.map((c) => [
        c.editor,
        c.strand,
        c.protospacer,
        c.pam,
        c.nick_to_edit_distance,
        c.pbs_sequence,
        c.rtt_sequence,
        c.epeg_motif || "",
        c.epeg_linker || "",
        c.pe3_nick_guides.length,
        (c.silent_helper_mutations || []).length,
        (c.warnings || []).join("; "),
        c.pbs_tm_c,
      ])
    );
  } else {
    downloadCsv(
      `base-editing-hub-${mode}-${locus}.csv`,
      ["editor", "strand", "protospacer", "pam", "distance_from_tss", "in_optimal_peak", "gc_fraction", "has_pol3_terminator", "span_start", "span_end"],
      cands.map((c) => [
        c.editor,
        c.strand,
        c.protospacer,
        c.pam,
        c.distance_from_tss,
        c.in_optimal_peak,
        c.gc_fraction,
        c.has_pol3_terminator,
        c.protospacer_forward_span[0],
        c.protospacer_forward_span[1],
      ])
    );
  }
}

function downloadJson(filename, payload) {
  if (!payload) return;
  const blob = new Blob([`${JSON.stringify(payload, null, 2)}\n`], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/* ---------- Panel 4: Evidence Catalog Explorer ---------- */
function populateDomainSelect() {
  const sel = document.getElementById("cat-domain");
  const domains = [...new Set(STATE.bundle.observations.map((o) => o.domain))].sort();
  for (const d of domains) {
    sel.append(el("option", { value: d, textContent: d.replaceAll("_", " ") }));
  }
}

function renderCatalog() {
  const q = document.getElementById("cat-search").value.trim().toLowerCase();
  const sourceFilter = document.getElementById("cat-source").value;
  const stage = document.getElementById("cat-stage").value;
  const domain = document.getElementById("cat-domain").value;

  const obsByStudy = new Map();
  for (const o of STATE.bundle.observations) {
    if (!obsByStudy.has(o.study_id)) obsByStudy.set(o.study_id, []);
    obsByStudy.get(o.study_id).push(o);
  }

  const combined = [
    ...STATE.bundle.studies.map((s) => ({ ...s, _tranche: "core" })),
    ...(STATE.bundle.modality_supplement_studies || []).map((s) => ({
      ...s,
      _tranche: "supplement",
      domains: [],
      recorded_unit_counts: 0,
      intervention_class: s.modality,
    })),
  ];

  const matched = combined.filter((s) => {
    if (sourceFilter !== "all" && s._tranche !== sourceFilter) return false;
    if (stage !== "all" && s.stage !== stage) return false;
    if (domain !== "all") {
      if (s._tranche === "supplement" || !s.domains.includes(domain)) return false;
    }
    if (!q) return true;
    const hay = `${s.id} ${s.title} ${s.model} ${s.target_tissue} ${s.intervention_class || ""} ${s.pmid || ""} ${s.functional_scope} ${s.limits}`.toLowerCase();
    return hay.includes(q);
  });

  STATE.lastCatalogMatches = matched;
  document.getElementById("cat-match-count").textContent = String(matched.length);
  const tbody = document.getElementById("catalog-tbody");
  tbody.textContent = "";

  for (const s of matched) {
    let obsCellChild;
    if (s._tranche === "supplement") {
      obsCellChild = el("div", {}, [
        el("span", { className: "badge prime", textContent: `Modality Supplement · ${s.modality}` }),
        el("div", { className: "muted-note", textContent: `PMID ${s.pmid} · Sibling tracks: ${(s.sibling_repos || []).join(", ")}` }),
      ]);
    } else {
      const obsRows = (obsByStudy.get(s.id) || []).filter((o) => domain === "all" || o.domain === domain);
      obsCellChild = el("details", { className: "obs-details" }, [
        el("summary", { textContent: `${obsRows.length} observation${obsRows.length === 1 ? "" : "s"} (${s.recorded_unit_counts} recorded denominators)` }),
        el(
          "ul",
          { className: "obs-list" },
          obsRows.map((o) =>
            el("li", {
              textContent: `[${o.domain} · ${o.signal_role}] ${o.outcome} — Units: ${o.n_independent_units === null ? "Undocumented (null)" : `${o.n_independent_units} (${o.independent_unit})`}`,
            })
          )
        ),
      ]);
    }

    const tr = el("tr", {}, [
      el("th", { scope: "row" }, [
        el("a", { className: "study-link", href: s.source_url, target: "_blank", rel: "noopener noreferrer", textContent: s.title }),
        el("div", { className: "muted-note", textContent: `${s.id} · ${s.source_report}` }),
        s.review_path
          ? el("a", {
              className: "review-pill",
              href: `${REPO_URL}/blob/main/${s.review_path}`,
              target: "_blank",
              rel: "noopener noreferrer",
              textContent: "Full-Text Review →",
            })
          : null,
      ]),
      el("td", {}, [el("span", { className: "mini-tag", textContent: s.stage })]),
      el("td", { textContent: `${s.model} — ${s.target_tissue}` }),
      el("td", {}, [obsCellChild]),
      el("td", { textContent: `${s.functional_scope} Limits: ${s.limits}` }),
    ]);
    tbody.append(tr);
  }
}

function renderEmpiricalBenchmarks() {
  const grid = document.getElementById("empirical-benchmarks-grid");
  if (!grid) return;
  grid.textContent = "";
  const eb = STATE.bundle?.empirical_benchmarks;
  if (!eb) {
    grid.append(el("p", { className: "muted-note", textContent: "No bundled empirical benchmark summaries available." }));
    return;
  }

  const fmtNum = (val, digits = 3) => (val === null || val === undefined ? "n/a" : Number(val).toFixed(digits));

  // 1. BE-dataHIVE Stratified Window & 5'-Context Calibration
  if (eb.behive_window_benchmark) {
    const bh = eb.behive_window_benchmark;
    const subRows = (bh.by_subfamily_editable_base || []).map((s) =>
      el("tr", {}, [
        el("td", {}, [el("code", { textContent: s.subfamily })]),
        el("td", { textContent: `${s.editable_base} [${s.window_1based[0]}–${s.window_1based[1]}]` }),
        el("td", { textContent: fmtNum(s.auc_in_window, 3) }),
        el("td", { textContent: fmtNum(s.cohens_d, 3) }),
        el("td", { textContent: `${fmtNum(s.mean_in_window, 3)} / ${fmtNum(s.mean_out_of_window, 3)}` }),
      ])
    );
    const contextNotes = (bh.five_prime_context_priors || [])
      .filter((c) => (c.subfamily === "CBE_canonical" || c.subfamily === "ABE_canonical") && c.preferred_motif)
      .map((c) => `${c.subfamily} 5′\u2011${c.preferred_motif}: ${fmtNum(c.preferred_mean, 3)} vs ${fmtNum(c.other_mean, 3)} (AUC ${fmtNum(c.auc_preferred_vs_other, 3)})`)
      .join(" · ");

    grid.append(
      el("article", { className: "empirical-card", id: "bench-card-behive" }, [
        el("div", { className: "empirical-card-head" }, [
          el("h4", { textContent: "BE-dataHIVE Stratified Window & 5′\u2011Context Calibration" }),
          el("span", { className: "badge verified", textContent: bh.receipt_verified ? "Pinned empirical dataset · Verified" : "Empirical dataset" }),
        ]),
        el("p", {
          className: "muted-note",
          textContent: `n=${bh.records_used} stride-sampled rows; overall unstratified AUC ${fmtNum(bh.overall?.auc_in_window, 3)} (d=${fmtNum(bh.overall?.cohens_d, 3)}). Filtered below by editable base (A/C) and editor subfamily:`,
        }),
        el("div", { className: "empirical-table-wrap", tabindex: "0", role: "region", "aria-label": "BE-dataHIVE stratified window calibration metrics" }, [
          el("table", { className: "empirical-table" }, [
            el("thead", {}, [
              el("tr", {}, [
                el("th", { textContent: "Subfamily" }),
                el("th", { textContent: "Base [Win]" }),
                el("th", { textContent: "AUC" }),
                el("th", { textContent: "Cohen's d" }),
                el("th", { textContent: "Mean In / Out" }),
              ]),
            ]),
            el("tbody", {}, subRows),
          ]),
        ]),
        contextNotes ? el("p", { className: "empirical-footnote", textContent: `5′\u2011dinucleotide context lift: ${contextNotes}.` }) : null,
      ].filter(Boolean))
    );
  }

  // 2. 25-Chromosome GRCh38 Whole-Genome Off-Target Scan
  if (eb.genome_wide_scan_all) {
    const gs = eb.genome_wide_scan_all;
    const mm = gs.counts_by_mismatches || {};
    grid.append(
      el("article", { className: "empirical-card", id: "bench-card-hg38" }, [
        el("div", { className: "empirical-card-head" }, [
          el("h4", { textContent: "25-Chromosome GRCh38 Whole-Genome Off-Target Scan" }),
          el("span", { className: "badge prime", textContent: "In-silico whole-genome scan" }),
        ]),
        el("p", {
          className: "muted-note",
          textContent: `Protospacer ${gs.protospacer} (${gs.pam_pattern}, ≤${gs.max_mismatches} mm, MIT+CFD) across all ${gs.chromosomes_completed}/${gs.chromosomes_expected} UCSC hg38 primary chromosomes (${(gs.indexed_sites / 1e6).toFixed(1)}M indexed NGG sites).`,
        }),
        el("dl", { className: "empirical-kpis" }, [
          el("div", {}, [el("dt", { textContent: "Total Hits (≤4 mm)" }), el("dd", { textContent: String(gs.total_hits) })]),
          el("div", {}, [el("dt", { textContent: "Mismatch Split" }), el("dd", { textContent: `0-mm: ${mm["0"] ?? 0} · 3-mm: ${mm["3"] ?? 0} · 4-mm: ${mm["4"] ?? 0}` })]),
          el("div", {}, [el("dt", { textContent: "Whole-Genome Specificity" }), el("dd", { textContent: `MIT ${fmtNum(gs.whole_genome_mit_specificity_score, 2)} · CFD ${fmtNum(gs.whole_genome_cfd_specificity_score, 2)}` })]),
          el("div", {}, [el("dt", { textContent: "Seed-Intact 4-mm Sites" }), el("dd", { textContent: `${gs.seed_intact_4mm_count} (distal-only MMs)` })]),
        ]),
        el("p", {
          className: "empirical-footnote",
          textContent: `Exact hits (${gs.exact_hits}) occur on chr21 (${gs.chr21_hits} total chr21 hits, exact parity with standalone chr21 scan). Substitution-only; excludes indels/bulges and chromatin state.`,
        }),
      ])
    );
  }

  // 3. GUIDE-seq Empirical MIT vs. CFD Calibration
  if (eb.offtarget_calibration) {
    const oc = eb.offtarget_calibration;
    const k4All = oc.kleinstiver_1_to_4mm_all_pams || {};
    const k4Ngg = oc.kleinstiver_1_to_4mm_ngg_only || {};
    const tsOt = oc.tsai_offtarget_only || {};
    const tsSeed = oc.tsai_seed_intact || {};
    const bothVerified = oc.tsai2015_receipt_verified && oc.kleinstiver2015_receipt_verified;
    grid.append(
      el("article", { className: "empirical-card", id: "bench-card-guideseq" }, [
        el("div", { className: "empirical-card-head" }, [
          el("h4", { textContent: "GUIDE-seq Empirical Calibration: MIT vs. CFD" }),
          el("span", { className: "badge verified", textContent: bothVerified ? "Pinned empirical datasets · Verified" : "Empirical datasets" }),
        ]),
        el("p", {
          className: "muted-note",
          textContent: `Evaluated on pinned Kleinstiver 2015 (${oc.kleinstiver_active} active / ${oc.kleinstiver_sites} genomic candidates) and Tsai 2015 (${oc.tsai_offtarget_sites} cellular off-targets across 10 canonical guides).`,
        }),
        el("div", { className: "empirical-table-wrap", tabindex: "0", role: "region", "aria-label": "GUIDE-seq MIT versus CFD calibration metrics" }, [
          el("table", { className: "empirical-table" }, [
            el("thead", {}, [
              el("tr", {}, [
                el("th", { textContent: "Benchmark Stratum" }),
                el("th", { textContent: "MIT" }),
                el("th", { textContent: "CFD" }),
              ]),
            ]),
            el("tbody", {}, [
              el("tr", {}, [
                el("td", { textContent: "Kleinstiver 1–4 mm (all PAMs) ROC / PR" }),
                el("td", { textContent: `${fmtNum(k4All.mit_roc_auc, 3)} / ${fmtNum(k4All.mit_pr_auc, 3)}` }),
                el("td", { textContent: `${fmtNum(k4All.cfd_roc_auc, 3)} / ${fmtNum(k4All.cfd_pr_auc, 3)}` }),
              ]),
              el("tr", {}, [
                el("td", { textContent: "Kleinstiver 1–4 mm (NGG only) ROC / PR" }),
                el("td", { textContent: `${fmtNum(k4Ngg.mit_roc_auc, 3)} / ${fmtNum(k4Ngg.mit_pr_auc, 3)}` }),
                el("td", { textContent: `${fmtNum(k4Ngg.cfd_roc_auc, 3)} / ${fmtNum(k4Ngg.cfd_pr_auc, 3)}` }),
              ]),
              el("tr", {}, [
                el("td", { textContent: "Tsai 2015 all off-targets Spearman ρ" }),
                el("td", { textContent: fmtNum(tsOt.mit_spearman_reads, 3) }),
                el("td", { textContent: fmtNum(tsOt.cfd_spearman_reads, 3) }),
              ]),
              el("tr", {}, [
                el("td", { textContent: "Tsai 2015 seed-intact (0 seed mm) ρ" }),
                el("td", { textContent: fmtNum(tsSeed.mit_spearman_reads, 3) }),
                el("td", { textContent: fmtNum(tsSeed.cfd_spearman_reads, 3) }),
              ]),
            ]),
          ]),
        ]),
        el("p", {
          className: "empirical-footnote",
          textContent: `CFD zero-collapse positives (CFD=0.0 due to zero table cells): ${oc.kleinstiver_cfd_zero_collapse_count} in Kleinstiver, ${oc.tsai_cfd_zero_collapse_count} in Tsai — supporting dual MIT+CFD reporting.`,
        }),
      ])
    );
  }

  // 4. Addgene Vector Sequence Verification Status
  if (Array.isArray(eb.vector_verification_status) && eb.vector_verification_status.length) {
    const vecRows = eb.vector_verification_status.map((v) => {
      const rawEnzyme = v.cloning_enzyme || "—";
      const isExprOnly = rawEnzyme.toLowerCase().startsWith("none");
      const enzymeLabel = isExprOnly ? "None (expr.)" : rawEnzyme;
      const statusTitle = v.status_label || (v.sequence_verified ? "Sequence-verified (SHA-256 pinned)" : "Protocol-only (login-gated Addgene sequence pending)");
      return el("tr", {}, [
        el("td", { className: "empirical-cell-wrap" }, [el("code", { textContent: `#${v.addgene_id}` }), " ", v.name]),
        el("td", { textContent: enzymeLabel, title: rawEnzyme !== enzymeLabel ? rawEnzyme : undefined }),
        el("td", { textContent: v.size_bp ? `${v.size_bp} bp` : "pending" }),
        el("td", { textContent: v.excised_stuffer_bp ? `-${v.excised_stuffer_bp} bp` : (isExprOnly ? "n/a" : "pending") }),
        el("td", {}, [
          el("span", {
            className: `badge ${v.sequence_verified ? "verified" : "protocol-only"}`,
            textContent: v.sequence_verified ? "Seq-verified" : "Protocol-only",
            title: statusTitle,
          }),
        ]),
      ]);
    });
    grid.append(
      el("article", { className: "empirical-card", id: "bench-card-vectors" }, [
        el("div", { className: "empirical-card-head" }, [
          el("h4", { textContent: "Addgene Cloning Vector Sequence Verification" }),
          el("span", {
            className: "badge",
            textContent: `${eb.vector_verification_status.filter((v) => v.sequence_verified).length}/${eb.vector_verification_status.length} SHA-256 verified`,
          }),
        ]),
        el("p", {
          className: "muted-note",
          textContent: "Full-plasmid GenBank receipts verified locally by verify-vector-sequence; remaining Addgene sequences require an authenticated Addgene session.",
        }),
        el("div", { className: "empirical-table-wrap", tabindex: "0", role: "region", "aria-label": "Addgene cloning vector verification status" }, [
          el("table", { className: "empirical-table" }, [
            el("thead", {}, [
              el("tr", {}, [
                el("th", { textContent: "Vector" }),
                el("th", { textContent: "Enzyme" }),
                el("th", { textContent: "Size" }),
                el("th", { textContent: "Stuffer" }),
                el("th", { textContent: "Status" }),
              ]),
            ]),
            el("tbody", {}, vecRows),
          ]),
        ]),
      ])
    );
  }
}

/* ---------- Panel 5: Sibling Applications ---------- */
function renderApplications(activateTab) {
  const grid = document.getElementById("application-cards");
  grid.textContent = "";
  for (const app of STATE.bundle.applications) {
    const actions = el("div", { className: "app-actions" }, [
      el("a", {
        className: "ghost-link",
        href: `${REPO_URL}/blob/main/${app.doc_path}`,
        target: "_blank",
        rel: "noopener noreferrer",
        textContent: "Read Guide →",
      }),
    ]);

    for (const lid of app.featured_loci) {
      actions.append(
        el("button", {
          type: "button",
          className: "locus-jump-btn",
          textContent: `Inspect ${lid}`,
          onClick: () => {
            activateTab(document.getElementById("tab-workbench"), true);
            loadLocusIntoWorkbench(lid);
          },
        })
      );
    }

    grid.append(
      el("article", { className: "app-card" }, [
        el("h3", { className: "card-title", textContent: app.title }),
        el("div", { className: "mod-meta-row" }, app.sibling_repos.map((r) => el("span", { className: "mini-tag", textContent: r }))),
        el("p", { className: "muted-note", textContent: app.verdict }),
        el("p", { className: "muted-note" }, [el("strong", { textContent: "Key question: " }), app.key_question]),
        actions,
      ])
    );
  }
}

function renderLocusPanelTable(activateTab) {
  const track = document.getElementById("panel-track-filter").value || null;
  const panel = analyzeLocusPanel(STATE.bundle.loci, track);
  STATE.lastPanel = { track, panel };
  document.getElementById("panel-match-count").textContent = String(panel.locus_count);
  const tbody = document.getElementById("panel-tbody");
  tbody.textContent = "";

  for (const row of panel.rows) {
    const imp = row.target_codon_impact;
    const codonTxt = imp
      ? `${imp.ref_codon}(${imp.ref_aa})→${imp.alt_codon}(${imp.alt_aa}) [${imp.consequence}]`
      : "Non-coding / splice / promoter";
    const otherMods = [
      `PE: ${row.prime_candidates ?? "—"}`,
      row.adar_rna ? `ADAR: ${row.adar_rna.triplet_context} (${row.adar_rna.preference_score.toFixed(2)})` : null,
      row.crispri_candidates !== null ? `CRISPRi: ${row.crispri_candidates}` : null,
    ].filter(Boolean).join(" · ");

    const chemCls = row.chemistry === "CBE" ? "cbe" : row.chemistry === "CGBE" ? "cgbe" : row.chemistry === "ABE" ? "" : "prime";
    const tr = el("tr", {}, [
      el("th", { scope: "row" }, [
        el("div", { textContent: row.id }),
        el("div", { className: "muted-note", textContent: `${row.assembly} ${row.genomic_coordinate} · ${row.sibling_repos.join(", ")}` }),
      ]),
      el("td", {}, [
        el("span", { className: `badge ${chemCls}`, textContent: `${row.chemistry} (${row.default_mode})` }),
      ]),
      el("td", { textContent: `${row.base_editor_candidates} (${row.zero_bystander_candidates} zero-bys)` }),
      el("td", { textContent: otherMods }),
      el("td", {}, [
        el("div", { className: "muted-note", style: "margin-bottom: 6px;", textContent: codonTxt }),
        el("button", {
          type: "button",
          className: "locus-jump-btn",
          textContent: `Inspect ${row.gene} →`,
          onClick: () => {
            activateTab(document.getElementById("tab-workbench"), true);
            loadLocusIntoWorkbench(row.id);
          },
        }),
      ]),
    ]);
    tbody.append(tr);
  }
}

function parseBatchTextarea(rawText) {
  const lines = rawText
    .split(/\r?\n/)
    .map((ln) => ln.trim())
    .filter((ln) => ln && !ln.startsWith("#"));
  if (!lines.length) throw new Error("Enter at least one curated locus ID or CSV target row.");

  const firstLower = lines[0].toLowerCase();
  const hasCsvHeader = firstLower.includes(",") && (firstLower.includes("locus") || firstLower.includes("sequence"));
  if (!hasCsvHeader) {
    return lines.map((ln) => {
      const cols = ln.split(",").map((c) => c.trim());
      if (cols.length === 1) return { id: cols[0], locus: cols[0] };
      return { id: cols[0], locus: cols[1] || cols[0], tissue: cols[2] || undefined };
    });
  }

  const headers = lines[0].split(",").map((h) => h.trim());
  const out = [];
  for (let i = 1; i < lines.length; i += 1) {
    const vals = lines[i].split(",").map((v) => v.trim());
    const row = {};
    headers.forEach((h, idx) => {
      const v = vals[idx] ?? "";
      if (v === "") return;
      if (["position", "frame", "tss_position"].includes(h)) {
        const n = Number(v);
        if (!Number.isInteger(n)) throw new Error(`Row ${i} ${h} must be an integer: ${v}`);
        row[h] = n;
      } else if (h === "require_reversible") {
        const low = v.toLowerCase();
        if (["true", "1", "yes"].includes(low)) row[h] = true;
        else if (["false", "0", "no"].includes(low)) row[h] = false;
        else throw new Error(`Row ${i} require_reversible must be true/false: ${v}`);
      } else {
        row[h] = v;
      }
    });
    if (Object.keys(row).length) out.push(row);
  }
  if (!out.length) throw new Error("CSV header found, but no target rows followed.");
  return out;
}

function runBrowserBatchTriage(activateTab) {
  const errBox = document.getElementById("batch-error");
  const sumBox = document.getElementById("batch-summary");
  const tbody = document.getElementById("batch-tbody");
  if (!errBox || !sumBox || !tbody) return;
  errBox.hidden = true;

  try {
    const rawTargets = parseBatchTextarea(document.getElementById("batch-input").value);
    const lociById = Object.fromEntries(STATE.bundle.loci.map((loc) => [loc.id, loc]));
    const defaultTissue = document.getElementById("batch-tissue").value || null;
    const defaultRequireReversible = document.getElementById("batch-rev").checked;
    const report = runBatchTriage({
      targets: rawTargets,
      lociById,
      defaultTissue,
      defaultRequireReversible,
      epegMotif: "tevopreQ1",
    });
    STATE.lastBatch = { targets: rawTargets, report };

    document.getElementById("batch-match-count").textContent = String(report.summary.total_targets);
    sumBox.textContent = "";
    const modSummary = Object.entries(report.summary.counts_by_recommended_modality)
      .map(([k, v]) => `${k}: ${v}`)
      .join(" · ");
    sumBox.append(
      el("span", { textContent: `Targets: ${report.summary.total_targets}` }),
      el("span", { textContent: `Reversible required: ${report.summary.reversible_required_count}` }),
      el("span", { textContent: `Recommended mix: ${modSummary}` })
    );

    tbody.textContent = "";
    report.results.forEach((row, idx) => {
      const origSpec = rawTargets[idx] || {};
      const modCls =
        row.recommended_modality === "cbe"
          ? "cbe"
          : row.recommended_modality === "cgbe_aybe"
            ? "cgbe"
            : row.recommended_modality === "prime_editing"
              ? "prime"
              : "";
      const otherTxt = [
        `PE: ${row.prime_candidates ?? "—"} (${row.prime_warning_free_candidates ?? "—"} ok${row.silent_helper_count ? `, ${row.silent_helper_count} helpers` : ""})`,
        row.adar_triplet ? `ADAR: ${row.adar_triplet}` : null,
        row.crispri_candidates !== null ? `CRISPRi: ${row.crispri_candidates}` : null,
      ]
        .filter(Boolean)
        .join(" · ");

      tbody.append(
        el("tr", {}, [
          el("th", { scope: "row" }, [
            el("div", { textContent: row.id }),
            el("div", { className: "muted-note", textContent: `${row.tissue}${row.require_reversible ? " · reversible" : ""}` }),
          ]),
          el("td", {}, [
            el("span", { className: `badge ${modCls}`, textContent: row.recommended_modality }),
            el("div", { className: "muted-note", textContent: `${row.top_delivery_vehicle} (${row.top_delivery_tier.replaceAll("_", " ")})` }),
          ]),
          el("td", {
            textContent: `${row.chemistry} · ${row.base_editor_candidates} (${row.zero_bystander_candidates} zero-bys)`,
          }),
          el("td", { textContent: otherTxt }),
          el("td", {}, [
            el("div", { className: "muted-note", style: "margin-bottom: 6px;", textContent: row.key_bottleneck }),
            el("button", {
              type: "button",
              className: "locus-jump-btn",
              textContent: "Inspect →",
              onClick: () => {
                activateTab(document.getElementById("tab-workbench"), true);
                if (row.locus) {
                  loadLocusIntoWorkbench(row.locus);
                } else if (origSpec.sequence) {
                  document.getElementById("locus-select").value = "";
                  STATE.activeLocus = null;
                  document.getElementById("locus-meta-banner").hidden = true;
                  document.getElementById("seq-input").value = origSpec.sequence;
                  document.getElementById("pos-input").value = String(origSpec.position);
                  document.getElementById("alt-input").value = origSpec.alt ?? "";
                  document.getElementById("frame-select").value = origSpec.frame !== undefined ? String(origSpec.frame) : "";
                  document.getElementById("coding-strand-select").value = origSpec.coding_strand || "+";
                  document.getElementById("mode-select").value = "base_editing";
                  syncModeFields();
                }
                document.getElementById("strat-tissue").value = row.tissue;
                document.getElementById("strat-rev").checked = row.require_reversible;
                runWorkbench();
              },
            }),
          ]),
        ])
      );
    });
  } catch (err) {
    errBox.textContent = err.message;
    errBox.hidden = false;
  }
}

/* ---------- Bootstrap ---------- */
async function init() {
  setupThemeToggle();
  const activateTab = setupTabs();
  STATE.activateTabFn = activateTab;
  renderEditorCheckboxes();

  const resp = await fetch("./data/hub-bundle.json");
  if (!resp.ok) throw new Error(`Failed to load hub-bundle.json (${resp.status})`);
  STATE.bundle = await resp.json();

  document.getElementById("hero-ensembl").textContent = String(STATE.bundle.ensembl_release || "—");
  document.getElementById("stat-loci").textContent = String(STATE.bundle.counts.loci);
  document.getElementById("stat-studies").textContent = `${STATE.bundle.counts.studies} + ${STATE.bundle.counts.modality_supplement_studies || 0}`;
  document.getElementById("stat-observations").textContent = String(STATE.bundle.counts.observations);
  document.getElementById("stat-denominators").textContent = `${STATE.bundle.counts.recorded_denominators} / ${STATE.bundle.counts.undocumented_denominators}`;

  populateLocusSelect(STATE.bundle.loci);
  populateDomainSelect();
  populateDeliverySelects();

  document.getElementById("locus-select").addEventListener("change", (ev) => loadLocusIntoWorkbench(ev.target.value));
  document.getElementById("mode-select").addEventListener("change", () => {
    syncModeFields();
    runWorkbench();
    writeHashState();
  });
  for (const id of ["seq-input", "pos-input", "alt-input", "frame-select", "coding-strand-select", "gene-strand-select", "pbs-input", "rtt-input", "epeg-motif-select", "adar-shield-check", "ko-splice-check", "tpe-start-input", "tpe-end-input", "tpe-payload-input", "tpe-overlap-input"]) {
    document.getElementById(id).addEventListener("input", runWorkbench);
    document.getElementById(id).addEventListener("change", runWorkbench);
  }
  document.getElementById("tpe-preset-select").addEventListener("change", () => {
    syncModeFields();
    runWorkbench();
  });
  document.getElementById("ot-run-btn").addEventListener("click", runOfftargetScan);

  for (const id of ["deliv-modality", "deliv-tissue", "deliv-rev"]) {
    document.getElementById(id).addEventListener("change", renderDeliveryComparator);
  }
  document.getElementById("deliv-copy-cli").addEventListener("click", (ev) => {
    const d = STATE.lastDelivery;
    if (!d) return;
    copyWithFeedback(
      ev.currentTarget,
      `basehub compare-delivery --modality ${d.modality} --tissue ${d.tissue}${d.requireReversible ? " --require-reversible" : ""}`
    );
  });
  document.getElementById("deliv-export-json").addEventListener("click", () => {
    downloadJson("base-editing-hub-delivery-fit.json", STATE.lastDelivery?.report);
  });
  document.getElementById("panel-track-filter").addEventListener("change", () => renderLocusPanelTable(activateTab));
  document.getElementById("panel-copy-cli").addEventListener("click", (ev) => {
    const t = document.getElementById("panel-track-filter").value;
    copyWithFeedback(ev.currentTarget, t ? `basehub compare-panel --track ${t}` : "basehub compare-panel");
  });
  document.getElementById("panel-export-csv").addEventListener("click", () => {
    const rows = STATE.lastPanel?.panel?.rows || [];
    const track = STATE.lastPanel?.track || "all";
    downloadCsv(
      `base-editing-hub-panel-${track}.csv`,
      ["id", "gene", "species", "assembly", "genomic_coordinate", "default_mode", "chemistry", "base_editor_candidates", "zero_bystander_candidates", "prime_candidates", "adar_triplet", "adar_score", "crispri_candidates", "codon_consequence", "sibling_repos"],
      rows.map((r) => [
        r.id,
        r.gene,
        r.species,
        r.assembly,
        r.genomic_coordinate,
        r.default_mode,
        r.chemistry,
        r.base_editor_candidates,
        r.zero_bystander_candidates,
        r.prime_candidates,
        r.adar_rna?.triplet_context || "",
        r.adar_rna ? r.adar_rna.preference_score : "",
        r.crispri_candidates ?? "",
        r.target_codon_impact?.consequence || "",
        (r.sibling_repos || []).join(";"),
      ])
    );
  });

  for (const id of ["strat-tissue", "strat-rev"]) {
    document.getElementById(id).addEventListener("change", renderStrategyTriage);
  }
  document.getElementById("strat-copy-cli").addEventListener("click", (ev) => {
    copyWithFeedback(ev.currentTarget, buildStrategyCliCommand());
  });
  document.getElementById("strat-export-json").addEventListener("click", () => {
    const locus = document.getElementById("locus-select").value || "custom";
    downloadJson(`base-editing-hub-strategy-${locus}.json`, STATE.lastStrategy?.report);
  });

  document.getElementById("wb-aybe-demo-btn")?.addEventListener("click", () => {
    const b2m = STATE.bundle.loci.find((l) => l.id === "b2m-exon1-splice");
    if (b2m) {
      loadLocusIntoWorkbench(b2m.id);
    }
    document.getElementById("mode-select").value = "base_editing";
    document.getElementById("alt-input").value = "G";
    for (const cb of document.querySelectorAll('#editor-checkboxes input[type="checkbox"]')) {
      if (cb.value === "spcas9_aybe_v3" || cb.value === "spg_aybe_v3") cb.checked = true;
    }
    syncModeFields();
    runWorkbench();
    writeHashState();
  });

  document.getElementById("wb-copy-cli").addEventListener("click", (ev) => {
    copyWithFeedback(ev.currentTarget, buildWorkbenchCliCommand());
  });
  document.getElementById("wb-export-csv").addEventListener("click", exportWorkbenchCsv);
  document.getElementById("wb-export-json").addEventListener("click", () => {
    const mode = document.getElementById("mode-select").value;
    const locus = document.getElementById("locus-select").value || "custom";
    downloadJson(`base-editing-hub-${mode}-${locus}.json`, STATE.lastReport);
  });

  document.getElementById("bench-vector").addEventListener("change", (ev) => {
    STATE.benchVector = ev.currentTarget.value || null;
    renderBenchVectorAccessNote(ev.currentTarget, STATE.bundle?.oligo_vector_profiles);
    renderBenchPanel(STATE.benchMode, STATE.lastReport, STATE.benchCandidateIndex);
  });
  document.getElementById("bench-copy-tsv").addEventListener("click", (ev) => {
    if (!STATE.benchDesign && !STATE.benchPrimers) return;
    copyWithFeedback(ev.currentTarget, benchTsv());
  });
  for (const [id, vendor, slug] of [["bench-csv-idt", "IDT", "idt"], ["bench-csv-twist", "Twist", "twist"]]) {
    document.getElementById(id).addEventListener("click", () => {
      const { rows } = benchCsvPayload(vendor);
      if (!rows.length) return;
      const locus = document.getElementById("locus-select").value || "custom";
      downloadCsv(`base-editing-hub-bench-order-${locus}-${slug}.csv`, OLIGO_CSV_COLUMNS, rows, { crlf: true });
    });
  }
  document.getElementById("bench-copy-cli").addEventListener("click", (ev) => {
    if (!STATE.benchDesign && !STATE.benchPrimers) return;
    copyWithFeedback(ev.currentTarget, benchCliCommand());
  });
  document.getElementById("bench-export-json").addEventListener("click", () => {
    if (!STATE.benchDesign && !STATE.benchPrimers) return;
    const locus = document.getElementById("locus-select").value || "custom";
    downloadJson(`base-editing-hub-bench-order-${locus}.json`, benchExportDesign("IDT"));
  });

  for (const id of ["mod-goal", "mod-rev", "mod-delivery"]) {
    document.getElementById(id).addEventListener("change", renderModalities);
  }

  for (const id of ["sim-delivery", "sim-edit", "sim-purity", "sim-ploidy"]) {
    document.getElementById(id).addEventListener("input", renderMosaicism);
  }
  for (const btn of document.querySelectorAll(".preset-btn:not(.mpx-preset-btn)")) {
    btn.addEventListener("click", () => {
      document.getElementById("sim-delivery").value = String(Math.round(Number(btn.dataset.d) * 100));
      document.getElementById("sim-edit").value = String(Math.round(Number(btn.dataset.p) * 100));
      document.getElementById("sim-purity").value = String(Math.round(Number(btn.dataset.q) * 100));
      document.getElementById("sim-ploidy").value = btn.dataset.ploidy;
      renderMosaicism();
    });
  }
  document.getElementById("sim-copy-cli").addEventListener("click", (ev) => {
    const s = STATE.lastMosaicism;
    if (!s) return;
    copyWithFeedback(
      ev.currentTarget,
      `basehub simulate-mosaicism --delivery ${s.d.toFixed(2)} --edit-prob ${s.p.toFixed(2)} --purity ${s.q.toFixed(2)} --ploidy ${s.ploidy}`
    );
  });
  document.getElementById("sim-export-json").addEventListener("click", () => {
    downloadJson("base-editing-hub-mosaicism.json", STATE.lastMosaicism?.report);
  });

  for (const id of ["mpx-k", "mpx-eff", "mpx-purity", "mpx-conf", "mpx-ploidy"]) {
    document.getElementById(id).addEventListener("input", renderMultiplex);
    document.getElementById(id).addEventListener("change", renderMultiplex);
  }
  for (const btn of document.querySelectorAll(".mpx-preset-btn")) {
    btn.addEventListener("click", () => {
      document.getElementById("mpx-k").value = btn.dataset.k;
      document.getElementById("mpx-eff").value = btn.dataset.eff;
      document.getElementById("mpx-purity").value = btn.dataset.pur;
      document.getElementById("mpx-ploidy").value = btn.dataset.ploidy;
      renderMultiplex();
    });
  }
  document.getElementById("mpx-copy-cli").addEventListener("click", (ev) => {
    const m = STATE.lastMultiplex;
    if (!m) return;
    copyWithFeedback(
      ev.currentTarget,
      `basehub simulate-multiplex --loci ${m.k} --efficiency ${m.eff.toFixed(2)} --purity ${m.purity.toFixed(2)} --confidence ${m.confidence.toFixed(2)} --ploidy ${m.ploidy}`
    );
  });
  document.getElementById("mpx-export-json").addEventListener("click", () => {
    downloadJson("base-editing-hub-multiplex.json", STATE.lastMultiplex?.report);
  });

  for (const id of ["cat-search", "cat-source", "cat-stage", "cat-domain"]) {
    document.getElementById(id).addEventListener("input", renderCatalog);
    document.getElementById(id).addEventListener("change", renderCatalog);
  }
  document.getElementById("cat-export-csv").addEventListener("click", () => {
    const matches = STATE.lastCatalogMatches || [];
    downloadCsv(
      "base-editing-hub-evidence-catalog.csv",
      ["id", "tranche", "title", "stage", "model", "target_tissue", "source_report", "pmid", "recorded_unit_counts", "functional_scope", "limits", "source_url"],
      matches.map((s) => [
        s.id,
        s._tranche,
        s.title,
        s.stage,
        s.model,
        s.target_tissue,
        s.source_report,
        s.pmid || "",
        s.recorded_unit_counts ?? "",
        s.functional_scope,
        s.limits,
        s.source_url,
      ])
    );
  });

  document.getElementById("batch-load-demo").addEventListener("click", () => {
    document.getElementById("batch-input").value = DEMO_BATCH_CSV;
    document.getElementById("batch-tissue").value = "";
    document.getElementById("batch-rev").checked = false;
    runBrowserBatchTriage(activateTab);
  });
  document.getElementById("batch-run-btn").addEventListener("click", () => runBrowserBatchTriage(activateTab));
  document.getElementById("batch-copy-cli").addEventListener("click", (ev) => {
    const tis = document.getElementById("batch-tissue").value;
    const rev = document.getElementById("batch-rev").checked;
    const cmd = `basehub batch-analyze --input examples/batch_targets_demo.json${tis ? ` --tissue ${tis}` : ""}${rev ? " --require-reversible" : ""}`;
    copyWithFeedback(ev.currentTarget, cmd);
  });
  document.getElementById("batch-export-json").addEventListener("click", () => {
    downloadJson("base-editing-hub-batch-triage.json", STATE.lastBatch?.report);
  });
  document.getElementById("batch-export-csv").addEventListener("click", () => {
    const rows = STATE.lastBatch?.report?.results || [];
    downloadCsv(
      "base-editing-hub-batch-triage.csv",
      ["id", "locus", "tissue", "require_reversible", "chemistry", "recommended_modality", "top_delivery_vehicle", "top_delivery_tier", "sequence_fit_tier", "base_editor_candidates", "zero_bystander_candidates", "best_base_editor", "best_base_protospacer", "best_base_pam", "prime_candidates", "prime_warning_free_candidates", "silent_helper_count", "adar_triplet", "crispri_candidates", "key_bottleneck"],
      rows.map((r) => [
        r.id, r.locus || "", r.tissue, r.require_reversible, r.chemistry, r.recommended_modality,
        r.top_delivery_vehicle, r.top_delivery_tier, r.sequence_fit_tier, r.base_editor_candidates,
        r.zero_bystander_candidates, r.best_base_editor || "", r.best_base_protospacer || "", r.best_base_pam || "",
        r.prime_candidates, r.prime_warning_free_candidates, r.silent_helper_count, r.adar_triplet || "",
        r.crispri_candidates ?? "", r.key_bottleneck,
      ])
    );
  });

  window.addEventListener("hashchange", () => applyHashState(activateTab));

  const restoredFromHash = applyHashState(activateTab);
  if (!restoredFromHash) {
    loadLocusIntoWorkbench("col7a1-c5047c-t");
  }
  renderDeliveryComparator();
  renderModalities();
  renderMosaicism();
  renderMultiplex();
  renderCatalog();
  renderEmpiricalBenchmarks();
  renderApplications(activateTab);
  renderLocusPanelTable(activateTab);
  document.getElementById("batch-input").value = DEMO_BATCH_CSV;
  runBrowserBatchTriage(activateTab);
}

init().catch((err) => {
  const box = document.getElementById("workbench-error");
  if (box) {
    box.textContent = `Startup error: ${err.message}`;
    box.hidden = false;
  }
});
