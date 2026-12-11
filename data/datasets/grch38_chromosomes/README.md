# Pinned UCSC hg38 chromosomes

All 24 hg38 nuclear chromosomes (`chr1`..`chr22`, `chrX`, `chrY`) plus `chrM`,
each retrieved once from
`https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/` and retained
byte-for-byte under `raw/` with one append-only `url_file` receipt per file.
`hashes.json` maps filename to the receipt-bound SHA-256 with sorted keys.

Alternative haplotypes and unplaced/random contigs are not included. The scan
driver re-hashes every file and re-validates every receipt before building an
index; see [`docs/GENOME_WIDE_SCAN_ALL.md`](../../docs/GENOME_WIDE_SCAN_ALL.md).

```bash
PYTHONPATH=src python3 -B -m baseevidence.cli verify-datasets
```

`chr21.fa.gz` is byte-identical to the separately pinned `grch38_chr21`
sample (`c979ca1e...`) and is pinned again here so one manifest covers all 25
whole-genome inputs.
