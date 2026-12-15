# Empirical Off-Target Calibration (GUIDE-seq: MIT vs. CFD)

This note documents the reproducible, receipt-verified empirical calibration of the repository's two Cas-dependent off-target scoring models — **MIT** (Hsu et al., *Nat Biotechnol* 2013) and **CFD** (Doench et al., *Nat Biotechnol* 2016) — against two pinned peer-reviewed wild-type SpCas9 **GUIDE-seq** datasets.

> **Evidence boundary:** This is an offline empirical calibration on pinned public cellular SpCas9 DSB GUIDE-seq datasets. It evaluates how well MIT and CFD rank empirical SpCas9 cleavage sites; it does **not** model base-editor deaminase activity, Cas-independent DNA/RNA off-targets, chromatin state, or primary-tissue editing.

## Pinned Inputs & Cryptographic Receipts

Both raw datasets were fetched from commit-pinned HTTPS URLs via `fetch-dataset-url`, retained byte-for-byte under `data/datasets/`, and bound by SHA-256 receipts verified by `verify-datasets`:

1. **Tsai et al. (2015)** *Nat Biotechnol* 33:187–197 (PMID 25513782), Supplementary Table 2 (`nbt.3117-S2.txt`, archived in `maximilianh/crisporPaper` commit `33a8225c`):
   - Raw file: [`data/datasets/guideseq_tsai2015/raw/nbt.3117-S2.txt`](../data/datasets/guideseq_tsai2015/raw/nbt.3117-S2.txt)
   - Receipt: [`data/datasets/guideseq_tsai2015/receipt-guideseq-tsai2015.json`](../data/datasets/guideseq_tsai2015/receipt-guideseq-tsai2015.json) (`raw_sha256`: `ad9fcdb2d79aef53...`)
   - Coverage: 443 detected cellular GUIDE-seq sites in U2OS/HEK293 cells — **412** canonical 20-nt substitution sites across 10 guides (402 off-target + 10 on-target), with **30** truncated-sgRNA rows (`tru_*`) and **1** gapped bulge alignment (`VEGFA_site2`) cleanly separated.
2. **Kleinstiver et al. (2015)** *Nature* 523:481–485 (PMID 26098369), 5-gRNA whole-genome GUIDE-seq candidate table (`Kleinstiver_5gRNA_wholeDataset.csv`, archived in `dagrate/public_data_crisprCas9` commit `fb642df5`):
   - Raw file: [`data/datasets/guideseq_kleinstiver2015/raw/Kleinstiver_5gRNA_wholeDataset.csv`](../data/datasets/guideseq_kleinstiver2015/raw/Kleinstiver_5gRNA_wholeDataset.csv)
   - Receipt: [`data/datasets/guideseq_kleinstiver2015/receipt-guideseq-kleinstiver2015.json`](../data/datasets/guideseq_kleinstiver2015/receipt-guideseq-kleinstiver2015.json) (`raw_sha256`: `2bd3860b7a78af42...`)
   - Coverage: **95,829** genomic candidate sites across 5 guides (**54** GUIDE-seq-validated active sites and **95,775** unedited genomic candidate sites up to 6 mismatches).

## Reproducing the Calibration

```bash
PYTHONPATH=src python3 -B -m baseevidence.cli verify-datasets \
  data/datasets/guideseq_tsai2015/receipt-guideseq-tsai2015.json \
  data/datasets/guideseq_kleinstiver2015/receipt-guideseq-kleinstiver2015.json --json

PYTHONPATH=src python3 -B -m baseevidence.cli benchmark-offtarget
```

Outputs are written deterministically to [`results/offtarget-calibration/report.json`](../results/offtarget-calibration/report.json) and [`results/offtarget-calibration/report.md`](../results/offtarget-calibration/report.md).

## Headline Empirical Findings

1. **1–4 mismatch genome-scan window (all PAMs, Kleinstiver 2015, 46 active / 10,428 inactive):**
   - **CFD ROC-AUC = `0.9581`** vs. **MIT ROC-AUC = `0.8465`**; **CFD PR-AUC = `0.2625`** vs. **MIT PR-AUC = `0.0607`** (4.3× higher average precision). Wild-type SpCas9 PAM weighting (`NGG` vs. `NAG`/`NGA`) is the primary driver; MIT is PAM-agnostic.
   - At the operating threshold `>= 0.02`, CFD captures **93.5%** of active off-targets (43/46) versus MIT's **19.6%** (9/46), because MIT's quadratic `1/m²` density term compresses 3–4 mm scores numerically.
2. **Canonical `NGG`-only candidates (`1–4 mm`, 36 active / 743 inactive):**
   - MIT's mismatch-density and spacing penalties remain competitive on pure `NGG` sites (ROC-AUC `0.8623`, PR-AUC `0.3954` vs. CFD ROC-AUC `0.8119`, PR-AUC `0.3230`), whereas CFD outperforms MIT inside the fixed 4-mm (`0.8244` vs. `0.7865`) and 5-mm (`0.9068` vs. `0.9019`) `NGG` tiers.
3. **Seed-intact cellular off-targets (Tsai 2015, `n = 100` sites with 0 seed mismatches):**
   - CFD correlates substantially better than MIT with measured cellular GUIDE-seq reads (**Spearman ρ = `0.4761` vs. `0.3426`**; high-activity `>= 1%` ROC-AUC **`0.7398` vs. `0.6793`**).
4. **Why both scores (`--score-model both`) remain necessary:**
   - Across all 402 detected cellular off-targets in Tsai 2015, neither score is a strong standalone cleavage-rate predictor (Spearman ρ: MIT `0.3544`, CFD `0.3559`).
   - Doench's empirical lookup table contains literal `0.0` cells (positions 14 and 16 and non-canonical PAMs), causing **1** validated Kleinstiver site and **5** validated Tsai off-targets to receive `CFD = 0.0`. Reporting **MIT + CFD together** alongside mismatch count and seed status protects against both MIT's PAM blindness and CFD's rare zero-collapse edge cases.
