"""Exercise reviewed dev merge with a stateful subprocess double; no real GitHub writes."""

import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from merge_reviewed_dev import GITHUB_REPO, REPOSITORY, ReviewedMerge
from verify_public_release import MAIN_CHECKS


BASE, HEAD, TREE, MERGED, OTHER = (str(n) * 40 for n in range(1, 6))
BRANCH = "tools/example"
ARCHIVE = "archive/branches/" + BRANCH


class Remote:
    def __init__(self):
        self.calls = []
        self.refs = {"refs/heads/dev": BASE, "refs/heads/" + BRANCH: HEAD}
        self.pr = dict(number=42, state="OPEN", headRefName=BRANCH, headRefOid=HEAD,
                       baseRefName="dev", isCrossRepository=False, isDraft=False,
                       mergeable="MERGEABLE", mergeCommit=None)
        suites = {path: n for n, path in enumerate(sorted(set(MAIN_CHECKS.values())), 1)}
        self.runs = [dict(check_suite_id=suite, path=path, head_sha=HEAD, head_branch=BRANCH,
                          event="pull_request", pull_requests=[dict(number=42,
                          base=dict(ref="dev", sha=BASE), head=dict(ref=BRANCH, sha=HEAD))])
                     for path, suite in suites.items()]
        self.checks = [dict(name=name, id=n, head_sha=HEAD, status="completed", conclusion="success",
                            app=dict(slug="github-actions"), check_suite=dict(id=suites[path]))
                       for n, (name, path) in enumerate(MAIN_CHECKS.items(), 1)]
        self.truncated_runs = self.truncated_checks = False
        self.dependents = {"--base": [], "--head": [{"number": 42}]}
        self.account = "Julesc013"
        self.origin = "https://github.com/" + REPOSITORY + ".git"
        self.ancestor = True
        self.tree = TREE
        self.merged_tree = TREE
        self.merged_parent = BASE
        self.lost_merge = False
        self.lost_archive = False
        self.refuse_merge = False
        self.refuse_archive = False
        self.move_after_archive = False
        self.move_after_merge = False

    def __call__(self, *args):
        self.calls.append(args)
        def reply(stdout="", code=0):
            if not isinstance(stdout, str):
                stdout = json.dumps(stdout)
            return subprocess.CompletedProcess(args, code, stdout, "")

        if args[:3] == ("git", "remote", "get-url"):
            return reply(self.origin)
        if args[:3] == ("gh", "api", "user"):
            assert args[3:5] == ("--hostname", "github.com")
            return reply(self.account)
        if args[:3] == ("gh", "pr", "view"):
            return reply(self.pr)
        if args[:2] == ("git", "check-ref-format"):
            return reply()
        if args[:3] == ("gh", "pr", "list"):
            return reply(self.dependents[args[5]])
        if args[:2] == ("gh", "api"):
            assert args[3:] == ("--hostname", "github.com")
            prefix = "repos/" + REPOSITORY
            if args[2] == prefix + f"/actions/runs?event=pull_request&head_sha={HEAD}&per_page=100":
                return reply(dict(workflow_runs=self.runs, total_count=len(self.runs) + self.truncated_runs))
            if args[2] == prefix + f"/commits/{HEAD}/check-runs?filter=latest&per_page=100":
                return reply(dict(check_runs=self.checks, total_count=len(self.checks) + self.truncated_checks))
        if args[:3] == ("git", "ls-remote", "origin"):
            return reply("\n".join(f"{self.refs[ref]}\t{ref}" for ref in args[3:] if ref in self.refs))
        if args[:2] == ("git", "rev-parse"):
            return reply(self.merged_tree if args[2] == MERGED + "^{tree}" else self.tree)
        if args[:3] == ("git", "merge-base", "--is-ancestor"):
            return reply(code=0 if self.ancestor else 1)
        if args[:4] == ("git", "push", "--no-follow-tags", "origin"):
            ref = args[4].split(":", 1)[1]
            if not self.refuse_archive:
                self.refs[ref] = HEAD
                if self.move_after_archive:
                    self.refs["refs/heads/dev"] = OTHER
            if self.lost_archive:
                raise subprocess.TimeoutExpired(args, 120)
            return reply(code=int(self.refuse_archive))
        if args[:3] == ("gh", "pr", "merge"):
            if not self.refuse_merge:
                self.pr.update(state="MERGED", mergeCommit={"oid": MERGED})
                self.refs["refs/heads/dev"] = OTHER if self.move_after_merge else MERGED
                del self.refs["refs/heads/" + BRANCH]
            if self.lost_merge:
                raise subprocess.TimeoutExpired(args, 120)
            return reply(code=int(self.refuse_merge))
        if args == ("git", "fetch", "--no-tags", "origin", "dev"):
            return reply()
        if args[:3] == ("git", "rev-list", "--parents"):
            return reply(MERGED + " " + self.merged_parent)
        raise AssertionError(f"Unexpected command {args}")

    def writes(self):
        return [call for call in self.calls if call[:2] in {("git", "push"), ("git", "fetch")}
                or call[:3] == ("gh", "pr", "merge")]


