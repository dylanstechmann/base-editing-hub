# Empirical Off-Target Calibration: MIT (Hsu 2013) vs. CFD (Doench 2016)

- **Schema:** `baseevidence-offtarget-calibration/1`
- **Scoring models:** `mit, cfd` (`pam_pattern='NGG'`, seed positions 13-20)
- **Tsai 2015 receipt verified:** `True` (`raw_sha256=ad9fcdb2d79aef53...`)
- **Kleinstiver 2015 receipt verified:** `True` (`raw_sha256=2bd3860b7a78af42...`)

## Key Takeaways

- Within the standard 1-4 mismatch genome-scan window across all PAMs (46 active / 10428 inactive sites in Kleinstiver 2015), CFD substantially outperforms MIT (ROC-AUC 0.9581 vs. 0.8465; PR-AUC 0.2625 vs. 0.0607), driven by wild-type SpCas9 PAM weighting.
- When restricted strictly to canonical NGG PAMs within 1-4 mismatches (36 active / 743 inactive), MIT's density penalty remains competitive (ROC-AUC 0.8623 vs. CFD 0.8119; PR-AUC 0.3954 vs. 0.323), whereas CFD beats MIT inside fixed 4-mm and 5-mm NGG tiers and across all 1-5 mm all-PAM tiers.
- Across all 1-6 mismatches (53 active / 95766 inactive), CFD achieves higher PR-AUC (0.1086 vs. 0.0513), while MIT's quadratic 1/m^2 penalty yields higher pooled ROC-AUC (0.9489 vs. 0.9253) because 6-mismatch NGG negatives make up over half the candidate pool.
- On detected cellular off-targets in Tsai et al. (2015) (n=402 canonical 20-nt off-target sites across 10 guides), both scores correlate only moderately with raw GUIDE-seq read counts (Spearman rho: MIT 0.3544, CFD 0.3559), confirming that neither score predicts absolute cellular cleavage rate on its own and supporting dual MIT+CFD reporting (--score-model both).

## 1. Active vs. Inactive Discrimination — Kleinstiver et al. (2015) GUIDE-seq

Source: Kleinstiver et al. (2015) Nature 523:481-485 (PMID 26098369), 5-gRNA whole-genome GUIDE-seq candidate benchmark (54 active / 95775 inactive across 5 guides).

| Stratum | Active | Inactive | MIT ROC-AUC | CFD ROC-AUC | MIT PR-AUC | CFD PR-AUC |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `all_sites_0_to_6mm_all_pams` | 54 | 95775 | 0.9498 | 0.9249 | 0.0492 | 0.0626 |
| `all_sites_0_to_6mm_ngg_only` | 43 | 55829 | 0.9752 | 0.9293 | 0.1843 | 0.0774 |
| `offtarget_1_to_4mm_all_pams` | 46 | 10428 | 0.8465 | 0.9581 | 0.0607 | 0.2625 |
| `offtarget_1_to_4mm_ngg_only` | 36 | 743 | 0.8623 | 0.8119 | 0.3954 | 0.3230 |
| `offtarget_1_to_5mm_all_pams` | 51 | 47212 | 0.9252 | 0.9514 | 0.0534 | 0.1406 |
| `offtarget_1_to_5mm_ngg_only` | 41 | 7270 | 0.9407 | 0.8899 | 0.3040 | 0.1719 |
| `offtarget_1_to_6mm_all_pams` | 53 | 95766 | 0.9489 | 0.9253 | 0.0513 | 0.1086 |
| `offtarget_1_to_6mm_ngg_only` | 43 | 55824 | 0.9753 | 0.9294 | 0.2844 | 0.1328 |

### By Mismatch Count (Kleinstiver 2015)

| Mismatches | Active (All) | Inactive (All) | MIT AUC (All) | CFD AUC (All) | MIT AUC (NGG) | CFD AUC (NGG) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 1 | 9 | 0.5000 | 0.4444 | n/a | n/a |
| 1 | 2 | 13 | 0.1538 | 1.0000 | n/a | n/a |
| 2 | 7 | 65 | 0.7231 | 0.9560 | 0.8889 | 0.7778 |
| 3 | 18 | 871 | 0.6940 | 0.9328 | 0.7659 | 0.6917 |
| 4 | 19 | 9479 | 0.7576 | 0.9737 | 0.7865 | 0.8244 |
| 5 | 5 | 36784 | 0.8937 | 0.9829 | 0.9019 | 0.9068 |
| 6 | 2 | 48554 | 0.8770 | 0.8319 | 0.8770 | 0.8319 |

