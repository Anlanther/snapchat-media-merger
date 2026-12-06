---
name: readme-manager
description: Creates and edits a project README so it always contains a short summary of the project, a pointer to the docs (via the doc-summariser skill) when docs exist, and how to run the project. Use when asked to write, edit, update, or improve a README.
---

# README Manager

This skill owns changes to a project's `README.md`.
Every README it writes must answer exactly three questions, in this order:

1. What is this project? - a short summary.
2. Where are the docs? - a one-line pointer, only when docs exist.
3. How do I run it? - the smallest set of commands that gets the project running.

Keep the result as short and concise as possible.
Prefer a few lines over paragraphs, and one command block per task.
A reader should understand the project and run it without scrolling far.

Every path in this skill is relative to the project root you are working in.

Follow the steps in order.
When a README already exists, edit it in place and preserve unrelated content.

---

## Step 1: Read the current project state

1. Locate the repo root: the directory containing `.git`, `README.md`, or the primary manifest.
2. Read the existing `README.md` if there is one.
   Keep its title, structure, and any sections this skill does not own.
3. Read the primary manifest to learn what the project is and how it runs:
   - `package.json` (scripts, `bin`, `engines`),
   - `pyproject.toml` / `setup.py`,
   - `go.mod`, `Cargo.toml`, `Makefile`, `justfile`,
   - `docker-compose.yml` / `Dockerfile`,
   - lockfiles to detect the package manager.
4. Skim the top-level source layout and any short existing description so the summary is accurate.
5. Detect whether docs exist using the `doc-summariser` priority: `docs/`, then `doc/`, then `documentation/`.

Do not invent facts, commands, or features that are not in the repo.
If a required detail cannot be verified, ask the user for it rather than guessing.

## Step 2: Write the summary

Write one or two sentences, at most, describing what the project is and who it is for.

Rules:

- Put it directly under the `# <Project name>` heading.
- State the purpose and the primary audience or use case, not a feature list.
- Prefer concrete wording from the manifest or existing description over marketing language.
- Do not repeat the title in the first sentence.
- If the project already has an accurate summary, keep it or tighten it; do not rewrite it for its own sake.

## Step 3: Reference the docs (only when docs exist)

If Step 1 found a docs directory with documents in it:

1. Run the `doc-summariser` skill so `docs/INDEX.md` exists and reflects the current documents.
   Reuse its conventions and index format exactly; do not hand-write a second index.
2. `doc-summariser` also writes a README docs pointer, so keep that section if it exists and only tighten it to a single line.
   If it is missing, add a short `## Documentation` section that links the index, for example:

   ```md
   ## Documentation

   See [docs/INDEX.md](./docs/INDEX.md) for the full list of documents and summaries.
   ```

3. Place this section after the summary and before the run instructions.
4. If a section already points at the docs index, update its wording and link instead of adding a duplicate.
   Never create two docs sections.

If no docs exist, skip this step entirely.
Do not create a docs folder or a docs section for a project that has no docs.

## Step 4: Write how to run the project

Add a `## Run` section with the minimum commands needed to start the project locally.

Rules:

- Derive commands from the manifest scripts and lockfile (for example `npm install` then `npm run dev`; `uv sync` then `uv run ...`; `make`; `docker compose up`).
- Match the package manager actually used by the lockfile; do not mix `npm`/`yarn`/`pnpm`/`bun`.
- Include prerequisites only when they are non-obvious (required runtime version, database, env file).
- If the repo ships an `.env.example`, say to copy it to `.env` in one line.
- Use a single fenced `sh` (or language-appropriate) block for the commands.
- Do not include every available script; include only install, run, and the one obvious test command if it exists.
- Keep optional or advanced commands out of the README; they belong in `docs/`.

Example shape:

````md
## Run

```sh
npm install
cp .env.example .env
npm run dev
```
````

## Step 5: Assemble and keep it short

1. Order the README as: title, summary, docs pointer (if any), run instructions, then any existing sections this skill does not own.
2. Preserve unrelated existing content such as badges, screenshots, license, or contribution notes.
3. Remove content that contradicts the three required parts, and fold redundant quick-start text into the `## Run` section.
4. Do not add tables of contents, changelogs, or long feature lists.
5. Use plain dashes, never em dashes, and put each full sentence on its own line.

## Step 6: Validate

Before finishing, verify:

1. The README has a title and a one or two sentence summary directly under it.
2. If docs exist, there is exactly one short section linking `docs/INDEX.md`, and that file exists.
3. If no docs exist, there is no docs section and no broken docs link.
4. A `## Run` section exists with install and run commands that match the manifest and package manager.
5. Every command and claim is verifiable in the repo; nothing is invented.
6. Relative links resolve to real files.
7. No em dashes were introduced.
8. Re-running the skill on an unchanged repo produces no diff (idempotent).

## Step 7: Report to the user

Give a short summary:

- The summary you wrote and where you sourced it from.
- Whether a docs pointer was added, and that `doc-summariser` was run.
- The run commands you documented.
- Any sections you preserved, tightened, or removed, with paths.
- Anything you could not verify and would like the user to confirm.
- Offer a follow-up only where useful, such as tightening the summary or moving extra detail into `docs/`.