class ReviewedMergeTests(unittest.TestCase):
    def setUp(self):
        self.remote = Remote()
        self.args = SimpleNamespace(pr=42, head=HEAD, base=BASE, tree=TREE, account="Julesc013",
                                    apply=False, reviewed_ref="review receipt 42", custody_released=True)

    def execute(self, apply=False):
        self.args.apply = apply
        return ReviewedMerge(self.args, self.remote).execute()

    def test_plan_is_read_only(self):
        self.remote.checks.append({"name": "optional-native-job", "status": "completed", "conclusion": "skipped"})
        result = self.execute()
        self.assertEqual(result["archive_tag"], ARCHIVE)
        self.assertFalse(result["archive_exists"])
        self.assertEqual(result["checks"], {row["name"]: row["id"] for row in self.remote.checks
                                            if row["name"] in MAIN_CHECKS})
        self.assertEqual(self.remote.writes(), [])

    def test_exact_apply_archives_before_recheck_and_normal_merge(self):
        result = self.execute(True)
        push, merge, fetch = self.remote.writes()
        self.assertEqual(push, ("git", "push", "--no-follow-tags", "origin", HEAD + ":refs/tags/" + ARCHIVE))
        self.assertEqual(merge, ("gh", "pr", "merge", "42", "--repo", GITHUB_REPO,
                                 "--squash", "--match-head-commit", HEAD))
        self.assertEqual(fetch, ("git", "fetch", "--no-tags", "origin", "dev"))
        middle = self.remote.calls[self.remote.calls.index(push):self.remote.calls.index(merge)]
        self.assertTrue(any(c[:2] == ("gh", "api") and "/check-runs?" in c[2] for c in middle))
        self.assertTrue(any(c[:3] == ("git", "ls-remote", "origin") for c in middle))
        self.assertEqual(result["merged_commit"], MERGED)
        self.assertIsNone(result["remote_branch_head"])

    def test_refuses_wrong_pr_and_unready_checks_without_writes(self):
        cases = [("wrong ref", lambda r: r.pr.update(headRefOid=OTHER)),
                 ("wrong base", lambda r: r.pr.update(baseRefName="main")),
                 ("permanent head", lambda r: r.pr.update(headRefName="main")),
                 ("fork", lambda r: r.pr.update(isCrossRepository=True)),
                 ("draft", lambda r: r.pr.update(isDraft=True)),
                 ("unknown mergeability", lambda r: r.pr.update(mergeable="UNKNOWN")),
                 ("moved dev", lambda r: r.refs.update({"refs/heads/dev": OTHER})),
                 ("moved task", lambda r: r.refs.update({"refs/heads/" + BRANCH: OTHER})),
                 ("wrong tree", lambda r: setattr(r, "tree", OTHER)),
                 ("divergent", lambda r: setattr(r, "ancestor", False)),
                 ("wrong account", lambda r: setattr(r, "account", "other")),
                 ("wrong origin", lambda r: setattr(r, "origin", "https://example.org/repo")),
                 ("pending", lambda r: r.checks[0].update(status="queued", conclusion=None)),
                 ("failure", lambda r: r.checks[0].update(conclusion="failure")),
                 ("missing", lambda r: r.checks.pop()),
                 ("latest canonical failure", lambda r: r.checks.append(dict(r.checks[0], id=100, conclusion="failure"))),
                 ("impostor workflow", lambda r: r.runs[0].update(path=".github/workflows/unrelated.yml")),
                 ("wrong check suite", lambda r: r.checks[0].update(check_suite={"id": 999})),
                 ("wrong app", lambda r: r.checks[0].update(app={"slug": "other-app"})),
                 ("wrong check SHA", lambda r: r.checks[0].update(head_sha=OTHER)),
                 ("wrong event", lambda r: r.runs[0].update(event="push")),
                 ("wrong run SHA", lambda r: r.runs[0].update(head_sha=OTHER)),
                 ("wrong run branch", lambda r: r.runs[0].update(head_branch="other")),
                 ("missing PR association", lambda r: r.runs[0].update(pull_requests=[])),
                 ("wrong PR", lambda r: r.runs[0]["pull_requests"][0].update(number=43)),
                 ("wrong PR base", lambda r: r.runs[0]["pull_requests"][0]["base"].update(sha=OTHER)),
                 ("truncated run response", lambda r: setattr(r, "truncated_runs", True)),
                 ("truncated check response", lambda r: setattr(r, "truncated_checks", True)),
                 ("dependent base", lambda r: r.dependents["--base"].append({"number": 43})),
                 ("dependent head", lambda r: r.dependents["--head"].append({"number": 43}))]
        for label, mutate in cases:
            with self.subTest(label=label):
                self.remote = Remote()
                mutate(self.remote)
                with self.assertRaises(ValueError):
                    self.execute(True)
                self.assertEqual(self.remote.writes(), [])

    def test_latest_canonical_check_supersedes_earlier_failure(self):
        earlier = self.remote.checks[0]
        earlier.update(conclusion="failure")
        self.remote.checks.append(dict(earlier, id=100, conclusion="success"))
        self.assertEqual(self.execute()["checks"][earlier["name"]], 100)

    def test_apply_requires_custody_and_review(self):
        self.args.custody_released = False
        with self.assertRaisesRegex(ValueError, "released custody"):
            self.execute(True)
        self.args.custody_released = True
        self.args.reviewed_ref = "  "
        with self.assertRaisesRegex(ValueError, "reviewed reference"):
            self.execute(True)
        self.assertEqual(self.remote.calls, [])

    def test_archive_collision_and_existing_annotated_tag(self):
        self.remote.refs["refs/tags/" + ARCHIVE] = OTHER
        result = self.execute(True)
        self.assertEqual(result["archive_tag"], ARCHIVE + "-" + HEAD)
        self.assertEqual(self.remote.refs["refs/tags/" + ARCHIVE], OTHER)
        self.remote = Remote()
        self.remote.refs.update({"refs/tags/" + ARCHIVE: OTHER, "refs/tags/" + ARCHIVE + "^{}": HEAD})
        result = self.execute(True)
        self.assertTrue(result["archive_exists"])
        self.assertFalse(any(c[:2] == ("git", "push") for c in self.remote.writes()))

    def test_failed_archive_and_moved_base_do_not_merge(self):
        for field in ("refuse_archive", "move_after_archive"):
            with self.subTest(field=field):
                self.remote = Remote()
                setattr(self.remote, field, True)
                with self.assertRaises(ValueError):
                    self.execute(True)
                self.assertEqual(len(self.remote.writes()), 1)

    def test_lost_responses_reconcile_without_retry(self):
        self.remote.lost_merge = self.remote.lost_archive = True
        self.assertEqual(self.execute(True)["merged_commit"], MERGED)
        self.assertEqual(len(self.remote.writes()), 3)
        self.remote = Remote()
        self.remote.refuse_merge = self.remote.lost_merge = True
        with self.assertRaisesRegex(ValueError, "Merge not confirmed"):
            self.execute(True)
        self.assertEqual(len(self.remote.writes()), 2)

    def test_readback_requires_exact_tree_parent_and_remote_dev(self):
        for field, value in (("merged_tree", OTHER), ("merged_parent", OTHER), ("move_after_merge", True)):
            with self.subTest(field=field):
                self.remote = Remote()
                setattr(self.remote, field, value)
                with self.assertRaises(ValueError):
                    self.execute(True)
                self.assertEqual(len(self.remote.writes()), 3)


if __name__ == "__main__":
    unittest.main()
