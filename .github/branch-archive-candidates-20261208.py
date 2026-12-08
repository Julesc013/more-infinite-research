#!/usr/bin/env python3
"""Archive superseded release candidates while retaining their exact commits."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlencode

REPOSITORY = "Julesc013/more-infinite-research"
PREFIX = f"repos/{REPOSITORY}"
CLEANUP_BRANCH = "ops/mir-archive-candidates-20261208"
ARCHIVE_PREFIX = "refs/tags/archive/branches/"
AUTHORIZED_HISTORICAL = ['preserve/dependabot-setup-python-997-3c79aac-r01','preserve/dependabot-upload-627-9eb80ae-r01','review/final-support-applicability-aero-preserved-r02','review/mir515-prepared-default-original-r01','review/se-mining-manufacturing-aero-r01']
SENSITIVE = re.compile(r"^(?:evidence|review|preserv[^/]*|qualif[^/]*)/|custod", re.I)

def run(arguments, *, allowed=(0,), timeout=60):
    result = subprocess.run(arguments, text=True, capture_output=True, timeout=timeout)
    if result.returncode not in allowed:
        raise RuntimeError(f"{arguments[0]} failed: {result.stderr.strip()[:300]}")
    return result

def api(path):
    return json.loads(run(["gh", "api", path]).stdout)

def open_branches():
    branches = set()
    for page in range(1, 11):
        pulls = api(f"{PREFIX}/pulls?state=open&per_page=100&page={page}")
        if not isinstance(pulls, list):
            raise ValueError("Unexpected pull request page")
        for pull in pulls:
            for side in ("head", "base"):
                value = pull[side]
                repo = value.get("repo")
                if repo and repo.get("full_name", "").lower() == REPOSITORY.lower():
                    branches.add(value["ref"])
        if len(pulls) < 100:
            return branches
    raise ValueError("Pull request pagination bound exceeded")

def has_active_run(name):
    query = urlencode({"branch": name, "per_page": 100})
    result = api(f"{PREFIX}/actions/runs?{query}")
    if result["total_count"] > 100:
        raise ValueError("Too many workflow runs to inspect safely")
    return any(job["status"] != "completed" for job in result["workflow_runs"])

def remote_ref(ref):
    output = run(["git", "ls-remote", "origin", ref]).stdout.strip()
    if not output:
        return None
    rows = output.splitlines()
    if len(rows) != 1:
        raise ValueError("Ambiguous remote ref")
    sha, actual = rows[0].split()
    if actual != ref:
        raise ValueError("Remote returned another ref")
    return sha

def validate(entries):
    if not isinstance(entries, list) or not entries:
        raise ValueError("Empty archive list")
    seen = set()
    for entry in entries:
        if set(entry) != {"name", "sha", "tree", "proof_tag"}:
            raise ValueError("Invalid manifest fields")
        name, sha, tree, proof_tag = entry["name"], entry["sha"], entry["tree"], entry["proof_tag"]
        if (not isinstance(name, str) or name in seen or (SENSITIVE.search(name) and name not in AUTHORIZED_HISTORICAL)
                or name in {"main", "dev", "legacy", CLEANUP_BRANCH}):
            raise ValueError("Duplicate, protected or custody-related branch")
        if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{40}", sha):
            raise ValueError("Invalid expected commit")
        if not isinstance(tree, str) or not re.fullmatch(r"[0-9a-f]{40}", tree):
            raise ValueError("Invalid expected tree")
        if not isinstance(proof_tag, str) or not proof_tag:
            raise ValueError("Invalid released proof tag")
        for ref in (f"refs/heads/{name}", ARCHIVE_PREFIX + name, f"refs/tags/{proof_tag}"):
            if run(["git", "check-ref-format", ref], allowed=(0, 1)).returncode:
                raise ValueError("Invalid Git ref")
        seen.add(name)

def main():
    if os.environ.get("GITHUB_REPOSITORY", "").lower() != REPOSITORY.lower():
        raise ValueError("Unexpected repository")
    if os.environ.get("GITHUB_REF") != f"refs/heads/{CLEANUP_BRANCH}":
        raise ValueError("Unexpected workflow branch")
    entries = json.loads(Path(".github/branch-archive-candidates-20261208.json").read_text())
    validate(entries)
    # Preserve this job, its exact manifest and its logs' corresponding source.
    job_sha = os.environ["GITHUB_SHA"]
    job_tag = ARCHIVE_PREFIX + CLEANUP_BRANCH
    old_tag = remote_ref(job_tag)
    if old_tag not in (None, job_sha):
        raise ValueError("Cleanup archive tag already points elsewhere")
    run(["git", "push", "origin", f"{job_sha}:{job_tag}"])
    if remote_ref(job_tag) != job_sha:
        raise ValueError("Cleanup archive tag did not verify")

    done, held = [], []
    for entry in entries:
        name, sha, tree, proof_tag = entry["name"], entry["sha"], entry["tree"], entry["proof_tag"]
        branch, tag = f"refs/heads/{name}", ARCHIVE_PREFIX + name
        try:
            proof_ref = f"refs/tags/{proof_tag}"
            run(["git", "fetch", "--no-tags", "--filter=blob:none", "--depth=1", "origin", proof_ref])
            release = api(f"{PREFIX}/releases/tags/{proof_tag}")
            if release.get("tag_name") != proof_tag or release.get("draft") or not release.get("published_at"):
                raise ValueError("Superseding release is unavailable or unpublished")
            if remote_ref(branch) != sha or remote_ref(tag) is not None:
                raise ValueError("Branch changed or archive tag already exists")
            run(["git", "fetch", "--no-tags", "--filter=blob:none", "--depth=1", "origin", branch])
            branch_tree = run(["git", "rev-parse", f"{sha}^{{tree}}"]).stdout.strip()
            if branch_tree != tree:
                raise ValueError("Candidate branch tree changed")
            if name in open_branches() or has_active_run(name):
                raise ValueError("Pull request or workflow became active")
            lease = f"--force-with-lease={branch}:{sha}"
            absent_tag_lease = f"--force-with-lease={tag}:"
            try:
                run(["git", "push", "--atomic", lease, absent_tag_lease, "origin",
                     f"{sha}:{tag}", f":{branch}"])
            except (RuntimeError, subprocess.TimeoutExpired):
                # A lost response may follow a successful atomic push. Read back both refs.
                pass
            current_branch, current_tag = remote_ref(branch), remote_ref(tag)
            if current_branch is None and current_tag != sha:
                run(["git", "push", f"--force-with-lease={branch}:", "origin", f"{sha}:{branch}"])
                raise ValueError("Archive tag changed after deletion; branch restored")
            if current_branch is not None or current_tag != sha:
                raise ValueError("Final branch or tag readback differed")
            done.append(name)
            print(json.dumps({"archived": name, "sha": sha, "tag": tag}), flush=True)
        except (RuntimeError, ValueError, KeyError, subprocess.TimeoutExpired) as exc:
            held.append({"branch": name, "reason": str(exc)})
            print(json.dumps({"held": name, "reason": str(exc)}), flush=True)
    print(json.dumps({"archived_count": len(done), "held_count": len(held), "held": held}), flush=True)
    return 1 if held else 0

if __name__ == "__main__":
    sys.exit(main())
