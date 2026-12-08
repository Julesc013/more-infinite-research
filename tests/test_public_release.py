"""Readback controls with pinned public bytes and a disposable primary checkout."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import release
import verify_public_release as readback


class Response(BytesIO):
    status = 200


class PublicReleaseTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        self.primary, self.frozen = root / "primary", root / "freeze"
        self.primary.mkdir()
        self.frozen.mkdir()
        self.commit, self.tree, self.head = "1" * 40, "2" * 40, "3" * 40
        self.remote_head = self.head
        self.main_head = self.commit
        self.main_runs = [
            {"check_suite_id": suite_id, "head_sha": self.commit, "head_branch": "main", "event": "push",
             "path": path}
            for suite_id, path in ((10, ".github/workflows/branch-policy.yml"), (11, ".github/workflows/validate.yml"))
        ]
        self.main_checks = [
            {"id": index, "head_sha": self.commit, "name": name, "app": {"slug": "github-actions"},
             "check_suite": {"id": 10 if name == "branch-policy" else 11},
             "status": "completed", "conclusion": "success"}
            for index, name in enumerate(("branch-policy", "verification-plan", "native-tooling-controls", "host-controls"), 1)
        ]
        self.status = b""
        self.status_timeout = False
        self.direct_tag = {"type": "commit", "sha": self.commit}
        self.tag_object = self.direct_tag
        self.version = "5.0.21023"
        self.tag, self.title = "v5.0.23", "MIR 5.0.23"
        self.body = b"Preserve parked research.\n"
        self.notes = b'---\ntitle: "MIR 5.0.23 release notes"\n---\n\n' + self.body
        self.upload = b"MIR 5.0.23\nChannel: GitHub.\n\n" + self.body
        self.amendment = "5" * 40
        self.amendment_base = self.amendment
        self.amended_body = b"Expanded stable release notes.\n"
        self.amended_notes = b'---\ntitle: "MIR 5.0.23 release notes"\n---\n\n' + self.amended_body
        self.amended_upload = b"MIR 5.0.23\nChannel: GitHub.\n\n" + self.amended_body
        self.assets = {
            "more-infinite-research_5.0.21023.zip": b"core",
            "SHA256SUMS.txt": b"core sums",
            "more-infinite-research_5.0.01023.zip": b"early",
            "SHA256SUMS-early.txt": b"early sums",
        }
        self.downloads = dict(self.assets)
        self.public = {
            "id": 34, "tag_name": self.tag, "name": self.title, "draft": False,
            "prerelease": True, "immutable": False, "published_at": "2026-11-23T00:00:00Z",
            "body": self.body.decode(), "assets": [], "html_url": f"https://github.com/{readback.REPOSITORY}/releases/tag/{self.tag}",
        }
        rows = {}
        for index, (name, data) in enumerate(self.assets.items()):
            row = {"name": name, "bytes": len(data)}
            hash_key = "archive_sha256" if name.endswith(".zip") else "sha256"
            row[hash_key] = release.digest(data)
            if hash_key == "archive_sha256":
                row["label"] = name
            public = {**row, "id": index + 40, "size": len(data), "state": "uploaded",
                      "browser_download_url": f"https://github.com/{readback.REPOSITORY}/releases/download/{self.tag}/{name}"}
            if name == "SHA256SUMS.txt":
                public["label"] = "SHA256 checksums"
            if name == "SHA256SUMS-early.txt":
                public["label"] = "SHA256 checksums (early editions)"
            self.public["assets"].append(public)
            rows[name] = row
        body = {
            "kind": release.KIND, "schema": 1, "release": release._release_identity(self.version),
            "source": {"tree": self.tree, "source_distribution_version": self.version},
            "assets": [rows[next(iter(self.assets))]], "checksums": rows["SHA256SUMS.txt"],
            "early_cohort": {"assets": [rows["more-infinite-research_5.0.01023.zip"]],
                             "checksums": rows["SHA256SUMS-early.txt"]},
        }
        raw = release._inventory_bytes(body)
        self.inventory_sha256 = sha256(raw).hexdigest()
        (self.frozen / release.INVENTORY_NAME).write_bytes(raw)
        self.requests = []
        self.run_number = 0
        self.destination = self.primary / "dist" / self.tag

    def fake_git(self, primary, *args):
        self.assertEqual(primary, self.primary)
        if args[0] == "status" and self.status_timeout:
            raise readback.subprocess.TimeoutExpired(["git", *args], 30)
        return {
            ("rev-parse", self.commit + "^{tree}"): self.tree.encode(),
            ("show", f"{self.commit}:docs/release-notes.md"): self.notes,
            ("show", f"{self.commit}:docs/upload-text.txt"): self.upload,
            ("merge-base", self.amendment, self.head): self.amendment_base.encode(),
            ("show", f"{self.amendment}:docs/release-notes.md"): self.amended_notes,
            ("show", f"{self.amendment}:docs/upload-text.txt"): self.amended_upload,
            ("rev-parse", "--show-toplevel"): str(self.primary).encode(),
            ("remote", "get-url", "origin"): f"git@github.com:{readback.REPOSITORY}.git".encode(),
            ("branch", "--show-current"): b"dev", ("rev-parse", "HEAD"): self.head.encode(),
            ("ls-remote", "--heads", "origin", "refs/heads/dev"): f"{self.remote_head}\trefs/heads/dev".encode(),
            ("ls-remote", "--heads", "origin", "refs/heads/main"): f"{self.main_head}\trefs/heads/main".encode(),
            ("status", "--porcelain=v1", "--untracked-files=normal"): self.status,
        }[args]

    def fake_http(self, request, timeout):
        self.assertIsNone(request.get_header("Authorization"))
        url = request.full_url
        self.requests.append(url)
        if url.startswith(readback.API):
            endpoint = url.removeprefix(readback.API)
            metadata = {
                f"git/ref/tags/{self.tag}": {"object": self.tag_object},
                "git/tags/" + "4" * 40: {"object": self.direct_tag},
                "releases/34": self.public,
                f"actions/runs?branch=main&event=push&head_sha={self.commit}&per_page=25": {"workflow_runs": self.main_runs},
                f"commits/{self.commit}/check-runs?filter=latest&per_page=100": {"check_runs": self.main_checks},
            }
            return Response(json.dumps(metadata[endpoint]).encode())
        return Response(self.downloads[url.rsplit("/", 1)[1]])

    def verify(self, prerelease=True, *, resume=False, public_notes_revision=None):
        if not resume:
            self.run_number += 1
        receipt = self.frozen / f"receipt-{self.run_number}"
        with patch.object(readback, "_git", self.fake_git), patch.object(readback, "urlopen", self.fake_http):
            return readback.verify_delivery(self.primary, self.frozen, self.inventory_sha256, self.commit,
                                            34, prerelease, receipt, resume=resume,
                                            public_notes_revision=public_notes_revision)

    def verify_draft(self, draft=True):
        self.public.update(draft=draft, published_at=None if draft else self.public["published_at"])
        for asset in self.public["assets"]:
            name = asset["name"]
            asset["digest"] = "sha256:" + release.digest(self.assets[name])

        def metadata(endpoint, path):
            return {"object": self.tag_object} if endpoint.startswith("git/") else self.public

        def download(command, *, stdout, **options):
            asset_id = int(command[-1].rsplit("/", 1)[-1])
            name = next(asset["name"] for asset in self.public["assets"] if asset["id"] == asset_id)
            self.requests.append(name)
            stdout.write(self.downloads[name])

        receipt = self.frozen / "draft-receipt"
        with (patch.object(readback, "_git", self.fake_git),
              patch.object(readback, "_confirm_draft_account") as account,
              patch.object(readback, "urlopen", self.fake_http),
              patch.object(readback, "_draft_metadata", metadata),
              patch.object(readback.subprocess, "run", download)):
            try:
                return readback.verify_draft(self.primary, self.frozen, self.inventory_sha256, self.commit,
                                             34, True, receipt)
            finally:
                account.assert_called_once_with(self.primary)

    def test_private_draft_verifies_fresh_bytes_without_installing(self):
        self.remote_head = "4" * 40
        result = self.verify_draft()
        self.assertEqual(result["status"], "complete-draft-bytes-verified")
        self.assertEqual(result["assets"], len(self.assets))
        self.assertEqual(result["promotion_checks"], {check["name"]: check["id"] for check in self.main_checks})
        self.assertEqual({path.name: path.read_bytes() for path in Path(result["downloads"]).iterdir()}, self.assets)
        self.assertFalse(self.destination.exists())

    def test_private_draft_requires_draft_state_before_download(self):
        with self.assertRaisesRegex(ValueError, "draft identity"):
            self.verify_draft(draft=False)
        self.assert_no_asset_downloads()

    def test_private_draft_requires_success_on_latest_post_merge_check(self):
        prior = self.main_checks[-1]
        self.main_checks.append({**prior, "id": 27, "status": "in_progress", "conclusion": None})
        with self.assertRaisesRegex(ValueError, "host-controls.*in_progress"):
            self.verify_draft()
        self.assert_no_asset_downloads()
        self.assertFalse((self.frozen / "draft-receipt").exists())

    def test_private_draft_requires_checks_on_the_exact_promoted_commit(self):
        self.main_checks[-1]["head_sha"] = self.head
        with self.assertRaisesRegex(ValueError, "host-controls.*missing"):
            self.verify_draft()
        self.assert_no_asset_downloads()

    def test_private_draft_requires_main_push_checks_even_at_the_same_sha(self):
        self.main_runs[1].update(head_branch="release/promotion", event="pull_request")
        with self.assertRaisesRegex(ValueError, "verification-plan.*missing"):
            self.verify_draft()
        self.assert_no_asset_downloads()

    def test_private_draft_requires_the_expected_workflow(self):
        self.main_runs[1]["path"] = ".github/workflows/unrelated.yml"
        with self.assertRaisesRegex(ValueError, "verification-plan.*missing"):
            self.verify_draft()
        self.assert_no_asset_downloads()

    def test_private_draft_requires_current_main(self):
        self.main_head = self.head
        with self.assertRaisesRegex(ValueError, "remote main"):
            self.verify_draft()
        self.assertEqual(self.requests, [])

    def test_same_size_draft_byte_mismatch_has_no_verified_receipt(self):
        self.downloads[next(iter(self.assets))] = b"fail"
        with self.assertRaisesRegex(ValueError, "private download bytes"):
            self.verify_draft()
        self.assertFalse((self.frozen / "draft-receipt/verified-draft.json").exists())
        self.assertFalse(self.destination.exists())

    def test_draft_checks_windows_identity_before_github_access(self):
        receipt = self.frozen / "draft-receipt"
        with (patch.object(readback, "os", SimpleNamespace(name="nt")),
              patch.object(readback, "_git", self.fake_git),
              patch.object(readback, "_primary_revision") as remote_checkout,
              patch.object(readback.subprocess, "check_output", return_value=b"INVALID-EXECUTION-ACCOUNT") as probe,
              patch.object(readback.subprocess, "run") as auth):
            with self.assertRaisesRegex(ValueError, "Checked INVALID-EXECUTION-ACCOUNT"):
                readback.verify_draft(self.primary, self.frozen, self.inventory_sha256, self.commit,
                                      34, True, receipt)
        self.assertEqual(probe.call_args.args[0][0], "pwsh")
        auth.assert_not_called()
        remote_checkout.assert_not_called()
        self.assertFalse(receipt.exists())

    def test_linux_draft_checks_the_maintainer_github_session(self):
        for status, account in ((0, b"Julesc013\n"), (0, b"another-account\n"), (1, b"Julesc013\n")):
            with (self.subTest(status=status, account=account),
                  patch.object(readback, "os", SimpleNamespace(name="posix")),
                  patch.object(sys, "platform", "linux"),
                  patch.object(readback.subprocess, "run", return_value=SimpleNamespace(returncode=status)) as auth,
                  patch.object(readback.subprocess, "check_output", return_value=account) as probe):
                if status == 0 and account == b"Julesc013\n":
                    readback._confirm_draft_account(self.primary)
                else:
                    with self.assertRaisesRegex(ValueError, "GitHub authentication could not be verified"):
                        readback._confirm_draft_account(self.primary)
                self.assertEqual(auth.call_args.args[0], ["gh", "auth", "status", "--hostname", "github.com"])
                self.assertEqual(probe.call_args.args[0], ["gh", "api", "--hostname", "github.com", "user", "--jq", ".login"])

    def assert_no_asset_downloads(self):
        self.assertTrue(all(url.startswith(readback.API) for url in self.requests))
        self.assertFalse(self.destination.exists())

    def test_both_maturities_deliver_all_assets_notes_and_verified_idempotent_readback(self):
        self.public["prerelease"] = False
        self.tag_object = {"type": "tag", "sha": "4" * 40}
        stable = self.verify(prerelease=False)
        self.assertFalse(stable["prerelease"])
        self.public["prerelease"] = True
        self.tag_object = self.direct_tag
        beta = self.verify()
        self.assertTrue(beta["prerelease"])
        self.assertEqual(stable["local_file_sha256"], beta["local_file_sha256"])
        self.assertEqual({path.name: path.read_bytes() for path in self.destination.iterdir()},
                         {**self.assets, "release-notes.md": self.body, "upload-text.txt": self.upload})
        self.assertEqual(list(self.destination.parent.iterdir()), [self.destination])

    def test_public_delivery_rejects_unlabeled_checksums(self):
        for name in ("SHA256SUMS.txt", "SHA256SUMS-early.txt"):
            with self.subTest(name=name):
                asset = next(row for row in self.public["assets"] if row["name"] == name)
                label = asset["label"]
                try:
                    asset["label"] = None
                    with self.assertRaisesRegex(ValueError, "Unexpected public metadata"):
                        self.verify()
                    self.assertFalse(self.destination.exists())
                finally:
                    asset["label"] = label

    def interrupt_delivery(self):
        self.status_timeout = True
        with self.assertRaisesRegex(ValueError, "timed out.*Verified downloads remain"):
            self.verify()
        self.status_timeout = False
        self.requests.clear()
        return next(self.destination.parent.glob(f".{self.tag}-readback-*"))

    def test_resume_after_checkout_timeout_reuses_downloads(self):
        stage = self.interrupt_delivery()
        result = self.verify(resume=True)
        self.assertTrue(all(url.startswith(readback.API) for url in self.requests))
        self.assertEqual(len(result["verified_assets"]), len(self.assets))
        self.assertEqual({path.name: path.read_bytes() for path in self.destination.iterdir()},
                         {**self.assets, "release-notes.md": self.body, "upload-text.txt": self.upload})
        self.assertFalse(stage.exists())

    def test_resume_after_install_accepts_the_verified_destination(self):
        stage = self.interrupt_delivery()
        stage.rename(self.destination)
        result = self.verify(resume=True)
        self.assertTrue(all(url.startswith(readback.API) for url in self.requests))
        self.assertEqual(result["local_directory"], str(self.destination))
        self.assertEqual({path.name: path.read_bytes() for path in self.destination.iterdir()},
                         {**self.assets, "release-notes.md": self.body, "upload-text.txt": self.upload})

    def test_resume_rejects_tampered_staged_bytes(self):
        stage = self.interrupt_delivery()
        (stage / next(iter(self.assets))).write_bytes(b"fail")
        with self.assertRaisesRegex(ValueError, "retained download bytes differ"):
            self.verify(resume=True)
        self.assert_no_asset_downloads()
        self.assertTrue(stage.exists())

    def test_resume_rejects_replaced_public_asset(self):
        stage = self.interrupt_delivery()
        self.public["assets"][0]["id"] += 500
        with self.assertRaisesRegex(ValueError, "metadata changed since the anonymous download"):
            self.verify(resume=True)
        self.assert_no_asset_downloads()
        self.assertTrue(stage.exists())

    def test_transient_failures_during_asset_download_retry_anonymously(self):
        url = self.public["assets"][0]["browser_download_url"]
        faults = [HTTPError(url, 503, "temporary", None, None), ConnectionResetError()]
        fake_http = self.fake_http
        attempts = []

        def flaky_http(request, timeout):
            if request.full_url == url:
                self.assertIsNone(request.get_header("Authorization"))
                attempts.append(request)
                if faults:
                    raise faults.pop(0)
                self.public["assets"][0]["download_count"] = len(attempts)
            return fake_http(request, timeout)

        with patch.object(self, "fake_http", flaky_http), patch("time.sleep") as delay:
            result = self.verify()
        self.assertEqual(len(attempts), 3)
        self.assertEqual(len({id(request) for request in attempts}), 3)
        self.assertEqual([call.args for call in delay.call_args_list], [(5,), (10,)])
        self.assertEqual({row["name"] for row in result["verified_assets"]}, set(self.assets))
        self.assertFalse(result["authorization_header_sent"])

    def test_read_stops_on_permanent_http_error_and_exhausted_retries(self):
        url = readback.API + "releases/34"
        for status, attempts, delays in ((403, 1, []), (503, 3, [(5,), (10,)])):
            with self.subTest(status=status):
                failure = HTTPError(url, status, "injected failure", None, None)
                with patch.object(readback, "urlopen", side_effect=failure) as fetch, patch("time.sleep") as delay:
                    with self.assertRaises(HTTPError) as raised:
                        readback._read(url, 128, "application/vnd.github+json")
                self.assertEqual(raised.exception.code, status)
                self.assertEqual(fetch.call_count, attempts)
                self.assertEqual([call.args for call in delay.call_args_list], delays)

    def test_stale_github_body_or_tagged_note_version_stops_before_downloads(self):
        self.public["body"] = "Old release."
        with self.assertRaisesRegex(ValueError, "body differs"):
            self.verify()
        self.public["body"] = self.body.decode()
        self.notes = self.notes.replace(b"MIR 5.0.23", b"MIR 5.0.22")
        with self.assertRaisesRegex(ValueError, "metadata names a different release"):
            self.verify()
        self.assert_no_asset_downloads()

    def test_reviewed_public_notes_amendment_preserves_original_delivery(self):
        self.public["body"] = self.amended_body.decode()
        with self.assertRaisesRegex(ValueError, "body differs"):
            self.verify()
        result = self.verify(public_notes_revision=self.amendment)
        self.assertEqual(result["public_notes_amendment"], {
            "revision": self.amendment, "reviewed_body_sha256": release.digest(self.amended_body),
        })
        self.assertEqual((self.destination / "release-notes.md").read_bytes(), self.body)
        self.assertEqual((self.destination / "upload-text.txt").read_bytes(), self.upload)
        self.assertEqual(result["tagged_release_notes_blob_sha256"], release.digest(self.notes))
        self.assertEqual(len(result["verified_assets"]), len(self.assets))

    def test_unreviewed_or_mismatched_public_notes_stop_before_downloads(self):
        self.public["body"] = self.amended_body.decode()
        self.amendment_base = "6" * 40
        with self.assertRaisesRegex(ValueError, "not in the primary history"):
            self.verify(public_notes_revision=self.amendment)
        self.amendment_base = self.amendment
        self.amended_upload = self.amended_upload.replace(self.amended_body, b"Different notes.\n")
        with self.assertRaisesRegex(ValueError, "release notes and upload text differ"):
            self.verify(public_notes_revision=self.amendment)
        self.assert_no_asset_downloads()

    def test_resume_cannot_switch_to_an_amended_notes_revision(self):
        stage = self.interrupt_delivery()
        self.public["body"] = self.amended_body.decode()
        with self.assertRaisesRegex(ValueError, "checkpoint belongs to a different release"):
            self.verify(resume=True, public_notes_revision=self.amendment)
        self.assertTrue(stage.exists())
        self.assert_no_asset_downloads()

    def test_amended_notes_resume_reuses_verified_downloads(self):
        self.public["body"] = self.amended_body.decode()
        self.status_timeout = True
        with self.assertRaisesRegex(ValueError, "timed out.*Verified downloads remain"):
            self.verify(public_notes_revision=self.amendment)
        self.status_timeout = False
        self.requests.clear()
        result = self.verify(resume=True, public_notes_revision=self.amendment)
        self.assertTrue(all(url.startswith(readback.API) for url in self.requests))
        self.assertEqual(result["public_notes_amendment"]["revision"], self.amendment)
        self.assertEqual((self.destination / "release-notes.md").read_bytes(), self.body)

    def test_amended_notes_change_during_download_refuses_delivery(self):
        self.public["body"] = self.amended_body.decode()
        original_http = self.fake_http

        def change_body_after_download(request, timeout):
            response = original_http(request, timeout)
            if not request.full_url.startswith(readback.API):
                self.public["body"] = "Changed during readback."
            return response

        with patch.object(self, "fake_http", side_effect=change_body_after_download):
            with self.assertRaisesRegex(ValueError, "body differs"):
                self.verify(public_notes_revision=self.amendment)
        self.assertFalse(self.destination.exists())

    def test_amended_notes_reject_primary_revision_change(self):
        self.public["body"] = self.amended_body.decode()
        with patch.object(readback, "_primary_revision", return_value="9" * 40):
            with self.assertRaisesRegex(ValueError, "primary revision changed"):
                self.verify(public_notes_revision=self.amendment)
        self.assertFalse(self.destination.exists())

    def test_wrong_tag_or_maturity_stops_before_downloads(self):
        self.tag_object = {"type": "commit", "sha": "0" * 40}
        with self.assertRaisesRegex(ValueError, "tag does not point"):
            self.verify()
        self.tag_object = self.direct_tag
        with self.assertRaisesRegex(ValueError, "maturity"):
            self.verify(prerelease=False)
        self.assert_no_asset_downloads()

    def test_same_length_wrong_download_cannot_replace_prior_verified_delivery(self):
        self.verify()
        name = next(iter(self.assets))
        self.downloads[name] = b"WRNG"
        with self.assertRaisesRegex(ValueError, "download bytes"):
            self.verify()
        self.assertEqual((self.destination / name).read_bytes(), self.assets[name])
        self.assertEqual(list(self.destination.parent.iterdir()), [self.destination])

    def test_existing_delivery_with_legacy_note_names_is_verified_in_place(self):
        self.destination.mkdir(parents=True)
        delivered = {**self.assets, "RELEASE_NOTES.md": self.body, "UPLOAD.txt": self.upload}
        for name, data in delivered.items():
            (self.destination / name).write_bytes(data)

        result = self.verify()

        self.assertEqual(result["local_file_sha256"], {name: release.digest(data) for name, data in delivered.items()})
        self.assertEqual({path.name: path.read_bytes() for path in self.destination.iterdir()}, delivered)
        self.assertEqual(list(self.destination.parent.iterdir()), [self.destination])

    def test_duplicate_note_names_preserve_existing_files_and_verified_staging(self):
        self.verify()
        (self.destination / "UPLOAD.txt").write_bytes(self.upload)
        (self.destination / "RELEASE_NOTES.md").write_bytes(self.body)
        with self.assertRaisesRegex(ValueError, "Existing delivery differs"):
            self.verify()
        self.assertEqual((self.destination / "UPLOAD.txt").read_bytes(), self.upload)
        self.assertEqual((self.destination / "upload-text.txt").read_bytes(), self.upload)
        stage, = self.destination.parent.glob(f".{self.tag}-readback-*")
        self.assertEqual((stage / "release-notes.md").read_bytes(), self.body)

    def test_conflicting_existing_notes_preserve_both_copies(self):
        self.verify()
        (self.destination / "release-notes.md").write_bytes(b"old")
        with self.assertRaisesRegex(ValueError, "Existing delivery differs"):
            self.verify()
        self.assertEqual((self.destination / "release-notes.md").read_bytes(), b"old")
        stage, = self.destination.parent.glob(f".{self.tag}-readback-*")
        self.assertEqual((stage / "release-notes.md").read_bytes(), self.body)

    def test_remote_drift_preserves_staging_without_delivering(self):
        self.remote_head = "0" * 40
        with self.assertRaisesRegex(ValueError, "equal to its remote branch"):
            self.verify()
        self.assertFalse(self.destination.exists())
        stage, = self.destination.parent.glob(f".{self.tag}-readback-*")
        self.assertEqual((stage / "upload-text.txt").read_bytes(), self.upload)

        self.remote_head = self.head
        name = next(iter(self.assets))
        self.downloads[name] = b"WRNG"
        with self.assertRaisesRegex(ValueError, "download bytes"):
            self.verify()
        self.assertEqual(list(self.destination.parent.iterdir()), [stage])
        self.assertEqual((stage / name).read_bytes(), self.assets[name])
        self.downloads[name] = self.assets[name]

        self.status = b"?? unfinished.txt"
        with self.assertRaisesRegex(ValueError, "checkout must be clean"):
            self.verify()
        self.assertFalse(self.destination.exists())

    def assert_public_drift_preserves_staging(self, change, message):
        url = self.public["assets"][0]["browser_download_url"]
        fake_http = self.fake_http

        def change_during_download(request, timeout):
            response = fake_http(request, timeout)
            if request.full_url == url:
                change()
            return response

        with patch.object(self, "fake_http", change_during_download):
            with self.assertRaisesRegex(ValueError, message + r".*Verified downloads remain"):
                self.verify()
        self.assertFalse(self.destination.exists())
        stage, = self.destination.parent.glob(f".{self.tag}-readback-*")
        self.assertEqual({path.name: path.read_bytes() for path in stage.iterdir()},
                         {**self.assets, "release-notes.md": self.body, "upload-text.txt": self.upload})
        self.assertFalse((self.frozen / "receipt-1" / "anonymous-readback.json").exists())

    def test_public_asset_replacement_during_download_preserves_verified_staging(self):
        self.assert_public_drift_preserves_staging(
            lambda: self.public["assets"][0].update(id=100), "asset metadata changed")

    def test_public_tag_move_during_download_preserves_verified_staging(self):
        self.assert_public_drift_preserves_staging(
            lambda: self.tag_object.update(sha="0" * 40), "tag does not point")

    def test_frozen_inventory_digest_is_an_independent_input(self):
        self.inventory_sha256 = "0" * 64
        with self.assertRaisesRegex(ValueError, "inventory digest differs"):
            self.verify()
        self.assertFalse(self.requests)


if __name__ == "__main__":
    unittest.main(verbosity=2)
