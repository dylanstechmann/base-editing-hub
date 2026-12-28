"""Canonical SHA-256 pin registry for committed Wave 16-29 ledger and empirical demos.

Centralizes committed artifact, ledger request, native demo input, and deterministic
`/1` composed ledger output digests so wave regression tests share one source of truth
without duplicating pin dictionaries.
"""

from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
EXAMPLES_DIR = REPO_ROOT / "examples"
LEDGER_EXAMPLE_DIR = EXAMPLES_DIR / "cross_model_safety_ledger"

ROOT_LEDGER_DEMO_NAMES: frozenset[str] = frozenset({
    "regenerative_repair_empirical_ledger_demo.json",
    "combination_interaction_empirical_ledger_demo.json",
    "genomic_instability_oncogenic_empirical_ledger_demo.json",
    "delivery_cell_coverage_empirical_ledger_demo.json",
})

# (introducing_wave, filename, sha256) — 31 committed /1 artifacts & requests
ARTIFACT_REQUEST_PIN_RECORDS: tuple[tuple[int, str, str], ...] = (
    (16, "calibration.json", "e9c2321db31c112eca9b499bf7824860d4f850096e0a3d78925137bf546828f8"),
    (16, "clonal.json", "82b2c9a8d0c964e2362e370b4f4232cb1965a40bacbc982fb74fb81d71bca900"),
    (16, "epigenetic.json", "7737c956a50afce7331e3425ebe8099a1cc4ae764861c97c0cfef20547a613f5"),
    (16, "pigmentation.json", "1917b36f776a3cd408e3776328f738724e587b3461d8f08a3a53c8a0d74adc9d"),
    (16, "spatial.json", "e9b97a266f557396252ca3f1b0c0092c185d0ad13197cabeb9944984c1cd1608"),
    (16, "request.json", "70c85766e50246e632600f6a1aa6e1fa5256a7ed087dd68195fe14bf2049e376"),
    (17, "clonal_spatial_empirical.json", "f82108b4c621b5702226181640dae464236b5a219598bcc72e7125a0ba51dc08"),
    (18, "chromatin_multiomic_empirical.json", "108f9eacf549265d397b01bd831f9b18761bae2712e240443c707f4f99f687ab"),
    (18, "request_chromatin_multiomic.json", "d365587a2a8fa240dd2e9c36052e2163c3696169dbeba3fceb47d1f69e148436"),
    (19, "organismal_function_empirical.json", "619adaec0c36aa7063137aabc29d814be0073af075c13ea3420dd1770e572184"),
    (19, "request_organismal_function.json", "538f84287c4cbe1bf4310aed0cb9c57b749ad4f11e557106c1727a644c0670f9"),
    (20, "pigmentation_empirical.json", "fc4fa2d0dcf4e984195234b177dfbd78a9b34d81402c333adec96d7e0e44c881"),
    (20, "request_pigmentation_empirical.json", "a7bcbcbaba5d86e4a885a9baa37e9110ed46f9866f28775908d37708e59a6aaf"),
    (21, "organismal_exposure_empirical.json", "452f543d3d2b99ff6ba2e9e5d84c058e7e7a25aa9b1cf4754e6e42ac5e1c9070"),
    (21, "request_organismal_exposure.json", "6f34cfe0ccac4f614db017f5173004016a821bcbaf078c8c9561d878263efc6a"),
    (22, "immune_pathology_empirical.json", "40dc8fc0ce96bbba1363ea1408e9e0ee8b5b3cf357dd89694ef85725a95e38e2"),
    (22, "request_immune_pathology.json", "f3468a9a17931143a3204f7913f3becae2edbe84008436f5bbfaf839aa0601da"),
    (23, "reproductive_developmental_empirical.json", "7fbbb72c63eedc51235ceedf091daa387f39ecc63a8a907fb56e2855994170b5"),
    (23, "request_reproductive_developmental.json", "69bb8161c3213c5ace920f2cac93499139c1730c8f2de5cf9e233134bbba0637"),
    (24, "plant_regeneration_generational_empirical.json", "4e32df7f1961486cd31f10645dfded6489cf8cb4c30cae8cec65ce6c64495f02"),
    (24, "request_plant_regeneration_generational.json", "e4fda03e5a002f94a218e65831c76410d1798b161a7338f43c05f58cf2f88927"),
    (25, "longevity_aging_empirical.json", "c66c966113e8dabfca5e55a7c26645a6bf8b76844e1fc830420bdffdbdc109e2"),
    (25, "request_longevity_aging.json", "e8c9537b434b77620df100cc31cd80761e73a8cf0458559524f9d97c90e26cde"),
    (26, "regenerative_repair_empirical.json", "b10067c0f0e8da21cae5b06b098d963fd3845a5bd06155448575fdfa79bc3bf4"),
    (26, "regenerative_repair_empirical_ledger_demo.json", "d0b6c51e917d56629211627c085eac5375fef0fdea2a7da20b0b303b995b710a"),
    (27, "combination_interaction_empirical.json", "caa28a358b7e4b206e17125b4da3741efa9af2aa46c241bbfb7359ea4a5eea0b"),
    (27, "combination_interaction_empirical_ledger_demo.json", "7c9b1d067f0dd81d1ff34f15c624d684ef8aa616148a07461542098967ee362e"),
    (28, "genomic_instability_oncogenic_empirical.json", "87d846aedf217ed24807e9b5d620a1879cfb2c99c19e68c6e0c9973278ba084d"),
    (28, "genomic_instability_oncogenic_empirical_ledger_demo.json", "7e24c5a88ef7d735c0d0a767f928edd67f137bcbd641442a94f551c7aebb2fc5"),
    (29, "delivery_cell_coverage_empirical.json", "3b5765c2d119609a03caa3c2ca7e649d5077b9aabf872dc5e898e7f5be1666da"),
    (29, "delivery_cell_coverage_empirical_ledger_demo.json", "cee852c8ac82f093d11841589c9a8de88b375d68f4c7db2c737c80dbbfc08315"),
)

