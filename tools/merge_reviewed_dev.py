"""Archive and normally squash-merge one exact, already-reviewed MIR dev PR."""

import argparse
import json
import subprocess
import sys

# Even invocations without -B must leave the checkout untouched in plan mode.
sys.dont_write_bytecode = True
from verify_public_release import COMMIT, ORIGIN, REPOSITORY, required_check_ids


GITHUB_REPO = "github.com/" + REPOSITORY
PR_FIELDS = "number,state,headRefName,headRefOid,baseRefName,isCrossRepository,isDraft,mergeable,mergeCommit"


def run(*args):
    return subprocess.run(args, text=True, capture_output=True, timeout=120, check=False)


class ReviewedMerge:
    def __init__(self, args, command=run):
        self.args = args
        self.command = command

    def read(self, *args):
        result = self.command(*args)
        if result.returncode:
            raise ValueError(f"Read/check failed: {' '.join(args)} (exit {result.returncode})")
        return result.stdout.strip()

    def gh(self, *args):
        return json.loads(self.read("gh", *args, "--repo", GITHUB_REPO))

    def pr(self):
        return self.gh("pr", "view", str(self.args.pr), "--json", PR_FIELDS)

    def refs(self, *refs):
        rows = self.read("git", "ls-remote", "origin", *refs).splitlines()
        result = {}
        for row in rows:
            commit, ref = row.split()
            if not COMMIT.fullmatch(commit) or ref not in refs or ref in result:
                raise ValueError("Unexpected remote reference response")
            result[ref] = commit
        return result

    def identity(self):
        for options in ((), ("--push",)):
            urls = self.read("git", "remote", "get-url", "--all", *options, "origin").splitlines()
            if len(urls) != 1 or not ORIGIN.fullmatch(urls[0]):
                raise ValueError("Origin fetch/push URL is not the canonical repository")
        if self.read("gh", "api", "user", "--hostname", "github.com", "--jq", ".login") != self.args.account:
            raise ValueError("Authenticated GitHub account differs from reviewed account")

    def check_pr_identity(self, pr):
        if (pr["number"] != self.args.pr or pr["headRefOid"] != self.args.head
                or pr["baseRefName"] != "dev" or pr["isCrossRepository"] is not False
                or not pr["headRefName"] or pr["headRefName"] in {"dev", "main", "legacy"}):
            raise ValueError("Only the exact same-repository task PR targeting dev is admitted")
        self.read("git", "check-ref-format", "refs/heads/" + pr["headRefName"])

    def checks(self, branch):
        # The CLI's --required filter reports no rows for the observed repository.
        # A same-named status/job is not the canonical check. Bind the suite to
        # the exact same-repo pull_request run/branch/head and workflow path.
        repo = "repos/" + REPOSITORY
        def api(endpoint):
            return json.loads(self.read("gh", "api", repo + "/" + endpoint,
                                        "--hostname", "github.com"))
        head = self.args.head
        runs = api(f"actions/runs?event=pull_request&head_sha={head}&per_page=100")
        if runs["total_count"] > len(runs["workflow_runs"]):
            raise ValueError("Incomplete workflow run readback")
        suites = {r["check_suite_id"]: r["path"] for r in runs["workflow_runs"]
                  if (r["head_sha"], r["head_branch"], r["event"]) == (head, branch, "pull_request")
                  and any((p["number"], p["base"]["ref"], p["base"]["sha"],
                           p["head"]["ref"], p["head"]["sha"])
                          == (self.args.pr, "dev", self.args.base, branch, head)
                          for p in r["pull_requests"])}
        checks = api(f"commits/{head}/check-runs?filter=latest&per_page=100")
        if checks["total_count"] > len(checks["check_runs"]):
            raise ValueError("Incomplete check run readback")
        return required_check_ids(suites, checks["check_runs"], head, "Reviewed PR")

    def open_pr(self):
        pr = self.pr()
        self.check_pr_identity(pr)
        if pr["state"] != "OPEN" or pr["isDraft"] is not False or pr["mergeable"] != "MERGEABLE":
            raise ValueError("PR is not open, non-draft and mergeable")
        branch = pr["headRefName"]
        for option, allowed in (("--base", set()), ("--head", {self.args.pr})):
            dependent = self.gh("pr", "list", "--state", "open", option, branch,
                                "--limit", "100", "--json", "number")
            if any(row["number"] not in allowed for row in dependent):
                raise ValueError("Another open PR depends on the task branch")
        checks = self.checks(branch)
        head_ref, base_ref = "refs/heads/" + branch, "refs/heads/dev"
        if self.refs(head_ref, base_ref) != {head_ref: self.args.head, base_ref: self.args.base}:
            raise ValueError("Remote head or dev moved; reconcile and review before merging")
        if self.read("git", "rev-parse", self.args.head + "^{tree}") != self.args.tree:
            raise ValueError("Reviewed head tree differs")
        self.read("git", "merge-base", "--is-ancestor", self.args.base, self.args.head)
        return branch, checks

    def archive_head(self, tag):
        ref = "refs/tags/" + tag
        rows = self.refs(ref, ref + "^{}")
        return rows.get(ref + "^{}", rows.get(ref))

    def archive_choice(self, branch):
        primary = "archive/branches/" + branch
        for tag in (primary, primary + "-" + self.args.head,
                    "archive/branches/by-head-" + self.args.head):
            found = self.archive_head(tag)
            if found in (None, self.args.head):
                return tag, found is not None
        raise ValueError("Archive names occupied by different objects; reconcile without overwriting")

    def apply_archive(self, tag):
        ref = "refs/tags/" + tag
        # A lightweight remote tag from the reviewed commit; never force or replace.
        try:
            self.command("git", "push", "--no-follow-tags", "origin", self.args.head + ":" + ref)
        except (OSError, subprocess.TimeoutExpired):
            pass  # A lost response may already have created the tag.
        if self.archive_head(tag) != self.args.head:
            raise ValueError("Archive push not verified; stop and reconcile remote custody")

    def merged_readback(self, branch):
        pr = self.pr()
        self.check_pr_identity(pr)
        if pr["headRefName"] != branch or pr["state"] != "MERGED":
            raise ValueError("Merge not confirmed; check the exact PR before any further attempt")
        commit = (pr["mergeCommit"] or {}).get("oid", "")
        if not COMMIT.fullmatch(commit):
            raise ValueError("Merged PR does not identify an exact commit")
        self.read("git", "fetch", "--no-tags", "origin", "dev")
        if self.read("git", "rev-parse", commit + "^{tree}") != self.args.tree:
            raise ValueError("Merged commit tree differs from reviewed tree")
        if self.read("git", "rev-list", "--parents", "-n", "1", commit).split() != [commit, self.args.base]:
            raise ValueError("Merged commit parent differs from reviewed dev base")
        base_ref, head_ref = "refs/heads/dev", "refs/heads/" + branch
        refs = self.refs(base_ref, head_ref)
        if refs.get(base_ref) != commit:
            raise ValueError("Exact merged commit verified, but remote dev has advanced; reconcile")
        return {"merged_commit": commit, "remote_branch_head": refs.get(head_ref)}

    def execute(self):
        a = self.args
        if a.apply and (not a.custody_released or not a.reviewed_ref.strip()):
            raise ValueError("Apply requires reviewed reference and explicit released custody attestation")
        self.identity()
        branch, checks = self.open_pr()
        tag, exists = self.archive_choice(branch)
        result = {"mode": "apply" if a.apply else "plan", "pr": a.pr, "branch": branch,
                  "head": a.head, "base": a.base, "tree": a.tree, "account": a.account,
                  "reviewed_ref": a.reviewed_ref, "custody_released": a.custody_released,
                  "checks": checks, "archive_tag": tag, "archive_exists": exists}
        if not a.apply:
            return result
        if not exists:
            self.apply_archive(tag)
        if self.archive_head(tag) != a.head:
            raise ValueError("Exact archive readback failed")
        if self.open_pr()[0] != branch:
            raise ValueError("PR branch changed")
        try:
            self.command("gh", "pr", "merge", str(a.pr), "--repo", GITHUB_REPO,
                         "--squash", "--match-head-commit", a.head)
        except (OSError, subprocess.TimeoutExpired):
            pass  # Reconcile the exact PR state, never retry the mutation blindly.
        result.update(self.merged_readback(branch))
        if self.archive_head(tag) != a.head:
            raise ValueError("Merged, but exact archive no longer verifies; reconcile custody")
        return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pr", required=True, type=int)
    for field in ("head", "base", "tree", "account"):
        parser.add_argument("--" + field, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--plan", action="store_true", help="Read only (default)")
    mode.add_argument("--apply", action="store_true", help="Archive then normally merge the reviewed PR")
    parser.add_argument("--reviewed-ref", default="")
    parser.add_argument("--custody-released", action="store_true",
                        help="Attest no running/pending job, named review or custody needs the task branch")
    args = parser.parse_args(argv)
    if args.pr <= 0 or any(not COMMIT.fullmatch(getattr(args, field)) for field in ("head", "base", "tree")):
        parser.error("Use a positive PR number and full lowercase 40-character head, base and tree SHAs")
    try:
        print(json.dumps(ReviewedMerge(args).execute(), indent=2))
    except (ValueError, KeyError, OSError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"Merge refused or unconfirmed: {error}\n")


if __name__ == "__main__":
    main()
