"""Fetch open-access Europe PMC fullTextXML provenance for additive modality reviews.

Writes:
  - data/modalities_fulltext_provenance.json (exact URLs, byte counts, SHA-256 digests, section headings)

Optionally writes extracted plain-text dumps to a scratch directory (--dump-dir) for review authoring.
Intentionally avoids data/*receipt*.json to keep the 20 byte-pinned Europe PMC receipts untouched.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
EPMC_BASE = "https://www.ebi.ac.uk/europepmc/webservices/rest"
USER_AGENT = "base-editing-hub/0.4 (personal hobby computational biology toolkit)"

TARGETS: tuple[dict[str, str], ...] = (
    {
        "id": "evlp-banskota-2022",
        "pmcid": "PMC8809250",
        "pmid": "35021064",
        "doi": "10.1016/j.cell.2021.12.021",
        "review_path": "case-studies/EVLP_BANSKOTA_2022_REVIEW.md",
    },
    {
        "id": "epeg-nelson-2022",
        "pmcid": "PMC8930418",
        "pmid": "34608327",
        "doi": "10.1038/s41587-021-01039-7",
        "review_path": "case-studies/EPEG_NELSON_2022_REVIEW.md",
    },
    {
        "id": "pemax-chen-2021",
        "pmcid": "PMC8584034",
        "pmid": "34653350",
        "doi": "10.1016/j.cell.2021.09.018",
        "review_path": "case-studies/PEMAX_CHEN_2021_REVIEW.md",
    },
    {
        "id": "cgbe-yuan-2021",
        "pmcid": "PMC8361092",
        "pmid": "34385461",
        "doi": "10.1038/s41467-021-25217-y",
        "review_path": "case-studies/CGBE_YUAN_2021_REVIEW.md",
    },
    {
        "id": "twinpe-anzalone-2022",
        "pmcid": "PMC9117393",
        "pmid": "34887556",
        "doi": "10.1038/s41587-021-01133-w",
        "review_path": "case-studies/TWINPE_ANZALONE_2022_REVIEW.md",
    },
    {
        "id": "multiplex-tcell-webber-2019",
        "pmcid": "PMC6864045",
        "pmid": "31745080",
        "doi": "10.1038/s41467-019-13007-6",
        "review_path": "case-studies/MULTIPLEX_TCELL_WEBBER_2019_REVIEW.md",
    },
)


def _fetch_bytes(url: str, retries: int = 3) -> bytes:
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/xml"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.read()
        except Exception as err:
            last_err = err
            if attempt + 1 < retries:
                time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch {url}: {last_err}")


def _extract_sections(xml_bytes: bytes) -> tuple[str, list[tuple[str, str]]]:
    root = ET.fromstring(xml_bytes)
    title_el = root.find(".//article-meta/title-group/article-title")
    title = "".join(title_el.itertext()).strip() if title_el is not None else ""
    sections: list[tuple[str, str]] = []
    abstract_el = root.find(".//article-meta/abstract")
    if abstract_el is not None:
        sections.append(("Abstract", " ".join("".join(abstract_el.itertext()).split())))
    body = root.find(".//body")
    if body is not None:
        for sec in body.findall("./sec"):
            sec_title_el = sec.find("./title")
            sec_title = "".join(sec_title_el.itertext()).strip() if sec_title_el is not None else "Section"
            sec_text = " ".join("".join(sec.itertext()).split())
            sections.append((sec_title, sec_text))
    return title, sections


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dump-dir", default=None, help="Optional directory to write extracted plain-text sections")
    args = parser.parse_args(argv)

    entries: list[dict[str, Any]] = []
    dump_dir = Path(args.dump_dir) if args.dump_dir else None
    if dump_dir is not None:
        dump_dir.mkdir(parents=True, exist_ok=True)

    for target in TARGETS:
        url = f"{EPMC_BASE}/{target['pmcid']}/fullTextXML"
        raw = _fetch_bytes(url)
        digest = hashlib.sha256(raw).hexdigest()
        title, sections = _extract_sections(raw)
        entries.append(
            {
                "id": target["id"],
                "pmcid": target["pmcid"],
                "pmid": target["pmid"],
                "doi": target["doi"],
                "review_path": target["review_path"],
                "url": url,
                "pmc_article_url": f"https://pmc.ncbi.nlm.nih.gov/articles/{target['pmcid']}/",
                "title": title,
                "response_bytes": len(raw),
                "response_sha256": digest,
                "section_headings": [h for h, _ in sections],
            }
        )
        if dump_dir is not None:
            lines = [f"# {title}", f"PMCID: {target['pmcid']} | PMID: {target['pmid']} | SHA256: {digest}", ""]
            for heading, text in sections:
                lines.append(f"## {heading}")
                lines.append(text)
                lines.append("")
            (dump_dir / f"{target['pmcid']}.txt").write_text("\n".join(lines), encoding="utf-8")

    prov = {
        "schema_id": "baseevidence-modalities-fulltext-provenance/1",
        "source": "Europe PMC REST API (fullTextXML)",
        "retrieved_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "entries": entries,
    }
    out_path = REPO_ROOT / "data" / "modalities_fulltext_provenance.json"
    out_path.write_text(json.dumps(prov, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote fullTextXML provenance for {len(entries)} papers to {out_path.relative_to(REPO_ROOT)}")
    for e in entries:
        print(f"  - {e['pmcid']} ({e['response_bytes']} bytes, sha256={e['response_sha256'][:16]}...): {len(e['section_headings'])} sections")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
