# BE-dataHIVE window-prior benchmark

Measured per-position editing fractions versus the repository's heuristic windows (CBE 4-8, ABE 4-8; 1-based). Secondary narrowed CBE window 4-7 is kept for the CGBE comparison.

Rows: 4034 read, 1491 usable before and 1967 usable after the one-mismatch mapping fix; mapping {'expected_offset_holds': 1132, 'expected_offset_one_mismatch': 476, 'found_elsewhere': 100, 'grna_only_sequence': 259, 'missing': 50}.

Detected units per study (a percent-scale study divides every record by 100): study 1=fraction (fraction-classified rows 1000, percent-classified rows 0, values divided by 1), study 2=fraction (fraction-classified rows 300, percent-classified rows 0, values divided by 1), study 3=percent (fraction-classified rows 111, percent-classified rows 339, values divided by 100), study 4=fraction (fraction-classified rows 117, percent-classified rows 0, values divided by 1), study 5=fraction (fraction-classified rows 100, percent-classified rows 0, values divided by 1).

| Group | n in | n out | mean in | mean out | median in | median out | AUC | Cohen's d |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| overall | 9835 | 29088 | 0.0687 | 0.0352 | 0.0000 | 0.0000 | 0.584 | 0.278 |
| editor class ABE | 4035 | 12055 | 0.0586 | 0.0243 | 0.0003 | 0.0000 | 0.611 | 0.357 |
| editor class CBE | 5800 | 17033 | 0.0757 | 0.0430 | 0.0000 | 0.0000 | 0.567 | 0.243 |
| CBE window cbe_4_7 | 4640 | 18193 | 0.0815 | 0.0436 | 0.0000 | 0.0000 | 0.578 | 0.282 |
| CBE window cbe_4_8 | 5800 | 17033 | 0.0757 | 0.0430 | 0.0000 | 0.0000 | 0.567 | 0.243 |
| study 1 | 5000 | 15000 | 0.1066 | 0.0637 | 0.0000 | 0.0000 | 0.592 | 0.279 |
| study 2 | 1500 | 4200 | 0.0283 | 0.0083 | 0.0000 | 0.0000 | 0.546 | 0.348 |
| study 3 | 2250 | 6750 | 0.0268 | 0.0034 | 0.0006 | 0.0003 | 0.608 | 0.614 |
| study 4 | 585 | 1638 | 0.0290 | 0.0051 | 0.0000 | 0.0000 | 0.561 | 0.378 |
| study 5 | 500 | 1500 | 0.0457 | 0.0021 | 0.0000 | 0.0000 | 0.575 | 0.638 |

Means are unit-normalized per study: a study with any measured value above 1.0 is treated as percent and every record in that study is divided by 100, including its records whose own values stay at or below 1.0. Above 0.5 AUC means measured fractions are higher inside the heuristic window than outside; the effect is a sanity check on window geometry, not evidence that a window position guarantees editing.

## Limits

- Window membership is one geometric prior; it is not an efficiency prediction or a guide-ranking score.
- Only protospacer positions 1-20 with a non-null measured fraction are used; flanking Position_-11..0 and Position_21..30 are excluded.
- The sample is a deterministic fixed-offset stride (about 2000 rows per endpoint), not a uniform random sample; study and editor groups are descriptive, not population estimates.
- No abundance, sequence-context, chromatin, cell-state, PAM strength or energy terms are modelled.
- AUC here is P(in-window fraction > out-of-window fraction) with average ranks for ties; 0.5 is no discrimination.
- Positions are not filtered to the editor's editable base, so part of any window advantage reflects where editable bases are available.
- Study 3 reports percent in Position_n while other studies report fractions; the unit scale is decided once per study (any measured value above 1.0 marks the study as percent) and every record of a percent study is divided by 100. Pooling still mixes source scales and the grouped statistics remain descriptive, not population estimates.
