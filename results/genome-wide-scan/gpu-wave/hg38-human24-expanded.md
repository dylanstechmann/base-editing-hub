# Whole-Genome GPU Off-Target Sweep — `hg38`

- **Generated (UTC):** 2026-12-29T19:28:45Z
- **Primary chromosomes scanned:** 25 (3,088,286,401 bp; 0 non-primary contigs excluded)
- **Parameters:** `max_mismatches=4`, `max_bulges=1` (1 bp DNA + 1 bp RNA), `seed_length=8`, `score_model=both`, `max_stored_hits=100`
- **Wall time:** 8336.38 s

## PAM Family Throughput

| PAM | Side | Spacer nt | Guides | PAM Sites Scanned | GPU/Scan Wall (s) |
| --- | --- | ---: | ---: | ---: | ---: |
| `NGG` | 3prime | 20 | 24 | 303,669,022 | 368.25 |
| `NGN` | 3prime | 20 | 24 | 1,200,558,184 | 1241.60 |
| `NRN` | 3prime | 20 | 24 | 2,937,653,721 | 3014.34 |
| `NYN` | 3prime | 20 | 24 | 2,937,653,713 | 3009.51 |
| `NNGRRT` | 3prime | 21 | 23 | 85,049,283 | 157.89 |
| `TTTV` | 5prime | 20 | 18 | 135,869,230 | 290.44 |

## Per-Locus × PAM Off-Target Summary (Exact Whole-Genome Counts)

