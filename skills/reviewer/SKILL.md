---
name: reviewer
description: Review a pull request or the checked-out branch so a human reviewer understands it fast. Runs the built-in code-review for bugs, then adds a one-sentence explanation of what each changed file does (tests collapsed into one line) and a visual diagram of the change as a standalone HTML page. Use this whenever the user asks to review a PR or branch, "make a review", "review my changes", "what does this PR do", "walk me through this diff", or pastes a PR link or number and wants to understand or check it, even if they don't say "reviewer". Not for writing new code or fixing the bugs it finds.
---

# Reviewer

The goal is to let a busy reviewer understand a PR in about a minute and know where to look. The built-in `code-review` skill already hunts for bugs; this skill wraps it and adds the two things that make a PR easy to grasp: a plain sentence per file, and a picture of how the changed pieces fit together.

## 1. Find the change

The usual setup: the user has the PR branch checked out locally and says "make a review".

1. Try `gh pr view --json number,title,body,baseRefName,url` (no argument = the PR for the current branch). If the user gave a PR number or URL, pass it. If it fails (no PR, no `gh`, no auth), just carry on without it — a PR is context, not a requirement.
2. Base branch: the PR's `baseRefName`, otherwise `main`, otherwise `master` (check with `git rev-parse --verify`). Fetch it if only the remote has it (`origin/<base>`).
3. `git diff --stat <base>...HEAD` and `git diff <base>...HEAD`. If that is empty, fall back to uncommitted changes (`git diff HEAD`) and say so.

Read the PR title/body if you have it: it tells you the author's intent, which makes the summaries better. But describe what the code actually does — if it disagrees with the description, that is worth pointing out.

## 2. Look for bugs with code-review

Invoke the `code-review` skill with the Skill tool (pass the PR number if you have one, otherwise no target, so it reviews the current branch diff). Keep its findings for the Findings section. Don't re-report or re-rank them; you may add a one-line pointer from a file's summary to a finding in it.

If `code-review` isn't available in this environment, do a short correctness pass yourself and say that you did.

## 3. One sentence per file

For every changed non-test file, write **exactly one sentence** on **what the change does and why it matters**, in plain language. The filename is already visible, so don't restate it — say the behaviour. The point of the list is that it can be skimmed, so a second sentence costs more than it adds: put problems in Findings, not here (a short "(see Finding 2)" at the end of the sentence is fine).

- Good: "Retries failed webhook deliveries up to 3 times with exponential backoff instead of dropping them."
- Bad: "Updated webhook.ts." / "Changes to the webhook handler."

Group files by area (top folder or module) when there are more than ~6, and order the groups so the core of the change comes first. Mark files that are new (🆕) or deleted (🗑️); renames as `old → new`.

**Collapse the noise into single lines** — the reviewer cares about them only in aggregate:
- Tests (`test/`, `tests/`, `__tests__/`, `spec/`, `*_test.*`, `*.test.*`, `*.spec.*`, `test_*.py`): one line, e.g. "🧪 9 test files: new tests for retry backoff and the webhook signature check; 2 fixtures updated." Only call out a single test file if something about it is surprising (a test deleted, a skipped test, an assertion loosened).
- Lockfiles, generated code, snapshots, migrations boilerplate, vendored files: one line each kind.

## 4. Diagram

Draw a Mermaid `flowchart LR` that shows how the change works: where it starts, what does the work, and what data or outside service it touches. Someone should get the picture in a few seconds, so a calm diagram beats a complete one. The file list already covers every file, so the diagram doesn't have to.

- **At most about 10 boxes**, whatever the size of the PR. Merge files that do one job into one box, and give the box a two-line label: the main file plus its role (`globe["GlobeCanvas.tsx<br/><small>3D globe + country shapes</small>"]`).
- **Leave out the supporting cast:** styles, types, icon registries, config, package and build files, tests. They're in the file list.
- **Follow the flow from left to right:** entry point (route, tab, handler, job) → logic → storage and outside services. Draw databases as `[("…")]` and outside services as `(["…"])`.
- **Aim for one or two arrows per box.** If two arrows say the same thing, keep one. Label only the arrows whose meaning isn't obvious ("caches in", "on final failure"). No `subgraph`s unless the PR really has separate areas that don't talk to each other.
- Show an unchanged file only when an arrow makes no sense without it, and draw it plain.
- Colour by status using these classes: `classDef added fill:#d1fae5,stroke:#059669`, `classDef modified fill:#fef3c7,stroke:#d97706`, `classDef deleted fill:#fee2e2,stroke:#dc2626,stroke-dasharray:4`, `classDef context fill:#f3f4f6,stroke:#9ca3af`. A merged box takes the status of its main file.
- Quote every label (`A["retry.ts"]`) so slashes, dots and parentheses don't break Mermaid. Node IDs must be plain words (`retry`, `webhookHandler`).

Before writing the page, look at the diagram once more. If any arrows cross, or there are more than about 10 boxes, merge boxes or drop the least important ones.

Then make the HTML page: read `assets/diagram-template.html` and replace its placeholders:
- `__TITLE__` — PR title (or branch name), HTML-escaped
- `__META__` — e.g. `#412 · feature/retries → main · 14 files`, HTML-escaped
- `__OVERVIEW__` — the 2–3 sentence overview, HTML-escaped
- `__MERMAID__` — the Mermaid source. Escape `&`, `<`, `>` as entities (the browser un-escapes them before Mermaid reads it), so `<br/>` becomes `&lt;br/&gt;`.
- `__FILES__` — the per-file list as `<li>` items (`<li><code>path</code> — sentence</li>`), groups as `<li class="group">Area</li>`

Write it to the system temp directory, outside the repo so it's never committed by accident: `${TMPDIR:-/tmp}/review-<branch-with-slashes-as-dashes>.html`. If you have a tool for sending files to the user (e.g. SendUserFile), send it; otherwise give the full path.

## 5. Reply in chat

Use this structure, so every review reads the same:

```
## PR overview
<2–3 sentences: what the PR does as a whole and the main design choice. Mention if it doesn't match the PR description.>

## Files changed
<the per-file list from step 3>

## Diagram
<path to the HTML page>
<details><summary>Mermaid source</summary>

```mermaid
...
```
</details>

## Findings
<code-review's findings, most severe first, with file:line — or "No issues found by code-review.">
```

Don't post anything to GitHub unless the user asks — the review is for them to read first.
