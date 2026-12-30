# Addgene sequence access and vector re-verification

Status: **login-gated download plus offline digest checks — in-silico only.**

Two vectors used by the bench-oligo designer,
[`#132777`](https://www.addgene.org/132777/) (`pU6-pegRNA-GG-acceptor`) and
[`#174038`](https://www.addgene.org/174038/) (`pU6-tevopreq1-GG-acceptor`), now
have their full sequences retained and verified. The remaining vector profiles
(pX459, lentiCRISPR v2 and pCMV-PE2) stay page/protocol-only.

## Why the login wall exists

Addgene asks for a free account before it serves full sequences, partly to
deter scripted bulk downloads. Registration does not require a university or
company affiliation: independent and unaffiliated researchers can register as
Academic/Non-Profit, type their own name as the organization, list a personal
repository as the website, and give a one-line research summary with themselves
as PI.

Register at <https://www.addgene.org/users/register>.

## What was obtained, and how it was checked

On 2026-12-10 both full sequences were downloaded from their Addgene sequence
pages through a logged-in free account, using each page's Sequence/GenBank
export. Each file was saved byte-for-byte, the sequence policy was accepted
where shown, and `scripts/addgene_fetch.py` later reproduced both files
byte-identically.

| Vector | GenBank bytes | Raw file | Receipt |
| --- | ---: | --- | --- |
| `#132777` | 8,296 | `data/datasets/addgene_132777/raw/132777.gbk` | `data/datasets/addgene_132777/receipt-addgene-132777.json` |
| `#174038` | 8,328 | `data/datasets/addgene_174038/raw/174038.gbk` | `data/datasets/addgene_174038/receipt-addgene-174038.json` |

Each retained file was checked against the SHA-256 pinned before the download
and against the expected BsaI cut pattern:

```sh
PYTHONPATH=src python3 -B -m baseevidence.cli verify-vector-sequence --vector 132777 --seq data/datasets/addgene_132777/raw/132777.gbk
PYTHONPATH=src python3 -B -m baseevidence.cli verify-vector-sequence --vector 174038 --seq data/datasets/addgene_174038/raw/174038.gbk
```

Both commands print `"digest_state": "match"`. The canonical digest is computed
over uppercase ACGT in the public map frame, so it equals the historical
`verified_sequence_sha256`; site scanning finds exactly the two pinned BsaI
starts (`496` and `1309` for `#132777`; `2129` and `2942` for `#174038`), with
top cuts at `490`/`1315` and `2123`/`2948` (excising an exact **825 bp** stuffer
fragment, recorded as `"excised_stuffer_bp": 825` in `data/oligo_vector_profiles.json`
so cloned `circular_size_bp` reflects stuffer excision rather than simple addition).
The `#174038` `CGCG` junction (`GGTCTC|G|CGCG|GTTCTATCTAGTTACGCGTTAAACCAACTAGAA`)
is confirmed verbatim in the retained GenBank sequence, `#174038` epegRNA/twinPE
inserts preserve the 8-nt pegLIT linker upstream of `tevopreQ1` (matching the
`synthetic_rna` transcript), and `scripts/verify_hub.py` plus GitHub Actions CI now
run `verify-vector-sequence` automatically on both pinned GenBank files. The remaining
vectors (`#132775`, `#62988`, `#52961`) stay protocol-only (`excised_stuffer_bp: null`)
until authenticated Addgene sequence downloads are run.

The 2026-12-10 exports are already in the public map frame, so
`depositor_to_map_rotation_bp` is `0` for both. Earlier provenance came from
public plasmid pages, public SnapGene map/sequence assets and depositor
protocols; the login download now supersedes that indirect route for these two
vectors.

## Credential storage

The free account credentials stay outside git in `~/.config/ai-keys.env` as
`ADDGENE_USERNAME` and `ADDGENE_PASSWORD` (names only in `.env.example`). The
helper reads them from the environment or `--username`/`--password`, logs in
once per run with the Django CSRF token and session cookie, and never prints
the password.

## Refresh runbook (preferred: scripted)

`scripts/addgene_fetch.py` is a stdlib-only helper. It fails closed on a login
wall, invalid credentials, a missing GenBank link, non-HTTPS redirects, a
download over 2 MiB, a declared `Content-Length` that does not match the bytes
received, and bodies that lack a `LOCUS` line, an `ORIGIN` block or the closing
`//` record terminator. HTML login and sequence pages are capped at 4 MiB. It
re-parses each sequence page's GenBank media link on every run: that media URL
is session-gated and cannot be reused between sessions. Downloads land in a
uniquely named partial file and only replace `<id>.gbk` after all checks pass.

```sh
set -a; . ~/.config/ai-keys.env; set +a
python3 scripts/addgene_fetch.py --id 132777,174038 --out /tmp/addgene-refresh
cmp /tmp/addgene-refresh/132777.gbk data/datasets/addgene_132777/raw/132777.gbk
cmp /tmp/addgene-refresh/174038.gbk data/datasets/addgene_174038/raw/174038.gbk
PYTHONPATH=src python3 -B -m baseevidence.cli verify-vector-sequence --vector 132777 --seq /tmp/addgene-refresh/132777.gbk
PYTHONPATH=src python3 -B -m baseevidence.cli verify-vector-sequence --vector 174038 --seq /tmp/addgene-refresh/174038.gbk
```

Both `cmp` calls should print nothing and both verifiers should report
`"digest_state": "match"`. **Stop on any mismatch** and diff the GenBank
against the committed file, comparing the map frame rather than only digests.
The fetch script itself also rejects a short body against the declared
`Content-Length` and any file without the closing `//` terminator, so a
truncated download fails before it can land.

After a clean check:

1. Copy the new files over `data/datasets/addgene_<id>/raw/<id>.gbk`; update
   `retrieved_utc`/`raw_sha256` in the receipts only if the bytes actually
   changed.
2. Refresh `sequence_access_date` on each re-verified vector and the top-level
   `access_date` in `data/oligo_vector_profiles.json`.
3. Re-run the fetch script and `verify-vector-sequence` once more after the
   metadata edits if the retained bytes changed, then rebuild the web bundle
   only when its `--check` reports it stale, and run the test suite and
   `verify_hub`:

```sh
PYTHONPATH=src python3 -B -m baseevidence.cli build-web-bundle --check
PYTHONPATH=src python3 -B -m unittest discover -s tests -v
python3 -B scripts/verify_hub.py
```

## Manual fallback

If the helper breaks because the page layout changes, the browser route still
works: sign in, open `https://www.addgene.org/<id>/sequences/`, choose the
Sequence/GenBank export, accept the sequence policy if shown, save the bytes
as `data/datasets/addgene_<id>/raw/<id>.gbk`, then run the same `cmp` and
`verify-vector-sequence` steps.

Sequence downloads and copies remain login-gated for anonymous visitors, so a
plain `curl` of the page only returns the login shell.

## Optional Developer API

Addgene runs a separate Developers Portal at <https://developers.addgene.org>.
A token would let a script re-fetch sequences, but it needs a free account, a
per-scope access request, Addgene's data licence and roughly a five-day review;
tokens expire after about a year. Request only the `sequences` scope and keep
the token in `ADDGENE_API_KEY` (see `.env.example`). The manual download works
without it, so the token is an optional upgrade, not a prerequisite; the scripted session refresh above needs no token.

The Addgene MCP connector is **not** the Developer API: it is read-only catalog
search plus GenBank links and still needs a session for the download.

## Honest limits

- In-silico only: no wet-lab sequence prep, digest or cloning validation.
- Only `#132777` and `#174038` have a pinned sequence digest; pX459,
  lentiCRISPR v2 and pCMV-PE2 remain page/protocol-only.
- A receipt and digest prove which bytes this repository retained, not that
  Addgene's record is complete, current or licensed for redistribution.
- Anonymous access can change at any time; a login is required for every
  re-verification.
