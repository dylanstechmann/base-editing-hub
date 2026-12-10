# BE-dataHIVE window-prior benchmark

Measured per-position editing fractions versus the repository's heuristic windows (CBE 4-8, ABE 4-8; 1-based). Secondary narrowed CBE window 4-7 is kept for the CGBE comparison.

Rows: 4034 read, 1491 usable before and 1967 usable after the one-mismatch mapping fix; mapping {'expected_offset_holds': 1132, 'expected_offset_one_mismatch': 476, 'found_elsewhere': 100, 'grna_only_sequence': 259, 'missing': 50}.

Detected units per study (percent records divided by 100): study 1=fraction (fraction rows 1000, percent rows 0), study 2=fraction (fraction rows 300, percent rows 0), study 3=percent (fraction rows 111, percent rows 339), study 4=fraction (fraction rows 117, percent rows 0), study 5=fraction (fraction rows 100, percent rows 0).

| Group | n in | n out | mean in | mean out | median in | median out | AUC | Cohen's d |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| overall | 9835 | 29088 | 0.0746 | 0.0387 | 0.0000 | 0.0000 | 0.583 | 0.290 |
| editor class ABE | 4035 | 12055 | 0.0728 | 0.0323 | 0.0005 | 0.0000 | 0.607 | 0.383 |
| editor class CBE | 5800 | 17033 | 0.0759 | 0.0433 | 0.0000 | 0.0000 | 0.567 | 0.242 |
| CBE window cbe_4_7 | 4640 | 18193 | 0.0816 | 0.0439 | 0.0000 | 0.0000 | 0.578 | 0.280 |
| CBE window cbe_4_8 | 5800 | 17033 | 0.0759 | 0.0433 | 0.0000 | 0.0000 | 0.567 | 0.242 |
| study 1 | 5000 | 15000 | 0.1066 | 0.0637 | 0.0000 | 0.0000 | 0.592 | 0.279 |
| study 2 | 1500 | 4200 | 0.0283 | 0.0083 | 0.0000 | 0.0000 | 0.546 | 0.348 |
| study 3 | 2250 | 6750 | 0.0528 | 0.0186 | 0.0012 | 0.0004 | 0.600 | 0.447 |
| study 4 | 585 | 1638 | 0.0290 | 0.0051 | 0.0000 | 0.0000 | 0.561 | 0.378 |
| study 5 | 500 | 1500 | 0.0457 | 0.0021 | 0.0000 | 0.0000 | 0.575 | 0.638 |

Means are unit-normalized (percent records divided by 100). Above 0.5 AUC means measured fractions are higher inside the heuristic window than outside; the effect is a sanity check on window geometry, not evidence that a window position guarantees editing.

## Limits

- Window membership is one geometric prior; it is not an efficiency prediction or a guide-ranking score.
- Only protospacer positions 1-20 with a non-null measured fraction are used; flanking Position_-11..0 and Position_21..30 are excluded.
- The sample is a deterministic fixed-offset stride (about 2000 rows per endpoint), not a uniform random sample; study and editor groups are descriptive, not population estimates.
- No abundance, sequence-context, chromatin, cell-state, PAM strength or energy terms are modelled.
- AUC here is P(in-window fraction > out-of-window fraction) with average ranks for ties; 0.5 is no discrimination.
- Positions are not filtered to the editor's editable base, so part of any window advantage reflects where editable bases are available.
- Study 3 reports percent in Position_n while other studies report fractions; each record with any value above 1.0 is divided by 100. Pooling still mixes source scales and the grouped statistics remain descriptive, not population estimates.
