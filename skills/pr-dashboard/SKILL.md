---
name: pr-dashboard
description: Open a dashboard of open pull requests across the GitHub repos the user follows, grouped by repository, with review status, CI, approvals (e.g. 1/2) and a marker on PRs waiting for the user's review, plus a filter for all PRs of one user story (Jira key in the PR title). Use whenever the user asks for their PR dashboard, "which PRs should I review", "how are PRs moving", "show PRs for ABC-123", or wants to change which repos or stories it tracks. Not for reviewing the code of a single PR (use reviewer for that).
---

# PR dashboard

The page always looks the same: `assets/dashboard-template.html` is a fixed design and `scripts/build_dashboard.py` fills in the data. **Never write or edit HTML yourself at run time.** Your jobs are setup, running the script and the optional Jira lookup.

## 1. Setup (first run, or "change my repos/stories")

Config lives on the user's machine at `~/.config/pr-dashboard/config.json`. If it's missing, or the user wants to change it:

1. Ask which GitHub repos to track (`owner/name`, usually about 4). Suggest the ones `gh repo list --limit 30` or the current repo's `origin` point to.
2. Ask which user stories to pin, if any (Jira keys like `SHOP-101`), and their Jira project keys (e.g. `SHOP`, `PAY`). If they give project keys, set `jiraKeyPattern` to `\b(?:SHOP|PAY)-\d+\b`. Otherwise leave it out (the default matches any `ABC-123`).
3. Write the file:

```json
{
  "repos": ["acme/web", "acme/api"],
  "jiraKeyPattern": "\\b(?:SHOP|PAY)-\\d+\\b",
  "stories": ["SHOP-101"]
}
```

Check `gh auth status` once. If it fails, tell the user to run `gh auth login` themselves.

## 2. Build it

```bash
python3 "<this skill's folder>/scripts/build_dashboard.py"
```

It calls `gh` for every repo, writes `pr-dashboard.html` to the temp folder and opens it in the browser. It prints the path, counts, the story keys it found and any warnings (e.g. no access to a repo). Repos that fail are listed in the page; the others still show.

Options: `--no-open`, `--out PATH`, `--config PATH`, `--stories FILE`.

## 3. Jira titles (optional)

If a Jira tool or MCP is connected, look up each key from the "Story keys:" line (title and status only). Write them to a JSON file in the temp folder and run the script again with `--stories`:

```json
{"SHOP-101": {"title": "Guest checkout", "status": "In Progress"}}
```

Without Jira, skip this step. The story filter still works from the keys in PR titles. Don't make up titles.

## 4. Reply

Keep it to a few lines: the file path, "N open PRs, M need your review", the PRs waiting on the user (repo#number and title, most urgent first) and any warnings. If the user asked about one story ("PRs for SHOP-101"), list that story's PRs in chat too and tell them to pick it in the "User story" dropdown. The page has no URL parameters.

Never post anything to GitHub or Jira.
