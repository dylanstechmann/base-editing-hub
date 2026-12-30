# Whole-Genome GPU Off-Target Sweep — `IRGSP-1.0`

- **Generated (UTC):** 2026-12-29T22:35:17Z
- **Primary chromosomes scanned:** 14 (373,870,564 bp; 49 non-primary contigs excluded)
- **Parameters:** `max_mismatches=4`, `max_bulges=1` (1 bp DNA + 1 bp RNA), `seed_length=8`, `score_model=both`, `max_stored_hits=100`
- **Wall time:** 431.99 s

## PAM Family Throughput

| PAM | Side | Spacer nt | Guides | PAM Sites Scanned | GPU/Scan Wall (s) |
| --- | --- | ---: | ---: | ---: | ---: |
| `NGG` | 3prime | 20 | 2 | 38,988,977 | 17.73 |
| `NGN` | 3prime | 20 | 2 | 162,816,646 | 71.86 |
| `NRN` | 3prime | 20 | 2 | 373,752,087 | 149.66 |
| `NYN` | 3prime | 20 | 2 | 373,752,058 | 161.32 |
| `NNGRRT` | 3prime | 21 | 2 | 9,886,242 | 5.58 |
| `TTTV` | 5prime | 20 | 1 | 14,900,427 | 10.57 |

## Per-Locus × PAM Off-Target Summary (Exact Whole-Genome Counts)

| Locus | PAM | Status | Covers Target | Ref Diff | Exact | Ungapped | DNA 1bp | RNA 1bp | MIT Spec | CFD Spec |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `osals-p171-cbe` | `NGG` | ok | yes | no | 1 | 10 | 105 | 237 | 60.42 | 39.12 |
| `osals-p171-cbe` | `NGN` | ok | yes | no | 1 | 33 | 494 | 1,047 | 58.08 | 21.91 |
| `osals-p171-cbe` | `NRN` | ok | yes | no | 1 | 62 | 840 | 1,757 | 55.44 | 12.84 |
| `osals-p171-cbe` | `NYN` | ok | yes | no | 1 | 128 | 1,558 | 4,102 | 50.62 | 10.34 |
| `osals-p171-cbe` | `NNGRRT` | ok | no (9bp) | no | 1 | 3 | 16 | 17 | 98.88 | 98.65 |
| `osals-p171-cbe` | `TTTV` | `no_pam_in_locus_window` | - | no | - | - | - | - | - | - |
| `ossd1-exon1-splice` | `NGG` | ok | yes | no | 1 | 10 | 112 | 315 | 98.51 | 70.90 |
| `ossd1-exon1-splice` | `NGN` | ok | yes | no | 1 | 22 | 300 | 531 | 97.76 | 21.86 |
| `ossd1-exon1-splice` | `NRN` | ok | yes | no | 1 | 38 | 565 | 1,311 | 95.54 | 15.45 |
| `ossd1-exon1-splice` | `NYN` | ok | yes | no | 1 | 188 | 1,668 | 5,157 | 81.59 | 4.68 |
| `ossd1-exon1-splice` | `NNGRRT` | ok | no (4bp) | no | 1 | 1 | 6 | 18 | 100.00 | 100.00 |
| `ossd1-exon1-splice` | `TTTV` | ok | yes | no | 1 | 2 | 6 | 31 | - | - |
