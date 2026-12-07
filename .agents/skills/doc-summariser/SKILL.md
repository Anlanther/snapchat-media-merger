---
name: doc-summariser
description: Creates and maintains a docs folder with an index.md that lists every document plus a one-line summary, and links it from the project README. Use when adding, updating, or auditing project documentation, when a repo lacks a docs index, or when asked to summarise docs.
---

# Doc Summariser

This skill keeps project documentation discoverable.
It guarantees three things in every repo it touches:

1. A `docs/` directory exists at the repo root.
2. `docs/index.md` exists and lists every document in `docs/`, each with a one-line summary.
3. The root `README.md` mentions that docs live in `docs/` and points readers at `docs/index.md`.

Treat `docs/index.md` as the canonical entry point for documentation.
Never invent documents that do not exist, and never change a document's content while summarising it - this skill only writes the index and the README pointer.

Every path in this skill is relative to the project root you are working in.

Follow the steps in order.
Creating the folder and index is always safe to re-run; preserve existing summaries unless the underlying document changed.

---

## Step 1: Locate the project root and existing docs

1. Identify the repo root (the directory containing `.git`, `README.md`, or the primary manifest such as `package.json`).
   If the repo is a monorepo with multiple documented packages, run this skill at the repo root and treat package-level `docs/` folders as nested documents (see Step 4).
2. Look for an existing docs directory using common variants in priority order: `docs/`, `doc/`, `documentation/`.
   - If one exists, use it and keep its name.
   - If none exists, create `docs/`.
3. Look for an existing index file inside it: `index.md`, then `INDEX.md`, then `README.md`.
   - If `index.md` exists, treat it as the index and preserve its structure where practical.
   - If only an uppercase `INDEX.md` exists, rename it to `index.md` and update every link to it, then treat it as the index.
   - If none exists, create `docs/index.md`.
4. Record the chosen docs path and index path for the rest of the run.

Always name the index `index.md`, in lowercase.
Lowercase `index.md` is what MkDocs-based tools such as Backstage TechDocs and GitHub Pages treat as a folder's landing page, so the same docs folder works both as a plain repo and as a published docs site.
On case-insensitive filesystems a case-only rename needs two steps, for example `git mv INDEX.md index.md.tmp` then `git mv index.md.tmp index.md`.

Do not move or rename existing documents unless the user explicitly asks.
The one exception is normalising an uppercase `INDEX.md` index to `index.md` as described in Step 1.

## Step 2: Inventory every document

Enumerate files in the docs directory recursively.
Include Markdown, text, PDFs, images, spreadsheets, diagrams, and config/reference files.
Exclude:

- The index file itself (the chosen index path, `docs/index.md` by default).
- Common build or dependency noise (`.DS_Store`, `node_modules`, `dist`, `build`, `coverage`, `.git`).
- Hidden files unless they are intentional documentation (e.g. `.env.example` is worth listing).

For each file, capture its path relative to the docs directory.
Sort entries alphabetically, grouping by directory, so the index is stable across runs and produces clean diffs.

## Step 3: Write one-line summaries

For each document, read enough of it to understand its purpose, then write a single-line summary.

Summary rules:

- Exactly one line per document. No line breaks.
- Roughly 10-25 words. State what the document covers and who or what it is for.
- Start with a noun or gerund phrase, not "This document".
- Do not repeat the filename, and do not add a second sentence.
- Keep it neutral and factual; do not add opinions, TODOs, or recommendations.
- Preserve acronyms and product names as written in the document.
- End with a period.

For non-text files that cannot be read (images, binaries, PDFs), derive the summary from the filename, surrounding docs, and any sibling metadata.
If the purpose is genuinely unclear, write an honest placeholder such as "Image asset used in ...; purpose not documented." and flag it to the user at the end.

If an entry already exists in the index and its document is unchanged, reuse the existing summary verbatim.
If the document changed, regenerate its summary.

## Step 4: Write the index file

Write the index to the chosen index path (`docs/index.md` by default).
Use this structure:

