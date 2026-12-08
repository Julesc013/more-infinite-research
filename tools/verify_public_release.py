"""Verify MIR promotion and GitHub releases against the exact frozen files."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from http.client import IncompleteRead
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

import release


REPOSITORY = "Julesc013/more-infinite-research"
API = f"https://api.github.com/repos/{REPOSITORY}/"
ORIGIN = re.compile(r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)"
                    + re.escape(REPOSITORY) + r"(?:\.git)?/?", re.IGNORECASE)
SHA256 = re.compile(r"[0-9a-fA-F]{64}")
COMMIT = re.compile(r"[0-9a-f]{40}")
MAIN_CHECKS = {
    "branch-policy": ".github/workflows/branch-policy.yml",
    "verification-plan": ".github/workflows/validate.yml",
    "native-tooling-controls": ".github/workflows/validate.yml",
    "host-controls": ".github/workflows/validate.yml",
}
RETRYABLE_HTTP = {404, 429, 500, 502, 503, 504}
LEGACY_NOTE_NAMES = {"release-notes.md": "RELEASE_NOTES.md", "upload-text.txt": "UPLOAD.txt"}
RESERVED_NAMES = {name.lower() for name in (*LEGACY_NOTE_NAMES, *LEGACY_NOTE_NAMES.values())} | {".", ".."}


def _git(primary, *arguments):
    return subprocess.check_output(["git", *arguments], cwd=primary, timeout=30,
                                   env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})


def _git_text(primary, *arguments):
    return _git(primary, *arguments).decode("utf-8").strip()


def _require_canonical_checkout(primary):
    root = _git_text(primary, "rev-parse", "--show-toplevel")
    origin = _git_text(primary, "remote", "get-url", "origin")
    if Path(root).resolve() != primary or not ORIGIN.fullmatch(origin):
        raise ValueError("The checkout must be from the canonical repository")


def _primary_revision(primary):
    _require_canonical_checkout(primary)
    branch = _git_text(primary, "branch", "--show-current")
    if not branch:
        raise ValueError("The primary checkout must be on a branch of the canonical repository")
    head = _git_text(primary, "rev-parse", "HEAD")
    ref = f"refs/heads/{branch}"
    remote = _git_text(primary, "ls-remote", "--heads", "origin", ref).split()
    if _git(primary, "status", "--porcelain=v1", "--untracked-files=normal") or remote != [head, ref]:
        raise ValueError("The primary checkout must be clean and equal to its remote branch")
    return head


def _notes(primary, commit, title):
    tagged = _git(primary, "show", f"{commit}:docs/release-notes.md")
    upload = _git(primary, "show", f"{commit}:docs/upload-text.txt")
    front_matter = re.match(rb"\A---\r?\n(?P<metadata>.*?)\r?\n---(?:\r?\n|\Z)", tagged, re.DOTALL)
    notes = tagged[front_matter.end():].lstrip(b"\r\n") if front_matter else tagged
    if front_matter:
        declared = re.findall(rb'''(?m)^(?:title|applies_to):[ \t]*["']?(MIR [0-9]+\.[0-9]+\.[0-9]+)\b''',
                              front_matter["metadata"])
        if any(value != title.encode("utf-8") for value in declared):
            raise ValueError("Tagged release note metadata names a different release")
    headers, separator, upload_body = upload.replace(b"\r\n", b"\n").partition(b"\n\n")
    if (not separator or headers.split(b"\n")[0] != title.encode("utf-8")
            or not notes.strip() or _text(notes) != _text(upload_body)):
        raise ValueError("Tagged release notes and upload text differ")
    return notes, upload, release.digest(tagged)


def _text(value):
    return value.decode("utf-8").replace("\r\n", "\n").strip()


def _read(url, maximum, accept):
    for attempt in range(1, 4):
        request = Request(url, headers={"Accept": accept, "User-Agent": "MIR-public-release-readback"})
        try:
            with urlopen(request, timeout=45) as response:
                data = response.read(maximum + 1)
                if response.status != 200 or len(data) > maximum:
                    raise ValueError(f"Unexpected response status or size for {url}")
            return data
        except (URLError, TimeoutError, ConnectionError, IncompleteRead) as error:
            if attempt == 3 or (isinstance(error, HTTPError) and error.code not in RETRYABLE_HTTP):
                raise
            if isinstance(error, HTTPError):
                error.close()
            time.sleep(5 * attempt)


def _public_metadata(endpoint, receipt, name):
    data = _read(API + endpoint, 2 * 1024 * 1024, "application/vnd.github+json")
    (receipt / name).write_bytes(data)
    return json.loads(data)


def _require_remote_main(primary, commit):
    ref = "refs/heads/main"
    if _git_text(primary, "ls-remote", "--heads", "origin", ref).split() != [commit, ref]:
        raise ValueError(f"Current remote main differs from reviewed promotion {commit}")


def _promotion_checks(primary, commit):
    _require_remote_main(primary, commit)
    runs_url = API + f"actions/runs?branch=main&event=push&head_sha={commit}&per_page=25"
    runs = json.loads(_read(runs_url, 2 * 1024 * 1024, "application/vnd.github+json"))
    suites = {run["check_suite_id"]: run["path"] for run in runs["workflow_runs"]
              if (run["head_sha"], run["head_branch"], run["event"]) == (commit, "main", "push")}
    endpoint = f"commits/{commit}/check-runs?filter=latest&per_page=100"
    response = json.loads(_read(API + endpoint, 2 * 1024 * 1024, "application/vnd.github+json"))
    return required_check_ids(suites, response["check_runs"], commit, "Post-merge")


def required_check_ids(suites, check_runs, commit, gate):
    """Require the latest canonical GitHub Actions job for each declared workflow."""
    latest = {}
    for check in check_runs:
        name = check["name"]
        if name not in MAIN_CHECKS or check["head_sha"] != commit:
            continue
        if ((check.get("app") or {}).get("slug") != "github-actions"
                or suites.get(check["check_suite"]["id"]) != MAIN_CHECKS[name]):
            continue
        if name not in latest or check["id"] > latest[name]["id"]:
            latest[name] = check
    for name in MAIN_CHECKS:
        check = latest.get(name)
        if check is None:
            raise ValueError(f"{gate} {name} is missing for {commit}")
        if (check["status"], check["conclusion"]) != ("completed", "success"):
            state = check["conclusion"] if check["status"] == "completed" else check["status"]
            raise ValueError(f"{gate} {name} is {state} for {commit}")
    return {name: latest[name]["id"] for name in MAIN_CHECKS}


def _public_assets(inventory):
    rows = [*inventory["assets"], {**inventory["checksums"], "label": "SHA256 checksums"}]
    if "early_cohort" in inventory:
        cohort = inventory["early_cohort"]
        rows.extend([*cohort["assets"], {**cohort["checksums"], "label": "SHA256 checksums (early editions)"}])
    assets = {row["name"]: row for row in rows}
    if len(assets) != len(rows) or any(
        name.lower() in RESERVED_NAMES or not re.fullmatch(r"[A-Za-z0-9_.-]+", name)
        for name in assets
    ):
        raise ValueError("Unsafe or repeated asset name in the frozen inventory")
    return assets


def _verified_asset(tag, expected, public, stage):
    name = expected["name"]
    size = expected["bytes"]
    expected_hash = expected.get("archive_sha256", expected.get("sha256"))
    url = f"https://github.com/{REPOSITORY}/releases/download/{tag}/{quote(name)}"
    if (public["browser_download_url"] != url or public["size"] != size or public["state"] != "uploaded"
            or ("label" in expected and public.get("label") != expected["label"])):
        raise ValueError(f"Unexpected public metadata for {name}")
    data = _read(url, size, "application/octet-stream")
    actual = release.digest(data)
    if len(data) != size or actual != expected_hash:
        raise ValueError(f"Unexpected anonymous download bytes for {name} (read {len(data)} bytes, SHA-256 {actual})")
    (stage / name).write_bytes(data)
    return {"name": name, "id": public["id"], "bytes": size, "sha256": actual}


def _file_hashes(directory):
    files = {}
    for path in directory.iterdir():
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Unexpected entry in delivery directory: {path}")
        files[path.name] = release.digest(path.read_bytes())
    return files


def _install(stage, destination, files):
    if destination.resolve() != destination:
        raise ValueError(f"Unexpected delivery path. Verified downloads remain at {stage}")
    if not destination.exists():
        try:
            stage.rename(destination)
            stage = None
        except OSError:
            if not destination.exists():
                raise
    installed_files = _file_hashes(destination)
    if installed_files != files:
        if stage is None:
            raise ValueError(f"Files changed after installing {destination}")
        legacy_files = {LEGACY_NOTE_NAMES.get(name, name): digest for name, digest in files.items()}
        if installed_files != legacy_files:
            raise ValueError(f"Existing delivery differs. Verified downloads remain at {stage}")
    if stage is not None:
        for name in files:
            (stage / name).unlink()
        stage.rmdir()
    return installed_files


def _frozen_inventory(frozen, inventory_sha256):
    frozen_bytes = (frozen / release.INVENTORY_NAME).read_bytes()
    if release.digest(frozen_bytes) != inventory_sha256:
        raise ValueError("Frozen release inventory digest differs")
    inventory = json.loads(frozen_bytes)
    if not isinstance(inventory, dict):
        raise ValueError("Invalid frozen release inventory")
    inventory.pop("inventory_sha256", None)
    if release._inventory_bytes(inventory) != frozen_bytes:
        raise ValueError("Frozen release inventory is not canonical or its self-digest differs")
    if inventory.get("schema") != 1 or inventory.get("kind") != release.KIND:
        raise ValueError("Unsupported frozen release inventory")
    return inventory


def verify_delivery(primary, frozen, inventory_sha256, commit, release_id, prerelease, receipt, *,
                    resume=False, public_notes_revision=None):
    if not COMMIT.fullmatch(commit) or not SHA256.fullmatch(inventory_sha256) or release_id <= 0:
        raise ValueError("A full reviewed commit, frozen inventory digest and valid release ID are required")
    inventory_sha256 = inventory_sha256.lower()
    inventory = _frozen_inventory(frozen, inventory_sha256)
    source = inventory["source"]
    identity = release._release_identity(source["source_distribution_version"])
    if identity != inventory["release"]:
        raise ValueError("Release identity differs from the frozen player version")
    assets = _public_assets(inventory)
    primary = primary.resolve(strict=True)
    tag, title = identity["tag"], identity["title"]
    if _git_text(primary, "rev-parse", commit + "^{tree}") != source["tree"]:
        raise ValueError("The reviewed tag commit differs from the frozen tree")
    notes, upload, notes_blob = _notes(primary, commit, title)
    public_notes = notes
    notes_primary_head = None
    if public_notes_revision:
        if not COMMIT.fullmatch(public_notes_revision):
            raise ValueError("The amended release notes require a full reviewed commit")
        notes_primary_head = _git_text(primary, "rev-parse", "HEAD")
        if _git_text(primary, "merge-base", public_notes_revision, notes_primary_head) != public_notes_revision:
            raise ValueError("The amended release notes commit is not in the primary history")
        public_notes, _, _ = _notes(primary, public_notes_revision, title)
    checkpoint_path = receipt / "verified-download-stage.json"
    release_binding = {"tag_commit": commit, "release_id": release_id, "prerelease": prerelease,
                       "inventory_sha256": inventory_sha256}
    if public_notes_revision:
        release_binding["public_notes_revision"] = public_notes_revision
    checkpoint = None
    if resume:
        if (receipt / "anonymous-readback.json").exists():
            raise ValueError("The receipt already records a completed delivery")
        if not checkpoint_path.is_file():
            raise ValueError("The receipt has no verified anonymous download checkpoint")
        checkpoint = json.loads(checkpoint_path.read_bytes())
        if not isinstance(checkpoint, dict) or checkpoint.get("release") != release_binding:
            raise ValueError("The verified download checkpoint belongs to a different release")
        observations = Path(tempfile.mkdtemp(prefix="resume-", dir=receipt))
    else:
        receipt.mkdir(parents=True, exist_ok=False)
        observations = receipt

    def read_public(suffix):
        ref = _public_metadata("git/ref/tags/" + tag, observations, f"public-tag{suffix}.json")["object"]
        target = ref
        if ref["type"] == "tag":
            target = _public_metadata("git/tags/" + ref["sha"], observations,
                                      f"public-tag-annotation{suffix}.json")["object"]
        if target["type"] != "commit" or target["sha"] != commit:
            raise ValueError("The public tag does not point to the reviewed commit")
        public = _public_metadata(f"releases/{release_id}", observations, f"public-release{suffix}.json")
        if (public["id"], public["tag_name"], public["name"], public["draft"], public["prerelease"],
            public.get("immutable")) != (release_id, tag, title, False, prerelease, False) or not public["published_at"]:
            raise ValueError("The public release identity, maturity or state differs")
        if _text(public["body"].encode("utf-8")) != _text(public_notes):
            raise ValueError("The GitHub release body differs from the reviewed notes")
        remote = {item["name"]: item for item in public["assets"]}
        if len(public["assets"]) != len(assets) or remote.keys() != assets.keys():
            raise ValueError("The published asset inventory differs")
        return public, (ref["type"], ref["sha"]), remote

    _, tag_reference, remote = read_public("")
    dist = primary / "dist"
    if dist.resolve() != dist:
        raise ValueError("Unexpected primary dist path")
    dist.mkdir(exist_ok=True)
    stage_prefix = f".{tag}-readback-"
    destination = dist / tag
    note_files = {"release-notes.md": notes, "upload-text.txt": upload}
    identity_fields = ("id", "size", "state", "label", "browser_download_url", "digest")
    asset_identity = {name: [remote[name].get(field) for field in identity_fields] for name in assets}
    if resume:
        leaf = checkpoint.get("stage")
        if not isinstance(leaf, str) or not re.fullmatch(re.escape(stage_prefix) + r"[A-Za-z0-9_]+", leaf):
            raise ValueError("The verified download checkpoint names an invalid staging directory")
        stage = dist / leaf
        if stage.resolve() != stage or destination.resolve() != destination:
            raise ValueError("Unexpected staged or installed delivery path")
        if checkpoint.get("tag_reference") != list(tag_reference) or checkpoint.get("assets") != asset_identity:
            raise ValueError("The public tag or asset metadata changed since the anonymous download")
        verified = [{"name": name, "id": remote[name]["id"], "bytes": row["bytes"],
                     "sha256": row.get("archive_sha256", row.get("sha256"))} for name, row in assets.items()]
    else:
        stage = Path(tempfile.mkdtemp(prefix=stage_prefix, dir=dist))
        try:
            with ThreadPoolExecutor(max_workers=4) as workers:
                verified = list(workers.map(
                    lambda name: _verified_asset(tag, assets[name], remote[name], stage), assets
                ))
            for name, data in note_files.items():
                (stage / name).write_bytes(data)
        except BaseException:
            for name in (*assets, *note_files):
                (stage / name).unlink(missing_ok=True)
            stage.rmdir()
            raise
    files = {item["name"]: item["sha256"] for item in verified}
    files.update({name: release.digest(data) for name, data in note_files.items()})
    retained = stage if stage.exists() else destination
    try:
        if resume and _file_hashes(retained) != files:
            raise ValueError("The retained download bytes differ from the verified inventory or notes")
        public, final_tag_reference, final_remote = read_public("-after")
        if final_tag_reference != tag_reference:
            raise ValueError("The public tag reference changed during verification")
        if any(remote[name].get(field) != final_remote[name].get(field)
               for name in assets for field in identity_fields):
            raise ValueError("The published asset metadata changed during verification")
        if not resume:
            with checkpoint_path.open("xb") as stream:
                stream.write(release.canonical_json({"release": release_binding, "stage": stage.name,
                                                     "tag_reference": tag_reference, "assets": asset_identity}))
        primary_head = _primary_revision(primary)
        if notes_primary_head and primary_head != notes_primary_head:
            raise ValueError("The primary revision changed during release notes verification")
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        description = "Retained download files" if resume else "Verified downloads"
        raise ValueError(f"{error}. {description} remain at {retained}") from error
    if stage.exists():
        installed_files = _install(stage, destination, files)
    else:
        installed_files = _file_hashes(destination)
        if installed_files != files:
            raise ValueError("The installed files differ from the verified delivery")
    result = {
        "tag": tag, "tag_commit": commit, "release_id": release_id, "release_url": public["html_url"],
        "prerelease": prerelease, "source_tree": source["tree"], "primary_head": primary_head,
        "authorization_header_sent": False, "verified_at": datetime.now(timezone.utc).isoformat(),
        "inventory_sha256": inventory_sha256, "tagged_release_notes_blob_sha256": notes_blob,
        "readback_tool_sha256": release.digest(Path(__file__).read_bytes()),
        "verified_assets": verified, "local_directory": str(destination), "local_file_sha256": installed_files,
    }
    if public_notes_revision:
        result["public_notes_amendment"] = {
            "revision": public_notes_revision,
            "reviewed_body_sha256": release.digest(public_notes),
        }
    with (receipt / "anonymous-readback.json").open("xb") as stream:
        stream.write(release.canonical_json(result))
    return result


def _confirm_draft_account(primary):
    if os.name == "nt":
        identity = subprocess.check_output([
            "pwsh", "-NoProfile", "-NonInteractive", "-Command",
            "[System.Security.Principal.WindowsIdentity]::GetCurrent().Name",
        ], cwd=primary, timeout=20).decode("utf-8").strip()
        if identity != r"BLACKGLASS-WIN1\Jules":
            raise ValueError(f"Draft readback requires the maintainer Windows context. Checked {identity}")
    elif sys.platform != "linux":
        raise ValueError("Draft readback supports Linux and the maintainer Windows context")
    status = subprocess.run(["gh", "auth", "status", "--hostname", "github.com"], cwd=primary, timeout=20,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    account = subprocess.check_output(["gh", "api", "--hostname", "github.com", "user", "--jq", ".login"], cwd=primary, timeout=20,
                                      stderr=subprocess.DEVNULL).decode("utf-8").strip()
    if status.returncode or account != "Julesc013":
        raise ValueError("Maintainer GitHub authentication could not be verified")


def _draft_metadata(endpoint, receipt):
    raw = subprocess.check_output(["gh", "api", "--hostname", "github.com", f"repos/{REPOSITORY}/{endpoint}"], timeout=30,
                                  stderr=subprocess.DEVNULL)
    receipt.write_bytes(raw)
    return json.loads(raw)


def _draft_assets(metadata, release_id, tag, title, prerelease, notes, expected):
    if (metadata["id"], metadata["tag_name"], metadata["name"], metadata["draft"], metadata["prerelease"],
        metadata.get("immutable"), metadata["published_at"]) != (release_id, tag, title, True, prerelease, False, None):
        raise ValueError("The private draft identity, maturity or state differs")
    if _text(metadata["body"].encode("utf-8")) != _text(notes):
        raise ValueError("The GitHub draft body differs from the tagged notes")
    assets = {item["name"]: item for item in metadata["assets"]}
    if len(metadata["assets"]) != len(expected) or assets.keys() != expected.keys():
        raise ValueError("The staged asset inventory differs")
    result = {}
    seen_ids = set()
    for name, row in expected.items():
        remote = assets[name]
        digest = row.get("archive_sha256", row.get("sha256"))
        asset_id = remote["id"]
        if (type(asset_id) is not int or asset_id <= 0 or asset_id in seen_ids
                or remote["state"] != "uploaded" or remote["size"] != row["bytes"]
                or remote.get("label") != row.get("label")
                or remote.get("digest", "").lower() != f"sha256:{digest}"):
            raise ValueError(f"Unexpected draft metadata for {name}")
        seen_ids.add(asset_id)
        result[name] = {"name": name, "id": asset_id, "bytes": row["bytes"], "sha256": digest}
    return result


def verify_draft(primary, frozen, inventory_sha256, commit, release_id, prerelease, receipt):
    """Verify private draft metadata and fresh asset bytes without installing a release."""
    if not COMMIT.fullmatch(commit) or not SHA256.fullmatch(inventory_sha256) or release_id <= 0:
        raise ValueError("A full reviewed commit, frozen inventory digest and valid release ID are required")
    inventory_sha256 = inventory_sha256.lower()
    inventory = _frozen_inventory(frozen, inventory_sha256)
    source = inventory["source"]
    identity = release._release_identity(source["source_distribution_version"])
    if identity != inventory["release"]:
        raise ValueError("Release identity differs from the frozen player version")
    primary = primary.resolve(strict=True)
    _require_canonical_checkout(primary)
    if _git_text(primary, "rev-parse", commit + "^{tree}") != source["tree"]:
        raise ValueError("The reviewed tag commit differs from the frozen tree")
    tag, title = identity["tag"], identity["title"]
    notes, _, _ = _notes(primary, commit, title)
    expected = _public_assets(inventory)
    _confirm_draft_account(primary)
    promotion_checks = _promotion_checks(primary, commit)
    receipt.mkdir(parents=True, exist_ok=False)
    target = _draft_metadata("git/ref/tags/" + tag, receipt / "draft-tag.json")["object"]
    if target["type"] == "tag":
        annotation = _draft_metadata("git/tags/" + target["sha"], receipt / "draft-tag-annotation.json")
        target = annotation["object"]
    if target["type"] != "commit" or target["sha"] != commit:
        raise ValueError("The draft tag does not point to the reviewed commit")

    endpoint = f"releases/{release_id}"
    before = _draft_metadata(endpoint, receipt / "draft-release-before.json")
    assets = _draft_assets(before, release_id, tag, title, prerelease, notes, expected)
    downloads = receipt / "downloads"
    downloads.mkdir()
    for name, row in assets.items():
        path = downloads / name
        with path.open("xb") as stream:
            subprocess.run(["gh", "api", "--hostname", "github.com",
                            "-H", "Accept: application/octet-stream", f"repos/{REPOSITORY}/releases/assets/{row['id']}"],
                           check=True, timeout=60, stdout=stream, stderr=subprocess.DEVNULL)
        if path.stat().st_size != row["bytes"] or release.digest(path.read_bytes()) != row["sha256"]:
            raise ValueError(f"Unexpected private download bytes for {name}")
    after = _draft_metadata(endpoint, receipt / "draft-release-after.json")
    if assets != _draft_assets(after, release_id, tag, title, prerelease, notes, expected):
        raise ValueError("The draft assets changed during verification")
    _require_remote_main(primary, commit)
    result = {
        "status": "complete-draft-bytes-verified", "id": release_id, "tag": tag, "source": commit,
        "promotion_checks": promotion_checks,
        "inventory_sha256": inventory_sha256, "assets": len(assets), "verified_assets": list(assets.values()),
        "verified_at": datetime.now(timezone.utc).isoformat(), "downloads": str(downloads.resolve()),
    }
    (receipt / "verified-draft.json").write_bytes(release.canonical_json(result))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--primary", type=Path, default=Path.cwd(), help="Primary checkout")
    parser.add_argument("--frozen", type=Path, help="Directory containing the frozen inventory")
    parser.add_argument("--inventory-sha256")
    parser.add_argument("--tag-commit", required=True)
    parser.add_argument("--release-id", type=int)
    parser.add_argument("--maturity", choices=("prerelease", "stable"))
    parser.add_argument("--receipt", type=Path, help="Readback receipt directory, new unless resuming")
    parser.add_argument("--public-notes-revision", help="Full reviewed commit for an amended public release body")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--draft", action="store_true", help="Verify an authenticated private draft without installing files")
    modes.add_argument("--promotion-only", action="store_true", help="Verify the current remote main and required checks before tagging")
    modes.add_argument("--resume", action="store_true", help="Recheck and install downloads from an existing public readback checkpoint")
    args = parser.parse_args()
    if args.public_notes_revision and (args.draft or args.promotion_only):
        parser.error("--public-notes-revision applies only to published releases")
    if args.promotion_only:
        if not COMMIT.fullmatch(args.tag_commit):
            parser.error("--tag-commit must be the full reviewed main commit")
        primary = args.primary.resolve(strict=True)
        _require_canonical_checkout(primary)
        try:
            checks = _promotion_checks(primary, args.tag_commit)
        except ValueError as error:
            parser.exit(1, f"{error}\n")
        print(json.dumps({"main": args.tag_commit, "promotion_checks": checks}))
        return
    if None in (args.frozen, args.inventory_sha256, args.release_id, args.maturity, args.receipt):
        parser.error("--frozen, --inventory-sha256, --release-id, --maturity and --receipt are required for release readback")
    if args.draft:
        result = verify_draft(args.primary, args.frozen, args.inventory_sha256, args.tag_commit,
                              args.release_id, args.maturity == "prerelease", args.receipt)
        print(f"{result['tag']} private draft verified with {result['assets']} complete assets")
        return
    result = verify_delivery(args.primary, args.frozen, args.inventory_sha256, args.tag_commit,
                             args.release_id, args.maturity == "prerelease", args.receipt,
                             resume=args.resume, public_notes_revision=args.public_notes_revision)
    print(f"{result['tag']} verified anonymously and delivered {len(result['verified_assets'])} assets "
          f"and tagged notes to {result['local_directory']}")


if __name__ == "__main__":
    main()
