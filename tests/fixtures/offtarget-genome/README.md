# Off-target index fixture

`slice.fa` is a short **synthetic GRCh38-like** backbone (420 bp), not a genome
extract. It is byte-pinned for tests and carries one exact `+` site (`TGG` PAM),
one 2-mismatch `+` site (`AGG` PAM, also NGN-compatible), and one exact `-` site
(forward `CCT` = reverse-strand `AGG` PAM). Regenerate only intentionally; it is
used to exercise both-strand coordinate mapping without committing a genome.
