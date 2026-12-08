# BE-dataHIVE window-prior benchmark

Measured per-position editing fractions versus the repository's heuristic windows (CBE 4-7, ABE 4-8; 1-based).

Rows: 4034 read, 1491 usable; mapping {'expected_offset_holds': 1132, 'found_elsewhere': 100, 'grna_only_sequence': 259, 'missing': 526}.

| Group | n in | n out | mean in | mean out | median in | median out | AUC | Cohen's d |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| overall | 6518 | 23043 | 0.3615 | 0.0867 | 0.0000 | 0.0000 | 0.592 | 0.202 |
| editor class ABE | 2770 | 8260 | 0.5554 | 0.1104 | 0.0000 | 0.0000 | 0.607 | 0.247 |
| editor class CBE | 3748 | 14783 | 0.2182 | 0.0735 | 0.0000 | 0.0000 | 0.581 | 0.145 |
| study 1 | 4300 | 15700 | 0.1112 | 0.0643 | 0.0001 | 0.0000 | 0.604 | 0.305 |
| study 2 | 568 | 2130 | 0.0388 | 0.0070 | 0.0000 | 0.0000 | 0.543 | 0.553 |
| study 3 | 632 | 2008 | 2.8742 | 0.4789 | 0.0629 | 0.0310 | 0.599 | 0.554 |
| study 4 | 518 | 1705 | 0.0325 | 0.0050 | 0.0000 | 0.0000 | 0.564 | 0.437 |
| study 5 | 500 | 1500 | 0.0457 | 0.0021 | 0.0000 | 0.0000 | 0.575 | 0.638 |

Above 0.5 AUC means measured fractions are higher inside the heuristic window than outside; the effect is a sanity check on window geometry, not evidence that a window position guarantees editing.

## Limits

- Window membership is one geometric prior; it is not an efficiency prediction or a guide-ranking score.
- Only protospacer positions 1-20 with a non-null measured fraction are used; flanking Position_-11..0 and Position_21..30 are excluded.
- The sample is a deterministic fixed-offset stride (about 2000 rows per endpoint), not a uniform random sample; study and editor groups are descriptive, not population estimates.
- No abundance, sequence-context, chromatin, cell-state, PAM strength or energy terms are modelled.
- AUC here is P(in-window fraction > out-of-window fraction) with average ranks for ties; 0.5 is no discrimination.
- Positions are not filtered to the editor's editable base, so part of any window advantage reflects where editable bases are available.