### Operating-Point Thresholds (`1-4 mm`, All PAMs, Kleinstiver 2015)

| Threshold | MIT Recall | MIT Precision | MIT FPR | CFD Recall | CFD Precision | CFD FPR |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| >= 0.01 | 0.3478 | 0.0571 | 0.025316 | 0.9783 | 0.0255 | 0.164941 |
| >= 0.02 | 0.1957 | 0.1406 | 0.005274 | 0.9348 | 0.0357 | 0.111335 |
| >= 0.05 | 0.0870 | 0.1667 | 0.001918 | 0.8261 | 0.0570 | 0.060318 |
| >= 0.10 | 0.0435 | 0.1176 | 0.001438 | 0.6522 | 0.0870 | 0.030207 |
| >= 0.20 | 0.0435 | 0.1538 | 0.001055 | 0.4348 | 0.1449 | 0.011316 |
| >= 0.50 | 0.0000 | 0.0000 | 0.000767 | 0.1522 | 0.7000 | 0.000288 |

CFD zero-collapse active sites (validated GUIDE-seq positives with `CFD == 0.0`): **1**.

## 2. Quantitative Cellular Cleavage Ranking — Tsai et al. (2015) GUIDE-seq

Source: Tsai et al. (2015) Nat Biotechnol 33:187-197 (PMID 25513782), Supplementary Table 2 (412 canonical 20-nt substitution sites across 10 guides; 30 truncated-sgRNA rows and 1 bulge/non-ACGT row(s) separated out of 443 total rows).

| Subset | Sites | MIT Spearman (Reads) | CFD Spearman (Reads) | MIT Spearman (Frac) | CFD Spearman (Frac) | High-Activity (>=1%) AUC (MIT / CFD) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `all_canonical_sites` | 412 | 0.3984 | 0.4002 | 0.4213 | 0.3979 | 0.7497 / 0.7461 |
| `offtarget_only` | 402 | 0.3544 | 0.3559 | 0.3793 | 0.3540 | 0.7235 / 0.7194 |
| `offtarget_NGG` | 348 | 0.4899 | 0.3086 | 0.5083 | 0.3131 | 0.7789 / 0.6842 |
| `offtarget_non_NGG` | 54 | 0.2276 | 0.1222 | 0.3120 | 0.0171 | 0.6928 / 0.8039 |
| `offtarget_seed_intact` | 100 | 0.3426 | 0.4761 | 0.3677 | 0.4666 | 0.6793 / 0.7398 |
| `offtarget_seed_disrupted` | 302 | 0.3232 | 0.2970 | 0.3491 | 0.3012 | 0.7001 / 0.6889 |

Tsai 2015 off-target sites with `CFD == 0.0` (e.g., non-canonical PAM or zero cell in Doench table): **5**.

## Methodological Limits

- GUIDE-seq measures wild-type SpCas9 double-strand DNA cleavage in immortalized human cell lines (U2OS/HEK293), not base-editor deamination, Cas-independent DNA/RNA off-targets, or primary-tissue editing.
- Only canonical 20-nt substitution alignments (23-nt protospacer + 3-nt PAM, A/C/G/T) are scored; truncated sgRNAs and DNA/RNA bulge off-targets are excluded from 20-nt MIT/CFD scoring and counted explicitly.
- Tsai et al. (2015) Supplementary Table 2 contains detected cleavage sites only (no unedited genomic negatives), so it calibrates quantitative read-count ranking and high-vs-low activity separation rather than genome-wide false-positive rate.
- Kleinstiver et al. (2015) covers 5 wild-type SpCas9 guides (54 active sites among 95,829 genomic candidates, where 6-mismatch candidates are predominantly NGG); pooled 1-6 mm ROC-AUC is sensitive to candidate-pool composition, so mismatch-stratified and NGG-only metrics are reported alongside pooled numbers.
- CFD scores apply Doench et al. (2016) wild-type SpCas9 PAM weights (pam_pattern='NGG'). Zero entries in Doench's empirical lookup table can assign CFD=0.0 to rare validated off-targets; those zero-collapse cases are audited explicitly.
