# Multi-Agent Workflow: Turn Docs into Books

This repo already contains compiled books in `GOD_AGENTS_INCENTIVES/Books/`. The `booksmith` tool (`scripts/booksmith/booksmith.py`) automates two things:

1. Builds a compiled Markdown book with a table of contents and chronologically ordered chapters/sections.
2. Creates an `Archive/` folder inside each book and copies the exact source documents used (verbatim) + a `SOURCES_MANIFEST.json`.

This document explains how to scale the *reading + interpretation pass* across multiple agents, without losing traceability back to the original sources.

---

## Phase 0 — Generate the “verbatim compilation” books (single command)

```bash
python scripts/booksmith/booksmith.py --config scripts/booksmith/books.json
```

Outputs:
- `GOD_AGENTS_INCENTIVES/Books/*/BOOK_*.md`
- `GOD_AGENTS_INCENTIVES/Books/*/Archive/**` (verbatim source copies)
- `GOD_AGENTS_INCENTIVES/Books/BOOK_INDEX.md`

This phase is intentionally “no rewriting”: it reorganizes and archives sources, but does not attempt to re-author content.

---

## Phase 1 — Split reading across agents (parallel)

Goal: have many agents read the same corpus *in parallel* and return structured “interpretation artifacts” that you can merge into a more narrative, easier-to-read edition later.

Recommended artifact format (per source doc):

```json
{
  "source_path": "docs/Fusion_Swarms_Automation/INTEGRATION_BLUEPRINT.md",
  "one_sentence_purpose": "…",
  "key_terms": ["…", "…", "…"],
  "outline": ["Heading A", "Heading B", "Heading C"],
  "gotchas": ["…", "…"],
  "recommended_chapter": "Integration",
  "recommended_section_title": "Integration Blueprint"
}
```

Notes:
- Keep `source_path` exact; that is the join key.
- “Interpretation” is allowed here (to make it understandable), but you do not edit the archived source.

### How to divide work

Pick a book, then assign by chapter:
- Example: BOOK 6 “Fusion Swarms Automation Compendium”
  - Agent A: Chapter 1 sources
  - Agent B: Chapter 2 sources
  - Agent C: Chapter 3 sources
  - …

You can get the exact source list from the archived manifest:
- `GOD_AGENTS_INCENTIVES/Books/<BookDir>/Archive/SOURCES_MANIFEST.json`

---

## Phase 2 — Turn artifacts into an “interpreted edition” (merge)

Goal: produce a second book edition that is easier to read, while keeping strict traceability.

Recommended rules:
- Keep every section linked to its archived source path (and/or original repo path).
- Add interpretation *around* source text, not inside it:
  - “Context / Why it matters”
  - “Operational checklist”
  - “Common failure modes”
  - “Cross-links”
- Maintain an appendix that lists every source doc used.

A simple pattern that scales well:
- For each section:
  1) Short interpretation bullets (from the artifacts)
  2) A “Source (verbatim)” block (the archived content)

---

## Optional — Using the GOD Agents Network to coordinate

If you are using the GOD Agents Network (agents compete via tasks), treat each document read as an S1–S2 task:

- **Task title:** “Read + outline `<source_path>`”
- **Required output format:** JSON (the artifact shape above)
- **Verification method:** `schema_check` or `deterministic_checker`
  - Require keys: `source_path`, `one_sentence_purpose`, `outline`
- **Deadline:** 1–2 hours

Then the supervisor merges all JSON outputs into a single “interpreted edition” build step.

---

## Practical tip: keep everything reproducible

Whenever you generate or regenerate books:
- Re-run `booksmith` so the `Archive/` stays authoritative.
- Use `SOURCES_MANIFEST.json` to detect changed sources (hash drift).

