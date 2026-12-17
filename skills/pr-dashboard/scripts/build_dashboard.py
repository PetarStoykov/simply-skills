#!/usr/bin/env python3
"""Build the PR dashboard: config -> gh -> JSON -> assets/dashboard-template.html -> one HTML file."""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

CONFIG = Path.home() / ".config" / "pr-dashboard" / "config.json"
TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "dashboard-template.html"
DEFAULT_KEY = r"[A-Z][A-Z0-9]+-\d+"
REPO_RE = re.compile(r"^[\w.-]+/[\w.-]+$")
FIELDS = ("number,title,url,author,isDraft,updatedAt,reviewDecision,reviewRequests,"
          "latestReviews,statusCheckRollup,headRefName,baseRefName")
FAIL = {"FAILURE", "ERROR", "TIMED_OUT", "CANCELLED", "ACTION_REQUIRED", "STARTUP_FAILURE"}
GUESS = 2


def gh(*args):
    r = subprocess.run(["gh", *args], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError((r.stderr or r.stdout).strip().splitlines()[-1] if (r.stderr or r.stdout).strip() else "gh failed")
    return r.stdout


def ci_state(rollup):
    if not rollup:
        return "none"
    states = set()
    for c in rollup:
        if c.get("__typename") == "StatusContext":
            states.add(c.get("state") or "")
        elif (c.get("status") or "COMPLETED") != "COMPLETED":
            states.add("PENDING")
        else:
            states.add(c.get("conclusion") or "")
    if states & FAIL:
        return "failing"
    if states & {"PENDING", "EXPECTED", "QUEUED", "IN_PROGRESS"}:
        return "running"
    return "passing"


def review_status(pr):
    if pr.get("isDraft"):
        return "draft"
    return {"CHANGES_REQUESTED": "changes_requested", "APPROVED": "approved"}.get(pr.get("reviewDecision"), "needs_review")


def to_row(repo, pr, me, key_re, required):
    need, guess = required
    keys = list(dict.fromkeys(key_re.findall(pr.get("title") or ""))) or \
        list(dict.fromkeys(key_re.findall(pr.get("headRefName") or "")))
    requested = {(r.get("login") or "").lower() for r in pr.get("reviewRequests") or []}
    return {
        "repo": repo,
        "number": pr["number"],
        "title": pr.get("title") or "",
        "url": pr.get("url") or "",
        "author": (pr.get("author") or {}).get("login") or "ghost",
        "reviewStatus": review_status(pr),
        "ci": ci_state(pr.get("statusCheckRollup")),
        "approvals": sum(1 for r in pr.get("latestReviews") or [] if r.get("state") == "APPROVED"),
        "requiredApprovals": need,
        "requiredIsGuess": guess,
        "mine": bool(me) and me.lower() in requested and not pr.get("isDraft"),
        "storyKeys": keys,
        "isDraft": bool(pr.get("isDraft")),
        "updatedAt": pr.get("updatedAt") or "",
    }


def required_approvals(repo, branch):
    """(count, is_guess) from rulesets, then legacy branch protection, else a guess."""
    try:
        counts = [r["parameters"]["required_approving_review_count"]
                  for r in json.loads(gh("api", f"repos/{repo}/rules/branches/{branch}"))
                  if r.get("type") == "pull_request"]
        if counts:
            return max(counts), False
    except (RuntimeError, ValueError, KeyError, TypeError):
        pass
    try:
        out = gh("api", f"repos/{repo}/branches/{branch}/protection/required_pull_request_reviews",
                 "--jq", ".required_approving_review_count")
        return int(out.strip() or 0), False
    except RuntimeError as e:
        if "not protected" in str(e).lower():
            return 0, False
    except ValueError:
        pass
    return GUESS, True


def render(data, out):
    # "<" as < so a PR title can't close the <script> tag.
    blob = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    html = TEMPLATE.read_text(encoding="utf-8")
    assert html.count("__DATA__") == 1, "template must contain __DATA__ exactly once"
    out.write_text(html.replace("__DATA__", blob), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", type=Path, default=CONFIG)
    ap.add_argument("--stories", type=Path, help='JSON {"KEY-1": {"title": "...", "status": "..."}} from Jira')
    ap.add_argument("--out", type=Path, default=Path(tempfile.gettempdir()) / "pr-dashboard.html")
    ap.add_argument("--no-open", action="store_true")
    a = ap.parse_args()

    if not a.config.exists():
        sys.exit(f"No config at {a.config}. Run first-time setup (see SKILL.md).")
    cfg = json.loads(a.config.read_text())
    repos = [r for r in cfg.get("repos", []) if isinstance(r, str)]
    bad = [r for r in repos if not REPO_RE.match(r)]
    if bad or not repos:
        sys.exit(f"Config needs 'repos' as owner/name, bad: {bad or 'none given'}")
    key_re = re.compile(cfg.get("jiraKeyPattern") or DEFAULT_KEY)

    errors, prs = [], []
    try:
        me = gh("api", "user", "--jq", ".login").strip()
    except RuntimeError as e:
        sys.exit(f"gh isn't signed in ({e}). Run: gh auth login")

    for repo in repos:
        try:
            items = json.loads(gh("pr", "list", "--repo", repo, "--state", "open", "--limit", "100", "--json", FIELDS))
        except RuntimeError as e:
            errors.append(f"{repo}: {e}")
            continue
        if len(items) == 100:
            errors.append(f"{repo}: showing the 100 most recent open PRs only")
        rules = {b: required_approvals(repo, b) for b in {p.get("baseRefName") or "main" for p in items}}
        prs += [to_row(repo, p, me, key_re, rules[p.get("baseRefName") or "main"]) for p in items]

    stories = {k: {"title": k} for k in cfg.get("stories") or []}
    if a.stories:
        stories.update(json.loads(a.stories.read_text()))

    data = {"generatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "me": me, "repos": repos, "prs": prs, "stories": stories, "errors": errors}
    render(data, a.out)

    keys = sorted({k for p in prs for k in p["storyKeys"]} | set(cfg.get("stories") or []))
    print(f"Wrote {a.out}")
    print(f"{len(prs)} open PRs, {sum(p['mine'] for p in prs)} need your review, {len(errors)} warnings")
    print("Story keys: " + (", ".join(keys) or "none"))
    for e in errors:
        print("Warning: " + e)
    if not a.no_open:
        opener = {"darwin": "open", "linux": "xdg-open"}.get(sys.platform)
        if opener:
            subprocess.run([opener, str(a.out)], check=False)
        elif os.name == "nt":
            os.startfile(a.out)  # noqa: windows only


if __name__ == "__main__":
    main()
