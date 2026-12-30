# Cross-Repository Hub Map

`base-editing-hub` serves as the shared CRISPR, base-editing, prime-editing,
RNA-editing, and epigenetic-editing reference for sibling projects in this
workspace. Each sibling remains an independent Git repository with its own
history, tests, and domain models; links between repositories stay explicit and
link-only (no runtime cross-repo imports or silent borrowing of evidence).

## Active sibling links

| Sibling repository | Application guide here | Primary CRISPR / editing questions |
|---|---|---|
| [`reversible-iris-color-change`](https://github.com/dylanstechmann/reversible-iris-color-change) | [`applications/iris-color-change.md`](applications/iris-color-change.md) | Permanent DNA edits (`HERC2` `rs12913832`, `TYR`, `OCA2`) vs reversible CRISPRi / epigenetic / ADAR RNA modulation for bidirectional eye-color control |
| [`anagen`](https://github.com/dylanstechmann/anagen) | [`applications/balding-and-hair-follicles.md`](applications/balding-and-hair-follicles.md) | Follicle signaling targets (`AR`, `SRD5A2`, `DKK1`/`SFRP1`/Wnt, `PTGDS`), dermal papilla / HFSC ex vivo editing, and topical/dermal delivery barriers |
| [`regen-workbench`](https://github.com/dylanstechmann/regen-workbench), [`geroscience-compound-atlas`](https://github.com/dylanstechmann/geroscience-compound-atlas), [`bioprinting-workbench`](https://github.com/dylanstechmann/bioprinting-workbench) | [`applications/regenerative-medicine-and-aging.md`](applications/regenerative-medicine-and-aging.md) | Monogenic repair & tissue constructs (`COL7A1`, `KCNJ13`, `LMNA`), liver LNP clinical precedents (`PCSK9`), ex vivo engineered grafts, somatic mosaicism limits, and the nonduplication boundary that somatic aging/function/exposure/immune evidence does not establish reproductive or descendant outcomes |
| [`artificial-womb-models`](https://github.com/dylanstechmann/artificial-womb-models) | [`applications/artificial-wombs-and-ivf.md`](applications/artificial-wombs-and-ivf.md) | Pre-implantation / embryo & gamete genetics landscape, PGT vs base/prime editing literature, DSB chromothripsis vs mosaicism and embryo GOTI off-target benchmarks, plus link-only reproductive/developmental research evidence intake; artificial-womb and embryo culture remain research models, never equivalent gestation, human pregnancy readiness, or clinical use |
| [`rural-florida-agriculture`](https://github.com/dylanstechmann/rural-florida-agriculture), [`habitat-resource-sandbox`](https://github.com/dylanstechmann/habitat-resource-sandbox) | [`applications/crops-and-habitats.md`](applications/crops-and-habitats.md) | Crop-plant base editing (`Zong 2017`, `Jin 2019`, `Tra 2021`), agronomic denominator gaps, and separation from controlled-environment engineering |

## Evidence boundary rule

Sibling repositories may reference guides, tools, and SHA-256 digests from
`base-editing-hub`, and `applications/` summarizes how editing modalities apply
to each track — while keeping `data/studies.json` and `data/outcomes.json`
strictly bound to primary peer-reviewed editing sources rather than sibling
simulations or hypotheses. The
[`reproductive/developmental empirical guide`](docs/REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md)
is likewise a native declared-record contract, not an import of sibling data or
a cross-repository lifecycle model. It makes no plant, risk-estimate, cosmetic,
bioprinting, equivalent-gestation, human-pregnancy-readiness, or clinical claim;
its committed demo is visibly SYNTHETIC TEST-ONLY, empty/failing/`not_assessed`.