```md
# Documentation Index

Index of all documentation in this folder.
Keep this file up to date whenever documents are added, renamed, or removed.

## <Top-level group, e.g. root files>

| Document                     | Summary                           |
| ---------------------------- | --------------------------------- |
| [filename.md](./filename.md) | One-line summary of the document. |
| [guide.md](./guide.md)       | One-line summary of the guide.    |

## <Subdirectory name, e.g. architecture>

| Document                                  | Summary                           |
| ----------------------------------------- | --------------------------------- |
| [overview.md](./architecture/overview.md) | One-line summary of the document. |
```

Rules:

- One Markdown table row per included file.
- Always use lowercase `index.md` for the filename, so MkDocs/Backstage TechDocs and GitHub Pages serve it as the folder's landing page.
- The link must be a relative path from the index file and must resolve to the real file.
- Link text is the file's path relative to the docs directory (or just the filename for root-level files).
- Group rows under `## ` headings: a group for root-level files named `Root` (omit this heading if there are none), then one group per subdirectory using the directory name.
- Put files with no summary-worthy distinction last within a group if ordering by importance is obvious; otherwise keep alphabetical order.
- Do not link to the index itself.
- Do not add columns such as owner, status, or dates unless the user asks.
- If the docs folder is empty, keep the header and add a single line: `_No documents yet._` (still create the folder and index).

If an existing index uses a materially different but valid structure, keep it and only fill in missing or changed entries.
Never drop entries for documents that still exist.

If this repo is a monorepo with per-package `docs/` folders, the root index may add a section linking to each package index instead of duplicating every file.
Prefer depth over duplication: link to the nested index when one exists.

## Step 5: Update the root README

Ensure the repo-root `README.md` mentions the docs folder and links the index.

1. If `README.md` does not exist, create a minimal one with an `# <Project name>` heading (derive the name from the repo directory or manifest) and continue.
2. Add a `## Documentation` section containing:
   - One sentence stating that project documentation lives in `docs/`.
   - A link to the index, e.g. `See [docs/index.md](./docs/index.md) for the full list of documents and summaries.`
3. Placement: put the section after the project description and any quick-start/setup sections, but before install/usage sections if a natural docs spot exists. Add it at the end otherwise.
4. Idempotency:
   - If a section that already points at `docs/` or the index exists, update only its wording and link rather than adding a duplicate.
   - Never create two `## Documentation` headings.
   - Never overwrite unrelated README content.

Example section:

```md
## Documentation

Project documentation is stored in [`docs/`](./docs/).
See the [documentation index](./docs/index.md) for every document and a one-line summary of each.
```

Keep the README wording short and link-focused; the index carries the detail.

## Step 6: Update the shared agent instructions (optional, dotfiles repos only)

Only do this when the current repo is the dotfiles repo that ships `instructions/AGENTS.md`.
In a normal project, skip this step - the shared instructions already apply.

Ensure `instructions/AGENTS.md` contains a guideline that agents should:

- Always read the project `README.md` first.
- Consult `docs/index.md` (or the project's equivalent) when the task involves project documentation or when the README points there.

Keep it to a single bullet under `## General Guidelines`.
Do not duplicate an equivalent bullet, and do not reword unrelated guidelines.

## Step 7: Validate

Before finishing, verify:

1. `docs/` exists and the index file exists at the expected path, named lowercase `index.md`.
2. Every non-excluded file under `docs/` appears exactly once in the index.
3. Every link in the index resolves to an existing file (paths are relative to the index location).
4. Every summary is a single physical line with no em dash (use a plain dash if one is needed).
5. The README contains exactly one heading that links to the docs index.
6. Re-running the skill on an unchanged repo produces no diff (idempotent).

Report a short summary to the user:

- The docs path and index path used (and whether they were created or reused).
- How many documents were indexed, and how many summaries were newly written versus reused.
- The README section added or updated.
- Any documents whose purpose was unclear or that use placeholder summaries.
- Offer follow-ups: review specific summaries, add missing docs, or split the index for a monorepo.
