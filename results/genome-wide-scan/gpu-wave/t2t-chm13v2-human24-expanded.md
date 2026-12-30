# Whole-Genome GPU Off-Target Sweep — `T2T-CHM13v2.0`

- **Generated (UTC):** 2026-12-29T22:22:54Z
- **Primary chromosomes scanned:** 25 (3,117,292,070 bp; 0 non-primary contigs excluded)
- **Parameters:** `max_mismatches=4`, `max_bulges=1` (1 bp DNA + 1 bp RNA), `seed_length=8`, `score_model=both`, `max_stored_hits=100`
- **Wall time:** 10371.60 s

## PAM Family Throughput

| PAM | Side | Spacer nt | Guides | PAM Sites Scanned | GPU/Scan Wall (s) |
| --- | --- | ---: | ---: | ---: | ---: |
| `NGG` | 3prime | 20 | 24 | 323,392,107 | 490.51 |
| `NGN` | 3prime | 20 | 24 | 1,270,419,239 | 1693.02 |
| `NRN` | 3prime | 20 | 24 | 3,117,291,688 | 3630.40 |
| `NYN` | 3prime | 20 | 24 | 3,117,291,402 | 3624.36 |
| `NNGRRT` | 3prime | 21 | 23 | 99,696,711 | 207.40 |
| `TTTV` | 5prime | 20 | 18 | 141,511,524 | 349.62 |

## Per-Locus × PAM Off-Target Summary (Exact Whole-Genome Counts)

