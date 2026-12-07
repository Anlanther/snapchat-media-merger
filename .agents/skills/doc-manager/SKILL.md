---
name: doc-manager
description: Generates and edits project documentation while keeping the docs set coherent. Always consults the docs index produced by doc-summariser before writing, then decides whether the information belongs in an existing document, a new one, or a split of an existing one, and removes docs that the change makes outdated. Use when asked to write, add, update, or edit any documentation.
---

# Doc Manager

This skill owns changes to project documentation.
It never writes or edits a document without first checking what documentation already exists through the index produced by the `doc-summariser` skill.

The goal is a coherent, non-duplicated, current docs set rather than a pile of overlapping files.
Before every change, answer three questions honestly:

1. Does a document already cover this information?
2. If so, should this change go into that document, or has the document grown broad enough that it should be split?
3. Does this change make any existing content wrong, redundant, or obsolete, such that a document should be updated or deleted?

Every path in this skill is relative to the project root you are working in.
If the `doc-summariser` skill is available alongside this one, reuse its conventions and its index format exactly.

Follow the steps in order.
Do not skip Step 1.

---

## Step 1: Consult the existing docs index first

This step is mandatory and always runs before any generation or edit.

1. Locate the docs directory using the same priority as `doc-summariser`: `docs/`, then `doc/`, then `documentation/`.
2. Locate the index inside it: `index.md`, then `INDEX.md`, then `README.md`.
3. If neither the docs directory nor an index exists, run the `doc-summariser` skill first to create `docs/` and `docs/index.md`, then continue.
4. Read the index in full.
   Treat it as the catalogue of what already exists.
5. For every document in the index whose summary is plausibly related to the requested change, open and read the document itself.
   Do not decide placement from the summary alone.

If the index lists a document that does not exist on disk, or misses a document that does, fix the index through `doc-summariser` before proceeding so it stays trustworthy.

## Step 2: Restate the request as documentation content

Write down, in one or two lines, what information the user actually wants recorded or changed.
Separate:

- The facts or instructions that must be captured.
- Who the expected reader is (end user, developer, operator, new contributor).
- Whether the request is a correction to existing content, an addition, or a brand new topic.

This framing drives the placement decision in Step 3 and prevents duplicating a doc that already says the same thing differently.

## Step 3: Decide where the information belongs

Evaluate the candidates found in Step 1 in priority order.
Stop at the first option that fits.

### Option A: Update an existing document

Choose this when a document already covers the topic and the new information naturally belongs in it.
Signs it fits:

- The document's stated scope already includes this topic.
- The new content extends, corrects, or clarifies existing sections rather than introducing a separate concern.
- Adding it keeps the document focused and it would still have a single clear purpose.

When updating, edit the relevant sections in place.
Do not append a disjointed "Update" or "Changelog" block at the end; integrate the information where a reader would look for it.
Remove or rewrite any now-wrong statements in the same document as part of the edit.

### Option B: Split an existing document into dedicated documents

Choose this when adding the information would make an existing document serve too many unrelated purposes.
Signs a split is warranted:

- The document already covers several distinct topics under one title.
- The new section is large enough to stand on its own and is about a different concern than the rest.
- A reader looking for one topic would have to wade through unrelated material.
- Different readers or audiences need different parts of it.

How to split:

1. Create new dedicated documents, each with a single clear purpose and a descriptive filename.
2. Move the relevant sections into the new documents, preserving their content and improving headings where needed.
3. Leave the original document focused on its remaining core topic, with a short pointer to the new documents where a reader would expect the moved content.
4. Do not duplicate content across the original and the new files; one topic lives in one place.

Prefer splitting over letting a single document grow into an unstructured catch-all, but do not split for its own sake when the content still reads as one coherent topic.

### Option C: Create a new document

Choose this when no existing document covers the topic and splitting an existing one would not be natural.
Signs a new document is correct:

- The topic is genuinely distinct from everything in the index.
- No existing document's scope reasonably includes it.
- It has a single clear purpose and a descriptive name.

Name the file for its content (for example `deployment.md`, `authentication.md`), not for the moment it was written (`notes.md`, `new.md`, `misc.md`).
Place it in the most relevant existing subdirectory of the docs folder, or at the docs root if there is no natural grouping.

### Option D: Delete documents that this change makes outdated

Deletion is part of managing docs, not an afterthought.
After choosing A, B, or C, re-check the existing set from Step 1:

- If a document is now fully superseded by the change, and nothing links to it as the source of truth, remove it.
- If a moved or merged document leaves an empty or redundant file behind, remove it.
- If a document describes behavior the change replaces, either update it (Option A) or delete it; never leave contradictory guidance in place.

Deletion rules:

- Never delete a document that still holds unique, correct information; update or merge it instead.
- Never delete a document the user did not implicitly or explicitly put in scope without confirming first.
  If deletion is clearly correct but the document is substantial or linked from elsewhere, ask for confirmation.
- Before deleting, check for inbound links from other docs and the README, and update those references so nothing points at a missing file.

## Step 4: Write or edit the content

Apply the chosen option.

Content rules:

- Match the existing tone, heading style, and formatting of the docs folder.
- Keep each document focused on its single purpose.
- Prefer concrete, accurate statements over filler; do not invent behavior, commands, or APIs that you have not verified in the repo.
- Use plain dashes, never em dashes.
- In longer Markdown files, put each full sentence on its own line while preserving normal Markdown structure.
- When editing, preserve unrelated content; do not rewrite sections the change does not touch.
- Update cross-references and links affected by splits, moves, or deletions.

## Step 5: Refresh the docs index

Documentation is not done until the index reflects reality.
After any creation, rename, split, or deletion:

1. Run the `doc-summariser` skill (or its Step 2 through Step 4 logic) to update `docs/index.md`.
2. Ensure every added document has a one-line summary and appears exactly once.
3. Ensure removed documents are gone from the index and that no index link points at a missing file.
4. Ensure the README still points at the docs index and that any links to moved or deleted documents are fixed.

Do not hand-edit the index into a state `doc-summariser` would not produce; reuse its format.

## Step 6: Validate

Before finishing, verify:

1. The requested information is actually present and correct in the chosen document(s).
2. No content is duplicated across documents; each topic has one home.
3. Any document you split or merged no longer contradicts or repeats the new docs.
4. Deleted documents are removed from the index, the README, and any inbound links.
5. Every link in touched docs and in the index resolves to a real file.
6. The index lists every document exactly once, with a single-line summary each.
7. No em dashes were introduced.

## Step 7: Report to the user

Give a short summary that explains the decision, not just the diff:

- What existed already (from the index) and which documents you read.
- The placement decision and why: updated an existing doc, split a doc, created a new doc, or deleted one.
- Any documents created, split, updated, or deleted, with paths.
- Any inbound links or index entries you fixed.
- Anything you deliberately did not delete and would like the user to confirm, such as a substantial doc that now looks redundant.
- Offer follow-ups only where useful, such as reviewing a new document or splitting another broad doc later.

---

## Decision quick reference

| Situation                                          | Action                                  |
| -------------------------------------------------- | --------------------------------------- |
| Topic already covered, fits the doc's scope        | Update in place (Option A)              |
| Doc covers many concerns, new content is distinct  | Split into dedicated docs (Option B)    |
| Topic is new and unrelated to existing docs        | Create a new doc (Option C)             |
| Change makes a doc fully obsolete or redundant     | Delete it, fix links first (Option D)   |
| Doc is partly obsolete but has unique correct info | Update or merge, do not delete          |
| No index exists yet                                | Run `doc-summariser` first, then decide |
