# simply-skills

Personal Claude Code skills, shipped as one plugin that is also its own marketplace.

## Skills

| Skill | What it does |
|---|---|
| `reviewer` | Reviews the checked-out branch or its PR: runs the built-in `/code-review` for bugs, adds a one-sentence summary per changed file (tests collapsed into one line) and a diagram of the change as an HTML page. Say "make a review" or run `/simply-skills:reviewer`. |
| `pr-dashboard` | Opens a dashboard of open PRs across the GitHub repos you follow, grouped by repo, with review status, CI, approvals and a marker on PRs waiting for your review. Filter by user story (Jira key in the PR title). The first run asks for your repos and saves them to `~/.config/pr-dashboard/config.json`. Needs `gh` and `python3`; Jira titles are optional. Say "show my PR dashboard". |

## Install

In Claude Code:

```
/plugin marketplace add PetarStoykov/simply-skills
/plugin install simply-skills@simply-skills
```

## Update

Third-party marketplaces don't update on their own by default:

```
/plugin marketplace update simply-skills
/plugin update simply-skills@simply-skills
/reload-plugins
```

Bump `version` in `.claude-plugin/plugin.json` (e.g. 0.0.1 → 0.0.2) whenever you push a change you want installs to receive. Commits without a bump are not picked up.

## Add a skill

1. Add a folder `skills/<name>/` with a `SKILL.md` (frontmatter `name` and `description`), plus any `assets/`, `scripts/` or `references/`.
2. Optionally add test cases in `skills/<name>/evals/` (run them with `claude plugin eval`).
3. Bump `version` in `.claude-plugin/plugin.json`.
4. Run `claude plugin validate .`, commit and push.

Skills are picked up automatically from `skills/`. Nothing needs to be listed in the manifests.

Format follows the official docs: [create plugins](https://code.claude.com/docs/en/plugins/create.md), [marketplace reference](https://code.claude.com/docs/en/plugins/marketplace-reference.md), [manifest reference](https://code.claude.com/docs/en/plugins/manifest-reference.md).