| Locus | PAM | Status | Covers Target | Ref Diff | Exact | Ungapped | DNA 1bp | RNA 1bp | MIT Spec | CFD Spec |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `herc2-rs12913832` | `NGG` | ok | yes | no | 0 | 353 | 2,612 | 6,923 | 37.03 | 2.89 |
| `herc2-rs12913832` | `NGN` | ok | yes | no | 0 | 1,233 | 11,496 | 33,750 | 21.57 | 0.62 |
| `herc2-rs12913832` | `NRN` | ok | yes | no | 1 | 3,462 | 34,472 | 94,370 | 11.00 | 0.22 |
| `herc2-rs12913832` | `NYN` | ok | yes | no | 0 | 2,337 | 20,749 | 61,125 | 14.99 | 0.42 |
| `herc2-rs12913832` | `NNGRRT` | ok | no (10bp) | no | 1 | 5 | 83 | 204 | 99.69 | 96.33 |
| `herc2-rs12913832` | `TTTV` | ok | yes | no | 0 | 187 | 1,556 | 5,076 | - | - |
| `tyr-c1205g-a` | `NGG` | ok | yes | yes | 0 | 176 | 1,791 | 5,272 | 49.28 | 4.34 |
| `tyr-c1205g-a` | `NGN` | ok | yes | yes | 0 | 389 | 3,787 | 10,999 | 34.02 | 1.67 |
| `tyr-c1205g-a` | `NRN` | ok | yes | yes | 0 | 859 | 7,581 | 25,809 | 22.16 | 1.13 |
| `tyr-c1205g-a` | `NYN` | ok | yes | yes | 0 | 878 | 7,994 | 24,839 | 32.50 | 1.48 |
| `tyr-c1205g-a` | `NNGRRT` | ok | no (33bp) | yes | 2 | 4 | 75 | 234 | 99.88 | 98.99 |
| `tyr-c1205g-a` | `TTTV` | ok | yes | yes | 0 | 47 | 625 | 1,365 | - | - |
| `pcsk9-exon1-splice` | `NGG` | ok | yes | no | 1 | 80 | 955 | 19,756 | 89.42 | 12.76 |
| `pcsk9-exon1-splice` | `NGN` | ok | yes | no | 1 | 250 | 2,568 | 27,204 | 69.68 | 4.51 |
| `pcsk9-exon1-splice` | `NRN` | ok | yes | no | 1 | 421 | 4,851 | 34,778 | 58.63 | 2.51 |
| `pcsk9-exon1-splice` | `NYN` | ok | yes | no | 1 | 301 | 3,249 | 11,117 | 58.74 | 3.16 |
| `pcsk9-exon1-splice` | `NNGRRT` | ok | yes | no | 1 | 7 | 56 | 212 | 98.50 | 62.59 |
| `pcsk9-exon1-splice` | `TTTV` | `no_pam_in_locus_window` | - | no | - | - | - | - | - | - |
| `lmna-c1824c-t` | `NGG` | ok | yes | yes | 0 | 174 | 1,611 | 4,063 | 52.52 | 8.25 |
| `lmna-c1824c-t` | `NGN` | ok | yes | yes | 0 | 2,944 | 48,675 | 34,481 | 7.64 | 0.44 |
| `lmna-c1824c-t` | `NRN` | ok | yes | yes | 0 | 5,992 | 420,530 | 54,431 | 4.73 | 0.20 |
| `lmna-c1824c-t` | `NYN` | ok | yes | yes | 0 | 1,149 | 10,419 | 29,181 | 23.05 | 0.97 |
| `lmna-c1824c-t` | `NNGRRT` | ok | no (6bp) | yes | 0 | 28 | 301 | 590 | 90.91 | 12.87 |
| `lmna-c1824c-t` | `TTTV` | `no_pam_in_locus_window` | - | yes | - | - | - | - | - | - |
| `hbg1-promoter-bcl11a` | `NGG` | ok | yes | no | 2 | 92 | 859 | 3,132 | 85.50 | 8.93 |
| `hbg1-promoter-bcl11a` | `NGN` | ok | yes | no | 2 | 368 | 3,905 | 11,836 | 55.31 | 2.58 |
| `hbg1-promoter-bcl11a` | `NRN` | ok | yes | no | 2 | 1,132 | 16,214 | 41,137 | 27.69 | 0.72 |
| `hbg1-promoter-bcl11a` | `NYN` | ok | yes | no | 2 | 868 | 14,825 | 30,476 | 32.80 | 1.04 |
| `hbg1-promoter-bcl11a` | `NNGRRT` | ok | no (4bp) | no | 2 | 24 | 150 | 325 | 96.09 | 48.67 |
| `hbg1-promoter-bcl11a` | `TTTV` | ok | yes | no | 2 | 21 | 357 | 1,212 | - | - |
| `col7a1-c5047c-t` | `NGG` | ok | yes | yes | 0 | 204 | 3,399 | 6,594 | 39.72 | 4.30 |
| `col7a1-c5047c-t` | `NGN` | ok | yes | yes | 0 | 1,095 | 13,068 | 34,230 | 21.60 | 0.64 |
| `col7a1-c5047c-t` | `NRN` | ok | yes | yes | 0 | 2,869 | 67,230 | 102,142 | 10.47 | 0.28 |
| `col7a1-c5047c-t` | `NYN` | ok | yes | yes | 0 | 2,906 | 58,425 | 359,098 | 9.77 | 0.26 |
| `col7a1-c5047c-t` | `NNGRRT` | ok | yes | yes | 0 | 20 | 307 | 654 | 60.74 | 26.49 |
| `col7a1-c5047c-t` | `TTTV` | ok | yes | yes | 0 | 83 | 24,067 | 2,733 | - | - |
| `kcnj13-c158g-a` | `NGG` | ok | yes | yes | 0 | 34 | 284 | 1,435 | 57.26 | 16.49 |
| `kcnj13-c158g-a` | `NGN` | ok | yes | yes | 0 | 96 | 1,089 | 5,238 | 50.02 | 6.57 |
| `kcnj13-c158g-a` | `NRN` | ok | yes | yes | 0 | 185 | 2,313 | 11,782 | 42.00 | 3.60 |
| `kcnj13-c158g-a` | `NYN` | ok | yes | yes | 0 | 7,740 | 2,348 | 26,509 | 1.60 | 0.09 |
| `kcnj13-c158g-a` | `NNGRRT` | ok | yes | yes | 0 | 3 | 6 | 163 | 59.19 | 52.42 |
| `kcnj13-c158g-a` | `TTTV` | ok | no (25bp) | yes | 1 | 325 | 2,493 | 7,857 | - | - |
| `hbb-e6v-rs334` | `NGG` | ok | yes | yes | 0 | 361 | 1,957 | 7,688 | 35.41 | 2.99 |
| `hbb-e6v-rs334` | `NGN` | ok | yes | yes | 0 | 834 | 5,537 | 21,450 | 21.00 | 0.62 |
| `hbb-e6v-rs334` | `NRN` | ok | yes | yes | 0 | 1,961 | 17,253 | 66,618 | 14.57 | 0.53 |
| `hbb-e6v-rs334` | `NYN` | ok | yes | yes | 0 | 1,343 | 13,650 | 47,182 | 22.54 | 0.82 |
| `hbb-e6v-rs334` | `NNGRRT` | ok | yes | yes | 0 | 3 | 67 | 271 | 75.77 | 57.18 |
| `hbb-e6v-rs334` | `TTTV` | ok | no (32bp) | yes | 1 | 51 | 516 | 2,567 | - | - |
| `ar-promoter-tss` | `NGG` | ok | yes | no | 1 | 116 | 1,563 | 3,798 | 85.87 | 9.34 |
| `ar-promoter-tss` | `NGN` | ok | yes | no | 1 | 1,203 | 16,124 | 20,245 | 20.46 | 0.88 |
| `ar-promoter-tss` | `NRN` | ok | yes | no | 1 | 3,351 | 28,709 | 155,585 | 8.89 | 0.29 |
| `ar-promoter-tss` | `NYN` | ok | yes | no | 1 | 2,651 | 20,156 | 45,386 | 17.63 | 0.39 |
| `ar-promoter-tss` | `NNGRRT` | ok | no (8bp) | no | 1 | 25 | 196 | 666 | 95.34 | 30.71 |
| `ar-promoter-tss` | `TTTV` | ok | yes | no | 1 | 89 | 812 | 2,528 | - | - |
| `dkk1-promoter-tss` | `NGG` | ok | yes | no | 1 | 670 | 2,963 | 6,357 | 24.53 | 1.80 |
| `dkk1-promoter-tss` | `NGN` | ok | yes | no | 1 | 1,585 | 11,543 | 29,514 | 17.26 | 0.61 |
| `dkk1-promoter-tss` | `NRN` | ok | yes | no | 1 | 2,367 | 18,033 | 47,332 | 12.33 | 0.36 |
| `dkk1-promoter-tss` | `NYN` | ok | yes | no | 1 | 834 | 8,835 | 27,817 | 24.07 | 1.01 |
| `dkk1-promoter-tss` | `NNGRRT` | ok | no (34bp) | no | 1 | 9 | 69 | 257 | 98.50 | 52.44 |
| `dkk1-promoter-tss` | `TTTV` | ok | no (29bp) | no | 1 | 3 | 40 | 130 | - | - |
| `b2m-exon1-splice` | `NGG` | ok | yes | no | 1 | 55 | 595 | 2,531 | 91.22 | 13.90 |
| `b2m-exon1-splice` | `NGN` | ok | yes | no | 1 | 177 | 1,958 | 10,165 | 77.98 | 4.25 |
| `b2m-exon1-splice` | `NRN` | ok | yes | no | 1 | 308 | 3,609 | 18,939 | 60.02 | 3.27 |
| `b2m-exon1-splice` | `NYN` | ok | yes | no | 1 | 848 | 8,379 | 35,167 | 31.75 | 1.14 |
| `b2m-exon1-splice` | `NNGRRT` | ok | yes | no | 1 | 18 | 152 | 754 | 98.03 | 41.72 |
| `b2m-exon1-splice` | `TTTV` | ok | no (2bp) | no | 1 | 26 | 277 | 1,536 | - | - |
| `ciita-exon3-splice` | `NGG` | ok | yes | no | 1 | 49 | 449 | 2,273 | 94.55 | 23.57 |
| `ciita-exon3-splice` | `NGN` | ok | yes | no | 1 | 232 | 3,552 | 9,279 | 60.92 | 3.87 |
| `ciita-exon3-splice` | `NRN` | ok | yes | no | 1 | 1,982 | 9,787 | 35,552 | 15.80 | 0.49 |
| `ciita-exon3-splice` | `NYN` | ok | yes | no | 1 | 669 | 6,503 | 21,899 | 34.69 | 1.15 |
| `ciita-exon3-splice` | `NNGRRT` | ok | no (18bp) | no | 1 | 19 | 198 | 655 | 97.21 | 30.85 |
| `ciita-exon3-splice` | `TTTV` | ok | yes | no | 1 | 113 | 909 | 2,525 | - | - |
| `srd5a2-exon1-splice` | `NGG` | ok | yes | no | 0 | 130 | 1,011 | 3,769 | 75.09 | 7.53 |
| `srd5a2-exon1-splice` | `NGN` | ok | yes | no | 1 | 344 | 3,319 | 11,407 | 49.25 | 2.16 |
| `srd5a2-exon1-splice` | `NRN` | ok | yes | no | 1 | 823 | 8,392 | 30,178 | 28.81 | 0.79 |
| `srd5a2-exon1-splice` | `NYN` | ok | yes | no | 1 | 646 | 7,862 | 22,905 | 34.71 | 1.08 |
| `srd5a2-exon1-splice` | `NNGRRT` | `no_pam_in_locus_window` | - | no | - | - | - | - | - | - |
| `srd5a2-exon1-splice` | `TTTV` | ok | no (11bp) | no | 0 | 8 | 103 | 285 | - | - |
| `oca2-rs1800407` | `NGG` | ok | yes | no | 1 | 78 | 1,082 | 2,864 | 91.08 | 24.61 |
| `oca2-rs1800407` | `NGN` | ok | yes | no | 1 | 156 | 1,702 | 4,916 | 70.38 | 5.88 |
| `oca2-rs1800407` | `NRN` | ok | yes | no | 1 | 256 | 2,672 | 7,994 | 63.31 | 3.74 |
| `oca2-rs1800407` | `NYN` | ok | yes | no | 1 | 290 | 3,155 | 9,549 | 76.19 | 4.72 |
| `oca2-rs1800407` | `NNGRRT` | ok | yes | no | 1 | 3 | 34 | 80 | 99.74 | 94.93 |
| `oca2-rs1800407` | `TTTV` | `no_pam_in_locus_window` | - | no | - | - | - | - | - | - |
| `apoc3-ivs2-splice` | `NGG` | ok | yes | no | 1 | 58 | 596 | 1,671 | 88.57 | 15.12 |
| `apoc3-ivs2-splice` | `NGN` | ok | yes | no | 1 | 698 | 5,956 | 18,156 | 28.06 | 0.82 |
| `apoc3-ivs2-splice` | `NRN` | ok | yes | no | 1 | 1,466 | 12,458 | 35,620 | 14.22 | 0.34 |
| `apoc3-ivs2-splice` | `NYN` | ok | yes | no | 1 | 368 | 3,906 | 11,139 | 47.59 | 1.89 |
| `apoc3-ivs2-splice` | `NNGRRT` | ok | no (8bp) | no | 1 | 90 | 1,060 | 1,670 | 74.42 | 7.15 |
| `apoc3-ivs2-splice` | `TTTV` | `no_pam_in_locus_window` | - | no | - | - | - | - | - | - |
| `idua-w402x-adar` | `NGG` | ok | yes | yes | 0 | 25 | 352 | 1,672 | 61.28 | 21.76 |
| `idua-w402x-adar` | `NGN` | ok | yes | yes | 0 | 101 | 1,268 | 9,608 | 56.55 | 7.83 |
| `idua-w402x-adar` | `NRN` | ok | yes | yes | 0 | 184 | 2,215 | 15,720 | 53.13 | 4.67 |
| `idua-w402x-adar` | `NYN` | ok | yes | yes | 0 | 1,060 | 8,529 | 49,930 | 20.05 | 0.65 |
| `idua-w402x-adar` | `NNGRRT` | ok | no (24bp) | yes | 1 | 5 | 63 | 356 | 99.46 | 72.10 |
| `idua-w402x-adar` | `TTTV` | `no_pam_in_locus_window` | - | yes | - | - | - | - | - | - |
| `cftr-f508del-prime` | `NGG` | ok | yes | no | 0 | 433 | 3,480 | 9,978 | 43.59 | 1.59 |
| `cftr-f508del-prime` | `NGN` | ok | yes | no | 0 | 857 | 7,136 | 26,688 | 25.71 | 0.77 |
| `cftr-f508del-prime` | `NRN` | ok | yes | no | 0 | 2,605 | 24,510 | 104,557 | 13.29 | 0.31 |
| `cftr-f508del-prime` | `NYN` | ok | yes | no | 0 | 2,441 | 23,690 | 79,757 | 12.86 | 0.33 |
| `cftr-f508del-prime` | `NNGRRT` | ok | yes | no | 0 | 14 | 168 | 529 | 93.17 | 31.24 |
| `cftr-f508del-prime` | `TTTV` | ok | no (10bp) | no | 1 | 309 | 1,908 | 7,001 | - | - |
| `oca2-promoter-tss` | `NGG` | ok | yes | no | 1 | 217 | 2,053 | 6,215 | 60.09 | 3.01 |
| `oca2-promoter-tss` | `NGN` | ok | yes | no | 1 | 673 | 6,485 | 21,811 | 48.43 | 1.05 |
| `oca2-promoter-tss` | `NRN` | ok | yes | no | 1 | 1,337 | 12,630 | 42,462 | 33.89 | 0.52 |
| `oca2-promoter-tss` | `NYN` | ok | yes | no | 1 | 963 | 10,000 | 30,112 | 37.39 | 0.82 |
| `oca2-promoter-tss` | `NNGRRT` | ok | no (5bp) | no | 1 | 6 | 31 | 112 | 99.42 | 76.59 |
| `oca2-promoter-tss` | `TTTV` | ok | no (35bp) | no | 1 | 14 | 124 | 424 | - | - |
| `fgfr3-g380r-cgbe` | `NGG` | ok | yes | yes | 0 | 112 | 992 | 2,866 | 62.19 | 8.76 |
| `fgfr3-g380r-cgbe` | `NGN` | ok | yes | yes | 0 | 267 | 2,444 | 7,443 | 34.38 | 2.55 |
| `fgfr3-g380r-cgbe` | `NRN` | ok | yes | yes | 0 | 514 | 5,645 | 14,911 | 26.77 | 1.31 |
| `fgfr3-g380r-cgbe` | `NYN` | ok | yes | yes | 0 | 458 | 5,210 | 13,833 | 34.60 | 1.63 |
| `fgfr3-g380r-cgbe` | `NNGRRT` | ok | yes | yes | 0 | 5 | 40 | 141 | 86.59 | 44.12 |
| `fgfr3-g380r-cgbe` | `TTTV` | `no_pam_in_locus_window` | - | yes | - | - | - | - | - | - |
| `trac-exon1-splice` | `NGG` | ok | yes | no | 1 | 439 | 4,054 | 7,541 | 39.60 | 1.85 |
| `trac-exon1-splice` | `NGN` | ok | yes | no | 1 | 1,330 | 10,105 | 17,310 | 18.44 | 0.46 |
| `trac-exon1-splice` | `NRN` | ok | yes | no | 1 | 2,418 | 15,843 | 34,788 | 13.57 | 0.24 |
| `trac-exon1-splice` | `NYN` | ok | yes | no | 1 | 1,476 | 12,223 | 32,166 | 23.72 | 0.58 |
| `trac-exon1-splice` | `NNGRRT` | ok | no (6bp) | no | 1 | 22 | 223 | 498 | 97.79 | 34.83 |
| `trac-exon1-splice` | `TTTV` | ok | no (14bp) | no | 1 | 33 | 302 | 726 | - | - |
| `angptl3-q135-istop` | `NGG` | ok | yes | no | 1 | 597 | 4,161 | 10,049 | 35.72 | 1.13 |
| `angptl3-q135-istop` | `NGN` | ok | yes | no | 1 | 2,030 | 56,952 | 48,224 | 16.77 | 0.43 |
| `angptl3-q135-istop` | `NRN` | ok | yes | no | 1 | 9,254 | 76,738 | 215,774 | 3.64 | 0.06 |
| `angptl3-q135-istop` | `NYN` | ok | yes | no | 1 | 11,251 | 92,732 | 254,264 | 2.80 | 0.08 |
| `angptl3-q135-istop` | `NNGRRT` | ok | yes | no | 1 | 168 | 1,328 | 3,206 | 79.93 | 2.18 |
| `angptl3-q135-istop` | `TTTV` | ok | yes | no | 1 | 497 | 3,125 | 9,099 | - | - |
| `pah-r408w-prime` | `NGG` | ok | yes | yes | 0 | 205 | 1,498 | 6,070 | 54.77 | 3.92 |
| `pah-r408w-prime` | `NGN` | ok | yes | yes | 0 | 475 | 3,962 | 15,808 | 35.64 | 2.36 |
| `pah-r408w-prime` | `NRN` | ok | yes | yes | 0 | 944 | 8,074 | 29,836 | 26.93 | 1.06 |
| `pah-r408w-prime` | `NYN` | ok | yes | yes | 0 | 880 | 8,535 | 25,046 | 27.73 | 1.05 |
| `pah-r408w-prime` | `NNGRRT` | ok | no (14bp) | yes | 1 | 1 | 16 | 57 | 100.00 | 100.00 |
| `pah-r408w-prime` | `TTTV` | ok | yes | yes | 0 | 62 | 319 | 951 | - | - |
| `aavs1-ppp1r12c-intron1` | `NGG` | ok | yes | no | 1 | 141 | 1,175 | 3,817 | 69.55 | 6.06 |
| `aavs1-ppp1r12c-intron1` | `NGN` | ok | yes | no | 1 | 648 | 5,814 | 17,846 | 33.50 | 1.22 |
| `aavs1-ppp1r12c-intron1` | `NRN` | ok | yes | no | 1 | 1,426 | 13,340 | 40,278 | 27.50 | 0.61 |
| `aavs1-ppp1r12c-intron1` | `NYN` | ok | yes | no | 1 | 1,316 | 12,530 | 37,274 | 19.08 | 0.66 |
| `aavs1-ppp1r12c-intron1` | `NNGRRT` | ok | yes | no | 1 | 12 | 92 | 528 | 98.26 | 55.30 |
| `aavs1-ppp1r12c-intron1` | `TTTV` | ok | yes | no | 1 | 51 | 479 | 1,673 | - | - |
| `ccr5-exon3-twinpe` | `NGG` | ok | yes | no | 1 | 143 | 1,320 | 4,279 | 78.36 | 5.24 |
| `ccr5-exon3-twinpe` | `NGN` | ok | yes | no | 1 | 1,616 | 10,634 | 27,686 | 15.64 | 0.53 |
| `ccr5-exon3-twinpe` | `NRN` | ok | yes | no | 1 | 3,435 | 27,256 | 71,989 | 8.92 | 0.23 |
| `ccr5-exon3-twinpe` | `NYN` | ok | yes | no | 1 | 1,452 | 16,804 | 53,640 | 23.54 | 0.68 |
| `ccr5-exon3-twinpe` | `NNGRRT` | ok | yes | no | 1 | 11 | 116 | 365 | 96.58 | 36.68 |
| `ccr5-exon3-twinpe` | `TTTV` | ok | yes | no | 1 | 93 | 987 | 2,675 | - | - |