# (introducing_wave, request_filename, composed_sha256) — 13 deterministic /1 composed outputs
COMPOSED_PIN_RECORDS: tuple[tuple[int, str, str], ...] = (
    (16, "request.json", "ee91631f935e47c2722877b3bdfe7467bc09ecea72c13449d78aa2d02de358ac"),
    (18, "request_chromatin_multiomic.json", "69ed6d5f8eb50e6d0641c3f4f6d567fcb983a98d7eace7597c4796166f26b162"),
    (19, "request_organismal_function.json", "418cc80b58e6a38a8cc6b5feec22b995b8eaae2d9e83e7d7c76f21c23c00c71c"),
    (20, "request_pigmentation_empirical.json", "e1c97974a2f0bcb19fa61215cd9dd84c83dd87cb85f0d0747f7eae655e677c07"),
    (21, "request_organismal_exposure.json", "e9a59ae2e652d5f524af3382d846182e8d46913c8f674699785d31bc4dc2c374"),
    (22, "request_immune_pathology.json", "2b70e8526d9b15d5d813d41d9b905ba2f958c50194e2ae79ff09898b26fb3072"),
    (23, "request_reproductive_developmental.json", "4abec5bb42d125b7a927d041a21189751d0e632d298301afd884e70f1446dd64"),
    (24, "request_plant_regeneration_generational.json", "56dfa42fb950f968b7dc4fb8069b941c867088620b7fe1752918e75eeb15c0ea"),
    (25, "request_longevity_aging.json", "81eacf6ae1a4953694d5784b3df414554bba7dbe894a475ed09670833e032f5d"),
    (26, "regenerative_repair_empirical_ledger_demo.json", "d699aa60a477db8921be7c7b1d60ac70dfcde7d94a1a67cf137507a41913d84e"),
    (27, "combination_interaction_empirical_ledger_demo.json", "ded62d6daa7eb7f948f18fda1b4341d80a22412832a077ed413be5ade06ab879"),
    (28, "genomic_instability_oncogenic_empirical_ledger_demo.json", "8b00f8f519b59662e275003b6b79a56f1681bba49bf9438fffb22f9e90dc6579"),
    (29, "delivery_cell_coverage_empirical_ledger_demo.json", "213578128ea12a94bdc1165e3c38fdcbec3de60ef7a68e59aea075e0ba54d4ff"),
)

NATIVE_DEMO_INPUT_PINS: dict[str, str] = {
    "combination_interaction_empirical_demo.json": "af2aeb57c78d624a1522663dff53fa39f6993f24825d541d693d79bb6db36b91",
    "genomic_instability_oncogenic_empirical_demo.json": "a3b20feebec186a22406e2e2e391611b75386230243a5bce25859455ccaecac0",
}

ARTIFACT_REQUEST_PINS: dict[str, str] = {
    name: digest for _, name, digest in ARTIFACT_REQUEST_PIN_RECORDS
}
COMPOSED_PINS: dict[str, str] = {
    name: digest for _, name, digest in COMPOSED_PIN_RECORDS
}


def ledger_example_path(name: str) -> Path:
    return EXAMPLES_DIR / name if name in ROOT_LEDGER_DEMO_NAMES else LEDGER_EXAMPLE_DIR / name


def artifact_request_pins_through(max_wave: int) -> dict[str, str]:
    return {name: digest for wave, name, digest in ARTIFACT_REQUEST_PIN_RECORDS if wave <= max_wave}


def artifact_request_pins_for_wave(wave: int) -> dict[str, str]:
    return {name: digest for w, name, digest in ARTIFACT_REQUEST_PIN_RECORDS if w == wave}


def composed_pins_through(max_wave: int) -> dict[str, str]:
    return {name: digest for wave, name, digest in COMPOSED_PIN_RECORDS if wave <= max_wave}


def composed_pins_for_wave(wave: int) -> dict[str, str]:
    return {name: digest for w, name, digest in COMPOSED_PIN_RECORDS if w == wave}
