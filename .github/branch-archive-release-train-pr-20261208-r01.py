#!/usr/bin/env python3
"""Preserve reviewed pull-request heads under immutable archive tags."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

REPO = "Julesc013/more-infinite-research"
PREFIX = f"repos/{REPO}"
WORK = "ops/mir-archive-release-train-pr-20261208-r01"
TAG_PREFIX = "refs/tags/archive/branches/"

def run(args, timeout=60):
    result = subprocess.run(args, text=True, capture_output=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(f"{args[0]} failed: {result.stderr.strip()[:300]}")
    return result.stdout.strip()

def remote(ref):
    value = run(["git", "ls-remote", "origin", ref])
    if not value:
        return None
    rows = value.splitlines()
    if len(rows) != 1:
        raise ValueError("Ambiguous remote ref")
    sha, actual = rows[0].split()
    if actual != ref:
        raise ValueError("Unexpected remote ref")
    return sha

def put_tag(name, sha):
    ref = TAG_PREFIX + name
    if subprocess.run(["git", "check-ref-format", ref], capture_output=True).returncode:
        raise ValueError("Invalid tag name")
    old = remote(ref)
    if old is None:
        try:
            run(["git", "push", f"--force-with-lease={ref}:", "origin", f"{sha}:{ref}"])
        except (RuntimeError, subprocess.TimeoutExpired):
            pass
    elif old != sha:
        raise ValueError("Tag already belongs to a different commit")
    if remote(ref) != sha:
        raise ValueError("Tag readback mismatch")
    return ref

def main():
    if os.environ.get("GITHUB_REPOSITORY", "").lower() != REPO.lower():
        raise ValueError("Unexpected repository")
    if os.environ.get("GITHUB_REF") != f"refs/heads/{WORK}":
        raise ValueError("Unexpected workflow branch")
    put_tag(WORK, os.environ["GITHUB_SHA"])
    entries = json.loads(Path(".github/branch-archive-release-train-pr-20261208-r01.json").read_text())
    seen = set()
    for entry in entries:
        if set(entry) != {"number", "name", "sha", "state"}:
            raise ValueError("Invalid manifest")
        number, name, sha, state = entry["number"], entry["name"], entry["sha"], entry["state"]
        if not isinstance(number, int) or number <= 0 or number in seen:
            raise ValueError("Invalid pull request")
        if name in {"main", "dev", "legacy", WORK} or not isinstance(name, str):
            raise ValueError("Protected or invalid branch")
        if not re.fullmatch(r"[0-9a-f]{40}", sha) or state not in {"open", "merged"}:
            raise ValueError("Invalid expected state")
        seen.add(number)
    done, held = [], []
    for entry in entries:
        number, name, sha, state = entry["number"], entry["name"], entry["sha"], entry["state"]
        try:
            pr = json.loads(run(["gh", "api", f"{PREFIX}/pulls/{number}"]))
            if (pr["head"]["ref"] != name or pr["head"]["sha"] != sha
                    or not pr["head"]["repo"]
                    or pr["head"]["repo"]["full_name"].lower() != REPO.lower()):
                raise ValueError("Pull request head changed")
            if state == "merged" and (pr["state"] != "closed" or not pr.get("merged_at")):
                raise ValueError("Pull request is no longer merged")
            if state == "open" and (pr["state"] != "open" or remote(f"refs/heads/{name}") != sha):
                raise ValueError("Open pull request or branch changed")
            run(["git", "fetch", "--no-tags", "--filter=blob:none", "--depth=1",
                 "origin", f"refs/pull/{number}/head"])
            if run(["git", "rev-parse", "FETCH_HEAD"]) != sha:
                raise ValueError("Fetched pull request head changed")
            tag = put_tag(name, sha)
            print(json.dumps({"archived": name, "sha": sha, "tag": tag}), flush=True)
            done.append(name)
        except (RuntimeError, ValueError, KeyError, subprocess.TimeoutExpired) as exc:
            print(json.dumps({"held": name, "reason": str(exc)}), flush=True)
            held.append(name)
    print(json.dumps({"archived_count": len(done), "held_count": len(held), "held": held}), flush=True)
    return 1 if held else 0

if __name__ == "__main__":
    sys.exit(main())
