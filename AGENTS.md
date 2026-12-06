# Agent instructions

This is a personal hobby and learning project developed with substantial AI
assistance. No owner wet-lab work, clinical claim, or independent source review
is implied unless explicitly marked as owner-reviewed.

## Purpose of `base-editing-hub`

This repository is the workspace's shared reference hub and Python toolkit for
**CRISPR DNA/RNA base editing, prime editing, epigenetic/transcriptional
editing, and evidence-scope auditing**. Sibling repositories
(`reversible-iris-color-change`, `anagen`, `regen-workbench`,
`geroscience-compound-atlas`, `bioprinting-workbench`, `artificial-womb-models`,
`rural-florida-agriculture`, and `habitat-resource-sandbox`) link here for
general editing-modality trade-offs, PAM/window/bystander analysis, and curated
primary-literature benchmarks. See [`NEIGHBORS.md`](NEIGHBORS.md).

## Working conventions

- Run `PYTHONPATH=src python3 -B -m unittest discover -s tests -v` before
  committing. Keep Ruff clean (`ruff check src tests` if installed).
- Keep code pure Python standard library (`Python 3.11+`).
- Preserve scientific distinctions: in-silico sequence/PAM analysis, cell-line
  experiments, animal disease models, human observational cohorts, clinical
  trials, and synthetic fixtures must stay clearly labeled. Unknown denominators
  remain `null`, never `0`.
- Do not modify byte-pinned catalogs (`data/studies.json`, `data/outcomes.json`,
  `data/plant_addendum.json`, `data/*receipt*.json`) or legacy
  `base-editing-evidence` slugs inside versioned settlement/desk receipts
  unless intentionally cutting a new versioned snapshot.
- Never commit secrets, credentials, or private personal genomic data.

## Agent tooling (portable across harnesses)

<!-- agent-toolbox:installed -->

This repo vendors its agent tooling (no secrets inside) so Claude Code,
Cline, Codex, OpenCode, Kilo Code, Kimi Code and Grok share one setup:

- `.mcp.json` — project MCP servers:
  `scholar` (PubMed, OpenAlex, Semantic Scholar, CORE, ORCID, Crossref),
  `web` (Exa, Brave, Jina, Firecrawl), `github` (read-only, token via
  `gh auth token`), `context7` (library docs), `playwright` (browser).
- `opencode.json` — the same servers for OpenCode;
  `AGENT_TOOLS.md` has merge snippets for Codex / Cline / Kilo Code and
  CLI fallbacks for Kimi / Grok.
- `.claude/skills/` — project skills: citation-check, literature-search, web-research, secrets-guard, regen-guardrails, fold-providers.
- Keys: `~/.config/ai-keys.env` via the `agentkeys` loader — never in git,
  MCP config or chat. Run `secrets-guard` (`--staged`) before committing.