| Locus | PAM | Status | Covers Target | Ref Diff | Exact | Ungapped | DNA 1bp | RNA 1bp | MIT Spec | CFD Spec |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `herc2-rs12913832` | `NGG` | ok | yes | no | 1 | 349 | 2,573 | 6,846 | 58.92 | 3.04 |
| `herc2-rs12913832` | `NGN` | ok | yes | no | 1 | 1,226 | 11,203 | 33,581 | 24.87 | 0.64 |
| `herc2-rs12913832` | `NRN` | ok | yes | no | 2 | 3,409 | 33,248 | 93,526 | 11.78 | 0.23 |
| `herc2-rs12913832` | `NYN` | ok | yes | no | 1 | 2,332 | 20,583 | 59,924 | 16.69 | 0.43 |
| `herc2-rs12913832` | `NNGRRT` | ok | no (10bp) | no | 1 | 5 | 82 | 201 | 99.69 | 96.33 |
| `herc2-rs12913832` | `TTTV` | ok | yes | no | 1 | 189 | 1,542 | 4,976 | - | - |
| `tyr-c1205g-a` | `NGG` | ok | yes | yes | 0 | 176 | 1,774 | 5,193 | 48.80 | 4.36 |
| `tyr-c1205g-a` | `NGN` | ok | yes | yes | 0 | 378 | 3,694 | 10,831 | 34.18 | 1.72 |
| `tyr-c1205g-a` | `NRN` | ok | yes | yes | 0 | 798 | 7,416 | 25,280 | 26.79 | 1.32 |
| `tyr-c1205g-a` | `NYN` | ok | yes | yes | 0 | 878 | 7,650 | 24,356 | 32.35 | 1.48 |
| `tyr-c1205g-a` | `NNGRRT` | ok | no (33bp) | yes | 2 | 4 | 76 | 231 | 99.88 | 98.99 |
| `tyr-c1205g-a` | `TTTV` | ok | yes | yes | 0 | 45 | 586 | 1,338 | - | - |
| `pcsk9-exon1-splice` | `NGG` | ok | yes | no | 1 | 79 | 946 | 19,378 | 89.67 | 12.64 |
| `pcsk9-exon1-splice` | `NGN` | ok | yes | no | 1 | 248 | 2,554 | 26,278 | 70.00 | 4.51 |
| `pcsk9-exon1-splice` | `NRN` | ok | yes | no | 1 | 425 | 4,755 | 33,732 | 58.67 | 2.44 |
| `pcsk9-exon1-splice` | `NYN` | ok | yes | no | 1 | 308 | 3,213 | 10,969 | 58.51 | 3.14 |
| `pcsk9-exon1-splice` | `NNGRRT` | ok | yes | no | 1 | 7 | 58 | 212 | 98.50 | 62.59 |
| `pcsk9-exon1-splice` | `TTTV` | `no_pam_in_locus_window` | - | no | - | - | - | - | - | - |
| `lmna-c1824c-t` | `NGG` | ok | yes | yes | 0 | 184 | 1,605 | 3,968 | 52.22 | 8.04 |
| `lmna-c1824c-t` | `NGN` | ok | yes | yes | 0 | 2,924 | 47,965 | 33,744 | 7.64 | 0.44 |
| `lmna-c1824c-t` | `NRN` | ok | yes | yes | 0 | 5,984 | 416,044 | 53,283 | 4.73 | 0.20 |
| `lmna-c1824c-t` | `NYN` | ok | yes | yes | 0 | 1,138 | 10,351 | 28,633 | 23.29 | 0.99 |
| `lmna-c1824c-t` | `NNGRRT` | ok | no (6bp) | yes | 0 | 28 | 299 | 578 | 90.91 | 12.87 |
| `lmna-c1824c-t` | `TTTV` | `no_pam_in_locus_window` | - | yes | - | - | - | - | - | - |
| `hbg1-promoter-bcl11a` | `NGG` | ok | yes | no | 2 | 91 | 860 | 3,132 | 85.52 | 8.95 |
| `hbg1-promoter-bcl11a` | `NGN` | ok | yes | no | 2 | 364 | 3,847 | 11,751 | 56.42 | 2.63 |
| `hbg1-promoter-bcl11a` | `NRN` | ok | yes | no | 2 | 1,110 | 15,761 | 39,368 | 28.15 | 0.73 |
| `hbg1-promoter-bcl11a` | `NYN` | ok | yes | no | 2 | 869 | 14,511 | 29,845 | 32.28 | 1.03 |
| `hbg1-promoter-bcl11a` | `NNGRRT` | ok | no (4bp) | no | 2 | 23 | 142 | 323 | 96.37 | 51.42 |
| `hbg1-promoter-bcl11a` | `TTTV` | ok | yes | no | 2 | 23 | 353 | 1,193 | - | - |
| `col7a1-c5047c-t` | `NGG` | ok | yes | yes | 0 | 207 | 2,880 | 6,533 | 39.66 | 4.28 |
| `col7a1-c5047c-t` | `NGN` | ok | yes | yes | 0 | 1,073 | 10,692 | 34,012 | 21.74 | 0.65 |
| `col7a1-c5047c-t` | `NRN` | ok | yes | yes | 0 | 2,810 | 65,981 | 100,800 | 10.84 | 0.29 |
| `col7a1-c5047c-t` | `NYN` | ok | yes | yes | 0 | 2,854 | 54,901 | 355,925 | 9.97 | 0.26 |
| `col7a1-c5047c-t` | `NNGRRT` | ok | yes | yes | 0 | 20 | 298 | 650 | 60.74 | 26.49 |
| `col7a1-c5047c-t` | `TTTV` | ok | yes | yes | 0 | 84 | 23,742 | 2,700 | - | - |
| `kcnj13-c158g-a` | `NGG` | ok | yes | yes | 0 | 33 | 280 | 1,392 | 57.35 | 16.61 |
| `kcnj13-c158g-a` | `NGN` | ok | yes | yes | 0 | 94 | 1,063 | 5,103 | 50.15 | 6.61 |
| `kcnj13-c158g-a` | `NRN` | ok | yes | yes | 0 | 178 | 2,251 | 10,950 | 42.32 | 3.63 |
| `kcnj13-c158g-a` | `NYN` | ok | yes | yes | 0 | 220 | 2,224 | 12,069 | 38.45 | 2.67 |
| `kcnj13-c158g-a` | `NNGRRT` | ok | yes | yes | 0 | 3 | 6 | 82 | 59.19 | 52.42 |
| `kcnj13-c158g-a` | `TTTV` | ok | no (25bp) | yes | 1 | 323 | 2,457 | 7,801 | - | - |
| `hbb-e6v-rs334` | `NGG` | ok | yes | yes | 0 | 363 | 1,949 | 6,875 | 26.43 | 2.94 |
| `hbb-e6v-rs334` | `NGN` | ok | yes | yes | 0 | 817 | 5,488 | 21,308 | 21.21 | 0.63 |
| `hbb-e6v-rs334` | `NRN` | ok | yes | yes | 0 | 1,946 | 15,570 | 65,281 | 13.30 | 0.53 |
| `hbb-e6v-rs334` | `NYN` | ok | yes | yes | 0 | 1,338 | 13,510 | 44,347 | 19.91 | 0.82 |
| `hbb-e6v-rs334` | `NNGRRT` | ok | yes | yes | 0 | 3 | 65 | 240 | 75.77 | 57.18 |
| `hbb-e6v-rs334` | `TTTV` | ok | no (32bp) | yes | 1 | 52 | 473 | 2,538 | - | - |
| `ar-promoter-tss` | `NGG` | ok | yes | no | 1 | 114 | 1,522 | 3,757 | 85.98 | 9.53 |
| `ar-promoter-tss` | `NGN` | ok | yes | no | 1 | 875 | 14,879 | 19,273 | 23.87 | 0.96 |
| `ar-promoter-tss` | `NRN` | ok | yes | no | 1 | 3,198 | 26,369 | 149,925 | 8.94 | 0.32 |
| `ar-promoter-tss` | `NYN` | ok | yes | no | 1 | 2,314 | 19,179 | 42,493 | 18.02 | 0.42 |
| `ar-promoter-tss` | `NNGRRT` | ok | no (8bp) | no | 1 | 26 | 196 | 667 | 95.20 | 27.56 |
| `ar-promoter-tss` | `TTTV` | ok | yes | no | 1 | 81 | 793 | 2,488 | - | - |
| `dkk1-promoter-tss` | `NGG` | ok | yes | no | 1 | 418 | 2,355 | 4,683 | 39.46 | 2.96 |
| `dkk1-promoter-tss` | `NGN` | ok | yes | no | 1 | 1,448 | 9,950 | 25,296 | 19.79 | 0.70 |
| `dkk1-promoter-tss` | `NRN` | ok | yes | no | 1 | 2,098 | 15,227 | 40,277 | 14.43 | 0.43 |
| `dkk1-promoter-tss` | `NYN` | ok | yes | no | 1 | 844 | 8,739 | 27,084 | 24.00 | 1.00 |
| `dkk1-promoter-tss` | `NNGRRT` | ok | no (34bp) | no | 1 | 8 | 70 | 230 | 98.55 | 52.44 |
| `dkk1-promoter-tss` | `TTTV` | ok | no (29bp) | no | 1 | 3 | 42 | 114 | - | - |
| `b2m-exon1-splice` | `NGG` | ok | yes | no | 1 | 55 | 585 | 2,530 | 91.22 | 13.84 |
| `b2m-exon1-splice` | `NGN` | ok | yes | no | 1 | 169 | 1,931 | 10,127 | 78.31 | 4.57 |
| `b2m-exon1-splice` | `NRN` | ok | yes | no | 1 | 301 | 3,511 | 18,656 | 59.92 | 3.31 |
| `b2m-exon1-splice` | `NYN` | ok | yes | no | 1 | 848 | 8,303 | 33,625 | 31.84 | 1.15 |
| `b2m-exon1-splice` | `NNGRRT` | ok | yes | no | 1 | 17 | 147 | 541 | 97.68 | 41.92 |
| `b2m-exon1-splice` | `TTTV` | ok | no (2bp) | no | 1 | 26 | 279 | 1,524 | - | - |
| `ciita-exon3-splice` | `NGG` | ok | yes | no | 1 | 47 | 445 | 2,195 | 94.72 | 28.13 |
| `ciita-exon3-splice` | `NGN` | ok | yes | no | 1 | 226 | 3,554 | 9,200 | 61.04 | 3.96 |
| `ciita-exon3-splice` | `NRN` | ok | yes | no | 1 | 1,953 | 9,612 | 35,061 | 15.94 | 0.49 |
| `ciita-exon3-splice` | `NYN` | ok | yes | no | 1 | 656 | 6,420 | 21,674 | 34.88 | 1.15 |
| `ciita-exon3-splice` | `NNGRRT` | ok | no (18bp) | no | 1 | 19 | 194 | 642 | 97.21 | 30.85 |
| `ciita-exon3-splice` | `TTTV` | ok | yes | no | 1 | 100 | 904 | 2,437 | - | - |
| `srd5a2-exon1-splice` | `NGG` | ok | yes | no | 1 | 127 | 1,002 | 3,736 | 76.40 | 7.57 |
| `srd5a2-exon1-splice` | `NGN` | ok | yes | no | 1 | 344 | 3,321 | 11,337 | 48.14 | 2.15 |
| `srd5a2-exon1-splice` | `NRN` | ok | yes | no | 1 | 826 | 8,342 | 29,852 | 28.30 | 0.79 |
| `srd5a2-exon1-splice` | `NYN` | ok | yes | no | 1 | 652 | 7,808 | 22,771 | 34.63 | 1.07 |
| `srd5a2-exon1-splice` | `NNGRRT` | `no_pam_in_locus_window` | - | no | - | - | - | - | - | - |
| `srd5a2-exon1-splice` | `TTTV` | ok | no (11bp) | no | 1 | 8 | 97 | 283 | - | - |
| `oca2-rs1800407` | `NGG` | ok | yes | no | 1 | 77 | 1,061 | 2,835 | 91.10 | 25.53 |
| `oca2-rs1800407` | `NGN` | ok | yes | no | 1 | 155 | 1,441 | 3,846 | 70.53 | 5.96 |
| `oca2-rs1800407` | `NRN` | ok | yes | no | 1 | 257 | 2,395 | 6,657 | 63.24 | 3.76 |
| `oca2-rs1800407` | `NYN` | ok | yes | no | 1 | 285 | 2,903 | 8,733 | 76.72 | 4.81 |
| `oca2-rs1800407` | `NNGRRT` | ok | yes | no | 1 | 3 | 36 | 78 | 99.74 | 94.93 |
| `oca2-rs1800407` | `TTTV` | `no_pam_in_locus_window` | - | no | - | - | - | - | - | - |
| `apoc3-ivs2-splice` | `NGG` | ok | yes | no | 1 | 56 | 585 | 1,657 | 89.89 | 15.74 |
| `apoc3-ivs2-splice` | `NGN` | ok | yes | no | 1 | 691 | 5,898 | 17,945 | 28.11 | 0.84 |
| `apoc3-ivs2-splice` | `NRN` | ok | yes | no | 1 | 1,454 | 12,393 | 35,165 | 14.18 | 0.34 |
| `apoc3-ivs2-splice` | `NYN` | ok | yes | no | 1 | 368 | 3,848 | 10,897 | 47.61 | 1.88 |
| `apoc3-ivs2-splice` | `NNGRRT` | ok | no (8bp) | no | 1 | 91 | 1,017 | 1,397 | 74.15 | 6.90 |
| `apoc3-ivs2-splice` | `TTTV` | `no_pam_in_locus_window` | - | no | - | - | - | - | - | - |
| `idua-w402x-adar` | `NGG` | ok | yes | yes | 0 | 24 | 349 | 1,665 | 61.35 | 21.88 |
| `idua-w402x-adar` | `NGN` | ok | yes | yes | 0 | 101 | 1,226 | 9,309 | 56.59 | 7.78 |
| `idua-w402x-adar` | `NRN` | ok | yes | yes | 0 | 184 | 2,176 | 15,380 | 53.29 | 4.65 |
| `idua-w402x-adar` | `NYN` | ok | yes | yes | 0 | 995 | 8,285 | 48,770 | 20.70 | 0.70 |
| `idua-w402x-adar` | `NNGRRT` | ok | no (24bp) | yes | 1 | 5 | 64 | 137 | 99.46 | 72.10 |
| `idua-w402x-adar` | `TTTV` | `no_pam_in_locus_window` | - | yes | - | - | - | - | - | - |
| `cftr-f508del-prime` | `NGG` | ok | yes | no | 0 | 431 | 3,466 | 9,907 | 43.65 | 1.60 |
| `cftr-f508del-prime` | `NGN` | ok | yes | no | 0 | 850 | 7,021 | 25,982 | 25.68 | 0.78 |
| `cftr-f508del-prime` | `NRN` | ok | yes | no | 0 | 2,569 | 23,973 | 81,940 | 13.34 | 0.31 |
| `cftr-f508del-prime` | `NYN` | ok | yes | no | 0 | 2,414 | 23,457 | 79,027 | 12.89 | 0.33 |
| `cftr-f508del-prime` | `NNGRRT` | ok | yes | no | 0 | 14 | 167 | 527 | 93.24 | 29.85 |
| `cftr-f508del-prime` | `TTTV` | ok | no (10bp) | no | 1 | 301 | 1,876 | 6,886 | - | - |
| `oca2-promoter-tss` | `NGG` | ok | yes | no | 1 | 219 | 2,044 | 5,986 | 59.83 | 2.98 |
| `oca2-promoter-tss` | `NGN` | ok | yes | no | 1 | 678 | 6,241 | 21,646 | 48.29 | 1.04 |
| `oca2-promoter-tss` | `NRN` | ok | yes | no | 1 | 1,343 | 12,388 | 41,769 | 33.89 | 0.52 |
| `oca2-promoter-tss` | `NYN` | ok | yes | no | 1 | 970 | 9,944 | 29,302 | 37.33 | 0.81 |
| `oca2-promoter-tss` | `NNGRRT` | ok | no (5bp) | no | 1 | 6 | 31 | 112 | 99.42 | 76.59 |
| `oca2-promoter-tss` | `TTTV` | ok | no (35bp) | no | 1 | 15 | 125 | 418 | - | - |
| `fgfr3-g380r-cgbe` | `NGG` | ok | yes | yes | 0 | 115 | 987 | 2,588 | 62.57 | 8.78 |
| `fgfr3-g380r-cgbe` | `NGN` | ok | yes | yes | 0 | 269 | 2,426 | 7,128 | 34.21 | 2.54 |
| `fgfr3-g380r-cgbe` | `NRN` | ok | yes | yes | 0 | 522 | 5,785 | 14,642 | 26.53 | 1.29 |
| `fgfr3-g380r-cgbe` | `NYN` | ok | yes | yes | 0 | 459 | 5,174 | 13,403 | 34.72 | 1.63 |
| `fgfr3-g380r-cgbe` | `NNGRRT` | ok | yes | yes | 0 | 5 | 46 | 142 | 86.59 | 44.12 |
| `fgfr3-g380r-cgbe` | `TTTV` | `no_pam_in_locus_window` | - | yes | - | - | - | - | - | - |
| `trac-exon1-splice` | `NGG` | ok | yes | no | 1 | 438 | 4,003 | 7,516 | 39.90 | 1.88 |
| `trac-exon1-splice` | `NGN` | ok | yes | no | 1 | 1,326 | 9,616 | 17,048 | 18.49 | 0.46 |
| `trac-exon1-splice` | `NRN` | ok | yes | no | 1 | 2,361 | 15,370 | 34,328 | 14.03 | 0.24 |
| `trac-exon1-splice` | `NYN` | ok | yes | no | 1 | 1,429 | 12,032 | 29,923 | 23.87 | 0.61 |
| `trac-exon1-splice` | `NNGRRT` | ok | no (6bp) | no | 1 | 21 | 223 | 496 | 97.84 | 35.11 |
| `trac-exon1-splice` | `TTTV` | ok | no (14bp) | no | 1 | 33 | 299 | 710 | - | - |
| `angptl3-q135-istop` | `NGG` | ok | yes | no | 1 | 600 | 4,105 | 10,004 | 35.59 | 1.12 |
| `angptl3-q135-istop` | `NGN` | ok | yes | no | 1 | 1,993 | 44,501 | 46,611 | 17.31 | 0.44 |
| `angptl3-q135-istop` | `NRN` | ok | yes | no | 1 | 9,100 | 75,976 | 213,653 | 3.68 | 0.06 |
| `angptl3-q135-istop` | `NYN` | ok | yes | no | 1 | 11,248 | 91,967 | 251,637 | 2.78 | 0.08 |
| `angptl3-q135-istop` | `NNGRRT` | ok | yes | no | 1 | 165 | 1,307 | 3,202 | 78.10 | 2.21 |
| `angptl3-q135-istop` | `TTTV` | ok | yes | no | 1 | 507 | 3,087 | 9,040 | - | - |
| `pah-r408w-prime` | `NGG` | ok | yes | yes | 0 | 207 | 1,487 | 6,037 | 54.65 | 3.81 |
| `pah-r408w-prime` | `NGN` | ok | yes | yes | 0 | 481 | 3,913 | 15,690 | 35.59 | 2.33 |
| `pah-r408w-prime` | `NRN` | ok | yes | yes | 0 | 952 | 7,992 | 29,566 | 26.85 | 1.06 |
| `pah-r408w-prime` | `NYN` | ok | yes | yes | 0 | 847 | 8,397 | 24,762 | 27.90 | 1.06 |
| `pah-r408w-prime` | `NNGRRT` | ok | no (14bp) | yes | 1 | 1 | 15 | 56 | 100.00 | 100.00 |
| `pah-r408w-prime` | `TTTV` | ok | yes | yes | 0 | 56 | 319 | 951 | - | - |
| `aavs1-ppp1r12c-intron1` | `NGG` | ok | yes | no | 1 | 143 | 1,176 | 3,787 | 70.15 | 6.12 |
| `aavs1-ppp1r12c-intron1` | `NGN` | ok | yes | no | 1 | 635 | 5,734 | 17,329 | 33.59 | 1.24 |
| `aavs1-ppp1r12c-intron1` | `NRN` | ok | yes | no | 1 | 1,422 | 13,190 | 39,640 | 27.52 | 0.60 |
| `aavs1-ppp1r12c-intron1` | `NYN` | ok | yes | no | 1 | 1,298 | 12,209 | 36,446 | 19.45 | 0.67 |
| `aavs1-ppp1r12c-intron1` | `NNGRRT` | ok | yes | no | 1 | 12 | 92 | 315 | 98.26 | 55.30 |
| `aavs1-ppp1r12c-intron1` | `TTTV` | ok | yes | no | 1 | 49 | 482 | 1,656 | - | - |
| `ccr5-exon3-twinpe` | `NGG` | ok | yes | no | 1 | 144 | 1,311 | 4,189 | 78.05 | 5.09 |
| `ccr5-exon3-twinpe` | `NGN` | ok | yes | no | 1 | 1,588 | 10,603 | 27,647 | 15.72 | 0.54 |
| `ccr5-exon3-twinpe` | `NRN` | ok | yes | no | 1 | 3,391 | 27,042 | 71,730 | 9.00 | 0.24 |
| `ccr5-exon3-twinpe` | `NYN` | ok | yes | no | 1 | 1,447 | 16,228 | 53,157 | 23.55 | 0.68 |
| `ccr5-exon3-twinpe` | `NNGRRT` | ok | yes | no | 1 | 11 | 118 | 358 | 96.58 | 36.68 |
| `ccr5-exon3-twinpe` | `TTTV` | ok | yes | no | 1 | 70 | 897 | 2,604 | - | - |
